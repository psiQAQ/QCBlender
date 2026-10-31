"""ORCA printed results and native HESS data, without Blender or a QM executable.

Qualified fixtures: OUT 4.0.1.2/5.0.0/6.0.1/6.1.0, paired HESS 4.0.1.2/6.1.0;
separate legacy HESS 3.0.2 Raman layout. Other HESS versions remain unverified.
Printed properties retain their own units/line evidence.
"""
from pathlib import Path
import re

import numpy as np

from .data import BOHR_ANGSTROM, Dataset
from .readers import infer_bonds, source_record

NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][+-]?\d+)?'
PARSER = 'qcblender.orca_results 0.2'
VERIFIED_OUT = {'4.0.1.2', '5.0.0', '6.0.1', '6.1.0'}
VERIFIED_HESS_PAIRS = {'4.0.1.2', '6.1.0'}
RAMAN_DOCUMENTATION = {
    '5.0.0': {'url': 'https://www.kofo.mpg.de/970316/orca_manual_5_0_4.pdf',
              'manual_version': '5.0.4', 'section': '8.9, Raman spectra, printed page 299'},
    '6.0.1': {'url': 'https://www.faccts.de/docs/orca/6.0/manual/contents/typical/properties.html#raman-spectra',
              'manual_version': '6.0', 'section': '6.12.3.4 Raman Spectra'},
}


def _number(value):
    result = float(value.replace('D', 'E').replace('d', 'e'))
    if not np.isfinite(result):
        raise ValueError('Non-finite ORCA value')
    return result


def _lines(path):
    path = Path(path)
    if path.stat().st_size > 512 * 1024**2:
        raise MemoryError('Source exceeds the current 512 MiB import limit')
    return path.read_text(encoding='utf-8', errors='replace').splitlines()


def _spans(lines):
    """Split concatenated runs and printed $new_job boundaries, not optimizations."""
    starts, seen_version = [0], False
    for i, line in enumerate(lines):
        version = re.search(r'Program Version\s+\d', line)
        new_job = re.match(r'\s*JOB NUMBER\s+([2-9]\d*|1\d+)\s*$', line)
        if (version and seen_version) or (new_job and i > starts[-1]):
            starts.append(i)
        if version:
            seen_version = True
    return list(zip(starts, starts[1:] + [len(lines)]))


def _jobs(lines):
    jobs, version_context = [], None
    for index, (start, end) in enumerate(_spans(lines)):
        section = lines[start:end]
        version = next((m[1] for line in section
                        if (m := re.search(r'Program Version\s+([\d.]+)', line))), None)
        version_context = version or version_context
        failed = any(re.search(r'ORCA finished by error termination|ORCA TERMINATED ABNORMALLY|SCF NOT CONVERGED', s, re.I)
                     for s in section)
        status = 'failed' if failed else ('normal' if any('ORCA TERMINATED NORMALLY' in s for s in section) else 'incomplete')
        energies = []
        for offset, line in enumerate(section):
            match = re.search(r'FINAL SINGLE POINT ENERGY\s+(' + NUMBER + ')', line)
            if match:
                energies.append({'id': f'job{index + 1}:energy{len(energies)}',
                                 'job_id': f'job{index + 1}', 'kind': 'electronic_total',
                                 'method': 'ORCA final single point', 'role': 'target',
                                 'value_hartree': _number(match[1]), 'raw_value_text': match[1],
                                 'raw_unit': 'hartree', 'raw_label': 'FINAL SINGLE POINT ENERGY',
                                 'raw_line': line, 'line_start': start + offset + 1,
                                 'line_end': start + offset + 1, 'calculation_status': status,
                                 'association_status': 'selected_job_only', 'geometry_ref': None})
        selection = {'record_id': energies[-1]['id'] if energies and status == 'normal' else None,
                     'status': 'available' if energies and status == 'normal' else 'unavailable',
                     'reason': 'Last printed final energy in selected normally terminated job' if status == 'normal'
                     else 'Partial records retained; selected job did not terminate normally'}
        jobs.append({'id': f'job{index + 1}', 'line_start': start + 1, 'line_end': end,
                     'status': status, 'version': version_context, 'energies': energies,
                     'energy_selection': selection,
                     'explicit_geometry': any(s.strip() == 'CARTESIAN COORDINATES (ANGSTROEM)' for s in section)})
    return jobs


