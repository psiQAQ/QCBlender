"""Independent PNG/vibration output using Blender's own render and movie codec."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..data import load_dataset
from ..geometry_comparison import mode_identity, vibration_cycle
from ..i18n import error_text, ui_layout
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
    """Render with copied settings; preserve even unset/invalid native enum values."""
    output_scene = scene.copy()
    frame, subframe = scene.frame_current, scene.frame_subframe
    annotations = [(obj, obj.hide_render) for obj in scene.objects if obj.get('qc_annotation')]
    try:
        yield output_scene
    finally:
        for obj, hidden in annotations:
            obj.hide_render = hidden
        bpy.data.scenes.remove(output_scene)
        scene.frame_set(frame, subframe=subframe)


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
                 transparent=False, include_annotations=True, caption='', frame_count=48, fps=24):
    """Synchronously export into a new directory, restoring scene state even on failure.

    Use the existing scene camera, lighting and render engine. H.264 MP4 has no
    alpha channel. Failed/partial outputs remain with an explicit failure record.
    """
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
        with temporary_media_settings(scene) as output_scene:
            render = output_scene.render
            render.resolution_x, render.resolution_y, render.resolution_percentage = width, height, 100
            render.film_transparent = transparent
            render.use_file_extension, render.use_sequencer = True, False
            # Change the format before setting its constrained color/depth enums
            # (e.g. OpenEXR does not accept an 8-bit depth).
            if hasattr(render.image_settings, 'media_type'):
                render.image_settings.media_type = 'VIDEO' if kind == 'VIBRATION_MP4' else 'IMAGE'
            render.image_settings.file_format = 'FFMPEG' if kind == 'VIBRATION_MP4' else 'PNG'
            render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
            render.image_settings.color_depth = '8'
            if not include_annotations:
                for item in scene.objects:
                    if item.get('qc_annotation'):
                        item.hide_render = True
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
                report['cycle'] = set_single_cycle(output_scene, obj, frame_count=frame_count, fps=fps, record=False)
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
    bl_label = 'Export 3D Image or Vibration'
    bl_description = 'Render from the existing camera to a new output folder; export PNG, one vibration PNG sequence or native H.264 MP4, then restore scene output and mode settings'
    output_directory: StringProperty(name='New output folder', subtype='DIR_PATH')
    kind: EnumProperty(name='Output', items=[('STILL_PNG', '3D PNG', ''),
        ('VIBRATION_PNG', 'Vibration PNG sequence', ''), ('VIBRATION_MP4', 'Vibration MP4', '')])
    width: IntProperty(name='Width (pixels)', default=1920, min=1, max=65536)
    height: IntProperty(name='Height (pixels)', default=1080, min=1, max=65536)
    transparent: BoolProperty(name='Transparent background (PNG)', default=False)
    annotations: BoolProperty(name='Include visible QC annotations', default=True)
    caption: StringProperty(name='Caption (optional)')
    frames: IntProperty(name='Frames per vibration cycle', default=48, min=4, max=10000)
    fps: IntProperty(name='Display frames per second', default=24, min=1, max=240)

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
        if self.kind != 'STILL_PNG':
            layout.prop(self, 'frames')
            layout.prop(self, 'fps')
        layout.label(text='Uses existing scene camera and lighting; restores output settings')

    def execute(self, context):
        try:
            if not self.output_directory.strip():
                raise ValueError('Choose a new output folder')
            export_media(context.scene, bpy.path.abspath(self.output_directory), kind=self.kind, obj=context.view_layer.objects.active,
                         width=self.width, height=self.height, transparent=self.transparent,
                         include_annotations=self.annotations, caption=self.caption, frame_count=self.frames, fps=self.fps)
        except (ValueError, OSError, KeyError, RuntimeError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Media exported; scene output settings restored')
        return {'FINISHED'}


class QCBLENDER_PT_media_export(bpy.types.Panel):
    bl_label = 'Image and Vibration Output'
    bl_idname = 'QCBLENDER_PT_media_export'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'render'

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.operator('qcblender.export_media')
        layout.operator('qcblender.single_vibration_cycle')
        layout.label(text='PNG / PNG sequence / MP4 (native Blender codec)')
