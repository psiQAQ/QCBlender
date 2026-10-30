"""Read Gaussian's printed harmonic Raman activities, without cclib guesses."""
import hashlib
from pathlib import Path
import re

import numpy as np


NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[DEde][+-]?\d+)?'
FIELDS = {'Raman Activ': 'activity', 'Depolar (P)': 'depolarization_p', 'Depolar (U)': 'depolarization_u'}


def parse_raman(lines, start_line=1):
    """Parse one harmonic frequency analysis; absent fields remain None.

    A repeated analysis (mode numbering restarts) is rejected rather than
    associated with an arbitrary geometry. Printed mode numbers are retained.
    """
    records, current, seen_fields = [], [], set()
    unit_declared = any('activities (A**4/AMU)' in line for line in lines)
    for index, line in enumerate(lines):
        if re.match(r'\s*Frequencies\s+--', line):
            tokens = line.split('--', 1)[1].split()
            if not tokens or any(not re.fullmatch(NUMBER, t) for t in tokens):
                raise ValueError('Malformed Gaussian frequency row')
            numbers = None
            for previous in reversed(lines[max(0, index - 3):index]):
                if re.fullmatch(r'\s*\d+(?:\s+\d+)*\s*', previous):
                    numbers = [int(t) for t in previous.split()]
                    break
            if numbers is None or len(numbers) != len(tokens):
                raise ValueError('Gaussian printed mode identities unavailable')
            if (len(set(numbers)) != len(numbers) or any(n <= 0 for n in numbers)
                    or any(n in {r['source_number'] for r in records} for n in numbers)):
                raise ValueError('Repeated/invalid Gaussian frequency analysis; select an unambiguous job')
            current = []
            seen_fields = set()
            for number, token in zip(numbers, tokens):
                record = {'id': f'mode:{number}', 'source_number': number,
                          'frequency_cm1': float(token.replace('D', 'E').replace('d', 'e')),
                          'activity': None, 'depolarization_p': None, 'depolarization_u': None,
                          'evidence': [{'line': start_line + index, 'text': line.rstrip()}]}
                if not np.isfinite(record['frequency_cm1']):
                    raise ValueError('Non-finite Gaussian frequency')
                current.append(record)
                records.append(record)
        for label, field in FIELDS.items():
            if not line.strip().startswith(label) or '--' not in line:
                continue
            if not current:
                raise ValueError('Gaussian Raman row precedes mode frequencies')
            if field in seen_fields:
                raise ValueError('Repeated Gaussian Raman field requires explicit response selection')
            seen_fields.add(field)
            tokens = line.split('--', 1)[1].split()
            if len(tokens) != len(current):
                raise ValueError('Gaussian Raman row and printed mode counts disagree')
            for record, token in zip(current, tokens):
                if re.fullmatch(NUMBER, token):
                    value = float(token.replace('D', 'E').replace('d', 'e'))
                    if not np.isfinite(value) or value < 0 or (field != 'activity' and value > 1):
                        raise ValueError('Invalid Gaussian Raman activity/depolarization')
                    record[field] = value
                elif set(token) != {'*'}:
                    raise ValueError('Unrecognized Gaussian Raman numeric token')
                record['evidence'].append({'line': start_line + index, 'text': line.rstrip()})
    for record in records:
        record['missing_reasons'] = {field: 'Not printed or overflowed in Gaussian output'
                                     for field in FIELDS.values() if record[field] is None}
    if any(r['activity'] is not None for r in records) and not unit_declared:
        raise ValueError('Gaussian Raman activity unit declaration is missing')
    return records


def attach_gaussian_raman(data, path, job_index=None):
    """Attach the selected job's printed Raman values after frequency identity checks.

    Returns the same Dataset. Source mismatch, duplicate analyses or differing
    modes fail before mutation. No zero-filled arrays are produced.
    """
    from .gaussian_log import split_jobs
    path = Path(path)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    expected = data.metadata.get('source', {}).get('sha256')
    if not expected or digest != expected:
        raise ValueError('Gaussian Raman source checksum disagrees with Dataset')
    lines = raw.decode('utf-8', errors='replace').splitlines()
    jobs = split_jobs(lines)
    selection = data.metadata.get('selected_job', 0) if job_index is None else job_index
    if type(selection) is not int or not 0 <= selection < len(jobs):
        raise ValueError('Gaussian Raman job index is outside available jobs')
    if selection != data.metadata.get('selected_job', 0):
        raise ValueError('Gaussian Raman job differs from the selected Dataset job')
    start, stop = jobs[selection]
    records = parse_raman(lines[start:stop], start + 1)
    if not records or not any(r['activity'] is not None for r in records):
        return data
    frequencies = np.asarray(data.arrays.get('mode_frequencies', []))
    if frequencies.shape != (len(records),) or not np.allclose(
            frequencies, [r['frequency_cm1'] for r in records], rtol=0, atol=5e-5):
        raise ValueError('Gaussian Raman frequencies disagree with Dataset modes')
    modes = data.metadata['modes']
    response_lines = [(start + offset + 1, line) for offset, line in enumerate(lines[start:stop])
                      if re.search(r'Isotropic polarizability for W=\s*(' + NUMBER + ')', line)]
    static = bool(response_lines) and all(float(re.search(r'W=\s*(' + NUMBER + ')', line)[1].replace('D', 'E')) == 0
                                          for _, line in response_lines)
    modes.update(raman_records=records, raman_activity_unit='angstrom^4/amu',
                 raman_depolarization_unit='dimensionless',
                 raman_response='static polarizability (printed W=0)' if static else 'unknown or frequency-dependent',
                 raman_response_evidence=[{'line': line_number, 'text': line} for line_number, line in response_lines],
                 raman_source={'filename': path.name, 'sha256': digest, 'job_index': selection,
                               'line_start': start + 1, 'line_end': stop})
    modes['source_numbers'] = [r['source_number'] for r in records]
    for field, key in [('activity', 'mode_raman_activities'), ('depolarization_p', 'mode_raman_depolarization_p'),
                       ('depolarization_u', 'mode_raman_depolarization_u')]:
        if all(r[field] is not None for r in records):
            data.arrays[key] = np.asarray([r[field] for r in records], dtype=float)
        else:
            data.arrays.pop(key, None)
    return data


def raman_result_set(data):
    """Adapt original printed values to the shared table schema, preserving nulls."""
    from .result_tables import make_result_set
    modes = data.metadata['modes']
    records = modes['raman_records']
    rows = []
    for record in records:
        row = {key: record[key] for key in ('id', 'source_number', 'frequency_cm1', 'activity',
                                           'depolarization_p', 'depolarization_u', 'missing_reasons')}
        rows.append(row)
    return make_result_set(id='gaussian-raman', kind='raman_modes', title='Gaussian harmonic Raman modes',
        method='Gaussian printed harmonic Raman activities', source=modes['raman_source'],
        reference={'job_id': modes.get('job_id'), 'identity': 'same ordered modes and source checksum'},
        columns=[{'key': k, 'label': label, 'unit': unit} for k, label, unit in [
            ('source_number', 'Source mode', 'dimensionless'), ('frequency_cm1', 'Frequency', 'cm^-1'),
            ('activity', 'Raman activity', 'angstrom^4/amu'), ('depolarization_p', 'Depolarization P', 'dimensionless'),
            ('depolarization_u', 'Depolarization U', 'dimensionless')]], rows=rows,
        parameters={'response': modes.get('raman_response', 'unknown')},
        evidence={'records': [{'id': r['id'], 'lines': r['evidence']} for r in records],
                  'response': modes.get('raman_response_evidence', [])})
