"""Editable spatial contour overlays and material palettes."""
from ..i18n import error_text, iface, ui_layout
from .node_identity import node_socket, socket_name

import hashlib
import json
import math
from pathlib import Path

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty
from mathutils import Euler, Matrix, Vector

from .graph import view_modifier
from .ui import AsyncOperation


PALETTES = {
    'RWB': ((.8, .03, .02, 1), (.95, .95, .95, 1), (.03, .18, .8, 1)),
    'BWR': ((.03, .18, .8, 1), (.95, .95, .95, 1), (.8, .03, .02, 1)),
    'BCY': ((.03, .18, .8, 1), (0., .85, .85, 1), (1., .85, .04, 1)),
    'GRAY': ((.04, .04, .04, 1), (.5, .5, .5, 1), (.96, .96, .96, 1)),
}
_pending = {}
_blocked = {}


def _mapped_material(obj):
    tree = view_modifier(obj).node_group
    nodes = [node for node in tree.nodes if node.bl_idname == 'GeometryNodeGroup'
             and node.node_tree and node.node_tree.get('qc_asset_id') == 'qc.color_scalar.v2']
    if len(nodes) != 1 or not tree.get('qc_color_mapping'):
        raise ValueError('View has no unique QC scalar color mapping')
    mat = node_socket(nodes[0].inputs, 'Material').default_value
    if mat is None or not mat.use_nodes:
        raise ValueError('QC scalar material is missing')
    ramps = [node for node in mat.node_tree.nodes if node.bl_idname == 'ShaderNodeValToRGB'
             and node.get('qc_role') == 'color_ramp']
    if len(ramps) != 1:
        raise ValueError('QC scalar material has no unique color ramp')
    return mat, ramps[0]


