import csv
from io import StringIO
import unittest
import xml.etree.ElementTree as ET

import numpy as np

from qcblender.data import Dataset
from qcblender.plot_data import dataset_plot, result_set_plot, spectrum_csv, spectrum_plot
from qcblender.scientific_svg import render_svg
from qcblender.spectroscopy import spectrum
from test_spectroscopy import sample_data


class ScientificSVGTests(unittest.TestCase):
    def test_dense_levels_space_labels_without_moving_energies(self):
        energies = [0.5 + i * .00001 for i in range(48)]
        plot = {'x_range': [0, 2], 'y_range': [0, 1], 'series': [
            {'kind': 'levels', 'x': [1] * 48, 'y': energies,
             'point_labels': [str(i) for i in range(48)]}]}
        svg = render_svg(plot)
        self.assertEqual(svg, render_svg(plot))
        root = ET.fromstring(svg)
        labels = root.findall('.//*[@data-role="level-label"]')
        positions = sorted(float(label.get('y')) for label in labels)
        self.assertEqual(len(labels), 48)
        self.assertTrue(all(b - a >= 13 for a, b in zip(positions, positions[1:])))
        self.assertGreater(int(root.get('height')), 600)
        self.assertTrue(root.findall('.//*[@data-role="label-leader"]'))
        bottom = int(root.get('height')) - 123
        for line, energy in zip(root.findall('.//*[@data-role="energy-level"]'), energies):
            self.assertAlmostEqual(float(line.get('y1')), bottom - energy * (bottom - 65), places=3)

    def test_levels_accept_discrete_channels_and_frontier_view_only(self):
        table = {'title': 'Orbitals', 'method': 'source', 'columns': [
            {'key': 'spin', 'label': 'Spin', 'unit': ''},
            {'key': 'energy', 'label': 'Energy', 'unit': 'hartree'}],
            'rows': [dict(id=str(i), spin='alpha', number=i, energy=i / 10,
                          frontier='HOMO' if i == 5 else 'LUMO' if i == 6 else '') for i in range(1, 11)]}
        plot = result_set_plot(table, 'spin', 'energy', kind='levels',
                               label_mode='FRONTIER', energy_window=[.4, .7])
        self.assertEqual(plot['series'][0]['x'], [1] * 10)
        self.assertEqual(plot['series'][0]['y'], [i / 10 for i in range(1, 11)])
        root = ET.fromstring(render_svg(plot))
        labels = [n.text for n in root.findall('.//*[@data-role="level-label"]')]
        self.assertEqual(set(labels), {'4', '5 (HOMO)', '6 (LUMO)', '7'})
        plot = result_set_plot(table, 'spin', 'energy', kind='levels', label_mode='FRONTIER')
        self.assertEqual(sum(plot['series'][0]['label_mask']), 6)  # HOMO/LUMO union ±2
        with self.assertRaisesRegex(ValueError, 'mode'):
            result_set_plot(table, 'spin', 'energy', kind='levels', label_mode='bad')

    def test_spectrum_sticks_use_an_independent_physical_axis(self):
        result = spectrum(sample_data(), 'ir')
        plot = spectrum_plot(result)
        sticks = plot['series'][1]
        self.assertEqual(sticks['axis'], 'y2')
        included = [p for p in result['peaks'] if p['strength'] is not None]
        self.assertEqual(sticks['y'], [p['strength'] for p in included])
        self.assertEqual(sticks['x'], [p['display_frequency_cm1'] for p in included])
        self.assertNotEqual(plot['y_unit'], plot['y2_unit'])
        svg = render_svg(plot)
        self.assertIn('Integrated IR intensity', svg)
        plain = spectrum_plot(result, show_sticks=False, reverse_x=False)
        self.assertEqual(len(plain['series']), 1)
        self.assertFalse(plain['reverse_x'])
        self.assertEqual(plain['series'][0]['y'], plot['series'][0]['y'])
        limited = spectrum(sample_data(), 'ir', {'x_min_cm1': 500, 'x_max_cm1': 800})
        self.assertEqual(spectrum_plot(limited)['x_range'], [500, 800])
        # Changing only peak strength cannot change the curve's y transform.
        plot['series'][1]['y'] = [v * 100 for v in sticks['y']]
        ns = '{http://www.w3.org/2000/svg}'
        self.assertEqual(ET.fromstring(svg).find('.//' + ns + 'path').get('d'),
                         ET.fromstring(render_svg(plot)).find('.//' + ns + 'path').get('d'))

    def test_xml_escaping_axes_units_and_legend(self):
        plot = {'title': 'ESP <surface> & "density"', 'x_label': 'ESP', 'x_unit': 'kcal/mol',
                'y_label': 'Area', 'y_unit': 'angstrom^2',
                'series': [{'label': 'A & B < C', 'x': [-1, 0, 1], 'y': [2, 3, 4]}]}
        svg = render_svg(plot)
        root = ET.fromstring(svg)
        labels = ''.join(root.itertext())
        self.assertIn('ESP <surface> & "density"', labels)
        self.assertIn('A & B < C', labels)
        self.assertIn('kcal/mol', labels)
        self.assertIn('angstrom^2', labels)
        self.assertIsNone(root.find('.//{http://www.w3.org/2000/svg}script'))

    def test_four_finite_chart_types_and_missing_line_gap(self):
        for kind in ('line', 'stick', 'bar', 'levels'):
            root = ET.fromstring(render_svg({'series': [{'kind': kind, 'label': kind,
                    'x': [1, 2, 3], 'y': [2, None, -1], 'point_labels': ['HOMO', '', 'LUMO']}]}))
            if kind == 'line':
                path = root.find('.//{http://www.w3.org/2000/svg}path')
                self.assertEqual(path.get('d').count('M'), 2)
                self.assertNotIn('L', path.get('d'))

    def test_reject_nonfinite_bad_shape_and_invalid_kind(self):
        for series in ({'x': [1], 'y': [float('inf')]}, {'x': [1, 2], 'y': [1]},
                       {'kind': 'pie', 'x': [1], 'y': [1]}, {'x': [None], 'y': [None]}):
            with self.assertRaises(ValueError):
                render_svg({'series': [series]})
        with self.assertRaises(ValueError):
            render_svg({'title': 'bad\x00text', 'series': [{'x': [1], 'y': [2]}]})

    def test_real_spectrum_csv_and_svg_share_values(self):
        result = spectrum(sample_data(), 'raman')
        rows = list(csv.DictReader(StringIO(spectrum_csv(result))))
        self.assertEqual(float(rows[10]['density']), result['y'][10])
        peaks = list(csv.DictReader(StringIO(spectrum_csv(result, peaks=True))))
        self.assertEqual(peaks[0]['strength'], '')
        self.assertIn('Imaginary', peaks[0]['excluded_reason'])
        self.assertIn('common prefactor omitted', peaks[1]['strength_unit'])
        root = ET.fromstring(render_svg(spectrum_plot(result)))
        self.assertIn('Raman (non-resonant Stokes)', ''.join(root.itertext()))

    def test_external_contribution_distribution_and_level_tables(self):
        for title, kind, categorical in [('IGMH contributions', 'bar', True),
                ('MO composition', 'bar', True), ('ALIE distribution', 'line', False),
                ('MO levels', 'levels', False)]:
            table = {'title': title, 'method': 'source method',
                     'columns': [{'key': 'x', 'label': 'Source coordinate', 'unit': 'source unit'},
                                 {'key': 'y', 'label': 'Contribution', 'unit': '% (source denominator)'}],
                     'rows': [{'id': 'one', 'x': 1, 'y': 2}, {'id': 'two', 'x': 2, 'y': None}]}
            plot = result_set_plot(table, 'x', 'y', kind=kind, categorical=categorical)
            self.assertIsNone(plot['series'][0]['y'][1])
            self.assertIn('source denominator', render_svg(plot))

    def test_categorical_labels_without_physical_units_are_accepted(self):
        table = {'title': 'Atom contributions', 'method': 'Hirshfeld',
                 'columns': [{'key': 'atom', 'label': 'Atom', 'unit': ''},
                             {'key': 'value', 'label': 'Contribution', 'unit': '%'}],
                 'rows': [{'id': 'a', 'atom': 'O1', 'value': 70}, {'id': 'b', 'atom': 'H2', 'value': 30}]}
        plot = result_set_plot(table, 'atom', 'value', kind='bar', categorical=True)
        self.assertIn('O1', render_svg(plot))
        with self.assertRaises(ValueError):
            result_set_plot(table, 'atom', 'value', categorical=False)
        table['columns'][1]['unit'] = ''
        with self.assertRaises(ValueError):
            result_set_plot(table, 'atom', 'value', categorical=True)

    def test_existing_irc_mayer_profile_and_esp_adapters(self):
        data = Dataset({'analysis': {'area_bins': [{'center': -1, 'area': 3}, {'center': 2, 'area': 4}],
                                    'distribution_center_unit': 'kcal/mol', 'area_unit': 'angstrom^2'},
                        'profile': {'field': {'unit': 'e/bohr^3'}}},
                       {'irc_energies': np.array([-10., -9.]), 'mayer_pairs': np.array([[1, 2]]),
                        'mayer_orders': np.array([[1.], [.9]]), 'profile_distance': np.array([0., 1.]),
                        'profile_values': np.array([2., 3.]), 'profile_valid': np.array([True, False])})
        for kind in ('irc', 'mayer', 'profile', 'esp_area', 'alie_area'):
            self.assertIn('<svg', render_svg(dataset_plot(data, kind)))
        self.assertIsNone(dataset_plot(data, 'profile')['series'][0]['y'][1])
        self.assertEqual(dataset_plot(data, 'mayer')['series'][0]['label'], 'Atoms 1–2')

    def test_restricted_levels_preserve_total_occupations(self):
        data = Dataset({'orbitals': {'kind': 'restricted', 'energy_unit': 'hartree'}},
                       {'mo_occs': np.array([2., 0.]), 'mo_energies': np.array([-.4, .1])})
        plot = dataset_plot(data, 'orbitals')
        self.assertEqual(plot['series'][0]['point_labels'], ['1 occ=2', '2 occ=0'])
        self.assertIn('Restricted spatial orbitals', render_svg(plot))


if __name__ == '__main__':
    unittest.main()
