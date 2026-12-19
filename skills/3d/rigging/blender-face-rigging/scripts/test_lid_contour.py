"""Small registered curves exercise eyelid checks without any reference artwork."""
import json
import math
import unittest

from lid_contour import compare_lid


class ContourTests(unittest.TestCase):
    def setUp(self):
        self.x = [0, 1, 2, 3, 4]
        self.fold = [4, 2, 1, 2, 4]
        self.edge = [6, 4, 3, 4, 6]

    def compare(self, fold=None, edge=None):
        return compare_lid(self.x, self.fold, self.edge,
                           self.fold if fold is None else fold,
                           self.edge if edge is None else edge)

    def test_equal_curves_are_json_serializable(self):
        r = self.compare()
        self.assertEqual(json.loads(json.dumps(r, allow_nan=False)), r)
        self.assertEqual(r["samples"], 5)
        for name in ("crease", "rim"):
            self.assertEqual(r[name]["largest_turn_change_degrees"]["signed"], 0)
            self.assertEqual(r[name]["mean_absolute_offset"], 0)
        self.assertEqual(r["observed_band"]["minimum"], 2)
        self.assertEqual(r["observed_band"]["crossings"], [])
        self.assertEqual(r["observed_band"]["touches"], [])

    def test_flat_crown_even_with_matching_rim(self):
        r = self.compare([4, 2, 2, 2, 4])
        self.assertEqual(r["rim"]["largest_offset"]["signed"], 0)
        self.assertEqual(r["crease"]["reference_rise"], 3)
        self.assertEqual(r["crease"]["observed_rise"], 2)
        self.assertEqual(r["crease"]["largest_rise_change"], {"x": 2, "signed": -1})
        self.assertEqual(r["crease"]["largest_offset"], {"x": 2, "signed": 1})
        self.assertAlmostEqual(r["crease"]["largest_turn_change_degrees"]["signed"], -90)

    def test_translation_and_linear_tilt_preserve_chord_rise(self):
        shifted = lambda a: [v - 3 + i / 2 for i, v in enumerate(a)]
        r = self.compare(shifted(self.fold), shifted(self.edge))
        self.assertEqual(r["crease"]["largest_rise_change"]["signed"], 0)
        self.assertEqual(r["rim"]["largest_offset"]["signed"], -3)
        self.assertEqual(r["reference_band"], r["observed_band"])

    def test_same_peak_can_hide_a_shifted_shoulder(self):
        r = self.compare([4, 1, 1, 2, 4])
        self.assertEqual(r["crease"]["observed_rise"], r["crease"]["reference_rise"])
        self.assertEqual(r["crease"]["largest_rise_change"], {"x": 1, "signed": 1})

    def test_nonuniform_sampling_and_iterators(self):
        x = [-2, -1, 4]
        c = [3, 1, 9]
        e = [6, 4, 12]
        r = compare_lid(iter(x), iter(c), iter(e), c, e)
        self.assertEqual(r["rim"]["reference_rise"], 3)
        self.assertEqual(r["rim"]["largest_turn_change_degrees"]["x"], -1)

    def test_contacts_and_reversals_are_separate(self):
        r = self.compare(edge=[5, 2, 0, 3, 4])
        self.assertEqual(r["observed_band"], {"minimum": -1, "x": 2,
                                              "crossings": [2], "touches": [1, 4]})

    def test_reject_mismatched_or_unordered_points(self):
        for bad in ([0, 1], [0, 1, 1, 3, 4], [3, 2, 1, 0, -1], [0, 2, 1, 3, 4]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare_lid(bad, self.fold, self.edge, self.fold, self.edge)
        with self.assertRaises(ValueError):
            compare_lid(*([[1, 2]] * 5))

    def test_missing_samples_are_never_bridged(self):
        for bad in (math.inf, -math.inf, math.nan, None, "2", True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.compare([4, bad, 1, 2, 4])

    def test_extreme_ranges_do_not_silently_overflow(self):
        with self.assertRaises(ValueError):
            compare_lid([-1e308, 0, 1e308], *([[1, 2, 3]] * 4))
        with self.assertRaises(ValueError):
            self.compare([4, 2, 1, -1e308, 4], [6, 4, 3, 1e308, 6])


if __name__ == "__main__":
    unittest.main()
