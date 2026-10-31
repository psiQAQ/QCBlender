"""Display-only atom alignment and independently bound path keyframe copies."""
import json

import bpy
from bpy.props import BoolProperty, FloatProperty, StringProperty
from mathutils import Matrix

from ..data import load_dataset
from ..geometry_comparison import display_path_dataset, keyframe_plan, keyframe_summary, rigid_fit
from ..i18n import error_text, iface, ui_layout
from .geometry import current_geometry


def _transform(fit):
    transform = Matrix(fit['rotation_rows']).transposed().to_4x4()
    transform.translation = fit['translation_angstrom']
    return transform


def align_display(reference, moving, atom_pairs=None):
    reference_data = load_dataset(bpy.path.abspath(reference['qc_dataset']))
    moving_data = load_dataset(bpy.path.abspath(moving['qc_dataset']))
    target, reference_geometry = current_geometry(reference, reference_data)
    source, moving_geometry = current_geometry(moving, moving_data)
    fit = rigid_fit(target, source, reference_data.arrays['atomic_numbers'],
                    moving_data.arrays['atomic_numbers'], atom_pairs)
    fit.update(reference_geometry=reference_geometry, moving_geometry=moving_geometry)
    if 'qc_display_alignment_original_matrix' not in moving:
        moving['qc_display_alignment_original_matrix'] = [v for row in moving.matrix_world for v in row]
    moving.matrix_world = reference.matrix_world @ _transform(fit)
    moving['qc_display_alignment'] = json.dumps(fit)
    # This feature deliberately does not create qc_association or qualify fields.
    return fit


def create_keyframes(source, frames, *, align=False, spacing_angstrom=0., overlay=False):
    from .external_results import store_analysis
    from .views import atom_view
    from .copy_display import copy_parameters
    from .trajectory import set_frame
    from .optimization import set_step
    from .irc import cache_step
    data = load_dataset(bpy.path.abspath(source['qc_dataset']))
    _, current = current_geometry(source, data)
    kind = current['kind']
    if kind == 'source' and data.metadata.get('optimization', {}).get('status') == 'available':
        kind = 'optimization'
    plan = keyframe_plan(data, kind, frames, align=align,
                         spacing_angstrom=0 if overlay else spacing_angstrom or None)
    path = display_path_dataset(data, kind)
    directory = store_analysis(path)
    collection = bpy.data.collections.new('QC Keyframes (display only)')
    bpy.context.scene.collection.children.link(collection)
    collection['qc_keyframes_source'] = source['qc_dataset_sha256']
    created = []
    try:
        for item in plan:
            obj = atom_view(directory)
            created.append(obj)
            for owner in list(obj.users_collection):
                owner.objects.unlink(obj)
            collection.objects.link(obj)
            frame = item['frame']
            if kind == 'trajectory':
                obj['qc_trajectory_frame'] = 1
                obj['qc_trajectory_count'] = len(path.metadata['trajectory']['frames'])
                set_frame(obj, path, frame)
            elif kind == 'optimization':
                obj['qc_optimization_step'] = 1
                set_step(obj, path, frame)
            else:
                obj['qc_irc'], obj['qc_irc_step'] = True, frame
                positions = path.arrays['irc_positions'][frame - 1]
                obj.data.vertices.foreach_set('co', positions.ravel())
                obj.data.attributes['qc_equilibrium_position'].data.foreach_set('vector', positions.ravel())
                obj.data.update()
                cache_step(obj, path, frame)
            obj.name = f'{source.name} | {kind} {frame} (display copy)'
            obj['qc_comparison_snapshot'] = json.dumps(item['geometry'])
            obj['qc_display_only'] = True
            obj['qc_keyframe_origin_dataset_sha256'] = source['qc_dataset_sha256']
            layout = Matrix.Translation(item['layout_offset_angstrom'])
            obj.matrix_world = source.matrix_world @ layout @ (_transform(item['fit']) if item['fit'] else Matrix.Identity(4))
        copy_parameters(source, created, geometry=True, appearance=True, numerical=False)
    except Exception:
        for obj in created:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        bpy.data.collections.remove(collection)
        raise
    return created


