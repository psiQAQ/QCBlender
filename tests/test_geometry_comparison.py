from pathlib import Path
import unittest

import numpy as np

from qcblender.data import Dataset
from qcblender.geometry_comparison import (display_path_dataset, keyframe_plan, mode_identity,
                                           next_raw_frame, rigid_fit, vibration_cycle, keyframe_summary,
                                           vibration_camera_bounds, camera_bounds_check, camera_fit_plan)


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

    def test_keyframe_defaults_deduplicate_and_extrema_use_available_source_records(self):
        from qcblender.xyz import read_xyz
        from qcblender.irc import import_irc
        path = read_xyz(PUBLIC / 'P06/p04-three-frames.xyz')
        summary = keyframe_summary(path, 'trajectory')
        self.assertEqual(summary['default_frames'], [1, 2, 3])
        self.assertEqual(summary['energy_available_count'], 0)
        for count, expected in [(1, [1]), (2, [1, 2])]:
            meta = dict(path.metadata)
            meta.pop('trajectory')
            meta['optimization'] = dict(status='available', array='optimization_positions',
                                        steps=[{'energy': None}] * count)
            arrays = dict(path.arrays, optimization_positions=path.arrays['trajectory_positions'][:count])
            self.assertEqual(keyframe_summary(Dataset(meta, arrays), 'optimization')['default_frames'], expected)
        irc = import_irc(PUBLIC / 'P04/steps.csv')
        summary = keyframe_summary(irc, 'irc')
        self.assertEqual(summary['default_frames'], [1, 27, 53])
        self.assertEqual(summary['maximum_energy_frames'], [int(np.argmax(irc.arrays['irc_energies'])) + 1])
        self.assertEqual(summary['minimum_energy_frames'], (np.flatnonzero(irc.arrays['irc_energies'] == np.min(irc.arrays['irc_energies'])) + 1).tolist())

    def test_vibration_bounds_use_radius_both_extrema_and_transformed_geometry(self):
        positions, displacement = np.array([[0., 0, 0]]), np.array([[1., 0, 0]])
        original = positions.copy()
        world = np.array([[0., -3, 0, 4], [2., 0, 0, 5], [0, 0, 4, -10], [0, 0, 0, 1]])
        bounds = vibration_camera_bounds(positions, displacement, .5, [.2], world, np.eye(4))
        np.testing.assert_allclose(bounds.reshape(-1, 3).min(axis=0), [3.4, 3.6, -10.8])
        np.testing.assert_allclose(bounds.reshape(-1, 3).max(axis=0), [4.6, 6.4, -9.2])
        np.testing.assert_array_equal(positions, original)
        with self.assertRaises(ValueError):
            vibration_camera_bounds(positions, displacement, .5, [-.2], world, np.eye(4))

    def test_camera_framing_and_fit_cover_aspect_depth_radius_and_shift(self):
        bounds = vibration_camera_bounds([[0., 0, -3], [.5, .6, -2]], [[2., 1, 2], [0, 0, 0]],
                                         1., [.3, .4], np.eye(4), np.eye(4))
        for kind in ('ORTHO', 'PERSP'):
            for aspect in (.5, 16 / 9):
                for shift in (0., .7):
                    frame = np.array([[x * aspect + shift, y - .3, -1.] for x, y in
                                      [(-1, -1), (-1, 1), (1, 1), (1, -1)]])
                    with self.subTest(kind=kind, aspect=aspect, shift=shift):
                        before = camera_bounds_check(bounds, kind, frame, .1, 2.)
                        self.assertFalse(before['fits'])
                        plan = camera_fit_plan(bounds, kind, frame, .1, 2.)
                        moved = bounds - np.array(plan['local_offset'])
                        fitted_frame = frame.copy()
                        if kind == 'ORTHO':
                            fitted_frame[:, :2] *= plan['ortho_scale_factor']
                        after = camera_bounds_check(moved, kind, fitted_frame, plan['clip_start'], plan['clip_end'])
                        self.assertTrue(after['fits'], after)
        # The center fits; the rendered atom radius alone leaves the frame.
        sphere = vibration_camera_bounds([[.85, 0, -2]], [[0, 0, 0]], 1, [.2], np.eye(4), np.eye(4))
        frame = np.array([[x, y, -1.] for x, y in [(-1, -1), (-1, 1), (1, 1), (1, -1)]])
        self.assertEqual(camera_bounds_check(sphere, 'ORTHO', frame, .1, 10)['outside_atom_numbers'], [1])
        behind = sphere.copy(); behind[..., 2] += 3
        self.assertFalse(camera_bounds_check(behind, 'PERSP', frame, .1, 10)['fits'])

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
