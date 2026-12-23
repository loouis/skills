"""Lay one simulated crash out along the crest, so it becomes a wave that peels.

    python3 peel.py RUN OUT.npz [--t 0.25] [--peel 7] [--from -24 --to 30] [--use 49 62] [--opened]

A real barrel breaks bit by bit along its crest. Water at distance y from the landing point is simply the same crash, y / V seconds younger:

    water(x, y, z) = simulation(x, z, landing time - y / V)          y = 0: the lip touches down here;  + : still unbroken;  - : broken

V (`--peel`) is how fast the landing runs along the crest. In this riding frame the wave keeps its shape. What changes with film time `--t` is the
water that streams through it: which part of the uneven crest stands where is tied to the SEA, not to the wave.

Saved: G half[nx][ny][nz] (cells, negative in water), x, y, z in riding metres (y = 0 is always the landing), and c, V, land, t, sea, x0.
With --opened the axes are already moved by open_tube.py. Needs numpy and scipy.
"""
import argparse
import os

import numpy as np
from scipy import ndimage as nd

import open_tube
from wave_frames import bed, frames, front_speed, header, load, params


class Run:
    """a finished run, with a small cache"""

    def __init__(s, folder, use=None, along=0.12):
        s.P = params(folder)
        s.files = [f for f in frames(folder) if header(f)[4] >= s.P["tout"] - 1e-3]
        s.t = np.array([header(f)[4] for f in s.files])
        (s.nx, s.ny, s.nz), _, _, s.h, _ = header(s.files[0])
        s.x = (np.arange(s.nx) + 0.5) * s.h + s.P["ox"]
        s.z = (np.arange(s.nz) + 0.5) * s.h + s.P["oz"]
        s.reef = s.z[None] < bed(s.x, s.P)[:, None] + 3 * s.h
        f = front_speed(folder)
        if f["land"] is None:
            raise SystemExit("The tube never closes in this run: let it run longer or change the wave.")
        s.c, s.x0, s.land = f["c"], f["x0"], f["land"]
        s.use, s.along, s.raw, s.done = use, along, {}, {}
        s.lag = np.zeros(s.ny, int)
        s.lag = np.round(s.landing_lag() * s.P["fps"]).astype(int)

    def phi(s, n):
        if n not in s.raw:
            if len(s.raw) > 9:
                s.raw.pop(next(iter(s.raw)))
            p = np.clip(load(s.files[n])["phi"].astype(np.float32), -0.45, 0.45)
            p[np.broadcast_to(s.reef[:, None], p.shape)] = -0.45
            s.raw[n] = p
        return s.raw[n]

    def landing_lag(s):
        """The crest is uneven, so slices land at slightly different moments. This is each slice's own delay: taking it out lets the lip come down as one unbroken curtain."""
        first = int(np.searchsorted(s.t, s.land - 0.25))
        N = range(max(0, first), min(len(s.t), first + 18))
        gap = []
        for n in N:
            w = s.phi(n) < 0
            k0 = int(1.0 / s.h)
            roof = k0 + np.argmax(~w[:, :, k0:], 2)
            hang = w & (np.arange(s.nz)[None, None] > roof[..., None])
            f = int((s.x0 + s.c * s.t[n] - s.P["ox"]) / s.h)
            hang[:f] = False
            hang[f + int(4 / s.h):] = False
            tip = np.where(hang.any((0, 2)), np.argmax(hang.any(0), 1), s.nz) * s.h
            gap.append(tip - roof[f + int(1 / s.h):f + int(3 / s.h)].min(0) * s.h)
        gap = nd.gaussian_filter1d(np.array(gap), 2, axis=1, mode="wrap")
        t = s.t[list(N)]
        L = np.full(s.ny, np.nan)
        for j in range(s.ny):
            b = np.nonzero(gap[:, j] < 0.45)[0]  # the tip has come within 45 cm of the trough
            if len(b):
                L[j] = t[0] if b[0] == 0 else np.interp(-0.45, -gap[b[0] - 1:b[0] + 1, j], t[b[0] - 1:b[0] + 1])
        if np.isnan(L).all():
            return np.zeros(s.ny)
        L = np.where(np.isfinite(L), L, np.nanmedian(L))
        return nd.gaussian_filter1d(L - L.mean(), 2, mode="wrap")

    def even(s, n):
        """frame n with every slice landing in step, lightly smoothed along the crest"""
        if n not in s.done:
            if len(s.done) > 4:
                s.done.pop(next(iter(s.done)))
            r = np.clip(n + s.lag, 0, len(s.files) - 1)
            A = np.empty((s.nx, s.ny, s.nz), np.float32)
            for m in np.unique(r):
                A[:, r == m] = s.phi(m)[:, r == m]
            s.done[n] = nd.gaussian_filter1d(A, s.along / s.h, axis=1, mode="wrap") if s.ny > 4 else A
        return s.done[n]

    def slice_at(s, Y):
        """Which slice of the tank stands at sea metre Y. The tank repeats, which the eye finds at once. So the crest wanders slowly back and forth inside one
        good stretch of it (`use`), which also gives the lip a slow unevenness without a repeat."""
        a, b = s.use or (0, s.ny - 1)
        return (a + b) / 2 + (b - a) / 2 * (0.6 * np.sin(Y * 0.71 + 1.0) + 0.4 * np.sin(Y * 1.23 + 2.2))


