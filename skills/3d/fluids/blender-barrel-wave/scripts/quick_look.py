"""A shaded picture of a peeled wave without Blender: enough to judge the shape, the light through the lip and the framing. Not the final water.

    python3 quick_look.py FIELD.npz OUT.jpg [--eye 6 9 6.4] [--look 1.2 -3 6.4] [--lens 26] [--size 1280 720]

FIELD comes from peel.py (riding metres, y = 0 is where the lip lands). It takes about half a minute on the processor. There is no white water in it.
Needs numpy, scipy and Pillow.
"""
import argparse

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline

SUN = np.array([-0.62, -0.42, 0.66])  # behind the wave, so the lip glows
DEEP, BODY, THIN = np.array([0.004, 0.045, 0.085]), np.array([0.01, 0.21, 0.27]), np.array([0.30, 0.86, 0.78])


class Field:
    def __init__(s, path):
        d = np.load(path)
        s.G, s.ax, s.sea = d["G"].astype(np.float32), [d[k].astype(float) for k in "xyz"], float(d["sea"])
        y = np.arange(s.ax[1][0], s.ax[1][-1], 0.12)  # opening the tube spreads the slices apart: fill in between them smoothly
        s.G, s.ax[1] = CubicSpline(s.ax[1], s.G, axis=1)(y).astype(np.float32), y
        s.G = nd.gaussian_filter(s.G, (0.8, 1.5, 0.8), mode="nearest")
        step = [float(np.diff(a).min()) for a in s.ax]
        s.far = nd.distance_transform_edt(s.G >= 0, sampling=step).astype(np.float32)  # metres to the nearest water: how far a ray may jump
        s.lo, s.hi, s.step = np.array([a[0] for a in s.ax]), np.array([a[-1] for a in s.ax]), min(step)

    def at(s, A, p):
        q = [np.interp(p[:, k], s.ax[k], np.arange(len(s.ax[k]))) for k in range(3)]
        return nd.map_coordinates(A, q, order=1, mode="nearest")

    def inside(s, p):
        return ((p >= s.lo) & (p <= s.hi)).all(1)

    def normal(s, p):
        e = 0.6 * s.step
        n = np.stack([s.at(s.G, p + e * np.eye(3)[k]) - s.at(s.G, p - e * np.eye(3)[k]) for k in range(3)], 1)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)

    def hit(s, o, d, reach=90.0):
        """distance along each ray to the water, or inf; outside the field the sea is flat"""
        with np.errstate(divide="ignore", invalid="ignore"):
            a, b = (s.lo - o) / d, (s.hi - o) / d
            flat = np.where(d[:, 2] < 0, (s.sea - o[:, 2]) / d[:, 2], np.inf)
        flat = np.where(flat > 0, flat, np.inf)
        t0, t1 = np.maximum(np.minimum(a, b).max(1), 0), np.maximum(a, b).min(1)
        t, T, on = t0 + 1e-3, np.full(len(o), np.inf), np.nonzero(t1 > t0)[0]
        for _ in range(260):
            if not len(on):
                break
            p = o[on] + d[on] * t[on, None]
            g = s.at(s.G, p)
            wet = g < 0
            T[on[wet]] = t[on[wet]]
            t[on] += np.maximum(0.8 * (s.at(s.far, p) - s.step), 0.35 * s.step)
            on = on[~wet & (t[on] < np.minimum(t1[on], reach))]
        out = flat < np.where(t1 > t0, t0, np.inf)
        past = (flat > t1) | (t1 <= t0)
        return np.where(np.isfinite(T) & ~out, T, np.where(out | past, flat, np.inf))

    def thick(s, p, d, reach=5.0, n=44):
        """metres of water on the way from p along d"""
        q = (np.arange(n) + 0.5) / n
        q = q * q * reach
        w = 0
        for a, b in zip(q, np.gradient(q)):
            r = p + d * a
            w = w + b * np.where(s.inside(r), np.clip(0.5 - s.at(s.G, r) * 1.1, 0, 1), r[:, 2] < s.sea)
        return w


def sky(d):
    u = np.clip(d[:, 2:3], 0, 1)
    c = np.array([0.80, 0.90, 0.97]) * (1 - u) ** 3 + np.array([0.22, 0.47, 0.82]) * (1 - (1 - u) ** 3)
    s = np.clip((d * SUN).sum(1) / np.linalg.norm(SUN), 0, 1)[:, None]
    return c + 0.35 * s ** 24 + 6 * s ** 1500


