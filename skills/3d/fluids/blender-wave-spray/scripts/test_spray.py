"""Check the numerical part with python3 -B scripts/test_spray.py."""
import unittest

import numpy as np

import spray_example as example
import audit
from probe import to_points
from contact import first_impact
from spray import Sample, emit, join, sample, density, transmission


class MovingContact(unittest.TestCase):
    def setUp(self):
        self.args = dict(times=[.1, .2], tip_xyz=[[1., 0., .6], [1.2, 0., .1]],
                         gap=[.4,-.2], inward_velocity=[[2., 0., -5.]]*2,
                         normal=[[0., 0., 1.]]*2, receiver_velocity=[[1., 0., 1.]]*2)

    def test_subframe(self):
        hit = first_impact(**self.args)
        self.assertAlmostEqual(hit.time, 1./6)
        self.assertAlmostEqual(hit.closing_speed, 6.)
        np.testing.assert_allclose(hit.xyz, [1.+.2*2/3, 0., .6-.5*2/3])
        np.testing.assert_allclose(hit.slip, [1., 0., 0.])
        np.testing.assert_allclose(hit.launch([1., 0., 0.], .5, .5, 1.), [5., 0., 4.])

    def test_no_false_launch(self):
        for k, row in [('gap', [.4, .1]), ('gap', [-.2, .1]),
                       ('normal', [[0.,0.,-1.]]*2),
                       ('receiver_velocity', [[2.,0.,-5.]]*2)]:
            self.assertIsNone(first_impact(**dict(self.args, **{k:row})))

    def test_tangent_required(self):
        with self.assertRaises(ValueError):
            first_impact(**self.args).launch([0., 0., 1.])

    def test_invalid_motion(self):
        with self.assertRaises(ValueError):
            first_impact(**dict(self.args, times=[.3,.1]))


class Tracking(unittest.TestCase):
    def test_after_pulse(self):
        layers,density,origin,step = example.clouds(1.15)
        self.assertNotIn("spit",layers)
        self.assertTrue(all(len(batch.ids)>0 for batch in layers.values()))
        self.assertTrue(np.isfinite(density).all() and density.max()>0.)


    def drop(self, k=9, **options):
        return emit(k, 1., (0, 1, .1), (1., 0., 2.), **options)

    def test_same_time_after_seek(self):
        first, second = self.drop(), self.drop(10)
        a = sample(join([first, second]), 1.13)
        sample(first, 1.2)
        b = sample(join([self.drop(10), self.drop()]), 1.13)
        np.testing.assert_array_equal(a.xyz[np.argsort(a.ids)], b.xyz[np.argsort(b.ids)])
        for key in (1., 1.1, 1.15):
            small = sample(first, key)
            self.assertTrue(np.array_equal(first.ids, small.ids))

    def test_reused_ids(self):
        with self.assertRaises(ValueError):
            join([self.drop(), self.drop()])

    def test_valid_births(self):
        for opt in [dict(life=-.32), dict(drag_time=0.), dict(radius=(.01, -.03)),
                    dict(groups=0), dict(wind=[np.nan, 1., 0.])]:
            with self.assertRaises(ValueError):
                self.drop(**opt)

    def test_visibility_interval(self):
        b = self.drop()
        self.assertFalse(len(sample(b, .99).ids))
        self.assertEqual(sample(b, 1.).radius.sum(), 0.)
        self.assertTrue(sample(b, 1.15).radius.sum() > 0.)
        self.assertFalse(len(sample(b, 2.).ids))

    def test_velocity_and_drag(self):
        b = self.drop()
        dt, t = 1.e-5, 1.22
        now = sample(b, t)
        before, after = sample(b, t-dt), sample(b, t+dt)
        np.testing.assert_allclose((after.xyz-before.xyz)/(2*dt), now.velocity, atol=1.e-8)
        dvdt = (b.wind-now.velocity)/b.drag_time[:, None] + [0., 0., -9.81]
        np.testing.assert_allclose((after.velocity-before.velocity)/(2*dt), dvdt, atol=1.e-8)

    def test_cohort_rises_rolls_and_falls(self):
        b = self.drop(spread=(0., 0., 0.))
        a, c, d = (sample(b, q) for q in (1.05, 1.18, 1.36))
        self.assertTrue(np.all(a.xyz[:, 0] < c.xyz[:, 0]))
        self.assertTrue(np.all(d.xyz[:, 0] > c.xyz[:, 0]))
        self.assertTrue(np.all(a.velocity[:, 2] > 0))
        self.assertTrue(np.all(d.velocity[:, 2] < 0))
        self.assertTrue(np.mean(d.xyz[:, 2]) < np.mean(c.xyz[:, 2]))

    def test_first_reentry_on_a_moving_surface(self):
        b = self.drop()
        def gap(xyz, t):
            return xyz[:, 2] - np.where((t > 1.08) & (t < 1.13), 3., -1.)
        # All points would be visible after the wave passes if only the
        # current air mask was applied.
        self.assertEqual(len(sample(b, 1.07, gap).ids), len(b.ids))
        self.assertFalse(len(sample(b, 1.2, gap).ids))
        self.assertTrue(len(sample(b, 1.2).ids))

    def test_submerged_birth(self):
        b = self.drop()
        f = sample(b, 1.2, lambda xyz, t:xyz[:, 2] - .105)
        self.assertEqual(len(f.ids), 0)

    def test_bad_clearance_fails(self):
        with self.assertRaises(ValueError):
            sample(self.drop(), 1.01, lambda xyz, t: .3)


