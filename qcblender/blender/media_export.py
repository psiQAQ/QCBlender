"""Independent PNG/vibration output using Blender's own render and movie codec."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..data import load_dataset
from ..geometry_comparison import (camera_bounds_check, camera_fit_plan, mode_identity, vibration_camera_bounds, vibration_cycle)
from ..i18n import error_text, iface, ui_layout
from ..output_presets import output_plan
from .graph import view_modifier
from .node_identity import socket_name
from .output_settings import _has, _resolve, _settings, _write_settings


MEDIA_PATHS = ('render.filepath', 'render.use_file_extension', 'render.fps', 'render.fps_base',
               'render.image_settings.media_type',
               'render.use_sequencer', 'frame_start', 'frame_end', 'frame_step',
               'render.ffmpeg.format', 'render.ffmpeg.codec', 'render.ffmpeg.audio_codec',
               'render.ffmpeg.constant_rate_factor', 'render.ffmpeg.ffmpeg_preset',
               'render.use_stamp', 'render.use_stamp_note', 'render.stamp_note_text')
STAMP_FLAGS = ('date', 'time', 'render_time', 'frame', 'frame_range', 'memory', 'hostname',
               'camera', 'lens', 'scene', 'marker', 'filename', 'sequencer_strip')


@contextmanager
def temporary_media_settings(scene):
    """Copy render settings and freeze an independent evaluated camera for output."""
    output_scene = scene.copy()
    frame, subframe = scene.frame_current, scene.frame_subframe
    annotations = [(obj, obj.hide_render) for obj in scene.objects if obj.get('qc_annotation')]
    camera, camera_data = None, None
    try:
        if scene.camera is not None:
            evaluated = scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
            camera = scene.camera.copy()
            camera_data = evaluated.data.copy()
            camera.data = camera_data
            camera.animation_data_clear()
            camera_data.animation_data_clear()
            camera.constraints.clear()
            camera.parent = None
            camera.matrix_world = evaluated.matrix_world.copy()
            output_scene.collection.objects.link(camera)
            output_scene.camera = camera
        yield output_scene
    finally:
        for obj, hidden in annotations:
            obj.hide_render = hidden
        bpy.data.scenes.remove(output_scene)
        if camera is not None:
            bpy.data.objects.remove(camera, do_unlink=True)
        if camera_data is not None and camera_data.users == 0:
            bpy.data.cameras.remove(camera_data)
        scene.frame_set(frame, subframe=subframe)


def _camera_record(camera):
    return dict(name=camera.name, type=camera.data.type,
                matrix_world=[list(row) for row in camera.matrix_world],
                ortho_scale=float(camera.data.ortho_scale), lens_mm=float(camera.data.lens),
                clip_start=float(camera.data.clip_start), clip_end=float(camera.data.clip_end))


def _camera_frame(scene, camera, width, height):
    # Native projection includes export aspect, pixel aspect, lens shift and sensor fit.
    matrix = camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=width, y=height,
                                      scale_x=scene.render.pixel_aspect_x, scale_y=scene.render.pixel_aspect_y)
    inverse = matrix.inverted()
    result = []
    for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
        point = inverse @ Vector((x, y, -1, 1))
        result.append(list(point.xyz / point.w))
    return np.asarray(result)


def _vibration_bounds(scene, obj, camera):
    from .geometry import current_geometry
    data = load_dataset(bpy.path.abspath(obj['qc_dataset']))
    positions, _ = current_geometry(obj, data)
    index = obj.qc_settings.active_mode
    mode_identity(data, index)
    if obj.get('qc_mode_index') != index:
        raise ValueError('Selected vibration differs from its displayed displacement')
    modifier, controls = _mode_controls(obj)
    amplitude = float(modifier[controls['Amplitude (angstrom)']])
    values = {socket_name(item, modifier.node_group): modifier.get(item.identifier, getattr(item, 'default_value', None))
              for item in modifier.node_group.interface.items_tree
              if item.item_type == 'SOCKET' and item.in_out == 'INPUT'}
    style = int(values['Style (0 ball-stick, 1 space-fill, 2 bonds)'])
    if style == 1:
        attr = obj.data.attributes['qc_vdw_radius']
        radii = np.asarray([item.value for item in attr.data]) * float(values['VDW Scale'])
    else:
        radius = float(values['Bond Radius'])
        if style != 2:
            radius = max(radius, float(values['Atom Radius']))
        radii = np.full(len(positions), radius)
    equilibrium = np.asarray([list(item.vector) for item in obj.data.attributes['qc_equilibrium_position'].data])
    displacement = data.arrays['mode_display_displacements'][index]
    displayed = np.asarray([list(item.vector) for item in obj.data.attributes['qc_mode_displacement'].data])
    if not np.allclose(displayed, displacement, atol=1e-6, rtol=1e-6):
        raise ValueError('Displayed vibration displacement differs from its selected source mode')
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return vibration_camera_bounds(equilibrium, displacement, amplitude, radii,
                                   evaluated.matrix_world, camera.matrix_world.normalized())


def check_vibration_framing(scene, obj, *, width=None, height=None, camera=None):
    """Read-only full cycle, including visible vectors, labels and legends."""
    from .camera_layout import display_objects, source_motion, visible_points
    if scene.camera is None:
        raise ValueError('Choose a scene camera before exporting')
    camera = camera if camera is not None else scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
    width = scene.render.resolution_x if width is None else width
    height = scene.render.resolution_y if height is None else height
    frame = _camera_frame(scene, camera, width, height)
    bounds = _vibration_bounds(scene, obj, camera)
    result = camera_bounds_check(bounds, camera.data.type, frame, camera.data.clip_start, camera.data.clip_end)
    envelope, _ = source_motion(obj, 'VIBRATION')
    groups = [('source motion envelope', envelope)]
    for item in display_objects(bpy.context, [obj]):
        if item.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'VOLUME', 'META'):
            groups.append((item.name, visible_points(item, bpy.context.evaluated_depsgraph_get())))
    inverse = np.asarray(camera.matrix_world.normalized().inverted())
    outside = []
    for name, points in groups:
        if not len(points):
            continue
        local = np.asarray(points) @ inverse[:3, :3].T + inverse[:3, 3]
        check = camera_bounds_check(local.reshape(1, 1, -1, 3), camera.data.type, frame,
                                    camera.data.clip_start, camera.data.clip_end)
        if not check['fits']:
            outside.append(name)
    result.update(fits=result['fits'] and not outside, outside_objects=outside)
    result['status'] = 'Passed' if result['fits'] else 'Warning'
    result.update(resolution=[width, height], camera=_camera_record(camera),
                  scope='full source cycle, visible arrows, auxiliary geometry, labels and legends')
    return result


def _fit_vibration_camera(scene, obj, width, height):
    """Fit only the independent, unconstrained output camera, then verify it."""
    from .camera_layout import arrange_camera
    camera = scene.camera
    arrange_camera(bpy.context, [obj], motion='VIBRATION', owned_camera=True, remember=False)
    result = check_vibration_framing(scene, obj, width=width, height=height, camera=camera)
    return result


def _mode_controls(obj):
    modifier = view_modifier(obj)
    sockets = {socket_name(item, modifier.node_group): item.identifier for item in modifier.node_group.interface.items_tree
               if item.item_type == 'SOCKET' and item.in_out == 'INPUT'}
    names = ('Animate', 'Phase', 'Cycles per second')
    if any(name not in sockets for name in names):
        raise ValueError('The selected atom view has no complete vibration controls')
    return modifier, {name: sockets[name] for name in (*names, 'Amplitude (angstrom)') if name in sockets}


def set_single_cycle(scene, obj, *, frame_count=48, fps=24, start_frame=1, record=True):
    """Set one visualization cycle; the final duplicated phase is excluded."""
    plan = vibration_cycle(frame_count, fps, start_frame)
    data = load_dataset(bpy.path.abspath(obj['qc_dataset']))
    identity = mode_identity(data, obj.qc_settings.active_mode)
    animation = obj.animation_data
    if animation is not None and (animation.action is not None or len(animation.drivers)):
        raise ValueError('Vibration cycle controls require a view without existing object animation/drivers; use a separate view')
    modifier, controls = _mode_controls(obj)
    scene.render.fps, scene.render.fps_base = fps, 1.
    scene.frame_start, scene.frame_end, scene.frame_step = plan['frame_start'], plan['frame_end'], 1
    modifier[controls['Animate']] = True
    modifier[controls['Cycles per second']] = plan['cycles_per_second']
    modifier[controls['Phase']] = plan['phase_offset_radian']
    obj.update_tag()
    scene.frame_set(start_frame)
    plan.update(mode=identity, source=data.metadata['source'], selected_job=data.metadata.get('selected_job'))
    plan['amplitude_angstrom'] = (float(modifier[controls['Amplitude (angstrom)']])
                                 if 'Amplitude (angstrom)' in controls else None)
    if record:
        obj['qc_vibration_cycle'] = json.dumps(plan)
    return plan


def export_media(scene, output_directory, *, kind='STILL_PNG', obj=None, width=1920, height=1080,
                 transparent=False, include_annotations=True, caption='', frame_count=48, fps=24, fit_camera_margin=False,
                 first_step=1, last_step=0, step_hold=4):
    """Synchronously export into a new directory, restoring scene state even on failure.

    Use the existing scene camera, lighting and render engine. H.264 MP4 has no
    alpha channel. Failed/partial outputs remain with an explicit failure record.
    """
    if kind in ('IRC_PNG', 'IRC_MP4'):
        from .irc_media import export_irc
        return export_irc(scene, output_directory, kind=kind, obj=obj, width=width, height=height,
            transparent=transparent, include_annotations=include_annotations, caption=caption,
            first=first_step, last=last_step, hold=step_hold, fps=fps, fit_camera_margin=fit_camera_margin)
    if kind not in ('STILL_PNG', 'VIBRATION_PNG', 'VIBRATION_MP4'):
        raise ValueError('Choose static PNG, vibration PNG sequence or vibration MP4')
    output_plan(resolution_x=width, resolution_y=height, background='TRANSPARENT' if transparent else 'WHITE')
    if scene.camera is None or scene.camera.type != 'CAMERA':
        raise ValueError('Choose a scene camera before exporting')
    if kind == 'VIBRATION_MP4':
        if transparent:
            raise ValueError('H.264 MP4 cannot retain transparency; use a PNG sequence for alpha')
        if width % 2 or height % 2:
            raise ValueError('H.264 MP4 dimensions must be even numbers')
        if not getattr(bpy.app.build_options, 'codec_ffmpeg', False):
            raise ValueError('This Blender build has no native FFmpeg movie support; PNG sequence export is available')
    modifier, controls, previous = None, {}, {}
    if kind != 'STILL_PNG':
        if obj is None or obj.get('qc_view_kind') != 'atoms' or 'qc_mode_source_number' not in obj:
            raise ValueError('Select a bound vibrational atom view')
        vibration_cycle(frame_count, fps)
        modifier, controls = _mode_controls(obj)
        previous = {key: modifier[key] for key in controls.values()}
    directory = Path(output_directory).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=False)
    report = {'kind': kind, 'status': 'Failed', 'width': width, 'height': height,
              'transparent': transparent, 'include_annotations': include_annotations, 'caption': caption,
              'engine': scene.render.engine, 'camera': scene.camera.name,
              'created_utc': datetime.now(timezone.utc).isoformat(), 'files': []}
    report['views'] = [{'object': item.name, 'kind': item.get('qc_view_kind'),
                       'dataset_sha256': item.get('qc_dataset_sha256'),
                       'source_sha256': item.get('qc_source_sha256'),
                       'xyz_frame': item.get('qc_trajectory_frame'), 'irc_step': item.get('qc_irc_step'),
                       'optimization_step': item.get('qc_optimization_step')}
                      for item in scene.objects if item.get('qc_dataset') and not item.hide_render]
    from .trajectory_playback import stop_all_playback
    stop_all_playback('Stopped for independent render export')
    try:
        if kind == 'STILL_PNG':
            manager = temporary_media_settings(scene)
        else:
            from .display_scene import independent_display_scene
            manager = independent_display_scene(scene)
        with manager as output:
            output_scene, output_obj = (output, obj) if kind == 'STILL_PNG' else (output[0], output[1][obj])
            render = output_scene.render
            render.resolution_x, render.resolution_y, render.resolution_percentage = width, height, 100
            if not include_annotations:
                for item in output_scene.objects:
                    if item.get('qc_annotation'):
                        item.hide_render = True
            if kind != 'STILL_PNG':
                before = check_vibration_framing(output_scene, output_obj, width=width, height=height, camera=output_scene.camera)
                report['framing'] = dict(before=before, fit_requested=bool(fit_camera_margin), adjusted=False, after=before)
                if fit_camera_margin and not before['fits']:
                    report['framing']['after'] = None
                    try:
                        report['framing']['after'] = _fit_vibration_camera(output_scene, output_obj, width, height)
                    finally:
                        report['framing']['camera_after'] = _camera_record(output_scene.camera)
                        report['framing']['adjusted'] = report['framing']['camera_after'] != before['camera']
                    if not report['framing']['after']['fits']:
                        raise ValueError('Temporary camera fit did not include the complete vibration bounds')
                if not fit_camera_margin:
                    from .camera_layout import arrange_camera
                    arrange_camera(bpy.context, [output_obj], motion='VIBRATION', owned_camera=True, remember=False, fit=False)
            render.film_transparent = transparent
            render.use_file_extension, render.use_sequencer = True, False
            # Change the format before setting its constrained color/depth enums
            # (e.g. OpenEXR does not accept an 8-bit depth).
            if hasattr(render.image_settings, 'media_type'):
                render.image_settings.media_type = 'VIDEO' if kind == 'VIBRATION_MP4' else 'IMAGE'
            render.image_settings.file_format = 'FFMPEG' if kind == 'VIBRATION_MP4' else 'PNG'
            render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
            render.image_settings.color_depth = '8'
            render.use_stamp = bool(caption)
            render.use_stamp_note, render.stamp_note_text = bool(caption), caption
            if caption:
                for flag in STAMP_FLAGS:
                    path = 'render.use_stamp_' + flag
                    if _has(output_scene, path):
                        setattr(*_resolve(output_scene, path), False)
            if kind == 'STILL_PNG':
                render.image_settings.file_format = 'PNG'
                render.filepath = str(directory / 'render.png')
                status = bpy.ops.render.render(write_still=True, scene=output_scene.name)
            else:
                report['cycle'] = set_single_cycle(output_scene, output_obj, frame_count=frame_count, fps=fps, record=False)
                if kind == 'VIBRATION_PNG':
                    render.image_settings.file_format = 'PNG'
                    render.filepath = str(directory / 'frame-')
                else:
                    render.image_settings.file_format = 'FFMPEG'
                    render.image_settings.color_mode = 'RGB'
                    render.ffmpeg.format, render.ffmpeg.codec = 'MPEG4', 'H264'
                    render.ffmpeg.audio_codec = 'NONE'
                    render.ffmpeg.constant_rate_factor, render.ffmpeg.ffmpeg_preset = 'MEDIUM', 'GOOD'
                    render.filepath = str(directory / 'vibration.mp4')
                status = bpy.ops.render.render(animation=True, scene=output_scene.name)
            if status != {'FINISHED'}:
                raise RuntimeError('Blender render was cancelled or did not finish')
            files = sorted(p for p in directory.iterdir() if p.suffix.lower() in ('.png', '.mp4'))
            expected = frame_count if kind == 'VIBRATION_PNG' else 1
            if len(files) != expected or any(p.stat().st_size == 0 for p in files):
                raise RuntimeError('Render did not produce the expected complete nonempty output files')
            report.update(status='Passed', files=[p.name for p in files])
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        if modifier is not None:
            for key, value in previous.items():
                modifier[key] = value
            obj.update_tag()
            scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
        (directory / 'metadata.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    return report


class QCBLENDER_OT_single_vibration_cycle(bpy.types.Operator):
    bl_idname = 'qcblender.single_vibration_cycle'
    bl_label = 'Set One Vibration Cycle'
    bl_description = 'Set the timeline and mode display controls to one visualization cycle without a repeated endpoint; the speed is a display choice'
    bl_options = {'REGISTER', 'UNDO'}
    frames: IntProperty(name='Frames in one cycle', default=48, min=4, max=10000)
    fps: IntProperty(name='Display frames per second', default=24, min=1, max=240)

    @classmethod
    def poll(cls, context):
        obj = context.view_layer.objects.active
        return obj is not None and 'qc_mode_source_number' in obj

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        try:
            set_single_cycle(context.scene, context.view_layer.objects.active, frame_count=self.frames, fps=self.fps)
        except (ValueError, OSError, KeyError, RuntimeError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_export_media(bpy.types.Operator):
    bl_idname = 'qcblender.export_media'
    bl_label = 'Export 3D Image, Vibration or IRC'
    bl_description = 'Render PNG or native H.264 MP4 from the scene camera; use one vibration cycle or discrete IRC source steps and preserve the original scene'
    output_directory: StringProperty(name='New output folder', subtype='DIR_PATH')
    kind: EnumProperty(name='Output', items=[('STILL_PNG', '3D PNG', ''),
        ('VIBRATION_PNG', 'Vibration PNG sequence', ''), ('VIBRATION_MP4', 'Vibration MP4', ''),
        ('IRC_PNG', 'IRC PNG sequence', ''), ('IRC_MP4', 'IRC MP4', '')])
    width: IntProperty(name='Width (pixels)', default=1920, min=1, max=65536)
    height: IntProperty(name='Height (pixels)', default=1080, min=1, max=65536)
    transparent: BoolProperty(name='Transparent background (PNG)', default=False)
    annotations: BoolProperty(name='Include visible QC annotations', default=True)
    caption: StringProperty(name='Caption (optional)')
    frames: IntProperty(name='Frames per vibration cycle', default=48, min=4, max=10000)
    fps: IntProperty(name='Display frames per second', default=24, min=1, max=240)
    first_step: IntProperty(name='First source step', default=1, min=1)
    last_step: IntProperty(name='Last source step (0 = all)', default=0, min=0)
    step_hold: IntProperty(name='Display frames per source step', default=4, min=1, max=10000)
    fit_camera_margin: BoolProperty(name='Fit temporary camera to full motion and labels', default=False)

    def invoke(self, context, event):
        from ..data_export import default_output_directory
        import uuid
        self.output_directory = str(Path(default_output_directory(blend_filepath=bpy.data.filepath)) /
                                    ('qc-render-' + uuid.uuid4().hex[:8]))
        return context.window_manager.invoke_props_dialog(self, width=540)

    def draw(self, context):
        layout = ui_layout(self.layout)
        for key in ('output_directory', 'kind', 'width', 'height', 'transparent', 'annotations', 'caption'):
            layout.prop(self, key)
        if self.kind.startswith('IRC_'):
            for key in ('first_step', 'last_step', 'step_hold', 'fps', 'fit_camera_margin'):
                layout.prop(self, key)
            layout.label(text='Source steps only; display speed is not physical time')
        elif self.kind != 'STILL_PNG':
            layout.prop(self, 'frames')
            layout.prop(self, 'fps')
            layout.prop(self, 'fit_camera_margin')
            try:
                check = check_vibration_framing(context.scene, context.view_layer.objects.active, width=self.width, height=self.height)
                layout.label(text=iface('Camera framing check: Passed') if check['fits'] else
                             iface('Warning: motion or auxiliary objects leave camera frame'),
                             icon='CHECKMARK' if check['fits'] else 'ERROR')
            except (ValueError, KeyError, TypeError, RuntimeError, AttributeError) as error:
                layout.label(text=error_text(error), icon='ERROR')
        layout.label(text='Uses existing scene camera and lighting; restores output settings')

    def execute(self, context):
        try:
            if not self.output_directory.strip():
                raise ValueError('Choose a new output folder')
            export_media(context.scene, bpy.path.abspath(self.output_directory), kind=self.kind, obj=context.view_layer.objects.active,
                         width=self.width, height=self.height, transparent=self.transparent,
                         include_annotations=self.annotations, caption=self.caption, frame_count=self.frames, fps=self.fps,
                         fit_camera_margin=self.fit_camera_margin,
                         **(dict(first_step=self.first_step, last_step=self.last_step, step_hold=self.step_hold)
                            if self.kind.startswith('IRC_') else {}))
        except (ValueError, OSError, KeyError, RuntimeError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Media exported; scene output settings restored')
        return {'FINISHED'}


class QCBLENDER_PT_media_export(bpy.types.Panel):
    bl_label = 'Image, Vibration and IRC Output'
    bl_idname = 'QCBLENDER_PT_media_export'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'render'

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.operator('qcblender.export_media')
        layout.operator('qcblender.single_vibration_cycle')
        layout.label(text='PNG / PNG sequence / MP4 (native Blender codec)')
