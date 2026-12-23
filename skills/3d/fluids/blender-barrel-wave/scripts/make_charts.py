"""Draw every chart of this skill as SVG from assets/data/*.json. Only the Python standard library is needed.

    python3 make_charts.py [--out ../assets/charts]

The data come from collect_chart_data.py, which runs the solver of this package.
"""
import argparse
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "assets", "data")
INK, SOFT, GRID, PAPER = "#191919", "#5f6468", "#dfe4e8", "#ffffff"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
WATER, REEF, FOAM = "#bcd9ee", "#a79b8f", "#ffffff"
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(s, w, h, title, desc, sub=None):
        s.w, s.h, s.b, s.n = w, h, [], 0
        s.head = (title, desc)
        s.text(32, 44, title, 24, weight=650)
        if sub:
            for i, l in enumerate(sub if isinstance(sub, list) else [sub]):
                s.text(32, 70 + 20 * i, l, 15, SOFT)

    def add(s, x):
        s.b.append(x)

    def text(s, x, y, t, size=14, fill=INK, anchor="start", weight=400, halo=False, rot=None):
        s.add('<text x="%.1f" y="%.1f" font-size="%g" fill="%s"%s%s%s%s>%s</text>' % (
            x, y, size, fill, ' text-anchor="%s"' % anchor if anchor != "start" else "", ' font-weight="%d"' % weight if weight != 400 else "",
            ' stroke="#fff" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' if halo else "", ' transform="rotate(%g %.1f %.1f)"' % (rot, x, y) if rot else "", esc(t)))

    def line(s, x1, y1, x2, y2, c=INK, w=1.5, dash=None, arrow=False, o=1):
        s.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%g"%s%s%s/>' % (
            x1, y1, x2, y2, c, w, ' stroke-dasharray="%s"' % dash if dash else "", ' marker-end="url(#a%s)"' % c[1:] if arrow else "", ' opacity="%g"' % o if o < 1 else ""))

    def rect(s, x, y, w, h, fill, r=0, stroke=None, o=1):
        s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"%s%s%s/>' % (x, y, w, h, fill, ' rx="%g"' % r if r else "", ' stroke="%s"' % stroke if stroke else "", ' opacity="%g"' % o if o < 1 else ""))

    def dot(s, x, y, r, fill, stroke=None):
        s.add('<circle cx="%.1f" cy="%.1f" r="%g" fill="%s"%s/>' % (x, y, r, fill, ' stroke="%s" stroke-width="2"' % stroke if stroke else ""))

    def path(s, d, fill="none", stroke=None, w=1.5, extra=""):
        s.add('<path d="%s" fill="%s"%s%s/>' % (d, fill, ' stroke="%s" stroke-width="%g" stroke-linejoin="round" stroke-linecap="round"' % (stroke, w) if stroke else "", extra))

    def clip(s, x, y, w, h):
        s.n += 1
        s.add('<clipPath id="c%d"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath><g clip-path="url(#c%d)">' % (s.n, x, y, w, h, s.n))

    def end(s):
        s.add("</g>")

    def save(s, path):
        marks = "".join('<marker id="a%s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="%s"/></marker>' % (c[1:], c)
                        for c in (INK, SOFT, BLUE, ORANGE, AQUA))
        with open(path, "w") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="%s" role="img" aria-labelledby="t d">\n<title id="t">%s</title>\n<desc id="d">%s</desc>\n<defs>%s</defs>\n<rect width="100%%" height="100%%" fill="%s"/>\n%s\n</svg>\n'
                    % (s.w, s.h, s.w, s.h, FONT, esc(s.head[0]), esc(s.head[1]), marks, PAPER, "\n".join(s.b)))


def data(name):
    with open(os.path.join(DATA, name + ".json")) as f:
        return json.load(f)


