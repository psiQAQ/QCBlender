from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from qcblender.data import Dataset
from qcblender.evidence import preserve_evidence
from qcblender.fmo_candidates import discover_fmo_inputs, inspect_fmo_inputs
from tools.workspace_paths import temporary_tests_root


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'validation/shared/data/public'
FCHK = PUBLIC / 'gaussian-v2/P03/water-dimer.fchk'
LOG = FCHK.with_suffix('.log')
MO = PUBLIC / 'analysis-v1/mo'


class FMOCandidatesTests(unittest.TestCase):
    def directory(self):
        temporary = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name)

    def preserved(self, root):
        data = Dataset({'source': {'filename': 'water-dimer.fchk',
            'sha256': hashlib.sha256(FCHK.read_bytes()).hexdigest()}}, {})
        preserve_evidence(data, [FCHK, LOG, MO / 'run.json', MO / 'stdout.log'], root)
        return data.metadata

    def test_real_preserved_hash_named_assets_match_without_original_neighbors(self):
        root = self.directory()
        metadata = self.preserved(root)
        before = deepcopy(metadata)
        result = discover_fmo_inputs(metadata, root)
        self.assertTrue(all(result['paths'].values()), result)
        for key, value in result['paths'].items():
            self.assertTrue(Path(value).is_relative_to(root))
            digest = hashlib.sha256(Path(value).read_bytes()).hexdigest()
            self.assertIn(digest[:12], result['status'][key])
        self.assertIn('native provenance check', result['status']['log_path'])
        self.assertTrue(any('scientific applicability' in row for row in result['diagnostics']))
        self.assertEqual(metadata, before)

    def test_named_siblings_and_existing_user_values_are_preserved(self):
        root = self.directory()
        for source in (FCHK, LOG, MO / 'run.json', MO / 'stdout.log'):
            shutil.copy2(source, root / source.name)
        metadata = dict(source=dict(filename=str(root / FCHK.name),
            sha256=hashlib.sha256(FCHK.read_bytes()).hexdigest()))
        result = discover_fmo_inputs(metadata, root)
        self.assertEqual(result['paths']['log_path'], str(root / LOG.name))
        self.assertEqual(result['paths']['composition_path'], str(root / 'stdout.log'))
        supplied = dict(wavefunction_path=str(root / FCHK.name), log_path=str(root / 'user-missing.log'))
        refreshed = inspect_fmo_inputs(metadata, root, supplied)
        self.assertEqual(refreshed['paths']['log_path'], supplied['log_path'])
        self.assertIn('file unavailable', refreshed['status']['log_path'])
        self.assertEqual(supplied, dict(wavefunction_path=str(root / FCHK.name), log_path=str(root / 'user-missing.log')))

    def test_bad_source_and_corrupt_preserved_hash_are_reported(self):
        root = self.directory()
        metadata = self.preserved(root)
        altered = deepcopy(metadata)
        altered['source']['sha256'] = '0' * 64
        result = discover_fmo_inputs(altered, root)
        self.assertEqual(result['paths']['wavefunction_path'], '')
        self.assertEqual(result['paths']['receipt_path'], '')
        self.assertTrue(any('differs from reference' in message for message in result['diagnostics']))
        asset = metadata['evidence_assets'][1]
        (root / asset['path']).write_bytes(b'changed')
        result = discover_fmo_inputs(metadata, root)
        self.assertEqual(result['paths']['log_path'], '')
        self.assertTrue(any('Preserved evidence SHA-256 mismatch' in message for message in result['diagnostics']))

    def test_wrong_receipt_output_is_not_a_composition_candidate(self):
        root = self.directory()
        metadata = self.preserved(root)
        asset = next(a for a in metadata['evidence_assets'] if a['filename'] == 'run.json')
        path = root / asset['path']
        record = json.loads(path.read_text(encoding='utf-8'))
        record['outputs'] = {'stdout.log': {'sha256': '0' * 64}}
        path.write_text(json.dumps(record), encoding='utf-8')
        asset['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        result = discover_fmo_inputs(metadata, root)
        self.assertTrue(result['paths']['receipt_path'])
        self.assertEqual(result['paths']['composition_path'], '')
        self.assertTrue(any('output SHA-256' in message for message in result['diagnostics']))

    def test_ambiguous_logs_require_explicit_selection(self):
        root = self.directory()
        metadata = self.preserved(root)
        original = next(a for a in metadata['evidence_assets'] if a['filename'] == LOG.name)
        other = root / 'other' / LOG.name
        other.parent.mkdir()
        shutil.copy2(LOG, other)
        metadata['evidence_assets'].append(dict(original, path='other/' + LOG.name))
        result = discover_fmo_inputs(metadata, root)
        self.assertEqual(result['paths']['log_path'], '')
        self.assertIn('Ambiguous: 2', result['status']['log_path'])
        explicit = inspect_fmo_inputs(metadata, root, {'log_path': str(other)})
        self.assertEqual(explicit['paths']['log_path'], str(other))
        self.assertIn('Provided: native provenance', explicit['status']['log_path'])

    def test_missing_files_do_not_scan_unrelated_descendants(self):
        root = self.directory()
        nested = root / 'unrelated'
        nested.mkdir()
        shutil.copy2(FCHK, nested / FCHK.name)
        metadata = dict(source=dict(filename=FCHK.name, sha256=hashlib.sha256(FCHK.read_bytes()).hexdigest()))
        result = discover_fmo_inputs(metadata, root)
        self.assertTrue(all(not path for path in result['paths'].values()))
        self.assertTrue(all('Missing' in value for value in result['status'].values()))

    def test_existing_wrong_wavefunction_stays_explicit_and_blocks_log_suggestion(self):
        root = self.directory()
        metadata = self.preserved(root)
        wrong = root / 'other.fchk'
        wrong.write_text('another calculation', encoding='utf-8')
        result = inspect_fmo_inputs(metadata, root, {'wavefunction_path': str(wrong)})
        self.assertEqual(result['paths']['wavefunction_path'], str(wrong))
        self.assertIn('unmatched', result['status']['wavefunction_path'])
        self.assertIn(hashlib.sha256(wrong.read_bytes()).hexdigest()[:12], result['status']['wavefunction_path'])
        self.assertEqual(result['paths']['log_path'], '')

    def test_preserved_paths_cannot_escape_dataset(self):
        root = self.directory()
        metadata = self.preserved(root)
        metadata['evidence_assets'][0]['path'] = '../outside.fchk'
        result = discover_fmo_inputs(metadata, root)
        self.assertEqual(result['paths']['wavefunction_path'], '')
        self.assertTrue(any('path' in message.lower() for message in result['diagnostics']))


if __name__ == '__main__':
    unittest.main()
