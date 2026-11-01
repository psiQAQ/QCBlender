"""Actual registered-operator regression for coloring/restoring the same atom view."""
import json

import bpy
import numpy as np


def check_result_colors(context, atom):
    from qcblender.blender import scientific_results as results
    from qcblender.blender.atom_colors import atomic_material
    from qcblender.blender.graph import view_modifier
    from qcblender.blender.node_identity import socket_name, node_socket
    from qcblender.data import load_dataset

    context.view_layer.objects.active = atom
    atom.select_set(True)
    data = load_dataset(bpy.path.abspath(atom['qc_dataset']))
    source = {key: value.copy() for key, value in data.arrays.items()}
    results.refresh(atom)
    charge = next(t for t in results.tables(atom) if t['id'].startswith('native:charge:'))
    orbitals = next(t for t in results.tables(atom) if t['id'] == 'native:orbitals')
    state = atom.qc_results
    state.table = charge['id']
    state.text, state.page, state.use_minimum, state.descending = 'old filter', 8, True, True
    state.table = orbitals['id']
    assert state.text == '' and state.page == 1 and not state.use_minimum and not state.descending
    assert state.column == 'energy' and state.sort_by == 'energy'
    state.table = charge['id']
    modifier = view_modifier(atom)
    control = next(s for s in modifier.node_group.interface.items_tree
                   if s.item_type == 'SOCKET' and s.in_out == 'INPUT' and socket_name(s) == 'Material')
    original = modifier.get(control.identifier, control.default_value)
    counts = None
    for cycle in range(4):
        assert bpy.ops.qcblender.color_result(restore=False) == {'FINISHED'}
        material = atomic_material(atom)
        assert material and modifier[control.identifier] == material and material != original
        assert atom.get('qc_result_attribute')
        context.view_layer.update()
        evaluated = atom.evaluated_get(context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        assert len(mesh.vertices) > len(atom.data.vertices)
        fractions = mesh.attributes['qc_color_fraction']
        assert max(v.value for v in fractions.data) > min(v.value for v in fractions.data)
        evaluated.to_mesh_clear()
        legends = [child for child in atom.children if child.get('qc_atomic_result_legend')]
        assert len(legends) == 1 and not legends[0].hide_render
        legend = legends[0]
        for node in view_modifier(legend).node_group.nodes:
            if node.bl_idname == 'GeometryNodeStringToCurves':
                assert node_socket(node.inputs, 'Font').default_value is not None
        assert bpy.ops.qcblender.color_result(restore=True) == {'FINISHED'}
        assert modifier[control.identifier] == original and legend.hide_render
        assert not atom.get('qc_result_attribute') and not atom.get('qc_result_color_binding')
        method = data.metadata['charges'][0]['method']
        assert bpy.ops.qcblender.color_charge(method=method) == {'FINISHED'}
        assert modifier[control.identifier] == material
        assert not atom.get('qc_result_attribute')
        assert bpy.ops.qcblender.color_result(restore=True) == {'FINISHED'}
        current = (len(bpy.data.materials), len(bpy.data.node_groups), len(bpy.data.objects))
        if counts is not None:
            assert current == counts, (counts, current)
        counts = current
    assert bpy.ops.qcblender.color_result(restore=False) == {'FINISHED'}
    actual = load_dataset(bpy.path.abspath(atom['qc_dataset']))
    for key, value in source.items():
        np.testing.assert_array_equal(actual.arrays[key], value)
    return dict(status='Passed', cycles=4, counts=counts, table_switch='Passed',
                evaluated_color_attribute='Passed', source_arrays_unchanged=True,
                mapping=json.loads(atom['qc_atom_color_mapping']))
