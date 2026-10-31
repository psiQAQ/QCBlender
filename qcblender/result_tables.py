"""Common, source-preserving scientific tables for browsing and export."""
from copy import deepcopy
import math

import numpy as np


def make_result_set(*, id, kind, title, method, columns, rows, source,
                    reference=None, evidence=None, parameters=None, diagnostics=None):
    result = dict(id=id, kind=kind, title=title, method=method,
                  columns=deepcopy(columns), rows=deepcopy(rows), source=deepcopy(source),
                  reference=deepcopy(reference or {}), evidence=deepcopy(evidence or []),
                  parameters=deepcopy(parameters or {}), diagnostics=deepcopy(diagnostics or []))
    for row in result['rows']:
        for column in result['columns']:
            if row.get(column['key']) is None:
                row.setdefault('missing_reasons', {}).setdefault(column['key'], 'Unavailable in source record')
    validate_result_set(result)
    return result


def validate_result_set(table, atom_count=None):
    for key in ('id', 'kind', 'title', 'method'):
        if not isinstance(table.get(key), str) or not table[key].strip():
            raise ValueError('Result table requires a nonempty ' + key)
    if not isinstance(table.get('source'), dict):
        raise ValueError('Result table requires source identity')
    columns = table.get('columns')
    if not isinstance(columns, list) or not columns:
        raise ValueError('Result table requires columns')
    keys = []
    for column in columns:
        if not isinstance(column, dict) or any(not isinstance(column.get(k), str) for k in ('key', 'label', 'unit')):
            raise ValueError('Result columns require key, label and explicit unit strings')
        if not column['key'] or column['key'] in keys:
            raise ValueError('Result column keys must be nonempty and unique')
        keys.append(column['key'])
    rows = table.get('rows')
    if not isinstance(rows, list):
        raise ValueError('Result rows must be a list')
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id'] or row['id'] in seen:
            raise ValueError('Result row identities must be nonempty and unique')
        seen.add(row['id'])
        for key in keys:
            if key not in row:
                raise ValueError('Result row is missing column ' + key)
            value = row[key]
            if value is not None and not isinstance(value, (str, int, float, bool)):
                raise ValueError('Result cells must be scalar JSON values')
            if isinstance(value, (int, float)) and not math.isfinite(value):
                raise ValueError('Non-finite result cell; use None and a missing reason')
        target = row.get('target', {})
        if not isinstance(target, dict):
            raise ValueError('Result target must be a mapping')
        if 'atoms' in target:
            atoms = target['atoms']
            if (not isinstance(atoms, list) or len(set(atoms)) != len(atoms)
                    or any(type(i) is not int or i < 0 or atom_count is not None and i >= atom_count for i in atoms)):
                raise ValueError('Result target atoms must be unique valid zero-based indexes')
        if 'position_angstrom' in target:
            position = target['position_angstrom']
            if (not isinstance(position, (list, tuple)) or len(position) != 3
                    or any(not isinstance(x, (float, int)) or not math.isfinite(x) for x in position)):
                raise ValueError('Result position must contain three finite angstrom coordinates')
        if 'frame' in target and (type(target['frame']) is not int or target['frame'] < 1):
            raise ValueError('Result frame numbers are one-based')
        if 'orbital' in target:
            orbital = target['orbital']
            if (not isinstance(orbital, dict) or orbital.get('spin') not in ('alpha', 'beta', 'restricted')
                    or type(orbital.get('source_number')) is not int or orbital['source_number'] < 1):
                raise ValueError('Result orbital requires a spin and one-based source number')


def validate_result_sets(data):
    tables = data.metadata.get('result_sets', [])
    if not isinstance(tables, list):
        raise ValueError('result_sets must be a list')
    identities = set()
    for table in tables:
        validate_result_set(table, len(data.arrays['atomic_numbers']))
        if table['id'] in identities:
            raise ValueError('Result table identity is duplicated')
        identities.add(table['id'])


