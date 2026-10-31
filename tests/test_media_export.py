"""Exercise render-state failure restoration without starting Blender."""
import ast
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid

from qcblender.output_presets import output_plan
import numpy as np
from qcblender.geometry_comparison import next_raw_frame, vibration_camera_bounds


ROOT = Path(__file__).resolve().parents[1]


def functions(path, names, namespace):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    chosen = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.Assign))
              and (getattr(node, 'name', None) in names or isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id in names for target in node.targets))]
    exec(compile(ast.Module(body=chosen, type_ignores=[]), str(path), 'exec'), namespace)


class Annotation(dict):
    hide_render = False


def scene_fixture():
    image = SimpleNamespace(file_format='OPEN_EXR', color_mode='RGBA', color_depth='16', color_management='FOLLOW_SCENE')
    ffmpeg = SimpleNamespace(format='MATROSKA', codec='FFV1', audio_codec='FLAC',
                             constant_rate_factor='HIGH', ffmpeg_preset='BEST')
    render = SimpleNamespace(engine='CYCLES', resolution_x=800, resolution_y=600, resolution_percentage=50,
        film_transparent=True, image_settings=image, ffmpeg=ffmpeg, filepath='original-output',
        use_file_extension=False, fps=30, fps_base=1.001, use_sequencer=True,
        use_stamp=True, use_stamp_note=False, stamp_note_text='original', use_stamp_date=True)
    camera_data = SimpleNamespace(users=0)
    camera_data.animation_data_clear = Mock()
    camera_data.copy = lambda: copy.copy(camera_data)
    camera = SimpleNamespace(type='CAMERA', name='Existing camera', data=camera_data,
                             matrix_world=SimpleNamespace(copy=lambda: 'evaluated camera matrix'),
                             animation_data_clear=Mock(), constraints=Mock(), parent=None)
    camera.evaluated_get = lambda depsgraph: camera
    camera.copy = lambda: copy.copy(camera)
    scene = SimpleNamespace(collection=SimpleNamespace(objects=SimpleNamespace(link=Mock())), render=render, frame_start=11, frame_end=60, frame_step=2,
        frame_current=23, frame_subframe=.25, camera=camera,
        name='Test scene', objects=[Annotation(qc_annotation='source record')])
    def frame_set(frame, subframe=0.):
        scene.frame_current, scene.frame_subframe = frame, subframe
    scene.frame_set = frame_set
    def scene_copy():
        result = copy.copy(scene)
        result.render = copy.deepcopy(scene.render)
        def copied_frame_set(frame, subframe=0.):
            result.frame_current, result.frame_subframe = frame, subframe
        result.frame_set = copied_frame_set
        scene.last_output = result
        return result
    scene.copy = scene_copy
    return scene


