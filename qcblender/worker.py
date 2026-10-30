"""Restricted entry point executed by the same Blender binary in background mode."""
import argparse
import importlib
import json
import os
from pathlib import Path
import sys
import traceback
import hashlib
import shutil
import time


def main():
    import bpy
    parser = argparse.ArgumentParser()
    parser.add_argument('--module', required=True)
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    directory = args.directory.resolve(strict=True)
    report = {'status': 'failed'}
    cache_key, cache_hit, cache_rejected = None, False, None
    last_progress = 0.0

    def progress(fraction, phase='Evaluating field'):
        nonlocal last_progress
        now = time.monotonic()
        if fraction < 1 and now - last_progress < .2:
            return
        last_progress = now
        candidate = directory / 'progress.pending.json'
        candidate.write_text(json.dumps({'phase': phase, 'fraction': fraction}), encoding='utf-8')
        os.replace(candidate, directory / 'progress.json')

    try:
        progress(0, 'Loading scientific runtime')
        parts = args.module.split('.')
        if len(parts) != 3 or parts[0] != 'bl_ext' or not parts[1].isidentifier() or parts[2] != 'qcblender':
            raise ValueError('Expected an installed QCBlender extension module')
        # Factory startup omits user-added repositories. Restore only the local
        # repository containing this worker, without loading unrelated add-ons.
        repository_path = Path(__file__).resolve().parent.parent
        repositories = bpy.context.preferences.extensions.repos
        repository = next((repo for repo in repositories if repo.module == parts[1]), None)
        if repository is None:
            repositories.new(name='QCBlender worker', module=parts[1],
                             custom_directory=str(repository_path), remote_url='', source='SYSTEM')
        bpy.ops.preferences.addon_enable(module=args.module)
        package = importlib.import_module(args.module)
        if Path(package.__file__).resolve().parent != Path(__file__).resolve().parent:
            raise ValueError('Worker and enabled extension have different origins')
        request = json.loads((directory / 'request.json').read_text(encoding='utf-8'))
        if request.get('schema') != 1 or request.get('job_id') != directory.name:
            raise ValueError('Invalid worker request identity or schema')
        if request['action'] == 'diagnose':
            diagnostics = importlib.import_module(args.module + '.diagnostics')
            report = diagnostics.check_runtime()
            report['status'] = 'succeeded' if report['ok'] else 'failed'
        elif request['action'] == 'inspect_source':
            source = Path(request['source'])
            if source.stat().st_size > 512 * 1024**2:
                raise MemoryError('Source exceeds 512 MiB import limit')
            snapshot = directory / 'input' / source.name
            snapshot.parent.mkdir()
            shutil.copy2(source, snapshot)
            readers = importlib.import_module(args.module + '.readers')
            report = dict(readers.inspect_source(snapshot, include_nbo=request.get('include_nbo', False)), status='succeeded')
        elif request['action'] == 'contours':
            storage = importlib.import_module(args.module + '.data')
            contours = importlib.import_module(args.module + '.contours')
            report = contours.contour_report(request, storage.load_dataset, lambda: (directory / 'cancel').exists())
        elif request['action'] == 'export_data':
            exports = importlib.import_module(args.module + '.data_export')
            report = dict(exports.export_report(request, directory,
                          lambda: (directory / 'cancel').exists()), status='succeeded')
        elif request['action'] == 'export_results':
            workflow = importlib.import_module(args.module + '.result_workflow')
            report = dict(workflow.export_results(request), status='succeeded')
        elif request['action'] == 'field_range':
            storage = importlib.import_module(args.module + '.data')
            summarize = importlib.import_module(args.module + '.field_ranges').field_range
            report = field_range_report(request, storage, summarize, lambda: (directory / 'cancel').exists())
        elif request['action'] == 'qualify_science':
            preflight = importlib.import_module(args.module + '.science_preflight')
            report = dict(preflight.qualify_dataset(request['dataset'], request['dataset_sha256'],
                          lambda: (directory / 'cancel').exists(), request.get('memory_mb', 512)), status='succeeded')
        elif request['action'] in ('import', 'import_results', 'import_pair', 'import_nbo', 'import_nocv', 'import_aicd', 'evaluate', 'rebuild_cache', 'declare_field'):
            storage = importlib.import_module(args.module + '.data')
            static_reference = importlib.import_module(args.module + '.static_reference')
            if request['action'] == 'import_results':
                workflow = importlib.import_module(args.module + '.result_workflow')
                reference = static_reference.load_static_reference(request['reference_dataset'], request['reference_sha256'])
                snapshot = directory / 'input'
                snapshot.mkdir()
                copied = {}
                for key in ('source', 'companion_path', 'receipt_path', 'wavefunction_path'):
                    if request.get(key):
                        original = Path(request[key])
                        if original.stat().st_size > 512 * 1024**2:
                            raise MemoryError('Analysis source exceeds 512 MiB')
                        target = snapshot / key / original.name
                        target.parent.mkdir()
                        shutil.copy2(original, target)
                        copied[key] = str(target)
                data = workflow.import_results(reference, dict(request, **copied))
            elif request['action'] == 'import_aicd':
                adapter = importlib.import_module(args.module + '.aicd')
                reference = static_reference.load_static_reference(request['reference_dataset'], request['reference_sha256'])
                data = adapter.import_aicd(reference, request['source'], request['spacing'], request['padding'],
                                           request.get('memory_mb', 512), lambda: (directory / 'cancel').exists())
                adapter.arrow_samples(data, request['isovalue'], (0, 0, 1), 0)
            elif request['action'] == 'import_nocv':
                source = Path(request['source'])
                if source.stat().st_size > 512 * 1024**2:
                    raise MemoryError('Source exceeds 512 MiB import limit')
                snapshot = directory / 'input' / source.name
                snapshot.parent.mkdir()
                shutil.copy2(source, snapshot)
                table_dir = Path(request['table_dataset'])
                digest = hashlib.sha256((table_dir / 'manifest.json').read_bytes()).hexdigest()
                if digest != request['table_sha256']:
                    raise ValueError('ETS-NOCV table changed during import')
                table = static_reference.load_static_reference(table_dir, request['table_sha256'])
                nocv = importlib.import_module(args.module + '.nocv')
                data = nocv.import_nocv(snapshot, table,
                                        request['pair_number'], request['spin'], request['unit'])
            elif request['action'] == 'import_nbo':
                source = Path(request['source'])
                if source.stat().st_size > 512 * 1024**2:
                    raise MemoryError('Source exceeds 512 MiB import limit')
                snapshot = directory / 'input' / source.name
                snapshot.parent.mkdir()
                shutil.copy2(source, snapshot)
                reference_dir = Path(request['reference_dataset'])
                digest = hashlib.sha256((reference_dir / 'manifest.json').read_bytes()).hexdigest()
                if digest != request['reference_sha256']:
                    raise ValueError('Reference calculation changed during import')
                static_reference.load_static_reference(reference_dir, request['reference_sha256'])
                if (request.get('source_sha256')
                        and hashlib.sha256(snapshot.read_bytes()).hexdigest() != request['source_sha256']):
                    raise ValueError('Gaussian source changed after job/block selection')
                nbo = importlib.import_module(args.module + '.nbo')
                data = nbo.associated_nbo(snapshot, request['job_index'], request['block_index'], reference_dir)
            elif request['action'] == 'import_pair':
                external = importlib.import_module(args.module + '.external_fields')
                paths = [Path(request[key]) for key in ('geometry_source', 'color_source')]
                if any(path.stat().st_size > 512 * 1024**2 for path in paths):
                    raise MemoryError('Source exceeds 512 MiB import limit')
                snapshot = directory / 'input'
                snapshot.mkdir()
                copied = []
                for index, path in enumerate(paths):
                    target = snapshot / f'{index}-{path.name}'
                    shutil.copy2(path, target)
                    copied.append(target)
                data = external.pair_cubes(*copied, request['method'],
                                           request['geometry_unit'], request['color_unit'],
                                           request.get('iri_exponent'),
                                           igmh_component=request.get('igmh_component', 'unknown'),
                                           igmh_fragments=request.get('igmh_fragments'),
                                           igmh_declaration_source=request.get('igmh_declaration_source', ''))
                data.metadata['source']['filename'] = paths[0].name
                data.metadata['analysis']['geometry_source']['filename'] = paths[0].name
                data.metadata['analysis']['color_source']['filename'] = paths[1].name
                reference_dir = Path(request['reference_dataset'])
                reference_digest = hashlib.sha256((reference_dir / 'manifest.json').read_bytes()).hexdigest()
                if reference_digest != request['reference_sha256']:
                    raise ValueError('Reference calculation changed during import')
                association = importlib.import_module(args.module + '.association')
                data.metadata['analysis']['reference'] = association.compare_sources(
                    static_reference.load_static_reference(reference_dir, request['reference_sha256']), data)
            elif request['action'] == 'import':
                readers = importlib.import_module(args.module + '.readers')
                source = Path(request['source'])
                if source.stat().st_size > 512 * 1024**2:
                    raise MemoryError('Source exceeds 512 MiB import limit')
                snapshot = directory / 'input' / source.name
                snapshot.parent.mkdir()
                shutil.copy2(source, snapshot)
                expected = request.get('source_sha256')
                if expected and hashlib.sha256(snapshot.read_bytes()).hexdigest() != expected:
                    raise ValueError('Source changed after preview; preview the file again')
                companion = None
                if request.get('companion_path'):
                    companion = directory / 'input' / 'companion' / Path(request['companion_path']).name
                    companion.parent.mkdir()
                    shutil.copy2(request['companion_path'], companion)
                data = readers.read_source(snapshot, job_index=request.get('job_index', 0), companion_path=companion)
            else:
                digest = hashlib.sha256((Path(request['dataset']) / 'manifest.json').read_bytes()).hexdigest()
                if request.get('dataset_sha256', digest) != digest:
                    raise ValueError('Dataset changed after the request was created')
                data = storage.load_dataset(request['dataset'])
                if hashlib.sha256((Path(request['dataset']) / 'manifest.json').read_bytes()).hexdigest() != digest:
                    raise ValueError('Dataset changed while loading the request')
                if request['action'] == 'declare_field':
                    units = {'orbital_amplitude': 'bohr^-3/2', 'electron_number_density': 'electron/bohr^3',
                             'spin_density': 'electron/bohr^3', 'electrostatic_potential': 'hartree/e'}
                    scalar = next(f for f in data.metadata['fields'] if f['array'] == request['field_array'])
                    if scalar['quantity'] != 'unknown_scalar' or request['quantity'] not in (*units, 'custom'):
                        raise ValueError('Only unknown scalar fields accept a supported user interpretation')
                    quantity = request['quantity']
                    unit = units.get(quantity)
                    if quantity == 'custom':
                        quantity, unit = request.get('custom_quantity', '').strip(), request.get('custom_unit', '').strip()
                        if (not quantity or not unit or len(quantity) > 120 or len(unit) > 80
                                or any(ord(c) < 32 for c in quantity + unit)):
                            raise ValueError('Custom quantity and unit must be nonempty printable text')
                    scalar.update(quantity=quantity, unit=unit,
                                  interpretation='user_assigned', original_quantity='unknown_scalar',
                                  numeric_conversion='none; user confirmed values use declared units')
                if request['action'] == 'evaluate':
                    evaluator = importlib.import_module(args.module + '.evaluate')
                    science = importlib.import_module(args.module + '.science_identity')
                    resources = importlib.import_module(args.module + '.resources')
                    identity = science.scientific_identity()
                    if request.get('science_sha256', identity['sha256']) != identity['sha256']:
                        raise ValueError('Scientific implementation changed after qualification')
                    grid = evaluator.Grid(**request['grid'])
                    resources.field_resources({name: resources.array_descriptor(array) for name, array in data.arrays.items()},
                        grid.shape, data.arrays['mo_coeffs'].shape[0],
                        request['parameters']['quantity'], request['parameters']['memory_mb'])
                    evaluator.prepare(data)
                    if (directory / 'cancel').exists():
                        raise InterruptedError('Field request cancelled before cache lookup')
                    cache_key = science.field_cache_key(digest, request['grid'], request['parameters'],
                                                        bpy.app.version_string, identity)
                    cache_root = directory.parent / 'cache'
                    index = cache_root / (cache_key + '.json')
                    if index.exists():
                        try:
                            cached = storage.resolve_asset(cache_root, json.loads(index.read_text(encoding='utf-8'))['dataset'])
                            candidate = storage.load_dataset(cached)
                            for scalar in candidate.metadata['fields']:
                                storage.volume_cache(cached, scalar)
                            cache_hit = True
                        except (ValueError, OSError, KeyError, MemoryError) as error:
                            cache_rejected = str(error)
                    if cache_hit:
                        shutil.copytree(storage.filesystem_path(cached), storage.filesystem_path(directory / 'dataset'))
                    if not cache_hit:
                        data = evaluator.evaluate_field(data, grid, **request['parameters'],
                            cancelled=lambda: (directory / 'cancel').exists(), progress=progress)
            if (directory / 'cancel').exists():
                raise InterruptedError('Request cancelled before publishing results')
            if request['action'] == 'evaluate' and hashlib.sha256(
                    (Path(request['dataset']) / 'manifest.json').read_bytes()).hexdigest() != digest:
                raise ValueError('Dataset changed during field evaluation')
            if not cache_hit:
                storage.enforce_dataset_limit(storage.dataset_bytes(data.arrays))
                progress(1, 'Building display cache')
                (directory / 'dataset').mkdir()
                for index, field in enumerate(data.metadata.get('fields', [])):
                    field['vdb'] = 'field.vdb' if index == 0 else f'field-{index}.vdb'
                    write_volume(data, directory / 'dataset' / field['vdb'], index)
                    field['vdb_sha256'] = storage._file_sha256(directory / 'dataset' / field['vdb'])
                    field['display_precision'] = 'float32'
                evidence = importlib.import_module(args.module + '.evidence')
                input_root = directory / 'input'
                originals = [p for p in input_root.rglob('*') if p.is_file()] if input_root.is_dir() else []
                if not originals and request.get('source') and Path(request['source']).is_file():
                    originals = [Path(request['source'])]
                inherited = (request.get('dataset') or request.get('reference_dataset')
                             or request.get('table_dataset'))
                evidence.preserve_evidence(data, originals, directory / 'dataset',
                                           inherited_directory=inherited)
                storage.save_dataset(data, directory / 'dataset')
                if cache_key:
                    project = importlib.import_module(args.module + '.project')
                    copied = project.copy_dataset(directory / 'dataset', cache_root)
                    pending_index = cache_root / (directory.name + '.pending.json')
                    pending_index.write_text(json.dumps({'dataset': copied.relative_to(cache_root).as_posix()}), encoding='utf-8')
                    os.replace(pending_index, cache_root / (cache_key + '.json'))
            report = {'status': 'succeeded', 'dataset': 'dataset',
                      'source_sha256': data.metadata['source']['sha256'],
                      'cache_hit': cache_hit, 'cache_rejected': cache_rejected}
        else:
            raise ValueError('Unsupported worker action: ' + str(request['action']))
    except Exception as error:
        report = {'status': 'failed', 'error': f'{type(error).__name__}: {error}'}
        traceback.print_exc()
    report.update(schema=1, job_id=directory.name)
    candidate = directory / 'result.pending.json'
    candidate.write_text(json.dumps(report, indent=2), encoding='utf-8')
    os.replace(candidate, directory / 'result.json')


