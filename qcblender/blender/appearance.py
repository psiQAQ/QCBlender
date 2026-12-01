"""Explicit display-only material presets and an independent van der Waals shell."""
import json

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty

from ..appearance_presets import get_preset
from ..i18n import error_text, iface
from .node_identity import node_socket


def apply_appearance(obj, identifier):
    from .copy_display import _state
    preset = get_preset(identifier)
    state = _state(obj)
    if state['kind'] not in ('atoms', 'field', 'slice'):
        raise ValueError('Appearance presets require an atom, surface or slice view')
    materials = {value[0] for value in state['materials'].values()}
    targets = []
    for mat in materials:
        if mat.library is not None or not mat.is_editable:
            raise ValueError('Appearance material is linked or read-only')
        shaders = [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']
        if len(shaders) != 1:
            raise ValueError('Appearance preset requires one Principled shader; custom shader graphs are retained')
        for name, value in preset.items():
            control = node_socket(shaders[0].inputs, name)
            if control.is_linked or control.is_property_readonly('default_value'):
                raise ValueError('Appearance input is linked or read-only: ' + name)
            targets.append((control, control.default_value, value))
    if not targets:
        raise ValueError('No standard display material was found')
    try:
        for control, _, value in targets:
            control.default_value = value
    except Exception:
        for control, before, _ in targets:
            control.default_value = before
        raise
    obj['qc_appearance_preset'] = identifier
    return len(materials)


def shell_owner(obj):
    if obj is not None and obj.get('qc_view_kind') == 'vdw_shell':
        obj = obj.parent
    if obj is None or obj.get('qc_view_kind') != 'atoms':
        raise ValueError('Select a QC atom view or its vdW shell')
    return obj


def vdw_shell(obj, opacity=.18, visible=True, quality=2):
    """Reuse the native atom mesh/radius attribute; never sample evaluated spheres."""
    from .geometry import current_geometry
    from .views import material, socket
    from .graph import tag_view
    owner = shell_owner(obj)
    current_geometry(owner)  # source/order validation before sharing its read-only input
    if not 0 <= opacity <= 1 or type(quality) is not int or not 1 <= quality <= 4:
        raise ValueError('vdW opacity must be 0..1 and quality 1..4')
    radii = owner.data.attributes.get('qc_vdw_radius')
    if (radii is None or radii.domain != 'POINT' or radii.data_type != 'FLOAT'
            or len(radii.data) != len(owner.data.vertices)
            or any(not item.value > 0 for item in radii.data)):
        raise ValueError('A positive native vdW radius is required for every atom; unknown radii are not invented')
    shells = [child for child in owner.children if child.get('qc_view_kind') == 'vdw_shell']
    if len(shells) > 1:
        raise ValueError('Atom view has multiple vdW shells; retain them and select one explicitly')
    if shells:
        shell = shells[0]
        if shell.data != owner.data or shell.get('qc_source_sha256') != owner.get('qc_source_sha256'):
            raise ValueError('vdW shell source no longer matches its atom view')
        mods = [m for m in shell.modifiers if m.type == 'NODES' and m.node_group and m.node_group.get('qc_vdw_shell') == 1]
        if len(mods) != 1:
            raise ValueError('vdW shell graph is missing or customized')
        spheres = [n for n in mods[0].node_group.nodes if n.bl_idname == 'GeometryNodeMeshIcoSphere']
        assignments = [n for n in mods[0].node_group.nodes if n.bl_idname == 'GeometryNodeSetMaterial']
        if len(spheres) != 1 or len(assignments) != 1:
            raise ValueError('vdW shell representation is customized')
        mat = node_socket(assignments[0].inputs, 'Material').default_value
    else:
        if owner.library is not None or not owner.is_editable:
            raise ValueError('vdW shell requires a local editable atom view')
        shell = bpy.data.objects.new(owner.name + ' / vdW shell', owner.data)
        owner.users_collection[0].objects.link(shell)
        shell.parent = owner
        for key in ('qc_dataset', 'qc_dataset_sha256', 'qc_source_sha256', 'qc_source_filename',
                    'qc_source_job', 'qc_schema', 'qc_coordinate_unit'):
            if key in owner:
                shell[key] = owner[key]
        shell['qc_view_kind'] = 'vdw_shell'
        shell['qc_source_sha256'] = owner['qc_source_sha256']
        shell['qc_vdw_source'] = json.dumps({'attribute': 'qc_vdw_radius', 'unit': 'angstrom',
            'radii': 'qcblender.radii.VDW_RADII', 'positions': 'shared native atom mesh; excludes display-only vibrational displacement'})
        tree = bpy.data.node_groups.new('QC independent vdW shell', 'GeometryNodeTree')
        tree['qc_vdw_shell'] = 1
        socket(tree, 'Geometry', 'NodeSocketGeometry')
        socket(tree, 'Geometry', 'NodeSocketGeometry', 'OUTPUT')
        inputs, output = tree.nodes.new('NodeGroupInput'), tree.nodes.new('NodeGroupOutput')
        radius = tree.nodes.new('GeometryNodeInputNamedAttribute'); radius.data_type = 'FLOAT'
        node_socket(radius.inputs, 'Name').default_value = 'qc_vdw_radius'
        sphere = tree.nodes.new('GeometryNodeMeshIcoSphere')
        node_socket(sphere.inputs, 'Radius').default_value = 1
        instance = tree.nodes.new('GeometryNodeInstanceOnPoints')
        tree.links.new(node_socket(inputs.outputs, 'Geometry'), node_socket(instance.inputs, 'Points'))
        tree.links.new(node_socket(sphere.outputs, 'Mesh'), node_socket(instance.inputs, 'Instance'))
        tree.links.new(node_socket(radius.outputs, 'Attribute'), node_socket(instance.inputs, 'Scale'))
        realize = tree.nodes.new('GeometryNodeRealizeInstances')
        tree.links.new(node_socket(instance.outputs, 'Instances'), node_socket(realize.inputs, 'Geometry'))
        smooth = tree.nodes.new('GeometryNodeSetShadeSmooth')
        tree.links.new(node_socket(realize.outputs, 'Geometry'), node_socket(smooth.inputs, 'Geometry'))
        assignment = tree.nodes.new('GeometryNodeSetMaterial')
        tree.links.new(node_socket(smooth.outputs, 'Geometry'), node_socket(assignment.inputs, 'Geometry'))
        mat = material('QC vdW shell', (.45, .65, .85, opacity))
        mat.surface_render_method = 'DITHERED'
        node_socket(assignment.inputs, 'Material').default_value = mat
        tree.links.new(node_socket(assignment.outputs, 'Geometry'), node_socket(output.inputs, 'Geometry'))
        shell.modifiers.new('QC vdW shell', 'NODES').node_group = tree
        tag_view(tree)
        spheres = [sphere]
    shaders = [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'] if mat else []
    if len(shaders) != 1 or node_socket(shaders[0].inputs, 'Alpha').is_linked:
        raise ValueError('vdW shell opacity material is missing or customized')
    node_socket(shaders[0].inputs, 'Alpha').default_value = opacity
    node_socket(spheres[0].inputs, 'Subdivisions').default_value = quality
    shell.hide_viewport = not visible
    shell.hide_render = not visible
    shell['qc_vdw_opacity'] = opacity
    shell.update_tag()
    return shell


class QCBLENDER_OT_appearance_preset(bpy.types.Operator):
    bl_idname = 'qcblender.appearance_preset'
    bl_label = 'Apply Appearance Preset'
    bl_description = 'Adjust roughness, specular and coat settings for the current view materials. Views that share those materials update together'
    bl_options = {'REGISTER', 'UNDO'}
    preset: EnumProperty(name='Appearance', items=[('SOFT', 'Soft', ''), ('GLOSS', 'Gloss', ''),
                                                   ('ILLUSTRATION', 'Illustration', '')], default='SOFT')

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=460)

    def draw(self, context):
        self.layout.prop(self, 'preset')
        self.layout.label(text='Only roughness, specular and coat settings change.')
        self.layout.label(text='All views sharing these materials update together.')
        self.layout.label(text='Color ramps, alpha and scientific ranges are retained.')

    def execute(self, context):
        try:
            apply_appearance(context.object, self.preset)
        except (ValueError, KeyError, TypeError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error)); return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_vdw_shell(bpy.types.Operator):
    bl_idname = 'qcblender.vdw_shell'
    bl_label = 'Create or Update vdW Shell'
    bl_description = 'Create or update the van der Waals shell for the QC atom view, with controls for opacity, visibility and sphere detail'
    bl_options = {'REGISTER', 'UNDO'}
    opacity: FloatProperty(name='Opacity', default=.18, min=0, max=1)
    visible: BoolProperty(name='Visible', default=True)
    quality: IntProperty(name='Sphere quality', default=2, min=1, max=4)

    def invoke(self, context, event):
        try:
            owner = shell_owner(context.object)
            shells = [c for c in owner.children if c.get('qc_view_kind') == 'vdw_shell']
            if len(shells) == 1:
                self.opacity = shells[0].get('qc_vdw_opacity', .18)
                self.visible = not shells[0].hide_render
        except ValueError as error:
            self.report({'ERROR'}, error_text(error)); return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        try:
            vdw_shell(context.object, self.opacity, self.visible, self.quality)
        except (ValueError, KeyError, TypeError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error)); return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_PT_appearance(bpy.types.Panel):
    bl_label = 'Appearance and Labels'
    bl_idname = 'QCBLENDER_PT_appearance'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCBlender'

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and (obj.get('qc_view_kind') in ('atoms', 'field', 'slice', 'vdw_shell') or 'qc_annotation' in obj)

    def draw(self, context):
        obj, layout = context.object, self.layout
        if obj.get('qc_view_kind') in ('atoms', 'field', 'slice'):
            layout.operator('qcblender.appearance_preset')
        if obj.get('qc_color_source'):
            layout.label(text=iface('Color mode: {mode}', mode=obj.get('qc_color_range_mode', 'FREE')))
            layout.operator('qcblender.zero_color_center')
            layout.operator('qcblender.free_color_center')
            layout.operator('qcblender.upgrade_zero_color_mapping')
        if obj.get('qc_view_kind') in ('atoms', 'vdw_shell'):
            layout.operator('qcblender.vdw_shell')
        if obj.get('qc_view_kind') == 'atoms' or 'qc_annotation' in obj:
            layout.operator('qcblender.layout_labels_once')
