"""Build the shareable scientific inputs used in the B, A and S tutorial films."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.generate_gaussian_tutorial import decode_output, public_input, public_text


PUBLIC = ROOT / 'validation/shared/data/public/tutorial-series-v1'
CASES = {
    'p-nitroaniline': ('A01 A02 A03 A07 B03', '''
        manifest.json p-nitroaniline.fchk p-nitroaniline.gjf p-nitroaniline.log
        canonical/p-nitroaniline-sp.fchk canonical/p-nitroaniline-sp.log
        analysis/adch/stdout.log analysis/frontier-composition/run.json
        analysis/frontier-composition/stdout.log analysis/fuzzy/bndmat.txt
        analysis/hirshfeld/stdout.log analysis/mayer/bndmat.txt analysis/mulliken/stdout.log
        analysis/wiberg/bndmat.txt esp/grids/density.cub esp/grids/run.json esp/grids/totesp.cub
        esp/manifest.json esp/surface/stdout.log esp/surface/surfanalysis.pdb'''),
    'phenol-dimer-hbond': ('A04 A05', 'manifest.json optimized.xyz output.log result.fchk'),
    'phenol-dimer-stacked': ('A04', 'manifest.json optimized.xyz result.fchk'),
    'phenol-dimer-hbond-analysis': ('A04 A05', '''
        aim/CPprop.txt aim/CPs.pdb aim/paths.pdb bader/manifest.json bader/spacing-0.120/stdout.log
        igmh/dg_inter.cub igmh/sl2r.cub iri/func1.cub iri/func2.cub nocv/ets-nocv.txt nocv/nocv-pair1.cub'''),
    'phenol-dimer-stacked-analysis': ('A04', 'igmh/dg_inter.cub igmh/sl2r.cub iri/func1.cub iri/func2.cub'),
    'da-endo-irc': ('A06 B03', 'manifest.json mayer.csv steps.csv'),
    'naphthalene-aicd': ('A08', '''
        all/AICD.txt all/input.gjf all/naphthalene.fchk all/output.log all/source.json
        pi/AICD.txt pi/input.gjf pi/output.log pi/source.json'''),
    'ru-vdw': ('S05', 'distmap.txt independent-reference.csv mwfn_log.txt scan.json validity.csv'),
}
PRIVATE = re.compile(rb'(?im)(?<![\w])(?:[A-Z]:[\\/]|/(?:home|root|scratch|opt|mnt|tmp|usr)/)|'
                     rb'(?:^|[\s"\'])\\\\[a-z0-9][a-z0-9.-]*\\[a-z0-9_$.-]+|(?:github_pat_|ghp_|sk-proj-)[a-z0-9_-]{18,}|'
                     rb'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|GINC-(?!PUBLIC(?:\\|\s))[^\s\\]+')


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def scientific_notes(value):
    if isinstance(value, list):
        return [scientific_notes(entry) for entry in value]
    if isinstance(value, dict):
        return {key: scientific_notes(entry) for key, entry in value.items()
                if key not in {'source', 'seconds', 'pid', 'executable_sha256'}}
    return value


def projection_log(raw):
    lines = decode_output(raw).splitlines()
    phrases = ('Version ', 'range of X axis, current:', 'range of Y axis, current:',
               'number of grids in X, current:', 'number of grids in Y, current:',
               'Set stepsize for detection isosurface in Z, current:',
               'Set Z position of starting detection, current:', 'Set Z position of ending detection, current:',
               'Superposition of vdW spheres multiplied by', 'plane data has been exported to distmap.txt')
    keep = set()
    for phrase in phrases:
        matches = [index for index, line in enumerate(lines) if phrase in line]
        if not matches:
            raise ValueError(f'Missing measured projection setting: {phrase}')
        keep.add(matches[-1])
    return ('\n'.join(lines[index] for index in sorted(keep)) + '\n').encode('utf-8')


def convert(case, name, raw):
    if case == 'ru-vdw' and name == 'mwfn_log.txt':
        return projection_log(raw), 'last recorded scan parameters and export event'
    if name.endswith('.gjf'):
        return public_input(decode_output(raw)).encode('utf-8'), 'public calculation input'
    if name.endswith('.log'):
        return public_text(decode_output(raw)).encode('utf-8'), 'scientific output with local execution details removed'
    if name.endswith('run.json'):
        record = json.loads(raw)
        return json_bytes({'input_filename': record['input_filename'], 'commands': record['commands']}), 'analysis settings'
    if name.endswith('manifest.json'):
        return json_bytes(scientific_notes(json.loads(raw))), 'scientific parameters and numerical checks'
    return raw, 'original numerical data'


def public_composition_receipt(raw, source, files):
    record = json.loads(raw)
    wave = Path('canonical/p-nitroaniline-sp.fchk')
    output = Path('analysis/frontier-composition/stdout.log')
    native_stdout = (source / output).read_bytes()
    native_stdout_sha = hashlib.sha256(native_stdout).hexdigest()
    if (record['returncode'] != 0 or record.get('timed_out') or record['input_filename'] != wave.name
            or hashlib.sha256((source / wave).read_bytes()).hexdigest() != record['input_sha256']
            or record['outputs'][output.name]['sha256'] != native_stdout_sha
            or record['outputs'][output.name]['bytes'] != len(native_stdout)):
        raise ValueError('The native frontier-composition receipt does not match the supplied calculation')
    public_output = files[f'p-nitroaniline/{output.as_posix()}']
    receipt = {key: record[key] for key in ('input_filename', 'commands', 'returncode')}
    receipt['input_sha256'] = files[f'p-nitroaniline/{wave.as_posix()}']['sha256']
    receipt['outputs'] = {output.name: {key: public_output[key] for key in ('sha256', 'bytes')}}
    receipt['public_derivation'] = {
        'description': 'The recorded calculation supplied the orbital populations. File identities above refer to the public copies.',
        'native_receipt_sha256': hashlib.sha256(raw).hexdigest(),
        'native_input_sha256': record['input_sha256'], 'native_stdout_sha256': native_stdout_sha}
    return json_bytes(receipt), 'verified native orbital populations with identities of public input and output'


def write_data(target, raw, previous_digest=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        existing = target.read_bytes()
        if existing == raw:
            return
        if hashlib.sha256(existing).hexdigest() != previous_digest:
            raise ValueError(f'An existing public file differs from its previous manifest: {target.name}')
    pending = None
    try:
        with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            pending = Path(stream.name)
            stream.write(raw)
        os.replace(pending, target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def prepare(source_root):
    source_root = source_root.resolve(strict=True)
    catalog = PUBLIC / 'manifest.json'
    previous = catalog.read_bytes() if catalog.is_file() else b''
    previous_files = json.loads(previous)['files'] if previous else {}
    files = {}
    for case, (lessons, names) in CASES.items():
        source = source_root / ('scientific-displays/ru-vdw-20261023' if case == 'ru-vdw' else 'tutorial-rewrite/' + case)
        entries = names.split()
        if case == 'da-endo-irc':
            entries.extend(f'step-{step:03}{suffix}' for step in range(1, 43) for suffix in ('.fchk', '-mayer.txt'))
        for name in sorted(entries, key=lambda value: (value.endswith(('/source.json', '/frontier-composition/run.json')), value)):
            path = (source / name).resolve(strict=True)
            if not path.is_relative_to(source):
                raise ValueError(f'Input outside the declared case: {case}/{name}')
            raw = path.read_bytes()
            if case == 'p-nitroaniline' and name == 'analysis/frontier-composition/run.json':
                public, derivation = public_composition_receipt(raw, source, files)
            elif name.endswith('/source.json'):
                declaration = json.loads(raw)
                if declaration['format'] != 'qcblender.aicd.source.v1':
                    raise ValueError(f'Unexpected source declaration in {case}/{name}')
                for binding in declaration['files'].values():
                    member = Path(name).parent / binding['path']
                    original = source / member
                    if member.is_absolute() or '..' in member.parts or hashlib.sha256(original.read_bytes()).hexdigest() != binding['sha256']:
                        raise ValueError(f'Unverified AICD source binding: {member}')
                    binding['sha256'] = files[f'{case}/{member.as_posix()}']['sha256']
                public, derivation = json_bytes(declaration), 'same calculation with public input and log hashes'
            else:
                public, derivation = convert(case, name, raw)
            key = f'{case}/{name}'
            if PRIVATE.search(public):
                raise ValueError(f'Unresolved machine-specific record in {key}')
            write_data(PUBLIC / key, public, previous_files.get(key, {}).get('sha256'))
            files[key] = {'bytes': len(public), 'sha256': hashlib.sha256(public).hexdigest(),
                          'license': 'CC-BY-4.0', 'derivation': derivation}
        print(f'{case}: {len(entries)} public inputs', flush=True)
    write_data(PUBLIC / 'COPYING-GPL', (ROOT / 'LICENSE').read_bytes(), previous_files.get('COPYING-GPL', {}).get('sha256'))
    trajectory_dir = PUBLIC / 'da-endo-irc'
    trajectory_script = trajectory_dir / 'rebuild_irc_xyz.py'
    subprocess.run([sys.executable, str(trajectory_script), '--source', str(trajectory_dir)], check=True)
    for name, terms in [('README.md', 'CC-BY-4.0'), ('LICENSE', 'CC-BY-4.0'),
                        ('ru-vdw/README.md', 'CC-BY-4.0'), ('ru-vdw/make_reference_xyz.py', 'GPL-3.0-or-later'),
                        ('da-endo-irc/da-endo-irc-42.xyz', 'CC-BY-4.0'),
                        ('da-endo-irc/rebuild_irc_xyz.py', 'GPL-3.0-or-later'),
                        ('COPYING-GPL', 'GPL-3.0-or-later')]:
        path = PUBLIC / name
        if not path.is_file():
            raise FileNotFoundError(f'Missing public companion file: {name}')
        files[name] = {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                       'license': terms, 'derivation': 'public teaching material' if name != 'COPYING-GPL' else 'verbatim project license'}
    files['da-endo-irc/da-endo-irc-42.xyz']['derivation'] = 'Atomic numbers and Cartesian coordinates from the 42 public FCHK files in steps.csv order, converted from bohr to angstrom'
    manifest = {'schema': 'qcblender.tutorial-series-inputs.v1', 'license': 'CC-BY-4.0',
                'attribution': 'QCBlender contributors',
                'lessons': {key: ids.split() for key, (ids, _) in CASES.items()}, 'files': files}
    write_data(catalog, json_bytes(manifest), hashlib.sha256(previous).hexdigest())
    print(f'{len(files)} files, {sum(entry["bytes"] for entry in files.values())} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True,
                        help='private validation/shared/data/local of the original calculations')
    prepare(parser.parse_args().source_root)
