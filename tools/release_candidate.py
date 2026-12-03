"""Verify an exact CI candidate and optionally copy its assets to a draft Release."""

import argparse
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.public_reproduction import reproduction_members
from tools.tutorial_dataset import DELIVERY, FROZEN_MANIFEST, included_files
from tools.package_identity import GENERATED_NODE_ASSET_MEMBERS, dependency_identity


REQUIRED_REPORTS = frozenset({
    'stdlib', 'public-science', 'node-helpers', 'extension-install', 'node-assets',
    'cold-original', 'cold-moved', 'qualification', 'sample-package', 'reproduction',
})
REQUIRED_FILES = frozenset({'extension', 'samples', 'reproduction'})
PREVIEW_FILES = REQUIRED_FILES | {'tutorial', 'repository_index', 'public_manifest', 'public_checksums'}
PREVIEW_CHECKS = frozenset({'zip_install', 'remote_repository_install', 'mcp', 'computer_use',
                          'p01', 'cold_reopen', 'scientific_displays', 'tutorial_portability'})
GATES = ('license_review', 'independent_alpha_installation', 'public_release_approval')
# Published identity in validation/agent/acceptance/releases/v0.1.0/publication.json.
HISTORICAL_PREVIEW = ('bec0877d025d95a291e99efdbc09fdad9c423be6', 40341330234, 12659470998,
                      '020efb1652c7f1ed9309d032bfd454898db95a61ec099c5109f43ad037006642')
