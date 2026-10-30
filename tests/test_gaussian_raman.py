import csv
import hashlib
from pathlib import Path
import unittest

import numpy as np

from qcblender.data import Dataset
from qcblender.gaussian_raman import attach_gaussian_raman, parse_raman
from qcblender.spectroscopy import spectrum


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
        data.validate()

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
        for lines in (base[1:], base + base, base[:-1] + [' Raman Activ -- 2 3'],
                      base[:-1] + [' Raman Activ -- invalid']):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                parse_raman(lines)

    def test_attach_checks_source_and_frequency_before_mutation(self):
        for metadata in ({'source': {'sha256': 'wrong'}, 'modes': {}, 'selected_job': 1},
                         {'modes': {}, 'selected_job': 1}):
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
