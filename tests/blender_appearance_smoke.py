"""Root-run Blender checks. Never launches Blender or registers handlers itself.

In an already isolated, registered validation session use runpy.run_path(path),
then call check_node_mapping(context) and check_atom_appearance(context, atom).
These structural checks supplement P01/P03 renders and cold reopens; they do
not replace scientific or visual acceptance.
"""
import json

import bpy
import numpy as np

from qcblender.color_mapping import color_fraction
from qcblender.blender.node_identity import node_socket


def check_node_mapping(context):
    from qcblender.blender.assets import color_group
    from qcblender.blender.graph import tag_view
    from qcblender.blender.scalars import add_legend, clip_color_value, scalar_material
    from qcblender.blender.views import socket
    mesh = bpy.data.meshes.new('QC appearance numerical test')
    values = np.array([-.2, -.1, 0, .05, .1])
    mesh.from_pydata([(i, 0, 0) for i in range(len(values))], [], [])
    raw = mesh.attributes.new('qc_test_scalar', 'FLOAT', 'POINT')
    raw.data.foreach_set('value', values)
    obj = bpy.data.objects.new('QC appearance numerical test', mesh)
    context.collection.objects.link(obj)
    tree = bpy.data.node_groups.new('QC appearance mapping numerical test', 'GeometryNodeTree')
    socket(tree, 'Geometry', 'NodeSocketGeometry')
    socket(tree, 'Geometry', 'NodeSocketGeometry', 'OUTPUT')
    identifiers = []
    for name, default in [('Color Minimum', -.1), ('Color Center', 0), ('Color Maximum', .1)]:
        identifiers.append(socket(tree, name, 'NodeSocketFloat', default=default).identifier)
    inputs, output = tree.nodes.new('NodeGroupInput'), tree.nodes.new('NodeGroupOutput')
    attr = tree.nodes.new('GeometryNodeInputNamedAttribute'); attr.data_type = 'FLOAT'
    node_socket(attr.inputs, 'Name').default_value = 'qc_test_scalar'
    color = tree.nodes.new('GeometryNodeGroup'); color.node_tree = color_group()
    tree.links.new(node_socket(inputs.outputs, 'Geometry'), node_socket(color.inputs, 'Geometry'))
    tree.links.new(clip_color_value(tree, inputs, node_socket(attr.outputs, 'Attribute')), node_socket(color.inputs, 'Value'))
    for name in ('Color Minimum', 'Color Center', 'Color Maximum'):
        tree.links.new(node_socket(inputs.outputs, name), node_socket(color.inputs, name))
    mat = scalar_material()
    node_socket(color.inputs, 'Material').default_value = mat
    tree.links.new(node_socket(color.outputs, 'Geometry'), node_socket(output.inputs, 'Geometry'))
    modifier = obj.modifiers.new('QC numerical test', 'NODES'); modifier.node_group = tree
    tag_view(tree)
    add_legend(obj, mat, 'Color Minimum', 'Color Center', 'Color Maximum', 'Numerical check')
    for text in tree.nodes:
        if text.bl_idname == 'GeometryNodeStringToCurves':
            assert node_socket(text.inputs, 'Font').default_value is not None
    sockets = json.loads(tree['qc_sockets'])
    modifier[sockets['Legend Position']] = (0., 0., 0.)
    results = []
    for limits, mode in [((0., 0., .1), 'ZERO'), ((-.1, 0., 0.), 'ZERO'),
                         ((.02, 0., .1), 'ZERO'), ((-.1, 0., -.02), 'ZERO'),
                         ((-.1, -.02, .05), 'FREE')]:
        for key, value in zip(identifiers, limits):
            modifier[key] = value
        modifier[sockets['Show Legend']] = False
        obj.update_tag(); context.view_layer.update()
        evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
        evaluated_mesh = evaluated.to_mesh()
        actual = np.array([x.value for x in evaluated_mesh.attributes['qc_color_fraction'].data])
        np.testing.assert_allclose(actual, color_fraction(values, *limits, mode), atol=2e-6)
        evaluated.to_mesh_clear()
        modifier[sockets['Show Legend']] = True
        obj.update_tag(); context.view_layer.update()
        evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
        evaluated_mesh = evaluated.to_mesh()
        mask = np.array([x.value for x in evaluated_mesh.attributes['qc_legend'].data], dtype=bool)
        fractions = np.array([x.value for x in evaluated_mesh.attributes['qc_color_fraction'].data])[mask]
        self_range = color_fraction([limits[0], limits[2]], *limits, mode)
        np.testing.assert_allclose([fractions.min(), fractions.max()], self_range, atol=2e-6)
        evaluated.to_mesh_clear()
        results.append({'limits': list(limits), 'mode': mode, 'status': 'Passed'})
    return {'status': 'Passed', 'checks': results, 'object': obj.name,
            'scope': 'evaluated scalar values and physical legend endpoint fractions; no image claim'}