class QCBLENDER_OT_display_align(bpy.types.Operator):
    bl_idname = 'qcblender.display_align'
    bl_label = 'Align Selected Display to Active'
    bl_description = 'Fit the other selected atom view to the active view by proper rigid rotation and report unweighted RMSD; source coordinates and scientific associations are unchanged'
    bl_options = {'REGISTER', 'UNDO'}
    atom_pairs: StringProperty(name='Atom pairs (reference:moving, 1-based)',
                              description='Leave empty to explicitly use the complete same atom order')

    @classmethod
    def poll(cls, context):
        return (context.object is not None and len(context.selected_objects) == 2
                and all(o.get('qc_view_kind') == 'atoms' and o.mode == 'OBJECT' for o in context.selected_objects))

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=520)

    def execute(self, context):
        try:
            pairs = None
            if self.atom_pairs.strip():
                pairs = [[int(v) - 1 for v in token.strip().split(':')] for token in self.atom_pairs.split(',')]
            moving = next(o for o in context.selected_objects if o != context.object)
            result = align_display(context.object, moving, pairs)
        except (ValueError, TypeError, KeyError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Display fit RMSD {result['rmsd_angstrom']:.6g} angstrom ({result['mapped_atom_count']} atoms)")
        return {'FINISHED'}


class QCBLENDER_OT_restore_display_alignment(bpy.types.Operator):
    bl_idname = 'qcblender.restore_display_alignment'
    bl_label = 'Restore Display Transform'
    bl_description = 'Restore the moving atom view transform saved before its first display alignment'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.object is not None and 'qc_display_alignment_original_matrix' in context.object

    def execute(self, context):
        obj = context.object
        values = obj['qc_display_alignment_original_matrix']
        if len(values) != 16:
            self.report({'ERROR'}, 'Saved display transform is invalid')
            return {'CANCELLED'}
        obj.matrix_world = Matrix([values[i:i + 4] for i in range(0, 16, 4)])
        del obj['qc_display_alignment_original_matrix']
        if 'qc_display_alignment' in obj:
            del obj['qc_display_alignment']
        return {'FINISHED'}


class QCBLENDER_OT_keyframes(bpy.types.Operator):
    bl_idname = 'qcblender.keyframe_copies'
    bl_label = 'Create Keyframe Display Copies'
    bl_description = 'Create independent geometry-only copies of explicitly chosen original path frames; retain source identities and copy appearance without transferring static scientific properties'
    bl_options = {'REGISTER', 'UNDO'}
    frames: StringProperty(name='Source frames (1-based, comma separated)', default='')
    align: BoolProperty(name='Rigidly fit to first chosen frame', default=False)
    overlay: BoolProperty(name='Overlay instead of side by side', default=False)
    spacing: FloatProperty(name='Spacing (angstrom, 0 = automatic)', default=0, min=0)

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.get('qc_view_kind') == 'atoms' and obj.mode == 'OBJECT'

    def invoke(self, context, event):
        try:
            data = load_dataset(bpy.path.abspath(context.object['qc_dataset']))
            _, current = current_geometry(context.object, data)
            kind = current['kind']
            if kind == 'source' and data.metadata.get('optimization', {}).get('status') == 'available':
                kind = 'optimization'
            self._summary = keyframe_summary(data, kind)
            self.frames = ','.join(str(frame) for frame in self._summary['default_frames'])
        except (ValueError, TypeError, KeyError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=520)

    def draw(self, context):
        layout = ui_layout(self.layout)
        summary = self._summary
        layout.label(text=iface('Path: {kind}; {count} source frames; range 1..{count}',
                                kind=summary['kind'], count=summary['count']))
        for name, title in [('minimum', 'Lowest available energy frames: {frames}'),
                            ('maximum', 'Highest available energy frames: {frames}')]:
            if name + '_energy_frames' in summary:
                layout.label(text=iface(title, frames=', '.join(map(str, summary[name + '_energy_frames']))))
        if summary['energy_available_count']:
            layout.label(text=iface('Energy records: {count}/{total} (hartree)',
                                    count=summary['energy_available_count'], total=summary['count']))
        else:
            layout.label(text='No source energy records available')
        for key in ('frames', 'align', 'overlay', 'spacing'):
            layout.prop(self, key)

    def execute(self, context):
        try:
            frames = [int(v.strip()) for v in self.frames.split(',')]
            create_keyframes(context.object, frames, align=self.align, spacing_angstrom=self.spacing, overlay=self.overlay)
        except (ValueError, TypeError, KeyError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_PT_comparison(bpy.types.Panel):
    bl_label = 'Display Comparison'
    bl_idname = 'QCBLENDER_PT_comparison'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'object'
    bl_parent_id = 'QCBLENDER_PT_object'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.get('qc_view_kind') == 'atoms'

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.operator('qcblender.display_align')
        layout.operator('qcblender.restore_display_alignment')
        layout.operator('qcblender.keyframe_copies')
        obj = context.object
        if obj.get('qc_display_alignment'):
            result = json.loads(obj['qc_display_alignment'])
            layout.label(text=iface('RMSD {value:.6g} angstrom (display only)', value=result['rmsd_angstrom']))
        if obj.get('qc_comparison_snapshot'):
            geometry = json.loads(obj['qc_comparison_snapshot'])
            layout.label(text=iface('Display copy: {kind} {step}', kind=geometry['kind'], step=geometry['step']))
            layout.label(text='No transferred static scientific properties')
