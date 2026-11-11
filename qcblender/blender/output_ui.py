"""Explicit, undoable output setup using native scene settings as the authority."""
from contextlib import contextmanager
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty

from ..i18n import error_text, ui_layout
from .camera import selected_views
from .output_settings import apply_output, restore_output, validate_output
from .viewport_context import viewport_context


@contextmanager
def output_context(context):
    """Render Properties is scene-wide; Object Properties keeps its explicit pin."""
    if context.area.type == 'PROPERTIES' and context.area.spaces.active.context == 'RENDER':
        viewport = viewport_context(context)
        with context.temp_override(window=viewport.window, area=viewport.area, region=viewport.region):
            yield bpy.context
    else:
        yield context


class QCBLENDER_OT_apply_output(bpy.types.Operator):
    bl_idname = 'qcblender.apply_output'
    bl_label = 'Apply QC Output'
    bl_description = 'Frame the selected QC views and apply reversible scene lighting, color management and PNG output settings'
    bl_options = {'REGISTER', 'UNDO'}

    direction: EnumProperty(name='Viewing direction', default='CURRENT', items=[
        ('CURRENT', 'Current View', 'Keep the current 3D viewing direction'),
        ('PCA', 'Principal Axes', 'Show the widest principal plane of the displayed geometry'),
        ('UNOBSTRUCTED', 'Reduce Overlap', 'Search a bounded set of directions to reduce projected overlap; transparency and fog are not modeled'),
    ])
    margin: FloatProperty(name='Margin per side', default=.05, min=0., max=.49, subtype='FACTOR')
    quality: EnumProperty(name='Output quality', default='STANDARD', items=[
        ('PREVIEW', 'Preview (EEVEE, 64 samples)', 'Fast output using EEVEE'),
        ('STANDARD', 'Standard (Cycles, 128 samples)', 'Cycles with adaptive threshold 0.02'),
        ('HIGH', 'High (Cycles, 512 samples)', 'Cycles with adaptive threshold 0.005'),
    ])
    background: EnumProperty(name='Background', default='WHITE', items=[
        ('WHITE', 'White', 'White image background'),
        ('BLACK', 'Black', 'Black image background'),
        ('TRANSPARENT', 'Transparent PNG', 'RGBA PNG with transparent film'),
        ('CUSTOM', 'Custom Color', 'Choose the visible background color'),
    ])
    background_color: FloatVectorProperty(name='Background color', subtype='COLOR', size=3,
                                          default=(1., 1., 1.), min=0., max=1.)
    resolution_x: IntProperty(name='Width', default=1920, min=4, max=65536)
    resolution_y: IntProperty(name='Height', default=1080, min=4, max=65536)
    resolution_percentage: IntProperty(name='Resolution percentage', default=100, min=1, max=100,
                                       subtype='PERCENTAGE')
    denoise: BoolProperty(name='Denoise', default=True,
                          description='Use OpenImageDenoise for Cycles; disable it to inspect fine details')

    @classmethod
    def poll(cls, context):
        try:
            with output_context(context) as inputs:
                viewport_context(inputs)
                selected_views(inputs)
        except (ValueError, ReferenceError, AttributeError) as error:
            cls.poll_message_set(error_text(error))
            return False
        return True

    def invoke(self, context, event):
        render = context.scene.render
        self.resolution_x = render.resolution_x
        self.resolution_y = render.resolution_y
        self.resolution_percentage = render.resolution_percentage
        return context.window_manager.invoke_props_dialog(self, width=440)

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.prop(self, 'direction')
        if self.direction == 'UNOBSTRUCTED':
            layout.label(text='Overlap is approximate; transparent surfaces and fog are excluded', icon='INFO')
        layout.prop(self, 'margin')
        layout.prop(self, 'quality')
        if self.quality != 'PREVIEW':
            layout.prop(self, 'denoise')
        row = layout.row(align=True)
        row.prop(self, 'resolution_x')
        row.prop(self, 'resolution_y')
        layout.prop(self, 'resolution_percentage')
        layout.prop(self, 'background')
        if self.background == 'CUSTOM':
            layout.prop(self, 'background_color')
        layout.label(text='Original scene settings are saved until Restore Original Output', icon='INFO')

    def execute(self, context):
        from .camera_layout import arrange_camera
        scene = context.scene
        options = {name: getattr(self, name) for name in ('quality', 'background', 'background_color',
                   'resolution_x', 'resolution_y', 'resolution_percentage', 'denoise')}
        previous_camera = scene.camera
        size = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
        result = {}
        completed = False
        def apply(camera, points):
            nonlocal result
            # Let output settings capture the true pre-operation resolution.
            scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = size
            result = apply_output(scene, camera, points, original_camera=previous_camera, **options)
            scene.qc_output.camera = camera
        try:
            validate_output(scene, **options)
            scene.render.resolution_x, scene.render.resolution_y = self.resolution_x, self.resolution_y
            scene.render.resolution_percentage = self.resolution_percentage
            with output_context(context) as inputs:
                arrange_camera(inputs, selected_views(inputs), direction=self.direction, margin=self.margin, after_layout=apply)
            completed = True
        except (ValueError, TypeError, RuntimeError, ReferenceError, AttributeError, KeyError, OSError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        finally:
            if not completed:
                scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = size
        for warning in result.get('warnings', []):
            self.report({'WARNING'}, error_text(warning))
        self.report({'INFO'}, error_text('QC output settings applied'))
        return {'FINISHED'}


class QCBLENDER_OT_restore_output(bpy.types.Operator):
    bl_idname = 'qcblender.restore_output'
    bl_label = 'Restore Original Output'
    bl_description = 'Restore the camera, world, light visibility and output settings saved before the first QC output application'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.scene.qc_output.active

    def execute(self, context):
        try:
            restore_output(context.scene)
            from .camera_layout import restore_layout
            restore_layout(context.scene)
            context.scene.qc_output.camera = None
        except (ValueError, TypeError, RuntimeError, ReferenceError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        self.report({'INFO'}, error_text('Original output settings restored'))
        return {'FINISHED'}


class QCBLENDER_PT_output(bpy.types.Panel):
    bl_label = 'QC Output'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'render'

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.operator('qcblender.apply_output', icon='RENDER_STILL')
        layout.operator('qcblender.restore_output', icon='LOOP_BACK')
        from .camera_layout import draw_layout_controls
        draw_layout_controls(layout, context)
        if context.scene.qc_output.active:
            layout.label(text='QC output is active; native scene settings remain editable', icon='INFO')
