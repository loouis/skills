"""A rider's line over the moving water, frame by frame.

    python3 ride_path.py FIELD.npz OUT.json [--line LINE.json] [--run RUN] [--view-yaw 14]

Two things are chosen by hand: how far from the wall the rider is, and how fast they run along the crest. Everything else follows from the water:
height and slope from the water under the board, the nose along the track over the MOVING water, the lean against the rider's own acceleration.

FIELD comes from peel.py --opened (y = 0 is the landing). RUN is the solver folder (vel=1); without it the water is taken as standing still in the sea,
which is right in front of the wave and wrong on the wall, where water is pulled up. LINE is {"x": [[frame, metres]...], "along": [[frame, metres a frame]...],
"meet": [frame, y]}. OUT: {"n": {"loc", "nose", "deck", "up", "lean", "speed"}} in riding metres; see film_clock.py for the other frames of reference.
"""
import argparse
import json

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter1d as smooth

import open_tube

LINE = dict(  # tucked in the tube, up, a drop out of it, past a camera at frame 12, then two slow pumps
    x=[[-72, .86], [-62, .87], [-38, .74], [-14, .93], [16, .74], [48, .94], [80, .75], [112, .93], [127, .86]],
    along=[[-72, .097], [-30, .090], [-22, .078], [12, .017], [40, .005], [80, -.003], [127, .004]], meet=[12, 2.06])


class Water:
    """height and speed of the water in the riding frame"""

    def __init__(s, field, run=None, look_from=0.8):
        d = np.load(field)
        s.G, s.x, s.y, s.z = d["G"].astype(np.float32), d["x"], d["y"], d["z"]
        s.c, s.V, s.sea, s.opened = float(d["c"]), float(d["V"]), float(d["sea"]), bool(d["opened"])
        s.land, s.x0 = float(d["land"]), float(d["x0"])
        k = int(np.searchsorted(s.z, s.sea + look_from))  # start under the roof of the tube and go down to the first water
        wet = s.G[:, :, :k + 1] < 0
        n = np.maximum(k - np.argmax(wet[:, :, ::-1], 2), 0)
        a = np.take_along_axis(s.G, n[..., None], 2)[..., 0]
        b = np.take_along_axis(s.G, np.minimum(n + 1, len(s.z) - 1)[..., None], 2)[..., 0]
        H = s.z[n] + (s.z[np.minimum(n + 1, len(s.z) - 1)] - s.z[n]) * np.clip(-a / np.maximum(b - a, 1e-4), 0, 1)
        s.height = RegularGridInterpolator((s.x, s.y), H, bounds_error=False, fill_value=None)
        s.carry = None
        if run:
            from carry import Carry
            s.carry = Carry(run)

    def speed(s, p):
        """metres a second of the simulation, seen from the wave"""
        u = np.tile([-s.c, -s.V, 0.0], (len(p), 1))
        if s.carry is not None:
            k = open_tube.OPEN if s.opened else dict(x=1, y=1, z=1, hold=1, round=(.5, 2.4))
            x, y, z = open_tube.back(*p.T, o=k, sea=s.sea)
            c, V, P = s.c / k["x"], s.V / k["y"], s.carry.P
            t = s.land - y / V
            q = np.c_[x + s.x0 + c * t - P["ox"], np.full(len(x), s.carry.shape[1] * s.carry.h / 2), z - 0.05 - P["oz"]]
            w = s.carry.velocity(q, t)
            u[:, 0] += w[:, 0] * k["x"]
            u[:, 2] += w[:, 2] * k["z"]
        return u


