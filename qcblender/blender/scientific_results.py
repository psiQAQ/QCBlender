"""One browser for source tables, scientific plots and external analyses."""
import json
import textwrap
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from mathutils import Vector

from ..i18n import error_text, iface, ui_layout
from ..result_tables import format_cell, result_sets, select_rows
from ..result_display import default_numeric_column, detail_lines
from ..color_presets import PRESETS
from .source_browser import binding_key, source_object, read_metadata
from .ui import AsyncOperation

_tables = {}
_enum_strings = {}


def owner(context):
    obj = context.object
    if obj is None:
        raise ValueError('Select a bound QC object')
    obj = source_object(obj)
    if not obj.get('qc_dataset'):
        raise ValueError('Select a bound QC object')
    return obj


def tables(obj):
    return _tables.get(binding_key(obj), [])


def current_table(obj):
    return next((t for t in tables(obj) if t['id'] == obj.qc_results.table), None)


def choices(key, items):
    _enum_strings[key] = items or [('NONE', 'Refresh results first', '')]
    return _enum_strings[key]


def table_choices(self, context):
    return choices(('table', self.id_data.as_pointer()), [(t['id'], t['title'], t['method']) for t in tables(self.id_data)])


def column_choices(self, context):
    obj = self.id_data if isinstance(self, QCScientificResults) else owner(context)
    table = current_table(obj)
    return choices(('columns', obj.as_pointer()), [(c['key'], c['label'] + (' [' + c['unit'] + ']' if c['unit'] else ''), '')
                   for c in table['columns']] if table else [])


def table_changed(self, context):
    table = current_table(self.id_data)
    self.text = ''
    self.use_minimum = self.use_maximum = self.descending = False
    self.page = 1
    self.selected = table['rows'][0]['id'] if table and table['rows'] else ''
    if table:
        self.column = self.sort_by = default_numeric_column(table)


class QCScientificResults(bpy.types.PropertyGroup):
    table: EnumProperty(name='Result', items=table_choices, update=table_changed)
    text: StringProperty(name='Find text')
    column: EnumProperty(name='Numeric column / color', items=column_choices)
    sort_by: EnumProperty(name='Sort by', items=column_choices)
    descending: BoolProperty(name='Descending')
    use_minimum: BoolProperty(name='Minimum')
    use_maximum: BoolProperty(name='Maximum')
    minimum: FloatProperty(name='Minimum', precision=6)
    maximum: FloatProperty(name='Maximum', precision=6)
    page: IntProperty(name='Page', default=1, min=1)
    selected: StringProperty()
    show_details: BoolProperty(name='Source, parameters and quality')


def attach_properties():
    bpy.types.Object.qc_results = PointerProperty(type=QCScientificResults)


def detach_properties():
    _tables.clear()
    _enum_strings.clear()
    if hasattr(bpy.types.Object, 'qc_results'):
        del bpy.types.Object.qc_results


def selection(state, table):
    keys = {c['key'] for c in table['columns']}
    return dict(text=state.text, column=state.column if state.column in keys else '',
                minimum=state.minimum if state.use_minimum else None,
                maximum=state.maximum if state.use_maximum else None,
                sort_by=state.sort_by if state.sort_by in keys else '', descending=state.descending)


def refresh(obj):
    from ..data import load_dataset
    read_metadata(obj)
    data = load_dataset(bpy.path.abspath(obj['qc_dataset']))
    records = result_sets(data)
    _tables[binding_key(obj)] = records
    if records and obj.qc_results.table not in {t['id'] for t in records}:
        obj.qc_results.table = records[0]['id']
    return data


