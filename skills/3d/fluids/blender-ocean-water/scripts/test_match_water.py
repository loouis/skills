import unittest
import numpy as np

from match_water import compare, samples


def swatch(*colours):
    return np.repeat(np.array([colours],np.uint8),64,axis=0)


class TestPatches(unittest.TestCase):
    def test_black_and_white(self):
        self.assertAlmostEqual(samples(swatch((0,0,0)))[-1],0.)
        self.assertAlmostEqual(samples(swatch((255,255,255)))[-1],100.)

    def test_changing_proportions(self):
        shadow,light=(5,76,100),(21,176,188)
        result=compare(swatch(shadow,shadow,light),swatch(shadow,light,light))
        self.assertEqual(result["shared_bins"],2)
        self.assertAlmostEqual(result["shift_degrees"],0.)
        self.assertGreater(np.ptp(result["median_lightness"]),20.)

    def test_disjoint(self):
        r=compare(swatch((2,73,98)),swatch((15,161,178)))
        self.assertEqual(r["shared_bins"],0)
        self.assertNotIn("shift_degrees",r)

    def test_wrap(self):
        r=compare(swatch((230,20,24)),swatch((230,24,20)),width=95)
        self.assertAlmostEqual(r["shift_degrees"],2.29,places=1)

    def test_colour_and_foam(self):
        r=compare(swatch((0,140,140)),swatch((0,140,168),(242,241,243)),width=95)
        self.assertAlmostEqual(r["shift_degrees"],10.,places=1)
        self.assertEqual(r["matched_weight"],64)

    def test_mixed_colour(self):
        x=swatch((245,10,10),(10,208,208))
        self.assertNotIn("shift_degrees",compare(x,x,width=95))


if __name__=="__main__":
    unittest.main()
