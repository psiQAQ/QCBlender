"""Timer-driven original XYZ frames; runtime playback never resumes on reopen."""
import bpy
import time
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, IntProperty

from ..data import load_dataset
from ..geometry_comparison import next_raw_frame
from ..i18n import error_text, ui_layout
from .geometry import current_geometry
from .trajectory import set_frame


_running = {}


def stop_all_playback(reason='Stopped'):
    for operator in list(_running.values()):
        operator.stop(reason)


@persistent
def stop_for_save_or_load(_unused=None):
    stop_all_playback('Stopped before save/load; current source frame preserved')


@persistent
def reset_loaded_playback(_unused=None):
    stop_all_playback('File reopened')
    for obj in bpy.data.objects:
        if obj.get('qc_trajectory_frame') and 'qc_playback_status' in obj:
            obj['qc_playback_status'] = 'stopped'
            obj['qc_playback_message'] = 'Reopened at saved source frame; press Play to resume'


def register_playback_handlers():
    for handlers, function in ((bpy.app.handlers.save_pre, stop_for_save_or_load),
                               (bpy.app.handlers.load_pre, stop_for_save_or_load),
                               (bpy.app.handlers.load_post, reset_loaded_playback)):
        if function not in handlers:
            handlers.append(function)
    # Add-on registration runs under Blender's restricted data context.
    # Reset saved runtime state after registration, when data is accessible.
    if not bpy.app.timers.is_registered(reset_loaded_playback):
        bpy.app.timers.register(reset_loaded_playback, first_interval=0)


def unregister_playback_handlers():
    stop_all_playback('Playback disabled')
    if bpy.app.timers.is_registered(reset_loaded_playback):
        bpy.app.timers.unregister(reset_loaded_playback)
    for handlers, function in ((bpy.app.handlers.save_pre, stop_for_save_or_load),
                               (bpy.app.handlers.load_pre, stop_for_save_or_load),
                               (bpy.app.handlers.load_post, reset_loaded_playback)):
        if function in handlers:
            handlers.remove(function)


class QCBLENDER_OT_xyz_play(bpy.types.Operator):
    bl_idname = 'qcblender.xyz_play'
    bl_label = 'Play Original XYZ Frames'
    bl_description = 'Play original XYZ frames at a chosen display rate without interpolation or a physical time assumption; saving, reopening or Escape stops playback at the current source frame'
    fps: IntProperty(name='Display frames per second', default=24, min=1, max=120)
    loop: BoolProperty(name='Loop original frames', default=False)

    @classmethod
    def poll(cls, context):
        obj = context.object
        return (obj is not None and obj.type == 'MESH' and obj.mode == 'OBJECT'
                and bool(obj.get('qc_trajectory_frame')) and not obj.get('qc_comparison_snapshot')
                and obj.as_pointer() not in _running)

    def invoke(self, context, event):
        self.fps = context.object.get('qc_playback_fps', 24)
        self.loop = context.object.get('qc_playback_loop', False)
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        self._timer = None
        self._obj, self._wm = context.object, context.window_manager
        self._key = self._obj.as_pointer()
        try:
            if context.window is None:
                raise ValueError('XYZ playback requires an interactive Blender window')
            self._data = load_dataset(bpy.path.abspath(self._obj['qc_dataset']))
            current_geometry(self._obj, self._data)
            self._count = len(self._data.metadata['trajectory']['frames'])
            if self._obj['qc_trajectory_frame'] == self._count:
                set_frame(self._obj, self._data, 1)
            self._timer = self._wm.event_timer_add(1 / self.fps, window=context.window)
            self._next_tick = time.monotonic() + 1 / self.fps
            self._obj['qc_playback_fps'], self._obj['qc_playback_loop'] = self.fps, self.loop
            self._obj['qc_playback_status'] = 'playing'
            self._obj['qc_playback_message'] = 'Original frame order; display rate only, no physical time'
            _running[self._key] = self
            self._wm.modal_handler_add(self)
        except (ValueError, OSError, KeyError, RuntimeError, TypeError) as error:
            self.stop(str(error))
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if self._timer is None:
            return {'CANCELLED'}
        if event.type == 'ESC':
            self.stop('Stopped by Escape; source frame preserved')
            return {'CANCELLED'}
        # Blender Event has no timer identity. Other modal timers may wake us;
        # enforce this player's own cadence without skipping original frames.
        if event.type != 'TIMER' or time.monotonic() < self._next_tick:
            return {'PASS_THROUGH'}
        self._next_tick = time.monotonic() + 1 / self.fps
        try:
            if self._obj.mode != 'OBJECT' or self._obj.name not in context.scene.objects:
                raise ValueError('Playback target left the scene or Object mode')
            frame, ended = next_raw_frame(self._obj['qc_trajectory_frame'], self._count, self.loop)
            if ended:
                self.stop('Reached last original XYZ frame')
                return {'FINISHED'}
            set_frame(self._obj, self._data, frame)
            for area in context.screen.areas:
                area.tag_redraw()
        except (ValueError, OSError, KeyError, RuntimeError, TypeError, ReferenceError) as error:
            self.stop('Playback stopped: ' + str(error))
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'PASS_THROUGH'}

    def stop(self, reason='Stopped'):
        if self._timer is not None:
            self._wm.event_timer_remove(self._timer)
            self._timer = None
        _running.pop(self._key, None)
        try:
            self._obj['qc_playback_status'] = 'stopped'
            self._obj['qc_playback_message'] = reason
        except ReferenceError:
            pass
        for window in self._wm.windows:
            for area in window.screen.areas:
                area.tag_redraw()

    def cancel(self, context):
        self.stop('Stopped; source frame preserved')


class QCBLENDER_OT_xyz_stop(bpy.types.Operator):
    bl_idname = 'qcblender.xyz_stop'
    bl_label = 'Stop XYZ Playback'
    bl_description = 'Stop original-frame playback and preserve the currently displayed source frame'

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.as_pointer() in _running

    def execute(self, context):
        _running[context.object.as_pointer()].stop('Stopped by user; source frame preserved')
        return {'FINISHED'}


class QCBLENDER_PT_xyz_playback(bpy.types.Panel):
    bl_label = 'Original XYZ Playback'
    bl_idname = 'QCBLENDER_PT_xyz_playback'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'object'
    bl_parent_id = 'QCBLENDER_PT_trajectory'

    @classmethod
    def poll(cls, context):
        return context.object is not None and bool(context.object.get('qc_trajectory_frame')) and not context.object.get('qc_comparison_snapshot')

    def draw(self, context):
        obj, layout = context.object, ui_layout(self.layout)
        row = layout.row(align=True)
        row.operator('qcblender.xyz_play')
        row.operator('qcblender.xyz_stop')
        layout.label(text=f"{obj.get('qc_playback_status', 'stopped')} | {obj.get('qc_playback_fps', 24)} display fps")
        layout.label(text='Original frames; no interpolation or physical time')
