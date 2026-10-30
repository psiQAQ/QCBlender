from pathlib import Path
import unittest

import numpy as np

from qcblender.data import Dataset
from qcblender.geometry_comparison import (display_path_dataset, keyframe_plan, mode_identity,
                                           next_raw_frame, rigid_fit, vibration_cycle)


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'validation/shared/data/public/gaussian-v2'


class GeometryComparisonTests(unittest.TestCase):
    def test_proper_rotation_translation_and_unmodified_sources(self):
        reference = np.array([[0., 0, 0], [1, 0, 0], [0, 2, 0], [0, 0, 3]])
        moving = reference @ np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]]) + [4, -2, 1]
        before = moving.copy()
        result = rigid_fit(reference, moving, [6, 1, 7, 8], [6, 1, 7, 8])
        transformed = moving @ np.array(result['rotation_rows']) + result['translation_angstrom']
        np.testing.assert_allclose(transformed, reference, atol=1e-14)
        np.testing.assert_array_equal(moving, before)
        self.assertLess(result['rmsd_angstrom'], 1e-14)
        self.assertAlmostEqual(result['rotation_determinant'], 1.)
        self.assertTrue(result['rotation_unique'])

    def test_mirror_geometry_is_not_silently_reflected(self):
        reference = np.array([[0., 0, 0], [1, 0, 0], [0, 2, 0], [0, 0, 3]])
        result = rigid_fit(reference, reference * [-1, 1, 1], [6, 1, 7, 8], [6, 1, 7, 8])
        self.assertAlmostEqual(result['rotation_determinant'], 1.)
        self.assertGreater(result['rmsd_angstrom'], .1)

    def test_explicit_mapping_and_subset_define_rmsd(self):
        reference = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0]])
        moving = reference[[2, 0, 1]] + [3, 1, 2]
        with self.assertRaises(ValueError):
            rigid_fit(reference, moving, [6, 7, 8], [8, 6, 7])
        result = rigid_fit(reference, moving, [6, 7, 8], [8, 6, 7], [(0, 1), (1, 2), (2, 0)])
        self.assertLess(result['rmsd_angstrom'], 1e-14)
        for pairs in ([(0, 1), (0, 2)], [(0, 9)], [(0, 0)], [(True, 1)]):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                rigid_fit(reference, moving, [6, 7, 8], [8, 6, 7], pairs)

    def test_collinear_fit_reports_nonunique_rotation_for_display(self):
        result = rigid_fit([[0, 0, 0], [1, 0, 0]], [[0, 1, 0], [0, 2, 0]], [1, 1], [1, 1])
        self.assertFalse(result['rotation_unique'])
        self.assertLess(result['rmsd_angstrom'], 1e-14)
        self.assertIn('display_only', result['purpose'])

    def test_real_p06_frames_retain_identities_without_static_properties(self):
        from qcblender.xyz import read_xyz
        data = read_xyz(PUBLIC / 'P06/p04-three-frames.xyz')
        before = {key: value.copy() for key, value in data.arrays.items()}
        plan = keyframe_plan(data, 'trajectory', [1, 2, 3], align=True)
        self.assertEqual([item['geometry']['step'] for item in plan], [1, 2, 3])
        self.assertEqual([item['geometry']['step_record']['sha256'] for item in plan],
                         [r['sha256'] for r in data.metadata['trajectory']['frames']])
        stripped = display_path_dataset(data, 'trajectory')
        self.assertTrue(stripped.metadata['display_only'])
        self.assertNotIn('modes', stripped.metadata)
        self.assertEqual(stripped.metadata['fields'], [])
        stripped.validate()
        for key, value in before.items():
            np.testing.assert_array_equal(data.arrays[key], value)
        with self.assertRaises(ValueError):
            keyframe_plan(data, 'trajectory', [1, 4])

    def test_real_p04_1_27_53_match_p06_representative_coordinates(self):
        from qcblender.irc import import_irc
        from qcblender.xyz import read_xyz
        data = import_irc(PUBLIC / 'P04/steps.csv')
        representatives = read_xyz(PUBLIC / 'P06/p04-three-frames.xyz')
        plan = keyframe_plan(data, 'irc', [1, 27, 53], align=True, spacing_angstrom=0)
        for item, coordinates in zip(plan, representatives.arrays['trajectory_positions']):
            np.testing.assert_allclose(item['source_positions_angstrom'], coordinates, atol=5e-9, rtol=0)
            self.assertTrue(item['geometry']['step_record']['sha256'])
        display_path_dataset(data, 'irc').validate()

    def test_single_cycle_has_no_duplicate_endpoint(self):
        plan = vibration_cycle(48, 24, 3)
        self.assertEqual((plan['frame_start'], plan['frame_end']), (3, 50))
        self.assertEqual(len(plan['phases_radian']), 48)
        self.assertEqual(plan['phases_radian'][0], 0)
        self.assertLess(plan['phases_radian'][-1], 2 * np.pi)
        actual_phases = [2 * np.pi * frame / 48 + plan['phase_offset_radian'] for frame in range(3, 51)]
        np.testing.assert_allclose(actual_phases, plan['phases_radian'], atol=1e-14)
        self.assertEqual(plan['cycles_per_second'], .5)
        with self.assertRaises(ValueError):
            vibration_cycle(2)

    def test_raw_playback_never_interpolates_or_infers_time(self):
        self.assertEqual(next_raw_frame(1, 3), (2, False))
        self.assertEqual(next_raw_frame(3, 3), (3, True))
        self.assertEqual(next_raw_frame(3, 3, True), (1, False))
        with self.assertRaises(ValueError):
            next_raw_frame(0, 3)

    def test_orca_zero_based_source_number_is_distinct_from_mode_index(self):
        data = Dataset({'modes': {'source_numbers': [0, 6, 7], 'source_number_base': 0}},
                       {'mode_frequencies': np.array([0., -50., 1000.])})
        self.assertEqual(mode_identity(data, 0)['source_number'], 0)
        self.assertEqual(mode_identity(data, 2)['source_number'], 7)
        self.assertEqual(mode_identity(data, 2)['mode_index'], 2)
        self.assertTrue(mode_identity(data, 1)['imaginary'])


if __name__ == '__main__':
    unittest.main()
