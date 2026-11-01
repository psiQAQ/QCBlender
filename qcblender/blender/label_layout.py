"""One-shot camera-space placement of native labels and their existing leaders."""
import json

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np

from ..appearance_presets import layout_rectangles
from ..i18n import error_text, ui_layout


def layout_labels_once(context, gap=8., max_shift=1000., projection='CAMERA', align_to_projection=True):
    from .annotations import _atom_view, prepare_annotations
    from .geometry import current_geometry
    camera, owner = context.scene.camera, _atom_view(context)
    if projection == 'CAMERA' and camera is None:
        raise ValueError('Set an active scene camera before arranging labels')
    if owner is None:
        raise ValueError('Select a QC atom view or its annotation')
    if projection == 'CAMERA' and camera.data.type not in ('PERSP', 'ORTHO'):
        raise ValueError('Label layout requires a perspective or orthographic camera')
    positions, record = current_geometry(owner)
    prepared = prepare_annotations(owner, positions, record)
    prepared = [item for item in prepared if item[1]['visible'] and not item[0].hide_render]
    if not prepared:
        raise ValueError('The atom view has no visible annotation labels')
    context.view_layer.update()
    render = context.scene.render
    if projection == 'CAMERA':
        width, height = render.resolution_x * render.resolution_percentage / 100, render.resolution_y * render.resolution_percentage / 100
        rotation = camera.matrix_world.to_quaternion()
        projection_record = dict(projection='camera', camera=camera.name)
        def project(point):
            result = world_to_camera_view(context.scene, camera, point)
            if result.z <= 0:
                raise ValueError('A label is behind the camera; adjust the view before arranging')
            return np.asarray([result.x * width, result.y * height])
    elif projection == 'VIEWPORT':
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        candidates = [context.area] if context.area and context.area.type == 'VIEW_3D' else [a for a in context.screen.areas if a.type == 'VIEW_3D']
        if len(candidates) != 1:
            raise ValueError('Run label layout from the intended 3D viewport')
        area = candidates[0]
        region = next(r for r in area.regions if r.type == 'WINDOW')
        view = area.spaces.active.region_3d
        width, height, rotation = region.width, region.height, view.view_rotation
        projection_record = dict(projection='viewport', view_matrix=[list(row) for row in view.view_matrix])
        def project(point):
            result = location_3d_to_region_2d(region, view, point)
            if result is None:
                raise ValueError('A label is behind the current viewport; adjust the view before arranging')
            return np.asarray(result)
    else:
        raise ValueError('Choose camera or viewport label projection')

    # Facing labels changes their projected bounds, so include orientation in the
    # same transaction as placement, records and leader endpoints.
    snapshots = []
    for label, _, _, _, parts in prepared:
        snapshots.append((label, label.matrix_basis.copy(), label.rotation_mode,
                          label.rotation_euler.copy(), label.rotation_quaternion.copy(),
                          tuple(label.rotation_axis_angle), label['qc_annotation'],
                          [(role, part, part['qc_annotation'],
                            part.data.splines[0].points[1].co.copy() if role == 'LEADER' else None)
                           for role, (part, _) in parts.items()]))
    try:
        if align_to_projection:
            for label, _, _, _, _ in prepared:
                label.rotation_mode = 'QUATERNION'
                label.rotation_quaternion = label.parent.matrix_world.to_quaternion().inverted() @ rotation
            context.view_layer.update()
        centers, sizes = [], []
        for label, _, _, _, _ in prepared:
            corners = np.asarray([project(label.matrix_world @ Vector(p)) for p in label.bound_box])
            centers.append((corners.min(axis=0) + corners.max(axis=0)) / 2)
            sizes.append(np.maximum(corners.max(axis=0) - corners.min(axis=0), [1, 1]))
        result = layout_rectangles(centers, sizes, gap, max_shift, bounds=(width, height))
        inverse = owner.matrix_world.to_3x3().inverted()
        right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
        changes, projected_boxes = [], []
        for item, before, after in zip(prepared, centers, result):
            label, entry, anchor, _, parts = item
            world = label.matrix_world.translation
            pixel = project(world)
            jacobian = np.column_stack((project(world + right) - pixel, project(world + up) - pixel))
            try:
                dx, dy = np.linalg.solve(jacobian, after - before)
            except np.linalg.LinAlgError as exc:
                raise ValueError('Camera projection cannot resolve label displacement') from exc
            location = label.location + inverse @ (right * float(dx) + up * float(dy))
            world_shift = owner.matrix_world.to_3x3() @ (location - label.location)
            corners = np.asarray([project(label.matrix_world @ Vector(p) + world_shift) for p in label.bound_box])
            low, high = corners.min(axis=0), corners.max(axis=0)
            if np.any(low < -.01) or np.any(high > np.asarray([width, height]) + .01):
                raise ValueError('A label would leave the camera frame; reduce its size or face annotations to the camera')
            for other_low, other_high in projected_boxes:
                if not (np.any(high + gap - .01 <= other_low) or np.any(other_high + gap - .01 <= low)):
                    raise ValueError('Labels overlap in this projection; face annotations to the camera or increase the gap')
            projected_boxes.append((low, high))
            new_entry = dict(entry, offset=list(location - Vector(anchor)),
                             label_layout={**projection_record, 'frame': context.scene.frame_current,
                                           'resolution': [width, height], 'gap_pixels': gap,
                                           'pixel_shift': (after - before).tolist(), 'aligned_to_projection': bool(align_to_projection), 'update': 'one shot; manual offsets remain editable'})
            changes.append((label, location, new_entry, parts))
        # All camera/source/geometry work completes before any label is moved.
        for label, location, entry, parts in changes:
            label.location = location
            label['qc_annotation'] = json.dumps(entry, ensure_ascii=False)
            for role, (part, part_entry) in parts.items():
                part['qc_annotation'] = json.dumps(dict(part_entry, offset=entry['offset'], label_layout=entry['label_layout']), ensure_ascii=False)
                if role == 'LEADER':
                    part.data.splines[0].points[1].co = (*location, 1)
        context.view_layer.update()
        return len(changes)
    except Exception:
        for label, basis, mode, euler, quaternion, axis_angle, entry, parts in snapshots:
            label.rotation_mode = mode
            label.rotation_euler, label.rotation_quaternion = euler, quaternion
            label.rotation_axis_angle = axis_angle
            label.matrix_basis = basis
            label['qc_annotation'] = entry
            for role, part, part_entry, endpoint in parts:
                part['qc_annotation'] = part_entry
                if role == 'LEADER':
                    part.data.splines[0].points[1].co = endpoint
        context.view_layer.update()
        raise


class QCBLENDER_OT_layout_labels_once(bpy.types.Operator):
    bl_idname = 'qcblender.layout_labels_once'
    bl_label = 'Arrange Labels for Current View Once'
    bl_description = 'Separate current-camera label rectangles once; retain atom anchors, leaders and editable offsets; no continuous tracking'
    bl_options = {'REGISTER', 'UNDO'}
    gap: FloatProperty(name='Gap (pixels)', default=8., min=0.)
    max_shift: FloatProperty(name='Maximum shift (pixels)', default=1000., min=1., max=10000.)
    align_to_projection: BoolProperty(name='Face labels to current projection before layout', default=True)
    projection: EnumProperty(name='Projection', items=[('VIEWPORT', 'Current viewport', ''), ('CAMERA', 'Scene camera', '')])

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=520)

    def draw(self, context):
        layout = ui_layout(self.layout)
        for name in ('gap', 'max_shift', 'align_to_projection', 'projection'):
            layout.prop(self, name)

    def execute(self, context):
        try:
            layout_labels_once(context, self.gap, self.max_shift, self.projection, self.align_to_projection)
        except (ValueError, KeyError, TypeError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error)); return {'CANCELLED'}
        return {'FINISHED'}
