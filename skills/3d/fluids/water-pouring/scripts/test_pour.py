"""Run with python3 -B scripts/test_pour.py (NumPy). No Blender or writes."""

import unittest
from dataclasses import replace
import numpy as np
from pour import Pour, Settings, N
from caps import decorate, EVENTS


class Checks(unittest.TestCase):
    def test_arrival_duration(self):
        cfg = Settings(exponent=2, radius=31, rim=88, gap=115, tilt=5, headroom=10)
        p = Pour(cfg)
        duration = 4.75 + p.flight(0) - p.flight(p.H)
        q = Pour(replace(cfg, duration=duration))
        self.assertAlmostEqual(q.last - q.arrive[0], 4.75)
        self.assertAlmostEqual(q.area * q.H / 1000, 235.49, places=2)
        self.assertLess(q.level(q.stop), q.H)

    def test_dimensions(self):
        for cfg in (
            Settings(),
            Settings(
                exponent=2, radius=28, rim=72, gap=80, headroom=10, tilt=0, duration=4.1
            ),
        ):
            p = Pour(cfg)
            self.assertGreater(p.arrive[0], p.start)
            self.assertGreater(p.last, p.stop)
            self.assertTrue(np.all(np.diff(p.arrive) > 0))
            self.assertTrue(np.all(np.diff(p.height) >= 0))
            self.assertAlmostEqual(p.level(p.end), cfg.rim - cfg.headroom)
            self.assertAlmostEqual(
                p.Q * (cfg.duration - (0.135 + 0.26) / 2) / (p.H * p.area), 1
            )
            self.assertAlmostEqual(p.falling(p.flight(0)), 0)
            if cfg.exponent == 2:
                self.assertAlmostEqual(p.area, np.pi * cfg.radius**2)
            for i, t in enumerate(np.arange(0, p.end, 1 / 24)):
                dry, wet, men = p.glass(t)
                np.testing.assert_array_equal(dry[-1], wet[0])
                self.assertLess(wet[0, :, 2].max(), cfg.rim)
                if i % 9 == 0:
                    pool = p.surface(t, wet[0], men)
                    if t <= p.start:
                        self.assertIsNone(pool)
                    elif p.level(t) > 0:
                        v, f = pool
                        np.testing.assert_array_equal(v[:N], wet[0])
                        self.assertTrue(np.isfinite(v).all())
                        self.assertLess(f.max(), len(v))
                        if t >= p.last:
                            self.assertLess(v[:, 2].max(), cfg.rim)

    def test_air(self):
        p = Pour()
        a = p.air(3.5)
        self.assertGreater(len(np.intersect1d(a[0], p.air(3.54)[0])), 30)
        self.assertGreater(len(p.air(p.last + 0.14)[0]), 0)
        self.assertEqual(len(p.air(0.5)[0]), 0)
        self.assertEqual(len(p.air(p.end)[0]), 0)
        np.testing.assert_array_equal(a[1], Pour().air(3.5)[1])
        for t in np.arange(0, p.end, 0.05):
            _, xyz, r = p.air(t)
            self.assertTrue(np.all(xyz[:, 2] > r[:, 2]))
            self.assertTrue(
                np.all(
                    np.linalg.norm(xyz[:, :2], p.cfg.exponent, axis=1) + r[:, 0]
                    < p.cfg.radius
                )
            )

    def test_cap_handoff_and_drop(self):
        p = Pour()
        unit = np.vstack((np.eye(3), -np.eye(3)))

        def frame(dt):
            t = p.last + dt
            _, wet, m = p.glass(t)
            (v, f), films, air, drops = decorate(p, t, p.surface(t, wet[0], m), unit)
            self.assertTrue(np.isfinite(v).all())
            np.testing.assert_allclose(v[:N], wet[0], atol=1.0e-6)
            return len(films), len(air), len(drops)

        a, b = frame(0.299), frame(0.301)
        self.assertEqual(a[0] + 1, b[0])
        self.assertEqual(a[1] - 1, b[1])
        for x, y, delay, hold, r, vz in EVENTS[:3]:
            pop = delay + hold
            self.assertEqual(frame(pop + 0.027)[2], int(vz > 0))
            self.assertEqual(frame(pop + 0.103)[2], 0)
        self.assertEqual(frame(2.5), (0, 0, 0))

    def test_reject(self):
        for cfg in [Settings(headroom=0), Settings(speed=float("nan"))]:
            with self.assertRaises(ValueError):
                Pour(cfg)


if __name__ == "__main__":
    unittest.main()
