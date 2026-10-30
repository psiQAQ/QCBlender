"""Display-only rigid comparison and discrete-frame plans, independent of bpy."""
from copy import deepcopy
import math

import numpy as np


def rigid_fit(reference, moving, reference_numbers, moving_numbers, atom_pairs=None):
    """Fit ``moving @ rotation_rows + translation`` without reflections.

    Explicit atom pairs are zero-based (reference, moving), may select a subset,
    and must be unique and element-compatible. With no mapping the full source
    element order must agree. RMSD is the unweighted mapped-atom RMSD in Å.
    Collinear/single-center fits are valid for display, but their rotation is
    not unique and must not authorize orbital/vector/scientific association.
    """
    target, source = np.asarray(reference, dtype=float), np.asarray(moving, dtype=float)
    target_z, source_z = np.asarray(reference_numbers), np.asarray(moving_numbers)
    if (target.shape != (len(target_z), 3) or source.shape != (len(source_z), 3)
            or not len(target_z) or not len(source_z)
            or not np.isfinite(target).all() or not np.isfinite(source).all()):
        raise ValueError('Rigid fit requires finite atom coordinates with matching identities')
    if atom_pairs is None:
        if not np.array_equal(target_z, source_z):
            raise ValueError('Same-order comparison requires identical element order; provide explicit atom pairs')
        pairs = [(i, i) for i in range(len(target_z))]
    else:
        pairs = list(atom_pairs)
        if (not pairs or any(not isinstance(p, (list, tuple)) or len(p) != 2
                or any(type(i) is not int for i in p) for p in pairs)):
            raise ValueError('Atom correspondence requires explicit zero-based integer pairs')
        if (len({p[0] for p in pairs}) != len(pairs) or len({p[1] for p in pairs}) != len(pairs)
                or any(a < 0 or a >= len(target_z) or b < 0 or b >= len(source_z) for a, b in pairs)):
            raise ValueError('Mapped atoms must be unique and within both geometries')
        if any(target_z[a] != source_z[b] for a, b in pairs):
            raise ValueError('Mapped atoms must have the same element identity')
    target_fit = target[[a for a, _ in pairs]]
    source_fit = source[[b for _, b in pairs]]
    target_center, source_center = target_fit.mean(axis=0), source_fit.mean(axis=0)
    a, b = source_fit - source_center, target_fit - target_center
    u, _, vt = np.linalg.svd(a.T @ b)
    correction = np.diag([1., 1., -1. if np.linalg.det(u @ vt) < 0 else 1.])
    rotation = u @ correction @ vt
    translation = target_center - source_center @ rotation
    errors = np.linalg.norm(source_fit @ rotation + translation - target_fit, axis=1)
    rank = min(int(np.linalg.matrix_rank(a)), int(np.linalg.matrix_rank(b)))
    return {'rotation_rows': rotation.tolist(), 'translation_angstrom': translation.tolist(),
            'atom_pairs_0based': [list(p) for p in pairs], 'mapped_atom_count': len(pairs),
            'rmsd_angstrom': float(np.sqrt(np.mean(errors**2))), 'max_error_angstrom': float(errors.max()),
            'rotation_determinant': float(np.linalg.det(rotation)), 'rotation_unique': rank >= 2,
            'coordinate_unit': 'angstrom', 'weighting': 'uniform mapped atoms',
            'transform_convention': 'moving @ rotation_rows + translation_angstrom',
            'purpose': 'display_only; no scientific property association'}


