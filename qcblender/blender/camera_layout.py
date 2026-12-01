"""Explicit camera-space layout, with persisted reversible display snapshots."""
import hashlib
import json
import textwrap

import bpy
import numpy as np
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

from ..camera_layout import fit_camera_points
from ..i18n import error_text, ui_layout
from .node_identity import label_role, node_socket, socket_name


class QCCameraLayoutItem(bpy.types.PropertyGroup):
    object: PointerProperty(type=bpy.types.Object)
    snapshot: StringProperty()


class QCCameraLayoutState(bpy.types.PropertyGroup):
    active: BoolProperty()
    original_camera: PointerProperty(type=bpy.types.Object)
    camera: PointerProperty(type=bpy.types.Object)
    objects: CollectionProperty(type=QCCameraLayoutItem)
    cameras: CollectionProperty(type=QCCameraLayoutItem)
    report: StringProperty()
    signature: StringProperty()


def display_objects(context, roots):
    from .camera import _renderable
    result = []
    for root in roots:
        for obj in (root, *root.children_recursive):
            # The Outliner eye hides only the viewport; it does not remove the
            # object from F12 or media export. Frame the render-visible objects.
            if obj not in result and _renderable(obj, context):
                result.append(obj)
    return result


def legend_controls(obj):
    """Adapt ordinary scalar legends and the owned nested Mayer legend."""
    for modifier in obj.modifiers:
        if modifier.type != 'NODES' or modifier.node_group is None:
            continue
        keys = {socket_name(s, modifier.node_group): s.identifier for s in modifier.node_group.interface.items_tree
            if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
        if 'Show Legend' in keys and modifier.get(keys['Show Legend'], False):
            yield dict(obj=obj, modifier=modifier, keys=keys, node=None, tree=modifier.node_group)
        for node in modifier.node_group.nodes:
            if node.get('qc_mayer_part') == 'bonds' and node.node_tree and node_socket(node.inputs, 'Show Legend').default_value:
                yield dict(obj=obj, modifier=modifier, keys={}, node=node, tree=node.node_tree)


def legend_value(control, name, value=None):
    if control['node'] is not None:
        socket = node_socket(control['node'].inputs, name)
        if value is None:
            return socket.default_value
        socket.default_value = value
    else:
        modifier, key = control['modifier'], control['keys'][name]
        if value is None:
            return modifier[key]
        modifier[key] = value
    control['obj'].update_tag()


def snapshot(obj):
    record = dict(matrix_basis=[list(row) for row in obj.matrix_basis], rotation_mode=obj.rotation_mode,
        annotation=obj.get('qc_annotation'), legends=[], size=obj.data.size if obj.type == 'FONT' else None,
        body=obj.data.body if obj.type == 'FONT' else None)
    if obj.type == 'CURVE' and obj.get('qc_annotation'):
        record['splines'] = [[list(p.co) for p in s.points] for s in obj.data.splines]
    for control in legend_controls(obj):
        values = {}
        for name in ('Show Legend', 'Legend Position', 'Legend Rotation', 'Legend Length', 'Legend Width', 'Legend Text Size', 'Legend Vertical'):
            value = legend_value(control, name)
            values[name] = value if isinstance(value, (bool, int, float, str)) else list(value)
        titles = {node.name: node_socket(node.inputs, 'String').default_value for node in control['tree'].nodes
            if label_role(node) == 'QC Legend Title'}
        title_alignment = {node.name: node_socket(node.inputs, 'Align Y').default_value for node in control['tree'].nodes
            if label_role(node) == 'QC Legend Title'}
        record['legends'].append(dict(modifier=control['modifier'].name,
            node=control['node'].name if control['node'] else None, values=values, titles=titles,
            title_alignment=title_alignment))
    return record


def restore_snapshot(obj, record):
    obj.rotation_mode = record['rotation_mode']
    obj.matrix_basis = Matrix(record['matrix_basis'])
    if record['annotation'] is not None:
        obj['qc_annotation'] = record['annotation']
    if record['size'] is not None:
        obj.data.size, obj.data.body = record['size'], record['body']
    if 'splines' in record:
        for spline, coordinates in zip(obj.data.splines, record['splines']):
            for point, coordinate in zip(spline.points, coordinates):
                point.co = coordinate
    for saved in record['legends']:
        modifier = obj.modifiers.get(saved['modifier'])
        if modifier is None or modifier.node_group is None:
            raise ValueError(obj.name + ': saved legend modifier no longer exists')
        node = modifier.node_group.nodes.get(saved['node']) if saved['node'] else None
        control = dict(obj=obj, modifier=modifier, node=node, tree=node.node_tree if node else modifier.node_group,
            keys={socket_name(s, modifier.node_group): s.identifier for s in modifier.node_group.interface.items_tree
                  if s.item_type == 'SOCKET' and s.in_out == 'INPUT'})
        for name, value in saved['values'].items():
            legend_value(control, name, value)
        for name, title in saved['titles'].items():
            node_socket(control['tree'].nodes[name].inputs, 'String').default_value = title
        for name, alignment in saved.get('title_alignment', {}).items():
            node_socket(control['tree'].nodes[name].inputs, 'Align Y').default_value = alignment
    obj.update_tag()


def _world(obj, positions):
    matrix = np.asarray(obj.matrix_world)
    return np.asarray(positions) @ matrix[:3, :3].T + matrix[:3, 3]


def source_motion(obj, motion, first=1, last=0):
    """Source geometry plus conservative atom/arrow and measurement envelopes."""
    from .linked_selection import dataset
    from .geometry import current_geometry
    from .analysis_overlay import display_atoms
    from ..geometry import scientific_geometry
    from .annotations import prepare_annotations
    data = dataset(obj)
    positions, record = current_geometry(obj, data)
    _, radii, visible = display_atoms(obj, bpy.context.scene, include_bonds=True)
    # Bond-only styles still require their atoms' bond radii in the envelope.
    from .graph import view_modifier
    modifier = view_modifier(obj)
    values = {socket_name(s, modifier.node_group): modifier.get(s.identifier, getattr(s, 'default_value', None))
        for s in modifier.node_group.interface.items_tree if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
    radii = np.maximum(radii, float(values.get('Bond Radius', 0.)))
    frames, records, annotation_points, bodies = [], [], [], {}
    if motion == 'VIBRATION' and 'mode_display_displacements' in data.arrays:
        displacement = data.arrays['mode_display_displacements'][obj.qc_settings.active_mode]
        amplitude = float(values['Amplitude (angstrom)'])
        frames = [positions - amplitude * displacement, positions + amplitude * displacement]
        records = [record, record]
        if values.get('Show Displacement Vectors'):
            # Arrows start at the displaced atoms and extend by amplitude * mode.
            frames += [frame + amplitude * displacement for frame in tuple(frames)]
            records += [record, record]
            radii = np.maximum(radii, float(values.get('Vector Radius', .03)) * 2.5)
    elif motion == 'PATH':
        kind = 'irc' if obj.get('qc_irc') else 'trajectory' if 'trajectory' in data.metadata else 'optimization'
        array = data.arrays['irc_positions'] if kind == 'irc' else data.arrays[data.metadata[kind]['array']]
        last = last or len(array)
        if not 1 <= first <= last <= len(array):
            raise ValueError(obj.name + ': source frame range is outside the recorded path')
        for step in range(first, last + 1):
            points, geometry = scientific_geometry(data, kind, step)
            geometry['dataset_sha256'] = obj['qc_dataset_sha256']
            frames.append(points)
            records.append(geometry)
    else:
        frames, records = [positions], [record]
    for points, geometry in zip(frames, records):
        annotation_geometry = positions if motion == 'VIBRATION' else points
        for label, entry, anchor, body, parts in prepare_annotations(obj, annotation_geometry, geometry):
            if not entry['visible'] or label.hide_render:
                continue
            bodies.setdefault(label.name, []).append(body)
            annotation_points.append(anchor)
            for path in parts.geometry.get('dashes', []):
                annotation_points.extend(path)
            annotation_points.extend(parts.geometry.get('arc', []))
            for plane in parts.geometry.get('planes', []):
                annotation_points.extend(plane)
    corners = np.asarray([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
    envelope = np.asarray(frames)[:, visible, None, :] + radii[None, visible, None, None] * corners[None, None, :, :]
    points = list(envelope.reshape(-1, 3)) + annotation_points
    # A controlled vdW shell does not follow display-only vibrational displacement.
    for child in obj.children:
        if child.get('qc_view_kind') == 'vdw_shell' and not child.hide_render:
            from .camera import _view_points
            world = _view_points(child, bpy.context.evaluated_depsgraph_get())
            points.extend(obj.matrix_world.inverted() @ Vector(p) for p in world)
    return _world(obj, points), bodies


def geometry_points(context, objects, *, motion='CURRENT', first=1, last=0, motion_roots=None):
    from .camera import _mesh_points, _view_points
    points, bodies = [], {}
    controls = [control for obj in objects for control in legend_controls(obj)]
    try:
        for control in controls:
            legend_value(control, 'Show Legend', False)
        context.view_layer.update()
        depsgraph = context.evaluated_depsgraph_get()
        for obj in objects:
            if obj.type == 'FONT' or obj.get('qc_atomic_result_legend'):
                continue
            if (motion != 'CURRENT' and obj.get('qc_view_kind') == 'atoms' and not obj.get('qc_display_only')
                    and (motion_roots is None or obj in motion_roots)):
                if (motion == 'VIBRATION' and 'qc_mode_index' in obj or motion == 'PATH' and
                        any(key in obj for key in ('qc_irc_step', 'qc_trajectory_frame', 'qc_optimization_step'))):
                    extent, texts = source_motion(obj, motion, first, last)
                    points.extend(extent)
                    bodies.update(texts)
            if obj.type in ('MESH', 'CURVE', 'SURFACE', 'VOLUME', 'META'):
                try:
                    if obj.type == 'CURVE':
                        # Curve.bound_box can include a unit-radius envelope even
                        # when the rendered bevel is only a few thousandths of A.
                        rendered = _mesh_points(obj.evaluated_get(depsgraph), obj.matrix_world, limit=2**31)
                        if len(rendered):
                            points.extend(rendered)
                            continue
                    points.extend(_view_points(obj, depsgraph))
                except ValueError:
                    if obj.get('qc_view_kind') not in ('aicd',) and not obj.children:
                        raise
    finally:
        for control in controls:
            legend_value(control, 'Show Legend', True)
        context.view_layer.update()
    if not points:
        raise ValueError('Selected QC views have no visible render geometry')
    return np.asarray(points, float), bodies, controls


def _camera_frame(scene, camera):
    from .media_export import _camera_frame as camera_frame
    return camera_frame(scene, camera, scene.render.resolution_x, scene.render.resolution_y)


def fit_camera(scene, camera, world_points, margin=.05, right_fraction=0.):
    inverse = np.asarray(camera.matrix_world.normalized().inverted())
    local = world_points @ inverse[:3, :3].T + inverse[:3, 3]
    plan = fit_camera_points(local, camera.data.type, _camera_frame(scene, camera), margin=margin,
        right_fraction=right_fraction, clip_start=camera.data.clip_start)
    if camera.data.type == 'ORTHO':
        camera.data.ortho_scale *= plan['scale']
    camera.matrix_world.translation += camera.matrix_world.to_quaternion() @ Vector(plan['offset'])
    camera.data.clip_start, camera.data.clip_end = plan['clip_start'], max(camera.data.clip_end, plan['clip_end'])
    return plan


def _project(scene, camera, point):
    projected = world_to_camera_view(scene, camera, Vector(point))
    if projected.z <= 0:
        raise ValueError('Display text is behind the camera')
    factor = scene.render.resolution_percentage / 100
    return np.asarray([projected.x * scene.render.resolution_x * factor,
                       projected.y * scene.render.resolution_y * factor])


def _world_at_pixel(scene, camera, pixel, depth):
    frame = _camera_frame(scene, camera)
    edges = frame[:, :2] / -frame[:, 2, None] * depth if camera.data.type == 'PERSP' else frame[:, :2]
    low, high = edges.min(axis=0), edges.max(axis=0)
    factor = scene.render.resolution_percentage / 100
    xy = low + np.asarray(pixel) / [scene.render.resolution_x * factor, scene.render.resolution_y * factor] * (high - low)
    return camera.matrix_world @ Vector((*xy, -depth))


def _units_per_pixel(scene, camera, world):
    point = _project(scene, camera, world)
    up = camera.matrix_world.to_quaternion() @ Vector((0, 1, 0))
    length = float(np.linalg.norm(_project(scene, camera, Vector(world) + up) - point))
    if length <= 1e-12:
        raise ValueError('Camera cannot resolve display text size')
    return 1 / length


def _legend_points(context, control, *, calibration=False, title_only=False):
    """Evaluate only the existing legend branch on a short-lived display copy."""
    from .camera import _mesh_points
    obj = control['obj']
    duplicate, tree = obj.copy(), control['tree'].copy()
    try:
        duplicate.modifiers.clear()
        modifier = duplicate.modifiers.new('QC legend bounds', 'NODES')
        modifier.node_group = tree
        for item in tree.interface.items_tree:
            if item.item_type != 'SOCKET' or item.in_out != 'INPUT' or item.socket_type == 'NodeSocketGeometry':
                continue
            name = socket_name(item, tree)
            if control['node']:
                modifier[item.identifier] = node_socket(control['node'].inputs, name).default_value
            elif name in control['keys']:
                modifier[item.identifier] = control['modifier'].get(control['keys'][name], item.default_value)
        inputs = next(n for n in tree.nodes if n.type == 'GROUP_INPUT')
        switches = [link.to_node for link in node_socket(inputs.outputs, 'Show Legend').links
                    if link.to_node.bl_idname == 'GeometryNodeSwitch' and link.to_node.input_type == 'GEOMETRY']
        if len(switches) != 1:
            raise ValueError(obj.name + ': legend visibility branch is ambiguous')
        if calibration or title_only:
            title = next(n for n in tree.nodes if label_role(n) == 'QC Legend Title')
            if calibration:
                node_socket(title.inputs, 'String').default_value = '0'
            # Measure one glyph through the real font and node transforms. The
            # nominal font size is not its rendered height (notably for CJK).
            branch = title
            while branch.bl_idname != 'GeometryNodeSetMaterial':
                links = [link for socket in branch.outputs for link in socket.links]
                if len(links) != 1:
                    raise ValueError(obj.name + ': legend text branch is ambiguous')
                branch = links[0].to_node
            join = node_socket(branch.outputs, 'Geometry').links[0].to_node
            for link in list(node_socket(join.inputs, 'Geometry').links):
                if link.from_node != branch:
                    tree.links.remove(link)
        output = next(n for n in tree.nodes if n.type == 'GROUP_OUTPUT' and n.is_active_output)
        destination = node_socket(output.inputs, 'Geometry')
        for link in list(destination.links):
            tree.links.remove(link)
        tree.links.new(node_socket(switches[0].outputs, 'Output'), destination)
        duplicate.hide_render = True
        context.scene.collection.objects.link(duplicate)
        duplicate.matrix_world = obj.matrix_world.copy()
        context.view_layer.update()
        evaluated = duplicate.evaluated_get(context.evaluated_depsgraph_get())
        return _mesh_points(evaluated, evaluated.matrix_world, limit=2**31)
    finally:
        bpy.data.objects.remove(duplicate, do_unlink=True)
        bpy.data.node_groups.remove(tree)
        context.view_layer.update()


def arrange_legends(scene, camera, controls, points, pixel_size, right_fraction, margin):
    if not controls:
        return
    factor = scene.render.resolution_percentage / 100
    width, height = scene.render.resolution_x * factor, scene.render.resolution_y * factor
    inverse = camera.matrix_world.inverted()
    depth = float(np.median([- (inverse @ Vector(p)).z for p in points]))
    slot = height * (1 - 2 * margin) / len(controls)
    for index, control in enumerate(controls):
        obj = control['obj']
        if abs(max(obj.scale) - min(obj.scale)) > 1e-5:
            raise ValueError(obj.name + ': uniform object scale is required for pixel-sized legend text')
        center = _world_at_pixel(scene, camera, [width * (1 - right_fraction + .035), height * margin + slot * (index + .5)], depth)
        units = _units_per_pixel(scene, camera, center) / max(abs(obj.scale.x), 1e-12)
        values = {'Legend Position': obj.matrix_world.inverted() @ center,
            'Legend Rotation': (obj.matrix_world.to_quaternion().inverted() @ camera.matrix_world.to_quaternion()).to_euler(),
            'Legend Vertical': True, 'Legend Length': max(24., slot * .60) * units,
            'Legend Width': 12 * units, 'Legend Text Size': pixel_size * units}
        for key, value in values.items():
            legend_value(control, key, value)
        glyph = _legend_points(bpy.context, control, calibration=True)
        if not len(glyph):
            raise ValueError(obj.name + ': legend font has no measurable glyph')
        glyph_pixels = np.ptp([_project(scene, camera, p)[1] for p in glyph])
        if glyph_pixels <= 1e-6:
            raise ValueError(obj.name + ': legend font cannot be resolved in this camera')
        legend_value(control, 'Legend Text Size', values['Legend Text Size'] * pixel_size / glyph_pixels)
        for node in control['tree'].nodes:
            if label_role(node) != 'QC Legend Title':
                continue
            if control['tree'].users > 1:
                raise ValueError(obj.name + ': make the legend graph independent before arranging its title')
            socket = node_socket(node.inputs, 'String')
            title = socket.default_value.replace('\n', ' ').replace('：', '： ')
            columns = max(8, int(width * max(.08, right_fraction - .06) / (pixel_size * .6)))
            node_socket(node.inputs, 'Align Y').default_value = 'Bottom Baseline'
            previous = None
            for count in range(columns, 0, -1):
                wrapped = '\n'.join(textwrap.wrap(title, count, break_long_words=False, break_on_hyphens=False))
                if wrapped == previous:
                    continue
                socket.default_value, previous = wrapped, wrapped
                title_points = _legend_points(bpy.context, control, title_only=True)
                span = np.ptp([_project(scene, camera, p)[0] for p in title_points])
                if span <= width * (right_fraction - .025):
                    break
        vertices = _legend_points(bpy.context, control)
        if not len(vertices):
            raise ValueError(obj.name + ': physical legend has no visible geometry')
        projected = np.asarray([_project(scene, camera, p) for p in vertices])
        low, high = projected.min(axis=0), projected.max(axis=0)
        available = np.asarray([width * (right_fraction - .025), slot - 12])
        if np.any(high - low > available):
            required = high - low
            raise ValueError(obj.name + ': physical legend cannot fit at the chosen text pixel size'
                f' ({required[0]:.0f} x {required[1]:.0f} px; available {available[0]:.0f} x {available[1]:.0f} px)')
        desired = np.asarray([width * (1 - right_fraction / 2), height * margin + slot * (index + .5)])
        shifted = _world_at_pixel(scene, camera, _project(scene, camera, center) + desired - (low + high) / 2, depth)
        legend_value(control, 'Legend Position', obj.matrix_world.inverted() @ shifted)


def arrange_text(context, objects, bodies, *, pixel_size, right_fraction, margin, fixed):
    from ..appearance_presets import layout_rectangles
    scene, camera = context.scene, context.scene.camera
    labels = [obj for obj in objects if obj.type == 'FONT']
    if not labels:
        return 0
    rotation = camera.matrix_world.to_quaternion()
    factor = scene.render.resolution_percentage / 100
    width, height = scene.render.resolution_x * factor, scene.render.resolution_y * factor
    available = np.asarray([width * (1 - right_fraction - 2 * margin), height * (1 - 2 * margin)])
    origin = np.asarray([width * margin, height * margin])
    saved_bodies = {}
    for label in labels:
        if label.data.users != 1:
            raise ValueError(label.name + ': text data must be independent before layout')
        saved_bodies[label] = label.data.body
        label.rotation_mode = 'QUATERNION'
        parent_rotation = label.parent.matrix_world.to_quaternion() if label.parent else Matrix.Identity(4).to_quaternion()
        label.rotation_quaternion = parent_rotation.inverted() @ rotation
        # FONT size is in the object's coordinates. Keep its explicit scale editable.
        label.data.size = pixel_size * _units_per_pixel(scene, camera, label.matrix_world.translation) / max(label.matrix_world.to_scale())
    context.view_layer.update()
    for label in labels:
        corners = np.asarray([_project(scene, camera, label.matrix_world @ Vector(p)) for p in label.bound_box])
        glyph_height = float(np.ptp(corners[:, 1]))
        if glyph_height > 1e-6:
            label.data.size *= pixel_size * max(1, len(label.data.body.splitlines())) / glyph_height
    context.view_layer.update()
    centers, sizes, boxes = [], [], []
    extents = []
    try:
        for label in labels:
            corners = []
            for body in set(bodies.get(label.name, [label.data.body])):
                label.data.body = body
                context.view_layer.update()
                corners.extend(_project(scene, camera, label.matrix_world @ Vector(p)) for p in label.bound_box)
            corners = np.asarray(corners)
            low, high = corners.min(axis=0), corners.max(axis=0)
            extents.append((low, high))
            centers.append((low + high) / 2 - origin)
            sizes.append(np.maximum(high - low, [1, 1]))
        placed = layout_rectangles(centers, sizes, gap=8., max_shift=max(width, height), bounds=tuple(available))
        for label, before, after in zip(labels, centers, placed):
            world = label.matrix_world.translation.copy()
            depth = -(camera.matrix_world.inverted() @ world).z
            point = _project(scene, camera, world) + after - before
            label.matrix_world.translation = _world_at_pixel(scene, camera, point, depth)
            if label.get('qc_annotation'):
                entry = json.loads(label['qc_annotation'])
                from .annotations import prepare_annotations
                from .geometry import current_geometry
                positions, record = current_geometry(label.parent)
                item = next(item for item in prepare_annotations(label.parent, positions, record) if item[0] == label)
                entry['offset'] = list(label.location - Vector(item[2]))
                entry['size'] = label.data.size
                entry['label_layout'] = dict(projection='camera', camera=camera.name, fixed=bool(fixed),
                    fixed_location=list(label.location), offset=entry['offset'], resolution=[width, height],
                    pixel_size=pixel_size, update='fixed slot; update source text and leader anchor')
                for part in label.parent.children:
                    if part.get('qc_annotation'):
                        part_entry = json.loads(part['qc_annotation'])
                        if part_entry['id'] == entry['id']:
                            part['qc_annotation'] = json.dumps(dict(entry, role=part_entry['role']), ensure_ascii=False)
                if 'LEADER' in item[4]:
                    item[4]['LEADER'][0].data.splines[0].points[1].co = (*label.location, 1)
        context.view_layer.update()
        for label, (low, high), before, after in zip(labels, extents, centers, placed):
            low, high = low + after - before, high + after - before
            if np.any(low < origin - .1) or np.any(high > origin + available + .1):
                raise ValueError(label.name + ': text cannot fit the reserved camera region')
            for other, other_low, other_high in boxes:
                if not (np.any(high + 7.9 <= other_low) or np.any(other_high + 7.9 <= low)):
                    raise ValueError(label.name + ' / ' + other.name + ': camera text overlaps')
            boxes.append((label, low, high))
    finally:
        for label, body in saved_bodies.items():
            label.data.body = body
    return len(labels)


def visible_points(obj, depsgraph):
    from .camera import _view_points, _mesh_points, _has_bounds, _corners
    evaluated = obj.evaluated_get(depsgraph)
    if evaluated.type not in ('MESH', 'CURVE', 'SURFACE', 'FONT'):
        return _view_points(obj, depsgraph)
    points = list(_mesh_points(evaluated, evaluated.matrix_world, limit=2**31))
    for instance in depsgraph.object_instances:
        if instance.is_instance and instance.parent and instance.parent.original == obj and _has_bounds(instance.object):
            points.extend(_corners(instance.object, instance.matrix_world))
    return points


def check_layout(context, objects, extra_points=()):
    scene, camera = context.scene, context.scene.camera
    if camera is None:
        raise ValueError('Choose a scene camera before checking layout')
    context.view_layer.update()
    outside = []
    inverse = camera.matrix_world.inverted()
    def fits(points):
        for point in points:
            projected = world_to_camera_view(scene, camera, Vector(point))
            depth = -(inverse @ Vector(point)).z
            if (projected.x < -.001 or projected.x > 1.001 or projected.y < -.001 or projected.y > 1.001
                    or depth < camera.data.clip_start or depth > camera.data.clip_end):
                return False
        return True
    for obj in objects:
        if obj.type not in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'VOLUME', 'META'):
            continue
        try:
            points = visible_points(obj, context.evaluated_depsgraph_get())
        except ValueError:
            if obj.children or obj.get('qc_data_record'):
                continue
            raise
        if not fits(points):
            outside.append(obj.name)
    if len(extra_points) and not fits(extra_points):
        outside.append('source motion envelope')
    return dict(status='Passed' if not outside else 'Failed', fits=not outside, outside_objects=outside)


def layout_signature(scene, objects, motion):
    camera = scene.camera
    record = [camera.name if camera else None,
        [list(row) for row in camera.matrix_world] if camera else None,
        [camera.data.type, camera.data.ortho_scale, camera.data.lens, camera.data.shift_x, camera.data.shift_y,
         camera.data.clip_start, camera.data.clip_end] if camera else None,
        [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage,
         scene.render.pixel_aspect_x, scene.render.pixel_aspect_y]]
    for obj in objects:
        item = [obj.name, [list(row) for row in obj.matrix_world], obj.hide_render, obj.hide_viewport,
                obj.get('qc_dataset_sha256'), obj.get('qc_mode_index')]
        if motion == 'CURRENT':
            item += [obj.get('qc_irc_step'), obj.get('qc_trajectory_frame'), obj.get('qc_optimization_step')]
        for modifier in obj.modifiers:
            if modifier.type == 'NODES' and modifier.node_group:
                for key in modifier.keys():
                    value = modifier[key]
                    if isinstance(value, (bool, int, float, str)):
                        item += [key, value]
                    elif hasattr(value, 'to_list'):
                        item += [key, value.to_list()]
        record.append(item)
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def arrange_camera(context, roots, *, direction='CURRENT', motion='CURRENT', first=1, last=0,
                   pixel_size=20., margin=.05, right_fraction=.28, remember=True, after_layout=None,
                   owned_camera=False, fit=True, motion_roots=None):
    from .camera import subject_points
    from .media_export import _camera_record
    scene = context.scene
    objects = display_objects(context, roots)
    previous_camera = scene.camera
    snapshots = {obj: snapshot(obj) for obj in objects}
    serialized_snapshots = {obj: json.dumps(saved) for obj, saved in snapshots.items()}
    state = scene.qc_camera_layout
    existing = previous_camera is not None and (owned_camera or state.active and previous_camera == state.camera)
    created = not existing
    camera = None
    camera_before = _camera_record(previous_camera) if previous_camera else None
    try:
        if existing:
            camera = previous_camera
            if camera.parent or camera.constraints or camera.animation_data or camera.data.users > 1:
                raise ValueError('QC layout camera must be independent and unconstrained')
        elif previous_camera is not None:
            evaluated = previous_camera.evaluated_get(context.evaluated_depsgraph_get())
            camera = previous_camera.copy()
            camera.data = evaluated.data.copy()
            camera.animation_data_clear()
            camera.data.animation_data_clear()
            camera.constraints.clear()
            camera.parent = None
            camera.matrix_world = evaluated.matrix_world.copy()
            scene.collection.objects.link(camera)
        else:
            camera = bpy.data.objects.new('QC Layout Camera', bpy.data.cameras.new('QC Layout Camera'))
            scene.collection.objects.link(camera)
            camera.data.type = 'ORTHO'
            from .viewport_context import viewport_context
            rotation = viewport_context(context).view.view_rotation
            camera.rotation_mode, camera.rotation_quaternion = 'QUATERNION', rotation
            camera.location = rotation @ Vector((0, 0, 20))
        camera['qc_camera'] = True
        scene.camera = camera
        context.view_layer.update()
        points, bodies, controls = geometry_points(context, objects, motion=motion, first=first, last=last,
                                                  motion_roots=motion_roots)
        if direction in ('PCA', 'UNOBSTRUCTED'):
            from ..viewpoint import choose_orientation
            subject = subject_points(context, roots)
            if not len(subject):
                subject = points
            basis = np.asarray(camera.matrix_world.to_quaternion().to_matrix()).T
            result = choose_orientation(subject, mode=direction, reference_basis=basis,
                aspect=scene.render.resolution_x / scene.render.resolution_y)
            camera.rotation_mode = 'QUATERNION'
            camera.rotation_quaternion = Matrix(result.basis.T.tolist()).to_quaternion()
        elif direction == 'PLANE':
            planar = [obj for obj in roots if obj.get('qc_view_kind') in ('slice', 'projection')]
            if len(planar) != 1:
                raise ValueError('Select one slice or surface projection for a plane-facing camera')
            rotation = planar[0].matrix_world.to_quaternion()
            if planar[0].get('qc_view_kind') == 'slice':
                from .interaction import _control_value
                from mathutils import Euler
                rotation = rotation @ Euler(_control_value(planar[0], 'Rotation')).to_quaternion()
            camera.rotation_mode, camera.rotation_quaternion = 'QUATERNION', rotation
        context.view_layer.update()
        reserved = right_fraction if controls else 0.
        if fit:
            fit_camera(scene, camera, points, margin, reserved)
        context.view_layer.update()
        arrange_legends(scene, camera, controls, points, pixel_size, reserved, margin)
        labels = arrange_text(context, objects, bodies, pixel_size=pixel_size, right_fraction=reserved,
            margin=margin, fixed=motion != 'CURRENT')
        context.view_layer.update()
        check = check_layout(context, objects, points)
        if not check['fits']:
            raise ValueError('Camera layout does not fit: ' + ', '.join(check['outside_objects']))
        report = dict(check, camera=_camera_record(camera), objects=[obj.name for obj in objects],
            roots=[obj.name for obj in roots], motion=motion, first=first, last=last, pixel_size=pixel_size,
            legends=len(controls), labels=labels, right_fraction=reserved,
            comparison_scale='fixed camera and color domains; explicit reframe only')
        if after_layout is not None:
            after_layout(camera, points)
        if remember:
            if not state.active:
                state.original_camera = previous_camera
            seen = {item.object for item in state.objects}
            for obj, saved in snapshots.items():
                if obj not in seen:
                    entry = state.objects.add()
                    entry.object, entry.snapshot = obj, serialized_snapshots[obj]
            if created:
                state.cameras.add().object = camera
            state.active, state.camera = True, camera
            state.report = json.dumps(report)
            state.signature = layout_signature(scene, objects, motion)
        return report
    except Exception:
        for obj, saved in snapshots.items():
            restore_snapshot(obj, saved)
        scene.camera = previous_camera
        if camera is not None:
            if created:
                camera_data = camera.data
                bpy.data.objects.remove(camera, do_unlink=True)
                if camera_data.users == 0:
                    bpy.data.cameras.remove(camera_data)
            elif camera_before:
                camera.matrix_world = Matrix(camera_before['matrix_world'])
                camera.data.ortho_scale = camera_before['ortho_scale']
                camera.data.clip_start, camera.data.clip_end = camera_before['clip_start'], camera_before['clip_end']
        context.view_layer.update()
        raise


def restore_layout(scene):
    state = scene.qc_camera_layout
    if not state.active:
        return
    for item in state.objects:
        if item.object is None:
            raise ValueError('A camera layout object was removed; restore it with Undo first')
    for item in state.objects:
        restore_snapshot(item.object, json.loads(item.snapshot))
    scene.camera = state.original_camera
    for item in state.cameras:
        if item.object is not None:
            camera, data = item.object, item.object.data
            if any(camera.name in other.objects for other in bpy.data.scenes if other != scene):
                continue
            bpy.data.objects.remove(camera, do_unlink=True)
            if data.users == 0:
                bpy.data.cameras.remove(data)
    state.objects.clear()
    state.cameras.clear()
    state.active, state.report, state.signature = False, '', ''
    state.camera, state.original_camera = None, None


class QCBLENDER_OT_camera_layout(bpy.types.Operator):
    bl_idname = 'qcblender.camera_layout'
    bl_label = 'Arrange for Render Camera'
    bl_description = 'Arrange the selected QC views, labels and legends for a fixed render camera, or restore the original layout'
    bl_options = {'REGISTER', 'UNDO'}
    motion: EnumProperty(name='Framing range', items=[('CURRENT', 'Current geometry', ''),
        ('VIBRATION', 'Complete vibration cycle', ''), ('PATH', 'Source path range', '')])
    first: IntProperty(name='First source step', default=1, min=1)
    last: IntProperty(name='Last source step (0 = all)', default=0, min=0)
    pixel_size: FloatProperty(name='Text size (output pixels)', default=20., min=6., max=100.)
    margin: FloatProperty(name='Margin per side', default=.05, min=.01, max=.2)
    direction: EnumProperty(name='Viewing direction', items=[('CURRENT', 'Current camera / view', ''),
        ('PLANE', 'Face selected plane', ''), ('PCA', 'Principal Axes', ''), ('UNOBSTRUCTED', 'Reduce Overlap', '')])
    restore: BoolProperty(default=False, options={'SKIP_SAVE'})

    def invoke(self, context, event):
        if self.restore:
            return self.execute(context)
        return context.window_manager.invoke_props_dialog(self, width=480)

    def draw(self, context):
        layout = ui_layout(self.layout)
        for key in ('motion', 'direction', 'pixel_size', 'margin'):
            layout.prop(self, key)
        if self.motion == 'PATH':
            layout.prop(self, 'first')
            layout.prop(self, 'last')
        layout.label(text='Selection changes keep this camera and layout fixed')

    def execute(self, context):
        from .camera import selected_views
        from .output_ui import output_context
        try:
            if self.restore:
                restore_layout(context.scene)
            else:
                with output_context(context) as inputs:
                    arrange_camera(inputs, selected_views(inputs), direction=self.direction, motion=self.motion,
                        first=self.first, last=self.last, pixel_size=self.pixel_size, margin=self.margin)
        except (ValueError, OSError, KeyError, TypeError, RuntimeError, AttributeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


def draw_layout_controls(layout, context):
    layout.operator('qcblender.camera_layout')
    state = context.scene.qc_camera_layout
    if state.active:
        layout.operator('qcblender.camera_layout', text='Restore Camera Layout').restore = True
        record = json.loads(state.report)
        objects = [context.scene.objects.get(name) for name in record['objects']]
        if (any(obj is None for obj in objects) or
                state.signature != layout_signature(context.scene, objects, record['motion'])):
            layout.label(text='Camera, output size or display changed: arrange again', icon='ERROR')


def register():
    bpy.types.Scene.qc_camera_layout = PointerProperty(type=QCCameraLayoutState)


def unregister():
    if hasattr(bpy.types.Scene, 'qc_camera_layout'):
        del bpy.types.Scene.qc_camera_layout