def inspect_out(path):
    """Inspect job boundaries/status without inheriting geometry across jobs."""
    path = Path(path)
    lines = _lines(path)
    if not any('O   R   C   A' in s or re.search(r'Program Version\s+\d', s) for s in lines):
        raise ValueError('Not a recognized ORCA output')
    source, jobs = source_record(path, 'orca-out', PARSER), _jobs(lines)
    for job in jobs:
        for energy in job['energies']:
            energy['source'] = source
    return {'source': source, 'jobs': jobs}


def _element(symbol):
    import periodictable
    try:
        return periodictable.elements.symbol(symbol.capitalize()).number
    except ValueError as exc:
        raise ValueError('Unsupported ORCA atom symbol: ' + symbol) from exc


def _geometry(lines):
    geometries = []
    for index, line in enumerate(lines):
        if line.strip() != 'CARTESIAN COORDINATES (ANGSTROEM)':
            continue
        atoms, coords = [], []
        for row in lines[index + 2:]:
            match = re.fullmatch(r'\s*([A-Za-z]{1,2})\s+(' + NUMBER + r')\s+(' + NUMBER + r')\s+(' + NUMBER + r')\s*', row)
            if not match:
                if atoms:
                    break
                if not row.strip() or row.strip().startswith('-'):
                    continue
                break
            atoms.append(_element(match[1]))
            coords.append([_number(v) for v in match.groups()[1:]])
        if not atoms:
            raise ValueError('ORCA Cartesian geometry is missing or malformed')
        geometries.append((index, np.asarray(atoms, dtype=np.int32), np.asarray(coords)))
    if not geometries:
        raise ValueError('Selected ORCA job has no explicit geometry; no cross-job inheritance')
    return geometries


def _matrix(lines, rows, columns):
    """Read ORCA's column-block matrix; every element must be present once."""
    if rows <= 0 or columns <= 0 or rows * columns > 32_000_000:
        raise ValueError('ORCA matrix dimensions exceed import budget')
    matrix, present, cols = np.zeros((rows, columns)), np.zeros((rows, columns), dtype=bool), None
    for line in lines:
        tokens = line.split()
        if not tokens or line.lstrip().startswith('#'):
            continue
        if all(t.isdigit() for t in tokens):
            cols = [int(t) for t in tokens]
            if len(set(cols)) != len(cols) or any(c >= columns for c in cols):
                raise ValueError('Invalid ORCA matrix column indices')
            continue
        if cols is None:
            continue  # printed explanatory header
        if len(tokens) == len(cols) and all(re.fullmatch(r'\d+-[A-Za-z0-9\'"+\-]+', t) for t in tokens):
            continue  # symmetry labels printed beneath a column heading
        if len(tokens) != len(cols) + 1 or not tokens[0].isdigit():
            break
        row = int(tokens[0])
        if row >= rows or present[row, cols].any():
            raise ValueError('Duplicate/out-of-range ORCA matrix row')
        matrix[row, cols] = [_number(v) for v in tokens[1:]]
        present[row, cols] = True
        if present.all():
            return matrix
    raise ValueError('Incomplete ORCA column-block matrix')


