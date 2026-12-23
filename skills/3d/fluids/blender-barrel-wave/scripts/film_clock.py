"""One clock and three frames of reference. Every script that places something in the film should use these, and nothing else.

  film frame n     n = 0 is the moment the lip lands at y = 0
  simulation time  t = n / rate
  riding metres    travel with the wave: x from the wall, y along the crest from the landing point, z up.   Tube, lip, white water at the landing, rider, camera path
  sea metres       stand still in the water: what does not travel with the wave.                             Ripples, foam lace, bubbles left behind, a boat, the reef
  scene metres     riding in x, sea in y (y + vy t): handy in Blender, because the wave then only moves along one axis

The two sides agree at n = 0. A thing at rest in the sea slides through the riding frame by -vx, -vy a second.

    python3 film_clock.py --n 24 --sea 3 0       where a thing that floats at sea (3, 0) is seen from the wave in frame 24
"""
import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Clock:
    vx: float = 9.68   # how fast the wave runs over the sea towards the shore, metres per simulated second (opened tube)
    vy: float = 9.80   # how fast the landing point runs along the crest
    rate: float = 80.0  # film frames per simulated second: 24 a second shown, about three times slower than life

    def time(self, n):
        return n / self.rate

    def frame(self, t):
        return t * self.rate

    def sea_to_riding(self, X, Y, n):
        t = self.time(n)
        return X - self.vx * t, Y - self.vy * t

    def riding_to_sea(self, x, y, n):
        t = self.time(n)
        return x + self.vx * t, y + self.vy * t

    def riding_to_scene(self, x, y, n):
        return x, y + self.vy * self.time(n)

    def scene_to_riding(self, x, y, n):
        return x, y - self.vy * self.time(n)

    def step(self):
        """how far the sea slides under the wave from one film frame to the next"""
        return self.vx / self.rate, self.vy / self.rate


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--n", type=float, required=True)
    a.add_argument("--sea", type=float, nargs=2, metavar=("X", "Y"))
    a.add_argument("--riding", type=float, nargs=2, metavar=("x", "y"))
    for k in ("vx", "vy", "rate"):
        a.add_argument("--" + k, type=float, default=getattr(Clock, k))
    o = a.parse_args()
    c = Clock(o.vx, o.vy, o.rate)
    print("t = %.4f s, the sea slides %.4f m in x and %.4f m in y a film frame" % (c.time(o.n), *c.step()))
    if o.sea:
        print("riding  x %.3f  y %.3f" % c.sea_to_riding(*o.sea, o.n))
    if o.riding:
        print("sea     X %.3f  Y %.3f" % c.riding_to_sea(*o.riding, o.n))
        print("scene   x %.3f  y %.3f" % c.riding_to_scene(*o.riding, o.n))


if __name__ == "__main__":
    main()
