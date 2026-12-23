"""Tests of everything that needs no Blender: python3 test_numbers.py   (about 10 seconds; numpy and Pillow)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bubble_trail as B, carried as C, lens_water as L, measure as M

done = []


def check(name, ok, note=''):
    done.append(bool(ok))
    print('ok  ' if ok else 'FAIL', name, note)


# water speed from `rest` alone, against the true speed of the water
sea = C.Swell([(12., 0., .55, 0.)])
a, b = np.meshgrid(np.arange(0, 24.01, .1), np.arange(0, 3.01, .1), indexing='ij')
lab = np.stack([a.ravel(), b.ravel()], 1)
nx, ny = a.shape
i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)).ravel()
tri = np.concatenate([np.stack([i, i + ny, i + ny + 1], 1), np.stack([i, i + ny + 1, i + 1], 1)])
c = sea.w[0] / sea.k[0]
rest = np.c_[lab, 0 * lab[:, 0]]
got = C.water_speed(sea.at(lab, 0.), tri, rest, (c, 0, 0), passes=1)
true = sea.speed(lab, 0.) - [c, 0, 0]
mid = (lab[:, 0] > 2) & (lab[:, 0] < 22) & (lab[:, 1] > .5) & (lab[:, 1] < 2.5)
err = np.linalg.norm(got - true, axis=1)[mid]
check('water speed from the carried place', np.median(err) < .02 * c and err.max() < .08 * c, 'wave %.2f m/s, middle error %.3f, worst %.3f' % (c, np.median(err), err.max()))

# the same bubble in every frame
ages = np.linspace(0, .5, 60)
line = lambda t: B.Line(ages, np.c_[9. * ages, 0 * ages, .4 * ages ** 2], np.tile([0, 0, 1.], (60, 1)))
fins = [(-.09, .10, .09, .14), (.09, .10, .09, .14)]
few = dict(amount=.01)
t = 4.
p, r, n = B.trail(line(t), t, fins, **few)
q, s, m = B.trail(line(t), t + 1 / 80, fins, **few)
_, x, y = np.intersect1d(n, m, return_indices=True)
step = np.linalg.norm(q[y] - p[x], axis=1)
check('no number twice', len(np.unique(n)) == len(n))
check('bubbles last', len(x) / len(n) > .85, '%.0f%% of %d are there again one frame later' % (100 * len(x) / len(n), len(n)))
check('bubbles ride with the water', abs(np.median(step) - 9 / 80) < .02 and np.percentile(step, 99) < .20, 'middle step %.3f m for %.3f m of water' % (np.median(step), 9 / 80))
check('bubbles stay under water', (p[:, 2] < np.interp(p[:, 0], 9 * ages, .4 * ages ** 2)).all())
near = p[(p[:, 0] > 0) & (p[:, 0] < .15)]
check('as wide as the tail at the tail', .10 < np.percentile(np.abs(near[:, 1]), 95) < .24, '%.2f m' % np.percentile(np.abs(near[:, 1]), 95))
many = B.trail(line(t), t, fins, amount=.4)
P, N = many[0], many[2]
skin = P[P[:, 2] > -.03]
cols = [skin[(np.abs(skin[:, 1] - y) < .015) & (skin[:, 0] > -.002), 0].min() for y in np.arange(-.13, .14, .03)]
check('begins on the tail edge, no gap', max(cols) < .02, 'first bubble %.0f mm behind it at the worst place' % (1000 * max(cols)))
count = np.histogram(skin[:, 0], [0, .01, .02, .04, .08, .16, .32])[0] / np.array([1, 1, 2, 4, 8, 16])
check('no upright edge', count[0] > .3 * count[4] and count[0] < 1.2 * count[4], 'bubbles for each cm: ' + ' '.join('%.0f' % v for v in count))
for name, deep, ahead in (('tip', .10, .09), ('half way up', .055, .1125)):
    q = P[(np.abs(P[:, 2] + deep) < .008) & (np.abs(np.abs(P[:, 1]) - .09) < .02), 0]
    check('begins at the trailing edge of the fin, ' + name, -ahead - .012 < q.min() < -ahead + .02, '%.0f mm ahead of the tail, the fin is at %.0f' % (-1000 * q.min(), 1000 * ahead))
h = B.folds(line(t), t, np.linspace(-.5, .5, 500), np.full(500, .1), fins)
check('folds are thin and mostly down', -.03 < h.min() < -.004 and abs(h[0]) < 1e-6 and h.max() < .015, '%.1f to %.1f mm' % (1000 * h.min(), 1000 * h.max()))

# clear air round the lens
P = np.array([[0, .1, 0], [0, .5, 0], [0, 5., 0], [0, 20., 0]], float)
q, s, k = C.clear_lens(P, np.full(4, .01), (0, 0, 0), focal=27.)
check('drops at the lens shrink, far ones do not', len(q) == 3 and s[0] < .004 and .009 < s[1] < .01 and s[2] == .01, str(s.round(4)))
d = C.clear_cloud(np.ones((60, 5, 5), np.float32), (0, 0, 0), .1, (0, .2, .2))
check('cloud is clear at the lens', d[0, 2, 2] == 0 and d[-1, 2, 2] == 1)

# measuring
g = np.random.default_rng(1).normal(size=(260, 420))
g = M.blur(g, 1.5)
im = np.repeat((128 + 40 * g / g.std())[..., None], 3, 2).astype(np.float32)
A, B2 = im[20:240, 20:400], im[17:237, 13:393]
r = M.motion(A, B2, size=40, reach=20)
check('finds a pattern that moved', r['found_again'] > .95 and np.allclose(r['moved'], (7, 3), atol=.6), str(r))
z = np.random.default_rng(2).normal(size=(220, 380)); z = M.blur(z, 1.5)
r = M.motion(A, np.repeat((128 + 40 * z / z.std())[..., None], 3, 2).astype(np.float32), size=40, reach=20)
check('does not find a new one', r['found_again'] < .1, str(r))
r = M.patch(np.full((60, 60, 3), (43, 144, 161), np.float32), (0, 0, 1, 1))
check('reads a colour', r['middle'] == [43, 144, 161] and r['fine'] == 0, str(r))

# water on the lens
yy, xx = np.mgrid[0:90, 0:160]
pic = np.stack([.25 + .5 * ((xx // 10 + yy // 10) % 2)] * 3, -1).astype(np.float32)
like = lambda a: float(np.corrcoef(a[..., 0].ravel(), pic[..., 0].ravel())[0, 1])
v = {age: like(L.apply(pic, age, rays=12)) for age in (.02, .08, .16, .30, .70)}
check('the lens clears', v[.70] > .95 and v[.08] < .5 and v[.30] > v[.16], 'likeness to the clear picture ' + str({k: round(q, 2) for k, q in v.items()}))

print('%d of %d passed' % (sum(done), len(done)))
sys.exit(0 if all(done) else 1)