def field_range_report(request, storage, summarize, cancelled):
    expected = request.get('dataset_sha256')
    if not isinstance(expected, str) or not expected:
        raise ValueError('Dataset manifest SHA-256 is required')
    dataset = Path(request['dataset'])
    manifest = dataset / 'manifest.json'

    def check_source():
        if hashlib.sha256(manifest.read_bytes()).hexdigest() != expected:
            raise ValueError('Dataset changed after the request was created')
        if cancelled():
            raise InterruptedError('Request cancelled before publishing results')

    check_source()
    data = storage.load_dataset(dataset)
    if cancelled():
        raise InterruptedError('Request cancelled before publishing results')
    summary = summarize(data, request['field_array'])
    check_source()
    return dict(summary, status='succeeded', dataset_sha256=expected)


def write_volume(data, path, index=0):
    # File entry points have no package; Dataset retains the installed module identity.
    storage = sys.modules[type(data).__module__]
    storage.enforce_dataset_limit(storage.dataset_bytes(data.arrays))
    import numpy as np
    import openvdb
    field = data.metadata['fields'][index]
    matrix = np.eye(4)
    matrix[:3, :3] = field['steps']
    matrix[3, :3] = field['origin']
    transform = openvdb.createLinearTransform(matrix.tolist())
    values = data.arrays[field['array']]
    valid = data.arrays[field['valid_mask']]
    grids = []
    for name, array in [('qc_value', values), ('qc_negative', -values), ('qc_valid', valid)]:
        grid = openvdb.FloatGrid()
        grid.name = name
        grid.copyFromArray(np.ascontiguousarray(array, dtype=np.float32))
        grid.transform = transform
        grids.append(grid)
    openvdb.write(str(path), grids=grids)


if __name__ == '__main__':
    main()
