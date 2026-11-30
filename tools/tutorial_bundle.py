"""Build the complete portable tutorial, without an installer or private inputs."""
import argparse
import hashlib
import json
import ntpath
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.local_inputs import checked_path, verify_file
from tools.package_identity import extension_manifest, file_record, source_identity
from tools.tutorial_dataset import included_files, load_dataset, verify_csv_inputs
from validation.agent.tools.verify_workspace import check_documents, human_resources

EXTRAS = 'validation/agent/acceptance/tutorial-public-extras.json'
CURRENT_TOPIC_COUNT = 18
SERIES_PREFIX = 'validation/shared/data/public/tutorial-series-v1/'
SERIES_MANIFEST = SERIES_PREFIX + 'manifest.json'
SERIES_GPL_FILES = {'ru-vdw/make_reference_xyz.py', 'ru-vdw/COPYING-GPL'}
SERIES_REQUIRED = SERIES_GPL_FILES | {
    'README.md', 'LICENSE', 'ru-vdw/README.md', 'p03-layout/P03-paper-and-cover.blend',
    'p-nitroaniline/p-nitroaniline.fchk', 'p-nitroaniline/p-nitroaniline.log',
}


def portable_member_name(name):
    if (not isinstance(name, str) or not name or '\\' in name
            or any(part in ('', '.', '..') or ntpath.isreserved(part) for part in name.split('/'))):
        raise ValueError(f'Nonportable tutorial member: {name!r}')
    return name


