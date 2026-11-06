"""One source-verified selection path for tables, plots and viewport picking."""
import json

import bpy

from ..data import load_dataset
from ..result_tables import result_sets, select_rows
from .source_browser import binding_key, read_metadata, source_object

_datasets = {}


def dataset(obj):
    read_metadata(obj)
    key = binding_key(obj)
    if key not in _datasets:
        _datasets[key] = load_dataset(bpy.path.abspath(obj['qc_dataset']))
    data = _datasets[key]
    if (data.metadata['source']['sha256'] != obj.get('qc_source_sha256')
            or data.metadata.get('selected_job', -1) != obj.get('qc_source_job', -1)):
        raise ValueError('Atom view source identity differs from its Dataset')
    return data


def clear_cache():
    _datasets.clear()


def selection_owner(obj):
    if obj is None:
        raise ValueError('Select a bound QC object')
    while obj is not None:
        if obj.get('qc_view_kind') == 'atoms' and obj.get('qc_dataset'):
            return obj
        obj = obj.parent
    raise ValueError('Select the bound atom view to locate source atoms')


def selected_atoms(obj):
    record = json.loads(obj.get('qc_linked_selection', '{}'))
    if record.get('binding') != list(binding_key(obj)):
        return []
    return record.get('atoms', [])


def clear_selection(obj):
    if 'qc_linked_selection' in obj:
        del obj['qc_linked_selection']
    obj.qc_results.selected = ''


def sync_source_selection(obj, *, mode_index=None, step=None):
    """Update cached tables only; mode/step controls do not load plots or arrays."""
    from .scientific_results import tables
    for table in tables(obj):
        for row in table['rows']:
            target = row.get('target', {})
            match = ((mode_index is not None and target.get('mode_index') == mode_index)
                     or (step is not None and table['id'] == 'native:irc' and target.get('frame') == step))
            if match and obj.qc_results.table == table['id']:
                obj.qc_results.selected = row['id']
                return


def choose(context, obj, table_id, row_id, *, extend=False):
    """Resolve canonical rows before modifying a selection or scientific view."""
    from .geometry import current_geometry
    from .scientific_results import _tables, selection
    data = dataset(obj)
    records = result_sets(data)
    table = next((t for t in records if t['id'] == table_id), None)
    row = next((r for r in table['rows'] if r['id'] == row_id), None) if table else None
    if row is None:
        raise ValueError('Selected source row is no longer available')
    target = row.get('target', {})
    if obj.get('qc_display_only'):
        raise ValueError('Select the original scientific view, not a static display snapshot')
    if any(key in target for key in ('atoms', 'mode_index', 'frame')):
        positions, geometry = current_geometry(obj, data)
        if 'frame' in target:
            if not obj.get('qc_irc'):
                raise ValueError('Choose the matching source path frame before locating this row')
            from .irc import set_irc_step
            set_irc_step(obj, target['frame'], data=data)
        elif geometry['kind'] != 'source':
            raise ValueError('Static result selection requires its original source configuration')
        if 'mode_index' in target:
            index = target['mode_index']
            if not 0 <= index < len(obj.qc_settings.modes):
                raise ValueError('Selected source mode is no longer available')
            obj.qc_settings.active_mode = index
    _tables[binding_key(obj)] = records
    if obj.qc_results.table != table_id:
        obj.qc_results.table = table_id
    obj.qc_results.selected = row_id
    atoms = set(selected_atoms(obj)) if extend else set()
    incoming = set(target.get('atoms', []))
    if extend and incoming and incoming.issubset(atoms):
        atoms.difference_update(incoming)
    else:
        atoms.update(incoming)
    obj['qc_linked_selection'] = json.dumps({'binding': list(binding_key(obj)),
        'table': table_id, 'row': row_id, 'atoms': sorted(atoms)})
    # Show a picked row even if a previous text/range filter hid it. No values change.
    indexes = select_rows(table, **selection(obj.qc_results, table))
    selected_index = next(i for i, value in enumerate(table['rows']) if value['id'] == row_id)
    if selected_index not in indexes:
        obj.qc_results.text = ''
        obj.qc_results.use_minimum = obj.qc_results.use_maximum = False
        indexes = select_rows(table, **selection(obj.qc_results, table))
    obj.qc_results.page = indexes.index(selected_index) // 8 + 1
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type in ('VIEW_3D', 'PROPERTIES'):
                area.tag_redraw()
    return row
