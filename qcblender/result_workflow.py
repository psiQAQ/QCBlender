"""Scientific result import and complete, reproducible CSV/SVG exports."""
from copy import deepcopy
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
import uuid

from .data import Dataset, load_dataset
from .result_tables import result_sets, select_rows, validate_result_set


def import_results(reference, request):
    from .quantitative_analysis import (parse_multiwfn, parse_property_table,
                                        parse_surface_samples, import_analysis_fields)
    kind = request['kind']
    parameters = request.get('parameters', {})
    if kind in ('ALIE', 'RDG'):
        return import_analysis_fields(reference, request['source'], request['companion_path'], kind,
            density_floor=parameters.get('density_floor', 1e-8), rdg_maxrho=parameters.get('rdg_maxrho', .05))
    data = Dataset(deepcopy(reference.metadata), dict(reference.arrays))
    if kind == 'fmo':
        from .reactivity import canonical_fchk_evidence, composition_run_evidence, fmo_analysis
        fchk = request.get('wavefunction_path')
        if not fchk:
            asset = next((r for r in reference.metadata.get('evidence_assets', [])
                          if r['sha256'] == reference.metadata['source']['sha256'] and r['filename'].lower().endswith(('.fchk', '.fch'))), None)
            if asset and request.get('reference_dataset'):
                fchk = str(Path(request['reference_dataset']) / asset['path'])
        if not fchk:
            raise ValueError('Select the original FCHK to verify canonical orbital provenance')
        canonical = canonical_fchk_evidence(fchk, request.get('companion_path'))
        compositions = [t for t in reference.metadata.get('result_sets', []) if t['kind'] == 'orbital_composition']
        if request.get('source'):
            compositions = parse_multiwfn(request['source'], 'orbital_composition', reference)
        receipt = composition_run_evidence(request['receipt_path']) if request.get('receipt_path') else None
        derived = fmo_analysis(reference, canonical_evidence=canonical, composition_sets=compositions, composition_receipt=receipt)
        tables = derived.metadata['result_sets']
        data.metadata['fmo'] = derived.metadata['analysis']
        data.metadata['canonical_orbitals'] = canonical
    elif kind == 'property_csv':
        tables = [parse_property_table(request['source'], reference, method=request['method'],
            property_name=parameters['property_name'], unit=parameters['unit'],
            target_kind=parameters.get('target_kind', 'atoms'), atom_index_base=parameters.get('atom_index_base', 1))]
    elif kind == 'surface_samples':
        tables = [parse_surface_samples(request['source'], reference, quantity=parameters['quantity'],
                                        surface_definition=parameters['surface_definition'])]
    else:
        tables = parse_multiwfn(request['source'], kind, reference, method=request.get('method'),
                               parameters=parameters, companion_path=request.get('companion_path'))
    if kind == 'orbital_composition':
        from .data import orbital_selection
        for table in tables:
            for row in table['rows']:
                target = row.get('target', {})
                if 'orbitals' not in reference.metadata:
                    target.pop('orbital', None)
                    table['diagnostics']['orbital_link'] = 'Unavailable: static reference has no orbital identity'
                    continue
                spin = row['spin']
                info = reference.metadata['orbitals']
                if (spin == 'restricted') != (info['kind'] == 'restricted' and 'mo_occs_aminusb' not in reference.arrays):
                    raise ValueError('Native MO spin differs from reference orbitals')
                orbital = orbital_selection(reference, 'alpha' if spin == 'restricted' else spin, 'EXPLICIT', row['orbital'])
                occupation = float(reference.arrays['mo_occs'][row['orbital']-1]) if spin == 'restricted' else orbital['occupation']
                if 'energy' in row and abs(row['energy'] - orbital['energy_hartree']) > 5.1e-7:
                    raise ValueError('Native MO energy differs from reference orbitals')
                if 'occupation' in row and abs(row['occupation'] - occupation) > 5.1e-7:
                    raise ValueError('Native MO occupation differs from reference orbitals')
            table['reference']['orbital_association'] = 'Source number, spin, printed energy and occupation cross-checked' if 'orbitals' in reference.metadata else 'Unavailable'
    previous = {table['id'] for table in data.metadata.get('result_sets', [])}
    if any(table['id'] in previous for table in tables):
        raise ValueError('This source result is already attached; choose a different result or source view')
    data.metadata.setdefault('result_sets', []).extend(tables)
    data.metadata['title'] = reference.metadata.get('title', '') + ' / ' + tables[0]['title']
    data.validate()
    return data


