"""Display range semantics and one-shot camera rectangle packing, without bpy."""
import unittest
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

from qcblender.appearance_presets import PRESETS, get_preset, layout_rectangles
from qcblender.color_mapping import center_tick, color_fraction, legend_samples, validate_range


class ScalarRange(unittest.TestCase):
    def test_free_mapping_retains_two_segments_and_clipping(self):
        np.testing.assert_allclose(color_fraction([-10, -4, -2, 0, 1, 2, 3], -4, 0, 2),
                                   [0, 0, .25, .5, .75, 1, 1])
        self.assertEqual(center_tick(-4, 0, 2), 2 / 3)

    def test_positive_zero_anchor_preserves_nonzero_lower_limit(self):
        self.assertEqual(validate_range(.02, 0, .1, 'ZERO'), (.02, 0., .1))
        np.testing.assert_allclose(color_fraction([-.1, 0, .02, .05, .1, .2], .02, 0, .1, 'ZERO'),
                                   [.6, .6, .6, .75, 1, 1])
        self.assertIsNone(center_tick(.02, 0, .1, 'ZERO'))

    def test_negative_zero_anchor_and_zero_endpoints(self):
        np.testing.assert_allclose(color_fraction([-.2, -.1, -.05, -.02, 0], -.1, 0, -.02, 'ZERO'),
                                   [0, 0, .25, .4, .4])
        np.testing.assert_allclose(color_fraction([-.1, -.05, 0], -.1, 0, 0, 'ZERO'), [0, .25, .5])
        np.testing.assert_allclose(color_fraction([0, .05, .1], 0, 0, .1, 'ZERO'), [.5, .75, 1])

    def test_legend_uses_same_mapping_at_every_physical_sample(self):
        for values, mode in [((.02, 0, .1), 'ZERO'), ((-.1, 0, -.02), 'ZERO'), ((-.1, -.02, .03), 'FREE')]:
            physical, fractions = legend_samples(*values, mode)
            self.assertEqual((physical[0], physical[-1]), (values[0], values[2]))
            np.testing.assert_array_equal(fractions, color_fraction(physical, *values, mode))
            self.assertTrue(np.all(np.diff(fractions) >= 0))

    def test_invalid_free_zero_and_nonfinite_ranges_fail(self):
        for values, mode in [((0, 0, 1), 'FREE'), ((1, 0, 2), 'FREE'), ((0, .5, 1), 'ZERO'),
                             ((0, 0, 0), 'ZERO'), ((0, 0, float('inf')), 'ZERO'), ((-1, 0, 1), 'other')]:
            with self.subTest(values=values, mode=mode), self.assertRaises(ValueError):
                validate_range(*values, mode)


