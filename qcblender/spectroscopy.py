"""IR and non-resonant Stokes Raman spectra; no Blender or plotting dependency."""
import math

import numpy as np


DEFAULTS = {'frequency_scale': 1.0, 'line_shape': 'gaussian', 'fwhm_cm1': 16.0,
            'laser_nm': 532.0, 'temperature_kelvin': 298.15, 'points': 2001}
# Exact SI h*c/k_B, with the factor 100 for inverse centimetres.
HC_OVER_K_CM = 6.62607015e-34 * 299792458 * 100 / 1.380649e-23
RAMAN_MODEL = 'non-resonant Stokes: S*(nu0-nu)^4/[nu*(1-exp(-hc*nu/kT))]; common constant omitted'
RAMAN_REFERENCE = 'https://orca-manual.mpi-muelheim.mpg.de/contents/spectroscopyproperties/vibrations.html#raman-spectra'


def unit_area_kernel(offset, fwhm, line_shape='gaussian'):
    """Return an infinite-domain unit-area kernel; FWHM and offsets share units."""
    width = float(fwhm)
    if not math.isfinite(width) or width <= 0:
        raise ValueError('FWHM must be finite and positive')
    offset = np.asarray(offset, dtype=float)
    if not np.isfinite(offset).all():
        raise ValueError('Kernel offsets must be finite')
    if line_shape == 'gaussian':
        return math.sqrt(4 * math.log(2) / math.pi) / width * np.exp(-4 * math.log(2) * (offset / width)**2)
    if line_shape == 'lorentzian':
        return (width / 2 / math.pi) / (offset**2 + (width / 2)**2)
    raise ValueError('Line shape must be gaussian or lorentzian')


def stokes_weight(frequency_cm1, activity, laser_nm=532.0, temperature_kelvin=298.15):
    """Relative Stokes strength, using unscaled frequency and activity in Å^4/amu.

    This is not an absolute scattering cross section. The common prefactor is
    omitted, and the result retains the formula's Å^4/amu * cm^-3 units.
    """
    frequency, activity, laser, temperature = map(float, (frequency_cm1, activity, laser_nm, temperature_kelvin))
    if not all(math.isfinite(v) for v in (frequency, activity, laser, temperature)):
        raise ValueError('Stokes parameters must be finite')
    if laser <= 0 or temperature <= 0 or activity < 0:
        raise ValueError('Laser wavelength and temperature must be positive; activity nonnegative')
    if frequency <= 0 or frequency >= 1e7 / laser:
        raise ValueError('Stokes conversion requires 0 < mode wavenumber < laser wavenumber')
    thermal = -math.expm1(-HC_OVER_K_CM * frequency / temperature)
    return activity * (1e7 / laser - frequency)**4 / (frequency * thermal)