def layout(R, V, shift, y, xa=-26.0, xb=22.0, sy=0.3, sxz=0.7, keep=0.0144):
    """the riding field; `shift` = how far the landing has run along the crest since film time 0"""
    x = np.arange(xa, xb + R.h / 2, R.h)
    G = np.empty((len(x), len(y), R.nz), np.float32)
    for j, yy in enumerate(y):
        t = np.clip(R.land - yy / V, R.t[0], R.t[-1])
        n = int(np.clip(np.searchsorted(R.t, t) - 1, 0, len(R.t) - 2))
        w = float(np.clip((t - R.t[n]) / (R.t[n + 1] - R.t[n]), 0, 1))
        fy = R.slice_at(yy + shift)
        j0 = int(fy)
        v, j1 = fy - j0, min(j0 + 1, R.ny - 1)
        acc = 0
        for m, wt in ((n, 1 - w), (n + 1, w)):  # each frame is first moved with the wave, then blended: otherwise two frames smear a wave that moved several cells
            p = R.even(m)
            q = p[:, j0] * (1 - v) + p[:, j1] * v
            fx = np.clip((x + R.x0 + R.c * R.t[m] - R.P["ox"]) / R.h - 0.5, 0, R.nx - 1.001)
            i = fx.astype(int)
            u = (fx - i).astype(np.float32)[:, None]
            acc = acc + wt * (q[i] * (1 - u) + q[i + 1] * u)
        G[:, j] = acc
    G = nd.gaussian_filter(G, (sxz, sy / (y[1] - y[0]), sxz), mode="nearest")
    return x, G - keep / R.h  # the landed lip is one or two cells thick: without this 1.4 cm the smoothing opens holes in it


def remove_arch(R, x, y, G, V, keep=0.1):
    """Take away the smooth hollow sheet the solver still throws up ahead of the landed lip. Real waves show broken white water there, which has to be made
    separately. Ahead of the lip's foot the water becomes one plain surface: the lip's own back runs on down to the sea."""
    h, z = R.h, R.z
    sea, t = R.P["d"], R.land - y / V
    after = t > R.land - 0.04
    if not after.any():
        return G
    w = G < 0
    top = np.where(w.any(2), G.shape[2] - np.argmax(w[:, :, ::-1], 2), 0) * h + R.P["oz"]
    k0 = int(1.0 / h)
    first = (k0 + np.argmax(~w[:, :, k0:], 2)) * h + R.P["oz"]
    foot, xp, hp = np.full((3, len(y)), np.nan)
    for j in np.nonzero(after)[0]:
        q = nd.gaussian_filter1d(top[:, j], 1.5)
        a, b = np.searchsorted(x, (-9, 1.6))
        c = int(np.argmax(nd.uniform_filter1d(q, 9)[a:b])) + a  # the wave's own crest, never the splash's
        n = c
        while n < len(x) - 3 and not (q[n] < sea + 1.6 and q[n + 1] >= q[n] - 0.004):  # down the back of the lip to the dent behind the splash
            n += 1
        at = lambda e: x[c + int(np.argmax(q[c:] < sea + e))]
        xp[j], hp[j] = (x[n], max(q[n] - sea, 0.05)) if at(0.9) > x[n] else (at(0.9), 0.9)
        foot[j] = xp[j] + np.clip((xp[j] - at(hp[j] + 0.6)) / 0.6, 0.25, 1.2) * max(hp[j] - keep, 0)
    dy = y[1] - y[0]
    foot, xp, hp = [nd.gaussian_filter1d(nd.median_filter(np.interp(y, y[after], q[after]), int(0.9 / dy) | 1), 0.8 / dy) for q in (foot, xp, hp)]
    line = sea + hp[None] - (x[:, None] - xp[None]) * ((hp - keep) / np.maximum(foot - xp, 0.05))[None]
    on = (x[:, None] > xp[None]) & after[None]
    G = np.where(on[..., None], np.maximum(G, np.clip((z[None, None] - np.maximum(line, sea + keep)[..., None]) / h, -0.45, 0.45)), G).astype(np.float32)
    s = nd.gaussian_filter(np.minimum(first, sea + keep), (0.5 / h, 0.8 / dy), mode="nearest")
    flat = np.clip((z[None, None] - s[..., None]) / h, -0.45, 0.45).astype(np.float32)
    u = np.clip((x[:, None] - foot[None] + 0.1) / 0.4, 0, 1)
    u = u * u * (3 - 2 * u) * np.clip((t - (R.land - 0.04)) / 0.06, 0, 1)[None]
    return nd.gaussian_filter(G * (1 - u[..., None]) + flat * u[..., None], (0.5, 0.8, 0.5), mode="nearest")


