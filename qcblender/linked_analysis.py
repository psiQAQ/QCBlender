"""Source-identified plot snapshots for interactive analysis, independent of bpy."""
from copy import deepcopy
import math

import numpy as np

from .plot_data import dataset_plot, spectrum_plot
from .result_tables import result_sets, select_rows


def source_identity(data):
    source = data.metadata['source']
    return {'source_sha256': source['sha256'], 'selected_job': data.metadata.get('selected_job')}


def _reference(table, row):
    return {'table': table, 'row': row['id'], 'target': deepcopy(row.get('target', {}))}


def axis_range(values, *, zero=False):
    finite = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    if not finite:
        return (0., 1.)
    low, high = min(finite), max(finite)
    if zero:
        low, high = min(0., low), max(0., high)
    pad = (high - low) * .06 if high > low else max(abs(low) * .06, 1e-6)
    return low - pad, high + pad


def plot_ranges(plot):
    """Keep separate ordinate ranges for integrated peaks and broadened density."""
    series = plot['series']
    xs = [v for s in series for v in s['x'] if v is not None]
    y = [v for s in series if s.get('axis') != 'y2' for v in s['y']]
    y2 = [v for s in series if s.get('axis') == 'y2' for v in s['y']]
    zero = any(s.get('kind') in ('stick', 'bar') for s in series)
    return {'x': list(plot.get('x_range') or axis_range(xs)),
            'y': list(plot.get('y_range') or axis_range(y, zero=zero)),
            'y2': list(plot.get('y2_range') or axis_range(y2, zero=True))}


def linked_plot(data, kind, *, table_id='', column='', filters=None, parameters=None,
                mayer_data=None, pair_index=0):
    """Adapt existing scientific data without normalizing or changing its arrays.

    Only source peaks/records/steps receive targets. A broadened line is not a
    mode and its pixels never acquire a fabricated single-mode identity.
    """
    kind = kind.upper()
    model = {'kind': kind, 'source': source_identity(data), 'plots': [], 'records': [],
             'table': table_id, 'column': column, 'parameters': dict(parameters or {})}
    if kind in ('IR', 'RAMAN'):
        from .spectroscopy import spectrum
        result = spectrum(data, kind.lower(), parameters)
        plot = spectrum_plot(result)
        records = []
        for peak in result['peaks']:
            records.append({'table': 'native:modes', 'row': str(peak['source_number']),
                            'target': {'mode_index': peak['mode_index']},
                            'x': peak['display_frequency_cm1'], 'value': peak['strength'],
                            'label': str(peak['source_number']), 'details': dict(peak)})
        plot['series'][1]['references'] = [r for r in records if r['value'] is not None]
        model.update(plots=[plot], records=records, table='native:modes')
    elif kind == 'ATOMS':
        available = result_sets(data)
        if not table_id:
            table = next((t for t in available if any(len(r.get('target', {}).get('atoms', [])) == 1
                                                     for r in t['rows'])), None)
        else:
            table = next((t for t in available if t['id'] == table_id), None)
        if table is None:
            raise ValueError('Choose a result table with verified source atoms')
        from .result_display import default_numeric_column
        column = column or default_numeric_column(table)
        field = next((c for c in table['columns'] if c['key'] == column), None)
        if field is None or not field['unit']:
            raise ValueError('Choose an atomic numeric column with an explicit unit')
        records = []
        for row in table['rows']:
            if len(row.get('target', {}).get('atoms', [])) != 1:
                continue
            value = row.get(column)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
                raise ValueError('Choose an atomic numeric column with an explicit unit')
            records.append({**_reference(table['id'], row), 'x': len(records) + 1,
                            'value': value, 'label': str(row['target']['atoms'][0] + 1),
                            'details': deepcopy(row)})
        if not records:
            raise ValueError('Choose a result table with verified source atoms')
        indexes = select_rows(table, **(filters or {}))
        order = {table['rows'][i]['id']: n for n, i in enumerate(indexes)}
        accepted = set(order)
        visible = sorted((r for r in records if r['row'] in accepted), key=lambda r: order[r['row']])
        # The complete table sets the range. Filtering does not rescale values.
        full_range = axis_range([r['value'] for r in records], zero=True)
        for index, row in enumerate(visible):
            row['x'] = index + 1
        plot = {'title': table['title'], 'x_label': 'Source atom', 'x_unit': '1-based',
                'y_label': field['label'], 'y_unit': field['unit'],
                'x_range': [0., max(2., len(visible) + 1.)], 'y_range': list(full_range),
                'series': [{'kind': 'bar', 'label': table['method'],
                            'x': [r['x'] for r in visible], 'y': [r['value'] for r in visible],
                            'references': visible, 'point_labels': [r['label'] for r in visible]}]}
        model.update(plots=[plot], records=records, table=table['id'], column=column)
    elif kind == 'IRC':
        plot = dataset_plot(data, 'irc')
        records = [{'table': 'native:irc', 'row': str(i + 1), 'target': {'frame': i + 1},
                    'x': i + 1, 'value': float(value), 'label': str(i + 1)}
                   for i, value in enumerate(data.arrays['irc_energies'])]
        plot['series'][0]['references'] = records
        model.update(plots=[plot], records=records, table='native:irc')
        if mayer_data is not None:
            from .mayer import validate_binding
            validate_binding(data, mayer_data)
            pairs = mayer_data.arrays['mayer_pairs']
            if not 0 <= pair_index < len(pairs):
                raise ValueError('Mayer pair is outside the imported table')
            other = dataset_plot(mayer_data, 'mayer', {'pair_indexes': [pair_index]})
            pair = list(map(int, pairs[pair_index]))
            other['series'][0]['references'] = [dict(r, target={'frame': i + 1, 'atoms': [p - 1 for p in pair]})
                                                for i, r in enumerate(records)]
            model['plots'].append(other)
    else:
        raise ValueError('Choose IR, Raman, atomic properties or IRC analysis')
    for plot in model['plots']:
        for series in plot['series']:
            series.setdefault('kind', 'line')
        plot['ranges'] = plot_ranges(plot)
    return model