def _set_modes(data, frequencies, matrix, source_numbers, convention, evidence):
    n = len(data.arrays['atomic_numbers'])
    frequencies = np.asarray(frequencies, dtype=float)
    if matrix.shape != (3 * n, len(frequencies)):
        raise ValueError('ORCA modes do not match geometry/frequencies')
    native = matrix.T.reshape((-1, n, 3))
    # Keep every native record, including projected translations/rotations.
    data.arrays['orca_native_frequencies'] = frequencies
    data.arrays['orca_native_modes'] = native
    data.arrays['orca_native_mode_numbers'] = np.asarray(source_numbers, dtype=np.int32)
    lengths = np.linalg.norm(native, axis=2).max(axis=1)
    active = (lengths > 0) & (frequencies != 0)
    if np.any((frequencies != 0) & (lengths == 0)):
        raise ValueError('Nonzero ORCA frequency has no displacement')
    data.arrays['mode_frequencies'] = frequencies[active]
    data.arrays['mode_displacements'] = native[active]
    data.arrays['mode_display_displacements'] = native[active] / lengths[active, None, None]
    data.arrays['mode_source_numbers'] = np.asarray(source_numbers, dtype=np.int32)[active]
    data.metadata['modes'] = {'frequency_unit': 'cm^-1', 'source_convention': convention,
                              'source_number_base': 0, 'source_numbers': np.asarray(source_numbers)[active].tolist(),
                              'display_normalization': 'maximum atom displacement = 1',
                              'mass_weighting_applied_by_reader': False, 'evidence': evidence}


def _out_spectra(data, lines, start_line):
    """Retain eps, Int and T**2 separately; never relabel old T**2 as km/mol."""
    spectra = []
    for i, line in enumerate(lines):
        kind = 'ir' if line.strip() == 'IR SPECTRUM' else 'raman' if line.strip() == 'RAMAN SPECTRUM' else None
        if kind is None:
            continue
        header, rows = [], []
        for j in range(i + 1, len(lines)):
            row = lines[j]
            match = re.match(r'\s*(\d+):\s*(.*)', row)
            if match:
                values = [_number(v) for v in re.findall(NUMBER, match[2])]
                rows.append({'source_number': int(match[1]), 'values': values,
                             'line_start': start_line + j, 'raw_line': row})
            elif rows:
                break
            else:
                header.append(row)
                if j > i + 10:
                    break
        joined = '\n'.join(header)
        modern = kind == 'ir' and 'eps' in joined and 'Int' in joined
        if kind == 'ir':
            keys = ['frequency', 'eps', 'intensity', 'transition_squared', 'tx', 'ty', 'tz'] if modern else ['frequency', 'transition_squared', 'tx', 'ty', 'tz']
            units = ['cm^-1', 'L/(mol*cm)' if 'L/(mol*cm)' in joined else 'unknown',
                     'km/mol' if 'km/mol' in joined else 'unknown',
                     'a.u.' if 'a.u.' in joined else 'unknown', 'unknown', 'unknown', 'unknown'] if modern else ['cm^-1'] + ['unknown'] * 4
        else:
            keys, units = ['frequency', 'activity', 'depolarization'], ['cm^-1', 'unknown', 'dimensionless']
        unit_evidence = None
        if kind == 'raman' and data.metadata['program_version'] in RAMAN_DOCUMENTATION:
            # Only the documented ordinary Activity/Depolarization layout qualifies.
            if re.search(r'Mode\s+freq\s*\(cm\*\*-1\)\s+Activity\s+Depolarization', joined):
                units[1] = 'angstrom^4/amu'
                unit_evidence = dict(RAMAN_DOCUMENTATION[data.metadata['program_version']],
                                     field='Raman scattering Activity', unit='angstrom^4/amu',
                                     declaration='official manual definition, not printed unit', accessed='2026-10-31')
        if any(len(r['values']) != len(keys) for r in rows):
            raise ValueError('ORCA spectrum columns do not match printed header')
        if len({r['source_number'] for r in rows}) != len(rows):
            raise ValueError('Duplicate ORCA spectrum mode')
        for row in rows:
            row.update(zip(keys, row.pop('values')))
        table = {'kind': kind, 'columns': [{'key': k, 'unit': u} for k, u in zip(keys, units)],
                 'rows': rows, 'header': joined, 'line_start': start_line + i,
                 'source': data.metadata['source'],
                 'unit_note': 'unknown means the printed source does not declare this unit'}
        if unit_evidence:
            table['unit_evidence'] = unit_evidence
        if kind == 'raman':
            table['response'] = data.metadata.get('raman_response', 'unknown')
        spectra.append(table)
    data.metadata['orca_spectra'] = spectra
    _spectrum_arrays(data, spectra)


