"""Viewport-only linked plots. Scientific arrays are prepared outside draw callbacks."""
import json
import math

import blf
import bpy
import gpu
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from ..i18n import error_text, iface, ui_layout
from ..linked_analysis import atom_records, linked_plot, nearest_records, ray_spheres
from ..result_tables import format_cell
from .linked_selection import choose, clear_cache, clear_selection, dataset, selected_atoms, selection_owner
from .source_browser import binding_key
from .viewport_context import target_object, viewport_context

_sessions = {}
_highlight_handle = None


class QCAnalysisState(bpy.types.PropertyGroup):
    bound: PointerProperty(type=bpy.types.Object, name='Bound data object')
    kind: EnumProperty(name='Analysis', items=[('IR', 'IR', ''), ('RAMAN', 'Raman', ''),
        ('ATOMS', 'Atomic properties', ''), ('IRC', 'IRC', '')])
    collapsed: BoolProperty(name='Collapsed')
    zoom: FloatProperty(name='Horizontal zoom', default=1., min=1., max=50.)
    pan: FloatProperty(name='Horizontal position', default=.5, min=0., max=1.)
    frequency_scale: FloatProperty(name='Display frequency scale', default=1., min=.01, max=10.)
    fwhm_cm1: FloatProperty(name='FWHM (cm^-1)', default=16., min=.01)
    line_shape: EnumProperty(name='Line shape', items=[('gaussian', 'Gaussian', ''), ('lorentzian', 'Lorentzian', '')])
    laser_nm: FloatProperty(name='Laser wavelength (nm)', default=532., min=1.)
    temperature_kelvin: FloatProperty(name='Temperature (K)', default=298.15, min=.01)


