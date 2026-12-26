"""Run from the skill root with python3 -B scripts/test_wake.py."""
import unittest
import numpy as np
import wake as w
from measure_wake import footprints


def line(z=-.10, speed=7., key=1, side=0):
    t = np.linspace(-1,1,81)
    pos = np.zeros((len(t),2,3))
    pos[:,:,0] = speed*t[:,None]
    pos[:,:,2] = z
    if side:
        pos[:,1,0] += .18
    else:
        pos[:,1,2] += .05
    return w.Edge(key,t,pos,side)


def data(source, t=0., water=None, **kwargs):
    return w.cloud(source,t,water or w.FlatWater(),rate=2400,**kwargs)


class WakeTests(unittest.TestCase):
    def test_subframe_capture(self):
        result=[]
        for f in (1.,1.125):
            frames,times,now=w.capture_grid(f,1,1/24.,.21)
            self.assertLessEqual(times[0],now-.21)
            self.assertGreaterEqual(times[-1],now)
            self.assertTrue(np.array_equal(frames*4,np.round(frames*4)))
            p=np.column_stack((1.75*np.sin(times*4.),1.75*np.cos(times*4.),times*0-.13))
            e=w.Edge(1,times,np.stack((p,p+[0,0,.10]),axis=1))
            result.append(data(e,now))
        a,b=result
        common,i,j=np.intersect1d(a['id'],b['id'],return_indices=True)
        self.assertGreater(len(common),300)
        np.testing.assert_array_equal(a['source'][i],b['source'][j])
        np.testing.assert_array_equal(a['born'][i],b['born'][j])

    def test_grid_exact_endpoint(self):
        frames,times,now=w.capture_grid(3.,0.,1/80.,.21,3)
        self.assertEqual(frames[-1],3.)
        self.assertEqual(times[-1],now)

    def test_bad_grid(self):
        for step,life,n in ((0,.21,4),(-1,.21,4),(.1,0,4),(.1,.21,.5)):
            with self.assertRaises(ValueError):
                w.capture_grid(1.,0.,step,life,n)

    def test_tip_and_span(self):
        e = line()
        a,v = e.sample([-.4,0,.1],[0,.5,1])
        np.testing.assert_allclose(a,[[-2.8,0,-.1],[0,0,-.075],[.7,0,-.05]])
        np.testing.assert_allclose(v[:,0],7.)

    def test_missing_history(self):
        with self.assertRaises(ValueError):
            data(line(),-.9)

    def test_zero_relative_speed(self):
        self.assertEqual(len(data(line(), water=w.FlatWater((7.,0.)))['id']),0)

    def test_only_wet_points(self):
        self.assertEqual(data(line(.2))['position'].shape,(0,3))
        c = data(line(-.023))
        self.assertTrue((c['source'][:,2] < 0.).all())
        self.assertTrue((c['position'][c['radius']>0.,2] < 0.).all())

    def test_rail_contact(self):
        for z in (-.11,.15):
            self.assertEqual(data(line(z,side=1))['id'].size,0)
        c = data(line(-.01,side=1))
        self.assertGreater(c['wet'].sum(),0)
        self.assertTrue((c['position'][~c['wet'],2] > 0.).any())
        np.testing.assert_allclose(c['position'][c['wet'],2],0.,atol=1e-12)
        self.assertTrue((c['position'][:,1] > 0.).all())

    def test_landing_on_a_moving_bank(self):
        class Bank:
            def surface(self,t,p):
                return (p[:,2]-.5*p[:,1]-.13*t)/np.sqrt(1.25), np.broadcast_to(
                    np.array([0.,-.5,1.])/np.sqrt(1.25), p.shape)
            def velocity(self,t,p):
                return np.broadcast_to((0.,0.,.13),p.shape)
        b = np.array([0.,0.])
        velocity = np.array([[.2,.4,.93],[.2,.0,2.13]])
        # First point returns at .6/4.905, then rises with the bank.
        p, wet = w.flight(Bank(), np.zeros((2,3)), velocity, b, .2, .01)
        np.testing.assert_array_equal(wet,[True,False])
        self.assertAlmostEqual(p[0,0],.2*.6/4.905,places=5)
        self.assertAlmostEqual(p[0,2],.5*p[0,1]+.13*.2,places=8)
        self.assertAlmostEqual(p[1,2],.2*2.13-4.905*.2**2,places=8)

    def test_seeking(self):
        a = data(line(),-.005)
        b = data(line(),.005)
        _,i,j = np.intersect1d(a['id'],b['id'],return_indices=True)
        self.assertGreater(len(i),200)
        for k in ('born','source','span'):
            np.testing.assert_array_equal(a[k][i],b[k][j])
        for k,v in data(line(),-.005).items():
            np.testing.assert_array_equal(a[k],v)

    def test_old_trail_not_dragged_into_turn(self):
        a,b = line(),line()
        b.points[b.times>0,:,1] += .20
        p,q = data(a,.07),data(b,.07)
        _,i,j = np.intersect1d(p['id'],q['id'],return_indices=True)
        old = p['born'][i] < 0
        np.testing.assert_allclose(p['position'][i[old]],q['position'][j[old]],atol=1e-12)
        self.assertGreater(np.max(np.abs(p['position'][i]-q['position'][j])),.17)

    def test_midpoint_current(self):
        class Acceleration:
            def velocity(self,t,p):
                v = np.zeros_like(p)
                v[:,1] = 2.*t
                return v
        start = np.array([-.51,0.,.24,.29])
        a = w.advect(Acceleration(),np.zeros((4,3)),start,.29,.08)
        np.testing.assert_allclose(a[:,1],.29**2-start**2,atol=1.e-12)

    def test_no_travel_offset_at_birth(self):
        ids,b,q = w.births(1,3,2400,.01,.01)
        c = data(line(speed=9.),b[-1],peel=.014)
        i = np.where(c["id"]==ids[-1])[0]
        self.assertEqual(len(i),1)
        np.testing.assert_allclose(c["position"][i],c["source"][i],atol=1e-12)

    def test_peel_is_local(self):
        c = data(line())
        altered = data(line(),peel=.01)
        delta = np.linalg.norm(c["position"]-altered["position"],axis=1)
        self.assertGreater(delta.max(),0.)
        self.assertLessEqual(delta.max(),.01)
        self.assertTrue((delta[-c["born"]*7.>.14] < 1e-12).all())

    def test_pixel_scale(self):
        self.assertEqual(w.apparent_diameter(.001,900.,1.8),1.)
        self.assertEqual(w.apparent_diameter(.001,1800.,1.8),2.)
        with self.assertRaises(ValueError):
            w.apparent_diameter(.001,1800.,-.1)

    def test_invalid_marker(self):
        with self.assertRaises(ValueError):
            w.Edge(2,[0,1],np.zeros((2,2,3)))
        with self.assertRaises(ValueError):
            line().sample(-1.1,.5)

    def test_raster_threshold(self):
        off = np.zeros((5, 5, 3), np.uint8)
        on = off.copy()
        on[1, 1] = 24
        on[1, 3] = 23
        on[3, 1] = [0, 0, 255]
        on[3, 3] = [0, 40, 0]
        self.assertEqual(footprints(on, off, [0, 0, 5, 5], 24)["complete"], 2)

    def test_raster(self):
        off = np.zeros((10,15,3),np.uint8)
        on = off.copy()
        on[5,5] = on[6,6] = 255
        on[4,9] = 99
        on[3,2] = 99
        f = footprints(on,off,[2,2,12,8])
        self.assertEqual((f["complete"],f["touches_border"],f["largest_area_px"]),(2,1,2))
        self.assertEqual(f["affected_pixels"],4)
        self.assertIsNone(footprints(off,on,[2,2,12,8])["p90_equivalent_diameter_px"])


if __name__ == '__main__':
    unittest.main()