def _spectrum_arrays(data, spectra):
    if 'modes' not in data.metadata:
        return
    ids = data.metadata['modes']['source_numbers']
    for kind, column, key, unit_key in [('ir', 'intensity', 'mode_ir_intensities', 'ir_unit'),
                                         ('raman', 'activity', 'mode_raman_activities', 'raman_activity_unit'),
                                         ('raman', 'depolarization', 'mode_raman_depolarization', 'raman_depolarization_unit')]:
        tables = [t for t in spectra if t['kind'] == kind and column in {c['key'] for c in t['columns']}]
        if len(tables) != 1:
            continue
        table = tables[0]
        lookup = {r['source_number']: r for r in table['rows']}
        if not all(number in lookup for number in ids):
            data.metadata['diagnostics'].append(f'{kind}: incomplete {column}; raw table retained without zero filling')
            continue
        frequency = data.arrays['mode_frequencies']
        if any(abs(lookup[number]['frequency'] - f) > .011 for number, f in zip(ids, frequency)):
            raise ValueError('ORCA spectrum mode frequencies disagree with normal modes')
        data.arrays[key] = np.asarray([lookup[number][column] for number in ids])
        data.metadata['modes'][unit_key] = next(c['unit'] for c in table['columns'] if c['key'] == column)
        if kind == 'raman' and column == 'activity':
            data.metadata['modes']['raman_unit_evidence'] = table.get('unit_evidence')
            data.metadata['modes']['raman_response'] = table.get('response', 'unknown')
            data.metadata['modes']['raman_records'] = [dict(lookup[number], id=f'orca:mode{number}',
                frequency_cm1=lookup[number]['frequency'], missing_reasons={}) for number in ids]


def read_out(path, job_index=0):
    """Read explicit final geometry and properties within one selected ORCA job."""
    path, lines = Path(path), _lines(path)
    preview = inspect_out(path)
    jobs, spans = preview['jobs'], _spans(lines)
    if type(job_index) is not int or not 0 <= job_index < len(spans):
        raise ValueError(f'Choose an ORCA job from 1 to {len(spans)}')
    start, end = spans[job_index]
    lines, selected = lines[start:end], jobs[job_index]
    geometries = _geometry(lines)
    geometry_line, atoms, positions = geometries[-1]
    metadata = {'source': preview['source'], 'coordinate_unit': 'angstrom',
                'source_coordinate_unit': 'angstrom', 'title': f'{path.name} / Job {job_index + 1}',
                'jobs': jobs, 'selected_job': job_index, 'program': 'ORCA', 'program_version': selected['version'],
                'calculation_status': selected['status'], 'geometry_source': 'last explicit Cartesian geometry in selected job',
                'geometry_line_start': start + geometry_line + 1,
                'energies': [dict(e) for e in selected['energies']], 'energy_selection': selected['energy_selection'],
                'fields': [], 'charges': [], 'diagnostics': [], 'thermochemistry': []}
    if selected['version'] not in VERIFIED_OUT:
        metadata['diagnostics'].append('ORCA OUT version is unverified; qualified versions: ' + ', '.join(sorted(VERIFIED_OUT)))
    data = Dataset(metadata, {'atomic_numbers': atoms, 'positions': positions})
    input_lines = [m[1].strip() for line in lines if (m := re.match(r'\s*\|\s*\d+>\s*(.*)', line))]
    metadata['method'] = ' '.join(s[1:].strip() for s in input_lines if s.startswith('!')) or None
    input_text = '\n'.join(input_lines)
    elprop = re.search(r'%elprop\b(.*?)\bend\b', input_text, re.I | re.S)
    if (elprop and re.search(r'\bpolar\s+1\b', elprop[1], re.I)
            and not re.search(r'\b(?:freq|frequency|omega|wavelength)\b', elprop[1], re.I)
            and re.search(r'\bnumfreq\b', metadata['method'] or '', re.I)):
        metadata['raman_response'] = 'static polarizability, numerical geometric derivatives'
        metadata['raman_response_evidence'] = {'input': input_lines,
            'url': 'https://www.faccts.de/docs/orca/5.0/tutorials/spec/IR.html#predicting-raman-spectra',
            'definition': 'NumFreq with %elprop Polar 1 and no dynamic-frequency request'}
    for label, key in [('Total Charge', 'charge'), ('Multiplicity', 'multiplicity')]:
        matches = [m for line in lines if (m := re.match(r'\s*' + label + r'\s+\w+\s+\.\.\.\.\s+([+-]?\d+)', line))]
        metadata[key] = int(matches[-1][1]) if matches else None
    # Properties preceding the final geometry belong to an earlier optimization step.
    property_lines = lines[geometry_line:]
    property_start = start + geometry_line + 1
    for i, line in enumerate(property_lines):
        if line.strip() == 'CARTESIAN COORDINATES (A.U.)':
            mass_records = []
            for row in property_lines[i + 1:]:
                t = row.split()
                if len(t) == 8 and t[0].isdigit():
                    mass_records.append((int(t[0]), _element(t[1]), _number(t[4])))
                elif mass_records:
                    break
            if mass_records:
                if (len(mass_records) != len(atoms) or [r[0] for r in mass_records] != list(range(len(atoms)))
                        or [r[1] for r in mass_records] != atoms.tolist() or any(r[2] <= 0 for r in mass_records)):
                    raise ValueError('ORCA atomic masses disagree with geometry atom order')
                data.arrays['atomic_masses'] = np.asarray([r[2] for r in mass_records])
                metadata['atomic_mass_unit'] = 'u'
    _properties(data, property_lines, property_start)
    _out_spectra(data, property_lines, property_start)
    for record in metadata['energies'] + metadata['charges'] + metadata['thermochemistry']:
        record['source'] = metadata['source']
    if 'dipole' in metadata:
        metadata['dipole']['source'] = metadata['source']
    if 'modes' in metadata:
        metadata['modes']['evidence']['source'] = metadata['source']
    data.validate()
    infer_bonds(data)
    return data


