"""Exercise tangent derivatives and time sampling. Run with NumPy or Blender."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from patch_checks import motion, patch, fixed_probes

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
