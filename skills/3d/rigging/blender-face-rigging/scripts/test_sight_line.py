"""Synthetic eye, lid and depth cases. No scene or rendered frames required."""
import json
import unittest

from sight_line import sight_line


def quad(x0, x1, z, y0=-1, y1=1):
    a, b = [x0, y0, z], [x1, y0, z]
    c, d = [x1, y1, z], [x0, y1, z]
    return [[a, b, c], [a, c, d]]


def check_line(cover=(), target=None, start=(0, 0), end=(1, 0),
              projection="perspective", near=.1, **kw):
    return sight_line(start, end, quad(0, 1, 2) if target is None else target,
                      cover, projection=projection, near=near, **kw)


class SightLineTests(unittest.TestCase):
    def test_touching_triangles_both_windings(self):
        target = quad(0, 1, 2)
        target[1].reverse()
        r = check_line(quad(0, 1, 3), target)
        self.assertTrue(r["clear"])
        self.assertEqual(r["intervals"], 2)
        self.assertEqual(r["samples"]["clear"], 5)
        json.dumps(r, allow_nan=False)

    def test_thinner_than_a_pixel(self):
        r = check_line(quad(.01234, .01234000001, 1))
        self.assertFalse(r["clear"])
        self.assertEqual(r["first_issue"]["state"], "covered")
        self.assertAlmostEqual(r["first_issue"]["parameter"], .01234)
        self.assertIn(r["first_issue"]["occluder_face"], (0, 1))
        json.dumps(r, allow_nan=False)

    def test_missing_surface(self):
        targets = quad(0, .4, 2) + quad(.400002, 1, 2)
        self.assertEqual(check_line(target=targets)["first_issue"]["state"], "missing")
        self.assertFalse(check_line(target=[])["clear"])

    def test_endpoint_and_grazing_point_count(self):
        for x in [0, .33, 1]:
            r = check_line([[[x-.1, 1, 1], [x+.1, 1, 1], [x, 0, 1]]])
            self.assertFalse(r["clear"])
            self.assertEqual(r["first_issue"]["sample"], "boundary")
            self.assertEqual(r["samples"]["covered"], 1)

    def test_ties_preserve_order_ambiguity(self):
        for mode in ("perspective", "orthographic"):
            for z in (2, 2.000000002, 1.999999998):
                r = check_line(quad(0, 1, z), projection=mode)
                self.assertFalse(r["clear"])
                self.assertEqual(r["first_issue"]["state"], "tie")
            self.assertTrue(check_line(quad(0, 1, 2.000002), projection=mode)["clear"])

    def test_projection_changes_order(self):
        # At x=.5 the sloping cover has mean depth 2.5 in orthographic
        # projection and harmonic mean depth 1.6 in perspective.
        cover = [[[0, 0, 1], [1, 0, 4], [0, 1, 1]]]
        for mode, clear in (("perspective", False), ("orthographic", True)):
            r = check_line(cover, start=(.48, 0), end=(.52, 0), projection=mode)
            self.assertEqual(r["clear"], clear)

    def test_crossing_between_clear_endpoints(self):
        # The target is in front at both ends, covered in the middle.
        surface = [[[0, 0, 1], [1, 0, 5], [0, 1, 1]],
                   [[0, 0, 5], [1, 0, 1], [0, 1, 1]]]
        r = check_line(quad(0, 1, 2), surface, projection="orthographic",
                      relative_tolerance=0)
        self.assertEqual(r["samples"]["tie"], 2)
        self.assertGreater(r["samples"]["covered"], 0)
        self.assertAlmostEqual(r["first_issue"]["parameter"], .25)

    def test_near_and_far_clip_planes(self):
        for mode in ("perspective", "orthographic"):
            self.assertTrue(check_line(quad(0, 1, .2), near=1, projection=mode)["clear"])
            self.assertFalse(check_line(far=1.5, projection=mode)["clear"])
            self.assertTrue(check_line(near=2, far=3, projection=mode)["clear"])
            slope = [[[0, 0, .25], [1, 0, 1.25], [0, 1, .25]]]
            r = check_line(slope, near=.5, projection=mode)
            self.assertTrue(r["samples"]["clear"])
            self.assertTrue(r["samples"]["covered"])

    def test_ignore_only_zero_area(self):
        thin = [[[0, 0, 1], [.75, 0, 1], [1, 0, 1]]]
        r = check_line(thin)
        self.assertTrue(r["clear"])
        self.assertEqual(r["zero_area_candidates"], 1)
        thin[0][1][1] = 1e-17
        self.assertFalse(check_line(thin)["clear"])

    def test_same_edge_in_reversed_direction(self):
        for a, b in (((0, -1), (1, 1)), ((1, 1), (0, -1))):
            self.assertTrue(check_line(start=a, end=b)["clear"])
            self.assertFalse(check_line(quad(.49, .51, 1), start=a, end=b)["clear"])

    def test_invalid_geometry_or_camera(self):
        for args in (dict(end=(0, 0)), dict(end=(1, float("nan"))), dict(near=0),
                     dict(far=.05), dict(projection="fisheye"), dict(cover=[1]),
                     dict(cover=quad(0, 1, 0)), dict(cover=quad(0, 1, float("inf"))),
                     dict(relative_tolerance=-1), dict(target=[[[1, 2, 3]]]),
                     dict(target=quad(0, 1, -1))):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    check_line(**args)


if __name__ == "__main__":
    unittest.main()