def nearest_records(plot, x, tolerance):
    """Return every source record at the closest abscissa, including degeneracy."""
    records = [r for s in plot['series'] for r in s.get('references', [])
               if r.get('value') is not None]
    if not records:
        return []
    distance = min(abs(r['x'] - x) for r in records)
    if distance > tolerance:
        return []
    return [r for r in records if math.isclose(abs(r['x'] - x), distance, rel_tol=1e-9, abs_tol=1e-10)]


def atom_records(model, numbers):
    """Numbers are zero-based scientific identities, never display mesh indexes."""
    selected = set(numbers)
    return [r for r in model['records'] if selected.intersection(r['target'].get('atoms', []))]


def irc_frame_plan(count, first=1, last=0, hold=4, fps=24):
    if any(type(v) is not int for v in (count, first, last, hold, fps)):
        raise ValueError('IRC export steps, hold and frame rate must be integers')
    last = last or count
    if not 1 <= first <= last <= count or not 1 <= hold <= 10000 or not 1 <= fps <= 240:
        raise ValueError('Invalid IRC export step range, hold or frame rate')
    return [{'source_step': step, 'png': f'step-{step:06d}.png',
             'frame_start': index * hold + 1, 'frame_end': (index + 1) * hold}
            for index, step in enumerate(range(first, last + 1))]


def ray_spheres(origin, direction, centers, radii, visible=None):
    """Pick the first visible atom sphere in source/display coordinates."""
    centers, radii = np.asarray(centers, float), np.asarray(radii, float)
    origin, direction = np.asarray(origin, float), np.asarray(direction, float)
    direction = direction / np.linalg.norm(direction)
    delta = centers - origin
    along = delta @ direction
    square = radii ** 2 - np.sum(delta * delta, axis=1) + along ** 2
    valid = square >= 0
    if visible is not None:
        valid &= np.asarray(visible, bool)
    root = np.sqrt(np.maximum(square, 0))
    distances = np.where(along - root >= 0, along - root, along + root)
    valid &= distances >= 0
    if not np.any(valid):
        return None
    return int(np.argmin(np.where(valid, distances, np.inf)))
