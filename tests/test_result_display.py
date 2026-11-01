import unittest

from qcblender.result_display import (atomic_color_arrays, atomic_values, default_color_range,
                                      default_numeric_column, detail_lines, scientific_threshold)


class ResultDisplayTests(unittest.TestCase):
    def table(self):
        return {'columns': [{'key': 'number'}, {'key': 'energy'}], 'rows': [
            {'number': 1, 'energy': -.4, 'target': {'atoms': [0]}},
            {'number': 2, 'energy': None, 'target': {'atoms': [1]}}]}

    def test_default_column_ignores_row_number_and_missing_values(self):
        self.assertEqual(default_numeric_column(self.table()), 'energy')

    def test_filtered_atom_values_preserve_missing_mask_and_do_not_mutate_rows(self):
        table = self.table()
        values = atomic_values(table, [0, 1], 'energy', 3)
        data, valid, fractions = atomic_color_arrays(values, 3, (-.4, 0., .4), 'ZERO')
        self.assertEqual(values, {0: -.4})
        self.assertEqual(valid, [True, False, False])
        self.assertEqual(fractions, [0., .5, .5])
        self.assertIsNone(table['rows'][1]['energy'])
        self.assertEqual(data[0], table['rows'][0]['energy'])

    def test_ambiguous_atom_rows_and_nonfinite_values_are_rejected(self):
        table = self.table()
        table['rows'][1]['target']['atoms'] = [0]
        with self.assertRaisesRegex(ValueError, 'Multiple rows'):
            atomic_values(table, [0, 1], 'energy', 3)
        table['rows'][0]['energy'] = float('nan')
        with self.assertRaisesRegex(ValueError, 'finite'):
            atomic_values(table, [0], 'energy', 3)

    def test_signed_positive_subset_uses_upper_half_and_constant_range_is_valid(self):
        mode, limits = default_color_range([.2, .8], signed=True)
        self.assertEqual((mode, limits), ('ZERO', (.2, 0., .8)))
        fractions = atomic_color_arrays({0: .2, 1: .8}, 2, limits, mode)[2]
        self.assertGreater(fractions[0], .5)
        self.assertEqual(fractions[1], 1.)
        for values, signed in (([0., 0.], True), ([.8], True), ([2.], False)):
            mode, limits = default_color_range(values, signed)
            self.assertLess(limits[0], limits[2])
            atomic_color_arrays({0: values[0]}, 1, limits, mode)

    def test_quality_metadata_is_wrapped_by_key_without_json_braces(self):
        lines = list(detail_lines({'quality': {'warning': 'The basin grid is not converged', 'count': 2}}, width=30))
        self.assertTrue(all(len(line) <= 30 and '{' not in line for line in lines))
        self.assertIn('quality / count: 2', lines)

    def test_scientific_threshold_preserves_small_value_and_rejects_invalid_input(self):
        self.assertEqual(scientific_threshold('1e-8'), 1e-8)
        for value in ('0', '-1', 'nan', 'inf', '1e', ''):
            with self.subTest(value=value), self.assertRaises(ValueError):
                scientific_threshold(value)


if __name__ == '__main__':
    unittest.main()