def display_path_dataset(data, kind):
    """Keep original path identities, strip all unrelated static properties.

    This Dataset remains a path, explicitly marked display_only. It is not a
    newly calculated or independently qualified static scientific reference.
    """
    from .data import Dataset
    from .readers import infer_bonds
    from .geometry import scientific_geometry
    first, _ = scientific_geometry(data, kind, 1)
    metadata = {key: deepcopy(data.metadata[key]) for key in
                ('source', 'selected_job', 'method', 'basis_name', 'coordinate_unit') if key in data.metadata}
    metadata.update(title=data.metadata.get('title', 'Path') + ' | display keyframes',
                    calculation_status='display_only', display_only=True,
                    fields=[], charges=[], energies=[], diagnostics=[
                        'Geometry-only display copies; source frame identity retained; no transferred static properties'])
    arrays = {'atomic_numbers': data.arrays['atomic_numbers'].copy(), 'positions': np.array(first, copy=True)}
    if kind == 'trajectory':
        metadata['trajectory'] = deepcopy(data.metadata['trajectory'])
        key = metadata['trajectory']['array']
        arrays[key] = data.arrays[key].copy()
    elif kind == 'optimization':
        metadata['optimization'] = deepcopy(data.metadata['optimization'])
        key = metadata['optimization']['array']
        arrays[key] = data.arrays[key].copy()
    elif kind == 'irc':
        metadata['analysis'] = deepcopy(data.metadata['analysis'])
        for key in ('irc_positions', 'irc_energies'):
            arrays[key] = data.arrays[key].copy()
    else:
        raise ValueError('Display keyframes require an XYZ, IRC or optimization path')
    result = Dataset(metadata, arrays)
    infer_bonds(result)
    result.validate()
    return result


def keyframe_plan(data, kind, frames, *, align=False, reference_frame=None, spacing_angstrom=None):
    """Return source positions, frame identities and display transforms only."""
    from .geometry import scientific_geometry
    frames = list(frames)
    if not frames or len(set(frames)) != len(frames) or any(type(i) is not int or i < 1 for i in frames):
        raise ValueError('Keyframe numbers must be explicit unique positive source indexes')
    reference_frame = frames[0] if reference_frame is None else reference_frame
    reference, _ = scientific_geometry(data, kind, reference_frame)
    selected = [(frame, *scientific_geometry(data, kind, frame)) for frame in frames]
    if spacing_angstrom is None:
        spacing_angstrom = max(float(np.ptp(positions, axis=0).max()) for _, positions, _ in selected) + 4
    spacing = float(spacing_angstrom)
    if not math.isfinite(spacing) or spacing < 0:
        raise ValueError('Keyframe spacing must be finite and nonnegative')
    result = []
    for index, (frame, positions, identity) in enumerate(selected):
        fit = rigid_fit(reference, positions, data.arrays['atomic_numbers'], data.arrays['atomic_numbers']) if align else None
        result.append({'frame': frame, 'geometry': deepcopy(identity), 'source_positions_angstrom': positions.tolist(),
                       'fit': fit, 'layout_offset_angstrom': [index * spacing, 0., 0.], 'display_only': True})
    return result


def vibration_cycle(frame_count=48, fps=24, start_frame=1):
    if type(frame_count) is not int or not 4 <= frame_count <= 10000:
        raise ValueError('A vibration cycle requires 4 to 10000 frames')
    if type(fps) is not int or not 1 <= fps <= 240 or type(start_frame) is not int or start_frame < 1:
        raise ValueError('Vibration frame rate/start must be positive integer display settings')
    return {'frame_start': start_frame, 'frame_end': start_frame + frame_count - 1, 'frame_count': frame_count,
            'fps': fps, 'cycles_per_second': fps / frame_count,
            'phases_radian': [math.tau * i / frame_count for i in range(frame_count)],
            'phase_offset_radian': -math.tau * start_frame / frame_count,
            'time_convention': 'visualization cycle; no physical vibrational time inferred', 'duplicate_endpoint': False}


def next_raw_frame(current, count, loop=False):
    if type(current) is not int or type(count) is not int or not 1 <= current <= count:
        raise ValueError('Current XYZ frame is outside the source trajectory')
    if current < count:
        return current + 1, False
    return (1, False) if loop else (current, True)


def mode_identity(data, index):
    frequencies = data.arrays['mode_frequencies']
    if type(index) is not int or not 0 <= index < len(frequencies):
        raise ValueError('Internal mode index is outside available modes')
    numbers = data.metadata['modes'].get('source_numbers', data.arrays.get('mode_source_numbers'))
    if numbers is not None and len(numbers) != len(frequencies):
        raise ValueError('Source mode identities do not match the mode count')
    return {'mode_index': index, 'source_number': int(numbers[index]) if numbers is not None else index + 1,
            'source_number_base': data.metadata['modes'].get('source_number_base', 1),
            'frequency_cm1': float(frequencies[index]), 'imaginary': bool(frequencies[index] < 0)}
