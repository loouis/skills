import unittest
import numpy as np

import ride
import ride_example as example


class Rider(unittest.TestCase):
    def test_clock(self):
        t = np.linspace(0,4,4001)
        f = ride.pose_time(t,1.,3.,.625)
        np.testing.assert_allclose(f[[0,1000,2000,3000,-1]],[0,1,2.3125,3.625,4.625])
        self.assertTrue(np.all(np.diff(f)>0))
        np.testing.assert_allclose(np.gradient(f,t)[[1000,3000]],1.,atol=1e-5)
        with self.assertRaises(ValueError):
            ride.pose_time(2,2,2,.6)

    def test_pole_and_reach(self):
        p = ride.knee([0,0,1],[0,0,0],[0,1,0],.6,.6)
        self.assertAlmostEqual(p[2],.5)
        self.assertGreater(p[1],0)
        for pole,leg in (([0,0,.4],.6),([0,1,.5],.49),([0,1,.5],.5)):
            with self.assertRaises(ValueError):
                ride.knee([0,0,1],[0,0,0],pole,leg,leg)

    def test_fit(self):
        flat=np.array([[x,y,-.04] for x in [-.3,.3] for y in [-.1,.1]])
        p,R,h = ride.seat([0,0],[2,1],lambda x,y:.2*y,flat)
        np.testing.assert_allclose(h,0,atol=1e-12)
        np.testing.assert_allclose(R.T @ R,np.eye(3),atol=1e-12)
        self.assertAlmostEqual(p[2],.04*np.sqrt(1.04))
        for vel,foot in (([0,0],flat),([1,0],flat[:1]),([1,0],flat*0)):
            with self.assertRaises(ValueError):
                ride.seat([0,0],vel,example.bank,foot)

    def test_gap_and_slip(self):
        gap,slip = ride.contact([.003,-.004,-.002],[0,0,0],[0,0,3])
        self.assertAlmostEqual(gap,-.002)
        self.assertAlmostEqual(slip,.005)

    def test_track(self):
        p,R = ride.from_track(dict(loc=[1,2,3],deck=[0,0,2],nose=[0,3,.0001]),.055)
        np.testing.assert_allclose(p,[1,2,3.055])
        np.testing.assert_allclose(R[:,0],[0,1,0])
        self.assertAlmostEqual(np.linalg.det(R),1.)
        with self.assertRaises(ValueError):
            ride.from_track(dict(loc=[0,2,3],deck=[0,0,1],nose=[0,0,.3]))

    def test_projection(self):
        q = ride.travel([[1,1],[5,1],[5,4]],[10,4,6])
        self.assertEqual(q["path_px"],7.)
        self.assertEqual(q["travel_in_boards"],.5)
        self.assertEqual(q["min_width_ratio"],.4)
        with self.assertRaises(ValueError):
            ride.travel([[0,0],[0,0]],[12,0])

    def test_sequence(self):
        last=None
        for t in np.linspace(0,1.5,181):
            p,R,j,frame,view,z = example.solve(t)
            self.assertAlmostEqual(np.linalg.det(R),1.)
            self.assertTrue(z.min()<0.<z.max())
            self.assertLess(abs(z).max(),.08)
            if last is not None:
                self.assertLess(np.linalg.norm(j["BackKnee"]-last),.021)
            last=j["BackKnee"]
            for f in example.FEET:
                self.assertAlmostEqual(np.linalg.norm(j[f+"Knee"]-j[f+"Ankle"]),example.SHIN)
                self.assertAlmostEqual(np.linalg.norm(j[f+"Hip"]-j[f+"Knee"]),example.THIGH)


if __name__=="__main__":
    unittest.main()
