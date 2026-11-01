"""One material and physical legend per atom view, shared by charge/result actions."""
import json

import bpy

from ..result_display import atomic_color_arrays
from .graph import view_modifier, tag_view
from .node_identity import frame_role, node_socket, socket_name


def _material_socket(modifier):
    return next(item for item in modifier.node_group.interface.items_tree
                if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and socket_name(item) == 'Material')


def remove_legacy_charge(obj):
    """Disconnect only the two generated charge frames, retaining other geometry."""
    modifier = view_modifier(obj)
    tree = modifier.node_group
    if not tree.get('qc_charge_mapping'):
        return
    roles = {'Charge: attributes and colors', 'Legend: range and labels'}
    frames = {node for node in tree.nodes if node.type == 'FRAME' and frame_role(node) in roles}
    owned = {node for node in tree.nodes if node.parent in frames} | frames
    incoming = {link.from_socket for link in tree.links if link.to_node in owned and link.from_node not in owned
                and link.to_socket.type == 'GEOMETRY'}
    outgoing = [link.to_socket for link in tree.links if link.from_node in owned and link.to_node not in owned
                and link.to_socket.type == 'GEOMETRY']
    if len(frames) != 2 or len(incoming) != 1 or len(outgoing) != 1:
        raise ValueError('Legacy charge nodes are customized; restore an unmodified atom view before recoloring')
    if tree.users > 1:
        from .node_identity import adopt_generated_copy
        modifier.node_group = tree.copy()
        adopt_generated_copy(modifier.node_group)
        remove_legacy_charge(obj)
        return
    tree.links.new(next(iter(incoming)), outgoing[0])
    for node in list(owned - frames) + list(frames):
        tree.nodes.remove(node)
    for item in list(tree.interface.items_tree):
        if item.item_type == 'SOCKET' and (socket_name(item).startswith(('Charge ', 'Legend ')) or socket_name(item) == 'Show Legend'):
            tree.interface.remove(item)
    for key in ('qc_charge_mapping', 'qc_legend_layout', 'qc_legend_mapping'):
        if key in tree:
            del tree[key]
    tag_view(tree)


def atomic_material(obj):
    return next((mat for mat in obj.data.materials if mat and mat.get('qc_atomic_color_map')), None)


def _legend(obj, mat, limits, title, visible):
    from .views import socket
    from .scalars import add_legend
    legends = [child for child in obj.children if child.get('qc_atomic_result_legend')]
    if len(legends) > 1:
        raise ValueError('This atom view has multiple result legends')
    if legends:
        legend = legends[0]
    else:
        mesh = bpy.data.meshes.new('QC atomic result legend')
        legend = bpy.data.objects.new(obj.name + ' / result legend', mesh)
        obj.users_collection[0].objects.link(legend)
        legend.parent = obj
        legend['qc_atomic_result_legend'] = True
        legend['qc_view_kind'] = 'atomic_result_legend'
        tree = bpy.data.node_groups.new('QC atomic result legend', 'GeometryNodeTree')
        socket(tree, 'Geometry', 'NodeSocketGeometry')
        socket(tree, 'Geometry', 'NodeSocketGeometry', 'OUTPUT')
        for name, value in zip(('Result Minimum', 'Result Center', 'Result Maximum'), limits):
            socket(tree, name, 'NodeSocketFloat', default=value)
        inputs, output = tree.nodes.new('NodeGroupInput'), tree.nodes.new('NodeGroupOutput')
        tree.links.new(node_socket(inputs.outputs, 'Geometry'), node_socket(output.inputs, 'Geometry'))
        legend.modifiers.new('QC result legend', 'NODES').node_group = tree
        tag_view(tree)
        add_legend(legend, mat, 'Result Minimum', 'Result Center', 'Result Maximum', title)
        tag_view(tree)
    modifier = view_modifier(legend)
    for item in modifier.node_group.interface.items_tree:
        if item.item_type != 'SOCKET' or item.in_out != 'INPUT':
            continue
        name = socket_name(item)
        if name in ('Result Minimum', 'Result Center', 'Result Maximum'):
            modifier[item.identifier] = limits[('Result Minimum', 'Result Center', 'Result Maximum').index(name)]
        elif name == 'Show Legend':
            modifier[item.identifier] = True
        elif name == 'Legend Length' and not legends:
            modifier[item.identifier] = 3
    from .node_identity import label_role
    for node in modifier.node_group.nodes:
        if label_role(node) == 'QC Legend Title':
            node_socket(node.inputs, 'String').default_value = title
    legend.hide_set(not visible)
    legend.hide_render = not visible
    legend.update_tag()
    return legend


