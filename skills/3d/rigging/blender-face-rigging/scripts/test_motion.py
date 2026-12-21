"""Regression tests for measurements on connected eyes and moving skin. Run with Python 3.9+."""
import json
import math
import sys
import unittest

sys.dont_write_bytecode = True
from motion_checks import (aperture, compare_skin, field_response, reveal, sampling_grids,
                           opening_control, outside_edits, unique, window_motion)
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
    def test_opening_between_samples(self):
        key = opening_control([0, .3, .7, 1], [0, .02, .1, .12], .04, .5)
        self.assertEqual(key["kind"], "interpolated")
        self.assertAlmostEqual(key["value"], .4)
        self.assertEqual(key["bracket"], [.3, .7])

    def test_closure_control_runs_in_reverse(self):
        key = opening_control([0, .4, 1], [.2, .08, 0], .02, .2)
        self.assertAlmostEqual(key["value"], .85)
        self.assertEqual(key["bracket"], [.4, 1])
        found = opening_control([0, .4, 1], [.2, .08, 0], .08, .9)
        self.assertEqual(found, dict(kind="measured", value=.4, bracket=[.4, .4]))

    def test_keep_seal_on_plateau(self):
        for current, keep in ((.8, .8), (.3, .7)):
            key = opening_control([0, .7, 1], [.3, 0, 0], 0, current)
            self.assertEqual(key, dict(kind="plateau", value=keep, bracket=[.7, 1]))
        self.assertEqual(opening_control([0, 1], [0, 0], 0, .6)["value"], .6)

    def test_reject_ambiguous_sweeps(self):
        for args in (([0, .3, 1], [0, .2, .1], .08, .5),
                     ([0, .2], [0, .2], .21, .1),
                     ([0, 1], [0, .2], .1, -.2),
                     ([0, 1], [0, math.nan], .1, .3),
                     ([0, 1], [0, .3], True, .3),
                     ([0, 0], [0, .2], .1, 0),
                     ([0], [0], 0, 0), ([0, 1], [0], 0, 0)):
            with self.assertRaises(ValueError):
                opening_control(*args)

    def test_outer_handles_and_shared_endpoint(self):
        t = [-1, 0, .5, 1, 2, 3, 4, 4.5]
        a = [1]*8
        b = [.99, 1, .95, .5, .98, .3, 1, .999]
        w = [(0, 2), (2, 4)]
        self.assertEqual(outside_edits(t, a, b, w), [-1, 2, 4.5])
        self.assertEqual(outside_edits(t, a, b, w, .002), [-1, 2])
        self.assertEqual(outside_edits(t, a, a, []), [])

    def test_incomplete_retime_proof(self):
        t = [0, .5, 1, 1.5, 2]
        for w in ([(0, 1.1)], [(0, .5)], [(0, 1.5), (1, 2)], [(0, math.inf)]):
            with self.assertRaises(ValueError):
                outside_edits(t, t, t, w)
        with self.assertRaises(ValueError):
            outside_edits(t, t, t[:-1], [])
        with self.assertRaises(ValueError):
            outside_edits(t, t, t, [], -1)

    def test_detached_cells_at_different_densities(self):
        samples = [(0, 2, 0, 0), (0, 4, 0, 0), (.125, 2, 2, 1), (.125, 4, 9, 0),
                   (.5, 2, 12, 1), (.5, 4, 48, 4)]
        result = sampling_grids([4, 2], reversed(samples), [0, .5])
        self.assertEqual(result["exposure_flags"], [.5])
        self.assertEqual(result["intermediate_flags"], [.125])
        closed, probe, end = result["samples"]
        self.assertFalse(closed["flagged"])
        self.assertFalse(probe["persists"])
        self.assertEqual(probe["visible_spread_px2"], 1/16)
        self.assertTrue(end["persists"])
        self.assertEqual([g["detached_px2"] for g in end["grids"]], [.25, .25])

    def test_incomplete_or_invalid_grid(self):
        single = [(0, 2, 4, 1), (0, 4, 16, 0)]
        for bad in [single[:1], single + single, [(0, 2, 1, 1), (0, 4, 8, 0)],
                    [(0, 2, 0, 0), (0, 4, True, 0)], [(0, 2, 1, 0), (0, 3, 3, 0)]]:
            with self.assertRaises(ValueError):
                sampling_grids([2, 4], bad, [0])
        with self.assertRaises(ValueError):
            sampling_grids([2, 4], single, [0, .5])

    def test_frozen_field(self):
        out = field_response([(0, .125, 1), (.25, .5, 1), (.5, 1, 1)])
        self.assertEqual(out["observed_span"], 0)
        self.assertEqual(out["max_abs_error"], .875)
        self.assertEqual(out["frame"], 0)
        good = field_response([(0, 0, 0), (1, .75, .75)])
        self.assertEqual(good["max_abs_error"], 0)
        for bad in [[(0, 0, 0), (.5, 0, 1)], [(0, 0, 0), (1, 1, math.nan)],
                    [(0, 0, 0), (1, 1, .9, .5)]]:
            with self.assertRaises(ValueError):
                field_response(bad)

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
