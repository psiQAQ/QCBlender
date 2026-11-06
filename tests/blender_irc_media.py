"""Real PNG/MP4 export and render-boundary recovery with a source IRC path."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import uuid

import bpy
import numpy as np


def check_irc_media(context, root, output):
    from qcblender.blender.media_export import export_media
    from qcblender.blender.camera_layout import snapshot
    from qcblender.blender.irc import set_irc_step
    from qcblender.data import load_dataset
    directory = Path(output) / uuid.uuid4().hex[:8]
    directory.mkdir(parents=True)
    scene = context.scene
    subject = {root, *root.children_recursive}
    for item in scene.objects:
        if item.type not in ('CAMERA', 'LIGHT') and item not in subject:
            item.hide_render = True
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    set_irc_step(root, 2)
    original_camera = scene.camera
    original_frame = scene.frame_current
    original_matrix = scene.camera.matrix_world.copy()
    original_settings = (scene.render.filepath, scene.render.resolution_x, scene.render.resolution_y)
    original_objects = {obj: snapshot(obj) for obj in subject}
    data = load_dataset(bpy.path.abspath(root['qc_dataset']))
    hashes = {name: hashlib.sha256(value.tobytes()).hexdigest() for name, value in data.arrays.items()}
    counts = tuple(len(getattr(bpy.data, name)) for name in ('objects', 'meshes', 'curves', 'node_groups', 'scenes', 'cameras'))

    def restored():
        assert scene.camera == original_camera and scene.camera.matrix_world == original_matrix
        assert root['qc_irc_step'] == 2 and scene.frame_current == original_frame
        assert (scene.render.filepath, scene.render.resolution_x, scene.render.resolution_y) == original_settings
        assert counts == tuple(len(getattr(bpy.data, name)) for name in ('objects', 'meshes', 'curves', 'node_groups', 'scenes', 'cameras'))
        for obj, saved in original_objects.items():
            assert snapshot(obj) == saved, obj.name
        np.testing.assert_allclose([vertex.co[:] for vertex in root.data.vertices], data.arrays['irc_positions'][1], atol=1e-6)

    reports = []
    for kind in ('IRC_PNG', 'IRC_MP4'):
        report = export_media(scene, directory / kind, obj=root, kind=kind, width=960, height=720,
                              fit_camera_margin=True, fps=24, step_hold=4)
        assert report['status'] == 'Passed' and report['completed_steps'] == [1, 2, 3]
        assert [(r['frame_start'], r['frame_end']) for r in report['frames']] == [(1, 4), (5, 8), (9, 12)]
        restored()
        reports.append(report)
    for name, response in (('failure', RuntimeError('injected render failure')), ('cancel', {'CANCELLED'})):
        options = dict(side_effect=response) if isinstance(response, Exception) else dict(return_value=response)
        from unittest.mock import Mock
        from qcblender.blender import irc_media
        native = SimpleNamespace(data=bpy.data, context=bpy.context, app=bpy.app,
            ops=SimpleNamespace(render=SimpleNamespace(render=Mock(**options))))
        with patch.object(irc_media, 'bpy', native):
            try:
                export_media(scene, directory / name, obj=root, kind='IRC_PNG', width=960, height=720,
                             fit_camera_margin=True)
            except RuntimeError:
                pass
            else:
                raise AssertionError('Failed or cancelled render was marked successful')
        restored()
        receipt = json.loads((directory / name / 'metadata.json').read_text(encoding='utf-8'))
        assert receipt['status'] == 'Failed' and receipt['completed_steps'] == []
    after = load_dataset(bpy.path.abspath(root['qc_dataset']))
    assert hashes == {name: hashlib.sha256(value.tobytes()).hexdigest() for name, value in after.arrays.items()}
    record = dict(status='Passed', directory=str(directory), png=reports[0]['files'], mp4=reports[1]['files'],
        frame_count=12, failure_and_cancel_restore='Passed', original_scene_unchanged=True, scientific_arrays_unchanged=True)
    (Path(output) / 'irc-media.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    return record
