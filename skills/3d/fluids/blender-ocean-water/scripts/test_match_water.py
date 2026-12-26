import unittest
import numpy as np

import tempfile
from pathlib import Path
from PIL import Image
from match_water import compare, samples, crop


def swatch(*colours):
    return np.repeat(np.array([colours],np.uint8),64,axis=0)


class TestPatches(unittest.TestCase):
    def test_crop_edges(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"test.png"
            im=np.zeros((100,100,3),np.uint8)
            im[29:56,29:56]=87
            Image.fromarray(im).save(p)
            picked=crop(p,[.29,.29,.56,.56])
            self.assertEqual(picked.shape,(27,27,3))
            self.assertTrue(np.all(picked==87))

    def test_opposite_shifts(self):
        r=compare(swatch((17,84,84),(37,184,184)),swatch((20,82,102),(37,187,149)))
        self.assertLess(abs(r["shift_degrees"]),1.)
        self.assertGreater(r["bands"][0]["shift_degrees"],14.)
        self.assertLess(r["bands"][1]["shift_degrees"],-15.)
        self.assertLess(r["largest_band_shift_degrees"],-15.)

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