def check_atom_appearance(context, atom):
    from qcblender.blender.appearance import apply_appearance, vdw_shell
    from qcblender.blender.copy_display import _state
    from qcblender.blender.geometry import current_geometry
    positions, identity = current_geometry(atom)
    original = np.array([v.co[:] for v in atom.data.vertices])
    state = _state(atom)
    before = {k: v for k, v in state['values'].items() if k not in ('Material', 'Positive Material', 'Negative Material')}
    for preset in ('SOFT', 'GLOSS', 'ILLUSTRATION'):
        apply_appearance(atom, preset)
    after = _state(atom)
    for key, value in before.items():
        assert after['values'][key] == value, key
    shell = vdw_shell(atom, opacity=.23, visible=True, quality=2)
    assert shell.data == atom.data and shell.parent == atom
    assert shell['qc_vdw_opacity'] == .23
    assert not shell.hide_render
    vdw_shell(atom, opacity=.4, visible=False, quality=2)
    assert shell.hide_render and shell.hide_viewport
    vdw_shell(atom, opacity=.23, visible=True, quality=2)
    np.testing.assert_array_equal(np.array([v.co[:] for v in atom.data.vertices]), original)
    updated, updated_identity = current_geometry(atom)
    np.testing.assert_array_equal(updated, positions)
    assert identity == updated_identity
    return {'status': 'Passed', 'source': identity, 'vdw_shell': shell.name,
            'scope': 'preset science controls retained, independent radius shell and visibility/alpha; render still required'}


