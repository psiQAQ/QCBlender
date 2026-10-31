"""Bounded, explicit FMO input suggestions; execution still revalidates inputs."""
from pathlib import Path
import hashlib

from .data import resolve_asset
from .reactivity import canonical_fchk_evidence, composition_run_evidence


FIELDS = ('wavefunction_path', 'log_path', 'composition_path', 'receipt_path')


def discover_fmo_inputs(reference_metadata, dataset_directory, supplied=None):
    """Suggest unique local candidates without replacing user-entered paths.

    Searches only preserved dataset evidence and immediate directories of a
    matching wavefunction or explicitly supplied inputs. No recursive scan is
    performed. Hash identity and native provenance checks are suggestions for
    user review, not scientific acceptance or permission to bypass execution's
    canonical, geometry and composition validation.
    """
    root = Path(dataset_directory).resolve()
    paths = {key: str((supplied or {}).get(key) or '') for key in FIELDS}
    diagnostics, hashes, names, rejected = [], {}, {}, set()
    source = reference_metadata.get('source', {})
    expected = source.get('sha256')
    candidates = {key: set() for key in FIELDS}

    def digest(path):
        path = Path(path).resolve()
        if path not in hashes:
            if path.stat().st_size > 64 * 1024**2:
                raise ValueError('FMO input exceeds 64 MiB evidence limit')
            with path.open('rb') as stream:
                hashes[path] = hashlib.file_digest(stream, 'sha256').hexdigest()
        return hashes[path]

    def add(path, filename=None, declared=None):
        path = Path(path).resolve()
        if path in rejected:
            raise ValueError('Rejected preserved evidence: ' + path.name)
        actual = digest(path)
        if declared is not None and actual != declared:
            rejected.add(path)
            raise ValueError('Preserved evidence SHA-256 mismatch: ' + (filename or path.name))
        names[path] = filename or path.name
        return path

    originals = []
    for asset in reference_metadata.get('evidence_assets', []):
        filename = asset.get('filename', '')
        suffix = Path(filename).suffix.lower()
        if suffix not in ('.fchk', '.fch', '.log', '.out') and filename.lower() != 'run.json':
            continue
        try:
            path = add(resolve_asset(root, asset['path']), filename, asset['sha256'])
            originals.append(path)
        except (OSError, ValueError, KeyError) as error:
            diagnostics.append(str(error))

    source_name = source.get('filename', '')
    if source_name:
        path = Path(source_name)
        path = path if path.is_absolute() else root / path
        if path.suffix.lower() in ('.fchk', '.fch') and path.is_file():
            try:
                originals.append(add(path))
            except (OSError, ValueError) as error:
                diagnostics.append(str(error))
    for value in paths.values():
        if value:
            try:
                originals.append(add(value))
            except (OSError, ValueError) as error:
                diagnostics.append(str(error))

    wavefunctions = {p for p in originals if Path(names[p]).suffix.lower() in ('.fchk', '.fch')
                     and hashes[p] == expected}
    for path in originals:
        if Path(names[path]).suffix.lower() in ('.fchk', '.fch') and hashes[path] != expected:
            diagnostics.append(names[path] + ': wavefunction SHA-256 differs from reference; sha256 ' + hashes[path][:12])
    candidates['wavefunction_path'] = wavefunctions
    directories = {p.parent for p in wavefunctions}
    directories.update(Path(value).resolve().parent for value in paths.values() if value)
    stems = {Path(names[p]).stem for p in wavefunctions}
    if source_name:
        stems.add(Path(source_name).stem)
    # Check named siblings only; dataset assets may live in separate hash folders.
    for directory in sorted(directories):
        filenames = ['run.json', 'stdout.log'] + [stem + suffix for stem in sorted(stems) for suffix in ('.log', '.out')]
        for filename in filenames:
            path = directory / filename
            if not path.is_file():
                continue
            try:
                originals.append(add(path))
            except (OSError, ValueError) as error:
                diagnostics.append(str(error))
    originals = set(originals)

    active_wave = wavefunctions
    if paths['wavefunction_path']:
        selected = Path(paths['wavefunction_path']).resolve()
        active_wave = {selected} if selected in wavefunctions else set()
        if not active_wave:
            diagnostics.append('Provided wavefunction does not match the reference SHA-256; no native log suggested')
    for path in sorted(originals):
        filename = names[path]
        if (Path(filename).stem in stems and Path(filename).suffix.lower() in ('.log', '.out')
                or paths['log_path'] and path == Path(paths['log_path']).resolve()):
            for wave in sorted(active_wave):
                try:
                    check = canonical_fchk_evidence(wave, path)
                    if check['status'] == 'verified':
                        candidates['log_path'].add(path)
                        break
                    diagnostics.append(filename + ': ' + '; '.join(check['reasons']))
                except (OSError, ValueError, MemoryError) as error:
                    diagnostics.append(filename + ': ' + str(error))

    receipts = {}
    for path in sorted(originals):
        if names[path].lower() != 'run.json' and not (paths['receipt_path'] and path == Path(paths['receipt_path']).resolve()):
            continue
        try:
            record = composition_run_evidence(path)
            if record['input_sha256'] != expected:
                diagnostics.append(names[path] + ': receipt input SHA-256 differs from reference')
                continue
            receipts[path] = record
            candidates['receipt_path'].add(path)
        except (OSError, ValueError, MemoryError) as error:
            diagnostics.append(names[path] + ': ' + str(error))
    active_receipts = receipts
    if paths['receipt_path']:
        selected = Path(paths['receipt_path']).resolve()
        active_receipts = {selected: receipts[selected]} if selected in receipts else {}
    for path in originals:
        if names[path].lower() != 'stdout.log' and not (paths['composition_path'] and path == Path(paths['composition_path']).resolve()):
            continue
        if any(hashes[path] in record['output_sha256'] for record in active_receipts.values()):
            candidates['composition_path'].add(path)
        else:
            diagnostics.append(names[path] + ': no matching same-source receipt output SHA-256')

    status = {}
    scope = {'wavefunction_path': 'reference SHA-256 identity', 'log_path': 'native provenance check',
             'receipt_path': 'receipt input SHA-256 identity', 'composition_path': 'receipt output SHA-256 identity'}
    for key in FIELDS:
        options = sorted(candidates[key])
        if paths[key]:
            path = Path(paths[key]).resolve()
            sha = hashes.get(path)
            detail = scope[key] if path in candidates[key] else 'unmatched; review required'
            status[key] = 'Provided: ' + detail + ('; sha256 ' + sha[:12] if sha else '; file unavailable')
        elif len(options) == 1:
            path = options[0]
            paths[key] = str(path)
            status[key] = 'Candidate: ' + scope[key] + '; sha256 ' + hashes[path][:12]
        elif options:
            status[key] = 'Ambiguous: ' + str(len(options)) + ' candidates; ' + ', '.join(hashes[p][:12] for p in options)
            diagnostics.extend(key + ': ' + str(path) for path in options)
        else:
            status[key] = 'Missing: no matching candidate'
    diagnostics.append('Suggestions require explicit review; scientific applicability and execution validation remain separate')
    return dict(paths=paths, status=status, diagnostics=list(dict.fromkeys(diagnostics)))


def inspect_fmo_inputs(reference_metadata, dataset_directory, supplied=None):
    """Explicit refresh entry point; cache its returned state outside UI draw."""
    return discover_fmo_inputs(reference_metadata, dataset_directory, supplied)
