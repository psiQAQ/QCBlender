"""Build the complete portable tutorial, without an installer or private inputs.

Final media uses validation/agent/acceptance/tutorial-public-media.json, schema
qcblender.tutorial-public-media.v1. Record the exact tag and episodes keyed by
A01-A08, B01-B04 and S01-S06. Each has a Passed review with reviewer and
reviewed_at and a files mapping of relative paths to bytes, SHA-256 and license
(keys bytes, sha256 and license). Per episode supply <id>.mp4, <id>-clean.mp4,
<id>.srt and one or more stills/*.png, with lowercase file stems. Optional
projects/*.blend entries record project_review with reviewer, reviewed_at and
Passed sanitization, dependencies and cold_reopen. List matching .qcdata
members explicitly. Each scientific evidence attachment also identifies its
byte-identical public_source in the tutorial and retains its source license.
The local media root contains the uppercase episode
folders. The same verified ZIP can be supplied to candidate CI byte for byte.
"""
import argparse
from datetime import datetime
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
from tools.tutorial_course import COURSE_ENTRY, MEDIA_EPISODES, MEDIA_PREFIX, render_course
from tools.tutorial_dataset import included_files, load_dataset, verify_csv_inputs
from validation.agent.tools.verify_workspace import check_documents, human_resources

EXTRAS = 'validation/agent/acceptance/tutorial-public-extras.json'
CURRENT_TOPIC_COUNT = 18
SERIES_PREFIX = 'validation/shared/data/public/tutorial-series-v1/'
SERIES_MANIFEST = SERIES_PREFIX + 'manifest.json'
SERIES_GPL_FILES = {'ru-vdw/make_reference_xyz.py', 'da-endo-irc/rebuild_irc_xyz.py', 'COPYING-GPL'}
SERIES_REQUIRED = SERIES_GPL_FILES | {
    'README.md', 'LICENSE', 'ru-vdw/README.md', 'da-endo-irc/da-endo-irc-42.xyz',
    'p-nitroaniline/manifest.json', 'p-nitroaniline/p-nitroaniline.fchk', 'p-nitroaniline/p-nitroaniline.log',
}
MEDIA_MANIFEST = 'validation/agent/acceptance/tutorial-public-media.json'
QC_DATA_MEMBER = re.compile(r'manifest\.json|datasets/[0-9a-f]{64}/(?:manifest\.json|arrays/[0-9a-f]{64}\.npy|[^/]+\.vdb)')
QC_EVIDENCE_MEMBER = re.compile(r'datasets/[0-9a-f]{64}/evidence/([0-9a-f]{64})(\.[a-z0-9]+)')
PROJECT_FONT_NOTICES = {'projects/licenses/font-notices.md', 'projects/licenses/OFL-1.1.txt'}
RELEASE_ASSET_LIMIT = 2 * 1024 ** 3


def portable_member_name(name):
    if (not isinstance(name, str) or not name or '\\' in name
            or any(part in ('', '.', '..') or ntpath.isreserved(part) for part in name.split('/'))):
        raise ValueError(f'Nonportable tutorial member: {name!r}')
    return name


def manifest_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate tutorial manifest key: ' + key)
        result[key] = value
    return result


def series_tutorial_entries(read):
    """Accept only the explicit, licensed inventory for the versioned scientific series."""
    raw_manifest = read(SERIES_MANIFEST)
    manifest = json.loads(raw_manifest, object_pairs_hook=manifest_object)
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
        if any(re.search(r'\.(?:blend[0-9]*|qcdata)$', part, re.I) for part in name.split('/')):
            raise ValueError('Science input manifest cannot distribute Blender projects: ' + path)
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


