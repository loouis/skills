"""Water left on the front of the lens after the camera comes up, laid over a finished picture. Needs numpy and Pillow, no Blender and no graphics chip.

    python3 lens_water.py IN.png OUT.png --age .10 [--focus 3.5] [--fstop 8] [--margin .12] [--seed 1]

age: seconds of real time since the lens came free. It goes through four stages, timed from one uncut real take:
    0 to .09 folds across the picture    .02 to .20 broad lobes that blur everything    0 to .24 a few ropes, the last one longest    .05 to .50 tall soft drops
Every pixel follows its light back: through a point of the lens opening, through the film of water on the glass (its slope bends the light), into the picture. That is why drops are upside-down views with soft edges and no outline, and why nothing looks laid on top.
Use it only when the WHOLE front glass is above the sea. While the sea still climbs the glass, the crossing has to be rendered in the scene (references/lens-water.md).
Render the picture wider than you need (--margin .12 = 12% on every side): thick water at the edge shows what lies outside the frame."""
import argparse
import numpy as np
from PIL import Image
from measure import blur

GLASS = .05          # metres from the lens to the front glass
SENSOR = 1.5         # width of the view for a 24 mm lens on a 36 mm sensor, at 1 m
light = lambda x: (lambda y: y / (1.12 - y))(np.asarray(x, np.float32) ** 2.2)   # undoes a film look roughly, so blurred highlights stay bright
paper = lambda x: (1.12 * x / (1 + x)) ** (1 / 2.2)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, seed):
    """Smooth noise, -1 to 1."""
    T = np.random.default_rng(seed).uniform(-1, 1, (64, 64))
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10)
    g = lambda a, b: T[(i + a) & 63, (j + b) & 63]
    return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v


# seconds since the lens came free, and the amount in metres
FOLDS = ((0, .0024), (.02, .0022), (.05, .0010), (.076, .0003), (.09, 0))
LOBES = ((0, .0004), (.02, .0012), (.05, .0032), (.09, .0028), (.12, .0016), (.16, .0006), (.20, .0002), (.23, 0))
SLIDE = ((0, .006), (.05, .034), (.12, .075), (.26, .12), (.67, .18))      # how far the film has run down the glass
SOFT = ((0, .03), (.035, .06), (.06, .07), (.09, .055), (.12, .040), (.15, .022), (.17, .010), (.20, .004), (.23, 0))      # fine texture of the film, as a blur
ROPES = ((-.010, .0068, .0034, .20, .043, .12), (.012, .0060, .0030, -.15, .086, .063), (.0225, .0066, .0042, .35, .072, .16), (-.016, .0088, .0050, -.42, -.094, .236))      # place, width, thickness, lean, drift in m/s, gone at
key = lambda table, x: float(np.interp(x, *zip(*table)))


def film(u, v, age, seed=1):
    """Thickness of the water on the glass in metres. u right, v up, metres from the middle of the glass (the view is about 75 by 42 mm)."""
    y, t = v + key(SLIDE, age), 0 * u
    folds, lobes = key(FOLDS, age), key(LOBES, age)
    if folds:
        w = noise(u * 30 + 5, y * 16, seed)
        t = t + folds * (.55 + .5 * noise(u * 30, y * 135 + 2.2 * w, seed + 1) + .30 * noise(u * 75 + 9, y * 230 + 2 * w, seed + 2))
    if lobes:   # turned and bent, so the noise's own square pattern never shows
        p, q = u * .82 + y * .57 + .006 * noise(u * 41 + 2, y * 41, seed + 3), y * .82 - u * .57 + .006 * noise(u * 41, y * 41 + 5, seed + 4)
        t = t + lobes * (.6 + .45 * noise(p * 34 + 3, q * 24, seed + 5) + .33 * noise(-q * 31 + 7, p * 27, seed + 6) + .24 * noise(p * 70 + q * 26, q * 52 - p * 19, seed + 7))
    for i, (x0, wide, high, lean, drift, gone) in enumerate(ROPES):
        high = high * ss(gone, gone - .04, age)
        if high > 0:
            x = u - x0 - drift * age - lean * v - .009 * noise(0 * u + 3 * i, y * 26, seed + 8) - .0025 * noise(0 * u + 5 * i, y * 80, seed + 9)
            t = t + high * np.exp(-(x / (wide * (1 + .45 * noise(0 * u + 7 * i, y * 45, seed + 10)))) ** 2)
    g = np.random.default_rng(seed + 20)
    for i in range(20):   # each drop forms at a moment of its own, runs down faster and faster, thins out. Its edge runs out to nothing: a drop with an edge shows a hard ring
        start, life, a, tall = .05 + .22 * g.random(), .10 + .14 * g.random(), .0009 + .0010 * g.random() ** 2, 2.6 + 1.6 * g.random()
        x0, y0 = g.uniform(-.036, .036), g.uniform(-.004, .026)
        d = age - start
        if 0 < d < life:
            e = (v - y0 + .10 * d + .6 * d * d) / (a * tall)
            x = u - x0 - .0005 * noise(0 * u + x0 * 900, y * 60, seed + 11)
            t = np.maximum(t, .46 * a * ss(0, .03, d) * ss(life, life - .06, d) * np.clip(1 - (x / (a * (1 - .45 * np.clip(e, -1, 1)))) ** 2 - e * e, 0, 1) ** 1.6)
    return np.maximum(t, 0)


