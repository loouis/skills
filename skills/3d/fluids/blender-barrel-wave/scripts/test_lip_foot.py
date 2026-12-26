"""Pure NumPy checks, including negative controls for folded geometry."""
import unittest
import numpy as np
from lip_foot import Foot, material_masks


class TestFoot(unittest.TestCase):
    def setUp(self):
        self.f = Foot(3, 5, 2.5, 2.25, 4, 8)

    def test_targets(self):
        p = np.array([[3, 0, 5], [3, 0, 7.5], [3, 4, 5], [0, 0, 5], [3, -2, 2.5]])
        q = self.f.move(p)
        self.assertAlmostEqual(q[0, 0], 3 + 2.5 * np.tan(np.deg2rad(8)))
        np.testing.assert_array_equal(q[1:], p[1:])
        np.testing.assert_array_equal(self.f.move(p, 0), p)
        np.testing.assert_allclose(self.f.move(p, .5), .5 * (q + p))

    def test_trailing_fade(self):
        f = Foot(3, 5, 2.5, 2.25, 4, 8, trail=6.)
        p = [[3, y, 5] for y in (-20, -6, -3, 0, 2, 4)]
        np.testing.assert_allclose(f.shift(p)/f.run,[0.,0.,.5,1.,.5,0.])
        self.assertAlmostEqual(self.f.shift(p)[0],self.f.run)
        with self.assertRaises(ValueError):
            Foot(3, 5, 2.5, 2.25, 4, 8, trail=-1)

    def test_injective(self):
        x = np.linspace(-1, 7, 10001)
        for a in (12, -12):
            q = Foot(3, 5, 2.5, 2.25, 4, a).move(np.c_[x, 0*x, 5+0*x])
            self.assertTrue(np.all(np.diff(q[:, 0]) > 0))
        with self.assertRaises(ValueError):
            Foot(3, 5, 2.5, .5, 4, 9)
        with self.assertRaises(ValueError):
            self.f.move([[0, 0, 0]], 2)

    def test_wall(self):
        m = material_masks(np.array([[0, 0, 0], [0, 0, 2]]),
                           np.array([[0, 0, 1], [1, 0, 0]]), 0., 2.)
        np.testing.assert_allclose(m["open"], [1., 0.])
        np.testing.assert_allclose(m["pull"], [0., 1.])
        self.assertEqual(1., m["up"][1])


if __name__ == "__main__":
    unittest.main()
