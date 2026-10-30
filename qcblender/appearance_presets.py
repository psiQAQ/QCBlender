"""Original small Principled appearance presets; no scientific or color values."""
from types import MappingProxyType

PRESETS = MappingProxyType({
    'SOFT': MappingProxyType({'Roughness': .6, 'Metallic': 0., 'Specular IOR Level': .3,
                             'Coat Weight': 0., 'Coat Roughness': .3}),
    'GLOSS': MappingProxyType({'Roughness': .18, 'Metallic': 0., 'Specular IOR Level': .5,
                              'Coat Weight': .35, 'Coat Roughness': .12}),
    'ILLUSTRATION': MappingProxyType({'Roughness': 1., 'Metallic': 0., 'Specular IOR Level': 0.,
                                     'Coat Weight': 0., 'Coat Roughness': .5}),
})


def get_preset(identifier):
    try:
        return PRESETS[identifier]
    except KeyError:
        raise ValueError('Unknown appearance preset: ' + str(identifier)) from None


def layout_rectangles(centers, sizes, gap=8., max_shift=1000., bounds=None):
    """One deterministic placement pass in camera pixels; source anchors unchanged.

    Search nearby positions in square rings. Fail explicitly if the configured
    displacement budget cannot fit a label; callers preflight before mutation.
    """
    import numpy as np
    centers, sizes = np.asarray(centers, dtype=float), np.asarray(sizes, dtype=float)
    if (centers.ndim != 2 or centers.shape[1:] != (2,) or sizes.shape != centers.shape
            or not np.isfinite(centers).all() or not np.isfinite(sizes).all() or np.any(sizes <= 0)
            or not np.isfinite([gap, max_shift]).all() or gap < 0 or max_shift < 0):
        raise ValueError('Label rectangles and displacement budget must be finite and valid')
    result, placed = [], []
    if bounds is not None:
        bounds = np.asarray(bounds, dtype=float)
        if bounds.shape != (2,) or not np.isfinite(bounds).all() or np.any(bounds <= 0):
            raise ValueError('Label frame bounds must have two positive finite dimensions')
    step = max(8., gap)
    for origin, size in zip(centers, sizes):
        def available(point):
            if bounds is not None and (np.any(point - size / 2 < 0) or np.any(point + size / 2 > bounds)):
                return False
            return all(np.any(np.abs(point - other) >= (size + other_size) / 2 + gap)
                       for other, other_size in placed)
        candidate = None
        for ring in range(int(max_shift / step) + 1):
            offsets = [(0, 0)] if ring == 0 else [
                (x, y) for x in range(-ring, ring + 1) for y in range(-ring, ring + 1)
                if abs(x) == ring or abs(y) == ring]
            offsets.sort(key=lambda p: (p[0] ** 2 + p[1] ** 2, p[1], p[0]))
            for offset in offsets:
                point = origin + np.asarray(offset) * step
                if np.linalg.norm(point - origin) <= max_shift and available(point):
                    candidate = point
                    break
            if candidate is not None:
                break
        if candidate is None:
            raise ValueError('Label layout exceeds maximum displacement; increase it or reduce label size')
        result.append(candidate)
        placed.append((candidate, size))
    return np.asarray(result)
