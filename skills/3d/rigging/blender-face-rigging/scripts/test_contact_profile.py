"""Artificial strips for double-edge checks. No render or Blender needed."""
import json
import unittest

import numpy as np
from visible_colour import contact_profile


class ContactProfile(unittest.TestCase):
    def test_short_strip_is_unmeasured(self):
        for strip in ([], [4], [11, 30], [10, 51, 20]):
            result = contact_profile(strip, threshold=7)
            self.assertEqual(result["state"], "short")
            self.assertIsNone(result["flagged"])
            self.assertIsNone(result["contrast"])

    def test_no_second_edge(self):
        for strip in ([31, 31, 31, 31], [22, 36, 72, 108, 160],
                      [21, 45, 79, 46, 30], [60, 43, 21, 74]):
            result = contact_profile(strip, threshold=1)
            self.assertFalse(result["flagged"])
            self.assertEqual(result["contrast"], 0)
            self.assertIsNone(result["trough"])

    def test_select_strongest_trough(self):
        strip = np.array([12, 31, 28, 64, 23, 50], dtype=np.uint8)
        result = contact_profile(strip, threshold=27)
        self.assertEqual((result["ridge"], result["trough"], result["recovery"]), (3, 4, 5))
        self.assertTrue(result["flagged"])
        self.assertEqual(result["contrast"], 27)
        json.dumps(result, allow_nan=False)

    def test_weak_rise_at_the_seam(self):
        result = contact_profile([44, 48, 17, 85], threshold=5)
        self.assertFalse(result["flagged"])
        self.assertEqual(result["contrast"], 4)

    def test_plateau_and_weak_recovery(self):
        result = contact_profile([20, 59, 59, 32, 32, 34], threshold=3)
        self.assertFalse(result["flagged"])
        self.assertEqual(result["contrast"], 2)
        self.assertEqual(result["trough"], 3)

    def test_matches_exhaustive_ordered_intervals(self):
        from itertools import combinations
        rng = np.random.default_rng(0)
        for n in range(4, 14):
            for _ in range(40):
                strip = rng.integers(0, 256, size=n).tolist()
                expected = max(0, max(
                    min(strip[a]-strip[0], strip[a]-strip[b], strip[c]-strip[b])
                    for a, b, c in combinations(range(1, n), 3)
                ))
                result = contact_profile(strip, threshold=3)
                self.assertEqual(result["contrast"], expected)

    def test_reject_invalid_profiles(self):
        for value in (False, 0, 256, np.nan, -1, [5]):
            with self.assertRaises(ValueError):
                contact_profile([35, 90, 50, 80], threshold=value)
        for strip in (0, [[0, 1]], [0, np.nan], [256], [-1], ["dark"], [True]):
            with self.assertRaises(ValueError):
                contact_profile(strip, threshold=4)


if __name__ == "__main__":
    unittest.main()