class Side:
    """a side view: metres to pixels, water, reef, sea level"""

    def __init__(s, g, x, y, w, x0, x1, z0, z1):
        s.g, s.x, s.y, s.x0, s.x1, s.z0, s.z1, s.k, s.w = g, x, y, x0, x1, z0, z1, w / (x1 - x0), w
        s.h = (z1 - z0) * s.k

    def X(s, v):
        return s.x + (v - s.x0) * s.k

    def Z(s, v):
        return s.y + (s.z1 - v) * s.k

    def d(s, pts, close=False):
        return "M" + "L".join("%.1f %.1f" % (s.X(a), s.Z(b)) for a, b in pts) + ("Z" if close else "")

    def scene(s, water, reef=None, edge="#4d86b3", fill=WATER, level=True):
        g = s.g
        g.clip(s.x, s.y, s.w, s.h)
        g.rect(s.x, s.y, s.w, s.h, "#f7f9fb")
        g.path("".join(s.d(l, True) for l in water), fill, edge, 1.5, ' fill-rule="evenodd"')
        if reef:
            g.path(s.d([(reef[0][0], s.z0 - 1)] + reef + [(reef[-1][0], s.z0 - 1)], True), REEF)
        if level:
            g.line(s.x, s.Z(0), s.x + s.w, s.Z(0), SOFT, 1, "3 5", o=0.8)

    def points(s, pts, r, fill, o=0.9, stroke=None):
        s.g.add('<g fill="%s" opacity="%g"%s>%s</g>' % (fill, o, ' stroke="%s" stroke-width=".4"' % stroke if stroke else "", "".join('<circle cx="%.1f" cy="%.1f" r="%g"/>' % (s.X(a), s.Z(b), r) for a, b in pts if s.x0 < a < s.x1 and s.z0 < b < s.z1)))

    def end(s):
        s.g.end()
        s.g.rect(s.x, s.y, s.w, s.h, "none", 0, GRID)

    def ruler(s, metres, x, z):
        a, b, y = s.X(x), s.X(x + metres), s.Z(z)
        s.g.line(a, y, b, y, INK, 2)
        for q in (a, b):
            s.g.line(q, y - 4, q, y + 4, INK, 2)
        s.g.text((a + b) / 2, y - 8, "%g m" % metres, 13, anchor="middle", halo=True)


