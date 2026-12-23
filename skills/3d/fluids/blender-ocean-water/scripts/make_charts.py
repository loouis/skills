"""Draws the seven charts in assets/charts from our own numbers: python3 make_charts.py [--out FOLDER]
Needs numpy and Pillow. Nothing is typed in twice: ripple sizes come from ocean_water.py, colours from the looks, the trail from bubble_trail.py, the lens from lens_water.py, the rest from assets/charts/numbers.json."""
import argparse, ast, json, os, sys
from html import escape
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bubble_trail as B, lens_water as L

INK, DIM, GRID, PAPER = '#20323c', '#586f7c', '#dfe6ea', '#fbfcfc'
BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'
LIGHT = (('Red', '#e34948'), ('Green', '#008300'), ('Blue', '#2a78d6'))
N = json.load(open(os.path.join(HERE, '..', 'assets', 'charts', 'numbers.json')))
LOOK = {k: json.load(open(os.path.join(HERE, '..', 'assets', 'looks', k + '.json'))) for k in ('tropical', 'deep')}
CODE = {t.targets[0].id: t.value for t in ast.parse(open(os.path.join(HERE, 'ocean_water.py')).read()).body if isinstance(t, ast.Assign) and isinstance(t.targets[0], ast.Name)}


class Page:
    def __init__(self, w, h, title, note):
        self.w, self.h, self.title, self.out = w, h, title, []
        self.text(32, 40, title, 20, INK, weight=600)
        self.text(32, 63, note, 13, DIM)

    def add(self, s): self.out.append(s)
    def line(self, a, b, c, d, col=GRID, w=1, dash='', cap='butt'): self.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s"%s stroke-linecap="%s"/>' % (a, b, c, d, col, w, ' stroke-dasharray="%s"' % dash if dash else '', cap))
    def rect(self, x, y, w, h, col, r=0, extra=''): self.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" fill="%s" %s/>' % (x, y, w, h, r, col, extra))
    def dot(self, x, y, r, col, extra=''): self.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" %s/>' % (x, y, r, col, extra))
    def path(self, pts, col, w=2, fill='none', extra=''): self.add('<path d="M%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % ('L'.join('%.1f %.1f' % p for p in pts), fill, col, w, extra))
    def text(self, x, y, s, size=13, col=INK, anchor='start', weight=400, halo=False):
        self.add('<text x="%.1f" y="%.1f" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s"%s>%s</text>' % (x, y, size, col, anchor, weight, ' stroke="%s" stroke-width="4" paint-order="stroke" stroke-linejoin="round"' % PAPER if halo else '', escape(s)))

    def save(self, path):
        head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">' % (self.w, self.h, self.w, self.h, escape(self.title, True))
        open(path, 'w').write(head + '\n<rect width="100%%" height="100%%" fill="%s"/>\n' % PAPER + '\n'.join(self.out) + '\n</svg>\n')


def colour():
    p = Page(960, 470, 'The wave had the right hue but half the light, and no red', 'Middle colour of three patches, screen values 0 to 255. Target: a light tropical clip. Before and now: our own frames.')
    x0, x1 = 590, 920
    X = lambda v: x0 + (x1 - x0) * v / 255
    for i, k in enumerate(('Target', 'Before', 'Now')):
        p.text(190 + i * 112 + 48, 104, k, 13, DIM, 'middle')
    for v in (0, 50, 100, 150, 200, 250):
        p.line(X(v), 116, X(v), 412)
        p.text(X(v), 432, str(v), 12, DIM, 'middle')
    for j, r in enumerate(N['colour']['rows']):
        y = 120 + j * 102
        p.text(32, y + 45, r['place'], 14)
        for i, k in enumerate(('target', 'before', 'now')):
            p.rect(190 + i * 112, y, 96, 60, 'rgb(%d,%d,%d)' % tuple(r[k]), 4)
            p.text(190 + i * 112 + 48, y + 77, ' '.join(map(str, r[k])), 12, DIM, 'middle')
        for c in range(3):
            q = y + 10 + c * 24
            p.text(x0 - 12, q + 4, LIGHT[c][0], 12, DIM, 'end')
            p.line(X(r['before'][c]), q, X(r['now'][c]), q, '#b9c7ce', 2)
            p.dot(X(r['before'][c]), q, 4.5, '#8fa1ab', 'stroke="%s" stroke-width="2"' % PAPER)
            p.dot(X(r['now'][c]), q, 5.5, BLUE, 'stroke="%s" stroke-width="2"' % PAPER)
            p.line(X(r['target'][c]), q - 9, X(r['target'][c]), q + 9, INK, 2.5)
    p.dot(596, 454, 4.5, '#8fa1ab'); p.text(607, 458, 'Before', 12, DIM)
    p.dot(676, 454, 5.5, BLUE); p.text(687, 458, 'Now', 12, DIM)
    p.line(744, 446, 744, 462, INK, 2.5); p.text(753, 458, 'Target', 12, DIM)
    p.text(32, 458, 'The flat sea is now lighter than the target. That was left as it is.', 12, DIM)
    return p


def light_loss():
    p = Page(960, 420, 'Water eats red first, and that is what gives it its colour', 'Light left after a straight path through clear water. Haze is not counted.')
    w = N['pure_water']
    panels = (('Look “tropical”', LOOK['tropical']['below']['absorb'], 'our setting'), ('Look “deep”', LOOK['deep']['below']['absorb'], 'our setting'), ('Pure water', (w['650'], w['550'], w['450']), 'published, at 650, 550 and 450 nm'))
    for i, (name, absorb, note) in enumerate(panels):
        x0, x1, y0, y1 = 70 + i * 300, 70 + i * 300 + 218, 142, 362
        X, Y = lambda d: x0 + (x1 - x0) * d / 20, lambda v: y1 - (y1 - y0) * v
        p.text(x0, 104, name, 14, weight=600); p.text(x0, 122, note, 12, DIM)
        for v in (0, .25, .5, .75, 1):
            p.line(x0, Y(v), x1, Y(v))
            if i == 0: p.text(x0 - 9, Y(v) + 4, '%d%%' % (100 * v), 12, DIM, 'end')
        for d in (0, 5, 10, 15, 20):
            p.text(X(d), y1 + 19, str(d) + (' m' if d == 20 else ''), 12, DIM, 'middle')
        ends = [np.exp(-a * 20) for a in absorb]
        lab = [Y(e) + 4 for e in ends]
        order = np.argsort(lab)
        for a, b in zip(order[:-1], order[1:]):   # keep the names apart
            lab[b] = max(lab[b], lab[a] + 15)
        over = max(0, max(lab) - (y1 + 4))
        if over:
            lab[order[-1]] -= over
            for a, b in zip(order[::-1][1:], order[::-1][:-1]):
                lab[a] = min(lab[a], lab[b] - 15)
        for (c, col), a, e, l in zip(LIGHT, absorb, ends, lab):
            p.path([(X(d), Y(np.exp(-a * d))) for d in np.linspace(0, 20, 60)], col)
            p.text(x1 + 7, l, c, 12, INK)
    p.text(32, 405, 'Tropical red dies slower than in real water and blue faster: a choice for the look, not a measurement of a sea.', 12, DIM)
    return p


def ripples():
    p = Page(960, 432, 'The surface is several sizes of ripple at once, and none is strong alone', 'One dot for each layer of ripples. The number is the height given to the shader, in millimetres.')
    x0, x1 = 230, 900
    X = lambda cm: x0 + (x1 - x0) * np.log10(cm / .6) / np.log10(60 / .6)
    k = LOOK['tropical']['below']['ripples']
    rows = (('Open sea', 'lies along the crest', CODE['FLAT'], 1, BLUE), ('Long folds on the wall', 'drawn out up the wave', CODE['FOLDS'], 1, AQUA), ('Ripples on the wall', 'strong only in places', CODE['WALL'], 1, AQUA), ('Seen from below', 'half as high', CODE['BELOW'], k, ORANGE))
    for cm in (1, 2, 5, 10, 20, 50):
        p.line(X(cm), 96, X(cm), 372); p.text(X(cm), 392, '%d cm' % cm, 12, DIM, 'middle')
    for i, (name, note, layers, f, col) in enumerate(rows):
        y = 128 + i * 70
        p.text(32, y, name, 14); p.text(32, y + 17, note, 12, DIM)
        p.line(x0, y + 2, x1, y + 2, '#c9d4da')
        for scale, high, _ in ast.literal_eval(layers):
            p.dot(X(100 / scale), y + 2, 7, col, 'stroke="%s" stroke-width="2"' % PAPER)
            p.text(X(100 / scale), y - 13, '%.1f' % (1000 * high * f) if high * f < .01 else '%d' % round(1000 * high * f), 12, INK, 'middle', halo=True)
    p.text((x0 + x1) / 2, 416, 'Size of the ripples, small to large', 12, DIM, 'middle')
    return p


def window():
    n = 1.333
    crit = np.degrees(np.arcsin(1 / n))
    p = Page(960, 470, 'From below there is a round window to the sky, and a mirror all round it', 'Clear, flat water. Computed from the bending of light in water (1.333).')
    s, cx, cy = 176, 250, 298   # the skin of the water, the lens
    half = np.tan(np.radians(crit)) * (cy - s)
    p.rect(32, s, 436, 400 - s, '#dcebf0')
    p.add('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="#bcdcfa"/>' % (cx, cy, cx - half, s, cx + half, s))
    p.line(32, s, cx - half, s, ORANGE, 4); p.line(cx + half, s, 468, s, ORANGE, 4); p.line(cx - half, s, cx + half, s, BLUE, 4)
    for a in (-crit, crit):
        p.line(cx, cy, cx + np.tan(np.radians(a)) * (cy - s), s, INK, 1.2, '4 4')
    for a in (-40, -22, 0, 22, 40):   # sky light bends into the cone
        out = np.degrees(np.arcsin(n * np.sin(np.radians(a))))
        x = cx + np.tan(np.radians(a)) * (cy - s)
        r = 62 / max(np.cos(np.radians(out)), .62)
        p.path([(x + np.sin(np.radians(out)) * r, s - np.cos(np.radians(out)) * r), (x, s), (cx, cy)], BLUE, 1.4)
    b = cx + 180   # a mirrored ray from the deep
    p.path([(cx, cy), (b, s), (b + 38, s + (cy - s) * 38 / 180)], ORANGE, 1.6)
    p.dot(cx, cy, 7, INK, 'stroke="%s" stroke-width="2"' % PAPER)
    p.text(cx, cy + 25, 'Lens', 13, INK, 'middle')
    p.text(cx + 1, cy - 34, '%d°' % round(2 * crit), 15, INK, 'middle', 600, halo=True)
    p.text(cx, s - 74, 'The whole sky, squeezed into the window', 12, DIM, 'middle')
    p.text(40, s + 24, 'Mirror', 12, INK); p.text(cx, s + 24, 'Window', 12, INK, 'middle', halo=True)
    p.text(460, s + 100, 'Mirror: you see the deep', 12, INK, 'end')
    x0, x1, y0, y1 = 560, 910, 130, 400
    X, Y = lambda a: x0 + (x1 - x0) * a / 90, lambda v: y1 - (y1 - y0) * v
    p.text(x0 - 40, 104, 'Share of the light that is mirrored', 13, INK, weight=600)
    for v in (0, .25, .5, .75, 1):
        p.line(x0, Y(v), x1, Y(v)); p.text(x0 - 9, Y(v) + 4, '%d%%' % (100 * v), 12, DIM, 'end')
    for a in (0, 30, 60, 90):
        p.text(X(a), y1 + 19, '%d°' % a, 12, DIM, 'middle')
    p.text((x0 + x1) / 2, y1 + 40, 'Viewing angle, 0° = straight up', 12, DIM, 'middle')

    def mirrored(a):
        i = np.radians(a); q = n * np.sin(i)
        if q >= 1: return 1.
        t = np.arcsin(q)
        if a < 1e-6: return ((n - 1) / (n + 1)) ** 2
        return .5 * ((np.sin(i - t) / np.sin(i + t)) ** 2 + (np.tan(i - t) / np.tan(i + t)) ** 2)
    a = np.concatenate([np.linspace(0, crit, 200), [90]])
    p.line(X(crit), y0, X(crit), y1, INK, 1.2, '4 4')
    p.path([(X(v), Y(mirrored(v))) for v in a], ORANGE, 2.2)
    p.text(X(crit) - 8, Y(.5), '%.1f°' % crit, 13, INK, 'end', 600)
    p.text(X(20), Y(.02) - 9, '2% straight up', 12, INK, 'middle')
    p.text(X(69), Y(1) + 20, 'all of it', 12, INK, 'middle')
    return p


def bubble_trail():
    life, speed = B.SET['life'], 7.
    ages = np.linspace(0, life, 80)
    line = B.Line(ages, np.c_[speed * ages, 0 * ages, 0 * ages], np.tile([0, 0, 1.], (80, 1)))
    fins = [(-.09, .13, .02, .05), (.09, .13, .02, .05)]
    P, R, _ = B.trail(line, 5., fins, amount=.006)
    keep = np.random.default_rng(1).random(len(P)) < min(1, 5200 / len(P))
    P = P[keep]
    p = Page(960, 560, 'Parts of the trail behind a board', 'Drawn by bubble_trail.py: %d of its bubbles, %.1f seconds of film long. Sideways and depth are stretched.' % (len(P), life))
    X, k = lambda x: 150 + x * 218, 160
    top, side = 210, 390
    p.rect(32, 96, 896, 226, '#17586b', 6); p.rect(32, 352, 896, 160, '#17586b', 6)
    p.text(44, 116, 'From straight below', 12, '#d5e7ec'); p.text(44, 372, 'From the side', 12, '#d5e7ec')
    for q, y in ((-P[:, 1] * k + top, 'a'), (-P[:, 2] * 420 + side, 'b')):
        lo, hi = (100, 318) if y == 'a' else (356, 508)
        p.add('<path d="%s" stroke="#f4fafb" stroke-opacity=".62" stroke-width="1.5" stroke-linecap="round" fill="none"/>' % ''.join('M%.0f %.1fh0' % (X(a), b) for a, b in zip(P[:, 0], q) if lo < b < hi and X(a) < 926))
    w = B.SET['tail'] * k
    p.add('<path d="M150 %.1fL60 %.1fQ48 %.1f 60 %.1fL150 %.1fZ" fill="#e8d9b5"/>' % (top - w, top - w * 1.25, top, top + w * 1.25, top + w))
    p.rect(50, side - 9, 100, 7, '#e8d9b5', 3)
    for at, deep, tip, root in fins:
        p.line(112, top - at * k, X(-tip), top - at * k, '#8f7c4d', 4, cap='round')
    p.add('<path d="M106 %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="#8f7c4d"/>' % (side - 2, X(-root), side - 2, X(-tip), side + deep * 420, X(-tip) - 10, side + (deep + .01) * 420))

    def call(x, y, tx, ty, s, anchor='start'):
        p.line(x, y, tx, ty, '#ffffff', 1.2)
        p.dot(x, y, 2.6, '#ffffff')
        p.add('<text x="%.1f" y="%.1f" font-size="12.5" fill="#ffffff" text-anchor="%s" stroke="#17586b" stroke-width="4" paint-order="stroke" stroke-linejoin="round">%s</text>' % (tx + (5 if anchor == 'start' else -5), ty + 4, anchor, escape(s)))
    call(X(.75), top - .19 * k * 1.25, 380, 118, '1 · Pale edge')
    call(X(.62), top + .19 * k * 1.2, 330, 304, '1 · Pale edge')
    call(X(1.55), top + .5 * .19 * k * 1.4, 560, 304, '2 · Darker stripe, with fine strands beside it')
    call(X(2.55), top - .02 * k, 690, 118, '3 · Wider, softer and thinner with age')
    call(X(.42), side + .125 * 420, 330, 498, '4 · Bright bundle at each fin tip')
    call(X(.36), side + .055 * 420, 420, 372, '5 · Gap between the bundle and the skin')
    p.text(32, 540, 'Part 6 is not a bubble: thin folds and a shallow furrow in the skin of the water, from folds(). From below they are the dark wavy threads.', 12, DIM)
    return p


def lens():
    p = Page(960, 580, 'Water on the lens: a fast way in, a longer way out', 'Seconds of real time. 0 is the moment the lens goes under, or comes free.')

    def block(rows, y, name, lo, hi, ticks, col):
        x0, x1 = 330, 900
        X = lambda t: x0 + (x1 - x0) * (t - lo) / (hi - lo)
        p.text(32, y, name, 14, weight=600)
        b = y + 14 + 34 * len(rows)
        for t in ticks:
            p.line(X(t), y + 12, X(t), b, '#9fb0b9' if t == 0 else GRID); p.text(X(t), b + 18, ('%.2g' % t).replace('-', '−') + ' s', 12, DIM, 'middle')
        for i, (what, a, c, peak) in enumerate(rows):
            q = y + 22 + 34 * i
            p.text(32, q + 14, what, 13)
            p.rect(X(a), q + 2, max(X(c) - X(a), 4), 16, col, 4)
            if peak is not None:
                p.line(X(peak), q - 1, X(peak), q + 21, INK, 2.5)
        return b
    b = block([(r['what'], r['from'], r['to'], None) for r in N['going_in']['rows']], 104, 'Going in, read off real takes', -.3, .9, (-.25, 0, .25, .5, .75), BLUE)
    span = lambda t: (t[0][0], t[-1][0], max(t, key=lambda q: q[1])[0])
    ropes = [q[5] for q in L.ROPES]
    rows = [('Wavy folds across the picture', *span(L.FOLDS)), ('Broad lobes that blur everything', *span(L.LOBES)), ('Upright ropes sliding off', 0., max(ropes), None), ('Tall soft drops', .05, .51, None), ('Picture too bright, settling', 0., .5, None)]
    c = block(rows, b + 58, 'Coming out, as lens_water.py plays it', -.3, .9, (0, .25, .5, .75), ORANGE)
    p.line(33, c + 38, 33, c + 54, INK, 2.5); p.text(42, c + 51, 'where it is thickest. The settling light is not in lens_water.py: key the exposure yourself.', 12, DIM)
    return p


def settings():
    r = N['render']
    p = Page(960, 372, 'Three settings that paid for themselves', 'Measured in one heavy wave scene at 1920 × 1080. Trust the ratios more than the seconds.')

    def bars(x, name, note, rows, unit, most):
        p.text(x, 104, name, 14, weight=600); p.text(x, 122, note, 12, DIM)
        for i, (k, v) in enumerate(rows):
            y = 152 + i * 74
            p.text(x, y, k, 13)
            p.rect(x, y + 10, 200 * v / most, 20, BLUE if i else '#a9b8c0', 4)
            p.text(x + 200 * v / most + 8, y + 25, '%d%s' % (v, unit), 13, INK, weight=600)
    bars(32, 'Samples where they are needed', 'time for one picture', r['time'], ' s', 69)
    bars(690, 'A limit on direct light', 'blinking sun glints, 0 to 255', r['glints'], '', 29)
    x0, x1, y0, y1 = 372, 600, 150, 312
    p.text(352, 104, 'More samples, little less noise', 14, weight=600); p.text(352, 122, 'difference between two noise seeds, 0 to 255', 12, DIM)
    X, Y = lambda s: x0 + (x1 - x0) * np.log2(s / 8) / 2, lambda v: y1 - (y1 - y0) * v / 8
    for v in (0, 2, 4, 6, 8):
        p.line(x0, Y(v), x1, Y(v)); p.text(x0 - 9, Y(v) + 4, str(v), 12, DIM, 'end')
    p.path([(X(s), Y(v)) for s, v in r['noise']], BLUE)
    for s, v in r['noise']:
        p.dot(X(s), Y(v), 5, BLUE, 'stroke="%s" stroke-width="2"' % PAPER); p.text(X(s), Y(v) - 12, str(v), 12, INK, 'middle', halo=True); p.text(X(s), y1 + 19, str(s), 12, DIM, 'middle')
    p.text((x0 + x1) / 2, y1 + 38, 'samples, hardest patch of foam', 12, DIM, 'middle')
    return p


CHARTS = {'colour-targets': colour, 'light-loss': light_loss, 'ripple-layers': ripples, 'window-and-mirror': window, 'bubble-trail': bubble_trail, 'lens-water': lens, 'render-settings': settings}

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--out', default=os.path.join(HERE, '..', 'assets', 'charts'))
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for name, make in CHARTS.items():
        make().save(os.path.join(a.out, name + '.svg'))
        print(name + '.svg')
