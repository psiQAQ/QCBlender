"""Current candidate additions stay separate from the published sample allowlist."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools.tutorial_bundle import SERIES_GPL_FILES, SERIES_MANIFEST, SERIES_PREFIX, SERIES_REQUIRED, candidate_tutorial_files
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

    def test_versioned_series_rejects_unlisted_required_template_and_traversal(self):
        manifest = self.add_series_manifest()
        files = manifest['files']
        name = 'p03-layout/P03-paper-and-cover.blend'
        entry = files.pop(name)
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        with self.assertRaisesRegex(ValueError, 'required files'):
            candidate_tutorial_files(self.root)
        files[name] = entry
        files['p03-layout/../outside.blend'] = entry
        self.write(self.root / SERIES_MANIFEST, json.dumps(manifest).encode())
        with self.assertRaisesRegex(ValueError, 'Nonportable tutorial member'):
            candidate_tutorial_files(self.root)


if __name__ == '__main__':
    unittest.main()
