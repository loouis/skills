"""Numerical regression tests. Run using Python 3 and NumPy."""

import math
import unittest

import numpy as np

from roll import air_grid, bubbles, concentrate, contact_grid, plume, shape, surface, window, sky_patch


class Optics(unittest.TestCase):
    def test_bend_and_total_internal_reflection(self):
        limit = math.degrees(math.asin(1/1.333))
        a = np.deg2rad([0, 24, limit-.01, limit+.01, 74, 160])
        rays = np.stack([np.sin(a), a*0, np.cos(a)], axis=-1)
        out, ok = window(13*rays, [0, 0, 4])
        np.testing.assert_array_equal(ok, [True, True, True, False, False, False])
        np.testing.assert_allclose(out[ok, 0], 1.333*np.sin(a[ok]), atol=1e-8)
        np.testing.assert_allclose(np.linalg.norm(out[ok], axis=1), 1)
        self.assertFalse(out[~ok].any())

    def test_local_normal_controls_the_window(self):
        # The same camera ray meets a steep wall or a flat surface.
        ray = [1., 0., .2]
        out, ok = window(ray, [ray, [0., 0., 1.]])
        np.testing.assert_array_equal(ok, [True, False])
        np.testing.assert_allclose(out[0], np.array(ray)/np.linalg.norm(ray))

    def test_sky_patch(self):
        # The normal-incidence Fresnel reflectance of this dielectric is ~2%.
        normal = [0., 0., 1.]
        f0 = ((1.333-1)/(1.333+1))**2
        for h, factor in [(90., 1.), (78., .5), (66., 1/16)]:
            power = sky_patch(normal, normal, 1.333, 0., h, 12.)
            self.assertAlmostEqual(float(power), (1-f0)*factor)
        self.assertEqual(float(sky_patch([1., 0., .02], normal, 1.333)), 0.)
        with self.assertRaises(ValueError):
            sky_patch(normal, normal, 1.333, 0., 20., 0.)

    def test_bad_input(self):
        for v in ([0, 0, 0], [0, 1], [1, 2, float('nan')]):
            with self.assertRaises(ValueError):
                window(v, [0, 0, 1])
        with self.assertRaises(ValueError):
            window([0, 0, 1], [0, 0, 1], 0.85)


class Air(unittest.TestCase):
    def test_disconnected_pockets(self):
        a = np.random.default_rng(133).uniform(0, .98, (17,13,22)).astype(np.float32)
        a[:, 6] = 0.
        a[0,0,0] = 1.
        b = concentrate(a, 1.)
        self.assertTrue(b.min() >= 0 and b.max() <= 1)
        self.assertEqual(float(b[:, 6].max()), 0)
        for section in [np.s_[:, :6], np.s_[:, 7:]]:
            before, after = a[section], b[section]
            self.assertGreater(after.std(), before.std())
            self.assertAlmostEqual(before.sum(dtype=float), after.sum(dtype=float), delta=1.e-5)
        self.assertEqual(b[0,0,0], 1.)
        np.testing.assert_allclose(concentrate(a.T, 1.).T, b, atol=3.e-7)
        np.testing.assert_array_equal(concentrate(a, 0.), a)

    def test_measured_contact(self):
        wet = np.ones((120, 32, 64), dtype=bool)
        wet[43:45,:,:] = False
        src = np.tile([0., 0.], (32, 1))
        age = np.linspace(-.3, .4, 32)
        args = (wet, [-3., -.8, -2.5], .05)
        a = contact_grid(*args, src, age)
        self.assertEqual(float(a[:,age<=0].max()), 0.)
        self.assertEqual(float(a[~wet].max()), 0.)
        self.assertGreater(a.max(), .8)
        # Translate source / shore coordinates by 10 cells in an uncut region.
        wet[:] = True
        b = contact_grid(*args, src, age)
        c = contact_grid(*args, src + [.5, 0], age)
        np.testing.assert_allclose(b[10:-20], c[20:-10], atol=1.e-6)
        with self.assertRaises(ValueError):
            contact_grid(*args, src, np.r_[age, 0.])
        with self.assertRaises(ValueError):
            contact_grid(*args, src+np.nan, age)

    def test_carried_bubbles(self):
        xyz, sizes, ids = bubbles(.01, 13000)
        again = bubbles(.01, 13000)
        shifted, _, moved = bubbles(.02, 13000)
        for x, y in zip((xyz, sizes, ids), again):
            np.testing.assert_array_equal(x, y)
        self.assertTrue(np.all(sizes > 0))
        self.assertTrue(np.all(xyz[:, 2]+sizes < -.49))
        common, a, b = np.intersect1d(ids, moved, return_indices=True)
        self.assertGreater(len(common), .9*len(ids))
        np.testing.assert_allclose(shifted[b, 0]-xyz[a, 0], -.17*.01, atol=1e-9)
        self.assertLess(np.linalg.norm(shifted[b]-xyz[a], axis=-1).max(), .1)

    def test_bounds(self):
        for x in [-.1, np.inf, 1.01]:
            with self.assertRaises(ValueError):
                concentrate(np.full((2,2,2), x))
        with self.assertRaises(ValueError):
            air_grid(0, .001)
        with self.assertRaises(ValueError):
            air_grid(1)

    def test_tear_and_grid_boundary(self):
        a, o = air_grid(0., .05)
        self.assertTrue(a.min() >= 0 and .9 < a.max() <= 1)
        for k in range(3):
            b = np.moveaxis(a, k, 0)
            self.assertEqual(b[0].max(), 0)
            self.assertEqual(b[-1].max(), 0)
        self.assertTrue((o < 0).all())
        before, after = [x.sum(dtype=float) for x in [a, concentrate(a, .7)]]
        self.assertLess(abs(before/after-1), 1.e-6)
        # A 1→0.5 grid refinement should not radically change the amount of air.
        f, _ = air_grid(0., .025)
        self.assertLess(abs(f.sum(dtype=float)/(8*before) - 1.), .03)

    def test_fractional_time_travels_and_repeats(self):
        x, y, z = np.meshgrid(np.linspace(-2,2,54), np.linspace(-1,1,28), np.linspace(-2,-.5,23))
        def at(t):
            _, shift = shape(x, t)
            return plume(x, y + 1.56 + shift, z, t)
        a = at(0)
        b = at(1/85)
        later = at(.25)
        np.testing.assert_array_equal(a, at(0.))
        self.assertGreater(np.mean(np.abs(b-a)), 1.e-4)
        self.assertLess(np.mean(np.abs(b-a)), .25*np.mean(np.abs(later-a)))
        self.assertGreater(later.sum(), a.sum())


class Geometry(unittest.TestCase):
    def test_actual_overhang(self):
        for t in (-.5, 0, .5):
            xyz, coords, lip = surface(t)
            self.assertTrue(np.isfinite(xyz).all())
            self.assertTrue(np.all(np.diff(xyz[:,0,0]) > 0))
            self.assertGreater(xyz[:,:,2].min(), -.49)
            # A line crossing the curling roof should meet at least three interfaces.
            y = xyz[:, :, 1] - shape(xyz[:, :, 0], t)[1]
            above = (y > .79)
            self.assertTrue(np.all((above[:,1:] != above[:,:-1]).sum(axis=1) >= 3))
            self.assertTrue(np.all(np.diff(coords[:,:,1], axis=1) > 0))
            self.assertGreater(lip.max(), .95)


if __name__ == '__main__':
    unittest.main()
