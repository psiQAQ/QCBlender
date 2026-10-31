"""Native ORCA result units/identity, using unmodified licensed real outputs."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest

import numpy as np

from qcblender.data import BOHR_ANGSTROM, load_dataset, save_dataset
from qcblender.orca_results import inspect_out, read_hess, read_out
from tools.workspace_paths import temporary_tests_root

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'validation/shared/data/public/orca-v1'


class OrcaResults(unittest.TestCase):
    def temporary_source(self, text, suffix='.out'):
        directory = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / ('changed' + suffix)
        path.write_text(text, encoding='utf-8')
        return path

    def test_sources_are_exact_upstream_bytes_with_license(self):
        for directory in [DATA, ROOT / 'validation/shared/data/regression/orca']:
            sources = json.loads((directory / 'sources.json').read_text())
            for record in sources:
                path = directory / record['filename']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), record['sha256'])
                self.assertEqual(path.stat().st_size, record['bytes'])
                self.assertIn(record['commit'], record['url'])
                self.assertIn(record['license'], ('BSD-3-Clause', 'MIT'))
        self.assertIn('Redistribution and use', (DATA / 'LICENSE-cclib').read_text())
        self.assertIn('Permission is hereby granted', (DATA / 'LICENSE-RMG-Py').read_text())

    def test_real_modern_out_values_and_separate_ir_quantities(self):
        examples = [('orca5-dvb-raman.out', '5.0.0', -382.055108639253, 77.70, .08, .000015, .000062),
                    ('orca6-dvb-raman.out', '6.0.1', -382.055108617935, 36.86, .02, .000004, .000031),
                    ('orca6-dvb-ir.out', '6.0.1', -382.055107107616, 43.87, .03, .000005, .000037)]
        for filename, version, energy, frequency, intensity, eps, t2 in examples:
            with self.subTest(filename=filename):
                path = DATA / filename
                data = read_out(path)
                m, a = data.metadata, data.arrays
                self.assertEqual(m['program_version'], version)
                self.assertEqual(m['calculation_status'], 'normal')
                selected = next(e for e in m['energies'] if e['id'] == m['energy_selection']['record_id'])
                self.assertEqual(selected['value_hartree'], energy)
                self.assertEqual((m['charge'], m['multiplicity']), (0, 1))
                np.testing.assert_allclose(a['positions'][0], [-1.415253, .230222, 0], atol=1e-6)
                self.assertEqual(a['atomic_masses'][0], 12.011)
                self.assertEqual(a['mode_displacements'].shape, (54, 20, 3))
                self.assertEqual(a['mode_source_numbers'].tolist(), list(range(6, 60)))
                self.assertEqual(a['mode_frequencies'][0], frequency)
                self.assertEqual(a['mode_ir_intensities'][0], intensity)
                ir = next(t for t in m['orca_spectra'] if t['kind'] == 'ir')
                self.assertEqual({c['key']: c['unit'] for c in ir['columns']}['intensity'], 'km/mol')
                self.assertEqual(ir['rows'][0]['eps'], eps)
                self.assertEqual(ir['rows'][0]['transition_squared'], t2)
                raw_line = path.read_text().splitlines()[ir['rows'][0]['line_start'] - 1]
                self.assertEqual(raw_line, ir['rows'][0]['raw_line'])
                self.assertEqual(m['dipole']['unit'], 'e*bohr')
                self.assertEqual(m['thermochemistry'][0]['temperature_kelvin'], 298.15)
                self.assertEqual(m['thermochemistry'][0]['pressure_atm'], 1)
                self.assertTrue(any(e['kind'] == 'gibbs_energy' for e in m['energies']))
                for record in m['energies']:
                    self.assertTrue(record['method'])
                    self.assertTrue(record['role'])
                self.assertEqual({q['method'] for q in m['charges']}, {'mulliken', 'loewdin'})
                self.assertAlmostEqual(a['charge_mulliken'].sum(), 0, places=4)
                self.assertFalse(m['modes']['mass_weighting_applied_by_reader'])
                self.assertEqual(m['source_frequency_scale'], 1)
                self.assertTrue(m['source_frequency_scaling_already_applied'])

    def test_real_raman_definition_and_static_response_evidence(self):
        for filename, activity, depol in [('orca5-dvb-raman.out', 2.498442, .75),
                                           ('orca6-dvb-raman.out', 2.788888, .75)]:
            with self.subTest(filename=filename):
                d = read_out(DATA / filename)
                m = d.metadata['modes']
                self.assertEqual(m['raman_activity_unit'], 'angstrom^4/amu')
                self.assertEqual(d.arrays['mode_raman_activities'][1], activity)
                self.assertEqual(d.arrays['mode_raman_depolarization'][1], depol)
                self.assertEqual(m['raman_records'][1]['source_number'], 7)
                self.assertEqual(m['raman_unit_evidence']['declaration'], 'official manual definition, not printed unit')
                self.assertIn('static polarizability', m['raman_response'])
        text = (DATA / 'orca6-dvb-raman.out').read_text().replace('Program Version 6.0.1', 'Program Version 9.9.9')
        unknown = read_out(self.temporary_source(text))
        self.assertEqual(unknown.metadata['modes']['raman_activity_unit'], 'unknown')
        self.assertTrue(any('version is unverified' in d for d in unknown.metadata['diagnostics']))

    def test_real_symmetry_matrix_has_original_cartesian_values(self):
        d = read_out(DATA / 'orca6-dvb-ir.out')
        # Native block has ten columns, a symmetry-label row, and nonzero T/R.
        self.assertEqual(d.arrays['orca_native_modes'][0, 0, 2], .223607)
        self.assertEqual(d.arrays['orca_native_modes'][9, 0, 0], -.020024)
        self.assertEqual(d.arrays['mode_displacements'][3, 0, 0], -.020024)
        np.testing.assert_allclose(np.linalg.norm(d.arrays['mode_display_displacements'], axis=2).max(axis=1), 1)

    def test_real_legacy_hess_pair_full_native_modes_and_masses(self):
        out = read_out(DATA / 'orca4-ts.out')
        hess = read_hess(DATA / 'orca4-ts.hess', DATA / 'orca4-ts.out')
        self.assertEqual(hess.metadata['program_version'], '4.0.1.2')
        self.assertEqual(hess.metadata['calculation_status'], 'normal')
        self.assertEqual(hess.arrays['atomic_numbers'].tolist(), [6, 17, 1, 1, 1, 9])
        np.testing.assert_equal(hess.arrays['atomic_masses'], [12.011, 35.453, 1.008, 1.008, 1.008, 18.998])
        np.testing.assert_allclose(hess.arrays['positions'][0], np.array([-3.714532101532, -.829647453420, .024120978028]) * BOHR_ANGSTROM, rtol=0, atol=1e-12)
        self.assertEqual(hess.arrays['mode_frequencies'][0], -503.235928)
        self.assertEqual(hess.arrays['orca_hessian'][0, 0], -.069820446273)
        self.assertEqual(hess.arrays['orca_hessian'][0, 17], -.0011000806928)
        np.testing.assert_allclose(hess.arrays['orca_native_modes'], out.arrays['orca_native_modes'], rtol=0, atol=5.1e-7)
        np.testing.assert_allclose(hess.arrays['orca_native_frequencies'], out.arrays['orca_native_frequencies'], rtol=0, atol=.0051)
        self.assertEqual(hess.metadata['source_coordinate_unit'], 'bohr')
        self.assertEqual(hess.metadata['paired_output']['sha256'], out.metadata['source']['sha256'])
        self.assertEqual(hess.metadata['charge'], -1)
        out_sha = out.metadata['source']['sha256']
        for record in hess.metadata['energies'] + hess.metadata['charges'] + hess.metadata['thermochemistry']:
            self.assertEqual(record['source']['sha256'], out_sha)
        self.assertEqual(hess.metadata['dipole']['source']['sha256'], out_sha)
        self.assertEqual(hess.metadata['modes']['evidence']['source']['sha256'], hess.metadata['source']['sha256'])
        self.assertEqual(hess.metadata['orca_spectra'][0]['source']['sha256'], hess.metadata['source']['sha256'])
        np.testing.assert_equal(hess.arrays['dipole'], [5.77764, .01102, -.08198])
        for d in [out, hess]:
            self.assertNotIn('mode_ir_intensities', d.arrays)
            ir = d.metadata['orca_spectra'][0]
            self.assertEqual(next(c['unit'] for c in ir['columns'] if c['key'] == 'transition_squared'), 'unknown')
        self.assertEqual(out.metadata['orca_spectra'][0]['rows'][0]['transition_squared'], 573.889339)
        self.assertEqual(hess.metadata['orca_spectra'][0]['rows'][7]['transition_squared'], 573.8893)

    def test_hess_alone_does_not_claim_success_or_output_energy(self):
        d = read_hess(DATA / 'orca4-ts.hess')
        self.assertEqual(d.metadata['calculation_status'], 'unknown')
        self.assertEqual(d.metadata['energies'], [])
        self.assertIsNone(d.metadata['program_version'])
        self.assertNotIn('charge', d.metadata)
        with self.assertRaisesRegex(ValueError, 'job_index'):
            read_hess(DATA / 'orca4-ts.hess', job_index=1)

    def test_real_modern_hess_pair_with_translated_origin_and_ir_precision(self):
        out = read_out(DATA / 'orca6.1-pentane.out')
        data = read_hess(DATA / 'orca6.1-pentane.hess', DATA / 'orca6.1-pentane.out')
        self.assertEqual(data.metadata['program_version'], '6.1.0')
        self.assertEqual(data.metadata['calculation_status'], 'normal')
        self.assertEqual(data.arrays['atomic_numbers'].tolist(), [6] * 5 + [1] * 12)
        self.assertEqual(data.arrays['orca_hessian'].shape, (51, 51))
        self.assertAlmostEqual(data.arrays['orca_hessian'][0, 0], .48598253990, places=11)
        self.assertAlmostEqual(data.arrays['mode_frequencies'][0], 111.88757938294553, places=10)
        self.assertEqual(len(data.arrays['mode_frequencies']), 45)
        np.testing.assert_allclose(data.arrays['orca_native_frequencies'], out.arrays['orca_native_frequencies'], atol=.0051, rtol=0)
        np.testing.assert_allclose(data.arrays['orca_native_modes'], out.arrays['orca_native_modes'], atol=5.1e-7, rtol=0)
        shift = data.metadata['paired_geometry_translation_angstrom']
        np.testing.assert_allclose(data.arrays['positions'] + shift, out.arrays['positions'], atol=6e-7, rtol=0)
        self.assertGreater(np.linalg.norm(shift), .2)
        # HESS has more precision than OUT; retain its nonzero value, not OUT's 0.00.
        self.assertEqual(data.arrays['mode_ir_intensities'][0], .00005399)
        self.assertEqual(data.metadata['modes']['ir_unit'], 'km/mol')
        table = data.metadata['orca_spectra'][0]
        self.assertEqual([c['key'] for c in table['columns']], ['frequency', 'eps', 'intensity', 'tx', 'ty', 'tz'])
        self.assertEqual(table['unit_evidence']['source']['sha256'], out.metadata['source']['sha256'])
        self.assertFalse(data.metadata['modes']['mass_weighting_applied_by_reader'])
        self.assertNotIn('mode_raman_activities', data.arrays)
        directory = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(directory.cleanup)
        manifest = save_dataset(data, Path(directory.name) / 'data')
        restored = load_dataset(manifest.parent)
        np.testing.assert_array_equal(restored.arrays['mode_ir_intensities'], data.arrays['mode_ir_intensities'])
        self.assertEqual(restored.metadata['paired_output'], data.metadata['paired_output'])

    def test_modern_hess_without_out_preserves_values_but_not_inferred_units(self):
        data = read_hess(DATA / 'orca6.1-pentane.hess')
        self.assertIsNone(data.metadata['program_version'])
        self.assertEqual(data.metadata['modes']['ir_unit'], 'unknown')
        self.assertEqual(data.arrays['mode_ir_intensities'][0], .00005399)
        self.assertNotIn('paired_output', data.metadata)

    def test_modern_hess_rejects_changed_ir_identity_and_mass(self):
        text = (DATA / 'orca6.1-pentane.hess').read_text()
        changes = [text.replace('0.00005399', '1.00005399'),
                   text.replace('C     12.01100', 'C     13.01100', 1),
                   text.replace('4.823190152364', '4.923190152364', 1)]
        for changed in changes:
            with self.subTest(changed=changed[:20]), self.assertRaises(ValueError):
                read_hess(self.temporary_source(changed, '.hess'), DATA / 'orca6.1-pentane.out')

    def test_modern_hess_requires_explicit_six_column_header(self):
        text = (DATA / 'orca6.1-pentane.hess').read_text().replace('wavenumber eps Int TX TY TZ', 'unknown column definition')
        with self.assertRaisesRegex(ValueError, 'Unverified ORCA HESS spectrum layout'):
            read_hess(self.temporary_source(text, '.hess'))

    def test_separate_legacy_raman_hess_layout_has_real_raw_activity(self):
        d = read_hess(ROOT / 'validation/shared/data/regression/orca/orca3-raman.hess')
        self.assertEqual(d.arrays['mode_frequencies'][0], 1292.217629)
        np.testing.assert_equal(d.arrays['mode_raman_activities'][:3], [1.5128, 1.5204, 1.5313])
        np.testing.assert_equal(d.arrays['mode_raman_depolarization'][:3], [.75, .75, .75])
        self.assertEqual(d.metadata['modes']['raman_activity_unit'], 'unknown')
        self.assertIsNone(d.metadata['program_version'])
        self.assertNotIn('paired_output', d.metadata)

    def test_new_job_marker_does_not_add_an_empty_first_job(self):
        text = (DATA / 'orca6-dvb-ir.out').read_text()
        text = text.replace('CARTESIAN COORDINATES (ANGSTROEM)', 'JOB NUMBER 1\nCARTESIAN COORDINATES (ANGSTROEM)', 1)
        path = self.temporary_source(text + '\nJOB NUMBER 2\nFINAL SINGLE POINT ENERGY -1.0\n')
        jobs = inspect_out(path)['jobs']
        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[1]['version'], '6.0.1')
        self.assertEqual(jobs[1]['status'], 'incomplete')
        with self.assertRaisesRegex(ValueError, 'no explicit geometry'):
            read_out(path, 1)

    def test_concatenated_jobs_remain_separate_and_incomplete_is_not_success(self):
        text = (DATA / 'orca6-dvb-ir.out').read_text()
        path = self.temporary_source(text + '\n' + text.replace('ORCA TERMINATED NORMALLY', 'run interrupted'))
        jobs = inspect_out(path)['jobs']
        self.assertEqual([j['status'] for j in jobs], ['normal', 'incomplete'])
        d = read_out(path, 1)
        self.assertEqual(d.metadata['calculation_status'], 'incomplete')
        self.assertEqual(d.metadata['energy_selection']['status'], 'unavailable')
        self.assertIsNone(d.metadata['energy_selection']['record_id'])
        self.assertTrue(d.metadata['energies'])
        self.assertGreater(d.metadata['orca_spectra'][0]['rows'][0]['line_start'], len(text.splitlines()))
        failed = read_out(self.temporary_source(text.replace('ORCA TERMINATED NORMALLY', 'ORCA finished by error termination')))
        self.assertEqual(failed.metadata['calculation_status'], 'failed')
        self.assertIsNone(failed.metadata['energy_selection']['record_id'])

    def test_second_job_does_not_inherit_geometry(self):
        text = (DATA / 'orca6-dvb-ir.out').read_text() + '\nProgram Version 6.0.1\nFINAL SINGLE POINT ENERGY -1.0\nORCA TERMINATED NORMALLY\n'
        with self.assertRaisesRegex(ValueError, 'no explicit geometry'):
            read_out(self.temporary_source(text), 1)

    def test_missing_ir_rows_are_not_zero_filled(self):
        text = (DATA / 'orca6-dvb-ir.out').read_text()
        line = next(s for s in text.splitlines() if '43.87   0.000005' in s)
        d = read_out(self.temporary_source(text.replace(line + '\n', '')))
        self.assertNotIn('mode_ir_intensities', d.arrays)
        self.assertEqual(len(d.metadata['orca_spectra'][0]['rows']), 53)
        self.assertTrue(any('without zero filling' in s for s in d.metadata['diagnostics']))

    def test_unknown_unit_and_missing_mode_table_are_explicit(self):
        text = (DATA / 'orca6-dvb-ir.out').read_text()
        d = read_out(self.temporary_source(text.replace('L/(mol*cm) km/mol    a.u.', 'unit-not-specified')))
        self.assertEqual(d.metadata['modes']['ir_unit'], 'unknown')
        before, rest = text.split('NORMAL MODES', 1)
        _, after = rest.split('IR SPECTRUM', 1)
        d = read_out(self.temporary_source(before + 'IR SPECTRUM' + after))
        self.assertNotIn('modes', d.metadata)
        self.assertEqual(len(d.metadata['orca_frequency_records']), 60)
        self.assertTrue(any('normal coordinates missing' in s for s in d.metadata['diagnostics']))

    def test_incomplete_hess_matrix_and_missing_sections_fail(self):
        text = (DATA / 'orca4-ts.hess').read_text()
        row = next(s for s in text.splitlines() if '-6.9820446273E-02' in s)
        with self.assertRaisesRegex(ValueError, 'Incomplete ORCA'):
            read_hess(self.temporary_source(text.replace(row + '\n', '', 1), '.hess'))
        with self.assertRaisesRegex(ValueError, 'Required ORCA HESS section missing'):
            read_hess(self.temporary_source(text.replace('$normal_modes', '$unsupported'), '.hess'))

    def test_atom_identity_and_frequency_mismatch_fail_pairing(self):
        text = (DATA / 'orca4-ts.hess').read_text()
        for changed in [text.replace(' Cl    35.45300', ' F     35.45300'),
                        text.replace('-3.714532101532', '-3.014532101532'),
                        text.replace('-503.235928', '-603.235928')]:
            with self.subTest(change=changed[:20]), self.assertRaises(ValueError):
                read_hess(self.temporary_source(changed, '.hess'), DATA / 'orca4-ts.out')

    def test_atomic_charge_order_and_ir_frequency_mismatch_fail(self):
        text = (DATA / 'orca6-dvb-ir.out').read_text()
        charge_line = next(s for s in text.splitlines() if re.match(r'\s*0 C\s*:', s))
        with self.assertRaisesRegex(ValueError, 'charge table'):
            read_out(self.temporary_source(text.replace(charge_line, charge_line.replace('0 C', '0 H'))))
        with self.assertRaisesRegex(ValueError, 'frequencies disagree'):
            read_out(self.temporary_source(text.replace('43.87   0.000005', '44.87   0.000005')))

    def test_dataset_roundtrip_preserves_native_arrays_and_evidence(self):
        d = read_hess(DATA / 'orca4-ts.hess', DATA / 'orca4-ts.out')
        with tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT)) as directory:
            save_dataset(d, directory)
            loaded = load_dataset(directory)
            self.assertEqual(loaded.metadata, d.metadata)
            for key in d.arrays:
                np.testing.assert_array_equal(loaded.arrays[key], d.arrays[key])


if __name__ == '__main__':
    unittest.main()
