"""Run with python3 -B scripts/test_port.py. All tests use synthetic scenes."""
import collections
import unittest
import numpy as np

import port


class Tests(unittest.TestCase):
    def setUp(self):
        self.d = port.pupil_rays(41, 24, lens=27.)
        self.cam = np.eye(4)
        self.flat = lambda p: -p[...,1]

    def test_sphere_and_eye(self):
        p = port.port_points(self.d)
        np.testing.assert_allclose(np.linalg.norm(p - [0,0,.045], axis=-1), .12, atol=1.e-10)
        self.assertTrue(np.all(p[...,2] < 0.))
        np.testing.assert_allclose(port.port_points([0.,0.,-1.]),[0,0,-.075])

    def test_camera_motion(self):
        fractions = []
        for h in np.linspace(.05,-.05,41):
            self.cam[1,3]=h
            fractions.append(port.coverage(self.d, self.cam, self.flat)[1])
        self.assertEqual((fractions[0], fractions[20], fractions[-1]), (0.,.5,1.))
        self.assertTrue(np.all(np.diff(fractions)>=0))
        self.assertGreater(len(set(fractions)),20)

    def test_rolled_camera(self):
        self.cam[:2,:2]=[[0.,-1.],[1.,0.]]
        z,_=port.coverage(self.d, self.cam, self.flat)
        self.assertTrue(np.all(z[:,0]>0) and np.all(z[:,-1]<0))

    def test_axis_mirror_and_degenerate_cases(self):
        with self.assertRaises(ValueError):
            port.port_points([0,0,-2])
        with self.assertRaises(ValueError):
            port.port_points(self.d, offset=.13)
        with self.assertRaises(ValueError):
            port.coverage(self.d, self.cam, lambda p: p)
        for scale in (2.,-1.):
            self.cam[0,0]=scale
            with self.assertRaises(ValueError):
                port.coverage(self.d, self.cam, self.flat)
        with self.assertRaises(ValueError):
            port.shell(-1.)

    def test_inner_outer_winding(self):
        v,f,peak=port.shell(.1,resolution=40)
        self.assertGreater(peak, .001)
        edges=collections.Counter((a,b) for face in f for a,b in zip(face,np.roll(face,-1)))
        self.assertTrue(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()))
        # Signed volume should be positive for outward normals.
        def volume(tri):
            a,b,c=v[tri].transpose(1,0,2)
            return (np.cross(a,b)*c).sum()/6
        self.assertGreater(volume(f[:,[0,1,2]])+volume(f[:,[0,2,3]]),0)
        a=len(v)//2
        r=np.linalg.norm(v-[0,0,.045],axis=1)
        np.testing.assert_allclose(r[:a],.12)
        self.assertTrue(np.all(r[a:]>r[:a]))

    def test_continuity_and_reproducibility(self):
        y,x=np.mgrid[-.04:.04:120j,-.055:.055:200j]
        h=port.thickness(x,y,.182)
        np.testing.assert_array_equal(h,port.thickness(x,y,.182))
        self.assertLess(np.max(abs(h-port.thickness(x,y,.1820001))),1e-6)
        self.assertGreater(np.max(abs(h-port.thickness(x,y,.19))),1e-5)
        self.assertLess(np.mean(port.thickness(x,y,.45)), np.mean(h)*.05)
        self.assertIsNone(port.shell(.7))


if __name__=="__main__":
    unittest.main()