def check_saved_zero_upgrade(mapped_view):
    """Use an actual bound scalar view, including an old saved P03 view if available."""
    from qcblender.blender.color_ranges import apply_range, range_inputs, upgrade_zero_mapping
    modifier, identifiers = range_inputs(mapped_view)
    original = modifier.node_group
    values = [float(modifier[key]) for key in identifiers]
    original_mode = mapped_view.get('qc_color_range_mode', 'FREE')
    legacy = not (original.get('qc_legend_mapping') == 2 and original.get('qc_scalar_clip'))
    source_before = mapped_view['qc_color_source']
    signature = [(n.name, n.bl_idname) for n in original.nodes]
    links = [(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in original.links]
    asset = next(n.node_tree for n in original.nodes if n.bl_idname == 'GeometryNodeGroup'
                 and n.node_tree and n.node_tree.get('qc_asset_id') == 'qc.color_scalar.v2')
    apply_range(mapped_view, (values[0], 0., values[2]), mode='ZERO')
    assert [(n.name, n.bl_idname) for n in original.nodes] == signature
    assert [(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in original.links] == links
    if legacy:
        assert modifier.node_group != original and original.use_fake_user
    assert [float(modifier[key]) for key in identifiers] == [values[0], 0., values[2]]
    for text in modifier.node_group.nodes:
        if text.bl_idname == 'GeometryNodeStringToCurves':
            assert node_socket(text.inputs, 'Font').default_value is not None
    assert next(n.node_tree for n in modifier.node_group.nodes if n.bl_idname == 'GeometryNodeGroup'
                and n.node_tree and n.node_tree.get('qc_asset_id') == 'qc.color_scalar.v2') == asset
    for limits in [(.02, 0., .1), (-.1, 0., -.02)]:
        apply_range(mapped_view, limits, mode='ZERO')
        np.testing.assert_allclose([float(modifier[key]) for key in identifiers], limits, rtol=1e-6, atol=1e-8)
        assert mapped_view['qc_color_source'] == source_before
    apply_range(mapped_view, values, mode=original_mode)
    return {'status': 'Passed', 'legacy_upgraded': legacy, 'old_graph': original.name,
            'active_graph': modifier.node_group.name, 'v2_asset_retained': asset.name,
            'scope': 'actual bound graph, scalar provenance, limit preservation and original node/link retention'}


def check_label_layout(context, atom):
    """Exercise source anchors, leaders, actual projected bounds and no-camera failure."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    from qcblender.blender.geometry import current_geometry
    from qcblender.blender.label_layout import layout_labels_once
    positions, identity = current_geometry(atom)
    before = np.array([v.co[:] for v in atom.data.vertices])
    camera_before = context.scene.camera
    render = context.scene.render
    render_before = (render.resolution_x, render.resolution_y, render.resolution_percentage)
    context.view_layer.objects.active = atom
    atom.select_set(True)
    context.scene.camera = None
    try:
        layout_labels_once(context)
        raise AssertionError('No-camera layout incorrectly succeeded')
    except ValueError as error:
        assert 'camera' in str(error).lower()
    camera_data = bpy.data.cameras.new('QC one-shot label test camera')
    camera = bpy.data.objects.new('QC one-shot label test camera', camera_data)
    context.collection.objects.link(camera)
    target = atom.matrix_world @ Vector(positions.mean(axis=0))
    camera.location = target + Vector((0., 0., 15.))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera_data.type = 'ORTHO'; camera_data.ortho_scale = 10.
    context.scene.camera = camera
    render.resolution_x, render.resolution_y, render.resolution_percentage = 640, 480, 100
    try:
        existing = {child.name for child in atom.children}
        common = Vector(positions.mean(axis=0))
        for i in range(min(3, len(positions))):
            outcome = bpy.ops.qcblender.add_annotation(kind='ATOM', atoms=str(i + 1), size=.5,
                offset=tuple(common - Vector(positions[i])), prefix_mode='CUSTOM', prefix='Layout ')
            assert outcome == {'FINISHED'}
        labels = [child for child in atom.children if child.name not in existing and child.type == 'FONT']
        anchors = {}
        for label in labels:
            identifier = json.loads(label['qc_annotation'])['id']
            leader = next(c for c in atom.children if c.type == 'CURVE' and c.get('qc_annotation')
                          and json.loads(c['qc_annotation'])['id'] == identifier
                          and json.loads(c['qc_annotation'])['role'] == 'LEADER')
            anchors[identifier] = (leader, tuple(leader.data.splines[0].points[0].co))
        from unittest.mock import patch
        for label in labels:
            label.rotation_mode = 'XYZ'
            label.rotation_euler = (.35, .7, .2)
        context.view_layer.update()
        snapshots = [(label, label.matrix_basis.copy(), label.rotation_mode, label['qc_annotation']) for label in labels]
        endpoints = [(leader, leader.data.splines[0].points[1].co.copy()) for leader, _ in anchors.values()]
        with patch('qcblender.blender.label_layout.layout_rectangles', side_effect=ValueError('injected packing failure')):
            try:
                layout_labels_once(context)
                raise AssertionError('Injected failure was ignored')
            except ValueError as error:
                assert str(error) == 'injected packing failure'
        for label, matrix, mode, entry in snapshots:
            assert label.rotation_mode == mode and label['qc_annotation'] == entry
            np.testing.assert_allclose(label.matrix_basis, matrix, atol=1e-6)
        for leader, endpoint in endpoints:
            np.testing.assert_allclose(leader.data.splines[0].points[1].co, endpoint, atol=1e-6)
        handlers_before = tuple(bpy.app.handlers.depsgraph_update_post)
        count = layout_labels_once(context, gap=8., max_shift=400.)
        assert count >= len(labels)
        context.view_layer.update()
        rectangles = []
        for label in labels:
            entry = json.loads(label['qc_annotation'])
            leader, anchor = anchors[entry['id']]
            assert tuple(leader.data.splines[0].points[0].co) == anchor
            np.testing.assert_allclose(leader.data.splines[0].points[1].co[:3], label.location, atol=1e-6)
            assert entry['label_layout']['update'].startswith('one shot')
            projected = [world_to_camera_view(context.scene, camera, label.matrix_world @ Vector(p)) for p in label.bound_box]
            points = np.array([[p.x * 640, p.y * 480] for p in projected])
            low, high = points.min(axis=0), points.max(axis=0)
            assert np.all(low >= -1e-4) and np.all(high <= [640.0001, 480.0001])
            rectangles.append((low, high))
        for i, (low, high) in enumerate(rectangles):
            for other_low, other_high in rectangles[:i]:
                assert np.any(high + 7.99 <= other_low) or np.any(other_high + 7.99 <= low)
        assert tuple(bpy.app.handlers.depsgraph_update_post) == handlers_before
        np.testing.assert_array_equal(np.array([v.co[:] for v in atom.data.vertices]), before)
        assert current_geometry(atom)[1] == identity
        return {'status': 'Passed', 'labels': len(labels), 'source': identity,
                'scope': 'actual projection, retained anchors/leaders and editable offsets; no continuous handlers'}
    finally:
        context.scene.camera = camera_before
        render.resolution_x, render.resolution_y, render.resolution_percentage = render_before


def check_vibration_framing_and_camera_isolation(context, atom):
    """Bounded actual geometry checks, no render and no Blender launch.

    Call with a bound vibration view in the parent's isolated session. Covers
    transformed atom spheres, wide/tall output, both projections, and failure
    cleanup of a constrained/parented source camera. Source arrays stay intact.
    """
    from mathutils import Vector
    from qcblender.blender.geometry import current_geometry
    from qcblender.blender.media_export import (temporary_media_settings, check_vibration_framing,
                                                _fit_vibration_camera, _camera_record)
    positions, identity = current_geometry(atom)
    vertices = np.array([v.co[:] for v in atom.data.vertices])
    scene = context.scene
    original = scene.camera
    camera_data = bpy.data.cameras.new('QC temporary framing validation')
    camera = bpy.data.objects.new('QC temporary framing validation', camera_data)
    target = bpy.data.objects.new('QC temporary framing target', None)
    context.collection.objects.link(camera)
    context.collection.objects.link(target)
    target.location = atom.matrix_world @ Vector(positions.mean(axis=0))
    camera.parent = target
    camera.location = (0, 0, 2)
    constraint = camera.constraints.new('TRACK_TO')
    constraint.target, constraint.track_axis, constraint.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
    scene.camera = camera
    results = []
    try:
        for kind in ('ORTHO', 'PERSP'):
            camera_data.type, camera_data.ortho_scale, camera_data.lens = kind, .1, 120
            camera_data.clip_start, camera_data.clip_end = .1, 2.5
            context.view_layer.update()
            record = _camera_record(camera)
            counts = (len(bpy.data.scenes), len(bpy.data.objects), len(bpy.data.cameras))
            for width, height in ((640, 360), (360, 640)):
                with temporary_media_settings(scene) as output:
                    assert output.camera != camera and output.camera.data != camera_data
                    assert output.camera.parent is None and not output.camera.constraints
                    before = check_vibration_framing(output, atom, width=width, height=height, camera=output.camera)
                    assert not before['fits'], before
                    after = _fit_vibration_camera(output, atom, width, height)
                    assert after['fits'], after
                    results.append(dict(kind=kind, resolution=[width, height], before=before, after=after))
                assert _camera_record(camera) == record
                assert (len(bpy.data.scenes), len(bpy.data.objects), len(bpy.data.cameras)) == counts
            try:
                with temporary_media_settings(scene) as output:
                    _fit_vibration_camera(output, atom, 320, 240)
                    raise RuntimeError('injected render failure')
            except RuntimeError as error:
                assert str(error) == 'injected render failure'
            assert (len(bpy.data.scenes), len(bpy.data.objects), len(bpy.data.cameras)) == counts
            assert _camera_record(camera) == record and camera.parent == target and len(camera.constraints) == 1
        np.testing.assert_array_equal(np.array([v.co[:] for v in atom.data.vertices]), vertices)
        np.testing.assert_array_equal(current_geometry(atom)[0], positions)
        assert current_geometry(atom)[1] == identity
        return dict(status='Passed', checks=results, scope='actual geometry and temporary camera ownership; no rendered image claim')
    finally:
        scene.camera = original
        bpy.data.objects.remove(camera, do_unlink=True)
        bpy.data.objects.remove(target, do_unlink=True)
        if camera_data.users == 0:
            bpy.data.cameras.remove(camera_data)
