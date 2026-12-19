"""Regression tests for measurements on connected eyes and moving skin. Run with Python 3.9+."""
import json
import math
import sys
import unittest

sys.dont_write_bytecode = True
from motion_checks import aperture, compare_skin, reveal, unique, window_motion
from plan_checks import frame_list


def plan(motion):
    frames = [0, .5, 1, 1.5, 2]
    win = dict(name="pupil", targets=["eye"], cover=["lids"], grid=[10, 10],
               frames=frames, min_visible=0, box=[0, 0, 1, 1], motion=motion)
    return dict(frames=frames, windows=[win])


def tracks():
    def take():
        return [dict(frame=t, points={"cheek": [180, 122, 90], "brow": [166, 115, 88]},
                     edge=[[190, 130, 104], [191, 133, 110]]) for t in [0, .5, 1]]
    return dict(near=250, minimum_common=1, takes={"before": take(), "after": take()})


class Motion(unittest.TestCase):
    def test_same_pupil_different_exposure(self):
        times = [0, .5, 1]
        dark = aperture(times, [0, .2, .6], [0, .2, .3], [0, .1, .2])
        balanced = aperture(times, [0, .3, .6], [0, .2, .3], [0, .1, .2])
        self.assertEqual(dark["pupil"], balanced["pupil"])
        self.assertIsNone(dark["samples"][0]["white_share"])
        self.assertEqual(dark["samples"][1]["white"], 0.)
        self.assertAlmostEqual(balanced["samples"][1]["white_share"], 1/3)
        self.assertLess(balanced["white"]["max_step"]["magnitude"],
                        dark["white"]["max_step"]["magnitude"])

    def test_reject_inconsistent_masks(self):
        for white, iris, pupil in ((.3, .5, .1), (.4, .2, .3)):
            with self.assertRaises(ValueError):
                aperture([0, .5, 1], [white]*3, [iris]*3, [pupil]*3)

    def test_constant_rate_unequal_spacing(self):
        result = reveal([1, 1.125, 1.5, 2], [0, .0625, .25, .5])
        self.assertEqual(result["max_acceleration"]["magnitude"], 0.)
        self.assertEqual(result["max_rate"]["magnitude"], .5)
        self.assertEqual(result["max_step"]["frames"], [1.5, 2])

    def test_visible_island_can_still_appear_abruptly(self):
        p = plan({"max_rate": .6, "max_acceleration": .45})
        times = frame_list(p)
        def analyze(values):
            failures = []
            samples = [dict(frame=t, windows={"pupil": dict(visible=n, detached=0)})
                       for t, n in zip(times, values)]
            result = window_motion(p["windows"], samples, failures)
            return result["pupil"], failures
        smooth, failures = analyze([0, 15, 35, 55, 70])
        self.assertFalse(failures)
        abrupt, failures = analyze([0, 0, 68, 70, 70])
        self.assertEqual(len(failures), 2)
        self.assertEqual(abrupt["max_rate"]["frames"], [.5, 1.])
        self.assertGreater(abrupt["max_rate"]["magnitude"], smooth["max_rate"]["magnitude"])
        self.assertEqual(reveal([0, 1, 2], [.75, .5, 0])["max_rate"]["signed"], -.5)
        self.assertRaises(ValueError, analyze, [0, 1, 2])

    def test_one_flash_and_occlusion(self):
        data = tracks()
        rows = data["takes"]["before"]
        del rows[0]["points"]["brow"]
        rows[1]["points"]["cheek"] = [220, 122, 90]
        rows[1]["edge"][0] = [255, 157, 140]
        out = compare_skin(data)
        self.assertEqual(out["points"], ["cheek"])
        left, right = out["takes"]["before"], out["takes"]["after"]
        self.assertAlmostEqual(left["luma_deviation"]["signed"], 40*.2126)
        self.assertEqual(left["red_blue_step"]["magnitude"], 40)
        self.assertEqual(left["edge"][1]["hits"], [1, 0, 0])
        self.assertEqual(left["edge"][1]["fractions"], [.5, 0, 0])
        self.assertEqual(right["luma_step"]["magnitude"], 0)
        data["minimum_common"] = 2
        self.assertRaises(ValueError, compare_skin, data)

    def test_hidden_change_with_flat_mean(self):
        data = tracks()
        rows = data["takes"]["after"]
        rows[1]["points"]["cheek"][1] += 25
        rows[1]["points"]["brow"][1] -= 25
        measurements = compare_skin(data)["takes"]["after"]
        self.assertEqual(measurements["luma_step"]["magnitude"], 0)
        self.assertEqual(measurements["worst_point"]["step"], 25)
        self.assertEqual(measurements["worst_point"]["channel"], "G")

    def test_bad_inputs(self):
        for m in [None, {"max_rate": -1}, {"max_step": True}, {"speed": 1},
                  {"max_rate": math.nan}, {"max_acceleration": math.inf}]:
            self.assertRaises(ValueError, frame_list, plan(m))
        for ts, v in [([1, 2], [0, 0]), ([0, 1, 1], [0, 0, 0]),
                      ([0, 1, 2], [0, 1, 2]), ([0, 1, 2], [0, math.nan, 1])]:
            self.assertRaises(ValueError, reveal, ts, v)
        data = tracks()
        data["takes"]["before"][0]["frame"] = -.25
        self.assertRaises(ValueError, compare_skin, data)
        data = tracks()
        data["takes"]["after"][1]["edge"] = []
        self.assertRaises(ValueError, compare_skin, data)
        data = tracks()
        data["takes"]["after"][0]["points"]["brow"][1] = 256
        self.assertRaises(ValueError, compare_skin, data)
        self.assertRaises(ValueError, json.loads, '{"cheek": 0, "cheek": 1}', object_pairs_hook=unique)


if __name__ == "__main__":
    unittest.main()