def pick(a, x, y):
    """Value of a picture (h, w, c) between its pixels."""
    h, w = a.shape[:2]
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    i, j = y.astype(int), x.astype(int)
    f, g = (y - i)[..., None], (x - j)[..., None]
    return (a[i, j] * (1 - g) + a[i, j + 1] * g) * (1 - f) + (a[i + 1, j] * (1 - g) + a[i + 1, j + 1] * g) * f


def apply(picture, age, focus=3.5, fstop=8., margin=0., rays=24, seed=1):
    """picture: (h, w, 3) from 0 to 1. Returns the same, without its margin."""
    P = light(picture)
    H, W = P.shape[:2]
    m = int(round(W * margin / (1 + 2 * margin))), int(round(H * margin / (1 + 2 * margin)))
    w, h = W - 2 * m[0], H - 2 * m[1]
    X, Y = np.meshgrid(((np.arange(w) + .5) / w - .5) * SENSOR, (.5 - (np.arange(h) + .5) / h) * h / w * SENSOR)
    step = .00015
    U, V = np.meshgrid(np.arange(-.050, .0501, step), np.arange(-.034, .0341, step))
    t = film(U, V, age, seed)
    gv, gu = np.gradient(t, step)
    k = np.clip(np.hypot(gu, gv), 1e-6, None)
    s = np.clip(1.333 * np.sin(np.arctan(k)), 0, .985)
    bend = np.tan(np.arcsin(s) - np.arctan(k))   # a wedge of water turns the light towards its thick side
    G = np.stack([gu / k * bend, gv / k * bend, np.where(s >= .985, .35, 1) * np.where(t > 2e-5, .96, 1), np.clip(t / 6e-5, 0, 1)], -1)
    fine = key(SOFT, age) * .55 / SENSOR * w
    Q = np.stack([blur(P[..., i], fine) for i in range(3)], -1) if fine > .8 else P
    radius, out = .024 / fstop / 2, 0
    for i in range(rays):
        r, a = radius * np.sqrt((i + .5) / rays), 2.39996 * i
        ox, oy = r * np.cos(a), r * np.sin(a)
        g = pick(G, (ox + (X - ox / focus) * GLASS - U[0, 0]) / step, (oy + (Y - oy / focus) * GLASS - V[0, 0]) / step)
        x, y = X + g[..., 0], Y + g[..., 1]
        at = (x / SENSOR + .5) * w - .5 + m[0], (.5 - y / SENSOR * w / h) * h - .5 + m[1]
        out = out + (pick(P, *at) * (1 - g[..., 3:]) + pick(Q, *at) * g[..., 3:]) * g[..., 2:3]
    return np.clip(paper(out / rays), 0, 1)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('picture'); p.add_argument('out'); p.add_argument('--age', type=float, required=True)
    p.add_argument('--focus', type=float, default=3.5); p.add_argument('--fstop', type=float, default=8.); p.add_argument('--margin', type=float, default=0.); p.add_argument('--seed', type=int, default=1)
    a = p.parse_args()
    im = np.asarray(Image.open(a.picture).convert('RGB'), np.float32) / 255
    Image.fromarray((apply(im, a.age, a.focus, a.fstop, a.margin, seed=a.seed) * 255 + .5).astype(np.uint8)).save(a.out)
    print('saved', a.out)