class QCBLENDER_OT_color_palette(bpy.types.Operator):
    bl_idname = 'qcblender.color_palette'
    bl_label = 'Set QC Scalar Palette'
    bl_description = 'Apply the selected three-color palette to the active scalar-mapping material; all views sharing that material use the updated colors'
    bl_options = {'REGISTER', 'UNDO'}

    palette: EnumProperty(items=[(key, key, '') for key in PALETTES])

    @classmethod
    def poll(cls, context):
        return context.object is not None and bool(context.object.get('qc_color_source'))

    def execute(self, context):
        try:
            mat, ramp = _mapped_material(context.object)
            elements = sorted(ramp.color_ramp.elements, key=lambda element: element.position)
            if len(elements) != 3:
                raise ValueError('The color ramp was customized; keep editing it directly')
            for element, position, color in zip(elements, (0., .5, 1.), PALETTES[self.palette]):
                element.position, element.color = position, color
            mat['qc_palette'] = self.palette
        except (ValueError, KeyError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_PT_palette(bpy.types.Panel):
    bl_label = 'QCBlender · Scalar Palettes'
    bl_idname = 'QCBLENDER_PT_palette'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'material'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        if context.object is None or not context.object.get('qc_color_source'):
            return False
        try:
            _mapped_material(context.object)
            return True
        except ValueError:
            return False

    def draw(self, context):
        mat, ramp = _mapped_material(context.object)
        ui_layout(self.layout).label(text=mat.name, translate=False)
        grid = ui_layout(self.layout).grid_flow(columns=2, align=True)
        for key, title in (('RWB', 'Red White Blue'), ('BWR', 'Blue White Red'),
                           ('BCY', 'Blue Cyan Yellow'), ('GRAY', 'Grayscale')):
            grid.operator('qcblender.color_palette', text=title,
                         depress=mat.get('qc_palette', 'RWB') == key).palette = key
        ui_layout(self.layout).label(text='Edit color ramp details in the node material')


def _contour_defaults(obj):
    defaults = {'qc_contour_enabled': False, 'qc_contour_source': 'COLOR' if obj.get('qc_color_source') else 'GEOMETRY',
                'qc_contour_levels': '', 'qc_contour_width': .02,
                'qc_contour_color': (.02, .02, .02, 1.), 'qc_contour_labels': False}
    for key, value in defaults.items():
        if key not in obj:
            obj[key] = value
    obj.id_properties_ui('qc_contour_width').update(min=.001, soft_max=.2)
    obj.id_properties_ui('qc_contour_color').update(subtype='COLOR', min=0., max=1.)


def _carrier(obj):
    name = obj.get('qc_contour_child')
    child = bpy.data.objects.get(name) if name else None
    if child is not None and child.parent == obj and 'qc_contour_owner' in child:
        return child
    return next((item for item in obj.children if 'qc_contour_owner' in item), None)


def _contour_parts(carrier):
    return (carrier, *(child for child in carrier.children if child.get('qc_contour_label')))


def _original_visibility(part):
    return (bool(part.get('qc_contour_restore_viewport',
                          part.get('qc_layer_restore_viewport', part.hide_get()))),
            bool(part.get('qc_contour_restore_render',
                          part.get('qc_layer_restore_render', part.hide_render))))


def _save_visibility(part):
    if 'qc_contour_restore_viewport' not in part:
        part['qc_contour_restore_viewport'] = part.get('qc_layer_restore_viewport', part.hide_get())
        part['qc_contour_restore_render'] = part.get('qc_layer_restore_render', part.hide_render)


def _hide_contours(obj):
    from .layers import sync_chart_children

    carrier = _carrier(obj)
    if carrier:
        for part in _contour_parts(carrier):
            _save_visibility(part)
            part.hide_set(True)
            part.hide_render = True
        sync_chart_children(obj)


def _restore_contours(obj, identity):
    from .layers import sync_chart_children

    carrier = _carrier(obj)
    if carrier is None or carrier.get('qc_contour_identity') != identity:
        return
    if 'qc_contour_restore_viewport' in carrier:
        carrier.hide_set(bool(carrier['qc_contour_restore_viewport']))
        carrier.hide_render = bool(carrier['qc_contour_restore_render'])
        del carrier['qc_contour_restore_viewport']
        del carrier['qc_contour_restore_render']
    parent_hidden = carrier.hide_get(), carrier.hide_render
    for label in _contour_parts(carrier)[1:]:
        if any(parent_hidden):
            _save_visibility(label)
            original = _original_visibility(label)
            label.hide_set(original[0] or parent_hidden[0])
            label.hide_render = original[1] or parent_hidden[1]
        elif 'qc_contour_restore_viewport' in label:
            label.hide_set(bool(label['qc_contour_restore_viewport']))
            label.hide_render = bool(label['qc_contour_restore_render'])
            del label['qc_contour_restore_viewport']
            del label['qc_contour_restore_render']
    sync_chart_children(obj)


def cleanup_contours(obj):
    """Lifecycle hook for deleting a view or replacing its contour overlay."""
    for child in tuple(item for item in obj.children if 'qc_contour_owner' in item):
        for label in tuple(child.children):
            if not label.get('qc_contour_label'):
                world = label.matrix_world.copy()
                label.parent = obj
                label.matrix_world = world
                continue
            data = label.data
            bpy.data.objects.remove(label, do_unlink=True)
            if data.users == 0:
                bpy.data.curves.remove(data)
        curve = child.data
        materials = list(curve.materials)
        bpy.data.objects.remove(child, do_unlink=True)
        if curve.users == 0:
            bpy.data.curves.remove(curve)
        for mat in materials:
            if mat.users == 0:
                bpy.data.materials.remove(mat)
    if 'qc_contour_child' in obj:
        del obj['qc_contour_child']


def copy_contour_settings(source, target):
    """Lifecycle hook: copied views build their own overlay from their bound field."""
    cleanup_contours(target)
    for key in ('qc_contour_enabled', 'qc_contour_source', 'qc_contour_levels',
                'qc_contour_width', 'qc_contour_color', 'qc_contour_labels'):
        if key in source:
            target[key] = source[key]
    for key in ('qc_contour_child', 'qc_contour_identity'):
        if key in target:
            del target[key]


def _state(obj):
    """Read only saved Blender properties and graph sockets; never load arrays."""
    if obj.get('qc_view_kind') != 'slice' or not obj.get('qc_contour_enabled'):
        raise ValueError('Enable contours on a QC slice')
    role = obj.get('qc_contour_source', 'COLOR')
    if role == 'COLOR':
        from .source_browser import color_mapping
        if not obj.get('qc_color_source'):
            raise ValueError('This slice has no bound color field')
        source = node_socket(color_mapping(obj)[0].inputs, 'Object').default_value
        recorded = json.loads(obj['qc_color_source'])
        field = json.loads(source.get('qc_field') or '{}') if source is not None else {}
        if not isinstance(recorded, dict) or not isinstance(field, dict):
            raise ValueError('Bound color field record is invalid')
        field_identity = {key: field.get(key) for key in
                          ('array', 'quantity', 'unit', 'orbital', 'spin', 'source_number')}
        if (source is None or source.get('qc_source_sha256') != recorded.get('source')
                or recorded.get('field_dataset_sha256', source.get('qc_dataset_sha256'))
                != source.get('qc_dataset_sha256')
                or recorded.get('field') and recorded['field'] != field_identity
                or any(field.get(key) != recorded.get(key) for key in ('quantity', 'unit'))):
            raise ValueError('Bound color field changed')
    elif role == 'GEOMETRY':
        source = obj.qc_settings.volume
        if (source is None or source.get('qc_field') != obj.get('qc_field')
                or source.get('qc_source_sha256') != obj.get('qc_source_sha256')):
            raise ValueError('Bound geometry field changed')
    else:
        raise ValueError('Choose the geometry or color field')
    if source is None or not source.get('qc_field') or not source.get('qc_dataset_sha256'):
        raise ValueError('Contour field binding is missing')
    modifier = view_modifier(obj)
    items = {socket_name(item): item.identifier for item in modifier.node_group.interface.items_tree
             if item.item_type == 'SOCKET' and item.in_out == 'INPUT'}
    controls = {name: modifier[items[name]] for name in ('Center', 'Rotation', 'Width', 'Height', 'Resolution')}
    center = Vector(controls['Center'])
    rotation = Euler(controls['Rotation'], 'XYZ').to_matrix()
    width, height, resolution = float(controls['Width']), float(controls['Height']), int(controls['Resolution'])
    if (not math.isfinite(width) or not math.isfinite(height)
            or width <= 0 or height <= 0 or not 2 <= resolution <= 1001):
        raise ValueError('Slice size and resolution must be positive')
    local_origin = center + rotation @ Vector((-width/2, -height/2, 0.))
    local_u, local_v = rotation @ Vector((width, 0., 0.)), rotation @ Vector((0., height, 0.))
    inverse = source.matrix_world.inverted()
    linear = inverse.to_3x3() @ obj.matrix_world.to_3x3()
    plane = {'origin': list(inverse @ (obj.matrix_world @ local_origin)),
             'axis_u': list(linear @ local_u), 'axis_v': list(linear @ local_v),
             'resolution': resolution}
    levels = obj.get('qc_contour_levels', '')
    if not isinstance(levels, str):
        raise ValueError('Contour levels must be a string of numbers')
    if not levels.strip():
        from .source_browser import color_mapping
        try:
            mapped_source = node_socket(color_mapping(obj)[0].inputs, 'Object').default_value
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError('Automatic contours need a supported scalar display range') from error
        if mapped_source != source:
            raise ValueError('Set explicit contour levels when geometry and color fields differ')
        names = ('Color Minimum', 'Color Center', 'Color Maximum')
        if any(name not in items or items[name] not in modifier for name in names):
            raise ValueError('The scalar display range is missing from this slice')
        minimum, midpoint, maximum = (float(modifier[items[name]]) for name in names)
        if not all(math.isfinite(value) for value in (minimum, midpoint, maximum)) or not minimum < midpoint < maximum:
            raise ValueError('Scalar display range must be finite and increasing')
        plane['mapping_range'] = {'minimum': minimum, 'center': midpoint, 'maximum': maximum}
    settings = {key: obj.get(key) for key in ('qc_contour_source', 'qc_contour_levels',
                'qc_contour_width', 'qc_contour_color', 'qc_contour_labels')}
    settings['qc_contour_color'] = list(settings['qc_contour_color'])
    if (not math.isfinite(float(settings['qc_contour_width'])) or float(settings['qc_contour_width']) <= 0
            or len(settings['qc_contour_color']) != 4
            or any(not math.isfinite(float(value)) or not 0 <= float(value) <= 1
                   for value in settings['qc_contour_color'])):
        raise ValueError('Contour width and RGBA color must be valid')
    binding = {'target_name': obj.name, 'target_dataset': obj.get('qc_dataset_sha256'),
               'source_name': source.name, 'source_dataset': source['qc_dataset_sha256'],
               'field': source['qc_field'], 'plane': plane, 'settings': settings,
               'target_matrix': [list(row) for row in obj.matrix_world],
               'source_matrix': [list(row) for row in source.matrix_world]}
    identity = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    return source, plane, identity


def _draw_contours(target, source, plane, report):
    from .views import material

    curve = bpy.data.curves.new('QC slice contours', 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = float(target['qc_contour_width'])
    curve.bevel_resolution = 2
    color = tuple(target['qc_contour_color'])
    curve.materials.append(material('QC slice contour', color))
    longest = []
    for record in report['paths']:
        lines = record['lines']
        for line in lines:
            if len(line) < 2:
                continue
            spline = curve.splines.new('POLY')
            spline.points.add(len(line)-1)
            for point, xyz in zip(spline.points, line):
                point.co = (*xyz, 1.)
        if lines:
            longest.append((record['level'], max(lines, key=len)))
    carrier = bpy.data.objects.new('QC slice contours', curve)
    bpy.context.collection.objects.link(carrier)
    carrier.parent = target
    carrier.matrix_world = source.matrix_world.copy()
    carrier['qc_contour_owner'] = target.name
    carrier['qc_contour_identity'] = report['identity']
    if target.get('qc_contour_labels'):
        u = Vector(plane['axis_u']).normalized()
        v = Vector(plane['axis_v'])
        v = (v - u * u.dot(v)).normalized()
        normal = u.cross(v)
        orientation = Matrix((u, v, normal)).transposed().to_euler()
        label_offset = normal * max(.002, min(.03, curve.bevel_depth))
        unit = json.loads(source['qc_field'])['unit']
        for level, line in longest:
            font = bpy.data.curves.new('QC contour label', 'FONT')
            font.body, font.size = f'{level:.4g} {unit}', .16
            font.materials.append(curve.materials[0])
            label = bpy.data.objects.new('QC contour label', font)
            bpy.context.collection.objects.link(label)
            label.parent = carrier
            label.location = Vector(line[len(line)//2]) + label_offset
            label.rotation_euler = orientation
            label['qc_contour_label'] = True
            label['qc_contour_level'] = float(level)
    return carrier


class QCBLENDER_OT_toggle_contours(bpy.types.Operator):
    bl_idname = 'qcblender.toggle_contours'
    bl_label = 'Enable or Disable QC Contours'
    bl_description = 'Enable or hide contour geometry on the active QC slice; contour levels and the selected geometry or color field are configured on this slice'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def description(cls, context, properties):
        from ..i18n import tip
        messages = {
            'enabled': 'Hide the active slice contours and their labels while keeping their configuration available for later display',
            'disabled': 'Enable contour display on the active QC slice; existing matching contours are restored and changed settings require an update',
        }
        obj = getattr(context, 'object', None)
        enabled = obj is not None and bool(obj.get('qc_contour_enabled'))
        return tip(messages['enabled' if enabled else 'disabled'])

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.get('qc_view_kind') == 'slice'

    def execute(self, context):
        obj = context.object
        _contour_defaults(obj)
        obj['qc_contour_enabled'] = not obj['qc_contour_enabled']
        if not obj['qc_contour_enabled']:
            _hide_contours(obj)
        else:
            child = _carrier(obj)
            if child is not None:
                try:
                    _, _, identity = _state(obj)
                except (ValueError, KeyError, TypeError):
                    pass
                else:
                    if identity == child.get('qc_contour_identity'):
                        _restore_contours(obj, identity)
        return {'FINISHED'}


class QCBLENDER_OT_update_contours(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.update_contours'
    bl_label = 'Update QC Slice Contours'
    bl_description = 'Resample the active QC slice and rebuild its contours from the selected field and levels; enable contours first and press Esc to cancel calculation'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.get('qc_view_kind') == 'slice'

    def begin(self, context):
        from .jobs import Job
        from .source_browser import mapped_field, read_metadata

        self._target = context.object
        source, self._plane, self._identity = _state(self._target)
        if self._target.as_pointer() in _pending:
            raise ValueError('Contour update is already running for this slice')
        if self._target.get('qc_contour_source') == 'COLOR':
            if mapped_field(self._target)[0] != source:
                raise ValueError('Bound color field changed')
        else:
            read_metadata(source)
        self._source = source
        self._target_pointer = self._target.as_pointer()
        self._target_name = self._target.name
        self._source_pointer = source.as_pointer()
        _hide_contours(self._target)
        self._target['qc_contour_status'] = 'Updating contours'
        job = Job('contours', dataset=bpy.path.abspath(source['qc_dataset']),
                  dataset_sha256=source['qc_dataset_sha256'], field=json.loads(source['qc_field']),
                  plane=self._plane, levels=self._target.get('qc_contour_levels', ''),
                  mapping_range=self._plane.get('mapping_range'),
                  identity=self._identity)
        _pending[self._target.as_pointer()] = self._identity
        _blocked.pop(self._target.as_pointer(), None)
        return job

    def accept(self, context, report):
        pointer = self._target_pointer
        _pending.pop(pointer, None)
        target = bpy.data.objects.get(self._target_name)
        if target is None or target.as_pointer() != pointer:
            return
        source, plane, current = _state(target)
        if (pointer != self._target_pointer or source.as_pointer() != self._source_pointer
                or current != self._identity or report['identity'] != self._identity):
            _hide_contours(target)
            return
        path = Path(bpy.path.abspath(self._source['qc_dataset'])) / 'manifest.json'
        if hashlib.sha256(path.read_bytes()).hexdigest() != self._source['qc_dataset_sha256']:
            raise ValueError('Contour dataset changed before attachment')
        previous = _carrier(target)
        carrier_visibility = _original_visibility(previous) if previous else (False, False)
        label_visibility = {}
        if previous:
            for label in previous.children:
                if label.get('qc_contour_label'):
                    visibility = _original_visibility(label)
                    label_visibility[label.data.body] = visibility
                    if 'qc_contour_level' in label:
                        label_visibility[float(label['qc_contour_level'])] = visibility
        cleanup_contours(target)
        carrier = _draw_contours(target, self._source, plane, report)
        carrier.hide_set(carrier_visibility[0])
        carrier.hide_render = carrier_visibility[1]
        for label in carrier.children:
            if label.get('qc_contour_label'):
                visibility = label_visibility.get(float(label['qc_contour_level']),
                                                  label_visibility.get(label.data.body, (False, False)))
                label.hide_set(visibility[0])
                label.hide_render = visibility[1]
        target['qc_contour_child'] = carrier.name
        target['qc_contour_identity'] = self._identity
        _restore_contours(target, self._identity)
        target['qc_contour_status'] = (
            f"{len(report['levels'])} levels; {report['valid_count']}/{report['sample_count']} valid samples")
        self.report({'INFO'}, iface('Updated {value0} contour levels', value0=len(report['levels'])))

    def cancel(self, context):
        if hasattr(self, '_target_pointer'):
            pointer = self._target_pointer
            _pending.pop(pointer, None)
            _blocked[pointer] = getattr(self, '_identity', '')
            target = bpy.data.objects.get(self._target_name)
            if target is not None and target.as_pointer() == pointer:
                target['qc_contour_status'] = 'Contour update cancelled or failed'
        super().cancel(context)


class QCBLENDER_PT_contours(bpy.types.Panel):
    bl_label = 'Slice Contours'
    bl_idname = 'QCBLENDER_PT_contours'
    bl_parent_id = 'QCBLENDER_PT_object'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'object'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.get('qc_view_kind') == 'slice'

    def draw(self, context):
        obj = context.object
        layout = ui_layout(self.layout)
        layout.operator('qcblender.toggle_contours',
                        text='Disable Contours' if obj.get('qc_contour_enabled') else 'Enable Contours')
        if not obj.get('qc_contour_enabled'):
            return
        for key, label in (('qc_contour_levels', 'Levels (empty: 9 automatic levels)'),
                           ('qc_contour_width', 'Line Width [layout units]'), ('qc_contour_color', 'Line Color'),
                           ('qc_contour_labels', 'Value Labels')):
            layout.prop(obj, f'["{key}"]', text=label)
        row = layout.row(align=True)
        for role, title in (('COLOR', 'Bound Color Field'), ('GEOMETRY', 'Geometry Field')):
            sub = row.row(align=True)
            sub.enabled = role != 'COLOR' or bool(obj.get('qc_color_source'))
            button = sub.operator('qcblender.contour_source', text=title,
                                  depress=obj.get('qc_contour_source') == role)
            button.role = role
        layout.operator('qcblender.update_contours', text='Update Contours')
        if obj.get('qc_contour_status'):
            layout.label(text=error_text(obj['qc_contour_status']))


class QCBLENDER_OT_contour_source(bpy.types.Operator):
    bl_idname = 'qcblender.contour_source'
    bl_label = 'Choose QC Contour Field'
    bl_description = 'Choose whether the active slice contours represent the geometry field or its bound color field; existing contours are hidden until refreshed'
    bl_options = {'REGISTER', 'UNDO'}

    role: EnumProperty(items=[('COLOR', 'Color field', ''), ('GEOMETRY', 'Geometry field', '')])

    @classmethod
    def description(cls, context, properties):
        from ..i18n import tip
        messages = {
            'GEOMETRY': 'Use the active slice geometry field for contour values; hide the existing contours until they are rebuilt for this source',
            'COLOR': 'Use the active slice bound color field for contour values; a color-field binding is required and existing contours are hidden until rebuilt',
        }
        return tip(messages.get(getattr(properties, 'role', None), cls.bl_description))

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.get('qc_view_kind') == 'slice'

    def execute(self, context):
        if self.role == 'COLOR' and not context.object.get('qc_color_source'):
            self.report({'ERROR'}, error_text('No bound color field is available'))
            return {'CANCELLED'}
        context.object['qc_contour_source'] = self.role
        _hide_contours(context.object)
        return {'FINISHED'}


def _watch_contours():
    from .layers import sync_chart_children

    # Child visibility uses the current view layer's implicit hide_get/hide_set.
    for obj in bpy.context.view_layer.objects:
        if obj.get('qc_view_kind') in ('slice', 'profile', 'analysis'):
            sync_chart_children(obj)
        if obj.get('qc_view_kind') != 'slice' or not obj.get('qc_contour_enabled'):
            continue
        pointer = obj.as_pointer()
        try:
            _, _, identity = _state(obj)
        except (ValueError, KeyError, TypeError, ReferenceError) as error:
            _hide_contours(obj)
            status = f"Contour unavailable: {str(error) or type(error).__name__}"
            if obj.get('qc_contour_status') != status:
                obj['qc_contour_status'] = status
            continue
        child = _carrier(obj)
        if (identity == obj.get('qc_contour_identity') and child is not None
                and child.get('qc_contour_identity') == identity):
            _restore_contours(obj, identity)
            if obj.get('qc_contour_status', '').startswith('Contour unavailable:'):
                obj['qc_contour_status'] = 'Contours up to date'
            continue
        _hide_contours(obj)
        if pointer in _pending or _blocked.get(pointer) == identity:
            continue
        attempted = False
        for window in bpy.context.window_manager.windows:
            area = next((area for area in window.screen.areas if area.type == 'VIEW_3D'), None)
            if area is None:
                continue
            region = next((region for region in area.regions if region.type == 'WINDOW'), None)
            if region is None:
                continue
            attempted = True
            try:
                with bpy.context.temp_override(window=window, area=area, region=region,
                                               object=obj, active_object=obj):
                    result = bpy.ops.qcblender.update_contours('EXEC_DEFAULT')
            except (RuntimeError, ValueError):
                continue
            if 'RUNNING_MODAL' in result:
                break
        else:
            if attempted:
                _blocked[pointer] = identity
    return .5


@persistent
def _on_load(_):
    _pending.clear()
    _blocked.clear()


def register():
    if not bpy.app.timers.is_registered(_watch_contours):
        bpy.app.timers.register(_watch_contours, first_interval=.5, persistent=True)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister():
    if bpy.app.timers.is_registered(_watch_contours):
        bpy.app.timers.unregister(_watch_contours)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    _pending.clear()
    _blocked.clear()
