"""Explicit plot adapters and CSV text for scientific SVG export."""
import csv
from io import StringIO


def spectrum_plot(result, *, show_sticks=True, reverse_x=True):
    """Plot density and optional integrated sticks on separate physical axes."""
    raman = result['kind'] == 'raman'
    # The full dimensional formula and omitted prefactor remain in metadata;
    # a compact axis label keeps the exported figure readable.
    unit = 'Å⁴ amu⁻¹ cm⁻²; relative' if raman else result['y_unit']
    title = 'Raman (non-resonant Stokes)' if raman else 'IR spectrum'
    if not raman and any(p['imaginary'] for p in result['peaks']):
        title += ' (negative = imaginary modes)'
    plot = {'title': title,
            'x_label': 'Raman shift' if raman else 'Wavenumber', 'x_unit': 'cm^-1',
            'y_label': 'Stokes density' if raman else 'IR density', 'y_unit': unit,
            'reverse_x': reverse_x, 'x_range': [result['x'][0], result['x'][-1]],
            'parameters': result['parameters'], 'series': [{'kind': 'line', 'label': result['parameters']['line_shape'] +
                f"; FWHM {result['parameters']['fwhm_cm1']:g} cm^-1; scale {result['parameters']['frequency_scale']:g}",
                'x': result['x'], 'y': result['y']}]}
    if show_sticks:
        peaks = [p for p in result['peaks'] if p['strength'] is not None]
        plot.update(y2_label='Integrated Stokes weight' if raman else 'Integrated IR intensity',
                    y2_unit='Å⁴ amu⁻¹ cm⁻³; relative' if raman else result['strength_unit'])
        plot['series'].append({'kind': 'stick', 'axis': 'y2',
            'label': 'Integrated model peaks (right axis)',
            'x': [p['display_frequency_cm1'] for p in peaks], 'y': [p['strength'] for p in peaks]})
    return plot


def spectrum_csv(result, *, peaks=False):
    """CSV includes actual units; missing values are empty, reasons explicit."""
    stream = StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    if peaks:
        keys = ['id', 'source_number', 'mode_index', 'frequency_cm1', 'display_frequency_cm1', 'imaginary',
                'source_value', 'source_unit', 'strength', 'excluded_reason', 'depolarization_p', 'depolarization_u', 'depolarization']
        writer.writerow(keys + ['strength_unit'])
        for row in result['peaks']:
            writer.writerow([row.get(k) for k in keys] + [result['strength_unit']])
    else:
        writer.writerow(['wavenumber_cm1', 'density', 'density_unit'])
        writer.writerows((x, y, result['y_unit']) for x, y in zip(result['x'], result['y'], strict=True))
    return stream.getvalue()


def result_set_plot(table, x_key, y_key, *, kind='line', categorical=False,
                    label_mode='ALL', energy_window=None):
    """Plot exactly the supplied table snapshot; no sorting or normalization.

    Handles ESP/ALIE distributions, IGMH/MO contributions, orbital energy
    levels and other finite two-column tables with declared units. The caller
    chooses axes/kind explicitly, preserving each method's own definitions.
    Level labels and energy_window only affect SVG presentation, never rows.
    """
    columns = {c['key']: c for c in table['columns']}
    xcol, ycol = columns[x_key], columns[y_key]
    rows = table['rows']
    if kind == 'levels':
        categorical = categorical or xcol['unit'] in ('', 'channel', 'label', 'identity', '1-based', 'native numbering')
        categorical = categorical or any(isinstance(r.get(x_key), str) for r in rows)
    if (not categorical and not xcol.get('unit')) or not ycol.get('unit'):
        raise ValueError('Plot columns require explicit units')
    x = list(range(1, len(rows) + 1)) if categorical else [r.get(x_key) for r in rows]
    categories = list(dict.fromkeys(str(r.get(x_key, '')) for r in rows)) if categorical and kind == 'levels' else []
    if categories:
        x = [categories.index(str(r.get(x_key, ''))) + 1 for r in rows]
    series = {'kind': kind, 'label': table['method'], 'x': x, 'y': [r.get(y_key) for r in rows]}
    if categorical:
        series['point_labels'] = [str(r.get(x_key, '')) for r in rows]
    if kind == 'levels':
        series['point_labels'] = [str(r.get('number', r.get(x_key, ''))) +
            (f" ({r['frontier']})" if r.get('frontier') else '') for r in rows]
        series['label_mask'] = _level_label_mask(rows, label_mode)
    plot = {'title': table['title'], 'x_label': xcol['label'],
            'x_unit': 'category index' if categorical else xcol['unit'],
            'y_label': ycol['label'], 'y_unit': ycol['unit'], 'series': [series]}
    if categories:
        plot.update(x_ticks=[(i + 1, value) for i, value in enumerate(categories)],
                    x_range=[0, len(categories) + 1])
    if kind == 'levels':
        plot['label_mode'] = label_mode
        if energy_window is not None:
            plot['y_range'] = list(energy_window)
    return plot