# Each entry has a separate maintainer decision for its two observed installations.
DUAL_INSTALL_PREVIEWS = (
    ('0.1.4', 'd28f1a7098521116e5376bb881122a0596529819', 46639178290, 15484297837,
     '9c2d8bd134824e57b960608b4db58b4eed3ec3267450d68df524ca6751af07b0',
     'e4e28b35ee6bc476b3111db6bc9d819156480aa4076eeb89e8f35f629554e416'),
    ('0.1.5', '975c94714a7e878eff841477005c41403baf4bcf', 46953197460, 15646440478,
     'b4975cae2a28722acb608df7e8f1bb0f5b41e54a47b386a967456e8e2c25e3e1',
     '40af98fc490357a3aa067c49d8702c04aac162e6356aefa6be9c001c3e3ab35a'),
)
SHA256 = re.compile(r'[0-9a-f]{64}')
GIT_SHA = re.compile(r'[0-9a-f]{40}')
VERSION = re.compile(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_name(value, *, root_file=False):
    require(isinstance(value, str) and value, 'Missing file path')
    path = PurePosixPath(value)
    require('\\' not in value and ':' not in value and not path.is_absolute(), 'Unsafe file path')
    require(all(part not in ('', '.', '..') for part in value.split('/')), 'Unsafe file path')
    require(not root_file or len(path.parts) == 1, 'Asset must be an artifact root file')
    return value


def digest_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def zip_members(archive):
    files = {}
    seen = set()
    for info in archive.infolist():
        name = info.filename[:-1] if info.is_dir() else info.filename
        safe_name(name)
        require(info.filename not in seen, 'Duplicate ZIP member: ' + info.filename)
        seen.add(info.filename)
        mode = info.external_attr >> 16
        require(mode & 0o170000 != 0o120000, 'ZIP symlink is not allowed: ' + name)
        require(not info.flag_bits & 1, 'Encrypted ZIP member: ' + name)
        if not info.is_dir():
            files[name] = info
    return files


def select_artifact(document, name, run_id):
    items = [item for item in document['artifacts'] if item['name'] == name]
    require(len(items) == 1, 'Expected exactly one candidate artifact')
    item = items[0]
    require(item.get('expired') is False, 'Candidate artifact is expired')
    require(isinstance(item.get('id'), int) and item['id'] > 0, 'Invalid artifact ID')
    if 'workflow_run' in item:
        require(str(item['workflow_run']['id']) == str(run_id), 'Artifact belongs to another run')
    return item


def verify_run(run, *, run_id, repository, commit, workflow_id):
    require(str(run.get('id')) == str(run_id), 'Candidate run ID mismatch')
    require(run.get('status') == 'completed' and run.get('conclusion') == 'success',
            'Candidate workflow did not complete successfully')
    require(run.get('head_sha') == commit, 'Candidate run head does not match tag')
    require(run.get('workflow_id') == workflow_id, 'Unexpected candidate workflow')
    require(run.get('event') in ('push', 'workflow_dispatch'), 'PR runs cannot be release candidates')
    require(run.get('repository', {}).get('full_name') == repository, 'Candidate repository mismatch')
    require(run.get('head_repository', {}).get('full_name') == repository,
            'Fork runs cannot be release candidates')


def verify_manifest(manifest, *, version, commit, product_tree, run_id):
    require(manifest.get('schema') in ('qcblender.release-candidate.v1', 'qcblender.release-candidate.v2'),
            'Unsupported candidate schema')
    preview = manifest['schema'].endswith('.v2')
    require(VERSION.fullmatch(version) is not None and manifest.get('version') == version,
            'Candidate version does not match tag source')
    require(manifest.get('channel') in (('alpha', 'preview') if preview else ('alpha',)), 'Expected Alpha candidate channel')
    require(manifest.get('source_commit') == commit, 'Candidate source commit mismatch')
    require(manifest.get('product_tree') == product_tree, 'Candidate product tree mismatch')
    require(str(manifest.get('candidate_run_id')) == str(run_id), 'Manifest candidate run mismatch')
    require(manifest.get('workflow') == 'extension-package.yml', 'Unexpected manifest workflow')
    expected_platform = {'os': 'windows', 'architecture': 'x64', 'blender': '5.1.1',
                         'python': '3.13', 'numpy': '2.3.4'}
    require(manifest.get('platform') == expected_platform, 'Unsupported candidate platform')
    expected_name = f'qcblender-candidate-{version}-{commit}'
    require(manifest.get('artifact_name') == expected_name, 'Candidate artifact name mismatch')
    require(isinstance(manifest.get('dependencies'), dict), 'Candidate dependency identity is missing')
    require(set(manifest.get('files', {})) == (PREVIEW_FILES if preview else REQUIRED_FILES), 'Candidate file roles are incomplete')
    require(set(manifest.get('reports', {})) == (REQUIRED_REPORTS | {'tutorial'} if preview else REQUIRED_REPORTS), 'Candidate reports are incomplete')
    paths = []
    for role, entry in manifest['files'].items():
        paths.append(safe_name(entry['path'], root_file=True))
        if role not in ('repository_index', 'public_manifest', 'public_checksums'):
            require(entry['path'].endswith('.zip'), 'Candidate asset must be a ZIP: ' + role)
    if preview:
        for role, name in {'tutorial': f'qcblender-tutorial-{version}.zip', 'repository_index': 'index.json',
                           'public_manifest': 'release-manifest.json', 'public_checksums': 'SHA256SUMS.txt'}.items():
            require(manifest['files'][role]['path'] == name, 'Unexpected preview asset name: ' + role)
    require(manifest['files']['extension']['path'] == f'qcblender-{version}.zip',
            'Extension asset name does not match manifest version')
    for key, entry in manifest['reports'].items():
        path = safe_name(entry['path'])
        require(path.startswith('reports/') and path.endswith('.json'), 'Invalid report path: ' + key)
        require(entry.get('status') == 'Passed', 'Technical report is not Passed: ' + key)
        paths.append(path)
    require(len(paths) == len(set(paths)), 'Candidate paths are not unique')
    for entry in list(manifest['files'].values()) + list(manifest['reports'].values()):
        require(type(entry.get('bytes')) is int and entry['bytes'] > 0, 'Invalid candidate file size')
        require(isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256']),
                'Invalid candidate file digest')
    for gate in GATES:
        require(manifest.get(gate, {}).get('status') in ('Passed', 'Failed', 'Not Run'),
                'Missing release gate: ' + gate)


def parse_checksums(text):
    checksums = {}
    for line in text.splitlines():
        if not line:
            continue
        require(len(line) > 66 and SHA256.fullmatch(line[:64]) and line[64:66] == '  ',
                'Invalid SHA256SUMS entry')
        name = safe_name(line[66:])
        require(name not in checksums, 'Duplicate SHA256SUMS entry')
        checksums[name] = line[:64]
    return checksums


def unpack_candidate(bundle, destination, *, version, commit, product_tree, run_id):
    with zipfile.ZipFile(bundle) as archive:
        members = zip_members(archive)
        preview = 'candidate-manifest.json' in members
        manifest_name = 'candidate-manifest.json' if preview else 'release-manifest.json'
        sums_name = 'CANDIDATE-SHA256SUMS.txt' if preview else 'SHA256SUMS.txt'
        require(manifest_name in members, 'Candidate manifest is missing')
        manifest = json.loads(archive.read(manifest_name))
        verify_manifest(manifest, version=version, commit=commit, product_tree=product_tree, run_id=run_id)
        require(preview == manifest['schema'].endswith('.v2'), 'Candidate filename/schema mismatch')
        entries = list(manifest['files'].values()) + list(manifest['reports'].values())
        expected = {entry['path'] for entry in entries} | {manifest_name, sums_name}
        require(set(members) == expected, 'Candidate bundle contains missing or unexpected members')
        require(all(any(name.startswith(info.filename) for name in expected)
                    for info in archive.infolist() if info.is_dir()), 'Unexpected bundle directory')
        sums = parse_checksums(archive.read(sums_name).decode('utf-8'))
        require(set(sums) == expected - {sums_name}, 'SHA256SUMS coverage is incomplete')
        for entry in entries:
            require(members[entry['path']].file_size == entry['bytes'], 'Candidate file size mismatch')
            require(sums[entry['path']] == entry['sha256'], 'Manifest/checksum digest mismatch')
        destination.mkdir(parents=True, exist_ok=True)
        for name, info in members.items():
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            require(target.resolve().is_relative_to(destination.resolve()), 'Extraction path escapes candidate directory')
            with archive.open(info) as source, target.open('wb') as output:
                shutil.copyfileobj(source, output, length=65536)
            if name in sums:
                require(digest_file(target) == sums[name], 'Candidate content digest mismatch: ' + name)
        verify_reports(manifest, destination)
        return manifest


def verify_reports(manifest, root):
    extension_sha = manifest['files']['extension']['sha256']
    for key, entry in manifest['reports'].items():
        report = json.loads((root / entry['path']).read_text(encoding='utf-8'))
        require(report.get('status') == 'Passed', 'Technical report failed: ' + key)
        require(report.get('source_commit') == manifest['source_commit'], 'Report source mismatch: ' + key)
        if 'candidate_sha256' in report:
            require(report['candidate_sha256'] == extension_sha, 'Report candidate mismatch: ' + key)
        if key in ('stdlib', 'public-science'):
            suite = 'stdlib' if key == 'stdlib' else 'public-core'
            require(report.get('suite') == suite and report.get('skipped') == 0 and
                    report.get('errors') == 0 and report.get('failures') == 0 and
                    type(report.get('tests')) is int and report['tests'] > 0,
                    'Required test qualification is incomplete: ' + key)
        if key in ('cold-original', 'cold-moved'):
            require(report.get('cold_open') == 'Passed', 'Cold-open qualification is incomplete')
        if key == 'qualification':
            require(report.get('sha256') == extension_sha, 'Qualification belongs to another ZIP')
            require(report.get('backend') == manifest.get('dependencies', {}).get('backend'),
                    'Qualification backend identity differs from candidate')
        if key in ('extension-install', 'node-assets', 'cold-original', 'cold-moved', 'reproduction'):
            require(report.get('candidate_sha256') == extension_sha, 'Report candidate mismatch: ' + key)
        if key == 'tutorial':
            require(report.get('package') == manifest['files']['tutorial'], 'Tutorial report package mismatch')


def verify_extension(path, source, dependencies):
    with zipfile.ZipFile(path) as archive:
        members = zip_members(archive)
        expected_python = {name for name in source if name.endswith('.py') and name.startswith('qcblender/')}
        actual_python = {name for name in members if name.endswith('.py')}
        require(actual_python == {name.removeprefix('qcblender/') for name in expected_python},
                'Extension Python inventory differs from tag')
        for name in expected_python:
            require(archive.read(name.removeprefix('qcblender/')) == source[name],
                    'Extension Python source differs from tag: ' + name)
        for name in ('dependencies.lock.json', 'science-sources.lock.json', 'LICENSE', 'THIRD_PARTY.md'):
            require(archive.read(name) == source[name], 'Extension source material differs from tag: ' + name)
        tracked = tomllib.loads(source['qcblender/blender_manifest.toml'].decode('utf-8'))
        packaged = tomllib.loads(archive.read('blender_manifest.toml').decode('utf-8'))
        require({key: value for key, value in packaged.items() if key != 'wheels'} ==
                {key: value for key, value in tracked.items() if key != 'wheels'},
                'Extension manifest differs from tag')
        backend = json.loads(archive.read('backend-wheel.json'))
        require(backend.get('source_lock') == 'science-sources.lock.json', 'Backend source lock is missing')
        expected_dependencies = dependency_identity(source['dependencies.lock.json'],
                                                    source['science-sources.lock.json'], backend)
        require(dependencies == expected_dependencies,
                'Candidate dependency identity differs from tag locks or bundled backend')
        wheels = json.loads(source['dependencies.lock.json'])['packages'] + [backend]
        expected_wheels = {'wheels/' + entry['filename'] for entry in wheels}
        expected_members = {name.removeprefix('qcblender/') for name in source if name.startswith('qcblender/')}
        expected_members |= {'dependencies.lock.json', 'science-sources.lock.json', 'LICENSE', 'THIRD_PARTY.md',
                             'backend-wheel.json'} | GENERATED_NODE_ASSET_MEMBERS | expected_wheels
        require(set(members) == expected_members, 'Extension contains missing or unexpected members')
        for name in source:
            if name.startswith('qcblender/') and not name.endswith(('.py', '/blender_manifest.toml')):
                require(archive.read(name.removeprefix('qcblender/')) == source[name],
                        'Extension source asset differs from tag: ' + name)
        require({name for name in members if name.endswith('.whl')} == expected_wheels,
                'Extension wheel inventory differs from locks')
        require(set(packaged['wheels']) == {'./' + name for name in expected_wheels},
                'Extension manifest wheel list differs from locks')
        for entry in wheels:
            require(hashlib.sha256(archive.read('wheels/' + entry['filename'])).hexdigest() == entry['sha256'],
                    'Extension wheel checksum mismatch: ' + entry['filename'])
        with zipfile.ZipFile(io.BytesIO(archive.read('wheels/' + backend['filename']))) as wheel:
            names = zip_members(wheel)
            require('gbasis/QCBLENDER_BUILD.md' in names, 'Backend build notice is missing')
            require(not any(name.endswith(('.pyd', '.dll', '.so', '/libcint.py')) for name in names),
                    'Unexpected native GBasis component')


def verify_release_gates(record, manifest, artifact_id, evidence_root):
    identity = {
        'schema': 'qcblender.release-gates.v1',
        'candidate_run_id': manifest['candidate_run_id'],
        'artifact_id': artifact_id,
        'source_commit': manifest['source_commit'],
        'extension_sha256': manifest['files']['extension']['sha256'],
    }
    require(all(record.get(key) == value for key, value in identity.items()), 'Release gate identity mismatch')
    keys = GATES + (('agent_preview_installation',) if manifest['schema'].endswith('.v2') else ())
    for key in keys:
        gate = record.get(key, {})
        require(gate.get('status') in ('Passed', 'Failed', 'Not Run'), 'Missing release gate result: ' + key)
        if gate['status'] == 'Passed':
            require(isinstance(gate.get('reviewer'), str) and gate['reviewer'].strip(),
                    'Passed gate has no actual reviewer: ' + key)
            require(isinstance(gate.get('notes'), str) and gate['notes'].strip(),
                    'Passed gate has no review notes: ' + key)
            require(isinstance(gate.get('reviewed_at'), str), 'Passed gate has no review date: ' + key)
            datetime.fromisoformat(gate['reviewed_at'])
            require(isinstance(gate.get('evidence'), list) and gate['evidence'],
                    'Passed gate has no evidence: ' + key)
            for entry in gate['evidence']:
                path = (evidence_root / safe_name(entry['path'])).resolve(strict=True)
                require(path.is_relative_to(evidence_root.resolve()), 'Gate evidence escapes its record directory')
                require(SHA256.fullmatch(entry['sha256']) and digest_file(path) == entry['sha256'],
                        'Gate evidence checksum mismatch: ' + key)
            if key == 'agent_preview_installation':
                require(set(gate.get('checks', {})) == PREVIEW_CHECKS and
                        all(value == 'Passed' for value in gate['checks'].values()),
                        'Agent preview installation lacks required actual checks')
    return {key: record[key] for key in keys}


def preview_publication_blocker(manifest, artifact_id, gates, *, tutorial_media_ready=True):
    version = manifest['version']
    if (manifest['schema'] != 'qcblender.release-candidate.v2'
            or not re.fullmatch(r'0\.1\.(?:0|[1-9][0-9]*)', version)):
        return 'Preview publication requires a v2 Alpha candidate in the 0.1.x series'
    historical = version == '0.1.0'
    identity = (manifest['source_commit'], manifest['candidate_run_id'], artifact_id,
                manifest['files']['extension']['sha256'])
    if historical and identity != HISTORICAL_PREVIEW:
        return 'v0.1.0 is reserved for its original published candidate'
    dual_install = (version, *identity, manifest['files']['tutorial']['sha256']) in DUAL_INSTALL_PREVIEWS
    for key in (*GATES, 'agent_preview_installation'):
        status = gates.get(key, {}).get('status')
        if status == 'Passed':
            continue
        if key == 'independent_alpha_installation' and status == 'Not Run' and (historical or dual_install):
            continue
        return 'Preview publication requires Passed ' + key
    if not historical and not tutorial_media_ready:
        return 'Preview publication requires the final reviewed media for all 18 tutorial episodes'
    return None


def verify_preview_materials(manifest, root, source):
    from tools.repository_index import verify_index
    from tools.tutorial_bundle import (CURRENT_TOPIC_COUNT, EXTRAS, MEDIA_MANIFEST, SERIES_MANIFEST,
                                       candidate_tutorial_entries, public_media_members, series_tutorial_entries,
                                       verify_archive, verify_topic_coverage)
    from tools.tutorial_course import COURSE_ENTRY, render_course
    from validation.agent.tools.verify_workspace import human_file_kind
    tracked = tomllib.loads(source['qcblender/blender_manifest.toml'].decode('utf-8'))
    verify_index(json.loads((root / 'index.json').read_text(encoding='utf-8')), tracked, manifest['files']['extension'])
    public = json.loads((root / 'release-manifest.json').read_text(encoding='utf-8'))
    require(public.get('schema') == 'qcblender.release.v1', 'Unsupported public release manifest')
    for key in ('version', 'channel', 'source_commit', 'product_tree', 'candidate_run_id', 'workflow',
                'artifact_name', 'platform', 'dependencies'):
        require(public.get(key) == manifest[key], 'Public release identity differs: ' + key)
    expected_files = {key: manifest['files'][key] for key in ('extension', 'tutorial', 'repository_index')}
    require(public.get('files') == expected_files, 'Public release asset inventory differs')
    sums = parse_checksums((root / 'SHA256SUMS.txt').read_text(encoding='ascii'))
    expected_sums = {entry['path']: entry['sha256'] for entry in expected_files.values()}
    expected_sums['release-manifest.json'] = manifest['files']['public_manifest']['sha256']
    require(sums == expected_sums, 'Public checksums must cover exactly the public assets')
    _, _, _, selected = tutorial_source(source)
    require(selected is not None, 'Preview requires the current tutorial dataset')
    approved_inputs = {'shared/data/public/' + name: row for name, row in included_files(selected, root).items()}
    names = set(approved_inputs)
    names |= {'shared/data/public/' + name for name in ('LICENSE', 'NOTICE.md', 'README.md',
               selected['dataset_id'] + '/tutorial-samples.json')}
    for name in source:
        if name.startswith('validation/human/'):
            relative = name.removeprefix('validation/human/')
            if human_file_kind(relative) != 'placeholder':
                names.add('human/' + relative)
    historical = manifest['version'] == '0.1.0'
    verify_topic_coverage(names, 12 if historical else CURRENT_TOPIC_COUNT)
    extras = json.loads(source[EXTRAS])
    require(extras.get('schema') == 'qcblender.tutorial-extras.v1' and
            set(extras.get('groups', {})) == {'surface-projection', 'aicd'}, 'Missing tutorial extras')
    for group in extras['groups'].values():
        require(group.get('status') == 'Passed' and group.get('license_evidence') and group.get('files'),
                'Unresolved tutorial redistribution basis')
        for entry in group['license_evidence'] + group['files']:
            raw = source[safe_name(entry['path'])]
            require(len(raw) == entry['bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256'],
                    'Tutorial supplemental source identity differs')
        for entry in group['files']:
            require(entry['path'].startswith('validation/shared/data/public/scientific-displays/') and entry.get('license'),
                    'Unexpected supplemental tutorial path or license')
            names.add(entry['path'].removeprefix('validation/'))
            approved_inputs[entry['path'].removeprefix('validation/')] = entry
    if not historical:
        supplemental = candidate_tutorial_entries(source.__getitem__)
        if SERIES_MANIFEST in source:
            supplemental.update(series_tutorial_entries(source.__getitem__))
        for name, entry in supplemental.items():
            names.add(name.removeprefix('validation/'))
            if entry.get('license'):
                approved_inputs[name.removeprefix('validation/')] = entry
    members = {}
    for name in names:
        raw = source['validation/' + name]
        members[name] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    if not historical and MEDIA_MANIFEST in source:
        media = public_media_members(source[MEDIA_MANIFEST], manifest['version'], public_sources=lambda: approved_inputs)
        page = render_course(source.__getitem__, media, members, manifest['version'])
        members[COURSE_ENTRY] = dict(bytes=len(page), sha256=hashlib.sha256(page).hexdigest())
        members.update(media)
        require(public.get('tutorial_entry') == COURSE_ENTRY, 'Public offline tutorial entry differs from the verified ZIP')
    else:
        require('tutorial_entry' not in public, 'Public offline tutorial entry requires the final media')
    verify_archive(root / manifest['files']['tutorial']['path'], members)


def tutorial_source(source):
    """Select tag-owned sample records; never substitute the working checkout."""
    delivery = json.loads(source[DELIVERY])
    schema = delivery.get('schema', 1)
    require(schema in (1, 2), 'Unknown tutorial delivery schema')
    if schema == 1:
        return json.loads(source[FROZEN_MANIFEST]), source[FROZEN_MANIFEST], delivery['package'], None
    dataset_id = delivery['dataset_id']
    name = safe_name(delivery['manifest']['path'])
    require(dataset_id != 'legacy-v2' and name.startswith(
        'validation/shared/data/public/' + dataset_id + '/'),
        'Current tutorial manifest is outside its versioned public directory')
    raw = source[name]
    require(len(raw) == delivery['manifest']['bytes'] and
            hashlib.sha256(raw).hexdigest() == delivery['manifest']['sha256'],
            'Current tutorial manifest identity differs from tag delivery record')
    legacy = delivery['legacy_dataset']
    require(legacy['dataset_id'] == 'legacy-v2' and legacy['manifest']['path'] == FROZEN_MANIFEST,
            'Legacy tutorial dataset must retain its frozen identity')
    old_raw = source[FROZEN_MANIFEST]
    require(len(old_raw) == legacy['manifest']['bytes'] and
            hashlib.sha256(old_raw).hexdigest() == legacy['manifest']['sha256'],
            'Legacy tutorial manifest identity differs from tag delivery record')
    historical = json.loads(old_raw)
    samples = json.loads(raw)
    restricted = {row['sha256'] for records in (historical['files'], samples['files'])
                  for row in records.values() if row['distribution'] != 'included'}
    selected = dict(dataset_id=dataset_id, legacy=False, manifest=samples, restricted_sha256=restricted)
    return samples, raw, delivery['package'], selected


def verify_public_materials(manifest, root, source):
    samples, raw_manifest, delivery, selected = tutorial_source(source)
    sample_entry = manifest['files']['samples']
    require(all(sample_entry[key] == delivery[key] for key in ('bytes', 'sha256')),
            'Public sample package differs from tag delivery record')
    included = (included_files(selected, root) if selected else
                {entry['archive_path']: entry for entry in samples['files'].values()
                 if entry['distribution'] == 'included'})
    with zipfile.ZipFile(root / sample_entry['path']) as archive:
        members = zip_members(archive)
        require(set(members) == set(included) | {'LICENSE', 'NOTICE.md', 'tutorial-samples.json'},
                'Public sample ZIP has unlisted inputs')
        require(archive.read('tutorial-samples.json') == raw_manifest,
                'Public sample source manifest differs from tag')
        for name, entry in included.items():
            raw = archive.read(name)
            require(entry['license'] == 'CC-BY-4.0' and len(raw) == entry['bytes'] and
                    hashlib.sha256(raw).hexdigest() == entry['sha256'],
                    'Public input license or digest mismatch: ' + name)
    p01_sources = ({samples['files'][sid]['sha256'] for sid in samples['cases']['C01']['files']
                    if samples['files'][sid]['archive_path'].endswith('.fchk')
                    and samples['files'][sid]['archive_path'] in included} if selected else
                   {samples['files']['P01-o2-uhf']['sha256']})
    reproduction = json.loads((root / manifest['reports']['reproduction']['path']).read_text(encoding='utf-8'))
    require(reproduction.get('cold_open') == 'Passed' and reproduction.get('portable_saved') is True and
            reproduction.get('source_sha256') in p01_sources,
            'Public reproduction lacks its P01 identity or portable cold-open check')
    with zipfile.ZipFile(root / manifest['files']['reproduction']['path']) as archive:
        members = zip_members(archive)
        reproduction_members(archive.open, members, included.values())


class GitSource:
    def __init__(self, root):
        self.root = root

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root).strip()

    def read(self, commit, path):
        return subprocess.check_output(['git', 'show', commit + ':' + path], cwd=self.root)

    def snapshot(self, tag, default_branch):
        require(re.fullmatch(r'v' + VERSION.pattern, tag) is not None, 'Invalid Alpha release tag')
        require(self.git('cat-file', '-t', 'refs/tags/' + tag) == b'tag', 'Release tag must be annotated')
        tag_headers = self.git('cat-file', '-p', 'refs/tags/' + tag).split(b'\n\n', 1)[0].splitlines()
        require(b'type commit' in tag_headers, 'Annotated release tag must point directly to a commit')
        commit = self.git('rev-list', '-n', '1', 'refs/tags/' + tag).decode('ascii')
        require(GIT_SHA.fullmatch(commit), 'Invalid tag commit')
        ancestry = subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'origin/' + default_branch],
                                  cwd=self.root, check=False, capture_output=True)
        require(ancestry.returncode == 0, 'Release tag is not reachable from the default branch')
        product_tree = self.git('rev-parse', commit + ':qcblender').decode('ascii')
        names = self.git('ls-tree', '-r', '--name-only', '-z', commit, '--', 'qcblender').split(b'\0')
        paths = [name.decode('utf-8') for name in names if name]
        paths += ['qcblender/blender_manifest.toml', 'dependencies.lock.json', 'science-sources.lock.json',
                  'LICENSE', 'THIRD_PARTY.md', 'validation/agent/v1-acceptance/tutorial-samples.json',
                  'validation/agent/acceptance/tutorial-sample-delivery.json']
        migrated = {
            'validation/agent/v1-acceptance/tutorial-samples.json': 'docs/v1-acceptance/tutorial-samples.json',
            'validation/agent/acceptance/tutorial-sample-delivery.json': 'docs/acceptance/tutorial-sample-delivery.json',
        }
        # Historical tags retain their original tree; callers use the current keys.
        recorded = self.git('ls-tree', '-r', '--name-only', '-z', commit, '--',
                            *migrated, *migrated.values()).split(b'\0')
        recorded = {name.decode('utf-8') for name in recorded if name}
        source = {}
        for path in paths:
            original = path
            if path in migrated:
                require(path in recorded or migrated[path] in recorded,
                        'Release tag is missing source record: ' + path)
                if path not in recorded:
                    original = migrated[path]
            source[path] = self.read(commit, original)
        version = tomllib.loads(source['qcblender/blender_manifest.toml'].decode('utf-8'))['version']
        require(tag == 'v' + version, 'Release tag does not match manifest version')
        delivery = json.loads(source[DELIVERY])
        if delivery.get('schema', 1) == 2:
            manifest_path = safe_name(delivery['manifest']['path'])
            dataset_id = delivery['dataset_id']
            require(manifest_path.startswith('validation/shared/data/public/' + dataset_id + '/'),
                    'Current tutorial manifest is outside its versioned public directory')
            source[manifest_path] = self.read(commit, manifest_path)
        tutorial_source(source)
        from tools.tutorial_bundle import (EXTRAS, MEDIA_MANIFEST, SERIES_MANIFEST, candidate_tutorial_entries,
                                           series_tutorial_entries)
        from tools.tutorial_course import COURSE_SOURCES
        extra_names = self.git('ls-tree', '-r', '--name-only', '-z', commit, '--',
                              'validation/human', EXTRAS, SERIES_MANIFEST, MEDIA_MANIFEST).split(b'\0')
        extra_names = {name.decode('utf-8') for name in extra_names if name}
        if EXTRAS in extra_names:
            source[EXTRAS] = self.read(commit, EXTRAS)
            _, _, _, selected = tutorial_source(source)
            require(selected is not None, 'Preview requires a versioned public dataset')
            extra_names.update('validation/shared/data/public/' + name for name in included_files(selected, self.root))
            extra_names.update('validation/shared/data/public/' + name for name in ('LICENSE', 'NOTICE.md', 'README.md'))
            for group in json.loads(source[EXTRAS])['groups'].values():
                extra_names.update(safe_name(entry['path']) for entry in group['files'] + group['license_evidence'])
            if version != '0.1.0' and MEDIA_MANIFEST in extra_names:
                extra_names.update(COURSE_SOURCES)
            for name in sorted(extra_names):
                source[name] = self.read(commit, name)
            if version != '0.1.0':
                def read_owned(name):
                    name = safe_name(name)
                    if name not in source:
                        source[name] = self.read(commit, name)
                    return source[name]

                candidate_tutorial_entries(read_owned)
                if SERIES_MANIFEST in source:
                    series_tutorial_entries(read_owned)
        return version, commit, product_tree, source


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        redirected = super().redirect_request(request, response, code, message, headers, new_url)
        require(urllib.parse.urlsplit(new_url).scheme == 'https', 'Artifact redirect must use HTTPS')
        if redirected and urllib.parse.urlsplit(request.full_url).hostname != urllib.parse.urlsplit(new_url).hostname:
            redirected.remove_header('Authorization')
        return redirected


