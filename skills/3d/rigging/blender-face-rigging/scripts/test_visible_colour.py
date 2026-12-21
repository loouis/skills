"""Independent fabricated coverage and colour samples for the mouth check."""
import json
import unittest

import numpy as np
from visible_colour import visible_colour, fixed_swatch


class Swatch(unittest.TestCase):
    def setUp(self):
        self.mask = np.ones((7, 11), dtype=bool)
        self.rgb = np.zeros((7, 11, 3), dtype=np.uint8)
        self.rgb[2:5, 4:9] = [10, 20, 30]

    def read(self, **kw):
        params = dict(centre=(6, 3), width=5, height=3)
        params.update(kw)
        return fixed_swatch(self.rgb, self.mask, **params)

    def test_exclude_border_from_mean(self):
        self.rgb[4, 8] = [10, 20, 45]
        self.assertEqual(self.read(), dict(centre=[6, 3], samples=15,
                         visible=15, mean_rgb=[10., 20., 31.], state="measured"))

    def test_one_covered_pixel_suppresses_reading(self):
        self.mask[2, 4] = False
        result = self.read()
        self.assertEqual(result["visible"], 14)
        self.assertEqual(result["state"], "partial")
        self.assertIsNone(result["mean_rgb"])

    def test_no_snapping_to_neighbour(self):
        self.mask[:, 4:] = False
        result = self.read(width=3, height=1)
        self.assertEqual(result["state"], "covered")
        self.assertIsNone(result["mean_rgb"])

    def test_guard_and_crop(self):
        self.mask[1, 3] = False
        self.assertEqual(self.read()["state"], "margin")
        self.assertIsNone(self.read()["mean_rgb"])
        self.assertEqual(self.read(guard=0)["state"], "measured")
        self.assertEqual(self.read(centre=(8, 3))["state"], "margin")
        outside = self.read(centre=(1, 3))
        self.assertEqual(outside["state"], "outside")
        self.assertIsNone(outside["visible"])

    def test_reject_ambiguous_locations(self):
        for args in (dict(width=2), dict(height=0), dict(guard=-1),
                     dict(centre=(2.5, 3)), dict(centre=(1, True)),
                     dict(centre=(3,)), dict(centre=3), dict(width=True)):
            with self.subTest(**args), self.assertRaises(ValueError):
                self.read(**args)


class Visible(unittest.TestCase):
    def setUp(self):
        self.rgb = np.full((9, 13, 3), [150, 83, 80], dtype=np.uint8)
        self.region = np.zeros((9, 13), bool)
        self.region[1:8, 1:12] = True
        self.rgb[~self.region] = 0

    def measure(self, **options):
        return visible_colour(self.rgb, self.region, ceiling=[41, 23, 14],
                              drop=22, **options)

    def test_hidden(self):
        self.region[:] = False
        result = self.measure()
        self.assertEqual(result["state"], "hidden")
        self.assertIsNone(result["dark"])
        self.assertEqual(result["visible"], 0)

    def test_slit(self):
        self.region[2:] = False
        result = self.measure()
        self.assertEqual((result["state"], result["visible"]), ("edge", 11))
        self.assertIsNone(result["dips"])

    def test_edge_and_hole(self):
        self.region[4, 4] = False
        self.rgb[4, 4] = 0
        a = self.measure()
        self.assertEqual((a["interior"], a["edge"]), (36, 40))
        self.assertEqual((a["dark"], a["dips"]), (0, 0))
        self.assertEqual(self.measure(guard=2)["interior"], 9)
        self.assertEqual(self.measure(guard=8)["state"], "edge")

    def test_patch(self):
        self.rgb[self.region] = [41, 23, 14]
        a = self.measure()
        self.assertEqual((a["dark"], a["dips"]), (45, 0))
        self.assertIsNone(a["peak_xy"])

    def test_dot(self):
        self.rgb[5, 7] = 0
        self.rgb[1, 4] = 0
        a = self.measure()
        self.assertEqual((a["dark"], a["dips"]), (1, 1))
        self.assertEqual(a["peak_xy"], [7, 5])
        self.assertEqual(a["min_rgb"], [0, 0, 0])
        json.dumps(a, allow_nan=False)

    def test_distinguish_contrast_from_darkness(self):
        self.rgb[4, 7] = [84, 58, 47]
        self.rgb[4, 3] = [39, 25, 13]
        self.assertEqual(self.measure()["dark"], 0)
        self.assertEqual(self.measure()["dips"], 2)

    def test_bad_samples(self):
        for guard in [False, 0, -1, 1.4, np.bool_(True)]:
            with self.assertRaises(ValueError):
                self.measure(guard=guard)
        for data, roi, cut, dip in [
            (self.rgb, self.region[:, 1:], [1]*3, 1),
            (self.rgb, self.region.astype(int), [1]*3, 1),
            (self.rgb, self.region, [4, 1], 10),
            (self.rgb, self.region, [256]*3, 10),
            (self.rgb, self.region, [1]*3, -1),
            (self.rgb, self.region, [1]*3, True),
            (self.rgb, self.region, [1]*3, np.inf),
            (self.rgb.astype(float)*np.nan, self.region, [1]*3, 12),
        ]:
            with self.assertRaises(ValueError):
                visible_colour(data, roi, ceiling=cut, drop=dip)


if __name__ == "__main__":
    unittest.main()
