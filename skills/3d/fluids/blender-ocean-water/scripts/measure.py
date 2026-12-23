"""Measure water in finished pictures. Needs numpy and Pillow, not Blender.

    python3 measure.py colour PICTURE [--patch wall=.62,.35,.98,.88 ...] [--target TARGETS.json] [--side tropical]
    python3 measure.py motion FRAME_A FRAME_B [--box .1,.1,.9,.9] [--reach 60]

colour  Each patch is left,top,right,bottom from 0 to 1. Prints, on the 0 to 255 screen scale: the middle colour, the darkest tenth, the brightest tenth, the saturation, and `fine`: the strongest small light and dark (the picture minus its own blur of 1/150 of the width). With --target it also prints how far off each patch is.
motion  Looks for small pieces of A in B. `found again` is the share of pieces that turn up with a likeness of .7 or more. Water that carries its pattern keeps most of them; a pattern that is new in every frame keeps hardly any. Use neighbouring frames at film speed: when water moves far between frames, a low number says nothing.
Compare only numbers made with the same patches, sizes and frame distance. A number never replaces looking at the picture."""
import argparse, json, sys
import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert('RGB'), np.float32)


def cut(im, box):
    h, w = im.shape[:2]
    a, b, c, d = box
    q = im[int(b * h):max(int(d * h), int(b * h) + 1), int(a * w):max(int(c * w), int(a * w) + 1)]
    if not q.size:
        raise SystemExit('empty patch %s' % (box,))
    return q


def blur(g, r):
    """Box blur, three times: close to a soft round one."""
    n = 2 * max(1, int(round(r))) + 1
    k = np.ones(n) / n
    for _ in range(3):
        for ax in (0, 1):
            pad = [(n // 2, n // 2) if i == ax else (0, 0) for i in (0, 1)]
            g = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), ax, np.pad(g, pad, 'edge'))
    return g


def patch(im, box):
    q = cut(im, box)
    grey = q @ np.array([.2126, .7152, .0722], np.float32)
    lo, hi = np.percentile(grey, [10, 90])
    mid = np.median(q.reshape(-1, 3), 0)
    fine = np.abs(grey - blur(grey, im.shape[1] / 300)) if min(grey.shape) > 8 else np.zeros((1, 1))
    s = 16
    tiles = [fine[i:i + s, j:j + s].mean() for i in range(0, max(1, fine.shape[0] - s + 1), s) for j in range(0, max(1, fine.shape[1] - s + 1), s)]
    return dict(middle=[round(float(v)) for v in mid], dark=[round(float(v)) for v in q[grey <= lo].mean(0)], light=[round(float(v)) for v in q[grey >= hi].mean(0)],
                saturation=round(float(1 - mid.min() / max(mid.max(), 1)), 2), fine=round(float(np.mean(sorted(tiles)[-4:])), 1))


def motion(a, b, box=(0, 0, 1, 1), size=40, reach=60, need=.7):
    g = lambda im: cut(im, box) @ np.array([.2126, .7152, .0722], np.float32)
    a, b = g(a), g(b)
    a, b = a - blur(a, 12), b - blur(b, 12)
    like, shift = [], []
    for y in range(reach, a.shape[0] - size - reach + 1, size):
        for x in range(reach, a.shape[1] - size - reach + 1, size):
            p = a[y:y + size, x:x + size]
            if p.std() < 1.5:   # nothing to follow
                continue
            w = b[y - reach:y + size + reach, x - reach:x + size + reach]
            p = p - p.mean()
            f = np.fft.irfft2(np.fft.rfft2(w) * np.conj(np.fft.rfft2(p, w.shape)), w.shape)[:2 * reach + 1, :2 * reach + 1]
            ii = lambda q: np.pad(q.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            area = lambda s: (s[size:, size:] - s[:-size, size:] - s[size:, :-size] + s[:-size, :-size])[:2 * reach + 1, :2 * reach + 1]
            n = size * size
            var = np.maximum(area(ii(w.astype(float) ** 2)) - area(ii(w.astype(float))) ** 2 / n, 1e-3)
            c = f / np.sqrt(var * (p.astype(float) ** 2).sum())
            i = np.unravel_index(c.argmax(), c.shape)
            like.append(c[i]); shift.append((i[1] - reach, i[0] - reach))
    if not like:
        return dict(pieces=0)
    like, shift = np.array(like), np.array(shift)
    ok = like >= need
    return dict(pieces=len(like), found_again=round(float(ok.mean()), 2), likeness=round(float(np.median(like)), 2), moved=[round(float(v), 1) for v in np.median(shift[ok], 0)] if ok.any() else None)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='job', required=True)
    c = s.add_parser('colour'); c.add_argument('picture'); c.add_argument('--patch', action='append', default=[]); c.add_argument('--target'); c.add_argument('--side', default='tropical')
    m = s.add_parser('motion'); m.add_argument('a'); m.add_argument('b'); m.add_argument('--box', default='0,0,1,1'); m.add_argument('--reach', type=int, default=60)
    a = p.parse_args()
    if a.job == 'motion':
        print(json.dumps(motion(load(a.a), load(a.b), [float(v) for v in a.box.split(',')], reach=a.reach)))
        return
    im, want = load(a.picture), json.load(open(a.target))[a.side] if a.target else {}
    for q in a.patch or ['whole=0,0,1,1']:
        name, box = q.split('=')
        r = patch(im, [float(v) for v in box.split(',')])
        if name in want:
            r['target'], r['off'] = want[name], [int(x - y) for x, y in zip(r['middle'], want[name])]
        print(name, json.dumps(r))


if __name__ == '__main__':
    main()
