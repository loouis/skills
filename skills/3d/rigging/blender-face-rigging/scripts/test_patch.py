"""Exercise tangent derivatives and time sampling. Run with NumPy or Blender."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from patch_checks import motion, stack_motion, patch, fixed_probes, split_offsets, share_offsets

FACE = [[0, 1, 2]]
A = np.array([[0., 0., 0.], [1., 0., 0.], [.5, .0001, 0.]])


class Surface(unittest.TestCase):
    def test_moving_corner(self):
        # Peaks match exactly. A thin triangle inverts during the transition.
        bent = A.copy()
        bent[2, 1] *= -.5
        poses = ((0, A, A), (.25, A, bent), (1, A, A))
        out = motion(poses, FACE)
        self.assertEqual((out["turned"], out["collapsed"]), (1, 0))
        self.assertEqual(out["min_cosine"]["frame"], .25)
        self.assertAlmostEqual(out["min_area_ratio"]["value"], .5)
        self.assertAlmostEqual(out["max_gradient"]["value"], 1.5)
        self.assertEqual(out["max_gradient"]["vertices"], FACE[0])

    def test_combined_turn(self):
        def hinge(angle):
            out = A.copy()
            out[2, 1:] = A[2, 1]*np.array([np.cos(angle), np.sin(angle)])
            return out
        angle = np.deg2rad(55)
        rows = [(0., A, A, A), (.375, A, hinge(angle), hinge(2*angle)), (1., A, A, A)]
        report = stack_motion(iter(rows), FACE)
        self.assertEqual([report[n]["turned"] for n in ("prior", "latest", "combined")],
                         [0, 0, 1])
        self.assertEqual(report["combined"]["min_cosine"]["frame"], .375)
        self.assertAlmostEqual(report["combined"]["min_cosine"]["value"], np.cos(2*angle))
        self.assertAlmostEqual(report["combined"]["min_area_ratio"]["value"], 1.)

    def test_stack_matches_separate_checks(self):
        rows = []
        for frame in (0., .25, .75, 1.):
            base = A + np.array([frame, frame*.01, -frame])
            prior = base.copy()
            prior[2, 1] -= (frame == .25)*.00016
            final = base.copy()
            if frame == .75:
                final[2] = base[0]
            rows.append((frame, base, prior, final))
        result = stack_motion(iter(rows), FACE)
        for name, i, j in [("prior", 1, 2), ("latest", 2, 3), ("combined", 1, 3)]:
            check = motion(((s[0], s[i], s[j]) for s in rows), FACE)
            self.assertEqual(result[name], check)
        self.assertEqual(result["prior"]["turned"], 1)
        self.assertEqual(result["latest"]["turned"], 1)
        self.assertEqual(result["combined"]["turned"], 0)
        self.assertEqual(result["combined"]["collapsed"], 1)

    def test_stack_invalid_samples(self):
        valid = [(f, A, A, A) for f in (0., .5, 1.)]
        for mid in [(.5, A, A), (.5, A, A, A, A), (1., A, A, A),
                    (.5, A, A*np.nan, A), (.5, A, A, A[:2]), (.5, A, A*0, A)]:
            with self.assertRaises(ValueError):
                stack_motion([valid[0], mid, valid[-1]], FACE)
        with self.assertRaises(ValueError):
            stack_motion(valid[:2], FACE)

    def test_conditioned_edge(self):
        # A shared offset moves both sides. The softened turn retains its area.
        fixed = A.copy()
        fixed[:, 1] += .0002
        fixed[2, 1] -= .00002
        for scale in (1e-6, 1, 1e6):
            for order in ([0, 1, 2], [1, 2, 0], [1, 0, 2]):
                out = patch(A*scale, fixed*scale, [order])
                self.assertEqual(out["turned"], 0)
                self.assertAlmostEqual(out["min_area_ratio"]["value"], .8)
                self.assertAlmostEqual(out["max_gradient"]["value"], .2)

    def test_sharing_at_contact(self):
        # Both endpoints pass. A smooth-looking requested offset folds a thin face.
        p = np.vstack((A, [.5, .5, .2]))
        faces = [[0, 1, 2], [0, 2, 3], [2, 1, 3]]
        want = np.tile([.1, .05, .2], (4, 1))
        want[2] += [.0001, -.0002, .00003]
        want[3] += [.02, 0., 0.]
        original = want.copy()
        self.assertEqual(patch(p, p+want, faces)["turned"], 1)
        poses = [(p, 0.), (p, .6), (p, 1.), (p, .75)]
        fit = share_offsets(poses, faces, want, [2, 3], distance=.001)
        np.testing.assert_array_equal(want, original)
        np.testing.assert_array_equal(fit[:2], want[:2])
        self.assertGreater(fit[3, 0] - fit[0, 0], .019)
        self.assertLess(np.linalg.norm(fit[2]-fit[0]), .000003)
        audit = motion(((i, x, x+w*fit) for i, (x, w) in enumerate(poses)), faces)
        self.assertEqual(audit["turned"] + audit["collapsed"], 0)
        self.assertGreater(audit["min_area_ratio"]["value"], .98)

    def test_sharing_similarity(self):
        d = np.array([[.2, .1, 0.], [.4, .2, .01], [.3, .1498, .005]])
        tilt = np.array([[0., .8, .6], [1., 0., 0.], [0., .6, -.8]])
        base = share_offsets([(A, .5)], FACE, d, [1, 2], distance=.002)
        for scale in (.01, 100.):
            actual = share_offsets([(scale*A@tilt, -1.)], [[2, 1, 0]],
                                   scale*d@tilt, [2, 1], distance=.001*scale)
            np.testing.assert_allclose(actual/scale, base@tilt, atol=1e-12)

    def test_sharing_translation(self):
        shift = np.tile([.5, .8, .1], (3, 1))
        fit = share_offsets([(A, 1.)], FACE, shift, [0, 1, 2], distance=.001)
        np.testing.assert_array_equal(fit, shift)

    def test_sharing_exact_solution(self):
        d = np.zeros_like(A)
        d[2] = [1., 2., 3.]
        # One unknown with a penalty equal to the data term over two poses.
        other = A.copy()
        other[2] *= [1, 2, 1]
        fit = share_offsets([(A, .6), (other, 1.6)], FACE, d, [2], distance=.0001)
        np.testing.assert_allclose(fit, .5*d, atol=1e-12)

    def test_sharing_rejects_bad_data(self):
        for bad in ([], [1, 1], [True], [4], [-2], [1.1]):
            with self.assertRaises(ValueError):
                share_offsets([(A, 1.)], FACE, A, bad, distance=.01)
        for p, w, dist in ((A, 0., 1.), (A, np.nan, 1.), (A, 1., -1.),
                           (A, 1., np.inf), (np.zeros_like(A), 1., .2)):
            with self.assertRaises(ValueError):
                share_offsets([(p, w)], FACE, A, [2], distance=dist)

    def test_split_transition(self):
        # A blink-only correction dips across a narrow rim between two good poses.
        a = A.copy()
        a[2, 0] = .25
        delta = np.array([[0., .01, .02], [0., .03, .04], [0., .01485, .025]])
        source = delta.copy()
        repaired = split_offsets(a, delta, [[0, 2, 1]], max_aspect=.001)
        np.testing.assert_array_equal(source, delta)
        np.testing.assert_array_equal(repaired[:2], source[:2])
        np.testing.assert_allclose(repaired[2], [0., .015, .025])

        def poses(d):
            for t in (0., .25, .5, .75, 1.):
                yield t, a, a + 16*t*t*(1-t)*(1-t)*d

        problem = motion(poses(delta), FACE)
        self.assertEqual(problem["min_cosine"]["frame"], .5)
        self.assertGreater(problem["turned"], 0)
        clean = motion(poses(repaired), FACE)
        self.assertEqual((clean["turned"], clean["collapsed"]), (0, 0))
        self.assertGreater(clean["min_cosine"]["value"], .99)
        self.assertGreaterEqual(clean["min_area_ratio"]["value"], .999)

    def test_split_independent_and_oblique(self):
        # Share endpoints, retain an unrelated offset, reverse the winding.
        a = np.array([[0., 0., 0.], [2., 2., 1.], [.49, .51, .25],
                      [1.51, 1.49, .75], [2., 1., 3.]])
        d = np.arange(15).reshape(-1, 3)
        for scale in (1e-5, 1., 1e5):
            repaired = split_offsets(a*scale, d, [[0, 2, 1], [1, 3, 0]],
                                     max_aspect=.01, protected=[0, 1, 4])
            np.testing.assert_allclose(repaired[2:4], [d[0]+.75, d[1]-.75])
            np.testing.assert_array_equal(repaired[[0, 1, 4]], d[[0, 1, 4]])

    def test_split_guardrails(self):
        d = np.zeros_like(A)
        for bad in ([], [[0, 2, 1], [1, 2, 0]], [[0, 2, 1], [2, 1, 0]],
                    [[0, 0, 1]], [[0, 2, 0]], [[0, 1, 2]], [[0, 2, -1]]):
            with self.assertRaises(ValueError):
                split_offsets(A, d, bad, max_aspect=.001)
        for limit, locked in [(1e-6, []), (.001, [2]), (.001, [-1]),
                              (float('nan'), []), (True, [])]:
            with self.assertRaises(ValueError):
                split_offsets(A, d, [[0, 2, 1]], max_aspect=limit, protected=locked)
        with self.assertRaises(ValueError):
            split_offsets(A*[1, 0, 1], d, [[0, 2, 1]], max_aspect=.001)

    def test_oblique_patch(self):
        a = np.array([[0., 0., 0.], [.5, 2., 0.], [2., .2, 0.], [1., .5, 0.]])
        # Two orthogonal tangent derivatives. Translation cancels.
        d = np.array([[0., .1, .2], [-.4, 0., .3], [0., 0., 0.]])
        out = patch(a, a+a@d+10, [[1, 2, 0], [1, 0, 3]])
        self.assertEqual(out["count"], 2)
        self.assertAlmostEqual(out["max_gradient"]["value"], np.linalg.norm(d))
        self.assertGreater(out["min_cosine"]["value"], .8)

    def test_measurement_landmarks(self):
        altered = A.copy()
        altered[2, 2] = 1e-5
        self.assertEqual(fixed_probes(A, altered, [0, 2])["moved"], [2])
        self.assertFalse(fixed_probes(A, altered, [0, 1])["moved"])
        self.assertFalse(fixed_probes(A, altered, [0, 2], 1e-4)["moved"])
        with self.assertRaises(ValueError):
            fixed_probes(A, altered, [0, -1])
        with self.assertRaises(ValueError):
            fixed_probes(A, altered, [0], -1.)

    def test_flattened(self):
        flat = A.copy()
        flat[2] = flat[1]
        self.assertEqual(patch(A, flat, FACE)["collapsed"], 1)
        with self.assertRaises(ValueError):
            patch(flat, A, FACE)

    def test_reject_invalid(self):
        for t in ([], [[-1, 0, 1]], [[0, 1, 3]], [[0, 1, 1]], [[0., 1., 2.]]):
            with self.assertRaises(ValueError):
                patch(A, A, t)
        for pts in (A[:2], A[:, :2], A*np.nan, A.astype(str)):
            with self.assertRaises(ValueError):
                patch(A, pts, FACE)
        for times in ([.2, .3], [.2, .3, .3], [.2, np.nan, .5]):
            with self.assertRaises(ValueError):
                motion(((f, A, A) for f in times), FACE)


if __name__ == "__main__":
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Surface))
    if not result.wasSuccessful():
        raise SystemExit(1)