def ride(water, line=LINE, first=-60, last=125, rate=80.0, view_yaw=0.0, yaw_until=(10, 36), board=(0.25, 0.5)):
    """rate = film frames per simulated second. view_yaw turns the nose away from the wall while a low camera looks at it head on (see the notes)."""
    n = np.arange(first - 12, last + 13)
    unit = lambda q: q / np.linalg.norm(q, axis=1, keepdims=True)
    k = np.array(line["x"], float)
    x = smooth(CubicSpline(k[:, 0], k[:, 1])(np.clip(n, k[0, 0], k[-1, 0])), 2.0)
    k = np.array(line["along"], float)
    y = np.cumsum(smooth(PchipInterpolator(k[:, 0], k[:, 1])(np.clip(n, k[0, 0], k[-1, 0])), 3.0))
    y += line["meet"][1] - np.interp(line["meet"][0], n, y)
    a, b = [q.ravel() for q in np.meshgrid(np.linspace(-1, 1, 5) * board[0], np.linspace(-1, 1, 5) * board[1])]
    M = np.linalg.pinv(np.c_[a, b, np.ones(25)])  # the plane that fits the water under the whole board, not under one point
    plane = smooth(np.array([M @ water.height(np.c_[p + a, q + b]) for p, q in zip(x, y)]), 1.5, axis=0)
    deck = unit(np.c_[-plane[:, 0], -plane[:, 1], np.ones(len(n))])
    pos = np.c_[x, y, plane[:, 2]]
    v = np.gradient(pos, axis=0)
    push = smooth(np.gradient(smooth(v, 2.0, axis=0), axis=0) * rate ** 2, 3.0, axis=0)
    over = v * rate - water.speed(pos)
    track = unit(smooth(np.array([np.interp(n + 2, n, q) for q in over.T]).T, 4.0, axis=0))  # they steer with the nose, so it turns a little before the line does
    soft = np.clip((n - yaw_until[0]) / (yaw_until[1] - yaw_until[0]), 0, 1)
    w = np.radians(-view_yaw * (1 - soft * soft * (3 - 2 * soft)))
    nose = np.c_[track[:, 0] * np.cos(w) - track[:, 1] * np.sin(w), track[:, 0] * np.sin(w) + track[:, 1] * np.cos(w), track[:, 2]]
    nose = unit(nose - deck * (nose * deck).sum(1, keepdims=True))
    up = unit(np.array([0, 0, 9.81]) + 0.8 * push)  # what feels like up to the rider
    side = np.cross(nose, deck)
    lean = np.degrees(np.arctan2(-(up * side).sum(1), (up * deck).sum(1)))
    keep = (n >= first) & (n <= last)
    out = {str(int(i)): dict(loc=pos[j].round(4).tolist(), nose=nose[j].round(4).tolist(), deck=deck[j].round(4).tolist(), up=up[j].round(4).tolist(),
                             lean=round(float(lean[j]), 2), speed=round(float(np.linalg.norm(over[j])), 2)) for j, i in enumerate(n) if keep[j]}
    off = np.degrees(np.arccos(np.clip((unit(nose[:, :2]) * unit(over[:, :2])).sum(1), -1, 1)))
    turn = np.degrees(np.arccos(np.clip((nose[1:] * nose[:-1]).sum(1), -1, 1)))
    return out, dict(slowest=float(np.linalg.norm(over[keep], axis=1).min()), fastest=float(np.linalg.norm(over[keep], axis=1).max()), hardest_push_g=float(np.linalg.norm(push[keep], axis=1).max() / 9.81),
                     nose_off_track_deg=float(off[keep].max()), fastest_turn_deg_a_frame=float(turn[keep[1:]].max()))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("field")
    a.add_argument("out")
    a.add_argument("--line")
    a.add_argument("--run")
    a.add_argument("--rate", type=float, default=80.0)
    a.add_argument("--first", type=int, default=-60)
    a.add_argument("--last", type=int, default=125)
    a.add_argument("--view-yaw", type=float, default=0.0)
    o = a.parse_args()
    path, report = ride(Water(o.field, o.run), json.load(open(o.line)) if o.line else LINE, o.first, o.last, o.rate, o.view_yaw)
    json.dump(path, open(o.out, "w"), indent=0)
    for k, v in report.items():
        print("%-26s %.2f" % (k, v))


if __name__ == "__main__":
    main()
