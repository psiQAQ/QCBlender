"""Actual projection, source-step, legend and isolated-display checks."""
import json
from pathlib import Path

import bpy
import numpy as np


def check_camera_layout(context, selection_report, input_root, output):
    from qcblender.blender.camera_layout import arrange_camera, check_layout, display_objects, geometry_points, restore_layout, snapshot
    from qcblender.blender.display_scene import independent_display_scene
    from qcblender.blender.irc import set_irc_step
    from qcblender.blender import scientific_results as results
    atom, root = (bpy.data.objects[selection_report[name]] for name in ('atom_object', 'irc_object'))
    context.view_layer.objects.active = atom
    results.refresh(atom)
    atom.qc_results.table = next(t['id'] for t in results.tables(atom) if t['id'].startswith('native:charge:'))
    assert bpy.ops.qcblender.color_result() == {'FINISHED'}
    from qcblender.blender.annotation_fonts import annotation_font
    from qcblender.blender.node_identity import node_socket
    from qcblender.blender.camera_layout import legend_controls, _legend_points, _project
    for control in legend_controls(atom):
        for node in control['tree'].nodes:
            if node.bl_idname == 'GeometryNodeStringToCurves':
                node_socket(node.inputs, 'Font').default_value = annotation_font()
    assert bpy.ops.qcblender.add_annotation(kind='DISTANCE', atoms='1,2') == {'FINISHED'}
    curves = [obj for obj in atom.children if obj.type == 'CURVE']
    curve_points, _, _ = geometry_points(context, curves)
    assert np.ptp(curve_points[:, 1]) < .5, 'Thin measurement curves acquired unit-radius framing bounds'
    curves[0].hide_set(True)
    assert curves[0] in display_objects(context, [atom]), 'Viewport-hidden geometry still renders'
    curves[0].hide_render = True
    assert curves[0] not in display_objects(context, [atom]), 'Render-hidden geometry must be excluded'
    curves[0].hide_render = False
    context.view_layer.objects.active = root
    assert bpy.ops.qcblender.import_irc_mayer(manifest_path=str(Path(input_root) / 'P04/mayer-pyscf.csv')) == {'FINISHED'}
    context.view_layer.objects.active = root
    assert bpy.ops.qcblender.mayer_display(enabled=True) == {'FINISHED'}
    assert bpy.ops.qcblender.add_annotation(kind='DISTANCE', atoms='1,2') == {'FINISHED'}
    original = context.scene.camera
    original_matrix = original.matrix_world.copy()
    original_type = original.data.type
    results_list = []
    for width, height in ((960, 540), (720, 720), (540, 960)):
        context.scene.render.resolution_x, context.scene.render.resolution_y = width, height
        record = arrange_camera(context, [atom], pixel_size=16)
        assert context.scene.camera != original and context.scene.camera.data.type == original_type
        assert original.matrix_world == original_matrix
        assert np.allclose(context.scene.camera.matrix_world.to_quaternion(), original_matrix.to_quaternion())
        assert record['legends'] == 1
        for control in legend_controls(atom):
            glyph = _legend_points(context, control, calibration=True)
            height = np.ptp([_project(context.scene, context.scene.camera, point)[1] for point in glyph])
            assert abs(height - 16) < .05, height
        assert curves[0].hide_get(), 'Framing changed the viewport visibility'
        results_list.append(record)
    restore_layout(context.scene)
    assert context.scene.camera == original
    context.scene.render.resolution_x, context.scene.render.resolution_y = 960, 540
    record = arrange_camera(context, [root], motion='PATH', pixel_size=16)
    camera_matrix = context.scene.camera.matrix_world.copy()
    label = next(o for o in root.children if o.type == 'FONT')
    label_location = label.location.copy()
    for step in (1, 2, 3):
        set_irc_step(root, step)
        context.view_layer.update()
        assert context.scene.camera.matrix_world == camera_matrix
        assert (label.location - label_location).length < 1e-6
        assert check_layout(context, display_objects(context, [root]))['fits']
    originals = {obj: snapshot(obj) for obj in (root, *root.children_recursive)}
    original_mesh, original_step = root.data, root['qc_irc_step']
    counts = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.node_groups), len(bpy.data.scenes))
    with independent_display_scene(context.scene) as (scene, mapping):
        clone = mapping[root]
        assert clone.data != original_mesh
        assert mapping[label].data != label.data
        set_irc_step(clone, 1)
        assert root['qc_irc_step'] == original_step
        assert clone['qc_irc_step'] == 1
    assert counts == (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.node_groups), len(bpy.data.scenes))
    for obj, expected in originals.items():
        assert snapshot(obj) == expected, obj.name
    report = dict(status='Passed', aspect_ratios=results_list, irc_all_steps=record,
        independent_display='Passed', source_scene_unchanged=True)
    Path(output).mkdir(parents=True, exist_ok=True)
    (Path(output) / 'camera.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report