def select_rows(table, *, text='', column='', minimum=None, maximum=None,
                sort_by='', descending=False):
    """Return all matching source indexes; paging is a presentation concern."""
    keys = {column['key'] for column in table['columns']}
    if column and column not in keys or sort_by and sort_by not in keys:
        raise ValueError('Unknown result column')
    if any(v is not None and (not isinstance(v, (int, float)) or not math.isfinite(v)) for v in (minimum, maximum)):
        raise ValueError('Result limits must be finite')
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ValueError('Result minimum exceeds maximum')
    if (minimum is not None or maximum is not None) and not column:
        raise ValueError('Choose a numeric column before filtering a range')
    indexes, missing = [], []
    query = text.casefold().strip()
    for index, row in enumerate(table['rows']):
        if query and not any(query in str(row.get(k, '')).casefold() for k in keys):
            continue
        value = row.get(column)
        if minimum is not None or maximum is not None:
            if not isinstance(value, (float, int)) or isinstance(value, bool):
                continue
            if minimum is not None and value < minimum or maximum is not None and value > maximum:
                continue
        if sort_by and row.get(sort_by) is None:
            missing.append(index)
        else:
            indexes.append(index)
    if sort_by:
        def key(index):
            value = table['rows'][index][sort_by]
            return (0, value) if isinstance(value, (int, float)) else (1, str(value).casefold())
        indexes.sort(key=key, reverse=descending)
    return indexes + missing


def format_cell(value, precision=6):
    if value is None:
        return '—'
    return format(value, f'.{max(1, min(int(precision), 15))}g') if isinstance(value, float) else str(value)


def _columns(*items):
    return [dict(key=key, label=label, unit=unit) for key, label, unit in items]


