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
    if kind == 'property_csv':
        tables = [parse_property_table(request['source'], reference, method=request['method'],
            property_name=parameters['property_name'], unit=parameters['unit'],
            target_kind=parameters.get('target_kind', 'atoms'), atom_index_base=parameters.get('atom_index_base', 1))]
    elif kind == 'surface_samples':
        tables = [parse_surface_samples(request['source'], reference, quantity=parameters['quantity'],
                                        surface_definition=parameters['surface_definition'])]
    else:
        tables = parse_multiwfn(request['source'], kind, reference, method=request.get('method'),
                               parameters=parameters, companion_path=request.get('companion_path'))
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
    if kind == 'table':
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
        plot = spectrum_plot(spectrum_data)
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