def one_piece(G, h, dy):
    """drop loose blobs of water and pinholes of air: drops are made separately, and specks inside the water are grid grain"""
    w = G < 0
    L, n = nd.label(w)
    q = nd.sum(w, L, range(n + 1))
    G[w & (L != np.argmax(q))] = 0.2
    L, n = nd.label(~w)
    q = nd.sum(~w, L, range(n + 1))
    G[~w & (q * h * h * dy < 1.5)[L]] = -0.2
    return G


def axis(lo, hi, a, b, fine, coarse):
    """grid lines `fine` apart between a and b, opening up to `coarse` further out"""
    def out(p, e):
        r, d = [], fine
        while p < e:
            d = min(coarse, d * 1.06)
            p += d
            r.append(p)
        return r
    return np.array([-q for q in out(-a, -lo)][::-1] + list(np.arange(a, b + fine / 2, fine)) + out(b, hi))


def resample(G, ax, old, new):
    """smooth (cubic) resampling along one axis"""
    p = np.clip((new - old[0]) / (old[1] - old[0]), 0, len(old) - 1)
    i = np.minimum(p.astype(int), len(old) - 2)
    f = (p - i).astype(np.float32).reshape([-1 if a == ax else 1 for a in range(G.ndim)])
    w = (((-0.5 * f + 1) * f - 0.5) * f, (1.5 * f - 2.5) * f * f + 1, ((-1.5 * f + 2) * f + 0.5) * f, (0.5 * f - 0.5) * f * f)
    return sum(np.take(G, np.clip(i + k - 1, 0, len(old) - 1), ax) * w[k] for k in range(4))


def peel(folder, t=0.0, V=7.0, ya=-24.0, yb=30.0, dy=0.1, use=None, fine=0.0, near=(-5.0, 7.0), opened=False):
    R = Run(folder, use)
    y = np.arange(ya, yb + dy / 2, dy)
    x, G = layout(R, V, V * t, y)
    G = one_piece(remove_arch(R, x, y, G, V), R.h, dy)
    z = R.z
    if fine:  # finer cells where the camera looks, coarser far away
        X, Y, Z = axis(x[0], x[-1], -2, 4.5, fine, 0.3), axis(y[0], y[-1], *near, fine, 0.4), axis(z[0], z[-1], R.P["d"] - 1.2, R.P["d"] + 3.6, fine, 0.12)
        G = resample(resample(resample(G, 1, y, Y), 0, x, X), 2, z, Z)
        x, y, z = X, Y, Z
    out = dict(G=G.astype(np.float16), x=x, y=y, z=z, c=R.c, V=V, land=R.land, t=t, sea=R.P["d"], x0=R.x0, lag=R.lag, opened=opened)
    if opened:
        out["x"], out["y"], out["z"] = open_tube.tube(x, y * 0, z[:1])[0], open_tube.tube(1.0, y, 0.0)[1], open_tube.tube(1.0, 0.0, z, sea=R.P["d"])[2]
        out["c"], out["V"] = open_tube.speeds(R.c, V)
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("run")
    a.add_argument("out")
    a.add_argument("--t", type=float, default=0.0, help="film time: seconds of the simulation since the lip landed at y = 0")
    a.add_argument("--peel", type=float, default=7.0, help="speed of the landing along the crest, m/s, before the tube is opened")
    a.add_argument("--from", dest="ya", type=float, default=-24.0)
    a.add_argument("--to", dest="yb", type=float, default=30.0)
    a.add_argument("--dy", type=float, default=0.1)
    a.add_argument("--use", type=int, nargs=2, metavar=("A", "B"), help="slices of the tank with the best lip (default: all)")
    a.add_argument("--fine", type=float, default=0.0, help="cell size near the camera, for example 0.022 (default: as simulated)")
    a.add_argument("--opened", action="store_true", help="move the axes with open_tube.py")
    o = a.parse_args()
    d = peel(o.run, o.t, o.peel, o.ya, o.yb, o.dy, o.use, o.fine, opened=o.opened)
    tmp = o.out + ".part.npz"  # written beside it and moved, so a reader never opens half a file
    np.savez(tmp, **d)
    os.replace(tmp, o.out)
    print("wave %.2f m/s to the shore, %.2f m/s along the crest, lip lands at %.2f s, field %s" % (d["c"], d["V"], d["land"], d["G"].shape))


if __name__ == "__main__":
    main()
