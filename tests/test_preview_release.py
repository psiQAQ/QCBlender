"""Preview publication boundaries; fixtures never count as Blender acceptance."""
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import release_candidate as release
from tools.package_identity import file_record
from tools.repository_index import asset_url, verify_index
from tools.tutorial_bundle import MEDIA_MANIFEST, MEDIA_PREFIX, supplemental_files, verify_archive
from tools.tutorial_course import COURSE_ENTRY, COURSE_TEMPLATE
from tools.workspace_paths import temporary_tests_root
from test_release_candidate import fixture, versioned_fixture, sha, zipped, COMMIT, TREE
from test_tutorial_bundle import course_fixture, episode_guide_fixture, media_fixture

ROOT = Path(__file__).resolve().parents[1]


def preview_fixture(version='0.1.0'):
    manifest, data, source = versioned_fixture(version)
    manifest['schema'] = 'qcblender.release-candidate.v2'
    source['qcblender/blender_manifest.toml'] += b'type="add-on"\nblender_version_min="5.1.1"\nblender_version_max="5.2.0"\n'
    with zipfile.ZipFile(io.BytesIO(data[manifest['files']['samples']['path']])) as archive:
        for name in archive.namelist():
            if name != 'tutorial-samples.json':
                source['validation/shared/data/public/' + name] = archive.read(name)
    source['validation/shared/data/public/README.md'] = b'Public fixture inputs'
    source['validation/human/SOP.md'] = b'All topic links belong to document validation'
    historical = version == '0.1.0'
    for number in range(1, 13 if historical else 19):
        source[f'validation/human/topics/{number:02}.md'] = f'Topic {number}'.encode()
    if not historical:
        prefix = 'validation/shared/data/public/'
        analysis = prefix + 'analysis-v1/'
        orca = prefix + 'orca-v1/'
        raw = b'Owned native analysis result'
        source[analysis + 'mo/stdout.log'] = raw
        source[analysis + 'README.md'] = b'Analysis conditions'
        source[analysis + 'LICENSE'] = b'CC-BY-4.0 with attribution'
        input_name = 'gaussian-v1/P01/fixture.fchk'
        source[analysis + 'manifest.json'] = json.dumps(dict(schema=1, dataset='analysis-v1', license='CC-BY-4.0',
            input=dict(path='../' + input_name, sha256=sha(source[prefix + input_name])),
            files={'mo/stdout.log': dict(bytes=len(raw), sha256=sha(raw))})).encode()
        orca_rows = []
        for name, raw in {'native.out': b'Licensed native output', 'LICENSE-cclib': b'BSD-3-Clause'}.items():
            source[orca + name] = raw
            orca_rows.append(dict(filename=name, bytes=len(raw), sha256=sha(raw), license='BSD-3-Clause'))
        source[orca + 'sources.json'] = json.dumps(orca_rows).encode()
    groups = {}
    for group in ('surface-projection', 'aicd'):
        name = f'validation/shared/data/public/scientific-displays/{group}/NOTICE.md'
        source[name] = b'Owned synthetic fixture, CC-BY-4.0'
        entry = dict(path=name, bytes=len(source[name]), sha256=sha(source[name]), license='CC-BY-4.0')
        groups[group] = dict(status='Passed', license_evidence=[entry], files=[entry])
    source['validation/agent/acceptance/tutorial-public-extras.json'] = json.dumps(dict(
        schema='qcblender.tutorial-extras.v1', groups=groups)).encode()
    tutorial = zipped({name.removeprefix('validation/'): raw for name, raw in source.items()
                       if name.startswith(('validation/human/', 'validation/shared/data/public/'))})
    extension = manifest['files']['extension']
    index = json.dumps(dict(version='v1', blocklist=[], data=[dict(id='qcblender', version=version,
        type='add-on', platforms=['windows-x64'], blender_version_min='5.1.1', blender_version_max='5.2.0',
        archive_url=asset_url(version, extension['path']), archive_size=extension['bytes'],
        archive_hash='sha256:' + extension['sha256'])])).encode()
    for role, name, raw in [('tutorial', f'qcblender-tutorial-{version}.zip', tutorial), ('repository_index', 'index.json', index)]:
        data[name] = raw
        manifest['files'][role] = dict(path=name, bytes=len(raw), sha256=sha(raw))
    public = {key: manifest[key] for key in ('version', 'channel', 'source_commit', 'product_tree',
              'candidate_run_id', 'workflow', 'artifact_name', 'platform', 'dependencies')}
    public.update(schema='qcblender.release.v1', files={key: manifest['files'][key]
        for key in ('extension', 'tutorial', 'repository_index')})
    data['release-manifest.json'] = json.dumps(public).encode()
    data['SHA256SUMS.txt'] = ''.join(f'{sha(data[name])}  {name}\n' for name in
        [entry['path'] for entry in public['files'].values()] + ['release-manifest.json']).encode()
    for role, name in [('public_manifest', 'release-manifest.json'), ('public_checksums', 'SHA256SUMS.txt')]:
        manifest['files'][role] = dict(path=name, bytes=len(data[name]), sha256=sha(data[name]))
    raw = json.dumps(dict(status='Passed', source_commit=COMMIT, package=manifest['files']['tutorial'])).encode()
    data['reports/tutorial.json'] = raw
    manifest['reports']['tutorial'] = dict(path='reports/tutorial.json', bytes=len(raw), sha256=sha(raw), status='Passed')
    return manifest, data, source


