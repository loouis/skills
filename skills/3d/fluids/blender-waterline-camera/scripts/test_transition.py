"""Exercise moving contact and film without Blender. Run from the skill root."""
import collections
import unittest
import numpy as np
import port
from types import SimpleNamespace
from spray_contact import deposits, strikes
from lens_map import classify, pack
from transition import Contact, GAP, closed_patch, projected_up
from crossing import FPS, LENS, DURATION, depth, pose


def flat(pts):
    return -pts[...,2]


def view(y):
    a = np.eye(4)
    a[:3,:3] = [[1,0,0],[0,0,-1],[0,1,0]]
    a[2,3] = y
    return a


def at(frame, fps=FPS, samples=4, grid=64):
    c = Contact(grid)
    for i in range((frame-1)*samples+1):
        t = i/(fps*samples)
        c.sample(t, pose(t), lambda p: depth(p,t))
    return c


def closure(case, mesh):
    v,f,peak = mesh
    case.assertGreater(peak, 0)
    edges = collections.Counter((a,b) for row in f for a,b in zip(row,np.roll(row,-1)))
    case.assertTrue(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()))
    def volume(tri):
        a,b,c=v[tri].transpose(1,0,2)
        return (np.cross(a,b)*c).sum()/6.
    case.assertGreater(volume(f[:,[0,1,2]])+volume(f[:,[0,2,3]]),0.)


