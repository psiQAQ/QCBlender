"""Display selections derived from verified result tables; source rows stay intact."""
import math
import textwrap

from .color_mapping import color_fraction, validate_range


def default_numeric_column(table):
    columns = [column['key'] for column in table['columns']]
    numeric = [key for key in columns if any(type(row.get(key)) in (int, float) for row in table['rows'])]
    for key in ('energy', 'value', 'charge', 'dual', 'percent', 'area', 'frequency'):
        if key in numeric:
            return key
    return next((key for key in numeric if key not in ('number', 'atom', 'orbital', 'frame', 'step')), numeric[0] if numeric else columns[0])


def detail_lines(record, width=48, prefix=''):
    """Keep nested quality diagnostics readable without flattening away identity."""
    for key, value in record.items():
        label = prefix + str(key)
        if isinstance(value, dict):
            yield from detail_lines(value, width, label + ' / ')
        else:
            text = ', '.join(str(item) for item in value) if isinstance(value, list) else str(value)
            yield from textwrap.wrap(label + ': ' + text, width=max(24, width))


def atomic_values(table, indexes, column, count):
    values, seen = {}, set()
    for index in indexes:
        row = table['rows'][index]
        atoms = row.get('target', {}).get('atoms', [])
        if len(atoms) != 1 or type(atoms[0]) is not int or not 0 <= atoms[0] < count:
            raise ValueError('Coloring needs one numeric value per atom; filter orbital/fragment rows first')
        atom = atoms[0]
        if atom in seen:
            raise ValueError('Multiple rows refer to one atom; narrow the filter before coloring')
        seen.add(atom)
        value = row.get(column)
        if value is None:
            continue
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError('Coloring needs finite numeric values or declared missing values')
        values[atom] = float(value)
    if not values:
        raise ValueError('No matching atomic values')
    return values


def default_color_range(values, signed=False):
    low, high = min(values), max(values)
    mode = 'ZERO' if signed or low < 0 < high else 'FREE'
    if low == high:
        if mode == 'ZERO' and low != 0:
            low, high = min(low, 0.), max(high, 0.)
        else:
            margin = max(abs(low) * .05, 1e-6)
            low, high = low - margin, high + margin
    return mode, (low, 0. if mode == 'ZERO' else (low + high) / 2, high)


def atomic_color_arrays(values, count, limits, mode):
    limits = validate_range(*limits, mode)
    fractions = color_fraction(list(values.values()), *limits, mode)
    by_atom = dict(zip(values, fractions))
    return ([values.get(i, 0.) for i in range(count)], [i in values for i in range(count)],
            [float(by_atom.get(i, .5)) for i in range(count)])


def scientific_threshold(text):
    try:
        value = float(text)
    except (TypeError, ValueError) as error:
        raise ValueError('Enter a finite positive density threshold, for example 1e-8') from error
    if not math.isfinite(value) or value <= 0:
        raise ValueError('Enter a finite positive density threshold, for example 1e-8')
    return value