def display_atoms(obj, scene, *, include_bonds=False):
    """Read the native display controls, without loading a Dataset during redraw."""
    from .graph import view_modifier
    from .node_identity import socket_name
    mesh = obj.data
    positions = np.asarray([v.co[:] for v in mesh.vertices], dtype=float)
    modifier = view_modifier(obj)
    values = {socket_name(s, modifier.node_group): modifier.get(s.identifier, getattr(s, 'default_value', None))
        for s in modifier.node_group.interface.items_tree if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
    mode = mesh.attributes.get('qc_mode_displacement')
    if mode and values.get('Amplitude (angstrom)') is not None:
        phase = float(values.get('Phase', 0.))
        if values.get('Animate'):
            phase += (scene.frame_current + scene.frame_subframe) / (scene.render.fps / scene.render.fps_base) * math.tau * values['Cycles per second']
        positions += np.asarray([v.vector[:] for v in mode.data]) * float(values['Amplitude (angstrom)']) * math.sin(phase)
    style = int(values.get('Style (0 ball-stick, 1 space-fill, 2 bonds)', 0))
    radii = (np.asarray([v.value for v in mesh.attributes['qc_vdw_radius'].data]) * float(values['VDW Scale'])
        if style == 1 else np.full(len(positions), float(values.get('Atom Radius', .3))))
    numbers = np.asarray([v.value for v in mesh.attributes['qc_atomic_number'].data])
    source = np.arange(1, len(numbers) + 1)
    element, first, last = (values.get(key, default) for key, default in
        (('Element (0 = all)', 0), ('First Atom (1-based)', 1), ('Last Atom (0 = all)', 0)))
    visible = (source >= first) & ((last == 0) | (source <= last)) & ((element == 0) | (numbers == element))
    visible &= bool(values.get('Selection', True)) and (include_bonds or style != 2)
    mask = mesh.attributes.get('qc_atom_visible')
    if mask is not None:
        visible &= np.asarray([v.value for v in mask.data], dtype=bool)
    return positions, radii, visible


def _line(points, color, width=1., kind='LINE_STRIP'):
    if len(points) < 2:
        return
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    gpu.state.line_width_set(width)
    shader.bind()
    shader.uniform_float('color', color)
    batch_for_shader(shader, kind, {'pos': points}).draw(shader)


def _box(rect, color):
    x, y, w, h = rect
    _line([(x, y), (x + w, y), (x + w, y + h), (x, y), (x + w, y + h), (x, y + h)], color, kind='TRIS')


def _text(x, y, value, size=12, color=(.9, .93, .97, 1)):
    blf.size(0, size)
    blf.color(0, *color)
    blf.position(0, x, y, 0)
    blf.draw(0, iface(str(value)))


def draw_highlights():
    context = bpy.context
    if context.region is None or context.region_data is None or context.scene is None:
        return
    try:
        obj = context.scene.qc_analysis.bound
        if obj is None:
            obj = selection_owner(context.object)
        if not obj.visible_get(view_layer=context.view_layer):
            return
        ids = selected_atoms(obj)
        if not ids:
            return
        positions, radii, visible = display_atoms(obj, context.scene)
        gpu.state.blend_set('ALPHA')
        for index in ids:
            if not 0 <= index < len(positions) or not visible[index]:
                continue
            world = obj.matrix_world @ Vector(positions[index])
            point = view3d_utils.location_3d_to_region_2d(context.region, context.region_data, world)
            edge = view3d_utils.location_3d_to_region_2d(context.region, context.region_data,
                world + context.region_data.view_rotation @ Vector((radii[index] * max(obj.scale), 0, 0)))
            if point is None or edge is None:
                continue
            radius = max(7., (edge - point).length + 3.)
            _line([(point.x + radius * math.cos(i * math.tau / 40), point.y + radius * math.sin(i * math.tau / 40))
                for i in range(41)], (1., .65, .1, 1.), width=2.)
            _text(point.x + radius, point.y + radius, str(index + 1))
    except (ValueError, KeyError, ReferenceError, AttributeError, TypeError):
        return
    finally:
        gpu.state.line_width_set(1.)
        gpu.state.blend_set('NONE')


def _signature(scene):
    state, obj = scene.qc_analysis, scene.qc_analysis.bound
    if obj is None:
        raise ValueError('Bind a QC atom view before opening analysis')
    result = obj.qc_results
    signature = [obj.as_pointer(), binding_key(obj), state.kind]
    if state.kind == 'ATOMS':
        signature += [result.table, result.column, result.text, result.sort_by, result.descending,
            result.use_minimum, result.minimum, result.use_maximum, result.maximum]
    elif state.kind in ('IR', 'RAMAN'):
        signature += [state.frequency_scale, state.fwhm_cm1, state.line_shape, state.laser_nm, state.temperature_kelvin]
    elif state.kind == 'IRC':
        from .mayer import mayer_table
        table = mayer_table(obj)
        signature += [binding_key(table), table.get('qc_mayer_pair_index', 0)] if table else [None]
    return tuple(signature)


def prepare_model(scene):
    from .scientific_results import current_table, refresh, selection
    state, obj = scene.qc_analysis, scene.qc_analysis.bound
    data = dataset(obj)
    parameters = {key: getattr(state, key) for key in
        ('frequency_scale', 'fwhm_cm1', 'line_shape', 'laser_nm', 'temperature_kelvin')}
    args = {}
    if state.kind == 'ATOMS':
        refresh(obj)
        table = current_table(obj)
        if table:
            args.update(table_id=table['id'], column=obj.qc_results.column, filters=selection(obj.qc_results, table))
    elif state.kind == 'IRC':
        from .mayer import mayer_table
        table = mayer_table(obj)
        if table:
            args.update(mayer_data=dataset(table), pair_index=int(table.get('qc_mayer_pair_index', 0)))
    return linked_plot(data, state.kind, parameters=parameters, **args)


class QCBLENDER_OT_analysis_select(bpy.types.Operator):
    bl_idname = 'qcblender.analysis_select'
    bl_label = 'Select Linked Source Record'
    bl_description = 'Select an original record for the bound QC object and update the linked view, extending the current selection when requested'
    bl_options = {'REGISTER', 'UNDO'}
    object_name: StringProperty()
    table: StringProperty()
    row: StringProperty()
    extend: BoolProperty()

    def execute(self, context):
        try:
            obj = bpy.data.objects.get(self.object_name)
            if obj is None or obj != context.scene.qc_analysis.bound:
                raise ValueError('The bound data object changed; reopen analysis')
            choose(context, obj, self.table, self.row, extend=self.extend)
        except (ValueError, KeyError, OSError, TypeError, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_analysis_candidates(bpy.types.Operator):
    bl_idname = 'qcblender.analysis_candidates'
    bl_label = 'Choose Source Record'
    bl_description = 'List the source records at an overlapping plot location so you can choose the intended record for the linked view'
    rows: StringProperty(options={'SKIP_SAVE'})
    object_name: StringProperty()
    extend: BoolProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=480)

    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.label(text='Overlapping records: choose an original source record')
        for row in json.loads(self.rows):
            button = layout.operator('qcblender.analysis_select', text=row['text'])
            button.object_name, button.table, button.row, button.extend = self.object_name, row['table'], row['row'], self.extend

    def execute(self, context):
        return {'FINISHED'}


def _choose_records(context, rows, extend):
    if not rows:
        return
    obj = context.scene.qc_analysis.bound
    if len(rows) == 1:
        bpy.ops.qcblender.analysis_select(object_name=obj.name, table=rows[0]['table'], row=rows[0]['row'], extend=extend)
    else:
        candidates = []
        for row in rows:
            if context.scene.qc_analysis.kind in ('IR', 'RAMAN'):
                peak = row['details']
                label = (f"{iface('Source mode')} {row['row']} | {peak['frequency_cm1']:.7g} cm^-1"
                         f" | {format_cell(peak['source_value'])} {peak['source_unit']}")
            else:
                label = f"{iface('Source record')} {row['row']} | {format_cell(row['value'])}"
            candidates.append(dict(table=row['table'], row=row['row'], text=label))
        bpy.ops.qcblender.analysis_candidates('INVOKE_DEFAULT', object_name=obj.name, rows=json.dumps(candidates), extend=extend)


class QCBLENDER_OT_bind_analysis(bpy.types.Operator):
    bl_idname = 'qcblender.bind_analysis'
    bl_label = 'Bind Current Object'
    bl_description = 'Bind the current QC view to the analysis plots and refresh the results available for that view'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        from .scientific_results import refresh
        try:
            obj = selection_owner(target_object(context))
            data = dataset(obj)
            refresh(obj)
            context.scene.qc_analysis.bound = obj
            context.scene.qc_analysis.zoom, context.scene.qc_analysis.pan = 1., .5
            context.scene.qc_analysis.kind = 'IRC' if obj.get('qc_irc') else 'IR' if 'modes' in data.metadata else 'ATOMS'
        except (ValueError, OSError, KeyError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


def _inside(rect, x, y):
    left, bottom, width, height = rect
    return left <= x <= left + width and bottom <= y <= bottom + height


class QCBLENDER_OT_analysis_overlay(bpy.types.Operator):
    bl_idname = 'qcblender.analysis_overlay'
    bl_label = 'Open Linked Analysis'
    bl_description = 'Open viewport-only plots linked to the bound QC atom view; plots and selection rings are excluded from rendering'

    def invoke(self, context, event):
        try:
            self._viewport = viewport_context(context)
            pointer = self._viewport.area.as_pointer()
            if pointer in _sessions:
                _sessions[pointer].finish()
                return {'FINISHED'}
            if context.scene.qc_analysis.bound is None:
                if bpy.ops.qcblender.bind_analysis() != {'FINISHED'}:
                    return {'CANCELLED'}
            self._scene = context.scene
            self._model = prepare_model(self._scene)
            self._signature = _signature(self._scene)
        except (ValueError, OSError, KeyError, TypeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        self._closed, self._drag, self._picking = False, False, False
        self._error, self._hover = '', ''
        self._plots, self._buttons = [], []
        self._wm = context.window_manager
        self._timer = self._wm.event_timer_add(.15, window=self._viewport.window)
        self._handle = bpy.types.SpaceView3D.draw_handler_add(self.draw_overlay, (), 'WINDOW', 'POST_PIXEL')
        _sessions[pointer] = self
        self._wm.modal_handler_add(self)
        self._viewport.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def finish(self):
        if getattr(self, '_closed', True):
            return
        self._closed = True
        bpy.types.SpaceView3D.draw_handler_remove(self._handle, 'WINDOW')
        self._wm.event_timer_remove(self._timer)
        _sessions.pop(self._viewport.area.as_pointer(), None)
        self._viewport.window.cursor_modal_restore()
        self._viewport.area.tag_redraw()

    def cancel(self, context):
        self.finish()

    def _ranges(self, plot):
        state = self._scene.qc_analysis
        low, high = plot['ranges']['x']
        span = (high - low) / state.zoom
        left = low + (high - low - span) * state.pan
        return left, left + span

    def draw_overlay(self):
        if self._closed or bpy.context.area != self._viewport.area or bpy.context.region != self._viewport.region:
            return
        state = self._scene.qc_analysis
        region = self._viewport.region
        width = max(160, region.width - 40)
        # Keep the N sidebar outside the plot hit region.
        sidebar = next((r for r in self._viewport.area.regions if r.type == 'UI'), None)
        if self._viewport.area.spaces.active.show_region_ui and sidebar:
            width = max(160, width - sidebar.width)
        height = 38 if state.collapsed else min(260, max(140, region.height * .35))
        self._rect = (20, 20, width, height)
        self._plots, self._buttons = [], []
        gpu.state.blend_set('ALPHA')
        try:
            _box(self._rect, (.025, .035, .055, .94))
            top = 20 + height
            x = 28
            buttons = [('fold', '+' if state.collapsed else '-', 24), ('close', 'Close', 52),
                       ('reset', 'Reset', 52)]
            if state.kind == 'ATOMS':
                buttons += [('pick', 'Pick atoms', 82), ('clear', 'Clear linked selection', 70)]
            for name, label, size in buttons:
                rect = (x, top - 32, size, 24)
                _box(rect, (.18, .31, .42, 1) if name == 'pick' and self._picking else (.10, .14, .2, 1))
                _text(x + 5, top - 25, label, 11)
                self._buttons.append((name, rect))
                x += size + 4
            obj = state.bound
            _text(x + 6, top - 25, (obj.name if obj else '?')[:30] + ' | ' + state.kind, 11)
            if state.collapsed:
                return
            if self._error:
                _text(36, top - 60, self._error[:110], 11, (1, .5, .3, 1))
                return
            count = len(self._model['plots'])
            for index, plot in enumerate(self._model['plots']):
                rect = (78 + index * width / count, 85, width / count - 110, height - 131)
                if rect[2] < 30 or rect[3] < 20:
                    continue
                self._plots.append((plot, rect))
                self.draw_plot(plot, rect)
            status = self._hover
            if not status:
                if state.kind == 'IRC':
                    record = json.loads(obj.get('qc_irc_record', '{}'))
                    status = f"{iface('Source step')} {record.get('step', '?')} | {record.get('energy_hartree', '?')} hartree"
                elif state.kind in ('IR', 'RAMAN'):
                    status = f"{iface('Source mode')} {obj.get('qc_mode_source_number', '?')} | {obj.get('qc_mode_frequency_cm-1', '?')} cm^-1"
                else:
                    status = iface('Source atoms') + ': ' + ', '.join(str(i + 1) for i in selected_atoms(obj))
            _text(32, 32, status[:max(20, int(width / 6))], 11)
        finally:
            gpu.state.line_width_set(1.)
            gpu.state.blend_set('NONE')

    def draw_plot(self, plot, rect):
        x, y, w, h = rect
        low, high = self._ranges(plot)
        def point(a, b, axis='y'):
            ymin, ymax = plot['ranges'][axis]
            fraction = (a - low) / (high - low)
            if plot.get('reverse_x'):
                fraction = 1 - fraction
            return x + fraction * w, y + (b - ymin) / (ymax - ymin) * h
        _line([(x, y + h), (x, y), (x + w, y)], (.55, .6, .65, 1))
        _text(x, y + h + 20, iface(plot['y_label']) + ' [' + plot['y_unit'] + ']', 10)
        for t in (0., .5, 1.):
            value = high - (high - low) * t if plot.get('reverse_x') else low + (high - low) * t
            _text(x + w * t - 14, y - 15, f'{value:.4g}', 10)
            ymin, ymax = plot['ranges']['y']
            # Absolute electronic energies can differ only in the last digits.
            _text(x - 65, y + h * t, f'{ymin + (ymax - ymin) * t:.9g}', 9)
        _text(x + w * .25, y - 29, iface(plot['x_label']) + ' [' + plot['x_unit'] + ']', 10)
        obj = self._scene.qc_analysis.bound
        for series in plot['series']:
            axis = series.get('axis', 'y')
            color = (.25, .7, 1., 1.) if axis == 'y' else (.6, .65, .72, 1.)
            vertices = []
            for i, (a, b) in enumerate(zip(series['x'], series['y'])):
                if b is None or not low <= a <= high:
                    if len(vertices) > 1:
                        _line(vertices, color)
                    vertices = []
                    continue
                p = point(a, b, axis)
                reference = series.get('references', [])
                selected = False
                if i < len(reference):
                    target = reference[i]['target']
                    selected = (target.get('mode_index', -1) == obj.get('qc_mode_index', -2)
                        or target.get('frame', -1) == obj.get('qc_irc_step', -2)
                        or bool(set(target.get('atoms', [])) & set(selected_atoms(obj))))
                tint = (1., .65, .1, 1.) if selected else color
                if series['kind'] in ('bar', 'stick'):
                    _line([point(a, 0., axis), p], tint, 3. if series['kind'] == 'bar' else 1.5)
                    if len(series['x']) <= 24 and 'point_labels' in series:
                        _text(p[0] - 3, y + 3, series['point_labels'][i], 10)
                else:
                    vertices.append(p)
                if selected:
                    _line([(p[0], y), (p[0], y + h)], tint, 1.)
                    _box((p[0] - 3, p[1] - 3, 6, 6), tint)
            if len(vertices) > 1:
                _line(vertices, color)
        if any(s.get('axis') == 'y2' for s in plot['series']):
            _line([(x + w, y), (x + w, y + h)], (.55, .6, .65, 1))
            _text(x + w * .55, y + h + 20, iface(plot['y2_label']) + ' [' + plot['y2_unit'] + ']', 10)
            ymin, ymax = plot['ranges']['y2']
            for t in (0., .5, 1.):
                _text(x + w + 6, y + h * t, f'{ymin + (ymax - ymin) * t:.3g}', 10)

    def _hit(self, x, y):
        for plot, rect in self._plots:
            if _inside(rect, x, y):
                low, high = self._ranges(plot)
                fraction = (x - rect[0]) / rect[2]
                if plot.get('reverse_x'):
                    fraction = 1 - fraction
                value = low + fraction * (high - low)
                tolerance = (high - low) * 8 / rect[2]
                if self._scene.qc_analysis.kind == 'IRC':
                    tolerance = max(1., tolerance)
                rows = nearest_records(plot, value, tolerance)
                if self._scene.qc_analysis.kind in ('IR', 'RAMAN'):
                    # Several unresolved source sticks stay a candidate list.
                    rows = [r for r in self._model['records'] if r['value'] is not None and
                        abs(r['x'] - value) <= max(tolerance, self._scene.qc_analysis.fwhm_cm1 / 2)]
                return rows
        return []

    def modal(self, context, event):
        if self._closed:
            return {'CANCELLED'}
        try:
            self._viewport.validate()
            if self._viewport.window.scene != self._scene:
                raise ValueError('The analysis scene changed')
            if event.type == 'TIMER':
                signature = _signature(self._scene)
                if signature != self._signature:
                    self._signature = signature
                    self._hover = ''
                    if self._scene.qc_analysis.kind != 'ATOMS' and self._picking:
                        self._picking = False
                        self._viewport.window.cursor_modal_restore()
                    try:
                        self._model = prepare_model(self._scene)
                        self._error = ''
                    except (ValueError, OSError, KeyError, TypeError) as error:
                        self._error = error_text(error)
                self._viewport.area.tag_redraw()
                return {'PASS_THROUGH'}
            if event.type == 'ESC' and event.value == 'PRESS':
                self.finish()
                return {'CANCELLED'}
            if not self._viewport.contains(event):
                return {'PASS_THROUGH'}
            # Blender's WINDOW region can extend behind the sidebar and toolbar.
            # Picking must leave their controls available while it is active.
            space = self._viewport.area.spaces.active
            for region in self._viewport.area.regions:
                visible = region.type == 'UI' and space.show_region_ui
                if (visible and region.width > 1 and region.height > 1
                        and region.x <= event.mouse_x < region.x + region.width
                        and region.y <= event.mouse_y < region.y + region.height):
                    return {'PASS_THROUGH'}
            x, y = event.mouse_x - self._viewport.region.x, event.mouse_y - self._viewport.region.y
            if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
                if self._drag:
                    self._drag = False
                    return {'RUNNING_MODAL'}
            if event.type == 'MOUSEMOVE':
                rows = self._hit(x, y)
                if self._scene.qc_analysis.kind in ('IR', 'RAMAN'):
                    parts = []
                    for row in rows:
                        peak = row['details']
                        parts.append(f"{iface('Source mode')} {row['label']}: "
                            f"{peak['frequency_cm1']:.7g} cm^-1; "
                            f"{iface('Display frequency')} {peak['display_frequency_cm1']:.7g} cm^-1; "
                            f"{iface('Source value')} {format_cell(peak['source_value'])} {peak['source_unit']}")
                    self._hover = ' | '.join(parts)
                else:
                    self._hover = ' | '.join(r['label'] + ': ' + format_cell(r['value']) for r in rows)
                if self._drag and rows and not self._error:
                    _choose_records(context, rows, False)
                    return {'RUNNING_MODAL'}
                return {'PASS_THROUGH'}
            if _inside(getattr(self, '_rect', (0, 0, 0, 0)), x, y):
                if event.type in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE'):
                    state = self._scene.qc_analysis
                    state.zoom *= 1.2 if event.type == 'WHEELUPMOUSE' else 1 / 1.2
                    return {'RUNNING_MODAL'}
                if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
                    state = self._scene.qc_analysis
                    for action, rect in self._buttons:
                        if not _inside(rect, x, y):
                            continue
                        if action == 'close':
                            self.finish()
                            return {'FINISHED'}
                        if action == 'fold':
                            state.collapsed = not state.collapsed
                        elif action == 'reset':
                            state.zoom, state.pan = 1., .5
                        elif action == 'clear':
                            clear_selection(state.bound)
                        elif action == 'pick':
                            self._picking = not self._picking
                            if self._picking:
                                self._viewport.window.cursor_modal_set('CROSSHAIR')
                            else:
                                self._viewport.window.cursor_modal_restore()
                        return {'RUNNING_MODAL'}
                    if not self._error:
                        rows = self._hit(x, y)
                        _choose_records(context, rows, event.shift)
                        self._drag = state.kind == 'IRC' and bool(rows)
                    return {'RUNNING_MODAL'}
                return {'PASS_THROUGH'}
            if self._picking and event.type == 'LEFTMOUSE' and event.value == 'PRESS':
                toolbar = next((r for r in self._viewport.area.regions if r.type == 'TOOLS'), None)
                if (space.show_region_toolbar and toolbar and toolbar.width > 1
                        and toolbar.x <= event.mouse_x < toolbar.x + toolbar.width
                        and toolbar.y <= event.mouse_y < toolbar.y + toolbar.height):
                    return {'PASS_THROUGH'}
                if self._scene.qc_analysis.kind != 'ATOMS':
                    raise ValueError('Choose atomic properties before picking atoms')
                obj = self._scene.qc_analysis.bound
                from .geometry import current_geometry
                current_geometry(obj, dataset(obj))
                positions, radii, visible = display_atoms(obj, self._scene)
                inverse = obj.matrix_world.inverted()
                origin = inverse @ view3d_utils.region_2d_to_origin_3d(self._viewport.region, self._viewport.view, (x, y))
                direction = inverse.to_3x3() @ view3d_utils.region_2d_to_vector_3d(self._viewport.region, self._viewport.view, (x, y))
                index = ray_spheres(origin, direction, positions, radii, visible)
                if index is not None:
                    _choose_records(context, atom_records(self._model, [index]), event.shift)
                return {'RUNNING_MODAL'}
        except (ValueError, OSError, KeyError, ReferenceError, TypeError) as error:
            self.report({'WARNING'}, error_text(error))
            self.finish()
            return {'CANCELLED'}
        return {'PASS_THROUGH'}


class QCBLENDER_PT_linked_analysis(bpy.types.Panel):
    bl_label = 'Linked Analysis'
    bl_idname = 'QCBLENDER_PT_linked_analysis'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCBlender'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = ui_layout(self.layout)
        state = context.scene.qc_analysis
        layout.operator('qcblender.bind_analysis')
        layout.label(text=(state.bound.name if state.bound else iface('No bound object')), translate=False)
        layout.prop(state, 'kind')
        layout.operator('qcblender.analysis_overlay')
        layout.prop(state, 'zoom')
        layout.prop(state, 'pan')
        if state.kind in ('IR', 'RAMAN'):
            for name in ('frequency_scale', 'line_shape', 'fwhm_cm1'):
                layout.prop(state, name)
            if state.kind == 'RAMAN':
                layout.prop(state, 'laser_nm')
                layout.prop(state, 'temperature_kelvin')
        elif state.kind == 'ATOMS':
            layout.label(text='Choose the table and numeric column in Scientific Results')
            layout.label(text='Pick atoms; Shift adds or removes a source atom')
        layout.label(text='Viewport analysis only; excluded from PNG and video')


@persistent
def close_sessions(_unused=None):
    for session in tuple(_sessions.values()):
        session.finish()
    clear_cache()


def register():
    global _highlight_handle
    bpy.types.Scene.qc_analysis = PointerProperty(type=QCAnalysisState)
    if not bpy.app.background:
        _highlight_handle = bpy.types.SpaceView3D.draw_handler_add(draw_highlights, (), 'WINDOW', 'POST_PIXEL')
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        if close_sessions not in handlers:
            handlers.append(close_sessions)


def unregister():
    global _highlight_handle
    close_sessions()
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        if close_sessions in handlers:
            handlers.remove(close_sessions)
    if _highlight_handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_highlight_handle, 'WINDOW')
        _highlight_handle = None
    if hasattr(bpy.types.Scene, 'qc_analysis'):
        del bpy.types.Scene.qc_analysis