class RangeUpgradeTransaction(unittest.TestCase):
    def test_zero_and_free_upgrade_by_default_and_preserve_old_graph_on_failure(self):
        source = Path(__file__).resolve().parents[1] / 'qcblender/blender/color_ranges.py'
        node = next(n for n in ast.parse(source.read_text(encoding='utf-8')).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'apply_range')
        class Tree(dict):
            use_fake_user = False
            users = 0
        class Owner(dict):
            update_tag = Mock()
        class Modifier(dict):
            node_group = None
        for mode, values in [('ZERO', (0., 0., 1.)), ('FREE', (-1., .2, 1.))]:
            for fail in (False, True):
                with self.subTest(mode=mode, fail=fail):
                    original, clone = Tree(), Tree(qc_legend_mapping=2, qc_scalar_clip=1)
                    obj, modifier = Owner(), Modifier(low=-1., mid=0., high=1.)
                    modifier.node_group = original
                    obj.update_tag = Mock(side_effect=RuntimeError('injected placement failure') if fail else None)
                    def upgrade(owner):
                        modifier.node_group = clone
                        modifier['new_legend_socket'] = 2.
                        original.use_fake_user = True
                        owner['qc_zero_mapping_original_graph'] = 'retained original'
                    namespace = dict(validate_range=validate_range,
                                     range_inputs=lambda owner: (modifier, ['low', 'mid', 'high']),
                                     upgrade_zero_mapping=Mock(side_effect=upgrade),
                                     bpy=SimpleNamespace(data=SimpleNamespace(node_groups=SimpleNamespace(remove=Mock()))))
                    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
                    if fail:
                        with self.assertRaisesRegex(RuntimeError, 'injected placement failure'):
                            namespace['apply_range'](obj, values, mode)
                        self.assertIs(modifier.node_group, original)
                        self.assertEqual(dict(modifier), dict(low=-1., mid=0., high=1.))
                        self.assertEqual(dict(obj), {})
                        self.assertFalse(original.use_fake_user)
                    else:
                        namespace['apply_range'](obj, values, mode)
                        self.assertIs(modifier.node_group, clone)
                        self.assertEqual([modifier[k] for k in ('low', 'mid', 'high')], list(values))
                    namespace['upgrade_zero_mapping'].assert_called_once_with(obj)
        obj, modifier = Owner(), Modifier(low=-1., mid=0., high=1.)
        modifier.node_group = Tree()
        namespace['range_inputs'] = lambda owner: (modifier, ['low', 'mid', 'high'])
        with self.assertRaisesRegex(ValueError, 'Upgrade Zero-Anchored'):
            namespace['apply_range'](obj, (0., 0., 1.), 'ZERO', auto_upgrade_copy=False)



class AppearanceAndLabels(unittest.TestCase):
    def test_small_original_presets_only_contain_display_parameters(self):
        self.assertEqual(set(PRESETS), {'SOFT', 'GLOSS', 'ILLUSTRATION'})
        allowed = {'Roughness', 'Metallic', 'Specular IOR Level', 'Coat Weight', 'Coat Roughness'}
        for name, preset in PRESETS.items():
            self.assertEqual(set(preset), allowed)
            self.assertTrue(all(0 <= v <= 1 for v in preset.values()))
            self.assertNotIn('Alpha', preset)
            self.assertNotIn('Base Color', preset)
        with self.assertRaises(TypeError):
            get_preset('SOFT')['Roughness'] = .5
        with self.assertRaises(ValueError):
            get_preset('UNKNOWN')

    def test_crowded_labels_fit_without_moving_input_anchors(self):
        centers = np.array([[100., 100.]] * 7)
        original = centers.copy()
        sizes = np.array([[45., 16.]] * 7)
        result = layout_rectangles(centers, sizes, gap=8., max_shift=150., bounds=(300, 300))
        np.testing.assert_array_equal(centers, original)
        np.testing.assert_array_equal(result, layout_rectangles(centers, sizes, 8., 150., (300, 300)))
        self.assertTrue(np.all(result - sizes / 2 >= 0))
        self.assertTrue(np.all(result + sizes / 2 <= 300))
        for i in range(len(result)):
            for j in range(i):
                self.assertTrue(np.any(np.abs(result[i] - result[j]) >= (sizes[i] + sizes[j]) / 2 + 8))

    def test_separated_labels_keep_manual_positions(self):
        centers = np.array([[50, 50], [200, 200]])
        np.testing.assert_array_equal(layout_rectangles(centers, [[40, 16], [40, 16]], bounds=(300, 300)), centers)

    def test_impossible_budget_or_frame_does_not_return_overlapping_success(self):
        with self.assertRaisesRegex(ValueError, 'maximum displacement'):
            layout_rectangles([[0, 0], [0, 0]], [[40, 20], [40, 20]], max_shift=0)
        with self.assertRaises(ValueError):
            layout_rectangles([[50, 50]], [[200, 200]], max_shift=10, bounds=(100, 100))
        with self.assertRaises(ValueError):
            layout_rectangles([[float('nan'), 0]], [[10, 10]])


if __name__ == '__main__':
    unittest.main()
