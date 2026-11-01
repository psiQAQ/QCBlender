"""One-shot color ranges on the existing scalar mapping inputs."""
from ..i18n import error_text, iface, ui_layout
from ..color_mapping import validate_range
from .node_identity import node_socket, socket_name
import json

import bpy
from bpy.props import BoolProperty, FloatProperty

from .graph import view_modifier
from .jobs import Job
from .source_browser import binding_key, color_mapping, mapped_field
from .ui import AsyncOperation

RANGE_NAMES = ('Color Minimum', 'Color Center', 'Color Maximum')


def range_inputs(obj):
    color_mapping(obj)
    modifier = view_modifier(obj)
    tree = modifier.node_group
    color = next(node for node in tree.nodes if node.bl_idname == 'GeometryNodeGroup'
                 and node.node_tree and node.node_tree.get('qc_asset_id') == 'qc.color_scalar.v2')
    identifiers = []
    for name in RANGE_NAMES:
        inputs = [s for s in tree.interface.items_tree if s.item_type == 'SOCKET'
                  and s.in_out == 'INPUT' and socket_name(s) == name and s.socket_type == 'NodeSocketFloat']
        links = node_socket(color.inputs, name).links
        if (len(inputs) != 1 or inputs[0].identifier not in modifier or len(links) != 1
                or links[0].from_node.type != 'GROUP_INPUT'
                or links[0].from_socket.identifier != inputs[0].identifier):
            raise ValueError('Color range inputs are missing or customized')
        identifiers.append(inputs[0].identifier)
    return modifier, identifiers


def apply_range(obj, values, mode=None, *, auto_upgrade_copy=True):
    mode = obj.get('qc_color_range_mode', 'FREE') if mode is None else mode
    if len(values) != 3:
        raise ValueError('Color range needs minimum, center and maximum')
    values = validate_range(*values, mode)
    modifier, identifiers = range_inputs(obj)
    original = modifier.node_group
    properties = {key: modifier[key] for key in modifier.keys()}
    records = {key: obj.get(key) for key in ('qc_color_range_mode', 'qc_zero_mapping_original_graph')}
    fake_user = original.use_fake_user
    try:
        if original.get('qc_legend_mapping') != 2 or not original.get('qc_scalar_clip'):
            if not auto_upgrade_copy:
                raise ValueError('Use Upgrade Zero-Anchored Color Mapping first; the saved graph is retained')
            upgrade_zero_mapping(obj)
            modifier, identifiers = range_inputs(obj)
        for key, value in zip(identifiers, values):
            modifier[key] = value
        obj['qc_color_range_mode'] = mode
        obj.update_tag()
    except Exception:
        failed_copy = modifier.node_group
        modifier.node_group = original
        for key in set(modifier.keys()) - properties.keys():
            del modifier[key]
        for key, value in properties.items():
            modifier[key] = value
        for key, value in records.items():
            if value is None:
                if key in obj:
                    del obj[key]
            else:
                obj[key] = value
        original.use_fake_user = fake_user
        if failed_copy != original and failed_copy.users == 0:
            bpy.data.node_groups.remove(failed_copy)
        raise


def upgrade_zero_mapping(obj):
    """Explicitly copy a recognized graph; retain original and custom materials."""
    from .node_identity import adopt_generated_copy
    from .graph import tag_view
    from .scalars import clip_color_value, upgrade_legend_mapping
    modifier, _ = range_inputs(obj)
    original = modifier.node_group
    if original.get('qc_legend_mapping') == 2 and original.get('qc_scalar_clip'):
        return
    properties = {key: modifier[key] for key in modifier.keys()}
    copy = None
    try:
        if not original.get('qc_legend_layout'):
            from .legend import upgrade_legend
            upgrade_legend(obj)
            copy = modifier.node_group
        else:
            copy = original.copy()
            adopt_generated_copy(copy)
        upgrade_legend_mapping(copy, *RANGE_NAMES)
        if not copy.get('qc_scalar_clip'):
            color = next(n for n in copy.nodes if n.bl_idname == 'GeometryNodeGroup'
                         and n.node_tree and n.node_tree.get('qc_asset_id') == 'qc.color_scalar.v2')
            value = node_socket(color.inputs, 'Value').links[0].from_socket
            inputs = next(n for n in copy.nodes if n.type == 'GROUP_INPUT')
            copy.links.new(clip_color_value(copy, inputs, value), node_socket(color.inputs, 'Value'))
        tag_view(copy)
        modifier.node_group = copy
        color_mapping(obj)
    except Exception:
        modifier.node_group = original
        for key in set(modifier.keys()) - properties.keys():
            del modifier[key]
        for key, value in properties.items():
            modifier[key] = value
        if copy is not None and copy.users == 0:
            bpy.data.node_groups.remove(copy)
        raise
    obj.update_tag()
    original.use_fake_user = True
    obj['qc_zero_mapping_original_graph'] = original.name