class GitHub:
    def __init__(self, repository, token):
        require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository), 'Invalid repository')
        require(token, 'GH_TOKEN is required')
        self.repository = repository
        self.token = token
        self.opener = urllib.request.build_opener(SafeRedirect())

    def request(self, path, *, method='GET', body=None, headers=None):
        url = 'https://api.github.com/repos/' + self.repository + '/' + path
        values = {'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + self.token,
                  'User-Agent': 'QCBlender-release'}
        values.update(headers or {})
        request = urllib.request.Request(url, data=body, method=method, headers=values)
        return self.opener.open(request, timeout=60)

    def get_json(self, path):
        with self.request(path) as response:
            return json.load(response)

    def all_artifacts(self, run_id):
        items = []
        page = 1
        while True:
            current = self.get_json(f'actions/runs/{run_id}/artifacts?per_page=100&page={page}')['artifacts']
            items.extend(current)
            if len(current) < 100:
                return {'artifacts': items}
            page += 1

    def download(self, artifact_id, target):
        with self.request(f'actions/artifacts/{artifact_id}/zip') as response, target.open('wb') as output:
            shutil.copyfileobj(response, output, length=65536)

    def existing_release(self, tag):
        matches = []
        page = 1
        while True:
            items = self.get_json(f'releases?per_page=100&page={page}')
            matches.extend(item for item in items if item['tag_name'] == tag)
            if len(items) < 100:
                require(len(matches) <= 1, 'Multiple Releases exist for tag')
                return matches[0] if matches else None
            page += 1

    def verify_remote_tag(self, tag, commit):
        reference = self.get_json('git/ref/tags/' + tag)
        require(reference.get('object', {}).get('type') == 'tag', 'Remote tag is no longer annotated')
        annotated = self.get_json('git/tags/' + reference['object']['sha'])
        require(annotated.get('object', {}).get('type') == 'commit' and
                annotated['object']['sha'] == commit, 'Remote release tag moved after verification')

    def create_draft(self, tag, version, notes):
        body = json.dumps({'tag_name': tag, 'name': f'QCBlender {version} Alpha Preview', 'draft': True,
                           'prerelease': True, 'make_latest': 'false', 'body': notes}).encode('utf-8')
        with self.request('releases', method='POST', body=body, headers={'Content-Type': 'application/json'}) as response:
            return json.load(response)

    def upload(self, release, path):
        base = release['upload_url'].split('{', 1)[0]
        parsed = urllib.parse.urlsplit(base)
        require(parsed.scheme == 'https' and parsed.hostname == 'uploads.github.com' and
                parsed.port in (None, 443) and not parsed.username, 'Unexpected asset upload URL')
        url = base + '?' + urllib.parse.urlencode({'name': path.name})
        def chunks():
            with path.open('rb') as stream:
                while block := stream.read(65536):
                    yield block
        request = urllib.request.Request(url, data=chunks(), method='POST', headers={
            'Authorization': 'Bearer ' + self.token, 'User-Agent': 'QCBlender-release',
            'Content-Type': 'application/octet-stream', 'Content-Length': str(path.stat().st_size),
        })
        with self.opener.open(request, timeout=60) as response:
            return json.load(response)

    def publish_preview(self, release_id, assets):
        release = self.get_json(f'releases/{release_id}')
        expected = {path.name: path for path in assets}
        require({entry['name'] for entry in release['assets']} == set(expected), 'Remote asset set differs')
        for entry in release['assets']:
            path = expected[entry['name']]
            with self.request(f"releases/assets/{entry['id']}", headers={'Accept': 'application/octet-stream'}) as stream:
                digest = hashlib.sha256()
                size = 0
                while block := stream.read(65536):
                    digest.update(block)
                    size += len(block)
            require(size == path.stat().st_size and digest.hexdigest() == digest_file(path),
                    'Downloaded Release bytes differ: ' + path.name)
        if release['draft']:
            with self.request(f'releases/{release_id}', method='PATCH',
                              body=json.dumps(dict(draft=False, prerelease=True, make_latest='false')).encode('utf-8'),
                              headers={'Content-Type': 'application/json'}) as response:
                release = json.load(response)
        require(release.get('draft') is False and release.get('prerelease') is True, 'Preview publication failed')
        return dict(status='Published', release_id=release_id, url=release['html_url'], remote_bytes='Passed')