def ripples(p, n):
    """small waves, only in the shading"""
    r, m = np.random.default_rng(4), np.zeros_like(n)
    for k in range(26):
        L = 0.22 * 1.17 ** k
        a = r.normal(0.6, 0.9)
        q = np.array([np.cos(a), np.sin(a), 0.35 * r.normal()])
        m += (0.018 * np.cos((p * q).sum(1) * 2 * np.pi / L + r.uniform(0, 6.28)))[:, None] * q
    m -= n * (m * n).sum(1, keepdims=True)
    return n + m


def draw(field, eye, look, lens=26.0, size=(1280, 720)):
    F = Field(field)
    W, H = size
    eye, look = np.array(eye, float), np.array(look, float)
    f = look - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    X, Y = np.meshgrid((np.arange(W) + 0.5) / W - 0.5, (0.5 - (np.arange(H) + 0.5) / H) * H / W)
    d = (f + X[..., None] * 36 / lens * r + Y[..., None] * 36 / lens * u).reshape(-1, 3)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o = np.tile(eye, (len(d), 1))
    sun = SUN / np.linalg.norm(SUN)
    t = F.hit(o, d)
    C = sky(d)
    w = np.nonzero(np.isfinite(t))[0]
    p, v = o[w] + d[w] * t[w, None], d[w]
    into = F.inside(p)
    n = np.tile([0.0, 0.0, 1.0], (len(p), 1))
    n[into] = F.normal(p[into])
    fade = np.exp(-t[w] / 25)[:, None]
    n = n * (1 - fade) + ripples(p, n) * fade
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    c = np.clip(-(v * n).sum(1), 0.02, 1)
    fres = (0.02 + 0.98 * (1 - c) ** 5)[:, None]
    m = v + 2 * c[:, None] * n
    again = np.zeros(len(p))  # does the mirrored ray meet water again? In the tube it nearly always does
    k = np.nonzero(into)[0]
    again[k] = np.isfinite(F.hit(p[k] + n[k] * 0.25, m[k], 25.0))
    again = np.maximum(again, np.clip(0.5 - m[:, 2] * 6, 0, 1))[:, None]
    mirror = BODY * 1.3 * again + sky(np.c_[m[:, :2], np.abs(m[:, 2])]) * (1 - again)
    eta = 1 / 1.33  # the ray inside the water
    q = eta * v + (eta * c - np.sqrt(1 - eta * eta * (1 - c * c)))[:, None] * n
    deep, lit = F.thick(p, q)[:, None], F.thick(p - n * 0.05, sun)[:, None]
    glow = np.exp(-lit * 0.75) * (0.25 + 0.75 * np.exp(-deep * 0.35))
    body = DEEP * (1 - np.exp(-deep * 0.6)) + BODY * (0.35 + 0.65 * np.exp(-lit * 0.35)) + THIN * 0.75 * glow
    body = body * (0.72 + 0.38 * n[:, 2:3] + 0.30 * n[:, 1:2] + 0.22 * n[:, :1])  # light falls in from above, from the open end and from the shore
    behind = np.exp(-deep * np.array([1.6, 0.55, 0.5])) * 0.8 * sky(np.c_[q[:, :2], np.abs(q[:, 2])])
    h = sun - v
    h /= np.linalg.norm(h, axis=1, keepdims=True)
    glint = (np.clip((h * n).sum(1), 0, 1) ** 700 * (lit[:, 0] < 0.4) * 5)[:, None]
    c = (body + behind) * (1 - fres) + mirror * fres + glint
    haze = 1 - np.exp(-np.maximum(t[w] - 30, 0) / 90)[:, None]
    C[w] = c * (1 - haze) + np.array([0.80, 0.90, 0.97]) * haze
    C = C * 1.05
    C = C * (1 + C / 6) / (1 + C * 0.55)
    return Image.fromarray((np.clip(C, 0, 1).reshape(H, W, 3) ** (1 / 2.2) * 255).astype(np.uint8))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("field")
    a.add_argument("out")
    a.add_argument("--eye", type=float, nargs=3, default=(6.0, 9.0, 6.4))
    a.add_argument("--look", type=float, nargs=3, default=(1.2, -3.0, 6.4))
    a.add_argument("--lens", type=float, default=26.0, help="mm, on a 36 mm wide sensor")
    a.add_argument("--size", type=int, nargs=2, default=(1280, 720))
    o = a.parse_args()
    draw(o.field, o.eye, o.look, o.lens, o.size).save(o.out, quality=88)


if __name__ == "__main__":
    main()