class PreviewBoundaries(unittest.TestCase):
    def test_draft_tutorial_cli_checks_the_workflow_event_before_access(self):
        result = subprocess.run(
            [sys.executable, str(release.ROOT / 'tools/release_candidate.py'),
             'fetch-draft-tutorial', '--output-dir', 'unused'],
            env={**os.environ, 'GITHUB_EVENT_NAME': 'push'}, capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Draft tutorial access requires an explicit candidate dispatch', result.stderr)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_index_binds_platform_versions_url_and_archive_bytes(self):
        manifest = dict(id='qcblender', version='0.1.0', type='add-on', platforms=['windows-x64'],
                        blender_version_min='5.1.1', blender_version_max='5.2.0')
        candidate = dict(path='qcblender-0.1.0.zip', bytes=123, sha256='a' * 64)
        item = dict(manifest, archive_size=123, archive_hash='sha256:' + 'a' * 64,
                    archive_url=asset_url('0.1.0', candidate['path']))
        document = dict(version='v1', blocklist=[], data=[item])
        verify_index(document, manifest, candidate)
        for key, value in [('platforms', ['linux-x64']), ('blender_version_max', '5.3.0'),
                           ('archive_size', 124), ('archive_hash', 'sha256:' + 'b' * 64),
                           ('archive_url', 'https://example.com/latest.zip')]:
            with self.subTest(key=key):
                changed = copy.deepcopy(document)
                changed['data'][0][key] = value
                with self.assertRaises(ValueError):
                    verify_index(changed, manifest, candidate)

    def test_tutorial_archive_rejects_missing_extra_and_changed_bytes(self):
        members = {'human/SOP.md': dict(bytes=3, sha256=sha(b'SOP'))}
        for entries, valid in [({'human/SOP.md': b'SOP'}, True), ({}, False),
                               ({'human/SOP.md': b'BAD'}, False),
                               ({'human/SOP.md': b'SOP', 'private.txt': b'private'}, False)]:
            path = self.root / 'tutorial.zip'
            path.write_bytes(zipped(entries))
            if valid:
                verify_archive(path, members)
            else:
                with self.assertRaises(ValueError):
                    verify_archive(path, members)

    def test_unresolved_license_cannot_be_skipped(self):
        path = self.root / 'validation/agent/acceptance/tutorial-public-extras.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(dict(schema='qcblender.tutorial-extras.v1', groups={
            key: dict(status='Not Run', blocker='Missing permission', license_evidence=[], files=[])
            for key in ('surface-projection', 'aicd')})), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Tutorial public material blocked'):
            supplemental_files(self.root)

    def test_v2_internal_reports_are_separate_from_public_checksums(self):
        manifest, data, _ = fixture()
        manifest['schema'] = 'qcblender.release-candidate.v2'
        for role, name, content in [('tutorial', 'qcblender-tutorial-0.1.0.zip', zipped({'human/SOP.md': b'SOP'})),
                                    ('repository_index', 'index.json', b'{}'),
                                    ('public_manifest', 'release-manifest.json', b'{}'),
                                    ('public_checksums', 'SHA256SUMS.txt', b'public checksums fixture')]:
            data[name] = content
            manifest['files'][role] = dict(path=name, bytes=len(content), sha256=sha(content))
        report = json.dumps(dict(status='Passed', source_commit=COMMIT, package=manifest['files']['tutorial'])).encode()
        data['reports/tutorial.json'] = report
        manifest['reports']['tutorial'] = dict(path='reports/tutorial.json', bytes=len(report), sha256=sha(report), status='Passed')
        data['candidate-manifest.json'] = json.dumps(manifest).encode()
        data['CANDIDATE-SHA256SUMS.txt'] = ''.join(f'{sha(value)}  {name}\n' for name, value in data.items()).encode()
        bundle = self.root / 'bundle.zip'
        bundle.write_bytes(zipped(data))
        verified = release.unpack_candidate(bundle, self.root / 'candidate', version='0.1.0',
                                            commit=COMMIT, product_tree=TREE, run_id=42)
        self.assertEqual(verified['schema'], 'qcblender.release-candidate.v2')
        self.assertEqual((self.root / 'candidate/release-manifest.json').read_bytes(), b'{}')

    def test_agent_gate_requires_all_actual_checks_and_keeps_human_not_run(self):
        manifest, _, _ = fixture()
        manifest['schema'] = 'qcblender.release-candidate.v2'
        evidence = self.root / 'actual-evidence.json'
        evidence.write_text('Synthetic test evidence, not real acceptance.', encoding='utf-8')
        gate = dict(status='Passed', reviewer='fixture', reviewed_at='2026-10-26T00:00:00+00:00',
                    notes='Fixture only', evidence=[file_record(evidence)],
                    checks={key: 'Passed' for key in release.PREVIEW_CHECKS})
        record = dict(schema='qcblender.release-gates.v1', candidate_run_id=42, artifact_id=7,
                      source_commit=COMMIT, extension_sha256=manifest['files']['extension']['sha256'],
                      license_review=gate, public_release_approval=gate,
                      independent_alpha_installation=dict(status='Not Run'), agent_preview_installation=gate)
        result = release.verify_release_gates(record, manifest, 7, self.root)
        self.assertEqual(result['independent_alpha_installation']['status'], 'Not Run')
        record['agent_preview_installation'] = dict(gate, checks={**gate['checks'], 'computer_use': 'Not Run'})
        with self.assertRaisesRegex(ValueError, 'required actual checks'):
            release.verify_release_gates(record, manifest, 7, self.root)

    def test_complete_preview_round_trip_and_tag_owned_tutorial_bytes(self):
        manifest, data, source = preview_fixture()
        data['candidate-manifest.json'] = json.dumps(manifest).encode()
        data['CANDIDATE-SHA256SUMS.txt'] = ''.join(f'{sha(raw)}  {name}\n' for name, raw in data.items()).encode()
        bundle = self.root / 'candidate.zip'
        bundle.write_bytes(zipped(data))
        target = self.root / 'candidate'
        checked = release.unpack_candidate(bundle, target, version='0.1.0', commit=COMMIT, product_tree=TREE, run_id=42)
        release.verify_public_materials(checked, target, source)
        release.verify_preview_materials(checked, target, source)
        source['validation/human/topics/10.md'] += b'Changed after candidate'
        with self.assertRaisesRegex(ValueError, 'Tutorial ZIP content differs'):
            release.verify_preview_materials(checked, target, source)

    def test_patch_candidate_binds_18_topics_and_licensed_materials_to_tag(self):
        manifest, data, source = preview_fixture('0.1.1')
        data['candidate-manifest.json'] = json.dumps(manifest).encode()
        data['CANDIDATE-SHA256SUMS.txt'] = ''.join(f'{sha(raw)}  {name}\n' for name, raw in data.items()).encode()
        bundle = self.root / 'bundle.zip'
        bundle.write_bytes(zipped(data))
        target = self.root / 'candidate'
        with self.assertRaisesRegex(ValueError, 'Candidate version does not match'):
            release.unpack_candidate(bundle, target, version='0.1.2', commit=COMMIT, product_tree=TREE, run_id=42)
        checked = release.unpack_candidate(bundle, target, version='0.1.1',
                                            commit=COMMIT, product_tree=TREE, run_id=42)
        release.verify_public_materials(checked, target, source)
        release.verify_preview_materials(checked, target, source)
        for name in ('human/topics/18.md', 'shared/data/public/analysis-v1/LICENSE',
                     'shared/data/public/orca-v1/LICENSE-cclib'):
            with self.subTest(missing=name):
                tutorial = target / checked['files']['tutorial']['path']
                with zipfile.ZipFile(io.BytesIO(data[tutorial.name])) as archive:
                    available = {member: archive.read(member) for member in archive.namelist() if member != name}
                tutorial.write_bytes(zipped(available))
                with self.assertRaisesRegex(ValueError, 'Tutorial ZIP membership'):
                    release.verify_preview_materials(checked, target, source)

    def test_media_release_checks_tag_owned_course_and_public_entry(self):
        from tools.tutorial_course import render_course

        manifest, data, source = preview_fixture('0.1.1')
        media_manifest, payload = media_fixture()
        source[MEDIA_MANIFEST] = json.dumps(media_manifest).encode()
        source.update(course_fixture(episode_guides=True))
        lessons = episode_guide_fixture()
        source.update({'validation/' + member: raw for member, raw in lessons.items()})
        name = manifest['files']['tutorial']['path']
        with zipfile.ZipFile(io.BytesIO(data[name])) as initial:
            materials = {member: initial.read(member) for member in initial.namelist()}
        materials.update(lessons)
        media = {MEDIA_PREFIX + name: raw for name, raw in payload.items()}
        media[MEDIA_PREFIX + 'manifest.json'] = source[MEDIA_MANIFEST]
        source[COURSE_TEMPLATE] = source[COURSE_TEMPLATE].replace(b'\r\n', b'\n')
        windows_checkout = {**source, COURSE_TEMPLATE: source[COURSE_TEMPLATE].replace(b'\n', b'\r\n')}
        page = render_course(windows_checkout.__getitem__, media, materials, '0.1.1')
        (self.root / name).write_bytes(zipped({**materials, **media, COURSE_ENTRY: page}))

        public = json.loads(data['release-manifest.json'])
        public['tutorial_entry'] = COURSE_ENTRY
        raw = json.dumps(public).encode()
        (self.root / 'index.json').write_bytes(data['index.json'])
        (self.root / 'release-manifest.json').write_bytes(raw)
        manifest['files']['public_manifest']['sha256'] = sha(raw)
        sums = data['SHA256SUMS.txt'].replace(sha(data['release-manifest.json']).encode(), sha(raw).encode())
        (self.root / 'SHA256SUMS.txt').write_bytes(sums)
        release.verify_preview_materials(manifest, self.root, source)

        lesson = 'human/lessons/A08.md'
        with self.assertRaisesRegex(ValueError, 'Course resource is missing from the public ZIP: A08'):
            release.verify_preview_materials(manifest, self.root,
                                             {key: value for key, value in source.items() if key != 'validation/' + lesson})
        for extra in ('human/lessons/S07.md', 'human/lessons/nested/B01.md', 'human/private/user.blend'):
            with self.subTest(extra=extra):
                with self.assertRaisesRegex(ValueError, 'Unexpected human resource'):
                    release.verify_preview_materials(manifest, self.root, {**source, 'validation/' + extra: b'Private'})
        changed = {**source, 'validation/' + lesson: b'Changed guide'}
        with self.assertRaisesRegex(ValueError, 'Tutorial ZIP content differs: human/lessons/A08.md'):
            release.verify_preview_materials(manifest, self.root, changed)

        source[COURSE_TEMPLATE] += b'\n<!-- Different tag template -->'
        with self.assertRaisesRegex(ValueError, 'Tutorial ZIP content differs: index.html'):
            release.verify_preview_materials(manifest, self.root, source)

    def test_patch_snapshot_reads_candidate_science_from_the_annotated_tag(self):
        _, _, source = preview_fixture('0.1.1')
        def git(*args):
            return subprocess.check_output(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.test',
                                            *args], cwd=self.root, stderr=subprocess.STDOUT)

        git('init', '-b', 'main')
        for name, raw in source.items():
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(raw)
        git('add', '.')
        git('commit', '-m', 'Synthetic source snapshot')
        git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        git('tag', '-a', 'v0.1.1', '-m', 'Synthetic patch tag')
        for name in ('analysis-v1/manifest.json', 'orca-v1/sources.json'):
            (self.root / 'validation/shared/data/public' / name).write_bytes(b'Changed working checkout')
        version, _, _, captured = release.GitSource(self.root).snapshot('v0.1.1', 'main')
        self.assertEqual(version, '0.1.1')
        for name, raw in source.items():
            if 'analysis-v1/' in name or 'orca-v1/' in name:
                self.assertEqual(captured[name], raw, name)

    def test_patch_publication_requires_each_verified_gate(self):
        manifest, _, _ = preview_fixture('0.1.1')
        passed = {key: {'status': 'Passed'} for key in (*release.GATES, 'agent_preview_installation')}
        self.assertIsNone(release.preview_publication_blocker(manifest, 7, passed))
        self.assertIn('18 tutorial episodes',
                      release.preview_publication_blocker(manifest, 7, passed, tutorial_media_ready=False))
        for key in passed:
            with self.subTest(gate=key):
                gated = {**passed, key: {'status': 'Not Run'}}
                self.assertIn(key, release.preview_publication_blocker(manifest, 7, gated))
        for version in ('0.2.0', '1.0.0', '0.1.01'):
            with self.subTest(version=version):
                self.assertIn('0.1.x', release.preview_publication_blocker(dict(manifest, version=version), 7, passed))

    def test_maintainer_accepted_two_installations_only_for_exact_tutorial_release(self):
        self.assertEqual({entry[0] for entry in release.DUAL_INSTALL_PREVIEWS}, {'0.1.4', '0.1.5'})
        for entry in release.DUAL_INSTALL_PREVIEWS:
            with self.subTest(version=entry[0]):
                self.check_dual_install_candidate(*entry)

    def check_dual_install_candidate(self, version, commit, run, artifact, extension, tutorial):
        manifest, _, _ = preview_fixture(version)
        manifest.update(source_commit=commit, candidate_run_id=run)
        manifest['files']['extension']['sha256'] = extension
        manifest['files']['tutorial']['sha256'] = tutorial
        gates = {key: {'status': 'Passed'} for key in (*release.GATES, 'agent_preview_installation')}
        independent = 'independent_alpha_installation'
        gates[independent] = {'status': 'Not Run'}
        self.assertIsNone(release.preview_publication_blocker(manifest, artifact, gates))
        other_version = '0.1.5' if version == '0.1.4' else '0.1.4'
        for field, other in [('version', other_version), ('source_commit', COMMIT), ('candidate_run_id', 42)]:
            candidate = {**manifest, field: other}
            self.assertIn(independent, release.preview_publication_blocker(candidate, artifact, gates))
        self.assertIn(independent, release.preview_publication_blocker(manifest, 7, gates))
        for name in ('extension', 'tutorial'):
            candidate = copy.deepcopy(manifest)
            candidate['files'][name]['sha256'] = 'a' * 64
            self.assertIn(independent, release.preview_publication_blocker(candidate, artifact, gates))
        for key in gates:
            failed = {**gates, key: {'status': 'Failed'}}
            self.assertIn(key, release.preview_publication_blocker(manifest, artifact, failed))
        self.assertIn('18 tutorial episodes',
                      release.preview_publication_blocker(manifest, artifact, gates, tutorial_media_ready=False))

    def test_original_preview_exception_is_exact_and_does_not_waive_failed_trial(self):
        manifest, _, _ = preview_fixture()
        commit, run, artifact, digest = release.HISTORICAL_PREVIEW
        manifest.update(source_commit=commit, candidate_run_id=run)
        manifest['files']['extension']['sha256'] = digest
        passed = {key: {'status': 'Passed'} for key in (*release.GATES, 'agent_preview_installation')}
        gates = {**passed, 'independent_alpha_installation': {'status': 'Not Run'}}
        self.assertIsNone(release.preview_publication_blocker(manifest, artifact, gates))
        self.assertIsNone(release.preview_publication_blocker(manifest, artifact, gates, tutorial_media_ready=False))
        different_zip = copy.deepcopy(manifest)
        different_zip['files']['extension']['sha256'] = 'a' * 64
        for candidate, artifact_id in [(manifest, 7), (dict(manifest, source_commit=COMMIT), artifact),
                                      (dict(manifest, candidate_run_id=42), artifact), (different_zip, artifact)]:
            self.assertIn('original published candidate', release.preview_publication_blocker(candidate, artifact_id, gates))
        with_failed_trial = {**gates, 'independent_alpha_installation': {'status': 'Failed'}}
        self.assertIn('independent_alpha_installation',
                      release.preview_publication_blocker(manifest, artifact, with_failed_trial))

    def test_draft_tutorial_reader_checks_exact_tag_asset_digest_and_contents(self):
        name = 'qcblender-tutorial-0.1.1.zip'
        book = b'Final tutorial source fixture'
        archive = zipped({'human/SOP.md': book})
        expected = {'human/SOP.md': dict(bytes=len(book), sha256=sha(book))}
        asset = dict(id=9, name=name, state='uploaded', digest='sha256:' + sha(archive), size=len(archive))
        draft = dict(tag_name='v0.1.1', draft=True, prerelease=True, assets=[asset])
        client = release.GitHub('psiQAQ/QCBlender', 'synthetic-test-token')
        options = dict(version='0.1.1', commit=COMMIT, output_dir=self.root / 'download', members=expected)
        with patch.object(client, 'verify_remote_tag') as tag, patch.object(client, 'existing_release', return_value=draft), \
                patch.object(client, 'request', return_value=io.BytesIO(archive)) as request:
            output = release.fetch_draft_tutorial(client, **options)
        self.assertEqual(output.read_bytes(), archive)
        self.assertEqual(tag.call_count, 2)
        tag.assert_called_with('v0.1.1', COMMIT)
        request.assert_called_once_with('releases/assets/9', headers={'Accept': 'application/octet-stream'})

        options['output_dir'] = self.root / 'blocked'
        with patch.object(client, 'verify_remote_tag'), \
                patch.object(client, 'existing_release', return_value=dict(draft, draft=False)), \
                patch.object(client, 'request') as request:
            with self.assertRaisesRegex(ValueError, 'draft Alpha prerelease'):
                release.fetch_draft_tutorial(client, **options)
        request.assert_not_called()
        with patch.object(client, 'verify_remote_tag'), patch.object(client, 'existing_release', return_value=draft), \
                patch.object(client, 'request', return_value=io.BytesIO(b'wrong download')):
            with self.assertRaisesRegex(ValueError, 'authenticated asset'):
                release.fetch_draft_tutorial(client, **options)
        self.assertEqual(list(options['output_dir'].iterdir()), [])

    def test_publication_downloads_remote_bytes_before_patching_release(self):
        path = self.root / 'original.zip'
        path.write_bytes(b'Original exact candidate')
        client = release.GitHub('psiQAQ/QCBlender', 'synthetic-test-token')
        remote = dict(id=9, draft=True, prerelease=True, html_url='https://github.com/psiQAQ/QCBlender/releases/tag/v0.1.0',
                      assets=[dict(id=3, name=path.name)])
        requests = []
        def request(endpoint, **kwargs):
            requests.append((endpoint, kwargs))
            if kwargs.get('method') == 'PATCH':
                return io.BytesIO(json.dumps(dict(remote, draft=False)).encode())
            return io.BytesIO(path.read_bytes())
        with patch.object(client, 'get_json', return_value=remote), patch.object(client, 'request', side_effect=request):
            self.assertEqual(client.publish_preview(9, [path])['status'], 'Published')
        self.assertEqual(requests[0][0], 'releases/assets/3')
        self.assertEqual(json.loads(requests[1][1]['body']), dict(draft=False, prerelease=True, make_latest='false'))
        with patch.object(client, 'get_json', return_value=remote), patch.object(client, 'request', return_value=io.BytesIO(b'Changed')) as mocked:
            with self.assertRaisesRegex(ValueError, 'Downloaded Release bytes differ'):
                client.publish_preview(9, [path])
            self.assertEqual(mocked.call_count, 1)


if __name__ == '__main__':
    unittest.main()
