import json
import math
import unittest

import numpy as np

from qcblender.data import Dataset
from qcblender.spectroscopy import spectrum, stokes_weight, unit_area_kernel


def sample_data():
    return Dataset({'modes': {'frequency_unit': 'cm^-1', 'ir_unit': 'km/mol',
                             'raman_activity_unit': 'angstrom^4/amu', 'raman_response': 'static'}},
                   {'mode_frequencies': np.array([-50., 1000., 2000.]),
                    'mode_ir_intensities': np.array([5., 10., 20.]),
                    'mode_raman_activities': np.array([1., 2., 3.])})


class SpectroscopyTests(unittest.TestCase):
    def test_kernels_have_unit_area_and_fwhm(self):
        x = np.linspace(-100000, 100000, 1000001)
        for kind in ('gaussian', 'lorentzian'):
            with self.subTest(kind=kind):
                kernel = unit_area_kernel(x, 16, kind)
                self.assertAlmostEqual(float(np.trapezoid(kernel, x)), 1., delta=.00006)
                center, half = unit_area_kernel([0, 8], 16, kind)
                self.assertAlmostEqual(half / center, .5, places=14)

    def test_ir_preserves_area_and_imaginary_identity(self):
        data = sample_data()
        result = spectrum(data, 'ir', {'points': 10001})
        self.assertAlmostEqual(float(np.trapezoid(result['y'], result['x'])), 35., places=10)
        self.assertEqual(result['peaks'][0]['frequency_cm1'], -50)
        self.assertEqual(result['peaks'][0]['strength'], 5.)
        self.assertTrue(result['peaks'][0]['imaginary'])
        self.assertLess(result['parameters']['x_min_cm1'], -50)
        self.assertEqual(result['strength_unit'], 'km/mol')
        json.dumps(result, allow_nan=False)

    def test_zero_frequency_excluded_but_negative_ir_peak_broadened(self):
        data = sample_data()
        data.arrays['mode_frequencies'][1] = 0
        result = spectrum(data, 'ir', {'points': 10001})
        self.assertIsNone(result['peaks'][1]['strength'])
        self.assertIn('Zero-frequency', result['peaks'][1]['excluded_reason'])
        x = np.asarray(result['x'])
        self.assertGreater(result['y'][int(np.argmin(abs(x + 50)))], .25)
        self.assertEqual(result['diagnostics']['included_peaks'], 2)

    def test_stokes_formula_against_independent_scalar_expression(self):
        nu, activity, laser, temperature = 1000, 2, 532, 298.15
        expected = activity * (1e7 / laser - nu)**4 / (nu * (1 - math.exp(
            -6.62607015e-34 * 299792458 * nu * 100 / (1.380649e-23 * temperature))))
        self.assertAlmostEqual(stokes_weight(nu, activity) / expected, 1., places=14)
        self.assertGreater(stokes_weight(nu, activity, temperature_kelvin=1000), stokes_weight(nu, activity))

    def test_display_scaling_does_not_change_stokes_weight(self):
        data = sample_data()
        original, scaled = spectrum(data, 'raman'), spectrum(data, 'raman', {'frequency_scale': .5})
        for a, b in zip(original['peaks'], scaled['peaks']):
            self.assertEqual(a['strength'], b['strength'])
            self.assertEqual(a['frequency_cm1'], b['frequency_cm1'])
            self.assertEqual(a['display_frequency_cm1'] * .5, b['display_frequency_cm1'])

    def test_missing_activity_and_non_stokes_are_not_zero(self):
        data = sample_data()
        data.arrays['mode_frequencies'] = np.array([1000., 2000., 30000.])
        data.metadata['modes']['raman_records'] = [{'source_number': 6, 'activity': None},
            {'source_number': 7, 'activity': 2}, {'source_number': 8, 'activity': 3}]
        result = spectrum(data, 'raman')
        self.assertIsNone(result['peaks'][0]['source_value'])
        self.assertIsNone(result['peaks'][2]['strength'])
        self.assertEqual(result['peaks'][1]['source_number'], 7)
        self.assertEqual(result['diagnostics']['included_peaks'], 1)

    def test_reject_invalid_parameters_and_units(self):
        for parameters in ({'fwhm_cm1': 0}, {'frequency_scale': float('nan')}, {'points': 1},
                           {'line_shape': 'unknown'}, {'x_min_cm1': 3000, 'x_max_cm1': 2000}, {'other': 2}):
            with self.subTest(parameters=parameters), self.assertRaises(ValueError):
                spectrum(sample_data(), 'ir', parameters)
        data = sample_data()
        del data.metadata['modes']['raman_activity_unit']
        with self.assertRaises(ValueError):
            spectrum(data, 'raman')
        for nu in (0, -1, 30000):
            with self.assertRaises(ValueError):
                stokes_weight(nu, 1)

    def test_native_mode_numbers_and_unknown_raman_response(self):
        data = sample_data()
        data.metadata['modes']['source_numbers'] = [6, 7, 8]
        self.assertEqual([p['source_number'] for p in spectrum(data, 'ir')['peaks']], [6, 7, 8])
        self.assertEqual([p['source_number'] for p in spectrum(data, 'raman')['peaks']], [6, 7, 8])
        data.metadata['modes']['raman_response'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'static polarizability'):
            spectrum(data, 'raman')


if __name__ == '__main__':
    unittest.main()