def fetch_draft_tutorial(client, *, version, commit, output_dir, members):
    from tools.tutorial_bundle import RELEASE_ASSET_LIMIT, verify_archive

    require(re.fullmatch(r'0\.1\.[1-9][0-9]*', version) is not None, 'Draft tutorial lookup requires a new Alpha preview version')
    tag = 'v' + version
    require(GIT_SHA.fullmatch(commit) is not None, 'Invalid tutorial source commit')
    client.verify_remote_tag(tag, commit)
    release = client.existing_release(tag)
    require(release is not None and release.get('tag_name') == tag
            and release.get('draft') is True and release.get('prerelease') is True,
            'Expected the exact tutorial tag at a draft Alpha prerelease')
    filename = f'qcblender-tutorial-{version}.zip'
    matches = [asset for asset in release['assets'] if asset.get('name') == filename]
    require(len(matches) == 1, 'Expected one matching tutorial ZIP on the approved draft')
    asset = matches[0]
    digest = asset.get('digest')
    require(asset.get('state') == 'uploaded' and type(asset.get('id')) is int and asset['id'] > 0
            and type(asset.get('size')) is int and 0 < asset['size'] < RELEASE_ASSET_LIMIT
            and isinstance(digest, str) and re.fullmatch(r'sha256:[0-9a-f]{64}', digest),
            'Draft tutorial asset identity is incomplete')
    output = output_dir / filename
    output_dir.mkdir(parents=True, exist_ok=True)
    require(not output.exists(), 'Draft tutorial output already exists')
    pending = output.with_suffix('.zip.partial')
    target = pending.open('xb')
    try:
        with target:
            hashed = hashlib.sha256()
            size = 0
            with client.request(f"releases/assets/{asset['id']}", headers={'Accept': 'application/octet-stream'}) as source:
                while block := source.read(1024 * 1024):
                    size += len(block)
                    require(size <= asset['size'], 'Draft tutorial download exceeds its recorded size')
                    target.write(block)
                    hashed.update(block)
            require(size == asset['size'] and 'sha256:' + hashed.hexdigest() == digest,
                    'Draft tutorial download differs from the authenticated asset')
        verify_archive(pending, members)
        client.verify_remote_tag(tag, commit)
        pending.rename(output)
    except BaseException:
        pending.unlink(missing_ok=True)
        raise
    return output