def _properties(data, lines, start):
    metadata, n = data.metadata, len(data.arrays['atomic_numbers'])
    frequencies, matrix_start = [], None
    for i, line in enumerate(lines):
        scaling = re.search(r'Scaling factor for frequencies\s*=\s*(' + NUMBER + r')', line)
        if scaling:
            metadata['source_frequency_scale'] = _number(scaling[1])
            metadata['source_frequency_scaling_already_applied'] = 'already applied' in line
        if line.strip() == 'VIBRATIONAL FREQUENCIES':
            frequencies = []
            for following in lines[i + 1:]:
                match = re.match(r'\s*(\d+):\s*(' + NUMBER + r')\s+cm\*\*-1', following)
                if match:
                    frequencies.append((int(match[1]), _number(match[2])))
                elif frequencies:
                    break
        if line.strip() == 'NORMAL MODES':
            matrix_start = i
        if line.strip() in ('MULLIKEN ATOMIC CHARGES', 'LOEWDIN ATOMIC CHARGES',
                            'MULLIKEN ATOMIC CHARGES AND SPIN POPULATIONS', 'LOEWDIN ATOMIC CHARGES AND SPIN POPULATIONS'):
            rows = []
            for row in lines[i + 2:]:
                match = re.match(r'\s*(\d+)\s+([A-Za-z]+)\s*:\s*(' + NUMBER + ')', row)
                if match:
                    rows.append((int(match[1]), _element(match[2]), _number(match[3])))
                elif rows:
                    break
            if len(rows) != n or [r[0] for r in rows] != list(range(n)) or [r[1] for r in rows] != data.arrays['atomic_numbers'].tolist():
                raise ValueError('ORCA atomic charge table does not match geometry atom order')
            method = line.strip().split()[0].lower()
            key = 'charge_' + method
            data.arrays[key] = np.asarray([r[2] for r in rows])
            metadata['charges'] = [p for p in metadata['charges'] if p['method'] != method]
            metadata['charges'].append({'method': method, 'array': key, 'unit': 'e', 'line_start': start + i})
        dipole = re.search(r'Total Dipole Moment\s*:\s*(' + NUMBER + r')\s+(' + NUMBER + r')\s+(' + NUMBER + ')', line)
        if dipole:
            data.arrays['dipole'] = np.asarray([_number(v) for v in dipole.groups()])
            unit = 'e*bohr' if any('Magnitude (a.u.)' in s for s in lines[i + 1:i + 5]) else 'unknown'
            metadata['dipole'] = {'array': 'dipole', 'unit': unit, 'origin': 'source coordinate origin', 'line_start': start + i}
        condition = re.search(r'THERMOCHEMISTRY AT\s+(' + NUMBER + ')K', line)
        if condition:
            metadata['thermochemistry'].append({'temperature_kelvin': _number(condition[1]), 'line_start': start + i,
                                               'convention': 'ORCA printed thermochemistry; no recalculation'})
        pressure = re.match(r'\s*Pressure\s+\.\.\.\s+(' + NUMBER + r')\s+atm', line)
        if pressure and metadata['thermochemistry']:
            metadata['thermochemistry'][-1]['pressure_atm'] = _number(pressure[1])
        for label, kind in [('Zero point energy', 'zpe_correction'), ('Total thermal energy', 'internal_energy'),
                             ('Total Enthalpy', 'enthalpy'), ('Final Gibbs free energy', 'gibbs_energy'),
                             ('Final Gibbs free enthalpy', 'gibbs_energy')]:
            match = re.match(r'\s*' + label + r'\s+(?:\.\.\.\s+)?(' + NUMBER + r')\s+Eh\b', line, re.I)
            if match:
                metadata['energies'].append({'id': f'thermo:{start+i}', 'kind': kind, 'value_hartree': _number(match[1]),
                                            'method': metadata.get('method') or 'ORCA printed thermochemistry',
                                            'role': 'thermochemistry', 'raw_unit': 'hartree', 'raw_line': line,
                                            'raw_label': label, 'line_start': start + i,
                                            'calculation_status': metadata['calculation_status']})
    if frequencies:
        if matrix_start is None:
            metadata['diagnostics'].append('Vibrational frequencies present but normal coordinates missing; animation unavailable')
            metadata['orca_frequency_records'] = [{'source_number': k, 'frequency_cm1': v} for k, v in frequencies]
        else:
            ids, values = zip(*frequencies)
            if list(ids) != list(range(3 * n)):
                raise ValueError('ORCA normal mode source indices are incomplete or out of order')
            matrix = _matrix(lines[matrix_start + 1:], 3 * n, len(frequencies))
            convention = 'ORCA native Cartesian normal coordinates; source already applies 1/sqrt(atom mass); no further mass weighting'
            _set_modes(data, values, matrix, ids, convention, {'line_start': start + matrix_start})