class Fog(unittest.TestCase):
    def column(self, x):
        droplet = Sample(np.array([0]), np.array([[x, 0., 0.]]),
                         np.zeros((1, 3)), np.array([.01]), np.array([.1]))
        return density(droplet, (-1., -1., -1.), (21, 21, 21), .1)

    def test_total_cross_section(self):
        for x in (0., .02, .09999, .32):
            self.assertAlmostEqual(float(self.column(x).sum()) * .1**3,
                                   np.pi*.01**2, places=9)

    def test_blur_follows_subvoxel_motion(self):
        x = .037
        sigma = self.column(x)
        centres = np.arange(21) * .1 - 1.
        self.assertAlmostEqual(float((sigma * centres[:, None, None]).sum() / sigma.sum()),
                               x, places=6)

    def test_no_wrap_at_boundary(self):
        self.assertTrue(np.all(self.column(-1.)[-6:] == 0.))

    def test_stop_at_first_visible_surface(self):
        # Three hits before, inside and beyond a unit box. Stop at each hit.
        sigma = np.full((10, 10, 10), 2.)
        lo = [.05]*3
        hits = np.array([[.5, -.1, .5], [.5, .25, .5], [.5, 6., .5]])
        t = to_points(sigma, lo, .1, [.5, -1., .5], hits)
        np.testing.assert_allclose(t, np.exp(-np.array([0., .5, 2.])))
        diagonal = to_points(sigma, lo, .1, [-1., -1., -1.], [[2., 2., 2.]])
        np.testing.assert_allclose(diagonal, np.exp(-2*np.sqrt(3)))

    def test_translation_and_early_miss(self):
        t = to_points(np.ones((8,8,8)), [0.,0.,0.], .5, [0.,0.,0.],
                      [[0.,0.,0.], [0.,0.,2.]])
        np.testing.assert_allclose(t, [1., np.exp(-2.)])
        out = to_points(np.ones((8,8,8)), [0.,0.,0.], .5,
                        [10., 0., 0.], [[10., 0., 2.]])
        self.assertEqual(out[0], 1.)

    def test_depth(self):
        sigma = np.ones((3, 25, 5)) * .5
        np.testing.assert_allclose(transmission(sigma, .08), np.exp(-1.))
        self.assertTrue(np.all(transmission(2*sigma, .08) < transmission(sigma, .08)))