def fetch_draft_tutorial_main():
    from tools.package_identity import extension_manifest, source_identity
    from tools.tutorial_bundle import MEDIA_MANIFEST, expected_tutorial_members

    parser = argparse.ArgumentParser(prog='release_candidate.py fetch-draft-tutorial')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[2:])
    require(os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch',
            'Draft tutorial access requires an explicit candidate dispatch')
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
    require(event.get('inputs', {}).get('approved_tutorial') in (True, 'true'),
            'The candidate dispatch did not request the approved tutorial')
    repository = os.environ['GITHUB_REPOSITORY']
    require(event['repository']['full_name'] == repository
            and os.environ['GITHUB_REF'] == 'refs/heads/' + event['repository']['default_branch'],
            'Draft tutorial lookup must use the default branch of the same repository')
    require((ROOT / MEDIA_MANIFEST).is_file(), 'No final public tutorial media manifest is recorded in the source')
    commit, _ = source_identity(ROOT)
    require(commit == os.environ['GITHUB_SHA'], 'Draft tutorial source differs from the candidate commit')
    version = extension_manifest(ROOT)['version']
    members = expected_tutorial_members(ROOT)
    path = fetch_draft_tutorial(GitHub(repository, os.environ.get('GH_TOKEN', '')),
                                version=version, commit=commit, output_dir=args.output_dir, members=members)
    print(json.dumps({'status': 'Passed', 'source_commit': commit, 'tutorial_sha256': digest_file(path)}))


