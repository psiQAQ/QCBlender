"""One browser for source tables, scientific plots and external analyses."""
import json
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from mathutils import Vector

from ..i18n import error_text, iface, ui_layout
from ..result_tables import format_cell, result_sets, select_rows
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


class QCScientificResults(bpy.types.PropertyGroup):
    table: EnumProperty(name='Result', items=table_choices)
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
    label.location = center + Vector((.12, .12, .12))
    if context.scene.camera:
        label.rotation_euler = (obj.matrix_world.inverted().to_quaternion() @ context.scene.camera.matrix_world.to_quaternion()).to_euler()
    text.materials.append(material('QC result text', (.15, .15, .15, 1)))


class QCBLENDER_OT_result_row(bpy.types.Operator):
    bl_idname = 'qcblender.result_row'
    bl_label = 'Select Result Row'
    bl_options = {'REGISTER', 'UNDO'}
    row_id: StringProperty()
    action: EnumProperty(items=[('SELECT', 'Select', ''), ('LOCATE', 'Locate', ''), ('PIN', 'Pin in 3D', ''), ('ORBITAL', 'Choose orbital', '')])
    def execute(self, context):
        try:
            obj = owner(context)
            table, row = chosen_row(obj, self.row_id or obj.qc_results.selected)
            obj.qc_results.selected = row['id']
            if self.action == 'SELECT' and 'mode_index' in row.get('target', {}):
                obj.qc_settings.active_mode = row['target']['mode_index']
            if self.action in ('LOCATE', 'PIN'):
                locate_result(context, obj, table, row, self.action == 'PIN')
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
    bl_options = {'REGISTER', 'UNDO'}
    restore: BoolProperty(default=False)
    def execute(self, context):
        from .graph import view_modifier
        from .node_identity import socket_name
        from .views import material
        try:
            obj = owner(context)
            if obj.type != 'MESH' or obj.get('qc_view_kind') != 'atoms':
                raise ValueError('Select an independent QC atom mesh')
            from .geometry import writable_atom_mesh
            writable_atom_mesh(obj)
            read_metadata(obj)
            modifier = view_modifier(obj)
            socket = next(i for i in modifier.node_group.interface.items_tree if i.item_type == 'SOCKET' and i.in_out == 'INPUT' and socket_name(i) == 'Material')
            if self.restore:
                modifier[socket.identifier] = material('QC Elements', (.35, .35, .35, 1), 'qc_element_color')
                obj.update_tag()
                return {'FINISHED'}
            table = current_table(obj)
            if table is None:
                raise ValueError('Refresh results and choose a table')
            indexes = select_rows(table, **selection(obj.qc_results, table))
            values = {}
            for index in indexes:
                row = table['rows'][index]
                atoms = row.get('target', {}).get('atoms', [])
                value = row.get(obj.qc_results.column)
                if len(atoms) != 1 or not isinstance(value, (int, float)):
                    raise ValueError('Coloring needs one numeric value per atom; filter orbital/fragment rows first')
                if atoms[0] in values:
                    raise ValueError('Multiple rows refer to one atom; narrow the filter before coloring')
                values[atoms[0]] = float(value)
            if not values:
                raise ValueError('No matching atomic values')
            lo, hi = min(values.values()), max(values.values())
            colors = []
            for i in range(len(obj.data.vertices)):
                fraction = (values[i] - lo) / (hi - lo) if i in values and hi != lo else .5
                colors.extend((fraction, .25 + .5 * (1 - abs(2 * fraction - 1)), 1 - fraction, 1) if i in values else (.5, .5, .5, 1))
            for name, dtype, field, payload in (
                ('qc_result_value', 'FLOAT', 'value', [values.get(i, 0) for i in range(len(obj.data.vertices))]),
                ('qc_result_valid', 'BOOLEAN', 'value', [i in values for i in range(len(obj.data.vertices))]),
                ('qc_result_color', 'FLOAT_COLOR', 'color', colors)):
                attribute = obj.data.attributes.get(name) or obj.data.attributes.new(name, dtype, 'POINT')
                attribute.data.foreach_set(field, payload)
            modifier[socket.identifier] = material('QC result colors', (.5, .5, .5, 1), 'qc_result_color')
            obj['qc_result_attribute'] = json.dumps(dict(table=table['id'], column=obj.qc_results.column,
                source=table['source'], minimum=lo, maximum=hi, selection=selection(obj.qc_results, table)))
            obj.update_tag()
        except (ValueError, OSError, KeyError, StopIteration, RuntimeError) as error:
            self.report({'ERROR'}, error_text(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class QCBLENDER_OT_import_results(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.import_results'
    bl_label = 'Import External Analysis'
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
    rdg_maxrho: FloatProperty(name='RDG density cutoff', default=.05, min=.000001, precision=6)
    def invoke(self, context, event):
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
            layout.prop(self, 'density_floor' if self.kind == 'ALIE' else 'rdg_maxrho')
            threshold = self.density_floor if self.kind == 'ALIE' else self.rdg_maxrho
            layout.label(text=iface('Density threshold: {value} electron/bohr^3', value=f'{threshold:.6g}'))
        layout.label(text='Source atom order and calculation association must match the selected static view')
    def begin(self, context):
        from .static_reference import capture_reference
        from .jobs import Job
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
    kind: EnumProperty(name='Export', items=[(s, label, '') for s, label in (
        ('table', 'Filtered table'), ('ir', 'IR spectrum'), ('raman', 'Raman spectrum'),
        ('orbitals', 'Orbital energy levels'), ('irc', 'IRC energy'), ('mayer', 'Mayer path'), ('profile', 'Spatial profile'),
        ('citations', 'Project citation checklist / BibTeX / RIS'))])
    output_directory: StringProperty(name='Output directory', subtype='DIR_PATH')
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
    def invoke(self, context, event):
        from ..data_export import default_output_directory
        from .ui import ADDON_ID
        if not self.output_directory:
            self.output_directory = str(default_output_directory(context.preferences.addons[ADDON_ID].preferences.data_output_directory, bpy.data.filepath))
        return context.window_manager.invoke_props_dialog(self, width=560)
    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.prop(self, 'kind')
        layout.prop(self, 'output_directory')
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
        elif self.kind in ('ir', 'raman'):
            request['parameters'] = dict(line_shape=self.line_shape, frequency_scale=self.frequency_scale,
                fwhm_cm1=self.fwhm_cm1, laser_nm=self.laser_nm, temperature_kelvin=self.temperature_kelvin)
        elif self.kind == 'citations':
            bindings = {binding_key(item) for item in context.scene.objects if item.get('qc_dataset')}
            request['datasets'] = [dict(dataset=path, dataset_sha256=digest) for path, digest in sorted(bindings)]
        return Job('export_results', **request)
    def accept(self, context, report):
        self.report({'INFO'}, 'Exported: ' + report['output_directory'])


class QCBLENDER_OT_fmo_results(AsyncOperation, bpy.types.Operator):
    bl_idname = 'qcblender.fmo_results'
    bl_label = 'Frozen-Frontier Reactivity'
    bl_options = {'REGISTER', 'UNDO'}
    wavefunction_path: StringProperty(name='Original FCHK (saved source used if empty)', subtype='FILE_PATH')
    log_path: StringProperty(name='Matching Gaussian SCF log', subtype='FILE_PATH')
    composition_path: StringProperty(name='Hirshfeld HOMO/LUMO log (optional)', subtype='FILE_PATH')
    receipt_path: StringProperty(name='Multiwfn input/output receipt (run.json)', subtype='FILE_PATH')
    def invoke(self, context, event):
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
            import textwrap
            details = dict(source=table['source'], parameters=table.get('parameters', {}), diagnostics=table.get('diagnostics', {}))
            for key, value in details.items():
                for line in textwrap.wrap(key + ': ' + json.dumps(value, ensure_ascii=False), width=58):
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
            row = layout.row(align=True)
            for action, label in (('LOCATE', 'Locate'), ('PIN', 'Pin'), ('ORBITAL', 'Orbital')):
                button = row.operator('qcblender.result_row', text=label)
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
        row.operator('qcblender.color_result', text='Color atoms')
        row.operator('qcblender.color_result', text='Element colors').restore = True
