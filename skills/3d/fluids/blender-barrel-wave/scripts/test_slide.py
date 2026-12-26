"""Synthetic positive and negative controls for a shot-travel check."""
import unittest
import numpy as np
from slide_check import shift


class Slide(unittest.TestCase):
    def setUp(self):
        self.a=np.random.default_rng(2).normal(size=(95,146))

    def test_shift_with_exposure(self):
        for dy,dx in ((0,0),(5,-11),(-8,4),(13,15)):
            b=np.roll(self.a,(dy,dx),(0,1))*.8+1
            u,v,c=shift(self.a,b)
            self.assertEqual((u,v),(dx,dy))
            self.assertAlmostEqual(c,1.)

    def test_limit(self):
        for m in (16,24):
            b=np.roll(self.a,m,axis=1)
            with self.assertRaisesRegex(ValueError,"limit"):
                shift(self.a,b)
            self.assertEqual(shift(self.a,b,32)[:2],(m,0))

    def test_flat_and_tiny(self):
        for a in (np.full((64,64),16),self.a[:32,:32],self.a*1.e-13,self.a*np.nan):
            with self.assertRaises(ValueError):
                shift(a,a)

    def test_mismatched_and_unrelated(self):
        with self.assertRaises(ValueError):
            shift(self.a,self.a.T)
        with self.assertRaises(ValueError):
            shift(self.a,np.random.default_rng(55).normal(size=self.a.shape))


if __name__=="__main__":
    unittest.main()