def series_tutorial_entries(read):
    """Accept only the explicit, licensed inventory for the versioned scientific series."""
    raw_manifest = read(SERIES_MANIFEST)
    manifest = json.loads(raw_manifest)
    files = manifest.get('files')
    if (manifest.get('schema') != 'qcblender.tutorial-series-inputs.v1'
            or manifest.get('license') != 'CC-BY-4.0'
            or not isinstance(manifest.get('attribution'), str) or not manifest['attribution'].strip()
            or not isinstance(files, dict) or not SERIES_REQUIRED.issubset(files)):
        raise ValueError('Tutorial series input manifest, attribution or required files are incomplete')
    entries = {SERIES_MANIFEST: dict(bytes=len(raw_manifest), sha256=hashlib.sha256(raw_manifest).hexdigest())}
    seen = {'manifest.json'}
    for name, record in files.items():
        path = SERIES_PREFIX + portable_member_name(name)
        if name.casefold() in seen:
            raise ValueError('Duplicate tutorial series input: ' + path)
        seen.add(name.casefold())
        license_id = 'GPL-3.0-or-later' if name in SERIES_GPL_FILES else 'CC-BY-4.0'
        if (not isinstance(record, dict) or record.get('license') != license_id
                or not isinstance(record.get('derivation'), str) or not record['derivation'].strip()
                or type(record.get('bytes')) is not int or record['bytes'] <= 0
                or not isinstance(record.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', record['sha256'])):
            raise ValueError('Tutorial series input lacks identity, derivation or its approved license: ' + path)
        raw = read(path)
        if len(raw) != record['bytes'] or hashlib.sha256(raw).hexdigest() != record['sha256']:
            raise ValueError('Tutorial series input content differs from the manifest: ' + path)
        entries[path] = record
    return entries


def supplemental_files(root, *, require_complete=True):
    record = json.loads((root / EXTRAS).read_text(encoding='utf-8'))
    if record.get('schema') != 'qcblender.tutorial-extras.v1' or set(record.get('groups', {})) != {'surface-projection', 'aicd'}:
        raise ValueError('Complete tutorial requires both scientific display groups')
    files = {}
    for name, group in record['groups'].items():
        if not require_complete and group.get('status') == 'Not Run':
            continue
        if group.get('status') != 'Passed' or not group.get('license_evidence') or not group.get('files'):
            raise ValueError(f"Tutorial public material blocked: {name}: {group.get('blocker', 'missing license evidence or files')}")
        for entry in group['license_evidence']:
            verify_file(checked_path(root, entry['path']), entry)
        for entry in group['files']:
            path = entry['path']
            if not path.startswith('validation/shared/data/public/scientific-displays/') or not entry.get('license'):
                raise ValueError('Supplemental input must have a public path and a recorded license: ' + path)
            verify_file(checked_path(root, path), entry)
            if path in files:
                raise ValueError('Duplicate supplemental input: ' + path)
            files[path] = entry
    return files


def candidate_tutorial_entries(read):
    """Verify the candidate-only analysis and ORCA inventory using source bytes."""
    def record(path, expected=None):
        raw = read(path)
        actual = dict(path=path, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        if expected is not None:
            if 'bytes' in expected and actual['bytes'] != expected['bytes']:
                raise ValueError('Validation input size mismatch: ' + path)
            if actual['sha256'] != expected['sha256']:
                raise ValueError('Validation input checksum mismatch: ' + path)
        return actual

    prefix = 'validation/shared/data/public/'
    analysis = prefix + 'analysis-v1/'
    manifest = json.loads(read(analysis + 'manifest.json'))
    if (manifest.get('schema') != 1 or manifest.get('dataset') != 'analysis-v1'
            or manifest.get('license') != 'CC-BY-4.0' or not manifest.get('files')):
        raise ValueError('Candidate analysis manifest or license is incomplete')
    input_path = manifest['input']['path']
    source = posixpath.normpath(analysis + input_path)
    if input_path.startswith('/') or '\\' in input_path or ':' in input_path or not source.startswith(prefix):
        raise ValueError('Candidate analysis input is outside public data')
    record(source, manifest['input'])
    files = {}
    for name, entry in manifest['files'].items():
        path = analysis + name
        record(path, entry)
        files[path] = dict(entry, license=manifest['license'])
    for name in ('manifest.json', 'README.md', 'LICENSE'):
        path = analysis + name
        files[path] = record(path)

    orca = prefix + 'orca-v1/'
    sources = json.loads(read(orca + 'sources.json'))
    license_files = {'BSD-3-Clause': 'LICENSE-cclib', 'MIT': 'LICENSE-RMG-Py'}
    if not isinstance(sources, list) or not sources:
        raise ValueError('Candidate ORCA source records are missing')
    names = {entry.get('filename') for entry in sources}
    if len(names) != len(sources):
        raise ValueError('Duplicate candidate ORCA source filename')
    for entry in sources:
        license_name = entry.get('license_file') or license_files.get(entry.get('license'))
        if not license_name or license_name not in names:
            raise ValueError('Candidate ORCA source license is incomplete')
        path = orca + entry['filename']
        record(path, entry)
        files[path] = entry
    path = orca + 'sources.json'
    files[path] = record(path)
    return files


def candidate_tutorial_files(root):
    def read(name):
        return checked_path(root, name).read_bytes()

    files = candidate_tutorial_entries(read)
    if checked_path(root, SERIES_MANIFEST).exists():
        files.update(series_tutorial_entries(read))
    return files


def verify_topic_coverage(names, count=CURRENT_TOPIC_COUNT):
    topics = [name for name in names if name.startswith('human/topics/')]
    numbering = [re.fullmatch(r'human/topics/([0-9]{2})(?:-[\w-]+)?\.md', name) for name in topics]
    if ('human/SOP.md' not in names or len(topics) != count
            or any(match is None for match in numbering)
            or {int(match[1]) for match in numbering} != set(range(1, count + 1))):
        raise ValueError(f'Tutorial must include the SOP and topics 01 through {count:02}')


def inventory(root=ROOT):
    root = Path(root).resolve()
    extra = supplemental_files(root)
    dataset = load_dataset(root)
    public = root / 'validation/shared/data/public'
    human_resources(root / 'validation/human')
    tracked = subprocess.check_output(['git', 'ls-files', '-z', '--', 'validation/human'], cwd=root).decode('utf-8').split('\0')
    files = {path.removeprefix('validation/'): root / path for path in tracked if path and not path.endswith('/.gitkeep')}
    verify_topic_coverage(files)
    for name, entry in included_files(dataset, root).items():
        path = checked_path(public, name)
        verify_file(path, entry)
        files['shared/data/public/' + name] = path
    for name in ('LICENSE', 'NOTICE.md', 'README.md', dataset['dataset_id'] + '/tutorial-samples.json'):
        files['shared/data/public/' + name] = checked_path(public, name)
    for name in extra:
        files[name.removeprefix('validation/')] = checked_path(root, name)
    for name in candidate_tutorial_files(root):
        files[name.removeprefix('validation/')] = checked_path(root, name)
    verify_csv_inputs(public, dataset)
    for name, path in files.items():
        checked_path(root, path.relative_to(root).as_posix())
        if not path.is_file():
            raise FileNotFoundError(path)
        if name.startswith('human/') and path.suffix == '.md':
            text = path.read_text(encoding='utf-8')
            if 'shared/data/local/' in text or 'shared/install/' in text:
                raise ValueError('Public tutorial still requires private data or a bundled installer: ' + name)
    return files, dataset


def verify_source_references(materials):
    """Check the exact input/log/tensor references carried by AICD declarations."""
    for path in (materials / 'shared/data/public').rglob('source.json'):
        record = json.loads(path.read_text(encoding='utf-8'))
        if record.get('format') != 'qcblender.aicd.source.v1':
            continue
        for entry in record['files'].values():
            target = checked_path(path.parent, entry['path'])
            if file_record(target)['sha256'] != entry['sha256']:
                raise ValueError('AICD companion identity differs: ' + str(target))


def build(output, stage, root=ROOT):
    root, output, stage = Path(root).resolve(), Path(output), Path(stage)
    files, dataset = inventory(root)
    version = extension_manifest(root)['version']
    if output.name != f'qcblender-tutorial-{version}.zip':
        raise ValueError('Tutorial filename must match extension version')
    stage.mkdir(parents=True, exist_ok=False)
    for name, path in files.items():
        destination = stage / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    # Existing document validation also accepts legacy detached tutorials with installers.
    (stage / 'shared/install').mkdir()
    documents = check_documents(stage, require_images=True)
    verify_source_references(stage)
    members = {name: file_record(stage / name, stage) for name in sorted(files)}
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            archive.write(stage / name, name)
    verify_archive(output, members)
    return dict(status='Passed', source_commit=source_identity(root)[0], package=file_record(output),
                members=members, documents=documents, human_execution='Not Run')


def verify_archive(path, members):
    with zipfile.ZipFile(path) as archive:
        if any((info.external_attr >> 16) & 0o170000 == 0o120000 for info in archive.infolist()):
            raise ValueError('Tutorial ZIP cannot contain symbolic links')
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != set(members):
            raise ValueError('Tutorial ZIP membership differs from exact inventory')
        for name, record in members.items():
            raw = archive.read(name)
            if len(raw) != record['bytes'] or hashlib.sha256(raw).hexdigest() != record['sha256']:
                raise ValueError('Tutorial ZIP content differs: ' + name)
        if archive.testzip() is not None:
            raise ValueError('Tutorial ZIP CRC failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'stage', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    report = build(args.output, args.stage)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('status', 'package')}))


if __name__ == '__main__':
    main()