class QCBLENDER_OT_zero_color_center(bpy.types.Operator):
    bl_idname = 'qcblender.zero_color_center'
    bl_label = 'Anchor Color Center at Zero'
    bl_description = 'Keep the current minimum and maximum; use the corresponding half of the color map for one-sided ranges'
    bl_options = {'REGISTER', 'UNDO'}
    auto_upgrade_copy: BoolProperty(name='Upgrade legacy node tree as independent copy if needed', default=True)

    @classmethod
    def poll(cls, context):
        return context.object is not None and bool(context.object.get('qc_color_source'))

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=560)

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.use_property_split = False
        layout.prop(self, 'auto_upgrade_copy')

    def execute(self, context):
        try:
            modifier, keys = range_inputs(context.object)
            apply_range(context.object, (modifier[keys[0]], 0., modifier[keys[2]]), mode='ZERO',
                        auto_upgrade_copy=self.auto_upgrade_copy)
        except (ValueError, KeyError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        if context.area is not None:
            context.area.tag_redraw()
        return {'FINISHED'}


class QCBLENDER_OT_upgrade_zero_color_mapping(bpy.types.Operator):
    bl_idname = 'qcblender.upgrade_zero_color_mapping'
    bl_label = 'Upgrade Zero-Anchored Color Mapping'
    bl_description = 'Copy a recognized saved color graph and upgrade its legend and range clipping; keep the original graph and all custom materials'
    bl_options = {'REGISTER', 'UNDO'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=460)

    def draw(self, context):
        self.layout.label(text='Create an independent graph copy for this view.')
        self.layout.label(text='Original graph and materials remain available.')
        self.layout.label(text='Customized legend connections are refused.')

    def execute(self, context):
        try:
            upgrade_zero_mapping(context.object)
        except (ValueError, KeyError, TypeError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_free_color_center(bpy.types.Operator):
    bl_idname = 'qcblender.free_color_center'
    bl_label = 'Use Free Color Center'
    bl_description = 'Keep both limits and set a freely chosen interior color center'
    bl_options = {'REGISTER', 'UNDO'}
    auto_upgrade_copy: BoolProperty(name='Upgrade legacy node tree as independent copy if needed', default=True)
    center: FloatProperty(name='Center (field unit)', default=0.)

    def invoke(self, context, event):
        try:
            modifier, keys = range_inputs(context.object)
            low, mid, high = [float(modifier[key]) for key in keys]
            self.center = mid if low < mid < high else (low + high) / 2
        except (ValueError, KeyError, TypeError) as error:
            self.report({'ERROR'}, error_text(error)); return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=560)

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.use_property_split = False
        layout.prop(self, 'center')
        layout.prop(self, 'auto_upgrade_copy')

    def execute(self, context):
        try:
            modifier, keys = range_inputs(context.object)
            apply_range(context.object, (modifier[keys[0]], self.center, modifier[keys[2]]), mode='FREE',
                        auto_upgrade_copy=self.auto_upgrade_copy)
        except (ValueError, KeyError, TypeError) as error:
            self.report({'ERROR'}, error_text(error)); return {'CANCELLED'}
        if context.area is not None:
            context.area.tag_redraw()
        return {'FINISHED'}


def color_source(obj):
    volume, field, _ = mapped_field(obj)
    token = (volume.as_pointer(), binding_key(volume), volume['qc_field'], obj['qc_color_source'])
    return volume, field, token


class QCBLENDER_OT_symmetric_color_range(bpy.types.Operator):
    bl_idname = 'qcblender.symmetric_color_range'
    bl_label = 'Set Zero-Centered Color Range'
    bl_description = 'Set the active view color minimum, center and maximum to -R, 0 and +R in the bound field unit; the sampled field values are retained'
    bl_options = {'REGISTER', 'UNDO'}
    radius: FloatProperty(name='Positive limit R (field unit)', default=.05, min=0)

    @classmethod
    def poll(cls, context):
        return context.object is not None and bool(context.object.get('qc_color_source'))

    def invoke(self, context, event):
        try:
            modifier, keys = range_inputs(context.object)
            self.radius = max(abs(float(modifier[keys[0]])), abs(float(modifier[keys[2]])))
        except (ValueError, KeyError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        ui_layout(self.layout).prop(self, 'radius')
        unit = json.loads(context.object['qc_color_source']).get('unit', 'unknown')
        ui_layout(self.layout).label(text=iface('−R / 0 / +R [{value0}]', value0=unit))

    def execute(self, context):
        try:
            apply_range(context.object, (-self.radius, 0., self.radius))
        except (ValueError, KeyError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_read_color_range(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.read_color_range'
    bl_label = 'Read Valid Color Field Range'
    bl_description = 'Scan valid samples of the bound color field and apply their minimum, midpoint and maximum to the active view color range; invalid grid points are excluded'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.object is not None and bool(context.object.get('qc_color_source'))

    def begin(self, context):
        self._target = context.object
        modifier, keys = range_inputs(self._target)
        self._tree = modifier.node_group
        self._before = tuple(modifier[key] for key in keys)
        volume, self._field, self._binding = color_source(self._target)
        directory, digest = binding_key(volume)
        return Job('field_range', dataset=directory, dataset_sha256=digest,
                   field_array=self._field['array'])

    def accept(self, context, report):
        if context.object != self._target or self._target.name not in context.scene.objects:
            raise ValueError('Active view changed; color range was not applied')
        volume, field, token = color_source(self._target)
        modifier, keys = range_inputs(self._target)
        if (token != self._binding or modifier.node_group != self._tree
                or tuple(modifier[key] for key in keys) != self._before
                or report.get('dataset_sha256') != binding_key(volume)[1]
                or any(report.get(key) != field[key] for key in ('quantity', 'unit'))
                or report.get('field_array') != field['array']):
            raise ValueError('Color source or range changed during reading; result was not applied')
        values = [report[key] for key in ('minimum', 'center', 'maximum')]
        if self._target.get('qc_color_range_mode', 'FREE') == 'ZERO':
            values[1] = 0.
        apply_range(self._target, values)
        self.report({'INFO'}, iface('Read {value0} valid grid points [{value1}]', value0=report['valid_count'], value1=field['unit']))
