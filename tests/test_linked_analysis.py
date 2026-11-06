"""Scientific source identity survives plot filtering, mode overlap and picking."""
from copy import deepcopy
import unittest

import numpy as np

from qcblender.data import Dataset
from qcblender.linked_analysis import atom_records, irc_frame_plan, linked_plot, nearest_records, ray_spheres
from qcblender.result_tables import make_result_set
from test_spectroscopy import sample_data


class LinkedAnalysisTests(unittest.TestCase):
    def modes(self):
        data = sample_data()
        data.metadata['source'] = {'sha256': 'a' * 64}
        data.metadata['selected_job'] = 2
        data.metadata['modes']['source_numbers'] = [11, 12, 14]
        return data

    def atoms(self):
        table = make_result_set(id='charges', kind='atomic_property', title='Charges', method='Mulliken',
            columns=[dict(key='atom', label='Atom', unit='1-based'), dict(key='value', label='Charge', unit='e')],
            rows=[dict(id='O7', atom=7, value=-.8, target={'atoms': [6]}),
                  dict(id='H2', atom=2, value=.4, target={'atoms': [1]}),
                  dict(id='H3', atom=3, value=None, target={'atoms': [2]})], source={'sha256': 'b' * 64})
        return Dataset({'source': {'sha256': 'b' * 64}, 'result_sets': [table]}, {})

    def test_mode_identity_and_axes_do_not_use_visible_index(self):
        data = self.modes()
        before = deepcopy(data)
        ir = linked_plot(data, 'IR')
        raman = linked_plot(data, 'RAMAN')
        self.assertEqual(ir['source']['selected_job'], 2)
        self.assertEqual(ir['records'][0]['row'], '11')
        self.assertEqual(ir['records'][0]['target'], {'mode_index': 0})
        self.assertIsNone(raman['records'][0]['value'])
        refs = raman['plots'][0]['series'][1]['references']
        self.assertEqual([r['row'] for r in refs], ['12', '14'])
        self.assertNotEqual(ir['plots'][0]['y_unit'], ir['plots'][0]['y2_unit'])
        for name in data.arrays:
            np.testing.assert_array_equal(data.arrays[name], before.arrays[name])

    def test_degenerate_peak_returns_all_candidates(self):
        data = self.modes()
        data.arrays['mode_frequencies'][2] = 1000.
        model = linked_plot(data, 'IR')
        refs = nearest_records(model['plots'][0], 1000.3, 2.)
        self.assertEqual([r['row'] for r in refs], ['12', '14'])
        self.assertEqual(nearest_records(model['plots'][0], 1600., 2.), [])

    def test_filter_sort_keeps_source_numbers_and_full_range(self):
        data = self.atoms()
        before = deepcopy(data.metadata)
        full = linked_plot(data, 'ATOMS')
        filtered = linked_plot(data, 'ATOMS', table_id='charges', column='value',
                               filters={'column': 'value', 'minimum': 0., 'sort_by': 'value', 'descending': True})
        self.assertEqual(full['plots'][0]['ranges']['y'], filtered['plots'][0]['ranges']['y'])
        refs = filtered['plots'][0]['series'][0]['references']
        self.assertEqual([r['row'] for r in refs], ['H2'])
        self.assertEqual(refs[0]['target'], {'atoms': [1]})
        self.assertEqual(atom_records(full, [6])[0]['row'], 'O7')
        self.assertIsNone(atom_records(full, [2])[0]['value'])
        self.assertEqual(data.metadata, before)

    def test_duplicate_atomic_records_are_not_averaged(self):
        data = self.atoms()
        data.metadata['result_sets'][0]['rows'].append(dict(id='O7-other', atom=7, value=.2, target={'atoms': [6]}))
        refs = atom_records(linked_plot(data, 'ATOMS'), [6])
        self.assertEqual([r['value'] for r in refs], [-.8, .2])

    def test_nonatomic_table_has_no_guessed_targets(self):
        data = self.atoms()
        for row in data.metadata['result_sets'][0]['rows']:
            del row['target']
        with self.assertRaisesRegex(ValueError, 'verified source atoms'):
            linked_plot(data, 'ATOMS', table_id='charges')

    def test_irc_source_steps_and_video_hold_are_separate(self):
        data = Dataset({'source': {'sha256': 'c' * 64}}, {'irc_energies': np.array([-1., -.9, -1.1])})
        plot = linked_plot(data, 'IRC')['plots'][0]
        self.assertEqual(plot['series'][0]['kind'], 'line')
        self.assertEqual(nearest_records(plot, 2.2, .5)[0]['target'], {'frame': 2})
        plan = irc_frame_plan(53, 26, 28, hold=4, fps=24)
        self.assertEqual([r['source_step'] for r in plan], [26, 27, 28])
        self.assertEqual((plan[0]['frame_start'], plan[-1]['frame_end']), (1, 12))
        with self.assertRaises(ValueError):
            irc_frame_plan(3, 3, 2)

    def test_pick_frontmost_visible_atom_by_identity(self):
        centers = [[0., 0., 2.], [0., 0., 5.], [5., 0., 1.]]
        self.assertEqual(ray_spheres([0, 0, 0], [0, 0, 1], centers, [.4, .6, .5]), 0)
        self.assertEqual(ray_spheres([0, 0, 0], [0, 0, 1], centers, [.4, .6, .5], [False, True, True]), 1)
        self.assertIsNone(ray_spheres([0, 0, 0], [0, 0, -1], centers, [.4, .6, .5]))


if __name__ == '__main__':
    unittest.main()