def result_sets(data):
    """Adapt legacy records without rewriting their scientific representation."""
    meta, arrays = data.metadata, data.arrays
    result = list(meta.get('result_sets', []))
    ids = {table['id'] for table in result}

    def add(id, kind, title, columns, rows, method=None, parameters=None, source=None):
        if id in ids or not rows:
            return
        result.append(make_result_set(id=id, kind=kind, title=title,
            method=str(method or meta.get('method') or kind), columns=columns, rows=rows,
            source=source or meta.get('source', {}), parameters=parameters))
        ids.add(id)

    if 'orbitals' in meta and 'mo_occs' in arrays:
        from .data import orbital_selection
        info = meta['orbitals']
        rows = []
        spins = ('alpha', 'beta') if info['kind'] == 'unrestricted' or 'mo_occs_aminusb' in arrays else ('alpha',)
        for spin in spins:
            count = info['norba'] if spin == 'alpha' else info['norbb']
            frontier = {}
            for choice in ('HOMO', 'LUMO'):
                try:
                    frontier[orbital_selection(data, spin, choice)['source_number']] = choice
                except ValueError:
                    pass
            for number in range(1, count + 1):
                row = orbital_selection(data, spin, number=number)
                occupation = row['occupation']
                if info['kind'] == 'restricted' and len(spins) == 1:
                    occupation = float(arrays['mo_occs'][number-1])
                rows.append(dict(id=f'{spin}:{number}', number=number,
                    spin='restricted' if info['kind'] == 'restricted' and len(spins) == 1 else spin,
                    occupation=occupation, energy=row['energy_hartree'], frontier=frontier.get(number, ''),
                    target={'orbital': {'spin': spin, 'source_number': number}}))
        add('native:orbitals', 'orbitals', 'Molecular orbitals',
            _columns(('number','MO','1-based'),('spin','Spin','channel'),('occupation','Occupation','electron'),
                     ('energy','Energy','hartree'),('frontier','Frontier','')), rows)
    for prop in meta.get('charges', []):
        values = arrays[prop['array']]
        add('native:charge:' + prop['array'], 'atomic_property', 'Atomic charge: ' + prop['method'],
            _columns(('atom','Atom','1-based'),('value','Charge',prop.get('unit','e'))),
            [dict(id=str(i+1), atom=i+1, value=float(v), target={'atoms':[i]}) for i,v in enumerate(values)], prop['method'])
    if 'mode_frequencies' in arrays:
        intensity = arrays.get('mode_ir_intensities')
        numbers = meta.get('modes', {}).get('source_numbers', arrays.get('mode_source_numbers', range(1, len(arrays['mode_frequencies']) + 1)))
        add('native:modes', 'modes', 'Vibrational modes',
            _columns(('mode','Source mode','native numbering'),('frequency','Frequency','cm^-1'),
                     ('intensity','IR intensity',meta.get('modes',{}).get('ir_unit','unknown'))),
            [dict(id=str(numbers[i]), mode=int(numbers[i]), frequency=float(v), intensity=None if intensity is None else float(intensity[i]), target={'mode_index':i})
             for i,v in enumerate(arrays['mode_frequencies'])])
    for index, native in enumerate(meta.get('orca_spectra', [])):
        rows = []
        numbers = list(meta.get('modes', {}).get('source_numbers', []))
        columns = _columns(('source_number', 'Source mode', 'native numbering')) + [dict(c, label=c['key']) for c in native['columns']]
        for raw in native['rows']:
            row = dict(raw, id=str(raw['source_number']))
            if raw['source_number'] in numbers:
                row['target'] = {'mode_index': numbers.index(raw['source_number'])}
            rows.append(row)
        add(f'native:orca-spectrum:{index}', native['kind'], 'ORCA ' + native['kind'].upper() + ' raw values',
            columns, rows, method='ORCA printed spectrum', parameters={k:v for k,v in native.items() if k not in ('rows','columns')}, source=native['source'])
    energies = meta.get('energies', [])
    if energies:
        add('native:energies', 'calculation', 'Energy records',
            _columns(('label','Quantity',''),('value','Energy','hartree'),('role','Role',''),('job','Job','')),
            [dict(id=str(row.get('id',i)), label=row.get('raw_label',row.get('kind','energy')),
                  value=row.get('value_hartree'), role=row.get('role',''), job=str(row.get('job_id','')))
             for i,row in enumerate(energies)], source=energies[0].get('source'))
    thermo = meta.get('thermochemistry', [])
    if thermo:
        rows = []
        for i, record in enumerate(thermo):
            for key, unit in (('temperature_kelvin','K'),('pressure_atm','atm'),('zero_point_hartree','hartree'),
                              ('enthalpy_hartree','hartree'),('gibbs_hartree','hartree')):
                if key in record:
                    rows.append(dict(id=f'{i}:{key}', quantity=key, value=record[key], unit=unit, job=str(record.get('job_id',''))))
        add('native:thermochemistry','calculation','Thermochemistry',
            _columns(('quantity','Quantity',''),('value','Value','see unit'),('unit','Unit',''),('job','Job','')), rows, source=thermo[0].get('source'))
    if 'dipole' in meta:
        values = arrays[meta['dipole']['array']]
        add('native:dipole','calculation','Dipole moment',
            _columns(('component','Component',''),('value','Dipole',meta['dipole']['unit'])),
            [dict(id=str(i),component=c,value=float(v)) for i,(c,v) in enumerate(zip(('X','Y','Z','Magnitude'),[*values, np.linalg.norm(values)]))], source=meta['dipole'].get('source'))
    analysis = meta.get('analysis', {})
    kind = analysis.get('kind')
    if kind in ('ESP','AIM'):
        rows = []
        for row in analysis.get('extrema' if kind == 'ESP' else 'critical_points', []):
            record = dict(id=f"{row.get('kind',row.get('type'))}:{row['serial']}", number=row['serial'],
                type=row.get('kind',row.get('type')), value=row.get('value'),
                target={'position_angstrom':row['position_angstrom']})
            rows.append(record)
        add('native:points',kind,kind+' points', _columns(('number','Source number',''),('type','Type',''),
            ('value','Value',analysis.get('extrema_unit','source property'))), rows)
        if kind == 'ESP':
            add('native:area','surface_distribution','Surface distribution',
                _columns(('center','Center',analysis.get('area_value_unit',analysis.get('extrema_unit','source unit'))),
                         ('area','Area',analysis.get('area_unit','angstrom^2')),('percentage','Percentage','%')),
                [dict(id=str(i),center=row['center'],area=row['area'],percentage=row['percentage'])
                 for i,row in enumerate(analysis.get('area_bins', []))])
        else:
            properties = analysis.get('properties', {})
            rows = []
            points = {str(r['serial']):r for r in analysis.get('critical_points', [])}
            for number, values in properties.items():
                for key, value in values.items():
                    if isinstance(value,(int,float,str)):
                        row = dict(id=f'{number}:{key}',number=int(number),quantity=key,value=value)
                        if str(number) in points:
                            row['target']={'position_angstrom':points[str(number)]['position_angstrom']}
                        rows.append(row)
            add('native:aim-properties','AIM','AIM point properties',
                _columns(('number','CP',''),('quantity','Source property',''),('value','Value','source declaration')),rows)
    if kind == 'NBO':
        rows = []
        for row in analysis.get('orbitals', []):
            entry = dict(id=str(row['number']), number=row['number'], type=row['type'], occupancy=row['occupancy'])
            atoms = row.get('atoms', [])
            if atoms and all(type(i) is int for i in atoms):
                entry['target']={'atoms':[i-1 for i in atoms]}
            rows.append(entry)
        add('native:nbo','NBO','Natural bond orbitals',
            _columns(('number','NBO',''),('type','Type',''),('occupancy','Occupancy','electron')),rows)
        add('native:nbo-interactions','NBO','NBO donor/acceptor interactions',
            _columns(('donor','Donor',''),('acceptor','Acceptor',''),('e2','E(2)','kcal/mol')),
            [dict(id=str(i),donor=r['donor'],acceptor=r['acceptor'],e2=r['e2_kcal_mol'])
             for i,r in enumerate(analysis.get('interactions',[]))])
    if kind == 'ETS-NOCV':
        add('native:nocv','ETS-NOCV','NOCV pairs',
            _columns(('pair','Pair',''),('spin','Spin',''),('positive','Positive eigenvalue','electron'),
                     ('negative','Negative eigenvalue','electron'),('energy','Pair energy',analysis.get('energy_unit','source unit'))),
            [dict(id=f"{r['spin']}:{r['pair']}",pair=r['pair'],spin=r['spin'],positive=r['positive_eigenvalue'],
                  negative=r['negative_eigenvalue'],energy=r['pair_energy']) for r in analysis.get('pairs',[])])
    if 'mayer_orders' in arrays:
        rows = [dict(id=f'{step+1}:{i}',frame=step+1,atom_a=int(pair[0]),atom_b=int(pair[1]),value=float(order),
                    target={'atoms':[int(pair[0])-1,int(pair[1])-1], 'frame':step+1})
                for step, values in enumerate(arrays['mayer_orders'])
                for i,(pair,order) in enumerate(zip(arrays['mayer_pairs'],values))]
        add('native:mayer','Mayer','Path Mayer bond orders',
            _columns(('frame','Frame','1-based'),('atom_a','Atom A','1-based'),('atom_b','Atom B','1-based'),('value','Mayer order','dimensionless')),rows,'Mayer')
    if 'irc_energies' in arrays:
        add('native:irc','IRC','IRC energies',_columns(('frame','Frame','1-based'),('energy','Energy','hartree')),
            [dict(id=str(i+1),frame=i+1,energy=float(v),target={'frame':i+1}) for i,v in enumerate(arrays['irc_energies'])])
    return result