class MediaExportTests(unittest.TestCase):
    def test_render_properties_operators_use_active_view_layer_object(self):
        # Blender's Render Properties context has object=None even with an active
        # atom view. Exercise the real callbacks with that observed context.
        tree = ast.parse((ROOT / 'qcblender/blender/media_export.py').read_text(encoding='utf-8'))
        namespace = {'set_single_cycle': Mock(), 'export_media': Mock(),
                     'error_text': str,
                     'bpy': SimpleNamespace(path=SimpleNamespace(abspath=lambda path: path))}
        callbacks = {}
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name in (
                    'QCBLENDER_OT_single_vibration_cycle', 'QCBLENDER_OT_export_media'):
                for method in node.body:
                    if isinstance(method, ast.FunctionDef) and method.name in ('poll', 'execute'):
                        method.decorator_list = []
                        exec(compile(ast.Module(body=[method], type_ignores=[]), 'media_callback', 'exec'), namespace)
                        callbacks[node.name, method.name] = namespace[method.name]
        obj = {'qc_mode_source_number': 3}
        context = SimpleNamespace(object=None, scene=object(),
                                  view_layer=SimpleNamespace(objects=SimpleNamespace(active=obj)))
        cycle = 'QCBLENDER_OT_single_vibration_cycle'
        self.assertTrue(callbacks[cycle, 'poll'](None, context))
        operator = SimpleNamespace(frames=48, fps=24, report=Mock())
        self.assertEqual(callbacks[cycle, 'execute'](operator, context), {'FINISHED'})
        namespace['set_single_cycle'].assert_called_once_with(context.scene, obj, frame_count=48, fps=24)
        operator.output_directory, operator.kind = 'new-vibration-output', 'VIBRATION_PNG'
        operator.width, operator.height = 1920, 1080
        operator.transparent, operator.annotations, operator.caption = False, True, ''
        operator.fit_camera_margin = False
        self.assertEqual(callbacks['QCBLENDER_OT_export_media', 'execute'](operator, context), {'FINISHED'})
        self.assertIs(namespace['export_media'].call_args.kwargs['obj'], obj)
        context.view_layer.objects.active = None
        self.assertFalse(callbacks[cycle, 'poll'](None, context))

    def setUp(self):
        self.namespace = {'contextmanager': contextmanager, 'datetime': datetime, 'timezone': timezone,
                          'Path': Path, 'json': json, 'output_plan': output_plan,
                          '__package__': 'qcblender.blender',
                          'bpy': SimpleNamespace(context=SimpleNamespace(evaluated_depsgraph_get=lambda: None),
                              data=SimpleNamespace(scenes=SimpleNamespace(remove=Mock()),
                                                   objects=SimpleNamespace(remove=Mock()), cameras=SimpleNamespace(remove=Mock())))}
        functions(ROOT / 'qcblender/blender/output_settings.py',
                  {'_resolve', '_has', '_settings', '_write_settings'}, self.namespace)
        functions(ROOT / 'qcblender/blender/media_export.py',
                  {'MEDIA_PATHS', 'STAMP_FLAGS', 'temporary_media_settings', 'export_media'}, self.namespace)

    def test_settings_frame_and_annotation_visibility_restore_after_failure(self):
        scene = scene_fixture()
        original = (scene.render.filepath, scene.render.image_settings.file_format,
                    scene.render.ffmpeg.codec, scene.render.fps, scene.render.fps_base,
                    scene.frame_current, scene.frame_subframe, scene.frame_start, scene.frame_end)
        with self.assertRaisesRegex(RuntimeError, 'render failed'):
            with self.namespace['temporary_media_settings'](scene) as output_scene:
                output_scene.render.filepath = 'changed'
                output_scene.render.image_settings.file_format = 'FFMPEG'
                output_scene.render.ffmpeg.codec = 'H264'
                output_scene.render.fps, output_scene.render.fps_base = 24, 1
                output_scene.frame_start, output_scene.frame_end = 1, 48
                output_scene.frame_set(48)
                output_scene.objects[0].hide_render = True
                raise RuntimeError('render failed')
        after = (scene.render.filepath, scene.render.image_settings.file_format,
                 scene.render.ffmpeg.codec, scene.render.fps, scene.render.fps_base,
                 scene.frame_current, scene.frame_subframe, scene.frame_start, scene.frame_end)
        self.assertEqual(after, original)
        self.assertFalse(scene.objects[0].hide_render)

    def test_temporary_camera_object_and_data_are_independent_and_removed_on_failure(self):
        scene = scene_fixture()
        original_camera, original_data = scene.camera, scene.camera.data
        with self.assertRaisesRegex(RuntimeError, 'render failed'):
            with self.namespace['temporary_media_settings'](scene) as output:
                self.assertIsNot(output.camera, original_camera)
                self.assertIsNot(output.camera.data, original_data)
                output.camera.data.lens = 123.
                output.camera.matrix_world = 'temporary fit'
                raise RuntimeError('render failed')
        self.assertIs(scene.camera, original_camera)
        self.assertIs(scene.camera.data, original_data)
        self.assertFalse(hasattr(original_data, 'lens'))
        self.namespace['bpy'].data.objects.remove.assert_called_once_with(scene.last_output.camera, do_unlink=True)
        self.namespace['bpy'].data.cameras.remove.assert_called_once_with(scene.last_output.camera.data)

    def test_camera_copy_initialization_failure_still_removes_scene_and_object(self):
        scene = scene_fixture()
        scene.camera.data.copy = Mock(side_effect=RuntimeError('camera data copy failed'))
        with self.assertRaisesRegex(RuntimeError, 'camera data copy failed'):
            with self.namespace['temporary_media_settings'](scene):
                self.fail('must not reach render')
        self.namespace['bpy'].data.scenes.remove.assert_called_once_with(scene.last_output)
        self.namespace['bpy'].data.objects.remove.assert_called_once()

    def test_export_failure_writes_failure_receipt_and_restores_output(self):
        scene = scene_fixture()
        def failed_render(**kwargs):
            self.assertFalse(scene.last_output.render.use_sequencer)
            self.assertTrue(scene.objects[0].hide_render)
            raise RuntimeError('injected render failure')
        self.namespace['bpy'].ops = SimpleNamespace(render=SimpleNamespace(render=failed_render))
        playback = SimpleNamespace(stop_all_playback=lambda reason: None)
        destination = ROOT / '.tmp/runs/ester-animation/test-media' / uuid.uuid4().hex
        with patch.dict('sys.modules', {'qcblender.blender.trajectory_playback': playback}):
            with self.assertRaisesRegex(RuntimeError, 'injected render failure'):
                self.namespace['export_media'](scene, destination, width=320, height=240,
                                               transparent=False, include_annotations=False, caption='Test note')
        self.assertEqual(scene.render.resolution_x, 800)
        self.assertEqual(scene.render.image_settings.file_format, 'OPEN_EXR')
        self.assertEqual(scene.render.stamp_note_text, 'original')
        self.assertTrue(scene.render.use_stamp_date)
        self.assertFalse(scene.objects[0].hide_render)
        record = json.loads((destination / 'metadata.json').read_text(encoding='utf-8'))
        self.assertEqual(record['status'], 'Failed')
        self.assertIn('injected render failure', record['error'])

    def test_framing_reads_geometry_socket_without_assuming_a_default_value(self):
        class Atom(dict):
            pass
        positions = np.asarray([[0., 0, -3]])
        data = SimpleNamespace(arrays={'mode_display_displacements': np.asarray([[[1., 0, 0]]])})
        attrs = {name: SimpleNamespace(data=[SimpleNamespace(vector=value)]) for name, value in
                 [('qc_equilibrium_position', [0., 0, -3]), ('qc_mode_displacement', [1., 0, 0])]}
        atom = Atom(qc_dataset='fixture', qc_mode_index=0)
        atom.qc_settings = SimpleNamespace(active_mode=0)
        atom.data = SimpleNamespace(attributes=attrs)
        atom.evaluated_get = lambda depsgraph: SimpleNamespace(matrix_world=np.eye(4))
        sockets = [SimpleNamespace(item_type='SOCKET', in_out='INPUT', identifier='geometry', name='Geometry')]
        for name, value in [('Style (0 ball-stick, 1 space-fill, 2 bonds)', 0), ('Atom Radius', .25), ('Bond Radius', .07)]:
            sockets.append(SimpleNamespace(item_type='SOCKET', in_out='INPUT', identifier=name, name=name, default_value=value))
        class Modifier(dict):
            node_group = SimpleNamespace(interface=SimpleNamespace(items_tree=sockets))
        modifier = Modifier(amplitude=1.)
        namespace = dict(np=np, load_dataset=lambda path: data, mode_identity=lambda data, index: {},
                         _mode_controls=lambda obj: (modifier, {'Amplitude (angstrom)': 'amplitude'}),
                         socket_name=lambda item, tree: item.name, vibration_camera_bounds=vibration_camera_bounds,
                         __package__='qcblender.blender', bpy=SimpleNamespace(path=SimpleNamespace(abspath=str),
                             context=SimpleNamespace(evaluated_depsgraph_get=lambda: None)))
        functions(ROOT / 'qcblender/blender/media_export.py', {'_vibration_bounds'}, namespace)
        camera = SimpleNamespace(matrix_world=SimpleNamespace(normalized=lambda: np.eye(4)))
        with patch.dict('sys.modules', {'qcblender.blender.geometry': SimpleNamespace(current_geometry=lambda obj, data: (positions, {}))}):
            bounds = namespace['_vibration_bounds'](None, atom, camera)
        np.testing.assert_allclose(bounds.reshape(-1, 3).min(axis=0), [-1.25, -.25, -3.25])
        np.testing.assert_allclose(bounds.reshape(-1, 3).max(axis=0), [1.25, .25, -2.75])

    def test_mp4_transparency_and_odd_dimensions_fail_before_creating_files(self):
        self.namespace['bpy'] = SimpleNamespace(app=SimpleNamespace(build_options=SimpleNamespace(codec_ffmpeg=True)))
        for values in ({'transparent': True}, {'width': 319}):
            destination = ROOT / '.tmp/runs/ester-animation/test-media' / uuid.uuid4().hex
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.namespace['export_media'](scene_fixture(), destination, kind='VIBRATION_MP4', **values)
            self.assertFalse(destination.exists())

    def test_save_and_reopen_stop_playback_without_changing_source_frame(self):
        obj = {'qc_trajectory_frame': 2, 'qc_playback_status': 'playing'}
        runtime = {}
        class Playback:
            def stop(self, reason):
                runtime.pop('session')
                obj['qc_playback_status'] = 'stopped'
        runtime['session'] = Playback()
        namespace = {'_running': runtime, 'persistent': lambda function: function,
                     'bpy': SimpleNamespace(data=SimpleNamespace(objects=[obj]))}
        functions(ROOT / 'qcblender/blender/trajectory_playback.py',
                  {'stop_all_playback', 'stop_for_save_or_load', 'reset_loaded_playback'}, namespace)
        namespace['stop_for_save_or_load']()
        self.assertEqual(runtime, {})
        self.assertEqual(obj['qc_trajectory_frame'], 2)
        obj['qc_playback_status'] = 'playing'
        namespace['reset_loaded_playback']()
        self.assertEqual(obj['qc_playback_status'], 'stopped')
        self.assertEqual(obj['qc_trajectory_frame'], 2)

    def test_native_timer_events_need_no_identity_and_cannot_accelerate_playback(self):
        tree = ast.parse((ROOT / 'qcblender/blender/trajectory_playback.py').read_text(encoding='utf-8'))
        operator = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'QCBLENDER_OT_xyz_play')
        modal = next(node for node in operator.body if isinstance(node, ast.FunctionDef) and node.name == 'modal')
        clock = SimpleNamespace(now=0., monotonic=lambda: clock.now)
        obj = Annotation(qc_trajectory_frame=1)
        obj.name, obj.mode = 'XYZ', 'OBJECT'
        player = SimpleNamespace(_timer=object(), _next_tick=.5, fps=2, _obj=obj, _data=None, _count=3, loop=False)
        player.stop = lambda reason: setattr(player, '_timer', None)
        namespace = dict(time=clock, next_raw_frame=next_raw_frame,
                         set_frame=lambda obj, data, frame: obj.update(qc_trajectory_frame=frame))
        exec(compile(ast.Module(body=[modal], type_ignores=[]), 'native_playback_modal', 'exec'), namespace)
        context = SimpleNamespace(scene=SimpleNamespace(objects={'XYZ': obj}), screen=SimpleNamespace(areas=[]))
        event = SimpleNamespace(type='TIMER')
        for instant, expected in ((.1, 1), (.5, 2), (.6, 2), (1., 3)):
            clock.now = instant
            self.assertEqual(namespace['modal'](player, context, event), {'PASS_THROUGH'})
            self.assertEqual(obj['qc_trajectory_frame'], expected)
        clock.now = 1.5
        self.assertEqual(namespace['modal'](player, context, event), {'FINISHED'})
        self.assertIsNone(player._timer)


if __name__ == '__main__':
    unittest.main()
