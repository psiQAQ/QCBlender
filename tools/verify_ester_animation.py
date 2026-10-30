"""Run task-12 checks inside an installed candidate; GUI playback is separate.

Use only a task-owned Blender process. --reopen checks the saved portable project
in a fresh process. This script never starts Blender or installs dependencies.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--module', default='bl_ext.user_default.qcblender')
    parser.add_argument('--reopen', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output, reference = args.output_dir.resolve(), args.reference_root.resolve()
    output.mkdir(parents=True, exist_ok=True)
    science = reference / 'modules/science'
    if science.exists():
        sys.path.insert(0, str(science))
    bpy.ops.preferences.addon_enable(module=args.module)
    module = lambda name: importlib.import_module(args.module + '.' + name)
    storage, views, comparison, playback, trajectory, media = map(module,
        ('data', 'blender.views', 'blender.comparison', 'blender.trajectory_playback',
         'blender.trajectory', 'blender.media_export'))
    report_path = output / 'animation.json'
    report = {'status': 'Failed', 'blender': bpy.app.version_string, 'checks': {},
              'gui_timer_playback': 'Not Run', 'independent_human_acceptance': 'Not Run'}

    def snapshot(scene):
        result = {}
        for obj in scene.objects:
            if not obj.get('qc_dataset'):
                continue
            data = storage.load_dataset(bpy.path.abspath(obj['qc_dataset']))
            result[obj.name] = {'arrays': {key: hashlib.sha256(value.tobytes()).hexdigest() for key, value in data.arrays.items()},
                'source': data.metadata['source'], 'manifest': obj['qc_dataset_sha256'],
                'frame': obj.get('qc_trajectory_frame'), 'step': obj.get('qc_irc_step'),
                'snapshot': obj.get('qc_comparison_snapshot'), 'display_only': obj.get('qc_display_only', False),
                'mode_index': obj.get('qc_mode_index'), 'mode_source_number': obj.get('qc_mode_source_number'),
                'matrix': [list(row) for row in obj.matrix_world]}
        return result

    def output_snapshot(scene, obj):
        settings = module('blender.output_settings')._settings(scene)
        settings.update({path: getattr(*media._resolve(scene, path)) for path in media.MEDIA_PATHS if media._has(scene, path)})
        modifier, controls = media._mode_controls(obj)
        settings['mode'] = {name: modifier[key] for name, key in controls.items()}
        settings['frame'] = [scene.frame_current, scene.frame_subframe]
        return settings

    def atom(data, name):
        directory = output / (name + '-data')
        storage.save_dataset(data, directory)
        obj = views.atom_view(directory)
        trajectory.initialize_trajectory(obj, data)
        return obj

    try:
        if args.reopen:
            original = json.loads(report_path.read_text(encoding='utf-8'))
            scene = bpy.data.scenes[original['scene']]
            assert snapshot(scene) == original['snapshot']
            for obj in scene.objects:
                assert obj.get('qc_playback_status') != 'playing'
            original['cold_reopen'] = 'Passed'
            report = original
        else:
            scene = bpy.data.scenes.new('QC Ester Animation Verification')
            if bpy.context.window is not None:
                bpy.context.window.scene = scene
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0], collection=scene.collection):
                public = reference / 'validation/shared/data/public/gaussian-v2'
                xyz_data = module('xyz').read_xyz(public / 'P06/p04-three-frames.xyz')
                xyz = atom(xyz_data, 'xyz')
                before = {key: value.copy() for key, value in xyz_data.arrays.items()}
                copies = comparison.create_keyframes(xyz, [1, 2, 3], align=True)
                assert len(copies) == 3 and len({obj.data.as_pointer() for obj in copies}) == 3
                for obj, frame in zip(copies, [1, 2, 3]):
                    assert obj['qc_trajectory_frame'] == frame
                    copy_data = storage.load_dataset(bpy.path.abspath(obj['qc_dataset']))
                    assert copy_data.metadata['display_only'] and not copy_data.metadata['charges']
                    assert json.loads(obj['qc_comparison_snapshot'])['step'] == frame
                report['checks']['xyz_keyframe_copies'] = 'Passed'
                comparison.align_display(copies[0], copies[1])
                for key, values in before.items():
                    np.testing.assert_array_equal(xyz_data.arrays[key], values)
                report['checks']['display_alignment_source_unchanged'] = 'Passed'
                trajectory.set_frame(xyz, xyz_data, 2)
                xyz['qc_playback_status'] = 'playing'
                playback.reset_loaded_playback()
                assert xyz['qc_playback_status'] == 'stopped' and xyz['qc_trajectory_frame'] == 2
                report['checks']['raw_frame_and_reopen_stop_state'] = 'Passed'

                irc_data = module('irc').import_irc(public / 'P04/steps.csv')
                irc = atom(irc_data, 'irc')
                irc['qc_irc'], irc['qc_irc_step'] = True, 1
                module('blender.irc').cache_step(irc, irc_data, 1)
                irc_copies = comparison.create_keyframes(irc, [1, 27, 53], align=True)
                assert [obj['qc_irc_step'] for obj in irc_copies] == [1, 27, 53]
                report['checks']['real_irc_1_27_53'] = 'Passed'

                vibration = atom(module('gaussian_log').read_log(public / 'P02/water_neutral_nbo_opt_freq.log', job_index=1), 'vibration')
                for obj in scene.objects:
                    obj.hide_render = obj != vibration
                camera_data = bpy.data.cameras.new('QC Animation camera')
                camera = bpy.data.objects.new('QC Animation camera', camera_data)
                scene.collection.objects.link(camera)
                center = Vector(np.asarray([v.co[:] for v in vibration.data.vertices]).mean(axis=0))
                camera.location = center + Vector((0, -8, 4))
                camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
                camera.data.type, camera.data.ortho_scale = 'ORTHO', 5
                scene.camera = camera
                light_data = bpy.data.lights.new('QC Animation light', 'AREA')
                light_data.energy, light_data.shape, light_data.size = 500, 'DISK', 5
                light = bpy.data.objects.new('QC Animation light', light_data)
                scene.collection.objects.link(light)
                light.location = center + Vector((1, -4, 5))
                light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
                scene.render.engine = 'BLENDER_EEVEE'
                plan = media.set_single_cycle(scene, vibration, frame_count=8, fps=8)
                assert plan['frame_end'] == 8 and not plan['duplicate_endpoint']
                baseline = output_snapshot(scene, vibration)
                for kind, transparent in [('STILL_PNG', True), ('VIBRATION_PNG', True), ('VIBRATION_MP4', False)]:
                    export = media.export_media(scene, output / kind.lower(), kind=kind, obj=vibration,
                        width=320, height=240, transparent=transparent, frame_count=8, fps=8)
                    assert export['status'] == 'Passed'
                    assert output_snapshot(scene, vibration) == baseline
                    report['checks'][kind] = {'status': 'Passed', 'files': export['files'], 'configuration_restored': True}
                for obj in copies + irc_copies + [xyz, irc]:
                    obj.hide_render = False
                report['scene'] = scene.name
                module('blender.project').save_project(output / 'animation.blend')
                report['snapshot'] = snapshot(scene)
                report['cold_reopen'] = 'Not Run'
            report['status'] = 'Passed'
    except Exception as error:
        report.update(status='Failed', error=str(error), traceback=traceback.format_exc())
        raise
    finally:
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'status': report['status'], 'report': str(report_path)}))


if __name__ == '__main__':
    main()