def spectrum(data, kind, parameters=None):
    """Build JSON-ready raw peaks and a sampled spectrum, without normalization.

    Missing/zero/non-Stokes peaks stay in ``peaks`` with reasons. Signed IR
    imaginary peaks contribute on the negative axis and carry a flag; Raman
    imaginary modes do not undergo Stokes conversion. Sampling does not renormalize
    kernel tails. ``x_min_cm1`` and ``x_max_cm1`` override the default domain.
    """
    kind = str(kind).lower()
    if kind not in ('ir', 'raman'):
        raise ValueError('Spectrum kind must be ir or raman')
    supplied = dict(parameters or {})
    unknown = supplied.keys() - (DEFAULTS.keys() | {'x_min_cm1', 'x_max_cm1'})
    if unknown:
        raise ValueError('Unknown spectrum parameters: ' + ', '.join(sorted(unknown)))
    config = {**DEFAULTS, **supplied}
    for key in ('frequency_scale', 'fwhm_cm1', 'laser_nm', 'temperature_kelvin'):
        config[key] = float(config[key])
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(key + ' must be finite and positive')
    if type(config['points']) is not int or not 2 <= config['points'] <= 100000:
        raise ValueError('Spectrum points must be an integer from 2 to 100000')
    unit_area_kernel([0], config['fwhm_cm1'], config['line_shape'])
    modes = data.metadata.get('modes', {})
    if modes.get('frequency_unit') != 'cm^-1':
        raise ValueError('Spectrum requires explicit cm^-1 frequencies')
    frequencies = np.asarray(data.arrays['mode_frequencies'], dtype=float)
    if frequencies.ndim != 1 or not len(frequencies) or not np.isfinite(frequencies).all():
        raise ValueError('Spectrum requires a nonempty finite mode frequency vector')
    source_numbers = modes.get('source_numbers', data.arrays.get('mode_source_numbers',
                                list(range(1, len(frequencies) + 1))))
    if len(source_numbers) != len(frequencies) or len(set(map(int, source_numbers))) != len(frequencies):
        raise ValueError('Mode source identities must be unique and match frequencies')
    if kind == 'ir':
        source_unit = modes.get('ir_unit')
        if not source_unit or source_unit in ('unknown', 'unspecified'):
            raise ValueError('IR intensity unit is unavailable')
        raw = data.arrays.get('mode_ir_intensities')
        if raw is not None and np.asarray(raw).shape != frequencies.shape:
            raise ValueError('IR intensity and mode frequency shapes disagree')
        records = [{'source_number': int(source_numbers[i]), 'activity': None if raw is None else float(raw[i])}
                   for i in range(len(frequencies))]
        strength_unit = source_unit
    else:
        source_unit = modes.get('raman_activity_unit')
        if source_unit != 'angstrom^4/amu':
            raise ValueError('Raman conversion requires explicit angstrom^4/amu activity')
        if not str(modes.get('raman_response', 'unknown')).lower().startswith('static'):
            raise ValueError('Non-resonant Stokes conversion requires documented static polarizability response')
        records = modes.get('raman_records')
        if records is None:
            raw = data.arrays.get('mode_raman_activities')
            if raw is not None and np.asarray(raw).shape != frequencies.shape:
                raise ValueError('Raman activity and mode frequency shapes disagree')
            records = [{'source_number': int(source_numbers[i]), 'activity': None if raw is None else float(raw[i])}
                       for i in range(len(frequencies))]
        if len(records) != len(frequencies):
            raise ValueError('Raman activity and mode frequency counts disagree')
        strength_unit = 'angstrom^4/amu * cm^-3 (relative Stokes weight; common prefactor omitted)'
    peaks = []
    for index, (frequency, record) in enumerate(zip(frequencies, records)):
        activity = record.get('activity')
        reason = None
        if activity is None:
            reason = record.get('missing_reasons', {}).get('activity', 'Source intensity/activity unavailable')
        elif not math.isfinite(float(activity)) or float(activity) < 0:
            raise ValueError('Source intensity/activity must be finite and nonnegative')
        elif frequency == 0:
            reason = 'Zero-frequency mode: excluded from spectral broadening'
        elif kind == 'raman' and frequency < 0:
            reason = 'Imaginary mode: non-resonant Stokes conversion is inapplicable'
        elif kind == 'raman' and frequency >= 1e7 / config['laser_nm']:
            reason = 'Mode wavenumber is at or above incident laser wavenumber'
        strength = None if reason else (float(activity) if kind == 'ir' else stokes_weight(
            frequency, activity, config['laser_nm'], config['temperature_kelvin']))
        peaks.append({'id': f'{kind}:mode:{record.get("source_number", index + 1)}',
                      'mode_index': index, 'source_number': record.get('source_number', index + 1),
                      'frequency_cm1': float(frequency), 'display_frequency_cm1': float(frequency * config['frequency_scale']),
                      'imaginary': bool(frequency < 0),
                      'source_value': activity, 'source_unit': source_unit, 'strength': strength,
                      'excluded_reason': reason,
                      'depolarization_p': record.get('depolarization_p'),
                      'depolarization_u': record.get('depolarization_u'),
                      'depolarization': record.get('depolarization')})
    eligible = [p for p in peaks if p['strength'] is not None]
    if not eligible:
        raise ValueError('No eligible peaks for the requested spectrum')
    centers = [p['display_frequency_cm1'] for p in eligible]
    margin = 10 * config['fwhm_cm1']
    default_lower = min(centers) - margin
    if min(centers) >= 0:
        default_lower = max(0, default_lower)
    lower = float(config.get('x_min_cm1', default_lower))
    upper = float(config.get('x_max_cm1', max(centers) + margin))
    if not math.isfinite(lower) or not math.isfinite(upper) or lower >= upper:
        raise ValueError('Spectrum domain requires finite x_min_cm1 < x_max_cm1')
    config.update(x_min_cm1=lower, x_max_cm1=upper)
    x = np.linspace(lower, upper, config['points'])
    y = np.zeros_like(x)
    for peak in eligible:
        y += peak['strength'] * unit_area_kernel(x - peak['display_frequency_cm1'], config['fwhm_cm1'], config['line_shape'])
    if not np.isfinite(y).all():
        raise ValueError('Spectrum overflow; choose finite physically meaningful parameters')
    return {'kind': kind, 'x': x.tolist(), 'y': y.tolist(), 'peaks': peaks,
            'x_unit': 'cm^-1', 'strength_unit': strength_unit, 'y_unit': strength_unit + ' / (cm^-1)',
            'parameters': config, 'model': RAMAN_MODEL if kind == 'raman' else
                'IR integrated intensity; unit-area kernel; negative frequencies mark imaginary modes',
            'model_reference': RAMAN_REFERENCE if kind == 'raman' else None,
            'diagnostics': {'included_peaks': len(eligible), 'excluded_peaks': len(peaks) - len(eligible),
                            'normalization': 'none; finite-domain tails are not renormalized'}}


def spectrum_result_set(data, result):
    """Original modes plus display/model values for the common table browser."""
    from .result_tables import make_result_set
    rows = []
    for peak in result['peaks']:
        row = {key: peak[key] for key in ('id', 'source_number', 'frequency_cm1',
               'display_frequency_cm1', 'imaginary', 'source_value', 'strength')}
        row['missing_reasons'] = {}
        for key in ('source_value', 'strength'):
            if row[key] is None:
                row['missing_reasons'][key] = peak['excluded_reason'] or 'Source value unavailable'
        rows.append(row)
    return make_result_set(id=result['kind'] + '-spectrum', kind='spectrum_modes',
        title=result['kind'].upper() + ' spectrum modes', method=result['model'],
        source=data.metadata['source'], reference={'job_id': data.metadata['modes'].get('job_id'),
            'identity': 'ordered source modes; display scaling does not change Raman weights'},
        columns=[{'key': k, 'label': label, 'unit': unit} for k, label, unit in [
            ('source_number', 'Source mode', 'dimensionless'), ('frequency_cm1', 'Source frequency', 'cm^-1'),
            ('display_frequency_cm1', 'Display frequency', 'cm^-1'),
            ('imaginary', 'Imaginary mode', 'dimensionless'),
            ('source_value', 'Original intensity/activity', result['peaks'][0]['source_unit']),
            ('strength', 'Integrated model weight', result['strength_unit'])]], rows=rows,
        parameters=result['parameters'], diagnostics=result['diagnostics'])