def _sections(lines):
    result, key, comments = {}, None, []
    for i, line in enumerate(lines):
        if line.lstrip().startswith('#'):
            comments.append(line.lstrip('# ').strip())
        elif line.strip().startswith('$'):
            key = line.strip().lower()
            if key in result:
                raise ValueError('Duplicate ORCA HESS section: ' + key)
            result[key] = {'line_start': i + 1, 'lines': [], 'header': '\n'.join(comments)}
            comments = []
        elif key is not None and line.strip() and not line.lstrip().startswith('#'):
            result[key]['lines'].append(line)
            comments = []
    return result


def read_hess(path, out_path=None, job_index=0):
    """Read native HESS matrices, preserving zero/imaginary modes and atom masses.

    An explicit paired OUT is accepted only after ordered atom/coordinate and
    mode-frequency comparison. No automatic sibling lookup or mass weighting.
    """
    if type(job_index) is not int or job_index < 0:
        raise ValueError('ORCA job_index must be a nonnegative integer')
    path, sections = Path(path), _sections(_lines(path))
    if '$orca_hessian_file' not in sections:
        raise ValueError('Not an ORCA Hessian file')
    for name in ('$atoms', '$vibrational_frequencies', '$normal_modes', '$hessian'):
        if name not in sections:
            raise ValueError('Required ORCA HESS section missing: ' + name)
    atom_lines = sections['$atoms']['lines']
    n = int(atom_lines[0])
    if n <= 0 or len(atom_lines) != n + 1:
        raise ValueError('ORCA HESS atom count disagrees with records')
    atoms, masses, positions = [], [], []
    for line in atom_lines[1:]:
        tokens = line.split()
        if len(tokens) != 5:
            raise ValueError('Malformed ORCA HESS atom record')
        atoms.append(_element(tokens[0]))
        masses.append(_number(tokens[1]))
        positions.append([_number(v) * BOHR_ANGSTROM for v in tokens[2:]])
    if any(m <= 0 for m in masses):
        raise ValueError('ORCA HESS atomic masses must be positive')
    freq_lines = sections['$vibrational_frequencies']['lines']
    count = int(freq_lines[0])
    if count != 3 * n or len(freq_lines) != count + 1:
        raise ValueError('ORCA HESS frequency count disagrees with atoms')
    ids, frequencies = [], []
    for line in freq_lines[1:]:
        tokens = line.split()
        if len(tokens) != 2:
            raise ValueError('Malformed ORCA HESS frequency record')
        ids.append(int(tokens[0])); frequencies.append(_number(tokens[1]))
    if ids != list(range(count)):
        raise ValueError('ORCA HESS mode numbers must be complete and ordered')
    modes = sections['$normal_modes']['lines']
    if list(map(int, modes[0].split())) != [count, count]:
        raise ValueError('ORCA HESS mode matrix dimensions disagree')
    native = _matrix(modes[1:], count, count)
    hessian = sections['$hessian']['lines']
    if hessian[0].split() != [str(count)]:
        raise ValueError('ORCA Hessian dimensions disagree with atoms')
    hessian = _matrix(hessian[1:], count, count)
    arrays = {'atomic_numbers': np.asarray(atoms, dtype=np.int32), 'positions': np.asarray(positions),
              'atomic_masses': np.asarray(masses), 'orca_hessian': hessian}
    metadata = {'source': source_record(path, 'orca-hess', PARSER), 'coordinate_unit': 'angstrom',
                'source_coordinate_unit': 'bohr', 'title': path.name, 'fields': [], 'charges': [], 'energies': [],
                'calculation_status': 'unknown', 'diagnostics': [],
                'geometry_source': 'native HESS $atoms', 'geometry_line_start': sections['$atoms']['line_start'],
                'hessian': {'array': 'orca_hessian', 'unit': 'hartree/bohr^2', 'atomic_mass_unit': 'u',
                            'normalization': 'native source matrix; no diagonalization or reweighting'},
                'program': 'ORCA', 'program_version': None}
    data = Dataset(metadata, arrays)
    convention = 'ORCA native HESS normal coordinates; preserved without further mass weighting'
    _set_modes(data, frequencies, native, ids, convention, {'section': '$normal_modes', 'line_start': sections['$normal_modes']['line_start'], 'source': metadata['source']})
    spectra = []
    for section, kind in [('$ir_spectrum', 'ir'), ('$raman_spectrum', 'raman')]:
        if section not in sections:
            continue
        rows = sections[section]['lines']
        if int(rows[0]) != count or len(rows) != count + 1:
            raise ValueError('ORCA HESS spectrum count disagrees with modes')
        keys = ['frequency', 'transition_squared', 'tx', 'ty', 'tz'] if kind == 'ir' else ['frequency', 'activity', 'depolarization']
        modern_ir = kind == 'ir' and bool(re.search(r'\bwavenumber\s+eps\s+Int\s+TX\s+TY\s+TZ\b', sections[section]['header']))
        if modern_ir:
            keys = ['frequency', 'eps', 'intensity', 'tx', 'ty', 'tz']
        records = []
        for number, row in enumerate(rows[1:]):
            values = [_number(v) for v in row.split()]
            if len(values) != len(keys):
                raise ValueError('Unverified ORCA HESS spectrum layout: ' + kind)
            if abs(values[0] - frequencies[number]) > .011:
                raise ValueError('ORCA HESS spectrum frequency disagrees with mode')
            records.append(dict(zip(keys, values), source_number=number, raw_line=row))
        spectra.append({'kind': kind, 'columns': [{'key': k, 'unit': 'cm^-1' if k == 'frequency' else 'dimensionless' if k == 'depolarization' else 'unknown'} for k in keys],
                        'rows': records, 'section': section, 'line_start': sections[section]['line_start'],
                        'header': sections[section]['header'],
                        'source': metadata['source'],
                        'unit_note': 'HESS supplies no explicit intensity/activity units; paired OUT required for modern IR units'})
    metadata['orca_spectra'] = spectra
    _spectrum_arrays(data, spectra)
    if out_path is not None:
        paired = read_out(out_path, job_index)
        if not np.array_equal(paired.arrays['atomic_numbers'], arrays['atomic_numbers']):
            raise ValueError('ORCA OUT/HESS ordered atoms or geometry do not match')
        # ORCA can recenter the Hessian geometry; retain both original origins.
        shifts = paired.arrays['positions'] - arrays['positions']
        translation = shifts.mean(axis=0)
        if not np.allclose(shifts, translation, atol=2e-5, rtol=0):
            raise ValueError('ORCA OUT/HESS ordered atoms or geometry do not match')
        if 'atomic_masses' not in paired.arrays or not np.allclose(paired.arrays['atomic_masses'], arrays['atomic_masses'], atol=1e-5, rtol=0):
            raise ValueError('ORCA OUT/HESS atomic masses do not match')
        if 'orca_native_frequencies' not in paired.arrays or not np.allclose(paired.arrays['orca_native_frequencies'], frequencies, atol=.011, rtol=0):
            raise ValueError('ORCA OUT/HESS frequencies do not match')
        if not np.allclose(paired.arrays['orca_native_modes'], arrays['orca_native_modes'], atol=1e-5, rtol=0):
            raise ValueError('ORCA OUT/HESS normal coordinates do not match')
        metadata.update({key: value for key, value in paired.metadata.items()
                         if key not in ('source', 'source_coordinate_unit', 'title', 'modes', 'orca_spectra', 'diagnostics', 'geometry_source', 'geometry_line_start')})
        metadata['paired_output'] = paired.metadata['source']
        metadata['paired_geometry_translation_angstrom'] = translation.tolist()
        for table in spectra:
            if table['kind'] != 'ir' or 'intensity' not in {c['key'] for c in table['columns']}:
                continue
            references = [t for t in paired.metadata['orca_spectra'] if t['kind'] == 'ir']
            lookup = {r['source_number']: r for r in references[0]['rows']} if len(references) == 1 else {}
            if not all(number in lookup for number in metadata['modes']['source_numbers']):
                metadata['diagnostics'].append('HESS IR units remain unknown: paired OUT IR table is incomplete')
                continue
            for row in table['rows']:
                reference = lookup.get(row['source_number'])
                if reference is None:
                    continue  # OUT omits the projected translation/rotation modes.
                for key, tolerance in [('eps', 5.1e-7), ('intensity', .0051), ('tx', 1.1e-6), ('ty', 1.1e-6), ('tz', 1.1e-6)]:
                    if key not in reference or abs(row[key] - reference[key]) > tolerance:
                        raise ValueError('ORCA OUT/HESS IR values do not match: ' + key)
            units = {c['key']: c['unit'] for c in references[0]['columns']}
            for column in table['columns']:
                column['unit'] = units.get(column['key'], 'unknown')
            table['unit_evidence'] = {'source': paired.metadata['source'], 'section': 'IR SPECTRUM',
                                      'declaration': 'paired OUT printed units after mode and value comparison'}
            table['unit_note'] = 'Native HESS precision retained; units from the verified matching OUT table'
        _spectrum_arrays(data, spectra)
        for key, array in paired.arrays.items():
            if key.startswith('charge_') or key == 'dipole':
                arrays[key] = array
        metadata['diagnostics'].extend(paired.metadata['diagnostics'])
    elif job_index != 0:
        raise ValueError('HESS has one native dataset; job_index requires an explicit OUT')
    if metadata['program_version'] not in VERIFIED_HESS_PAIRS:
        metadata['diagnostics'].append('HESS version is unverified without a qualified paired OUT; qualified pairs: ' + ', '.join(sorted(VERIFIED_HESS_PAIRS)))
    data.validate()
    infer_bonds(data)
    return data
