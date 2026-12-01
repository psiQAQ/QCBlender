"""Display-only scalar range rules shared by materials and physical legends."""
import math


def validate_range(minimum, center, maximum, mode='FREE'):
    values = tuple(float(value) if value is not None else math.nan for value in (minimum, center, maximum))
    if not all(map(math.isfinite, values)) or minimum >= maximum:
        raise ValueError('Color minimum and maximum must be finite and increasing')
    if mode == 'FREE':
        if not minimum < center < maximum:
            raise ValueError('Free color range requires minimum < center < maximum')
    elif mode == 'ZERO':
        if center != 0:
            raise ValueError('Zero-anchored color range requires center = 0')
    else:
        raise ValueError('Unknown color range mode: ' + str(mode))
    return values


def color_fraction(values, minimum, center, maximum, mode='FREE'):
    """Existing two-segment mapping; zero can lie outside a one-sided range.

    A wholly positive range uses only [.5, 1]; a wholly negative one uses [0,.5].
    Values outside the actual interval clip to its endpoint colors.
    """
    import numpy as np

    minimum, center, maximum = validate_range(minimum, center, maximum, mode)
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError('Color mapping values must be finite')
    values = np.clip(values, minimum, maximum)
    lower = np.zeros_like(values) if minimum == center else .5 * (values - minimum) / (center - minimum)
    upper = np.full_like(values, .5) if maximum == center else .5 + .5 * (values - center) / (maximum - center)
    return np.clip(np.where(values < center, lower, upper), 0, 1)


def legend_samples(minimum, center, maximum, mode='FREE', count=65):
    import numpy as np

    validate_range(minimum, center, maximum, mode)
    if type(count) is not int or count < 2:
        raise ValueError('Legend needs at least two samples')
    values = np.linspace(minimum, maximum, count)
    return values, color_fraction(values, minimum, center, maximum, mode)


def center_tick(minimum, center, maximum, mode='FREE'):
    validate_range(minimum, center, maximum, mode)
    return (center - minimum) / (maximum - minimum) if minimum < center < maximum else None
