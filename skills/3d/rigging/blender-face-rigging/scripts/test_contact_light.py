"""Synthetic light strips and matched surface regions. Run directly with Python."""
import json
import unittest

import numpy as np

from contact_light import band_errors, crease_weight


class CreaseTests(unittest.TestCase):
    def test_pinch_without_center_drift(self):
        a = [180, 100, 20, 100, 180]
        b = [180, 180, 20, 180, 180]
        c = crease_weight([a, b, a], dark=20, light=180)
        self.assertEqual(c["width_px"], [2., 1., 2.])
        self.assertEqual(c["centre_px"], [0., 0., 0.])
        self.assertEqual(c["largest_step"], {"between": [0, 1], "change_px": -1.})
        self.assertFalse(any(c["edge_signal"]))
        json.dumps(c, allow_nan=False)

    def test_motion_without_pinch(self):
        c = crease_weight([[200, 30, 200, 200, 200], [200, 200, 200, 30, 200]],
                          dark=30, light=200)
        self.assertEqual(c["width_px"], [1., 1.])
        self.assertEqual(c["centre_px"], [-1., 1.])
        self.assertEqual(c["largest_step"]["change_px"], 0.)

    def test_denser_grid_same_pixel_units(self):
        s = np.array([[220, 50, 80, 221], [198, 180, 88, 255]], np.uint8)
        one = crease_weight(s, dark=60, light=190)
        two = crease_weight(s.repeat(2, axis=1), dark=60, light=190, pitch=.5)
        for name in ("width_px", "centre_px"):
            np.testing.assert_allclose(one[name], two[name])

    def test_no_signal_and_dark_ends(self):
        p = crease_weight([[210, 201, 200], [15, 70, 205], [201, 100, 0]],
                          dark=20, light=200)
        self.assertIsNone(p["centre_px"][0])
        self.assertEqual(p["edge_signal"], [False, True, True])
        self.assertEqual(p["width_px"][0], 0.)
        self.assertLess(p["centre_px"][1], 0.)

    def test_invalid_sampling(self):
        for a in ([], [1, 2, 3], [[1, 2, 3]], [[1, 2]] * 2, [[0, 1, np.nan]] * 2,
                  [[3, -1, 0]] * 2, [[4, 256, 100]] * 2, [[True] * 3] * 2):
            with self.assertRaises(ValueError):
                crease_weight(a, dark=1, light=200)
        for d, h, p in ((4, 4, 1), (9, 1, 1), (-1, 100, 1), (1, 300, 1),
                        (1, 100, -2), (1, 100, 0), (1, np.nan, 1), (1, 7, True)):
            with self.assertRaises(ValueError):
                crease_weight([[1, 2, 3]] * 2, dark=d, light=h, pitch=p)


class CrownTests(unittest.TestCase):
    def setUp(self):
        self.rgb = np.full((2, 2, 3), 192, np.uint8)
        self.view = np.ones((2, 2), bool)
        self.labels = np.array([[0, 1], [2, 3]])

    def test_opposite_shading_cancels_only_in_total(self):
        test = self.rgb.copy()
        test[0, 0] = 0
        test[0, 1] = [171, 180, 190]
        test[1, 1] = [213, 204, 194]
        result = band_errors(self.rgb, test, self.labels,
                             reference_visible=self.view, candidate_visible=self.view)
        self.assertEqual(result["total"]["bias_rgb"], [0., 0., 0.])
        self.assertEqual(result["total"]["mae_rgb"][0], 14.)
        self.assertEqual(result["bands"][1]["bias_rgb"], [-21., -12., -2.])
        self.assertEqual(result["bands"][3]["bias_rgb"], [21., 12., 2.])
        self.assertNotIn(0, result["bands"])
        json.dumps(result, allow_nan=False)

    def test_no_correspondence_is_not_a_match(self):
        result = band_errors(self.rgb, self.rgb, self.labels,
                             reference_visible=self.labels == 2,
                             candidate_visible=self.labels == 3)
        self.assertIsNone(result["total"]["mae_rgb"])
        self.assertIsNone(result["bands"][3]["bias_rgb"])
        self.assertEqual(result["total"]["reference"], 1)
        self.assertEqual(result["total"]["candidate"], 1)
        self.assertEqual(result["total"]["matched"], 0)

    def test_unequal_counts_weight_points(self):
        result = band_errors([[15] * 3] * 5, [[0] * 3] + [[20] * 3] * 4,
                             [1, 2, 2, 2, 2], reference_visible=[True] * 5,
                             candidate_visible=[True] * 4 + [False])
        self.assertEqual(result["total"]["bias_rgb"][0], 0.)
        self.assertEqual(result["bands"][2]["matched"], 3)

    def test_malformed_regions(self):
        for rgb, ids, mask in [(self.rgb, -self.labels, self.view),
                               (self.rgb, self.labels * 0, self.view),
                               (self.rgb, self.labels.astype(float), self.view),
                               (self.rgb[0], self.labels, self.view),
                               (self.rgb * np.inf, self.labels, self.view),
                               (self.rgb, self.labels, self.labels),
                               (self.rgb, self.labels, self.view[0])]:
            with self.assertRaises(ValueError):
                band_errors(self.rgb, rgb, ids, reference_visible=self.view,
                            candidate_visible=mask)


if __name__ == "__main__":
    unittest.main()
