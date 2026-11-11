"""Render discrete IRC source steps using independent display data."""
from datetime import datetime, timezone
import json
from pathlib import Path

import bpy

from ..linked_analysis import irc_frame_plan
from ..output_presets import output_plan
from .display_scene import independent_display_scene


def encode_steps(scene, directory, frames, width, height, fps):
    """Encode already color-managed PNGs without applying the source view twice."""
    encoding = bpy.data.scenes.new('QC IRC encoding')
    try:
        render = encoding.render
        render.resolution_x, render.resolution_y, render.resolution_percentage = width, height, 100
        render.pixel_aspect_x, render.pixel_aspect_y = scene.render.pixel_aspect_x, scene.render.pixel_aspect_y
        render.fps, render.fps_base = fps, 1.
        render.use_sequencer, render.use_compositing = True, False
        render.image_settings.media_type = 'VIDEO'
        render.image_settings.file_format, render.image_settings.color_mode = 'FFMPEG', 'RGB'
        render.ffmpeg.format, render.ffmpeg.codec, render.ffmpeg.audio_codec = 'MPEG4', 'H264', 'NONE'
        render.ffmpeg.constant_rate_factor, render.ffmpeg.ffmpeg_preset = 'MEDIUM', 'GOOD'
        render.filepath = str(directory / 'irc.mp4')
        encoding.view_settings.view_transform, encoding.view_settings.look = 'Standard', 'None'
        encoding.view_settings.exposure, encoding.view_settings.gamma = 0., 1.
        encoding.sequencer_colorspace_settings.name = 'sRGB'
        editor = encoding.sequence_editor_create()
        for item in frames:
            strip = editor.strips.new_image(name=f"Source step {item['source_step']}",
                filepath=str(directory / item['png']), channel=1, frame_start=item['frame_start'])
            strip.frame_final_duration = item['frame_end'] - item['frame_start'] + 1
        encoding.frame_start, encoding.frame_end, encoding.frame_step = 1, frames[-1]['frame_end'], 1
        if bpy.ops.render.render(animation=True, scene=encoding.name) != {'FINISHED'}:
            raise RuntimeError('IRC movie encoding was cancelled')
        if not (directory / 'irc.mp4').is_file() or not (directory / 'irc.mp4').stat().st_size:
            raise RuntimeError('IRC movie encoding did not produce a nonempty MP4')
    finally:
        bpy.data.scenes.remove(encoding)


def export_irc(scene, output_directory, *, kind, obj, width, height, transparent=False,
               include_annotations=True, caption='', first=1, last=0, hold=4, fps=24,
               fit_camera_margin=False):
    from .camera_layout import arrange_camera, display_objects, check_layout
    from .geometry import current_geometry
    from .irc import set_irc_step
    from .linked_selection import dataset
    from .mayer import irc_root, mayer_table, settings
    from .media_export import _camera_record, STAMP_FLAGS
    from .trajectory_playback import stop_all_playback
    root = irc_root(obj)
    if root is None or root.get('qc_display_only'):
        raise ValueError('Select a source IRC atom view')
    data = dataset(root)
    current_geometry(root, data)
    frames = irc_frame_plan(len(data.arrays['irc_energies']), first, last, hold, fps)
    output_plan(resolution_x=width, resolution_y=height, background='TRANSPARENT' if transparent else 'WHITE')
    if scene.camera is None:
        raise ValueError('Choose a scene camera before exporting')
    if kind not in ('IRC_PNG', 'IRC_MP4'):
        raise ValueError('Choose IRC PNG sequence or IRC MP4')
    if kind == 'IRC_MP4':
        if transparent:
            raise ValueError('H.264 MP4 cannot retain transparency; use a PNG sequence for alpha')
        if width % 2 or height % 2:
            raise ValueError('H.264 MP4 dimensions must be even numbers')
        if not bpy.app.build_options.codec_ffmpeg:
            raise ValueError('This Blender build has no native FFmpeg movie support; PNG sequence export is available')
    directory = Path(output_directory).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=False)
    report = dict(kind=kind, status='Failed', created_utc=datetime.now(timezone.utc).isoformat(),
        source=data.metadata['source'], selected_job=data.metadata.get('selected_job'),
        dataset_sha256=root['qc_dataset_sha256'], source_sha256=root['qc_source_sha256'],
        width=width, height=height, transparent=transparent, include_annotations=include_annotations,
        display_fps=fps, frames_per_source_step=hold, interpolation=False, motion_blur=False,
        time_meaning='source step order; fps and hold are display speed, not physical time',
        camera_before=_camera_record(scene.camera), frames=frames, files=[], completed_steps=[])
    stop_all_playback('Stopped for independent render export')
    try:
        with independent_display_scene(scene) as (output, copies):
            clone = copies[root]
            render = output.render
            render.resolution_x, render.resolution_y, render.resolution_percentage = width, height, 100
            render.use_motion_blur = False
            render.film_transparent = transparent
            render.use_file_extension, render.use_sequencer = True, False
            render.image_settings.media_type = 'IMAGE'
            render.image_settings.file_format, render.image_settings.color_depth = 'PNG', '8'
            render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
            if not include_annotations:
                for item in output.objects:
                    if item.get('qc_annotation'):
                        item.hide_render = True
            render.use_stamp, render.use_stamp_note, render.stamp_note_text = bool(caption), bool(caption), caption
            if caption:
                for flag in STAMP_FLAGS:
                    if hasattr(render, 'use_stamp_' + flag):
                        setattr(render, 'use_stamp_' + flag, False)
            views = [item for item in output.objects if item.get('qc_view_kind') and
                     not item.get('qc_data_record') and not item.hide_render]
            descendants = {child for item in views for child in item.children_recursive}
            roots = [item for item in views if item not in descendants]
            # Keep the existing camera unless the caller explicitly requests fit.
            report['layout'] = arrange_camera(bpy.context, roots, motion='PATH',
                first=first, last=last, owned_camera=True, remember=False, fit=fit_camera_margin,
                motion_roots=[clone])
            report['camera'] = _camera_record(output.camera)
            table = mayer_table(clone)
            if table is not None:
                report['mayer'] = settings(table, dataset(table))
            objects = display_objects(bpy.context, roots)
            for item in frames:
                set_irc_step(clone, item['source_step'], data=data)
                bpy.context.view_layer.update()
                check = check_layout(bpy.context, objects)
                if not check['fits']:
                    raise ValueError('IRC source step leaves camera frame: ' + ', '.join(check['outside_objects']))
                render.filepath = str(directory / item['png'])
                if bpy.ops.render.render(write_still=True, scene=output.name) != {'FINISHED'}:
                    raise RuntimeError('IRC source-step render was cancelled')
                if not (directory / item['png']).is_file() or not (directory / item['png']).stat().st_size:
                    raise RuntimeError('IRC source-step render did not produce a nonempty PNG')
                item['energy_hartree'] = float(data.arrays['irc_energies'][item['source_step'] - 1])
                report['completed_steps'].append(item['source_step'])
                report['files'].append(item['png'])
            if kind == 'IRC_MP4':
                encode_steps(output, directory, frames, width, height, fps)
                report['files'].append('irc.mp4')
            report['status'] = 'Passed'
    except BaseException as error:
        report['error'] = str(error) or type(error).__name__
        raise
    finally:
        (directory / 'metadata.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    return report
