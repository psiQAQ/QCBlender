"""Current candidate additions stay separate from the published sample allowlist."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools.tutorial_bundle import (MEDIA_EPISODES, MEDIA_MANIFEST, MEDIA_PREFIX, SERIES_GPL_FILES, SERIES_MANIFEST,
                                   SERIES_PREFIX, SERIES_REQUIRED, build, candidate_tutorial_files,
                                   expected_tutorial_members, public_media_members, verify_archive)
from tools.tutorial_course import COURSE_CATALOG, COURSE_ENTRY, COURSE_TEMPLATE, render_course
from tools.workspace_paths import temporary_tests_root

ROOT = Path(__file__).resolve().parents[1]


class CandidateTutorialFiles(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.public = self.root / 'validation/shared/data/public'
        self.analysis = self.public / 'analysis-v1'
        self.orca = self.public / 'orca-v1'
        source = self.write(self.public / 'gaussian-v2/P03/water-dimer.fchk', b'wavefunction')
        output = self.write(self.analysis / 'mo/stdout.log', b'native analysis values')
        self.manifest = dict(schema=1, dataset='analysis-v1', license='CC-BY-4.0',
                             input=dict(path='../gaussian-v2/P03/water-dimer.fchk', **source),
                             files={'mo/stdout.log': output})
        self.write(self.analysis / 'manifest.json', json.dumps(self.manifest).encode())
        self.write(self.analysis / 'README.md', b'Original scientific conditions')
        self.write(self.analysis / 'LICENSE', b'CC-BY-4.0 with attribution')
        self.sources = []
        for name, raw in [('mode.out', b'Native ORCA values'), ('LICENSE-cclib', b'BSD-3-Clause')]:
            self.sources.append(dict(filename=name, license='BSD-3-Clause',
                                     url='https://example.test/' + name,
                                     **self.write(self.orca / name, raw)))
        self.write(self.orca / 'sources.json', json.dumps(self.sources).encode())

    def write(self, path, raw):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

    def test_allowlisted_originals_include_conditions_sources_and_licenses(self):
        self.write(self.analysis / 'unlisted.txt', b'Excluded work')
        original = {path: path.read_bytes() for path in self.public.rglob('*') if path.is_file()}
        files = candidate_tutorial_files(self.root)
        prefix = 'validation/shared/data/public/'
        self.assertEqual(set(files), {prefix + name for name in (
            'analysis-v1/mo/stdout.log', 'analysis-v1/manifest.json', 'analysis-v1/README.md',
            'analysis-v1/LICENSE', 'orca-v1/mode.out', 'orca-v1/LICENSE-cclib', 'orca-v1/sources.json')})
        self.assertEqual(files[prefix + 'analysis-v1/mo/stdout.log']['license'], 'CC-BY-4.0')
        self.assertEqual(files[prefix + 'orca-v1/mode.out'], self.sources[0])
        for path, raw in original.items():
            self.assertEqual(path.read_bytes(), raw)

    def test_explicit_orca_license_takes_precedence(self):
        self.sources[0]['license_file'] = 'LICENSE-modern'
        self.write(self.orca / 'sources.json', json.dumps(self.sources).encode())
        with self.assertRaisesRegex(ValueError, 'license is incomplete'):
            candidate_tutorial_files(self.root)
        self.sources.append(dict(filename='LICENSE-modern', license='BSD-3-Clause',
                                 license_file='LICENSE-modern',
                                 **self.write(self.orca / 'LICENSE-modern', b'Actual upstream license')))
        self.write(self.orca / 'sources.json', json.dumps(self.sources).encode())
        self.assertIn('validation/shared/data/public/orca-v1/LICENSE-modern',
                      candidate_tutorial_files(self.root))

    def test_changed_scientific_output_is_rejected(self):
        self.write(self.analysis / 'mo/stdout.log', b'Changed native values')
        with self.assertRaisesRegex(ValueError, 'size mismatch|checksum mismatch'):
            candidate_tutorial_files(self.root)

    def test_missing_orca_license_record_is_rejected(self):
        self.write(self.orca / 'sources.json', json.dumps(self.sources[:1]).encode())
        with self.assertRaisesRegex(ValueError, 'license is incomplete'):
            candidate_tutorial_files(self.root)

    def test_analysis_input_identity_is_checked(self):
        self.write(self.public / 'gaussian-v2/P03/water-dimer.fchk', b'Changed wavefunction')
        with self.assertRaisesRegex(ValueError, 'size mismatch|checksum mismatch'):
            candidate_tutorial_files(self.root)

    def add_series_manifest(self):
        files = {}
        for name in sorted(SERIES_REQUIRED):
            files[name] = dict(self.write(self.root / (SERIES_PREFIX + name), name.encode()),
                               license='GPL-3.0-or-later' if name in SERIES_GPL_FILES else 'CC-BY-4.0',
                               derivation='Tracked original')
        return dict(schema='qcblender.tutorial-series-inputs.v1', license='CC-BY-4.0',
                    attribution='QCBlender contributors', files=files)

    def test_versioned_series_adds_only_manifest_members(self):
        manifest = self.add_series_manifest()
        raw = json.dumps(manifest).encode()
        expected_manifest = self.write(self.root / SERIES_MANIFEST, raw)
        self.write(self.root / (SERIES_PREFIX + 'private-draft.txt'), b'Not allowlisted')
        files = candidate_tutorial_files(self.root)
        self.assertEqual({key for key in files if key.startswith(SERIES_PREFIX)},
                         {SERIES_MANIFEST} | {SERIES_PREFIX + name for name in SERIES_REQUIRED})
        self.assertEqual(files[SERIES_MANIFEST], expected_manifest)
        for name in SERIES_GPL_FILES:
            self.assertEqual(files[SERIES_PREFIX + name]['license'], 'GPL-3.0-or-later')

    def test_versioned_series_rejects_unapproved_license_and_changed_bytes(self):
        manifest = self.add_series_manifest()
        entry = manifest['files']['p-nitroaniline/p-nitroaniline.log']
        entry['license'] = 'GPL-3.0-or-later'
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        with self.assertRaisesRegex(ValueError, 'approved license'):
            candidate_tutorial_files(self.root)
        entry['license'] = 'CC-BY-4.0'
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        path = self.root / (SERIES_PREFIX + 'p-nitroaniline/p-nitroaniline.log')
        self.write(path, b'x' * entry['bytes'])
        with self.assertRaisesRegex(ValueError, 'content differs'):
            candidate_tutorial_files(self.root)

    def test_versioned_series_rejects_missing_required_guide_and_traversal(self):
        manifest = self.add_series_manifest()
        files = manifest['files']
        name = 'ru-vdw/README.md'
        entry = files.pop(name)
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        with self.assertRaisesRegex(ValueError, 'required files'):
            candidate_tutorial_files(self.root)
        files[name] = entry
        files['ru-vdw/../outside.blend'] = entry
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        with self.assertRaisesRegex(ValueError, 'Nonportable tutorial member'):
            candidate_tutorial_files(self.root)
        del files['ru-vdw/../outside.blend']
        files['p03-layout/P03-paper-and-cover.blend'] = entry
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        with self.assertRaisesRegex(ValueError, 'cannot distribute Blender projects'):
            candidate_tutorial_files(self.root)


def media_fixture():
    episodes = {}
    payload = {}
    review = dict(status='Passed', reviewer='Test fixture', reviewed_at='2026-12-01T12:00:00+00:00')
    for episode in sorted(MEDIA_EPISODES):
        stem = episode.lower()
        files = {}
        for name in (stem + '.mp4', stem + '-clean.mp4', stem + '.srt', 'stills/result.png'):
            raw = (episode + '/' + name).encode()
            files[name] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), license='CC-BY-4.0')
            payload[episode + '/' + name] = raw
        episodes[episode] = dict(review=dict(review), files=files)
    return dict(schema='qcblender.tutorial-public-media.v1', tag='v0.1.1', episodes=episodes), payload


def episode_guide_fixture():
    return {f'human/lessons/{episode}.md': f'# Lesson {episode}\n'.encode() for episode in MEDIA_EPISODES}


def course_fixture(*, episode_guides=False):
    catalog = dict(schema='qcblender.tutorial-course.v1',
                   lessons={episode: [f'Lesson {episode}', [['Follow along',
                             f'human/lessons/{episode}.md' if episode_guides else 'human/SOP.md']]]
                            for episode in sorted(MEDIA_EPISODES, reverse=True)})
    return {COURSE_CATALOG: json.dumps(catalog).encode(), COURSE_TEMPLATE: (ROOT / COURSE_TEMPLATE).read_bytes()}


class CoursePage(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.episodes, self.links, self.videos = [], [], []
        self.feed(page.decode('utf-8'))

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'li' and 'id' in attributes:
            self.episodes.append(attributes['id'])
        if tag == 'a':
            self.links.append(attributes)
        if tag == 'video':
            self.videos.append(attributes['src'])


class ReviewedTutorialMedia(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest, self.payload = media_fixture()

    def members(self, version='0.1.1'):
        return public_media_members(json.dumps(self.manifest).encode(), version)

    def test_manifest_requires_exact_release_and_every_reviewed_episode(self):
        self.assertEqual(len(self.members()), len(MEDIA_EPISODES) * 4 + 1)
        with self.assertRaisesRegex(ValueError, 'exact new release tag'):
            self.members('0.1.2')
        ep = self.manifest['episodes']['A04']
        ep['review']['status'] = 'Not Run'
        with self.assertRaisesRegex(ValueError, 'final media review'):
            self.members()
        ep['review']['status'] = 'Passed'
        del ep['files']['a04-clean.mp4']
        with self.assertRaisesRegex(ValueError, 'both reviewed videos'):
            self.members()
        del self.manifest['episodes']['A04']
        with self.assertRaisesRegex(ValueError, 'all 18 episodes'):
            self.members()

    def test_project_requires_sanitization_and_an_approved_public_sidecar(self):
        files = self.manifest['episodes']['S06']['files']
        files['projects/show.blend'] = dict(files['stills/result.png'])
        with self.assertRaisesRegex(ValueError, 'Editable project lacks'):
            self.members()
        files['projects/show.blend']['project_review'] = dict(
            sanitization='Passed', dependencies='Passed', cold_reopen='Passed',
            reviewer='Fixture reviewer', reviewed_at='2026-12-01T12:00:00+00:00')
        files['projects/show.qcdata/manifest.json'] = dict(files['stills/result.png'])
        self.assertIn(MEDIA_PREFIX + 'S06/projects/show.qcdata/manifest.json', self.members())
        font_file = 'projects/licenses/OFL-1.1.txt'
        credits = 'projects/licenses/font-notices.md'
        files['projects/show.blend']['project_review']['embedded_fonts'] = {'Noto': {'license': 'OFL-1.1'}}
        with self.assertRaisesRegex(ValueError, 'complete font notices'):
            self.members()
        files[credits] = dict(files['stills/result.png'], license='OFL-1.1')
        with self.assertRaisesRegex(ValueError, 'full OFL'):
            self.members()
        files[font_file] = dict(files[credits])
        self.assertIn(MEDIA_PREFIX + 'S06/' + credits, self.members())
        files[font_file]['license'] = 'CC-BY-4.0'
        with self.assertRaisesRegex(ValueError, 'approved license'):
            self.members()
        files[font_file]['license'] = 'OFL-1.1'
        files['projects/show.qcdata/raw.fchk'] = dict(files['stills/result.png'])
        with self.assertRaisesRegex(ValueError, 'matching .qcdata file'):
            self.members()

    def test_reviewed_scientific_figure_and_video_illustration_are_both_available(self):
        files = self.manifest['episodes']['A01']['files']
        original = files['stills/result.png']
        files['figures/frontier-orbitals.png'] = dict(original)
        member = MEDIA_PREFIX + 'A01/figures/frontier-orbitals.png'
        self.assertIn(member, self.members())
        page = render_course(course_fixture().__getitem__, self.members(), {'human/SOP.md'}, '0.1.1')
        self.assertTrue(any(link.get('href') == member for link in CoursePage(page).links))
        del files['stills/result.png']
        with self.assertRaisesRegex(ValueError, 'lacks a reviewed still'):
            self.members()

    def test_project_can_retain_a_byte_identical_licensed_scientific_source(self):
        files = self.manifest['episodes']['B03']['files']
        source = 'shared/data/public/orca-v1/orca6.1-pentane.hess'
        native = b'example scientific source'
        digest = hashlib.sha256(native).hexdigest()
        approved = {source: dict(license='MIT', bytes=len(native), sha256=digest)}
        base = files['stills/result.png']
        files['projects/import.blend'] = dict(base, project_review=dict(sanitization='Passed', dependencies='Passed',
            cold_reopen='Passed', reviewer='Fixture reviewer', reviewed_at='2026-12-01T12:00:00+00:00'))
        files['projects/import.qcdata/manifest.json'] = base
        key = f"projects/import.qcdata/datasets/{'7' * 64}/evidence/{digest}.hess"
        files[key] = dict(approved[source], public_source=source)

        def verify():
            return public_media_members(json.dumps(self.manifest).encode(), '0.1.1', public_sources=lambda: approved)

        self.assertIn(MEDIA_PREFIX + 'B03/' + key, verify())
        files[key]['license'] = 'CC-BY-4.0'
        with self.assertRaisesRegex(ValueError, 'approved license'):
            verify()
        files[key] = dict(approved[source], public_source=source, sha256='2' * 64)
        with self.assertRaisesRegex(ValueError, 'must match a licensed input'):
            verify()
        files[key] = dict(approved[source], public_source='shared/data/local/private.hess')
        with self.assertRaisesRegex(ValueError, 'must match a licensed input'):
            verify()

    def test_local_build_and_verified_upstream_preserve_exact_zip_bytes(self):
        for relative, raw in self.payload.items():
            path = self.root / 'approved' / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        manifest_path = self.root / MEDIA_MANIFEST
        manifest_path.parent.mkdir(parents=True)
        manifest_path.write_text(json.dumps(self.manifest), encoding='utf-8')
        extension = self.root / 'qcblender/blender_manifest.toml'
        extension.parent.mkdir()
        extension.write_text('version = "0.1.1"\n', encoding='utf-8')
        doc = self.root / 'SOP.md'
        doc.write_text('# Fixture', encoding='utf-8')
        for name, raw in course_fixture(episode_guides=True).items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        files = {'human/SOP.md': doc, 'shared/data/public/README.md': doc}
        for name, raw in episode_guide_fixture().items():
            path = self.root / 'validation' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            files[name] = path
        name = 'qcblender-tutorial-0.1.1.zip'
        local = self.root / 'dist' / name
        ci = self.root / 'ci' / name
        with patch('tools.tutorial_bundle.inventory', return_value=(files, None)), \
                patch('tools.tutorial_bundle.source_identity', return_value=('a' * 40, 'b' * 40)):
            with self.assertRaisesRegex(ValueError, 'exactly one'):
                build(local, self.root / 'no-source', self.root)
            build(local, self.root / 'local-stage', self.root, media_root=self.root / 'approved')
            build(ci, self.root / 'ci-stage', self.root, approved_zip=local)
        self.assertEqual(ci.read_bytes(), local.read_bytes())
        expected = expected_tutorial_members(self.root, files)
        verify_archive(ci, expected)
        with zipfile.ZipFile(ci) as archive:
            self.assertEqual(archive.read(MEDIA_PREFIX + 'A01/a01.mp4'), self.payload['A01/a01.mp4'])
            page = CoursePage(archive.read(COURSE_ENTRY))
            self.assertEqual(page.episodes, 'B01 B02 B03 B04 A01 A02 A03 A04 A05 A06 A07 A08 S01 S02 S03 S04 S05 S06'.split())
            self.assertEqual(page.videos, [MEDIA_PREFIX + 'B01/b01.mp4'])
            self.assertEqual(sum('download' in attrs for attrs in page.links), 18)
            self.assertTrue(all(attrs['href'] in archive.namelist() for attrs in page.links))
            self.assertEqual({attrs['href'] for attrs in page.links if attrs['href'].startswith('human/lessons/')},
                             set(episode_guide_fixture()))
            self.assertNotIn('shared/install/', archive.namelist())


if __name__ == '__main__':
    unittest.main()