def _level_label_mask(rows, mode):
    if mode not in ('ALL', 'FRONTIER'):
        raise ValueError('Level label mode must be ALL or FRONTIER')
    if mode == 'ALL':
        return [True] * len(rows)
    frontiers = [(r.get('spin'), r.get('number')) for r in rows if r.get('frontier') in ('HOMO', 'LUMO')]
    if not frontiers:
        raise ValueError('Frontier labels require explicit HOMO/LUMO identities')
    return [any(r.get('spin') == spin and isinstance(r.get('number'), (int, float)) and
                abs(r['number'] - number) <= 2 for spin, number in frontiers) for r in rows]


def dataset_plot(data, kind, parameters=None):
    """Adapt existing IRC/Mayer/profile/distribution/orbital scientific data."""
    arrays, meta = data.arrays, data.metadata
    config = dict(parameters or {})
    kind = kind.lower()
    if kind in ('ir', 'raman'):
        from .spectroscopy import spectrum
        options = {key: config.pop(key) for key in ('show_sticks', 'reverse_x') if key in config}
        return spectrum_plot(spectrum(data, kind, config), **options)
    if kind == 'irc':
        y = arrays['irc_energies'].tolist()
        return {'title': 'IRC electronic energy', 'x_label': 'Source step', 'x_unit': 'index (1-based)',
                'y_label': 'Electronic total energy', 'y_unit': 'hartree',
                'series': [{'label': 'IRC energy', 'x': list(range(1, len(y) + 1)), 'y': y}]}
    if kind == 'mayer':
        orders, pairs = arrays['mayer_orders'], arrays['mayer_pairs']
        selected = config.get('pair_indexes', range(len(pairs)))
        if 'source_pairs' in config:
            from .mayer import plot_pair_indexes
            selected = plot_pair_indexes(pairs, config['source_pairs'])
        return {'title': 'Mayer bond order along path', 'x_label': 'Source step', 'x_unit': 'index (1-based)',
                'y_label': 'Mayer bond order', 'y_unit': 'dimensionless', 'series': [
                    {'label': f'Atoms {int(pairs[i][0])}–{int(pairs[i][1])}',
                     'x': list(range(1, len(orders) + 1)), 'y': orders[:, i].tolist()} for i in selected]}
    if kind == 'profile':
        field = meta['profile']['field']
        return {'title': 'Spatial field sampling', 'x_label': 'Distance', 'x_unit': 'angstrom',
                'y_label': field.get('label', 'Field value'), 'y_unit': field['unit'],
                'series': [{'label': 'Valid source samples', 'x': arrays['profile_distance'].tolist(),
                            'y': [float(v) if valid else None for v, valid in
                                  zip(arrays['profile_values'], arrays['profile_valid'], strict=True)]}]}
    if kind in ('esp_area', 'alie_area'):
        analysis = meta['analysis']
        bins = analysis['area_bins']
        return {'title': 'ALIE surface distribution' if kind == 'alie_area' else 'ESP surface distribution',
                'x_label': 'Source bin center', 'x_unit': analysis['distribution_center_unit'],
                'y_label': 'Surface area per source bin', 'y_unit': analysis['area_unit'],
                'series': [{'kind': 'bar', 'label': 'Original bin area (no normalization)',
                            'x': [b['center'] for b in bins], 'y': [b['area'] for b in bins]}]}
    if kind == 'orbitals':
        from .data import orbital_selection
        info = meta['orbitals']
        if info.get('energy_unit') != 'hartree':
            raise ValueError('Orbital level plot requires explicit hartree energies')
        series = []
        for spin, count in ([('alpha', info['norba']), ('beta', info['norbb'])]
                            if info['kind'] == 'unrestricted' else [('alpha', len(arrays['mo_occs']))]):
            records = [orbital_selection(data, spin, 'EXPLICIT', i + 1) for i in range(count)]
            frontiers = {}
            for choice in ('HOMO', 'LUMO'):
                try:
                    frontiers[orbital_selection(data, spin, choice)['source_number']] = choice
                except ValueError:
                    pass
            restricted = info['kind'] == 'restricted'
            series.append({'kind': 'levels', 'label': 'Restricted spatial orbitals' if restricted else spin + ' orbital energies',
                           'x': [1 if spin == 'alpha' else 2] * count,
                           'y': [r['energy_hartree'] for r in records],
                           'label_mask': _level_label_mask([dict(number=r['source_number'], spin=spin,
                               frontier=frontiers.get(r['source_number'], '')) for r in records], config.get('label_mode', 'ALL')),
                           'point_labels': [f"{r['source_number']} occ={float(arrays['mo_occs'][i]) if restricted else r['occupation']:g}"
                                            for i, r in enumerate(records)]})
        plot = {'title': 'Molecular orbital energies', 'x_label': 'Orbital channel', 'x_unit': 'restricted/alpha=1, beta=2',
                'y_label': 'Orbital energy', 'y_unit': 'hartree', 'series': series, 'x_range': [0, 3],
                'label_mode': config.get('label_mode', 'ALL')}
        if config.get('energy_window') is not None:
            plot['y_range'] = list(config['energy_window'])
        return plot
    raise ValueError('Unsupported Dataset plot kind; use an explicit result_set_plot for external tables')