def apply_atom_colors(obj, values, limits, mode, title, *, show_legend=True, preset=None):
    from .geometry import writable_atom_mesh
    from .scalars import scalar_material
    modifier = view_modifier(obj)
    if modifier.node_group.get('qc_color_mapping'):
        raise ValueError('This view already uses a scalar field for color; use a separate atom view for charges')
    arrays = atomic_color_arrays(values, len(obj.data.vertices), limits, mode)
    writable_atom_mesh(obj)
    remove_legacy_charge(obj)
    modifier = view_modifier(obj)
    control = _material_socket(modifier)
    previous = modifier.get(control.identifier, control.default_value)
    if not previous or not previous.get('qc_atomic_color_map'):
        # The interface default is the original element material in older result views.
        if obj.get('qc_result_attribute') and previous and not previous.get('qc_atomic_color_map'):
            previous = control.default_value
        if previous:
            if previous.name not in obj.data.materials:
                obj.data.materials.append(previous)
            obj['qc_element_material_name'] = previous.name
    mat = atomic_material(obj)
    if mat is None:
        mat = scalar_material()
        mat['qc_atomic_color_map'] = True
        obj.data.materials.append(mat)
    if preset:
        from ..color_presets import get_preset
        from .color_presets import _write_ramp
        chosen = get_preset(preset)
        ramp = next(node.color_ramp for node in mat.node_tree.nodes if node.get('qc_role') == 'color_ramp')
        _write_ramp(ramp, {name: getattr(chosen, name) for name in ('elements', 'color_mode', 'interpolation', 'hue_interpolation')})
    for name, dtype, payload in (
            ('qc_result_value', 'FLOAT', arrays[0]), ('qc_result_valid', 'BOOLEAN', arrays[1]),
            ('qc_color_fraction', 'FLOAT', arrays[2]), ('qc_sample_valid', 'BOOLEAN', arrays[1])):
        attribute = obj.data.attributes.get(name) or obj.data.attributes.new(name, dtype, 'POINT')
        attribute.data.foreach_set('value', payload)
    ramp = next(node.color_ramp for node in mat.node_tree.nodes if node.get('qc_role') == 'color_ramp')
    invert = next(node.outputs[0].default_value for node in mat.node_tree.nodes if node.get('qc_role') == 'color_invert')
    colors = [component for fraction, valid in zip(arrays[2], arrays[1])
              for component in (ramp.evaluate(abs(invert - fraction)) if valid else (1., 0., 1., 1.))]
    attribute = obj.data.attributes.get('qc_result_color') or obj.data.attributes.new('qc_result_color', 'FLOAT_COLOR', 'POINT')
    attribute.data.foreach_set('color', colors)
    modifier[control.identifier] = mat
    _legend(obj, mat, limits, title, show_legend)
    obj['qc_atom_color_mapping'] = json.dumps(dict(mode=mode, minimum=limits[0], center=limits[1], maximum=limits[2], title=title))
    obj.data.update()
    obj.update_tag()


def restore_atom_colors(obj):
    from .geometry import writable_atom_mesh
    writable_atom_mesh(obj)
    remove_legacy_charge(obj)
    modifier = view_modifier(obj)
    control = _material_socket(modifier)
    mat = bpy.data.materials.get(obj.get('qc_element_material_name', '')) or control.default_value
    if mat is None:
        raise ValueError('The original element material is no longer available')
    modifier[control.identifier] = mat
    for child in obj.children:
        if child.get('qc_atomic_result_legend'):
            child.hide_set(True)
            child.hide_render = True
    for key in ('qc_result_attribute', 'qc_result_color_binding', 'qc_atom_color_mapping', 'qc_charge_method'):
        if key in obj:
            del obj[key]
    obj.update_tag()