def table_csv(table, indexes):
    validate_result_set(table)
    stream = StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    keys = [c['key'] for c in table['columns']]
    writer.writerow(['source_row_id'] + [c['label'] + (f" [{c['unit']}]" if c['unit'] else '') for c in table['columns']]
                    + ['missing_reasons', 'target'])
    for index in indexes:
        row = table['rows'][index]
        writer.writerow([row['id']] + [row[k] for k in keys] +
                        [json.dumps(row.get(k, {}), ensure_ascii=False, allow_nan=False) for k in ('missing_reasons', 'target')])
    return stream.getvalue()


def export_results(request):
    directory = Path(request['dataset'])
    digest = hashlib.sha256((directory / 'manifest.json').read_bytes()).hexdigest()
    if digest != request['dataset_sha256']:
        raise ValueError('Result source changed after selection')
    data = load_dataset(directory)
    if hashlib.sha256((directory / 'manifest.json').read_bytes()).hexdigest() != digest:
        raise ValueError('Result source changed during loading')
    kind = request.get('kind', 'table')
    files = {}
    metadata = {'source': data.metadata['source'], 'dataset_manifest_sha256': digest, 'kind': kind}
    plot = None
    if kind == 'citations':
        from .citations import citation_checklist, citation_bundle
        datasets = [data]
        for record in request.get('datasets', []):
            path = Path(record['dataset'])
            if path.resolve() == directory.resolve():
                continue
            if hashlib.sha256((path / 'manifest.json').read_bytes()).hexdigest() != record['dataset_sha256']:
                raise ValueError('A project source changed before citation export')
            datasets.append(load_dataset(path))
        checklist = citation_checklist(datasets)
        files.update(citation_bundle(checklist))
        metadata['project_sources'] = [d.metadata['source'] for d in datasets]
    elif kind == 'table':
        table = next((t for t in result_sets(data) if t['id'] == request['table_id']), None)
        if table is None:
            raise ValueError('Selected result table is no longer available')
        selection = request.get('selection', {})
        indexes = select_rows(table, **selection)
        files['table.csv'] = table_csv(table, indexes)
        snapshot = dict(table, rows=[table['rows'][i] for i in indexes])
        metadata.update(table=snapshot, selection=selection, source_indexes=indexes,
                        source_row_count=len(table['rows']), exported_row_count=len(indexes))
        if request.get('plot'):
            from .plot_data import result_set_plot
            plot = result_set_plot(snapshot, **request['plot'])
    elif kind in ('ir', 'raman'):
        from .spectroscopy import spectrum
        from .plot_data import spectrum_csv, spectrum_plot
        spectrum_data = spectrum(data, kind, request.get('parameters'))
        files['peaks.csv'] = spectrum_csv(spectrum_data, peaks=True)
        files['curve.csv'] = spectrum_csv(spectrum_data)
        metadata['spectrum'] = {k: v for k, v in spectrum_data.items() if k not in ('x', 'y')}
        plot = spectrum_plot(spectrum_data, **request.get('plot_options', {}))
    else:
        from .plot_data import dataset_plot
        plot = dataset_plot(data, kind, request.get('parameters'))
        stream = StringIO(newline='')
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['series', 'x', 'x_unit', 'y', 'y_unit'])
        for series in plot['series']:
            writer.writerows((series['label'], x, plot['x_unit'], y, plot['y_unit'])
                             for x, y in zip(series['x'], series['y'], strict=True))
        files['curve.csv'] = stream.getvalue()
        metadata['parameters'] = request.get('parameters', {})
    if plot is not None:
        from .scientific_svg import render_svg
        files['plot.svg'] = render_svg(plot)
        metadata['plot'] = plot
    files['metadata.json'] = json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    root = Path(request['output_directory']).resolve()
    root.mkdir(parents=True, exist_ok=True)
    output = root / ('qc-results-' + uuid.uuid4().hex[:12])
    output.mkdir()
    for name, contents in files.items():
        (output / name).write_text(contents, encoding='utf-8', newline='\n')
    return {'output_directory': str(output), 'files': list(files), 'dataset_manifest_sha256': digest}
