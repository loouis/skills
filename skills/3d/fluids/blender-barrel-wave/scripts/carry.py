"""Where did this bit of water come from? Follows points of the wave back through the saved speeds, so ripples, streaks and foam can be drawn
where the water WAS, and are then dragged up the face and round the tube by the water itself.

    python3 carry.py RUN [--points 2000]        checks a run: how far do two neighbouring frames disagree about the same water

In your own script:

    c = Carry(RUN)                              # RUN was made with vel=1 (v####.bin); all speeds are read as needed
    start = c.origin(points, t)                 # points[n, 3]: x, y, z in tank metres at simulation time t (one number, or one for each point)

`start` is a fixed address for that water: use it as the texture coordinate. Do not use the average travel of the solver's drops (path=1) for fine
detail: it jumps when drops enter or leave a cell. Plain numpy, so a million points take minutes; that is fine once a film frame, on the processor.
"""
import argparse
import os

import numpy as np

from wave_frames import frames, front_speed, header, load, params


class Carry:
    def __init__(s, run, keep=4):
        s.P = params(run)
        s.files = [f for f in frames(run) if header(f)[4] >= s.P["tout"] - 1e-3]
        s.v = [os.path.join(os.path.dirname(f), "v" + os.path.basename(f)[1:]) for f in s.files]
        if not all(os.path.exists(v) for v in s.v):
            raise SystemExit("This run has no saved speeds: run the solver with vel=1.")
        s.t = np.array([header(f)[4] for f in s.files], float)
        s.shape, _, _, s.h, _ = header(s.files[0])

    def _speed(s, k):
        return np.memmap(s.v[k], np.float16, "r", 32, (*s.shape, 3))

    def _at(s, V, p):
        n, h = s.shape, s.h
        a = [np.clip(p[:, 0] / h - 0.5, 0, n[0] - 1.001), (p[:, 1] / h - 0.5) % n[1], np.clip(p[:, 2] / h - 0.5, 0, n[2] - 1.001)]
        i = [q.astype(int) for q in a]
        f = [(q - k)[:, None] for q, k in zip(a, i)]
        out = 0
        for A in (0, 1):
            for B in (0, 1):
                for C in (0, 1):
                    w = (f[0] if A else 1 - f[0]) * (f[1] if B else 1 - f[1]) * (f[2] if C else 1 - f[2])
                    out = out + w * V[i[0] + A, (i[1] + B) % n[1], i[2] + C]
        return out

    def velocity(s, p, t):
        """speed of the water at tank points p[n, 3]; t is one moment or one for each point"""
        t = np.broadcast_to(np.asarray(t, float), len(p))
        k = np.clip(np.searchsorted(s.t, t) - 1, 0, len(s.t) - 2)
        w = np.clip((t - s.t[k]) / (s.t[k + 1] - s.t[k]), 0, 1)[:, None]
        u = np.empty((len(p), 3))
        for n in np.unique(k):
            m = k == n
            u[m] = (1 - w[m]) * s._at(s._speed(n), p[m]) + w[m] * s._at(s._speed(n + 1), p[m])
        return u

    def origin(s, points, t, dt=1 / 60.0, along=True):
        """Walk back to the first saved moment on one shared set of moments, so that two film frames take the same steps through the same water.
        along=False keeps the water in its slice of the crest: right when the wave is laid out as slices, as peel.py does."""
        p = np.array(points, float)
        keep = np.array([1.0, 1.0 if along else 0.0, 1.0])
        T = np.broadcast_to(np.asarray(t, float), len(p)).copy()
        grid = np.arange(s.t[0], max(T.max(), s.t[0]) + dt, dt)
        for lo, hi in zip(grid[-2::-1], grid[:0:-1]):
            m = np.nonzero(T > lo + 1e-9)[0]
            if not len(m):
                continue
            now = np.minimum(T[m], hi)  # points that start between two steps join with a short first step
            d = (now - lo)[:, None]
            u = s.velocity(p[m], now) * keep
            u = s.velocity(p[m] - 0.5 * d * u, now - 0.5 * d[:, 0]) * keep
            p[m] -= d * u
            T[m] = lo
        return p


def check(run, count):
    """take surface points of a late frame, carry them one frame on with the water, and ask both frames for the origin"""
    c = Carry(run)
    k = len(c.t) - 2
    f = load(c.files[k])
    face = front_speed(run)
    x = face["x0"] + face["c"] * c.t[k] - c.P["ox"]
    i = np.argwhere(np.abs(f["phi"].astype(np.float32)) < 0.5)
    i = i[np.abs((i[:, 0] + 0.5) * c.h - x) < 6]  # only the breaking part: far away the water hardly moves
    r = np.random.default_rng(1)
    p = (i[r.choice(len(i), min(count, len(i)), replace=False)] + 0.5) * c.h
    t0, t1 = c.t[k], c.t[k + 1]
    q, n = p.copy(), 8
    for a in range(n):
        d = (t1 - t0) / n
        u = c.velocity(q, t0 + a * d)
        q += d * c.velocity(q + 0.5 * d * u, t0 + (a + 0.5) * d)
    a, b = c.origin(p, t0), c.origin(q, t1)
    d = np.hypot(a[:, 0] - b[:, 0], a[:, 2] - b[:, 2])
    return dict(points=len(p), moved=float(np.median(np.linalg.norm(q - p, axis=1))), slip=float(np.median(d)), worst_tenth=float(np.percentile(d, 90)))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("run")
    a.add_argument("--points", type=int, default=2000)
    o = a.parse_args()
    d = check(o.run, o.points)
    print("%d surface points round the tube: the water moved %.1f cm between two saved frames, its address slipped %.2f cm (worst tenth %.2f cm)" % (d["points"], 100 * d["moved"], 100 * d["slip"], 100 * d["worst_tenth"]))