class History(unittest.TestCase):
    def test_contact_between_substeps(self):
        h=emit(3,0.,(0.,0.,.1),(0.,0.,2.),groups=1,strands=1,spread=(0.,0.,0.))
        def dip(p,t):
            return np.abs(t-.03)-.004
        times=[.02,.03,.04,.05]
        frames=[sample(h,t,dip,step=.02,observations=times) for t in reversed(times)]
        self.assertEqual([len(f.ids) for f in frames],[0,0,0,1])
        with self.assertRaises(ValueError):
            sample(h,.03,dip,observations=[np.nan])

    def test_flag_old_points_coming_back(self):
        h=emit(5,0.,(0.,0.,.1),(0.,0.,2.),groups=1,strands=4,spread=(0.,0.,0.))
        a,b=sample(h,.03),sample(h,.05)
        cut=Sample(*(v[:2] for v in (a.ids,a.xyz,a.velocity,a.radius,a.age)))
        q=audit.compare(cut,b)
        self.assertEqual((q['born'],q['reappearing']),(0,len(b.ids)-2))


    def test_residual_catches_a_hold(self):
        b = emit(42, 0., (0, 0, 2), (3, -1, 1))
        f = sample(b, .21)
        g = sample(b, .22)
        self.assertLess(audit.compare(f, g)['p95_residual_mm'], .02)
        g.xyz[:] = f.xyz
        self.assertGreater(audit.compare(f, g)['p95_residual_mm'], 15.)

    def test_reseeding(self):
        a = sample(emit(42, 0., (0, 0, 2), (3, -1, 1)), .21)
        b = sample(emit(43, 0., (0, 0, 2), (3, -1, 1)), .22)
        self.assertEqual(audit.compare(a, b)['retained'], 0)

    def test_front_discounts_a_fast_outlier(self):
        f = Sample(np.arange(5), np.array([[0., 1., 0.], [.1, 2., 0.], [.1, 40., 0.],
                                           [.4, 1., 0.], [.4, 12., 0.]]),
                   np.zeros((5, 3)), np.array([.001, .001, .00005, .001, 0.]), np.ones(5))
        reach = audit.front(f, [0., 0., 0.], [0., 2., 0.])
        np.testing.assert_allclose(reach, [2., 1., np.nan, np.nan])
        with self.assertRaises(ValueError):
            audit.front(f, [0., 0., 0.], [0., 0., 0.])

    def test_compressed_ledge(self):
        f = sample(emit(4, 0., (0, 0, 2), (1, 0, 0)), .12)
        f.xyz[:, 2] = .315
        hist = audit.height_profile(f, lambda xyz, t:xyz[:, 2], .12)
        self.assertEqual(hist.argmax(), 12)
        self.assertAlmostEqual(hist[12], float(np.pi * np.sum(f.radius**2)))


class Curtain(unittest.TestCase):
    def test_impact_follows_source(self):
        b = join(example.packets(.1, 'impact'))
        x, y = example.line(b.birth)
        np.testing.assert_allclose(b.origin[:, 0], x)
        self.assertTrue(np.all(b.origin[:, 1] <= y))
        self.assertTrue(np.all(example.gap(b.origin, b.birth) > 0.))

    def test_interval_has_full_preroll(self):
        events = join(example.packets(.3, 'impact', since=.05))
        previous = join(example.packets(.05, 'impact'))
        for field in ('ids', 'xyz'):
            a = getattr(sample(events, .05), field)
            b = getattr(sample(previous, .05), field)
            np.testing.assert_array_equal(a, b)
        with self.assertRaises(ValueError):
            list(example.packets(.3, 'impact', since=.4))

    def test_mouth_turns_on_after_first_frame(self):
        self.assertFalse(list(example.packets(example.TIMES['crest'], 'spit')))
        self.assertTrue(list(example.packets(example.TIMES['impact'], 'spit')))


if __name__ == '__main__':
    unittest.main()