class QCBLENDER_OT_refresh_results(bpy.types.Operator):
    bl_idname = 'qcblender.refresh_results'
    bl_label = 'Refresh Scientific Results'
    bl_description = 'Read the bound dataset again and refresh the scientific tables shown for the current QC view'
    def execute(self, context):
        try:
            refresh(owner(context))
        except (ValueError, OSError, KeyError, MemoryError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


def chosen_row(obj, row_id):
    read_metadata(obj)
    table = current_table(obj)
    if table is None:
        raise ValueError('Refresh results and choose a table')
    row = next((r for r in table['rows'] if r['id'] == row_id), None)
    if row is None:
        raise ValueError('Selected source row is no longer available')
    return table, row


def locate_result(context, obj, table, row, pin=False):
    from ..data import load_dataset
    from .external_results import point_view
    from .geometry import current_geometry
    from .views import material
    data = load_dataset(bpy.path.abspath(obj['qc_dataset']))
    target = row.get('target', {})
    if obj.get('qc_display_only'):
        raise ValueError('Select the original scientific view, not a static display snapshot')
    positions = []
    if target.get('atoms'):
        if obj.get('qc_view_kind') != 'atoms':
            raise ValueError('Select the bound atom view to locate source atoms')
        geometry, record = current_geometry(obj, data)
        if target.get('frame') and record.get('step') != target['frame']:
            raise ValueError('Choose the matching source path frame before locating this row')
        positions = [geometry[i].tolist() for i in target['atoms']]
    elif target.get('position_angstrom'):
        positions = [target['position_angstrom']]
    if not positions:
        raise ValueError('This row has no verified spatial target')
    if not pin:
        for child in list(obj.children):
            if child.get('qc_result_focus'):
                for label in list(child.children):
                    bpy.data.objects.remove(label, do_unlink=True)
                bpy.data.objects.remove(child, do_unlink=True)
    points = [dict(position_angstrom=p) for p in positions]
    marker = point_view(bpy.path.abspath(obj['qc_dataset']), data, obj, points,
                        'QC pinned result' if pin else 'QC selected result', (1, .35, .05, 1), 'result_target')
    marker.hide_render = not pin
    marker['qc_result_focus' if not pin else 'qc_result_pin'] = json.dumps(dict(table=table['id'], row=row,
        source=table['source'], reference=table.get('reference', {})), ensure_ascii=False)
    center = sum((Vector(p) for p in positions), Vector()) / len(positions)
    context.scene.cursor.location = obj.matrix_world @ center
    text = bpy.data.curves.new('QC result label', 'FONT')
    text.body = ' / '.join(format_cell(row[c['key']]) + (' ' + c['unit'] if c['unit'] else '') for c in table['columns'])
    text.size = .16
    label = bpy.data.objects.new('QC result label', text)
    context.collection.objects.link(label)
    label.parent = marker
    label['qc_result_label'] = True
    label.hide_render = not pin
    label.location = center + Vector((.12, .12, .12))
    if context.scene.camera:
        label.rotation_euler = (obj.matrix_world.inverted().to_quaternion() @ context.scene.camera.matrix_world.to_quaternion()).to_euler()
    text.materials.append(material('QC result text', (.15, .15, .15, 1)))


class QCBLENDER_OT_result_row(bpy.types.Operator):
    bl_idname = 'qcblender.result_row'
    bl_label = 'Select Result Row'
    bl_description = 'Select a source table row. Depending on its target, locate or pin the result in 3D or open its orbital setup'
    bl_options = {'REGISTER', 'UNDO'}
    row_id: StringProperty()
    action: EnumProperty(items=[('SELECT', 'Select', ''), ('LOCATE', 'Locate', ''), ('PIN', 'Pin in 3D', ''), ('ORBITAL', 'Choose orbital', '')])
    def execute(self, context):
        try:
            obj = owner(context)
            table, row = chosen_row(obj, self.row_id or obj.qc_results.selected)
            if (obj.get('qc_view_kind') == 'atoms' and self.action in ('SELECT', 'LOCATE')
                    and any(key in row.get('target', {}) for key in ('atoms', 'mode_index', 'frame'))):
                from .linked_selection import choose
                choose(context, obj, table['id'], row['id'])
            else:
                obj.qc_results.selected = row['id']
            if self.action == 'LOCATE' and (row.get('target', {}).get('position_angstrom') or obj.get('qc_view_kind') != 'atoms'):
                locate_result(context, obj, table, row, False)
            elif self.action == 'PIN':
                locate_result(context, obj, table, row, True)
            elif self.action == 'ORBITAL':
                orbital = row.get('target', {}).get('orbital')
                if not orbital:
                    raise ValueError('This row has no source orbital')
                return bpy.ops.qcblender.generate_field('INVOKE_DEFAULT', quantity='orbital_amplitude',
                    spin='beta' if orbital['spin'] == 'beta' else 'alpha',
                    orbital_choice='EXPLICIT', orbital=orbital['source_number'])
        except (ValueError, OSError, KeyError, RuntimeError, MemoryError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_color_result(bpy.types.Operator):
    bl_idname = 'qcblender.color_result'
    bl_label = 'Color Atoms from Filtered Column'
    bl_description = 'Map the selected numeric column from filtered results to atom colors using the chosen range, or restore the original element colors'
    bl_options = {'REGISTER', 'UNDO'}
    restore: BoolProperty(default=False, options={'SKIP_SAVE'})
    color_mode: EnumProperty(name='Color range mode', items=[('ZERO', 'Zero anchored', ''), ('FREE', 'Free center', '')],
                             default='FREE', options={'SKIP_SAVE'})
    automatic_range: BoolProperty(name='Use filtered value range', default=True, options={'SKIP_SAVE'})
    minimum: FloatProperty(name='Minimum (column unit)', default=-1)
    center: FloatProperty(name='Center (column unit)', default=0)
    maximum: FloatProperty(name='Maximum (column unit)', default=1)
    show_legend: BoolProperty(name='Show physical legend', default=True)
    palette: EnumProperty(name='Color Ramp Preset', items=[('KEEP', 'Keep current color ramp', '')] +
                         [(key, value.label, '') for key, value in PRESETS.items()], default='KEEP')

    def values(self, context):
        from ..result_display import atomic_values
        obj = owner(context)
        if obj.type != 'MESH' or obj.get('qc_view_kind') != 'atoms':
            raise ValueError('Select an independent QC atom mesh')
        read_metadata(obj)
        table = current_table(obj)
        if table is None:
            raise ValueError('Refresh results and choose a table')
        column = next(column for column in table['columns'] if column['key'] == obj.qc_results.column)
        values = atomic_values(table, select_rows(table, **selection(obj.qc_results, table)),
                               column['key'], len(obj.data.vertices))
        return obj, table, column, values

    def invoke(self, context, event):
        if self.restore:
            return self.execute(context)
        from ..result_display import default_color_range
        try:
            obj, table, column, values = self.values(context)
            signed = column['unit'] == 'e' or column['key'] == 'dual'
            self.color_mode, limits = default_color_range(values.values(), signed)
            self.minimum, self.center, self.maximum = limits
        except (ValueError, OSError, KeyError, StopIteration) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=500)

    def draw(self, context):
        layout = ui_layout(self.layout)
        for name in ('color_mode', 'automatic_range'):
            layout.prop(self, name)
        if not self.automatic_range:
            layout.prop(self, 'minimum')
            if self.color_mode == 'FREE':
                layout.prop(self, 'center')
            layout.prop(self, 'maximum')
        layout.prop(self, 'palette')
        layout.prop(self, 'show_legend')
        layout.label(text='Out of range: endpoint colors; invalid samples: magenta')

    def execute(self, context):
        from ..result_display import default_color_range
        from .atom_colors import apply_atom_colors, restore_atom_colors
        try:
            if self.restore:
                obj = owner(context)
                if obj.type != 'MESH' or obj.get('qc_view_kind') != 'atoms':
                    raise ValueError('Select an independent QC atom mesh')
                restore_atom_colors(obj)
                return {'FINISHED'}
            obj, table, column, values = self.values(context)
            if self.automatic_range:
                mode, limits = default_color_range(values.values(), column['unit'] == 'e' or column['key'] == 'dual')
                if not self.properties.is_property_set('color_mode'):
                    self.color_mode = mode
                self.minimum, self.maximum = limits[0], limits[2]
                self.center = 0. if self.color_mode == 'ZERO' else (self.minimum + self.maximum) / 2
            limits = (self.minimum, 0. if self.color_mode == 'ZERO' else self.center, self.maximum)
            title = table['title'] + ' - ' + column['label'] + (' [' + column['unit'] + ']' if column['unit'] else '')
            apply_atom_colors(obj, values, limits, self.color_mode, title, show_legend=self.show_legend,
                              preset=None if self.palette == 'KEEP' else self.palette)
            obj['qc_result_attribute'] = json.dumps(dict(table=table['id'], column=column['key'], unit=column['unit'],
                source=table['source'], minimum=limits[0], center=limits[1], maximum=limits[2], mode=self.color_mode,
                selection=selection(obj.qc_results, table)), ensure_ascii=False)
            if 'qc_charge_method' in obj:
                del obj['qc_charge_method']
        except (ValueError, OSError, KeyError, StopIteration, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_import_results(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.import_results'
    bl_label = 'Import External Analysis'
    bl_description = 'Import external analysis for the selected static QC view, matching the source calculation and atom order'
    bl_options = {'REGISTER', 'UNDO'}
    kind: EnumProperty(name='Analysis', items=[(k, label, '') for k, label in (
        ('atomic_property', 'Atomic charge'), ('bond_order', 'Static bond order'), ('orbital_composition', 'Hirshfeld MO composition'),
        ('esp_summary', 'ESP whole-surface metrics'), ('surface_regions', 'ESP atom / fragment regions'),
        ('surface_distribution', 'ESP / ALIE area distribution'), ('surface_samples', 'ESP / ALIE surface vertices'),
        ('igmh', 'IGMH integrals and contributions'), ('bader', 'Bader basin integrals'),
        ('ALIE', 'ALIE field pair'), ('RDG', 'RDG / NCI field pair'), ('property_csv', 'Generic atom / bond CSV'))])
    filepath: StringProperty(name='Native output / geometry Cube', subtype='FILE_PATH')
    companion_path: StringProperty(name='IGMH atmdg / color Cube', subtype='FILE_PATH')
    method: EnumProperty(name='Method', items=[(s, s, '') for s in ('Mulliken', 'Hirshfeld', 'ADCH', 'Mayer', 'Wiberg-Lowdin', 'Fuzzy', 'User declared')])
    custom_method: StringProperty(name='Declared method')
    fragments: StringProperty(name='Fragments (1-based; separate with ;)', description='Example: 1,2,3;4,5,6')
    surface: StringProperty(name='Surface definition / threshold', default='rho=0.001 electron/bohr^3')
    quantity: EnumProperty(name='Quantity', items=[('ESP', 'ESP', ''), ('ALIE', 'ALIE', '')])
    unit: StringProperty(name='Value unit', default='a.u.')
    property_name: StringProperty(name='Property name', default='Atomic property')
    target_kind: EnumProperty(name='CSV target', items=[('atoms', 'Atoms', ''), ('pairs', 'Bonds', '')])
    density_floor: FloatProperty(name='ALIE minimum density', default=1e-8, min=1e-12, precision=8)
    density_floor_text: StringProperty(name='ALIE minimum density (scientific notation)', default='1e-8', options={'SKIP_SAVE'})
    rdg_maxrho: FloatProperty(name='RDG density cutoff', default=.05, min=.000001, precision=6)
    def invoke(self, context, event):
        self.density_floor_text = f'{self.density_floor:.7g}'
        self._density_text_dialog = True
        return context.window_manager.invoke_props_dialog(self, width=620)
    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.prop(self, 'kind')
        layout.prop(self, 'filepath')
        if self.kind in ('igmh', 'ALIE', 'RDG'):
            layout.prop(self, 'companion_path')
        if self.kind in ('atomic_property', 'bond_order', 'property_csv'):
            layout.prop(self, 'method')
            if self.method == 'User declared':
                layout.prop(self, 'custom_method')
        if self.kind in ('igmh', 'orbital_composition', 'surface_regions'):
            layout.prop(self, 'fragments')
        if self.kind in ('esp_summary', 'surface_regions', 'surface_distribution', 'surface_samples'):
            layout.prop(self, 'surface')
        if self.kind in ('surface_distribution', 'surface_samples'):
            layout.prop(self, 'quantity')
            layout.prop(self, 'unit')
        if self.kind == 'property_csv':
            for name in ('property_name', 'unit', 'target_kind'):
                layout.prop(self, name)
        if self.kind in ('ALIE', 'RDG'):
            if self.kind == 'ALIE':
                layout.label(text='ALIE minimum density (scientific notation)')
                layout.prop(self, 'density_floor_text', text='')
            else:
                layout.prop(self, 'rdg_maxrho')
            if self.kind == 'RDG':
                layout.label(text=iface('Density threshold: {value} electron/bohr^3', value=f'{self.rdg_maxrho:.6g}'))
        layout.label(text='Source atom order and calculation association must match the selected static view')
    def begin(self, context):
        from .static_reference import capture_reference
        from .jobs import Job
        if self.kind == 'ALIE' and getattr(self, '_density_text_dialog', False):
            from ..result_display import scientific_threshold
            value = scientific_threshold(self.density_floor_text)
            if value < 1e-12:
                raise ValueError('ALIE minimum density must be at least 1e-12 electron/bohr^3')
            self.density_floor = value
        self._reference = capture_reference(owner(context))
        obj = self._reference[0][4]
        fragments = [[int(i.strip()) for i in fragment.split(',')] for fragment in self.fragments.split(';')] if self.fragments.strip() else []
        if any(not f or min(f) < 1 or len(set(f)) != len(f) for f in fragments):
            raise ValueError('Fragment atoms must be distinct positive source numbers')
        return Job('import_results', reference_dataset=str(self._reference[0][2]), reference_sha256=obj['qc_dataset_sha256'],
            source=str(Path(bpy.path.abspath(self.filepath)).resolve(strict=True)),
            companion_path=str(Path(bpy.path.abspath(self.companion_path)).resolve(strict=True)) if self.companion_path else None,
            kind=self.kind, method=self.custom_method if self.method == 'User declared' else self.method,
            parameters=dict(fragments_1based=fragments, surface_definition=self.surface, quantity=self.quantity,
                value_unit=self.unit, property_name=self.property_name, unit=self.unit, target_kind=self.target_kind,
                density_floor=self.density_floor, rdg_maxrho=self.rdg_maxrho))
    def accept(self, context, report):
        from .static_reference import validate_reference
        from .views import bind, field_view
        from ..data import load_dataset
        obj = validate_reference(self._reference)
        directory = self._job.directory / 'dataset'
        data = load_dataset(directory)
        if self.kind in ('ALIE', 'RDG'):
            from .quantitative_views import paired_analysis_view
            paired_analysis_view(directory, data, obj)
        else:
            bind(obj, directory, data)
            refresh(obj)
            obj.qc_results.table = data.metadata['result_sets'][-1]['id']


class QCBLENDER_OT_export_results(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.export_results'
    bl_label = 'Export Scientific CSV / SVG'
    bl_description = 'Export the selected scientific result to CSV, SVG or citation files as supported by the chosen export type'
    kind: EnumProperty(name='Export', items=[(s, label, '') for s, label in (
        ('table', 'Filtered table'), ('ir', 'IR spectrum'), ('raman', 'Raman spectrum'),
        ('orbitals', 'Orbital energy levels'), ('irc', 'IRC energy'), ('mayer', 'Mayer path'), ('profile', 'Spatial profile'),
        ('citations', 'Project citation checklist / BibTeX / RIS'))])
    output_directory: StringProperty(name='Output directory', subtype='DIR_PATH')
    mayer_pairs: StringProperty(name='Source atom pairs', options={'SKIP_SAVE'},
        description='For example 2-8, 3-11. Leave blank to export all imported pairs')
    make_plot: BoolProperty(name='Also export SVG', default=False)
    x_key: EnumProperty(name='X column', items=column_choices)
    y_key: EnumProperty(name='Y column', items=column_choices)
    plot_kind: EnumProperty(name='Plot', items=[('line', 'Line', ''), ('bar', 'Bars', ''), ('levels', 'Levels', '')])
    categorical: BoolProperty(name='X contains categories')
    line_shape: EnumProperty(name='Line shape', items=[('gaussian', 'Gaussian', ''), ('lorentzian', 'Lorentzian', '')])
    frequency_scale: FloatProperty(name='Frequency scale', default=1, min=.0001)
    fwhm_cm1: FloatProperty(name='FWHM (cm^-1)', default=16, min=.001)
    laser_nm: FloatProperty(name='Laser wavelength (nm)', default=532, min=1)
    temperature_kelvin: FloatProperty(name='Temperature (K)', default=298.15, min=.01)
    show_sticks: BoolProperty(name='Show original peak sticks', default=True)
    reverse_x: BoolProperty(name='Descending wavenumber axis', default=True)
    label_mode: EnumProperty(name='Orbital labels', items=[('ALL', 'All orbitals', ''),
                            ('FRONTIER', 'HOMO/LUMO and two neighbours', '')], default='ALL')
    use_energy_window: BoolProperty(name='Limit SVG energy window', default=False, options={'SKIP_SAVE'})
    energy_minimum: FloatProperty(name='Minimum energy (Y unit)', default=-1, precision=6)
    energy_maximum: FloatProperty(name='Maximum energy (Y unit)', default=1, precision=6)
    def invoke(self, context, event):
        from ..data_export import default_output_directory
        from .ui import ADDON_ID
        if not self.output_directory:
            self.output_directory = str(default_output_directory(context.preferences.addons[ADDON_ID].preferences.data_output_directory, bpy.data.filepath))
        obj = owner(context)
        if obj.get('qc_analysis_role') == 'irc_mayer' and not self.properties.is_property_set('mayer_pairs'):
            first, second = obj.get('qc_pair_a'), obj.get('qc_pair_b')
            if first and second:
                self.mayer_pairs = f'{first}-{second}'
        table = current_table(obj)
        if table:
            self.x_key = 'spin' if table['id'] == 'native:orbitals' else table['columns'][0]['key']
            self.y_key = default_numeric_column(table)
            if table['id'] == 'native:orbitals':
                self.plot_kind, self.categorical = 'levels', True
        return context.window_manager.invoke_props_dialog(self, width=560)
    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.prop(self, 'kind')
        layout.prop(self, 'output_directory')
        if self.kind == 'mayer':
            layout.prop(self, 'mayer_pairs')
            layout.label(text='For example 2-8, 3-11. Leave blank to export all imported pairs')
        if self.kind == 'table':
            layout.label(text='Exports every filtered row, including rows beyond the current page')
            layout.prop(self, 'make_plot')
            if self.make_plot:
                for name in ('x_key', 'y_key', 'plot_kind', 'categorical'):
                    layout.prop(self, name)
        if self.kind in ('ir', 'raman'):
            for name in ('line_shape', 'frequency_scale', 'fwhm_cm1'):
                layout.prop(self, name)
            if self.kind == 'raman':
                layout.prop(self, 'laser_nm')
                layout.prop(self, 'temperature_kelvin')
            layout.prop(self, 'show_sticks')
            layout.prop(self, 'reverse_x')
        if self.kind == 'orbitals' or self.kind == 'table' and self.make_plot and self.plot_kind == 'levels':
            layout.prop(self, 'label_mode')
            layout.prop(self, 'use_energy_window')
            if self.use_energy_window:
                layout.prop(self, 'energy_minimum')
                layout.prop(self, 'energy_maximum')
        if self.kind == 'citations':
            layout.label(text='All bound project sources; verified entries only in BibTeX/RIS')
    def begin(self, context):
        from .jobs import Job
        obj = owner(context)
        read_metadata(obj)
        request = dict(kind=self.kind, dataset=bpy.path.abspath(obj['qc_dataset']), dataset_sha256=obj['qc_dataset_sha256'],
                       output_directory=bpy.path.abspath(self.output_directory))
        if not self.output_directory.strip():
            raise ValueError('Choose an output directory')
        if self.kind == 'table':
            table = current_table(obj)
            if table is None:
                raise ValueError('Refresh results and select a table')
            request.update(table_id=table['id'], selection=selection(obj.qc_results, table))
            if self.make_plot:
                request['plot'] = dict(x_key=self.x_key, y_key=self.y_key, kind=self.plot_kind, categorical=self.categorical)
                if self.plot_kind == 'levels':
                    request['plot'].update(label_mode=self.label_mode,
                        energy_window=[self.energy_minimum, self.energy_maximum] if self.use_energy_window else None)
        elif self.kind in ('ir', 'raman'):
            request['parameters'] = dict(line_shape=self.line_shape, frequency_scale=self.frequency_scale,
                fwhm_cm1=self.fwhm_cm1, laser_nm=self.laser_nm, temperature_kelvin=self.temperature_kelvin)
            request['plot_options'] = dict(show_sticks=self.show_sticks, reverse_x=self.reverse_x)
        elif self.kind == 'mayer' and self.mayer_pairs.strip():
            request['parameters'] = dict(source_pairs=self.mayer_pairs.strip())
        elif self.kind == 'orbitals':
            request['parameters'] = dict(label_mode=self.label_mode,
                energy_window=[self.energy_minimum, self.energy_maximum] if self.use_energy_window else None)
        elif self.kind == 'citations':
            bindings = {binding_key(item) for item in context.scene.objects if item.get('qc_dataset')}
            request['datasets'] = [dict(dataset=path, dataset_sha256=digest) for path, digest in sorted(bindings)]
        return Job('export_results', **request)
    def accept(self, context, report):
        self.report({'INFO'}, 'Exported: ' + report['output_directory'])


FMO_INPUT_FIELDS = ('wavefunction_path', 'log_path', 'composition_path', 'receipt_path')


def fmo_inputs_changed(self, context):
    if getattr(self, '_filling_candidates', False) or not getattr(self, '_candidate_dialog', False):
        return
    from ..fmo_candidates import inspect_fmo_inputs
    try:
        obj = owner(context)
        supplied = {name: bpy.path.abspath(getattr(self, name)) if getattr(self, name) else '' for name in FMO_INPUT_FIELDS}
        self._candidate_info = inspect_fmo_inputs(read_metadata(obj), bpy.path.abspath(obj['qc_dataset']), supplied)
    except (ValueError, OSError, KeyError) as error:
        self._candidate_info = {'status': {}, 'diagnostics': [str(error)]}


class QCBLENDER_OT_fmo_results(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.fmo_results'
    bl_label = 'Frozen-Frontier Reactivity'
    bl_description = 'Estimate frontier-orbital reactivity from the matching closed-shell calculation using the frozen-orbital approximation'
    bl_options = {'REGISTER', 'UNDO'}
    wavefunction_path: StringProperty(name='Original FCHK (saved source used if empty)', subtype='FILE_PATH')
    log_path: StringProperty(name='Matching Gaussian SCF log', subtype='FILE_PATH')
    composition_path: StringProperty(name='Hirshfeld HOMO/LUMO log (optional)', subtype='FILE_PATH')
    receipt_path: StringProperty(name='Multiwfn input/output receipt (run.json)', subtype='FILE_PATH')
    def check(self, context):
        # RNA property updates receive OperatorProperties, not this Python
        # operator instance and its dialog cache. check() retains that state.
        paths = tuple(getattr(self, name) for name in FMO_INPUT_FIELDS)
        if paths == getattr(self, '_checked_paths', None):
            return False
        self._checked_paths = paths
        fmo_inputs_changed(self, context)
        return True
    def invoke(self, context, event):
        from ..fmo_candidates import discover_fmo_inputs
        try:
            obj = owner(context)
            supplied = {name: bpy.path.abspath(getattr(self, name)) if getattr(self, name) else '' for name in FMO_INPUT_FIELDS}
            self._candidate_info = discover_fmo_inputs(read_metadata(obj), bpy.path.abspath(obj['qc_dataset']), supplied)
            self._filling_candidates = True
            for name, path in self._candidate_info['paths'].items():
                if not getattr(self, name):
                    setattr(self, name, path)
            self._filling_candidates = False
            self._candidate_dialog = True
            self._checked_paths = tuple(getattr(self, name) for name in FMO_INPUT_FIELDS)
        except (ValueError, OSError, KeyError) as error:
            self._candidate_info = {'status': {}, 'diagnostics': [str(error)]}
        return context.window_manager.invoke_props_dialog(self, width=650)
    def draw(self, context):
        layout = ui_layout(self.layout)
        for name, label in (
                ('wavefunction_path', 'Original FCHK (saved source used if empty)'),
                ('log_path', 'Matching Gaussian SCF log'),
                ('composition_path', 'Hirshfeld HOMO/LUMO log (optional)'),
                ('receipt_path', 'Multiwfn input/output receipt (run.json)')):
            layout.label(text=label)
            layout.prop(self, name, text='')
            for line in textwrap.wrap(getattr(self, '_candidate_info', {}).get('status', {}).get(name, ''), width=75):
                layout.label(text=line)
        for diagnostic in getattr(self, '_candidate_info', {}).get('diagnostics', []):
            for line in textwrap.wrap(diagnostic, width=75):
                layout.label(text=line, icon='INFO')
        layout.label(text='Closed-shell canonical orbitals only; degenerate frontiers are unavailable')
        layout.label(text='Frozen orbitals, not relaxed N+/-1 Fukui calculations; eta=I-A')
    def begin(self, context):
        from .static_reference import capture_reference
        from .jobs import Job
        self._reference = capture_reference(owner(context))
        paths = {}
        for key, field in (('wavefunction_path', 'wavefunction_path'), ('companion_path', 'log_path'),
                           ('source', 'composition_path'), ('receipt_path', 'receipt_path')):
            value = getattr(self, field)
            if value:
                paths[key] = str(Path(bpy.path.abspath(value)).resolve(strict=True))
        return Job('import_results', kind='fmo', reference_dataset=str(self._reference[0][2]),
                   reference_sha256=self._reference[0][3], **paths)
    def accept(self, context, report):
        from .static_reference import validate_reference
        from .views import bind
        from ..data import load_dataset
        obj = validate_reference(self._reference)
        directory = self._job.directory / 'dataset'
        data = load_dataset(directory)
        bind(obj, directory, data)
        refresh(obj)
        obj.qc_results.table = data.metadata['result_sets'][-1]['id']
        local = data.metadata['fmo']['local_status']
        if local['status'] != 'available':
            self.report({'WARNING'}, '; '.join(local['reasons']))


class QCBLENDER_PT_scientific_results(bpy.types.Panel):
    bl_label = 'Scientific Results'
    bl_idname = 'QCBLENDER_PT_scientific_results'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCBlender'
    bl_options = {'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls, context):
        return context.object is not None and bool(source_object(context.object).get('qc_dataset'))
    def draw(self, context):
        obj = owner(context)
        layout = ui_layout(self.layout)
        row = layout.row(align=True)
        row.operator('qcblender.refresh_results', text='Refresh')
        row.operator('qcblender.import_results', text='Import analysis')
        layout.operator('qcblender.export_results')
        layout.operator('qcblender.fmo_results')
        if not tables(obj):
            layout.label(text='Refresh to load source tables')
            return
        state = obj.qc_results
        layout.prop(state, 'table')
        table = current_table(obj)
        if table is None:
            return
        layout.label(text=table['method'])
        layout.prop(state, 'show_details')
        if state.show_details:
            details = dict(source=table['source'], parameters=table.get('parameters', {}), diagnostics=table.get('diagnostics', {}))
            for line in detail_lines(details, max(24, int(context.region.width / 7) - 7)):
                layout.label(text=line)
        layout.prop(state, 'text')
        layout.prop(state, 'sort_by')
        layout.prop(state, 'descending')
        layout.prop(state, 'column')
        for boundary in ('minimum', 'maximum'):
            row = layout.row(align=True)
            row.prop(state, 'use_' + boundary)
            if getattr(state, 'use_' + boundary):
                row.prop(state, boundary, text='')
        try:
            indexes = select_rows(table, **selection(state, table))
        except ValueError as error:
            layout.label(text=str(error), icon='ERROR')
            return
        layout.label(text=iface('{shown} / {total} source rows', shown=len(indexes), total=len(table['rows'])))
        layout.prop(state, 'page')
        start = min(state.page - 1, max(0, (len(indexes) - 1) // 8)) * 8
        layout.label(text=' | '.join(c['label'] + (' [' + c['unit'] + ']' if c['unit'] else '') for c in table['columns']))
        for index in indexes[start:start + 8]:
            record = table['rows'][index]
            button = layout.operator('qcblender.result_row', text=' | '.join(format_cell(record[c['key']]) for c in table['columns']), depress=record['id'] == state.selected)
            button.row_id = record['id']
            button.action = 'SELECT'
        if state.selected:
            selected = next((record for record in table['rows'] if record['id'] == state.selected), None)
            target = selected.get('target', {}) if selected else {}
            row = layout.row(align=True)
            for action, label in (('LOCATE', 'Locate'), ('PIN', 'Pin'), ('ORBITAL', 'Orbital')):
                action_row = row.row(align=True)
                action_row.enabled = bool(target.get('orbital')) if action == 'ORBITAL' else bool(target.get('atoms') or target.get('position_angstrom'))
                button = action_row.operator('qcblender.result_row', text=label)
                button.row_id = state.selected
                button.action = action
            selected = next((record for record in table['rows'] if record['id'] == state.selected), None)
            if selected is not None:
                import textwrap
                details = layout.box()
                details.label(text='Selected source row')
                width = max(24, int(context.region.width / 7) - 7)
                for column in table['columns']:
                    value = format_cell(selected[column['key']])
                    text = column['label'] + ': ' + value + (' ' + column['unit'] if column['unit'] else '')
                    for line in textwrap.wrap(text, width=width):
                        details.label(text=line)
        row = layout.row(align=True)
        row.operator('qcblender.color_result', text='Color atoms').restore = False
        row.operator('qcblender.color_result', text='Element colors').restore = True