# ------------------------------------------------------------------------------------------------
def stages():
    d = data("stages")
    L = d["landing"]
    what = [("1  The dip comes first", "A trough 1.2 m deep runs ahead of the swell"), ("2  The reef trips it", "The foot meets the rising bed and slows; the top catches up"),
            ("3  The face stands up", "Water is drawn off the reef and up the wall"), ("4  The lip is thrown", "The crest is now faster than the wave below it"),
            ("5  The lip lands", "A tube of air is closed off"), ("6  The tube at its roundest", "Landed water breaks into white water"),
            ("7  It rolls under", "Tube and white water are carried below sea level"), ("8  Known fault of this solver", "A second hollow ahead: remove it, real waves show white water")]
    g = Svg(1200, 1440, "How the wave breaks, in eight moments", "Eight side views of the simulated wave from 2.4 seconds before the lip lands to 1.4 seconds after it, seen while travelling with the wave.",
            ["Side views from the solver in this package (8 cm cells). The view travels with the wave, so the reef slides in from the right.", "Seconds are counted from the moment the tube closes. Dashed line: still water."])
    for i, m in enumerate(d["moments"]):
        s = Side(g, 32 + (i % 2) * 576, 158 + (i // 2) * 332, 560, -11, 11, -5.4, 4.4)
        s.scene(m["water"], m["reef"])
        s.points(m["bubbles"], 1.1, "#ffffff")
        s.points(m["drops"], 1.3, "#8fa9bb", 0.8)
        s.end()
        g.text(s.x, s.y - 30, what[i][0], 17, weight=650)
        g.text(s.x, s.y - 10, what[i][1], 14, SOFT)
        t = m["t"] - L
        g.text(s.x + s.w, s.y - 30, "%s%.1f s" % ("−" if t < -0.04 else "+" if t > 0.04 else "", abs(t)), 16, anchor="end", weight=650)
        if i == 0:
            s.ruler(5, 5, -4.3)
    return g


def mix(a, b, t):
    p = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    q = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(u + (v - u) * t) for u, v in zip(p, q))


def push_colour(v):
    grey = "#e4e6e8"
    return mix(grey, "#1c5cab", min(1, (1 - v) / 1.0) ** 0.8) if v < 1 else mix(grey, "#c9480b", min(1, math.log(v) / math.log(4)) ** 0.8)


def flow():
    d = data("flow")
    g = Svg(1200, 640, "What holds the tube open", "Two side views a tenth of a second after the landing. Left: arrows of the water's speed seen from the wave. Right: how hard the water is pushed, in g.",
            "Measured in the solver's own wave, 0.1 s after the tube closed. Both views travel with the wave (%.1f m/s)." % d["c"])
    a = Side(g, 32, 134, 560, -4.6, 6.4, -4.0, 3.8)
    a.scene(d["water"], d["reef"])
    for n, (x, z, u, w, p) in enumerate(d["field"]):
        i, j = int((x + 16) / 0.24), int((z + 5.5) / 0.24)
        if i % 2 or j % 2 or not (a.x0 < x < a.x1 and a.z0 < z < a.z1):
            continue
        k = 0.062
        g.line(a.X(x - u * k / 2), a.Z(z - w * k / 2), a.X(x + u * k / 2), a.Z(z + w * k / 2), BLUE, 1.6, arrow=True)
    a.end()
    g.text(32, 124, "The flow, seen from the wave", 17, weight=650)
    v = a.y + a.h + 24
    g.line(44, v - 5, 44 + 6.49 * 0.062 * a.k, v - 5, BLUE, 1.6, arrow=True)
    g.text(76, v, "= %.1f m/s. Water comes in from the reef, turns up the wall and" % d["c"], 14, SOFT)
    g.text(32, v + 20, "runs over the roof into the lip. It is a stream bent round a hollow, not a turning wheel.", 14, SOFT)
    b = Side(g, 608, 134, 560, -4.6, 6.4, -4.0, 3.8)
    b.scene(d["water"], d["reef"], fill="#eef1f3")
    c = 0.24 * b.k + 0.4
    for x, z, u, w, p in d["field"]:
        if b.x0 - 0.2 < x < b.x1 + 0.2 and b.z0 < z < b.z1:
            g.rect(b.X(x) - c / 2, b.Z(z) - c / 2, c, c, push_colour(p))
    g.path("".join(b.d(l, True) for l in d["water"]), "none", "#4d86b3", 1.5)
    b.end()
    g.text(608, 124, "How hard the water is pushed", 17, weight=650)
    for x, z, t in ((2.55, 2.9, "Lip: 0 to 0.3 g, in free fall"), (1.1, 0.72, "Tube"), (0.3, -2.75, "Foot of the wall: 2 to 5 g, the water"), (0.3, -3.17, "is bent upwards here")):
        g.text(b.X(x), b.Z(z), t, 14, weight=600, halo=z > -2, anchor="middle" if t == "Tube" else "start")
    g.line(b.X(0.2), b.Z(-2.6), b.X(0.35), b.Z(-0.95), INK, 1.5, arrow=True)
    g.line(b.X(3.0), b.Z(2.65), b.X(2.1), b.Z(1.95), INK, 1.5, arrow=True)
    for n in range(120):
        p = 4 ** ((n - 60) / 60) if n >= 60 else n / 60
        g.rect(608 + n * 2, v - 14, 2.4, 14, push_colour(p))
    for q, t in ((0, "0, falling"), (120, "1 g, at rest"), (240, "4 g or more")):
        g.text(608 + q, v + 18, t, 13, SOFT, "start" if q == 0 else "middle" if q == 120 else "end")
    g.text(872, v - 2, "The push is the acceleration plus gravity.", 14, SOFT)
    g.text(872, v + 18, "It is what water, board and rider feel.", 14, SOFT)
    return g


def settings():
    S = {w["name"]: w for w in data("settings")}
    rows = [("A", "Depth of the dip, A (m)", ["A0", "A06", "base", "A18"], "Without a dip nothing is drawn off the reef, and this wave never closes in 4.8 s."),
            ("S", "Dip ahead of the crest, S (m)", ["S14", "base", "S23"], "Too close: a thin, high tube. Too far: a flat one."),
            ("H", "Height of the swell, H (m)", ["H26", "H30", "base", "H38"], "Scales the tube, hardly changes its shape."),
            ("slope", "Steepness of the reef, slope", ["sl03", "base", "sl10"], "A steep reef throws a wide tube, a gentle one a thin, slanted tube."),
            ("shelf", "Water over the reef, shelf (m)", ["sh14", "base", "sh24"], "Little effect in this range.")]
    g = Svg(1200, 1440, "What each setting does to the tube", "Rows of side views of the wave 0.1 seconds after the tube closes, for five settings changed one at a time.",
            ["One setting changed at a time, 13 thin runs at 12 cm cells. Each picture is 0.1 s after the tube closed (without closing: 3.0 s after the start).", "Size: the largest closed tube, width × height. The boxed picture is the wave this skill uses."])
    for r, (key, name, runs, say) in enumerate(rows):
        y = 124 + r * 262
        g.text(32, y + 18, name, 17, weight=650)
        g.text(32 + 330, y + 18, say, 14, SOFT)
        for c, n in enumerate(runs):
            w = S[n]
            s = Side(g, 32 + c * 288, y + 32, 272, -5, 6, -3.1, 4.2)
            s.scene(w["water"], w["reef"])
            s.end()
            if n == "base":
                g.rect(s.x, s.y, s.w, s.h, "none", 0, INK)
            t = "%.1f × %.1f m, closes at %.2f s" % (w["tube_largest"]["wide"], w["tube_largest"]["high"], w["closes"]) if w["closes"] else "does not close"
            g.text(s.x, s.y + s.h + 20, "%s %g" % (key, w[key]), 14, weight=650)
            g.text(s.x + s.w, s.y + s.h + 20, t, 14, SOFT, "end")
    return g


def landing():
    d = data("landing")
    g = Svg(1200, 640, "The false second hollow, and what removes it", "Six side views of the landing 0.6 and 1.1 seconds after the tube closes: without spray, with spray, and after peel.py has removed the hollow.",
            ["The solver throws the landed water forward in a sheet with a hollow under it. In real footage this place is broken white water.", "Letting the landed water break into drops (spray=1) roughens the sheet but does not remove the hollow. Cutting it out in peel.py does."])
    T = dict(nospray="Water stays in one piece (spray=0)", fine="Landed water breaks into drops (spray=1)", peeled="After peel.py")
    for i, m in enumerate(d):
        c, r = i % 3, i // 3
        s = Side(g, 32 + c * 384, 142 + r * 238, 368, -5, 7.5, -2.6, 4.2)
        s.scene(m["water"])
        s.points(m["drops"], 1.2, "#7f9db2", 0.9)
        s.end()
        if r == 0:
            g.text(s.x, 130, T[m["name"]], 16, weight=650)
        g.text(s.x + s.w - 10, s.y + 22, "+%.1f s" % m["after"], 15, anchor="end", weight=650)
    g.text(32, 616, "The white water itself is not part of the solver's surface. It is built separately at the foot of the lip, in riding metres.", 14, SOFT)
    return g


def cut(p, x, side):
    """the part of polygon p with side * (px - x) >= 0"""
    out = []
    for (ax, az), (bx, bz) in zip(p, p[1:] + p[:1]):
        a, b = side * (ax - x), side * (bx - x)
        if a >= 0:
            out.append((ax, az))
        if a * b < 0:
            t = a / (a - b)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    return out


def peel():
    d = data("crest")
    g = Svg(1200, 640, "One crash, laid out along the crest", "The peeling wave drawn as a pile of side views, broken in the distance and unbroken nearby.",
            ["Every slice is the same simulated crash at another moment: a place y metres along the crest is y / V seconds younger.", "Shown with the tube opened for riding (open_tube.py). 12 cm cells, white water left out."])
    ya, yb, step = -20, 10.5, 0.65
    P = lambda x, y, z: (500 + x * 27 - y * 11.5, 372 - z * 31 + y * 7.4)
    last = None
    for r in d["opened"]:  # far and broken first, near and unbroken last
        y = r["y"]
        if not ya <= y <= yb or (last is not None and y - last < step):
            continue
        last, body = y, ""
        for l in r["water"]:
            p = cut(cut([(a, max(-1.7, b)) for a, b in (l[:-1] if l[0] == l[-1] else l)], -8, 1), 9.5, -1)
            if len(p) > 2:
                body += "M" + "L".join("%.1f %.1f" % P(a, y, b) for a, b in p) + "Z"
        hot = abs(y) <= step / 2
        g.path(body, mix("#86b9e3", "#e3f0f9", (y - ya) / (yb - ya)), ORANGE if hot else "#2f6ea5", 3 if hot else 1, ' fill-rule="evenodd"')
    for y, t in ((9.8, "Unbroken: one second before the landing"), (0, "The lip lands here (y = 0)"), (-8.5, "The tube, held open for riding"), (-16.5, "Older: the tube sinks")):
        a, b = P(9.5, y, -1.7)
        g.line(a + 4, b + 4, a + 26, b + 20, ORANGE if y == 0 else SOFT, 1.5)
        g.text(a + 32, b + 27, t, 15, INK if y == 0 else SOFT, weight=650 if y == 0 else 400)
    return g


def tube_size():
    d = data("crest")
    g = Svg(1200, 520, "Opening the tube", "Left, the outline of the tube before and after opening. Right, width and height behind the landing.",
            "The simulated tube is narrow and flattens within a few metres. Moving its points apart, without a new run, makes it about 3.2 m wide and 2.9 m high.")
    s = Side(g, 32, 128, 520, -3.6, 6.4, -1.6, 4.4)
    f = lambda key, y: min(d[key], key=lambda r: abs(r["y"] - y))
    a, b = f("simulated", -0.5), f("opened", -1.0)
    s.scene(b["water"])
    g.path("".join(s.d(l, True) for l in a["water"]), "none", ORANGE, 2)
    s.g.line(s.X(1.3), s.Z(-0.35), s.X(1.3), s.Z(0.85), INK, 5)
    s.end()
    q = s.X(3.15)
    g.line(q, s.y + 27, q + 24, s.y + 27, ORANGE, 2)
    g.text(q + 32, s.y + 32, "simulated", 14)
    g.rect(q, s.y + 45, 24, 12, WATER, 2, "#4d86b3")
    g.text(q + 32, s.y + 56, "opened", 14)
    g.line(q + 12, s.y + 68, q + 12, s.y + 86, INK, 5)
    g.text(q + 32, s.y + 82, "crouched rider,", 14)
    g.text(q + 32, s.y + 99, "1.2 m", 14)
    g.text(s.x, s.y + s.h + 24, "Stretched by 1.5 to the shore, 1.15 upwards and 1.4 along the crest.", 14, SOFT)
    x, y, w, h = 660, 150, 480, 270
    X, Y = lambda v: x + v / 12 * w, lambda v: y + h - v / 6 * h
    for v in range(0, 7, 2):
        g.line(x, Y(v), x + w, Y(v), GRID, 1)
        g.text(x - 10, Y(v) + 5, "%d m" % v, 13, SOFT, "end")
    for v in range(0, 13, 3):
        g.text(X(v), y + h + 22, "%d" % v, 13, SOFT, "middle")
    g.text(x + w / 2, y + h + 44, "metres behind the landing point", 14, SOFT, "middle")
    for key, c in (("simulated", ORANGE), ("opened", BLUE)):
        T = [(-r[0], r[1], r[2]) for r in d["sizes"][key] if r[1] and -r[0] <= 12]
        for k, dash in ((1, None), (2, "6 5")):
            seg, last = "", None
            for q in T:
                seg += ("L" if last is not None and q[0] - last < 1.5 else "M") + "%.1f %.1f" % (X(q[0]), Y(q[k]))
                last = q[0]
            g.path(seg, "none", c, 2, ' stroke-dasharray="%s"' % dash if dash else "")
    g.text(x, 134, "Size of the closed tube", 17, weight=650)
    for i, (c, t) in enumerate(((ORANGE, "simulated"), (BLUE, "opened"))):
        g.line(x + 212 + i * 110, 129, x + 232 + i * 110, 129, c, 2)
        g.text(x + 238 + i * 110, 134, t, 14)
    g.text(x, y + h + 68, "Solid: width. Dashed: height.", 14, SOFT)
    return g


def coordinates():
    n, vx, vy = 24, 0.121, 0.1225
    g = Svg(1200, 630, "Two frames of reference, one clock", "Three plan views. Seen from the sea the wave moves and a float stands still. Seen from the wave it is the other way round. The third shows the mistake of mixing them.",
            ["Seen from above: x (right) points to the shore, y (up) runs along the crest. Light: frame 0. Dark: frame 24, one second later on screen.", "The wave runs 0.121 m to the shore and 0.1225 m along the crest per film frame. Solid blue: unbroken crest. Dotted: broken."])
    k, T = 62, [("Sea metres: the water stands still", "Reef, ripples, foam lace, bubbles left behind"), ("Riding metres: the wave stands still", "Tube, lip, landing, rider, camera path"), ("Mixed up: the mistake", "White water saved in sea metres, read as riding")]
    for i in range(3):
        x, y, w, h = 32 + i * 384, 160, 368, 370
        g.text(x, 144, T[i][0], 17, weight=650)
        g.clip(x, y, w, h)
        g.rect(x, y, w, h, "#f3f8fc")
        P = lambda a, b: (x + 82 + a * k, y + h - 70 - b * k)
        L = [(0, 0), (n * vx, n * vy)] if i == 0 else [(0, 0), (0, 0)]
        F = [(2, 1), (2, 1)] if i == 0 else [(2.6, 3.4), (2.6 - n * vx, 3.4 - n * vy)]
        for j in ((0, 1) if i == 0 else (1,)):
            a, b = P(*L[j])
            o = 1 if j else 0.35
            g.line(a, b, a, y - 10, BLUE, 5, o=o)
            g.line(a, b, a, y + h + 10, "#9db8cc", 5, "2 7", o=o)
            g.dot(a, b, 8, BLUE if j else "#a8cbf4", "#ffffff")
        if i < 2:
            for j in (0, 1):
                a, b = P(*F[j])
                g.dot(a, b, 7, AQUA if j else "#99e3d4", "#ffffff")
        if i == 0:
            a, b = P(*L[0]), P(*L[1])
            g.line(a[0] + 8, a[1] - 8, b[0] - 9, b[1] + 9, INK, 1.5, "5 5", arrow=True)
            q = P(*F[0])
            g.text(q[0] - 14, q[1] + 5, "a float", 14, anchor="end")
            g.text(a[0] - 4, a[1] + 30, "landing, frame 0", 14, SOFT)
            g.text(b[0] - 14, b[1] - 12, "frame 24", 14, anchor="end")
        if i == 1:
            a, b = P(*F[0]), P(*F[1])
            g.line(a[0] - 8, a[1] + 8, b[0] + 9, b[1] - 9, INK, 1.5, "5 5", arrow=True)
            g.text(a[0] - 4, a[1] - 14, "the float, frame 0", 14, SOFT, "middle")
            g.text(b[0] + 8, b[1] + 22, "frame 24", 13, anchor="end")
            q = P(0, 0)
            g.text(q[0] + 14, q[1] + 26, "landing", 14)
        if i == 2:
            for j in range(0, 4):
                a, b = P(0.1, -0.1 - j * 0.98 + 2.94)
                g.add('<ellipse cx="%.1f" cy="%.1f" rx="30" ry="16" fill="%s" opacity="%g"/>' % (a + 24, b, ORANGE, 0.25 + 0.25 * j))
            a, b = P(1.1, 2.7), P(1.1, 0.2)
            g.line(a[0], a[1], b[0], b[1], INK, 1.5, "5 5", arrow=True)
            g.text(a[0] + 12, a[1] + 60, "it slides back 12 cm", 14)
            g.text(a[0] + 12, a[1] + 80, "a frame and seems", 14)
            g.text(a[0] + 12, a[1] + 100, "to boil", 14)
        g.end()
        g.rect(x, y, w, h, "none", 0, GRID)
        g.text(x, y + h + 24, T[i][1], 14, SOFT)
    g.text(32, 594, "sea = riding + speed × t", 16, weight=650)
    g.text(250, 594, "t = n / 80 s of the simulation. Work things out in riding metres, name the frame in every file, convert in one place (film_clock.py).", 14, SOFT)
    return g


def clock():
    g = Svg(1200, 560, "The film on one clock", "A timeline of film frames minus 60 to 130 with what the wave, the rider and the camera do.",
            ["Frame 0 is the landing at y = 0. 24 frames a second on screen, 72 a real second: three times slower than life.", "Planned timing after review; the whole film had not been rendered on it when this was written."])
    x, w = 170, 990
    X = lambda n: x + (n + 60) / 190 * w
    for n in range(-60, 131, 10):
        big = n % 30 == 0
        g.line(X(n), 128, X(n), 432, GRID, 1.4 if big else 0.7)
        if big:
            g.text(X(n), 120, "n %s%d" % ("−" if n < 0 else "", abs(n)), 14, anchor="middle", weight=650)
            g.text(X(n), 452, "%g s" % ((n + 60) / 24), 13, SOFT, "middle")
            g.text(X(n), 472, "%s%.2f s" % ("−" if n < 0 else "", abs(n) / 80), 13, SOFT, "middle")
    g.text(32, 452, "on screen", 13, SOFT)
    g.text(32, 472, "simulation", 13, SOFT)
    g.line(X(0), 128, X(0), 432, INK, 1.5, "4 4")
    rows = [("Tube", [(-50, -14, "air and mist blown out", ORANGE), (6, 76, "goes over, seen from below", BLUE), (77, 130, "seen from inside", BLUE)]),
            ("Rider", [(-60, -45, "hidden", SOFT), (-44, -36, "out", ORANGE), (-36, 6, "comes at the camera", BLUE), (6, 14, "over", ORANGE), (14, 130, "runs on ahead", BLUE)]),
            ("Camera", [(-60, -14, "floats 20 to 40 cm above the water", BLUE), (-14, -4, "goes under", ORANGE), (-4, 76, "under water, looks up and turns after the rider", BLUE), (77, 95, "comes up", ORANGE), (96, 130, "water runs off", BLUE)]),
            ("Lens opening", [(-60, -4, "wide, f/2.8: soft foreground", BLUE), (-4, 90, "closes while nobody can see it", SOFT), (90, 130, "f/16 to f/22: drops", BLUE)])]
    for r, (name, bars) in enumerate(rows):
        y = 146 + r * 72
        g.text(32, y + 29, name, 16, weight=650)
        for a, b, t, c in bars:
            wide = X(b) - X(a) - 2
            g.rect(X(a) + 1, y, wide, 46, mix("#ffffff", c, 0.24), 4)
            g.rect(X(a) + 1, y, 4, 46, c, 2)
            size = 13
            words, rows_, cur = t.split(), [], ""
            for q in words:
                if len(cur + " " + q) * size * 0.5 > wide - 10 and cur:
                    rows_.append(cur)
                    cur = q
                else:
                    cur = (cur + " " + q).strip()
            rows_.append(cur)
            for i, l in enumerate(rows_[:3]):
                g.text(X(a) + 10, y + 28 - (len(rows_) - 1) * 8 + i * 16, l, size)
    g.text(32, 512, "Every frame is its own moment of the simulation: wave, white water, rider and camera are all worked out for that n, then one scene is rendered.", 14, SOFT)
    g.text(32, 534, "A lens opening that changes on camera shows. Under water is the place to change it.", 14, SOFT)
    return g


def speeds():
    g = Svg(1200, 560, "The speeds that must agree", "Bars of the speeds in the scene in metres per simulated second.", "Metres per second of the simulation. Mix them up and the water slides, boils or strobes. No real wave was measured for these.")
    rows = [("Water drawn off the reef", 0.76, 0.76, "m", "0.8, most in this wave after 1.6 s"), ("Wall of the tube turning", 4.0, 4.5, "m", "4 to 4.5, one turn in about 1.7 s"),
            ("Wave to the shore, simulated", 6.45, 6.45, "m", "6.45"), ("Landing along the crest, simulated", 7.0, 7.0, "c", "7.0, chosen in peel.py"),
            ("Swell on the deep side, √(g(d+H))", 9.34, 9.34, "f", "9.3, formula for a solitary wave"), ("Wave to the shore, tube opened", 9.68, 9.68, "c", "9.68 = 6.45 × 1.5"),
            ("Landing along the crest, tube opened", 9.8, 9.8, "c", "9.8 = 7.0 × 1.4"), ("Rider over the moving water", 12.7, 18.9, "c", "12.7 to 18.9, on our chosen line")]
    x, w = 330, 560
    for v in range(0, 21, 5):
        g.line(x + v / 20 * w, 100, x + v / 20 * w, 474, GRID, 1)
        g.text(x + v / 20 * w, 494, "%d" % v, 13, SOFT, "middle")
    C = dict(m=BLUE, c=ORANGE, f=AQUA)
    for i, (name, a, b, kind, note) in enumerate(rows):
        y = 112 + i * 46
        g.text(x - 14, y + 17, name, 15, anchor="end")
        X = lambda v: x + v / 20 * w
        g.path("M%.1f %.1fh%.1fa4 4 0 0 1 4 4v14a4 4 0 0 1 -4 4H%.1fz" % (x, y, X(b) - x - 4, x), C[kind])
        if a != b:
            g.line(X(a), y, X(a), y + 22, "#ffffff", 2)
        g.text(X(b) + 10, y + 17, note, 14, SOFT)
    for i, (k, t) in enumerate((("m", "measured in our runs"), ("c", "chosen, or follows from a choice"), ("f", "from a formula"))):
        g.rect(x + i * 240, 520, 14, 14, C[k], 3)
        g.text(x + 20 + i * 240, 532, t, 14)
    return g


CHARTS = {"wave-stages": stages, "flow-round-the-tube": flow, "settings-and-results": settings, "false-arch": landing, "peeling-wave": peel, "open-tube": tube_size,
          "coordinates": coordinates, "film-clock": clock, "speeds": speeds}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--out", default=os.path.join(HERE, "..", "assets", "charts"))
    a.add_argument("--only", nargs="*", choices=list(CHARTS))
    o = a.parse_args()
    os.makedirs(o.out, exist_ok=True)
    for name in o.only or CHARTS:
        CHARTS[name]().save(os.path.join(o.out, name + ".svg"))
        print(name + ".svg", os.path.getsize(os.path.join(o.out, name + ".svg")) // 1000, "kB")


if __name__ == "__main__":
    main()