def promote_draft(client, tag, version, assets, notes):
    release = client.existing_release(tag)
    if release is None:
        release = client.create_draft(tag, version, notes)
    require(release.get('tag_name') == tag and release.get('prerelease') is True,
            'Existing Release has a different identity or channel')
    expected = {path.name: 'sha256:' + digest_file(path) for path in assets}
    existing = {entry['name']: entry for entry in release.get('assets', [])}
    require(len(existing) == len(release.get('assets', [])), 'Duplicate Release asset names')
    require(set(existing) <= set(expected), 'Unexpected Release asset')
    for name, asset in existing.items():
        require(asset.get('digest') == expected[name] and asset.get('state') == 'uploaded',
                'Existing Release asset digest or upload state differs: ' + name)
    if release.get('draft') is False:
        require(set(existing) == set(expected), 'Published Release is incomplete; it cannot be changed')
        return {'status': 'Already Published', 'release_id': release['id']}
    require(release.get('draft') is True, 'Unexpected Release draft state')
    for path in assets:
        if path.name not in existing:
            asset = client.upload(release, path)
            require(asset.get('name') == path.name and asset.get('digest') == expected[path.name] and
                    asset.get('state') == 'uploaded', 'Uploaded asset digest mismatch: ' + path.name)
    return {'status': 'Draft', 'release_id': release['id']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', required=True)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--candidate-run-id', required=True, type=int)
    parser.add_argument('--default-branch', default='main')
    parser.add_argument('--workflow-ref', required=True)
    parser.add_argument('--output-dir', type=Path, default=Path('outputs/release-verification'))
    parser.add_argument('--gates-record', type=Path)
    parser.add_argument('--notes-file', type=Path)
    parser.add_argument('--require-draft-ready', action='store_true')
    parser.add_argument('--create-draft', action='store_true', help='Explicitly write a draft; never publish it')
    parser.add_argument('--publish-preview', action='store_true')
    parser.add_argument('--require-preview-ready', action='store_true')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report_path = args.output_dir / 'verification.json'
    report_path.write_text(json.dumps({'status': 'Failed', 'scope': 'Release verification',
                                      'tag': args.tag, 'candidate_run_id': args.candidate_run_id,
                                      'error': 'Verification has not completed'}) + '\n', encoding='utf-8')
    require(args.workflow_ref == 'refs/heads/' + args.default_branch, 'Release workflow must run from default branch')
    require(args.candidate_run_id > 0, 'Invalid candidate run ID')
    root = Path(__file__).resolve().parents[1]
    git = GitSource(root)
    version, commit, product_tree, source = git.snapshot(args.tag, args.default_branch)
    client = GitHub(args.repository, os.environ.get('GH_TOKEN', ''))
    workflow = client.get_json('actions/workflows/extension-package.yml')
    require(workflow.get('path') == '.github/workflows/extension-package.yml', 'Unexpected workflow path')
    run = client.get_json(f'actions/runs/{args.candidate_run_id}')
    verify_run(run, run_id=args.candidate_run_id, repository=args.repository, commit=commit,
               workflow_id=workflow['id'])
    name = f'qcblender-candidate-{version}-{commit}'
    artifact = select_artifact(client.all_artifacts(args.candidate_run_id), name, args.candidate_run_id)
    bundle = args.output_dir / 'candidate-bundle.zip'
    client.download(artifact['id'], bundle)
    unpacked = args.output_dir / 'candidate'
    manifest = unpack_candidate(bundle, unpacked, version=version, commit=commit,
                                product_tree=product_tree, run_id=args.candidate_run_id)
    verify_extension(unpacked / manifest['files']['extension']['path'], source, manifest.get('dependencies'))
    verify_public_materials(manifest, unpacked, source)
    preview = manifest['schema'].endswith('.v2')
    if preview:
        verify_preview_materials(manifest, unpacked, source)
    gates = {key: manifest[key] for key in GATES}
    if args.gates_record:
        require(args.gates_record.resolve(strict=True).is_relative_to(root),
                'Release gate record must be inside the checkout')
        record = json.loads(args.gates_record.read_text(encoding='utf-8'))
        gates = verify_release_gates(record, manifest, artifact['id'], args.gates_record.parent)
    draft_ready = args.gates_record is not None and gates['license_review']['status'] == 'Passed'
    from tools.tutorial_bundle import MEDIA_MANIFEST, SERIES_MANIFEST
    preview_blocker = (preview_publication_blocker(
        manifest, artifact['id'], gates, tutorial_media_ready=SERIES_MANIFEST not in source or MEDIA_MANIFEST in source)
        if args.gates_record is not None else 'Verified release gate record is required')
    preview_ready = preview_blocker is None
    roles = ('extension', 'tutorial', 'repository_index') if preview else sorted(REQUIRED_FILES)
    assets = [unpacked / manifest['files'][role]['path'] for role in roles]
    assets += [unpacked / 'release-manifest.json', unpacked / 'SHA256SUMS.txt']
    report = {'status': 'Passed', 'scope': 'Exact candidate technical verification',
              'schema': 'qcblender.release-verification.v1', 'source_commit': commit,
              'product_tree': product_tree, 'tag': args.tag,
              'candidate_run_id': args.candidate_run_id, 'artifact_id': artifact['id'],
              'extension_sha256': manifest['files']['extension']['sha256'],
              'assets': {path.name: {'bytes': path.stat().st_size, 'sha256': digest_file(path)} for path in assets},
              'dry_run': not (args.create_draft or args.publish_preview), 'draft_readiness': 'Passed' if draft_ready else 'Failed',
              'preview_readiness': 'Passed' if preview_ready else 'Failed',
              'draft_blocker': None if draft_ready else 'Verified license review record is required',
              'preview_blocker': preview_blocker,
              'gates': gates, 'release': {'status': 'Not Run'}}
    (args.output_dir / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    if args.require_draft_ready or args.create_draft:
        require(draft_ready, report['draft_blocker'])
    if args.require_preview_ready or args.publish_preview:
        require(preview_ready, preview_blocker)
    if args.create_draft or args.publish_preview:
        try:
            require(git.git('rev-list', '-n', '1', 'refs/tags/' + args.tag).decode('ascii') == commit,
                    'Tag changed after verification')
            client.verify_remote_tag(args.tag, commit)
            notes = args.notes_file.read_text(encoding='utf-8') if args.notes_file else (
                f'Alpha preview for Windows x64 / Blender 5.1.1.\n\n'
                f'Candidate commit: `{commit}`. Independent scientific acceptance remains pending.\n'
                f'Install the attached `qcblender-{version}.zip`; compare its SHA-256 to its entry '
                f'in SHA256SUMS.txt before installation.\n')
            report['release'] = promote_draft(client, args.tag, version, assets, notes)
            if args.publish_preview:
                client.verify_remote_tag(args.tag, commit)
                report['release'] = client.publish_preview(report['release']['release_id'], assets)
        except (OSError, ValueError) as error:
            report['release'] = {'status': 'Failed', 'error': str(error)}
            report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            raise
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1:2] == ['fetch-draft-tutorial']:
        fetch_draft_tutorial_main()
    else:
        main()
