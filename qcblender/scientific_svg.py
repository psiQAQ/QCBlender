"""Small scientific SVG renderer: lines, sticks, bars and orbital energy levels."""
import math
import xml.etree.ElementTree as ET


NS = 'http://www.w3.org/2000/svg'
COLORS = ('#1565c0', '#c62828', '#2e7d32', '#6a1b9a', '#ef6c00', '#00695c')


def _finite(value):
    if isinstance(value, bool):
        raise ValueError('Boolean values are not scientific coordinates')
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('SVG coordinates must be finite')
    return value


def _ticks(lower, upper):
    step = (upper - lower) / 5
    exponent = 10 ** math.floor(math.log10(step))
    nice = next(v for v in (1, 2, 2.5, 5, 10) if v * exponent >= step) * exponent
    first = math.ceil(lower / nice) * nice
    return [first + n * nice for n in range(12) if first + n * nice <= upper + nice * 1e-9]


def render_svg(plot, *, width=960, height=600):
    """Return XML-safe SVG from an explicit finite plot specification.

    plot contains title/x_label/x_unit/y_label/y_unit and series; each series
    has label, kind (line/stick/bar/levels), x/y lists. None splits a line and
    denotes missing values. levels may include point_labels and label_mask;
    labels in each x channel retain >=13 px spacing, expanding height as needed.
    Series with axis='y2' use separately declared y2_label/y2_unit and scale.
    Axis limits may
    be supplied as x_range/y_range and reverse_x preserves spectral convention.
    """
    if type(width) is not int or type(height) is not int or width < 480 or height < 360:
        raise ValueError('SVG canvas requires integer width >= 480 and height >= 360')
    series = plot.get('series', [])
    if not series:
        raise ValueError('SVG needs at least one series')
    prepared, xs, ys, ys2 = [], [], [], []
    for index, item in enumerate(series):
        kind = item.get('kind', 'line')
        if kind not in ('line', 'stick', 'bar', 'levels'):
            raise ValueError('Unsupported scientific SVG series kind')
        x, y = item['x'], item['y']
        if len(x) != len(y):
            raise ValueError('SVG x/y counts disagree')
        points = [(None if a is None else _finite(a), None if b is None else _finite(b)) for a, b in zip(x, y)]
        valid = [(a, b) for a, b in points if a is not None and b is not None]
        xs.extend(a for a, _ in valid)
        axis = item.get('axis', 'y')
        if axis not in ('y', 'y2'):
            raise ValueError('SVG series axis must be y or y2')
        values = ys2 if axis == 'y2' else ys
        values.extend(b for _, b in valid)
        if kind in ('stick', 'bar'):
            values.append(0.0)
        prepared.append((item, kind, points, COLORS[index % len(COLORS)]))
    if not xs or not ys:
        raise ValueError('SVG has no finite data points')
    def limits(key, values):
        if key in plot:
            lo, hi = map(_finite, plot[key])
            if lo >= hi:
                raise ValueError('SVG range must increase')
            return lo, hi
        lo, hi = min(values), max(values)
        pad = (hi - lo) * .06 if hi > lo else max(abs(lo) * .06, 1)
        return lo - pad, hi + pad
    xmin, xmax = limits('x_range', xs)
    ymin, ymax = limits('y_range', ys)
    if ys2:
        if not plot.get('y2_label') or not plot.get('y2_unit'):
            raise ValueError('Secondary SVG axis requires its own quantity and unit')
        y2min, y2max = limits('y2_range', ys2)
    left, right, top = 105, width - (110 if ys2 else 35), 65
    # Reserve enough vertical space for every visible label in each channel.
    # Only label positions move; the line remains at its scientific energy.
    channels = {}
    for index, (item, kind, points, _) in enumerate(prepared):
        if kind != 'levels':
            continue
        labels = item.get('point_labels', [])
        mask = item.get('label_mask', [True] * len(points))
        for point_index, (x, y) in enumerate(points):
            if (x is not None and y is not None and xmin <= x <= xmax and ymin <= y <= ymax
                    and point_index < len(labels) and labels[point_index] and mask[point_index]):
                channels.setdefault(x, []).append((y, index, point_index))
    label_count = max((len(items) for items in channels.values()), default=0)
    height = max(height, top + 100 + 23 * len(series) + 16 + max(0, label_count - 1) * 13)
    bottom = height - 100 - 23 * len(series)
    if bottom <= top + 100:
        raise ValueError('Too many series for readable SVG canvas')
    def sx(value):
        fraction = (value - xmin) / (xmax - xmin)
        return right - fraction * (right - left) if plot.get('reverse_x') else left + fraction * (right - left)
    def sy(value, axis='y'):
        lo, hi = (y2min, y2max) if axis == 'y2' else (ymin, ymax)
        return bottom - (value - lo) / (hi - lo) * (bottom - top)
    label_positions = {}
    for items in channels.values():
        items.sort(key=lambda item: (-item[0], item[1], item[2]))
        positions = []
        for y, _, _ in items:
            positions.append(max(top + 12, sy(y) + 4, positions[-1] + 13 if positions else top + 12))
        if positions[-1] > bottom - 4:
            positions[-1] = bottom - 4
            for i in range(len(positions) - 2, -1, -1):
                positions[i] = min(positions[i], positions[i + 1] - 13)
        label_positions.update({(index, point_index): position
            for (_, index, point_index), position in zip(items, positions)})
    def coord(value):
        return f'{value:.4f}'
    def element(tag, attributes=None, text=None, parent=None):
        child = ET.SubElement(root if parent is None else parent, tag, {k: str(v) for k, v in (attributes or {}).items()})
        child.text = None if text is None else str(text)
        if child.text is not None and any(not (ch in '\t\n\r' or '\u0020' <= ch <= '\ud7ff'
                or '\ue000' <= ch <= '\ufffd' or '\U00010000' <= ch <= '\U0010ffff') for ch in child.text):
            raise ValueError('SVG text contains invalid XML characters')
        return child
    root = ET.Element('svg', {'xmlns': NS, 'width': str(width), 'height': str(height),
                              'viewBox': f'0 0 {width} {height}', 'role': 'img'})
    element('title', text=plot.get('title', 'Scientific plot'))
    element('rect', {'width': width, 'height': height, 'fill': 'white'})
    element('text', {'x': width / 2, 'y': 30, 'text-anchor': 'middle', 'font-size': 20,
                     'font-family': 'sans-serif'}, plot.get('title', 'Scientific plot'))
    def text(x, y, value, **attrs):
        return element('text', {'x': coord(x), 'y': coord(y), 'font-family': 'sans-serif',
                               'font-size': 13, **attrs}, value)
    def line(x1, y1, x2, y2, **attrs):
        return element('line', {'x1': coord(x1), 'y1': coord(y1), 'x2': coord(x2), 'y2': coord(y2), **attrs})
    for value, tick_label in plot.get('x_ticks', [(value, f'{value:.5g}') for value in _ticks(xmin, xmax)]):
        x = sx(value)
        line(x, top, x, bottom, stroke='#e4e4e4')
        line(x, bottom, x, bottom + 6, stroke='black')
        text(x, bottom + 23, tick_label, **{'text-anchor': 'middle'})
    for value in _ticks(ymin, ymax):
        y = sy(value)
        line(left, y, right, y, stroke='#e4e4e4')
        line(left - 6, y, left, y, stroke='black')
        text(left - 12, y + 4, f'{value:.5g}', **{'text-anchor': 'end'})
    line(left, bottom, right, bottom, stroke='black')
    line(left, top, left, bottom, stroke='black')
    if ys2:
        line(right, top, right, bottom, stroke='black')
        for value in _ticks(y2min, y2max):
            y = sy(value, 'y2')
            line(right, y, right + 6, y, stroke=COLORS[1])
            text(right + 10, y + 4, f'{value:.5g}', fill=COLORS[1])
    def label(axis):
        return str(plot.get(axis + '_label', axis)) + ' [' + str(plot.get(axis + '_unit', 'unspecified')) + ']'
    text((left + right) / 2, bottom + 53, label('x'), **{'text-anchor': 'middle', 'font-size': 15})
    text(24, (top + bottom) / 2, label('y'), transform=f'rotate(-90 24 {(top + bottom) / 2})',
         **{'text-anchor': 'middle', 'font-size': 15})
    if ys2:
        x = width - 20
        text(x, (top + bottom) / 2, label('y2'), transform=f'rotate(-90 {x} {(top + bottom) / 2})',
             **{'text-anchor': 'middle', 'font-size': 15, 'fill': COLORS[1]})
    definitions = element('defs')
    clip = element('clipPath', {'id': 'plot-area'}, parent=definitions)
    element('rect', {'x': left, 'y': top, 'width': right - left, 'height': bottom - top}, parent=clip)
    for index, (item, kind, points, color) in enumerate(prepared):
        axis = item.get('axis', 'y')
        group = element('g', {'clip-path': 'url(#plot-area)'})
        if kind == 'line':
            commands, pen = [], False
            for x, y in points:
                if x is None or y is None:
                    pen = False
                    continue
                commands.append(('L' if pen else 'M') + coord(sx(x)) + ',' + coord(sy(y, axis)))
                pen = True
            element('path', {'d': ' '.join(commands), 'fill': 'none', 'stroke': color, 'stroke-width': 2}, parent=group)
        else:
            half = _finite(item.get('half_width', (xmax - xmin) / max(len(points) * 4, 40)))
            if half <= 0:
                raise ValueError('SVG bar/level half width must be positive')
            labels = item.get('point_labels', [])
            for point_index, (x, y) in enumerate(points):
                if x is None or y is None:
                    continue
                if kind == 'stick':
                    element('line', {'x1': coord(sx(x)), 'x2': coord(sx(x)), 'y1': coord(sy(0, axis)),
                                     'y2': coord(sy(y, axis)), 'stroke': color, 'stroke-width': 2}, parent=group)
                elif kind == 'bar':
                    a, b = sorted([sx(x - half), sx(x + half)])
                    element('rect', {'x': coord(a), 'y': coord(min(sy(0, axis), sy(y, axis))), 'width': coord(b - a),
                                     'height': coord(abs(sy(y, axis) - sy(0, axis))), 'fill': color}, parent=group)
                else:
                    element('line', {'x1': coord(sx(x - half)), 'x2': coord(sx(x + half)),
                                     'y1': coord(sy(y, axis)), 'y2': coord(sy(y, axis)), 'stroke': color, 'stroke-width': 2,
                                     'data-role': 'energy-level'}, parent=group)
                if point_index < len(labels) and labels[point_index]:
                    if kind == 'levels':
                        label_y = label_positions.get((index, point_index))
                        if label_y is None:
                            continue
                        line_x = max(sx(x - half), sx(x + half))
                        label_x = line_x + 10
                        if abs(label_y - (sy(y) + 4)) > .5:
                            element('line', {'x1': coord(line_x), 'y1': coord(sy(y)),
                                'x2': coord(label_x - 2), 'y2': coord(label_y - 4),
                                'stroke': color, 'stroke-width': .8, 'data-role': 'label-leader'}, parent=group)
                    else:
                        label_x, label_y = sx(x) + 5, sy(y, axis) - 5
                    element('text', {'x': coord(label_x), 'y': coord(label_y),
                                     'font-size': 12, 'font-family': 'sans-serif',
                                     'data-role': 'level-label' if kind == 'levels' else 'point-label'}, labels[point_index], parent=group)
        legend_y = bottom + 80 + index * 23
        line(left, legend_y - 4, left + 28, legend_y - 4, stroke=color, **{'stroke-width': 3})
        text(left + 38, legend_y, item.get('label', f'Series {index + 1}'))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode')
