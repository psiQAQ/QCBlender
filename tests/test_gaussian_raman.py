import csv
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

from qcblender.data import Dataset
from qcblender.gaussian_raman import attach_gaussian_raman, parse_raman, raman_result_set
from qcblender.spectroscopy import spectrum, spectrum_result_set


ROOT = Path(__file__).resolve().parents[1]
P02 = ROOT / 'validation/shared/data/public/gaussian-v2/P02/water_neutral_nbo_opt_freq.log'


class GaussianRamanTests(unittest.TestCase):
    def test_real_p02_native_values_and_identity(self):
        from qcblender.gaussian_log import read_log
        data = read_log(P02, job_index=1)
        attach_gaussian_raman(data, P02)
        np.testing.assert_allclose(data.arrays['mode_raman_activities'], [9.2669, 47.8203, 21.5551], rtol=0, atol=0)
        np.testing.assert_allclose(data.arrays['mode_raman_depolarization_p'], [.7246, .1791, .7500], rtol=0, atol=0)
        np.testing.assert_allclose(data.arrays['mode_raman_depolarization_u'], [.8403, .3038, .8571], rtol=0, atol=0)
        np.testing.assert_allclose(data.arrays['mode_frequencies'], [2170.0464, 4139.9847, 4391.0503], atol=0, rtol=0)
        modes = data.metadata['modes']
        self.assertEqual(modes['raman_source']['sha256'], hashlib.sha256(P02.read_bytes()).hexdigest())
        self.assertEqual(modes['raman_records'][0]['evidence'][1]['line'], 1924)
        self.assertEqual([p['source_number'] for p in spectrum(data, 'raman')['peaks']], [1, 2, 3])
        from qcblender.plot_data import spectrum_csv, spectrum_plot
        from qcblender.scientific_svg import render_svg
        import xml.etree.ElementTree as ET
        for kind in ('ir', 'raman'):
            result = spectrum(data, kind)
            self.assertEqual(len(list(csv.reader(spectrum_csv(result).splitlines()))), 2002)
            ET.fromstring(render_svg(spectrum_plot(result)))
        data.metadata['result_sets'] = [raman_result_set(data)] + [
            spectrum_result_set(data, spectrum(data, kind)) for kind in ('ir', 'raman')]
        data.validate()
        json_ready = json.dumps(data.metadata['result_sets'], allow_nan=False)
        self.assertIn('angstrom^4/amu', json_ready)

    def test_shared_table_boundary_rejects_nonfinite_weights_and_duplicate_modes(self):
        from copy import deepcopy
        from qcblender.gaussian_log import read_log
        data = attach_gaussian_raman(read_log(P02, job_index=1), P02)
        original = spectrum(data, 'raman')
        for bad in ('nonfinite', 'duplicate'):
            result = deepcopy(original)
            if bad == 'nonfinite':
                result['peaks'][0]['strength'] = float('nan')
            else:
                result['peaks'][1]['id'] = result['peaks'][0]['id']
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                spectrum_result_set(data, result)

    def test_shared_raman_table_preserves_missing_values_and_reasons(self):
        records = parse_raman([' activities (A**4/AMU)', ' 1', ' A',
                              ' Frequencies -- 1000', ' Raman Activ -- *****'])
        data = Dataset({'modes': {'raman_records': records,
                        'raman_source': {'filename': 'synthetic-negative.log', 'sha256': '0' * 64}}})
        table = raman_result_set(data)
        self.assertIsNone(table['rows'][0]['activity'])
        self.assertIn('activity', table['rows'][0]['missing_reasons'])
        self.assertIsNone(table['rows'][0]['depolarization_p'])

    def test_real_p04_transition_state_ir_keeps_imaginary_peak(self):
        from qcblender.gaussian_log import read_log, split_jobs
        path = ROOT / 'validation/shared/data/public/gaussian-v2/P04/ts.log'
        lines = path.read_text(encoding='utf-8').splitlines()
        job_index = next(index for index, (start, stop) in reversed(list(enumerate(split_jobs(lines))))
                         if any('Frequencies --' in line for line in lines[start:stop]))
        data = read_log(path, job_index=job_index)
        result = spectrum(data, 'ir')
        imaginary = [p for p in result['peaks'] if p['frequency_cm1'] < 0]
        self.assertTrue(imaginary)
        self.assertEqual(imaginary[0]['frequency_cm1'], -48.1468)
        self.assertEqual(imaginary[0]['source_value'], 189.8659)
        for peak in imaginary:
            self.assertTrue(peak['imaginary'])
            self.assertEqual(peak['strength'], float(data.arrays['mode_ir_intensities'][peak['mode_index']]))
            self.assertLess(result['parameters']['x_min_cm1'], peak['frequency_cm1'])
        self.assertEqual(result['diagnostics']['included_peaks'], len(data.arrays['mode_frequencies']))

    def test_missing_and_overflow_fields_stay_null(self):
        records = parse_raman([' activities (A**4/AMU)', ' 6 7', ' A A',
                              ' Frequencies -- -30.0000 1000.0000',
                              ' Raman Activ -- ******** 2.0', ' Depolar (P) -- 0.2 0.3'])
        self.assertEqual([r['source_number'] for r in records], [6, 7])
        self.assertIsNone(records[0]['activity'])
        self.assertIsNone(records[1]['depolarization_u'])
        self.assertIn('activity', records[0]['missing_reasons'])

    def test_reject_missing_units_repeated_analysis_and_bad_columns(self):
        base = [' activities (A**4/AMU)', ' 1', ' A', ' Frequencies -- 1000', ' Raman Activ -- 2']
        for lines in (base[1:], base + base, base + [' Raman Activ -- 3'], base[:-1] + [' Raman Activ -- 2 3'],
                      base[:-1] + [' Raman Activ -- invalid']):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                parse_raman(lines)

    def test_attach_checks_source_and_frequency_before_mutation(self):
        for metadata in ({'source': {'sha256': 'wrong'}, 'modes': {}, 'selected_job': 1},
                         {'source': {'sha256': hashlib.sha256(P02.read_bytes()).hexdigest()},
                          'modes': {}, 'selected_job': 1}):
            data = Dataset(metadata, {'mode_frequencies': np.array([1., 2., 3.])})
            with self.assertRaises(ValueError):
                attach_gaussian_raman(data, P02)
            self.assertNotIn('raman_records', data.metadata['modes'])

    def test_no_raman_in_optimization_job_is_not_synthesized(self):
        data = Dataset({'modes': {}, 'selected_job': 0,
                        'source': {'sha256': hashlib.sha256(P02.read_bytes()).hexdigest()}}, {})
        attach_gaussian_raman(data, P02)
        self.assertNotIn('raman_records', data.metadata['modes'])


if __name__ == '__main__':
    unittest.main()