def public_media_members(raw, version, *, public_sources=None):
    manifest = json.loads(raw, object_pairs_hook=manifest_object)
    episodes = manifest.get('episodes')
    if (manifest.get('schema') != 'qcblender.tutorial-public-media.v1'
            or manifest.get('tag') != 'v' + version or version == '0.1.0'
            or not isinstance(episodes, dict) or set(episodes) != MEDIA_EPISODES):
        raise ValueError('Tutorial media manifest must cover all 18 episodes for the exact new release tag')
    manifest_name = MEDIA_PREFIX + 'manifest.json'
    members = {manifest_name: dict(path=manifest_name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())}
    seen = {manifest_name.casefold()}
    sources = None
    for episode, entry in episodes.items():
        review = entry.get('review') if isinstance(entry, dict) else None
        if (not isinstance(review, dict) or review.get('status') != 'Passed' or not isinstance(review.get('reviewer'), str)
                or not review['reviewer'].strip() or not isinstance(review.get('reviewed_at'), str)):
            raise ValueError('Tutorial episode lacks final media review: ' + episode)
        datetime.fromisoformat(review['reviewed_at'])
        files = entry.get('files')
        stem = episode.lower()
        playback = {stem + '.mp4', stem + '-clean.mp4', stem + '.srt'}
        if not isinstance(files, dict) or not playback.issubset(files):
            raise ValueError('Tutorial episode lacks both reviewed videos or its subtitles: ' + episode)
        font_notices = PROJECT_FONT_NOTICES.intersection(files)
        if font_notices and (font_notices != PROJECT_FONT_NOTICES or not any(
                name.startswith('projects/') and name.endswith('.blend') for name in files)):
            raise ValueError('A project font notice needs the font credits, the full OFL and its editable project: ' + episode)
        stills = 0
        for relative, record in files.items():
            path = MEDIA_PREFIX + episode + '/' + portable_member_name(relative)
            if path.casefold() in seen:
                raise ValueError('Duplicate tutorial media member: ' + path)
            seen.add(path.casefold())
            folder, _, filename = relative.partition('/')
            evidence = None
            project = False
            license_id = 'CC-BY-4.0'
            if relative in playback:
                pass
            elif folder == 'stills' and '/' not in filename and filename.endswith('.png'):
                stills += 1
            elif folder == 'figures' and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*\.png', filename):
                pass
            elif relative in font_notices:
                license_id = 'OFL-1.1'
            elif folder == 'projects':
                parts = filename.split('/')
                sidecar = parts[0].removesuffix('.qcdata')
                project = len(parts) == 1 and filename.endswith('.blend')
                member = '/'.join(parts[1:])
                evidence = QC_EVIDENCE_MEMBER.fullmatch(member)
                if not project and not (parts[0].endswith('.qcdata') and f'projects/{sidecar}.blend' in files
                        and f'projects/{parts[0]}/manifest.json' in files
                        and (QC_DATA_MEMBER.fullmatch(member) or evidence)):
                    raise ValueError('Expected an editable project or its matching .qcdata file: ' + path)
            else:
                raise ValueError('Unexpected tutorial media member: ' + path)
            if evidence:
                if sources is None:
                    sources = public_sources() if public_sources else {}
                reference = record.get('public_source') if isinstance(record, dict) else None
                approved = sources.get(reference) if isinstance(reference, str) else None
                if (not approved or not approved.get('license') or not reference.startswith('shared/data/public/')
                        or Path(reference).suffix.lower() != evidence[2] or approved['sha256'] != evidence[1]
                        or record.get('sha256') != approved['sha256'] or record.get('bytes') != approved['bytes']):
                    raise ValueError('Project evidence must match a licensed input in this public tutorial: ' + path)
                license_id = approved['license']
            if (not isinstance(record, dict) or record.get('license') != license_id
                    or type(record.get('bytes')) is not int or record['bytes'] <= 0
                    or not isinstance(record.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', record['sha256'])):
                raise ValueError('Tutorial media member lacks identity or its approved license: ' + path)
            if project:
                approval = record.get('project_review')
                if (not isinstance(approval, dict)
                        or any(approval.get(key) != 'Passed' for key in ('sanitization', 'dependencies', 'cold_reopen'))
                        or not isinstance(approval.get('reviewer'), str) or not approval['reviewer'].strip()
                        or not isinstance(approval.get('reviewed_at'), str)):
                    raise ValueError('Editable project lacks its public sanitization, dependency or cold-reopen review: ' + path)
                datetime.fromisoformat(approval['reviewed_at'])
                if approval.get('embedded_fonts') and font_notices != PROJECT_FONT_NOTICES:
                    raise ValueError('Editable project with embedded fonts lacks its complete font notices: ' + path)
            members[path] = dict(path=path, bytes=record['bytes'], sha256=record['sha256'])
        if not stills:
            raise ValueError('Tutorial episode lacks a reviewed still: ' + episode)
    return members


def media_members(root, version):
    manifest = checked_path(root, MEDIA_MANIFEST)
    if not manifest.exists():
        return {}
    return public_media_members(manifest.read_bytes(), version, public_sources=lambda: project_public_inputs(root))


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


def project_public_inputs(root):
    """Use the tutorial package's verified input manifests for portable evidence files."""
    rows = included_files(load_dataset(root), root)
    approved = {'shared/data/public/' + name: entry for name, entry in rows.items()}
    others = {**supplemental_files(root), **candidate_tutorial_files(root)}
    approved.update((name.removeprefix('validation/'), entry) for name, entry in others.items() if entry.get('license'))
    return approved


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


def expected_tutorial_members(root, files=None):
    root = Path(root)
    if files is None:
        files, _ = inventory(root)
    expected = {name: file_record(path) for name, path in files.items()}
    version = extension_manifest(root)['version']
    media = media_members(root, version)
    if media:
        page = render_course(lambda name: checked_path(root, name).read_bytes(), media, files, version)
        expected[COURSE_ENTRY] = dict(path=COURSE_ENTRY, bytes=len(page), sha256=hashlib.sha256(page).hexdigest())
    expected.update(media)
    return expected


def build(output, stage, root=ROOT, *, media_root=None, approved_zip=None):
    root, output, stage = Path(root).resolve(), Path(output), Path(stage)
    files, _ = inventory(root)
    version = extension_manifest(root)['version']
    if output.name != f'qcblender-tutorial-{version}.zip':
        raise ValueError('Tutorial filename must match extension version')
    media = media_members(root, version)
    if media and (media_root is None) == (approved_zip is None):
        raise ValueError('Reviewed tutorial media requires exactly one of --media-root and --approved-zip')
    if not media and (media_root is not None or approved_zip is not None):
        raise ValueError('Media sources require the final tutorial media manifest in the release source')
    commit = source_identity(root)[0]
    stage.mkdir(parents=True, exist_ok=False)
    for name, path in files.items():
        destination = stage / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    if media:
        page = render_course(lambda name: checked_path(root, name).read_bytes(), media, files, version)
        (stage / COURSE_ENTRY).write_bytes(page)
    # Existing document validation also accepts legacy detached tutorials with installers.
    (stage / 'shared/install').mkdir()
    documents = check_documents(stage, require_images=True)
    verify_source_references(stage)
    members = {name: file_record(stage / name, stage) for name in files}
    if media:
        members[COURSE_ENTRY] = file_record(stage / COURSE_ENTRY, stage)
    members.update(media)
    output.parent.mkdir(parents=True, exist_ok=True)
    if approved_zip is not None:
        approved_zip = Path(approved_zip)
        if approved_zip.resolve() == output.resolve():
            verify_archive(output, members)
        else:
            target = output.open('xb')
            try:
                with target, approved_zip.open('rb') as source:
                    shutil.copyfileobj(source, target, length=1024 * 1024)
                verify_archive(output, members)
            except BaseException:
                output.unlink(missing_ok=True)
                raise
    else:
        media_sources = {}
        for name, record in media.items():
            if name == MEDIA_PREFIX + 'manifest.json':
                path = checked_path(root, MEDIA_MANIFEST)
            else:
                path = checked_path(media_root, name.removeprefix(MEDIA_PREFIX))
            media_sources[name] = verify_file(path, record)
        with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
            for name in sorted(members):
                if name in media_sources:
                    compressed = zipfile.ZIP_STORED if name.endswith(('.mp4', '.png')) else zipfile.ZIP_DEFLATED
                    archive.write(media_sources[name], name, compress_type=compressed)
                else:
                    archive.write(stage / name, name)
        verify_archive(output, members)
    if media and output.stat().st_size >= RELEASE_ASSET_LIMIT:
        raise ValueError('The complete tutorial ZIP must be smaller than the 2 GiB Release asset limit')
    return dict(status='Passed', source_commit=commit, package=file_record(output),
                members=members, documents=documents, human_execution='Not Run')


def verify_archive(path, members):
    with zipfile.ZipFile(path) as archive:
        if any((info.external_attr >> 16) & 0o170000 == 0o120000 for info in archive.infolist()):
            raise ValueError('Tutorial ZIP cannot contain symbolic links')
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != set(members):
            raise ValueError('Tutorial ZIP membership differs from exact inventory')
        for name, record in members.items():
            info = archive.getinfo(name)
            if info.file_size != record['bytes'] or info.flag_bits & 1:
                raise ValueError('Tutorial ZIP content differs: ' + name)
            # Streaming the complete member also verifies the ZIP CRC without a second pass.
            with archive.open(info) as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest != record['sha256']:
                raise ValueError('Tutorial ZIP content differs: ' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('output', 'stage', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--media-root', type=Path, help='Reviewed local episode folders A01 through S06')
    source.add_argument('--approved-zip', type=Path, help='Reuse a fully verified tutorial ZIP byte for byte')
    args = parser.parse_args()
    report = build(args.output, args.stage, media_root=args.media_root, approved_zip=args.approved_zip)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('status', 'package')}))


if __name__ == '__main__':
    main()