class Motion(unittest.TestCase):
    def test_corner_clipping(self):
        slope = np.hypot(18/LENS,18/LENS*9/16)
        self.assertAlmostEqual(port.near_limit(0),.075)
        corner = port.near_limit(slope)
        self.assertTrue(.063 < corner < .065)
        self.assertLess(port.near_limit(slope,.0013),corner)
        with self.assertRaises(ValueError):
            port.near_limit(slope,.12)

    def test_initially_dry_and_entry(self):
        c = Contact(48)
        for i,h in enumerate([.11,.03,.0,-.05,-.12]):
            c.sample(i*.0125,view(h),flat)
            self.assertIsNone(c.film(flat)[0])

    def test_interpolated_exit_and_reentry(self):
        c = Contact(56)
        c.sample(0.,view(-.08),flat)
        c.sample(.1,view(.08),flat)
        np.testing.assert_allclose(c.released,(.08-c.points[...,1])/1.6,atol=1e-12)
        c.sample(.15,view(0.),flat)
        self.assertTrue(np.isneginf(c.released[c.depth>0]).all())
        still_dry = c.points[...,1]>.001
        before = c.released[still_dry].copy()
        c.sample(.2,view(.09),flat)
        np.testing.assert_array_equal(before,c.released[still_dry])
        self.assertTrue(np.all(c.released[c.points[...,1]<-.001]>.15))
        c.sample(.95,view(.09),flat)
        self.assertIsNone(c.film(flat)[0])

    def test_overscan_clearance_and_winding(self):
        c = Contact(56)
        c.sample(0.,view(-.12),flat)
        c.sample(.11,view(.033),flat)
        self.assertEqual(port.coverage(port.pupil_rays(lens=LENS),view(.033),flat)[1],0.)
        self.assertTrue(np.any(c.depth>0))
        mesh,h = c.film(flat)
        self.assertGreater((h>0).sum(),100)
        self.assertTrue((mesh[0][:,1]+.033>GAP).all())
        closure(self,mesh)

    def test_holes_and_diagonal_cells(self):
        x,y = np.meshgrid(np.arange(13.),np.arange(11.))
        inner = np.stack((x,y,-np.ones_like(x)),axis=2)
        ok = x>=0.
        ok[2:4,2:4]=False
        ok[6,8]=ok[8,6]=False
        closure(self,closed_patch(inner,inner-[0,0,.01],ok,np.ones_like(x)*.01))

    def test_shot_and_partial_frames(self):
        c = Contact(64)
        wet,thick = [],[]
        d = port.pupil_rays(96,54,lens=LENS)
        for f in range(round(DURATION*FPS)):
            t = f/FPS
            m = pose(t)
            c.sample(t,m,lambda p: depth(p,t))
            field,share = port.coverage(d,m,lambda p: depth(p,t))
            wet.append(share)
            mesh,h = c.film(lambda p: depth(p,t))
            thick.append(float(h.max()))
            if mesh is not None:
                p = np.einsum("ij,nj->ni",m[:3,:3],mesh[0]) + m[:3,3]
                self.assertLess(depth(p,t).max(),-GAP)
                self.assertTrue((h[c.depth>=0]==0.).all())
            if f==11:
                self.assertGreater(field[:,-1].mean(),field[:,0].mean()+.025)
        self.assertTrue(all(a<=b for a,b in zip(wet[:24],wet[1:25])))
        self.assertTrue(all(a>=b for a,b in zip(wet[24:],wet[25:])))
        self.assertEqual((wet[0],wet[24],wet[-1]),(0.,1.,0.))
        self.assertGreaterEqual(sum(0.<x<1. for x in wet[:24]),4)
        self.assertGreaterEqual(sum(0.<x<1. for x in wet[24:]),4)
        self.assertEqual(max(thick[:40]),0.)
        self.assertGreater(thick[43],.002)
        self.assertGreater(thick[51],.0001)
        self.assertEqual(max(thick[-8:]),0.)

    def test_shared_clock_and_determinism(self):
        a,b = at(47),at(93,fps=48,samples=2)
        np.testing.assert_array_equal(a.released,b.released)
        ma,ha = a.film(lambda p: depth(p,a.time))
        mb,hb = b.film(lambda p: depth(p,b.time))
        for x,y in zip((*ma,ha),(*mb,hb)):
            np.testing.assert_array_equal(x,y)
        fine = at(47,samples=8)
        common = np.isfinite(a.released) & np.isfinite(fine.released)
        self.assertLess(np.max(abs(a.released[common]-fine.released[common])),.0015)

    def test_bead_range_for_large_housing(self):
        c = Contact(56,radius=.2,offset=0.)
        c.sample(0.,view(-.35),flat)
        c.sample(.1,view(.35),flat)
        with self.assertRaisesRegex(ValueError,"reach"):
            c.film(flat)
        c = Contact(56,radius=.2,offset=0.,reach=.18)
        c.sample(0.,view(-.35),flat)
        c.sample(.1,view(.35),flat)
        self.assertIsNotNone(c.film(flat)[0])

    def test_strikes_follow_ids(self):
        a = SimpleNamespace(ids=[2,8,3],radius=[.001,.001,.001],
                            xyz=[[0,0,-.2],[.3,0,-.23],[0,0,.31]])
        b = SimpleNamespace(ids=[3,8,2],radius=[.002,.002,.003],
                            xyz=[[0,0,0],[.3,0,0],[0,0,.25]])
        hits = strikes(a,b,0.,.05,np.eye(4),np.eye(4))
        self.assertEqual([h.source for h in hits],[2])
        u = (.2-.075-.001)/(.45+.002)
        np.testing.assert_allclose(hits[0].point,[0,0,-.075])
        self.assertAlmostEqual(hits[0].seconds,.05*u)
        self.assertAlmostEqual(hits[0].radius,.001+.002*u)
        with self.assertRaises(ValueError):
            strikes(a,b,.1,.1,np.eye(4),np.eye(4))
        b.ids = [3,8,8]
        with self.assertRaises(ValueError):
            strikes(a,b,0.,.1,np.eye(4),np.eye(4))

    def test_moving_camera_and_airborne_deposit(self):
        a = SimpleNamespace(ids=[15],radius=[.0025],xyz=[[0,.16,.3]])
        cam1,cam2 = view(.3),view(.3)
        cam2[1,3] = .12
        hits = strikes(a,a,0.,.05,cam1,cam2)
        self.assertEqual(len(hits),1)
        c = Contact(120)
        c.sample(.05,cam2,flat)
        first = deposits(c,hits)
        first_y = np.average(c.points[...,1],weights=first)
        mesh,h = c.film(flat,extra=first)
        closure(self,mesh)
        self.assertLess(np.count_nonzero(h),h.size*.03)
        c.sample(.24,cam2,flat)
        second = deposits(c,hits)
        self.assertLess(np.average(c.points[...,1],weights=second),first_y-.005)
        c.sample(.26,view(-.14),flat)
        self.assertFalse(deposits(c,hits).any())
        c.sample(.31,cam2,flat)
        self.assertFalse(deposits(c,hits).any())

    def test_camera_map(self):
        c = at(43,grid=80)
        rays = port.pupil_rays(60,35,lens=LENS)
        field = lambda p: depth(p,c.time)
        labels = classify(c,rays,field)
        self.assertEqual(set(np.unique(labels)),{0,1,2})
        self.assertEqual(np.mean(labels==1),port.coverage(rays,c.world,field)[1])
        codes = np.array(pack(labels))
        np.testing.assert_array_equal(np.repeat(codes%3,codes//3),labels.ravel())
        c = at(50,grid=80)
        labels = classify(c,rays,field)
        self.assertTrue((labels==2).any() and not (labels==1).any())

    def test_reused_depth_buffer(self):
        c = Contact(48)
        buffer = np.zeros_like(c.released)
        def sample(points):
            buffer[:] = flat(points)
            return buffer
        c.sample(0.,view(-.08),sample)
        c.sample(.1,view(.08),sample)
        np.testing.assert_allclose(c.released,(.08-c.points[...,1])/1.6,atol=1e-12)
        original = c.depth.copy()
        self.assertIsNotNone(c.film(sample)[0])
        np.testing.assert_array_equal(c.depth,original)

    def test_last_drops_are_local(self):
        c = at(57,grid=120)
        mesh,amount = c.film(lambda p: depth(p,c.time))
        closure(self, mesh)
        self.assertLess(len(mesh[0])//2,amount.size*.20)

    def test_gravity_and_input_guards(self):
        np.testing.assert_allclose(projected_up(pose(.6)),[.034,.9994],atol=.002)
        with self.assertRaises(ValueError):
            projected_up(np.eye(4))
        c=Contact(48)
        with self.assertRaises(ValueError):
            c.film(flat)
        with self.assertRaises(ValueError):
            c.sample(0.,np.diag([1.,2.,1.,1.]),flat)
        with self.assertRaises(ValueError):
            c.sample(0.,view(0),lambda p: np.ones(2))
        c.sample(0.,view(0),flat)
        with self.assertRaises(ValueError):
            c.sample(0.,view(0),flat)


if __name__=="__main__":
    unittest.main()
