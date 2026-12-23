"""Things the water carries. Plain Python with numpy; no Blender needed.

    Swell(trains).at(labels, t)        a sea made of moving bits of water: every point keeps its label, so patterns drawn from the label ride with the water
    water_speed(points, tris, rest, drift)   the speed of the water over ANY moving surface that carries a `rest` attribute, without simulating it
    clear_lens(...), clear_cloud(...)  thin out spray close to the lens
"""
import numpy as np


class Swell:
    """Several trains of waves (a Gerstner sea). Each train: (length m, heading degrees, steepness, phase). Keep the steepnesses together under 1 or the crests loop.
    It does not break. For a barrel use the sibling skill blender-barrel-wave."""
    def __init__(self, trains, g=9.81, peak=None):
        self.k, self.d, self.a, self.w, self.p = [], [], [], [], []
        for length, heading, steep, phase in trains:
            k = 2 * np.pi / length
            h = np.radians(heading)
            self.k.append(k); self.d.append((np.cos(h), np.sin(h))); self.a.append(steep / k); self.w.append(np.sqrt(g * k)); self.p.append(phase)
        self.peak = peak   # (place along the crest, width): the first train is highest there

    def at(self, labels, t, fade=None):
        """labels (n, 2): where each bit of water rests. Returns places (n, 3). fade (n,): 0 takes the short trains away, far from the camera, where the mesh is too coarse for them."""
        x, y = labels[:, 0], labels[:, 1]
        out = np.stack([x, y, 0 * x], 1).astype(float)
        for i, (k, d, a, w, p) in enumerate(zip(self.k, self.d, self.a, self.w, self.p)):
            q = k * (d[0] * x + d[1] * y) - w * t + p
            m = 1. if fade is None or i == 0 else fade
            if i == 0 and self.peak:
                m = .45 + .55 * np.exp(-((y - self.peak[0]) / self.peak[1]) ** 2)
            out[:, 0] -= a * m * d[0] * np.sin(q)
            out[:, 1] -= a * m * d[1] * np.sin(q)
            out[:, 2] += a * m * np.cos(q)
        return out

    def speed(self, labels, t, dt=1e-4, **kw):
        return (self.at(labels, t + dt, **kw) - self.at(labels, t - dt, **kw)) / (2 * dt)


def water_speed(points, tris, rest, drift, cap=18., passes=6):
    """Metres a second for every point of a surface, in the frame the points are given in.

    points (n, 3), tris (m, 3), rest (n, 3): the resting place each point carries. drift (3,): how fast `rest` grows at a place that rides with the wave, for a wave running at c along x (c, 0, 0).
    A drop keeps its `rest`. So it moves over the surface by the r' for which J r' = -drift, where J is how `rest` changes along the surface. Solved for each triangle, averaged to the points, evened out, and capped (folds give nonsense)."""
    p, r, t = np.asarray(points, float), np.asarray(rest, float), np.asarray(tris)
    e1, e2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
    r1, r2 = r[t[:, 1]] - r[t[:, 0]], r[t[:, 2]] - r[t[:, 0]]
    g = -np.asarray(drift, float)
    dot = lambda a, b: (a * b).sum(1)
    a, b, c = dot(r1, r1), dot(r1, r2), dot(r2, r2)
    w = 1e-3 * (a + c) + 1e-12
    a, c = a + w, c + w
    u, v = dot(r1, g), dot(r2, g)   # not @: on a Mac numpy prints false warnings for it
    det = a * c - b * b
    f = ((u * c - v * b) / det)[:, None] * e1 + ((v * a - u * b) / det)[:, None] * e2
    f *= np.minimum(1, cap / np.maximum(np.linalg.norm(f, axis=1), 1e-9))[:, None]
    area = np.linalg.norm(np.cross(e1, e2), axis=1)
    n = len(p)
    k = np.maximum(sum(np.bincount(t[:, j], area, n) for j in range(3)), 1e-12)
    spread = lambda f: np.stack([sum(np.bincount(t[:, j], area * f[:, i], n) for j in range(3)) for i in range(3)], 1) / k[:, None]
    out = spread(f)
    for _ in range(passes):
        out = spread(out[t].mean(1))
    return out


def clear_lens(places, radii, lens, focal=35., width=1280, sensor=36., near=.25, reach=9., most=2.3):
    """Drops close to the lens. No drop is drawn with a radius over about `most` points of a picture 640 wide; closer than `near` metres there are none.
    A 1 cm drop half a metre away is drawn as a perfect glass ball; a real lens turns it into a faint blur. It depends on distance alone, so nothing pops from frame to frame. Returns places, radii, kept."""
    s = np.linalg.norm(np.asarray(places) - np.asarray(lens), axis=1)
    limit = most * sensor / (640 * focal) * np.maximum(s, .02)
    r = np.where(s < reach, radii / np.sqrt(1 + (radii / limit) ** 2), radii)
    keep = s > near
    return np.asarray(places)[keep], r[keep], keep


def clear_cloud(density, origin, cell, lens, none=.8, all_=2.4):
    """A copy of a density grid that is empty within `none` metres of the lens and untouched beyond `all_`. A thick cloud right at the lens is a flat grey wall."""
    ax = [np.asarray(origin)[i] + cell * np.arange(density.shape[i]) - lens[i] for i in range(3)]
    s = np.sqrt(ax[0][:, None, None] ** 2 + ax[1][None, :, None] ** 2 + ax[2][None, None] ** 2)
    u = np.clip((s - none) / (all_ - none), 0, 1)
    return (density * u * u * (3 - 2 * u)).astype(density.dtype)
