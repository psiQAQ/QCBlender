"""Projection-preserving camera fit for a reserved image region."""
import numpy as np


def fit_camera_points(points, camera_type, frame, *, margin=.05, right_fraction=0., clip_start=.01):
    points, frame = np.asarray(points, float), np.asarray(frame, float)
    if (points.ndim != 2 or points.shape[1] != 3 or not len(points) or not np.isfinite(points).all()
            or frame.shape != (4, 3) or not np.isfinite(frame).all()
            or not 0 <= margin < .45 or not 0 <= right_fraction < .6
            or 1 - right_fraction <= 2 * margin or clip_start <= 0):
        raise ValueError('Invalid camera bounds or reserved image region')
    if camera_type not in ('ORTHO', 'PERSP'):
        raise ValueError('Camera layout requires a perspective or orthographic camera')
    edges = frame[:, :2] / -frame[:, 2, None] if camera_type == 'PERSP' else frame[:, :2]
    low, high = edges.min(axis=0), edges.max(axis=0)
    extent = high - low
    if np.any(extent <= 0):
        raise ValueError('Camera frame has no usable extent')
    low, high = low + margin * extent, high - np.asarray([margin + right_fraction, margin]) * extent
    middle = (low + high) / 2
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    scale = 1.
    if camera_type == 'ORTHO':
        scale = max(float(np.max(np.ptp(points[:, :2], axis=0) / (high - low))), 1e-4) * 1.02
        offset = np.asarray([*(center[:2] - middle * scale), max(0., float(points[:, 2].max() + clip_start * 2))])
    else:
        delta, dz = points[:, :2] - center[:2], points[:, 2] - center[2]
        required = np.maximum((delta + high * dz[:, None]) / (high - middle),
                              (-delta - low * dz[:, None]) / (middle - low))
        distance = max(float(required.max()), float(dz.max() + clip_start * 2)) * 1.02
        offset = np.asarray([*(center[:2] - middle * distance), center[2] + distance])
    depth = -(points - offset)[:, 2]
    return dict(offset=offset.tolist(), scale=scale, clip_start=min(clip_start, float(depth.min()) * .5),
                clip_end=max(float(depth.max()) * 1.05, 1.), region=[margin, margin, 1 - margin - right_fraction, 1 - margin])
