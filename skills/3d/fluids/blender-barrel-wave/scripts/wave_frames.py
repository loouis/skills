"""Read, measure and quickly look at the frames that breaker.cpp writes. Only numpy is needed (Pillow for `sheet`).

    python3 wave_frames.py stats RUN [RUN ...]                      how the wave drops, pulls, lands and traps air
    python3 wave_frames.py sheet RUN OUT.png [--every 4]            side views of one slice, to look at the shape
    python3 wave_frames.py export RUN OUT.json --times 1.5 2.4 ...  outlines and flow of chosen moments, for charts

Everything is in metres and seconds, x towards the shore, y along the crest, z up from the deep floor.
"""
import argparse
import glob
import json
import os

import numpy as np


# ---------------------------------------------------------------- reading
def params(run):
    """Every setting the run used, defaults included."""
    with open(os.path.join(run, "params.txt")) as f:
        return {k: float(v) for k, v in (line.split() for line in f)}


def header(path):
    a = np.fromfile(path, np.int32, 5)
    b = np.fromfile(path, np.float32, 8)
    return tuple(int(v) for v in a[:3]), int(a[3]), int(a[4]), float(b[5]), float(b[6])


def frames(run):
    return sorted(glob.glob(os.path.join(run, "f[0-9]*.bin")))


def load(path):
    """dict with cell size h, time t, phi (cells, negative in water), air (share of bubbles), bubbles and drops"""
    n, nb, ns, h, t = header(path)
    N = n[0] * n[1] * n[2]
    with open(path, "rb") as f:
        raw = f.read()
    at = 32
    phi = np.frombuffer(raw, np.float16, N, at).reshape(n)
    air = np.frombuffer(raw, np.float16, N, at + 2 * N).reshape(n)
    at += 4 * N
    bubbles = np.frombuffer(raw, np.float32, 5 * nb, at).reshape(-1, 5)
    at += 26 * nb
    drops = np.frombuffer(raw, np.float32, 8 * ns, at).reshape(-1, 8)
    return dict(h=h, t=t, phi=phi, air=air, bubbles=bubbles, drops=drops)


def flow(run, k, nx, nz):
    """tagged water (tag, x, z, u, w) and the speeds u and w of the middle slice, from a run with flow > 0"""
    with open(os.path.join(run, "w%04d.flow" % k), "rb") as f:
        raw = f.read()
    n = int(np.frombuffer(raw, np.int32, 1)[0])
    tags = np.frombuffer(raw, np.float32, 5 * n, 4).reshape(-1, 5)
    uw = np.frombuffer(raw, np.float32, 2 * nx * nz, 4 + 20 * n).reshape(2, nx, nz)
    return tags, uw


def bed(x, P, w=0.5):
    """height of the reef at x: the same formula as in breaker.cpp"""
    top = P["d"] - P["shelf"]
    soft = lambda a: w * np.log1p(np.exp(np.clip(a / w, -40, 40)))
    return top - soft(top - soft((np.asarray(x, float) - P["reef0"]) * P["slope"]))


# ---------------------------------------------------------------- measuring one slice
def label(mask):
    """numbers the separate patches of a 2D mask (4 neighbours), largest first"""
    lab = np.zeros(mask.shape, int)
    sizes = []
    for i, k in zip(*np.nonzero(mask)):
        if lab[i, k]:
            continue
        n = len(sizes) + 1
        stack, size = [(i, k)], 0
        lab[i, k] = n
        while stack:
            a, b = stack.pop()
            size += 1
            for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= c < mask.shape[0] and 0 <= d < mask.shape[1] and mask[c, d] and not lab[c, d]:
                    lab[c, d] = n
                    stack.append((c, d))
        sizes.append(size)
    order = np.argsort(sizes)[::-1] if sizes else []
    out = np.zeros_like(lab)
    for new, old in enumerate(order):
        out[lab == old + 1] = new + 1
    return out, [sizes[o] for o in order]


def tube(phi, h, P, x_from=None):
    """The closed air tube of one slice phi[x, z]: area, width, height (its own long and short axis), lean and centre. None when open."""
    dry = phi >= 0
    x = (np.arange(phi.shape[0]) + 0.5) * h + P.get("ox", 0)
    z = (np.arange(phi.shape[1]) + 0.5) * h + P.get("oz", 0)
    dry = dry & (z[None] > bed(x, P)[:, None] + 2 * h)
    dry[: int(4 / h)] = dry[-int(4 / h):] = False
    lab, sizes = label(dry)
    if len(sizes) < 2 or sizes[1] * h * h < 0.4:
        return None
    i, k = np.nonzero(lab == 2)
    p = np.c_[x[i], z[k]]
    c = p.mean(0)
    val, vec = np.linalg.eigh(np.cov((p - c).T))
    long, short = 4 * np.sqrt(val[1]), 4 * np.sqrt(val[0])
    v = vec[:, 1] * np.sign(vec[0, 1] + 1e-9)
    return dict(area=sizes[1] * h * h, long=long, short=short, lean=float(np.degrees(np.arctan2(v[1], v[0]))), x=c[0], z=c[1],
                wide=float(np.ptp(p[:, 0]) + h), high=float(np.ptp(p[:, 1]) + h))


def surface(phi, h):
    """height of the topmost water in every column"""
    w = phi < 0
    return np.where(w.any(1), phi.shape[1] - np.argmax(w[:, ::-1], 1), 0) * h


def stats(run):
    """one row per frame: time, crest, lowest water ahead, seaward pull, rise on the face, tube"""
    P, rows = params(run), []
    for k, path in enumerate(frames(run)):
        f = load(path)
        h, phi = f["h"], f["phi"][:, f["phi"].shape[1] // 2].astype(np.float32)
        top = np.convolve(surface(phi, h), np.ones(9) / 9, "same") + P["oz"]
        i = int(np.argmax(top[20:-20])) + 20
        ahead = slice(i, min(len(top) - 6, i + int(16 / h)))
        r = dict(t=f["t"], x=i * h + P["ox"], crest=top[i] - P["d"], ahead=float(top[ahead].min() - P["d"]), tube=tube(phi, h, P))
        if os.path.exists(os.path.join(run, "w%04d.flow" % k)):
            _, (u, w) = flow(run, k, *phi.shape)
            wet = phi < 0
            col = np.where(wet[ahead].sum(1) > 3, (u[ahead] * wet[ahead]).sum(1) / np.maximum(1, wet[ahead].sum(1)), 0)
            r["pull"], r["rise"] = float(-col.min()), float(np.where(wet[ahead], w[ahead], 0).max())
        b = f["bubbles"]
        b = b[b[:, 4] > 0.3] if len(b) else b
        r["air_deep"] = float(P["d"] - P["oz"] - np.percentile(b[:, 2], 5)) if len(b) > 40 else 0.0
        rows.append(r)
    return P, rows


# ---------------------------------------------------------------- outlines
def outline(field, h, ox=0.0, oz=0.0, step=1):
    """marching squares: the zero line of field[x, z] as lists of points (metres)"""
    f = np.asarray(field[::step, ::step], float)
    h = h * step
    seg = {}

    def cut(a, b, va, vb):
        t = va / (va - vb)
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    w = f < 0
    mixed = w[:-1, :-1].astype(int) + w[1:, :-1] + w[1:, 1:] + w[:-1, 1:]
    ends = {}
    for i, k in zip(*np.nonzero((mixed > 0) & (mixed < 4))):
        c = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
        v = [f[p] for p in c]
        e = [n for n in range(4) if (v[n] < 0) != (v[(n + 1) % 4] < 0)]
        names = [("x", i, k), ("z", i + 1, k), ("x", i, k + 1), ("z", i, k)]
        if len(e) == 4 and (np.mean(v) < 0) == (v[0] < 0):
            e = [e[1], e[2], e[3], e[0]]
        for a, b in zip(e[::2], e[1::2]):
            for n in (a, b):
                seg[names[n]] = cut(c[n], c[(n + 1) % 4], v[n], v[(n + 1) % 4])
            ends.setdefault(names[a], []).append(names[b])
            ends.setdefault(names[b], []).append(names[a])
    lines, left = [], set(ends)
    while left:
        start = next((n for n in left if len(ends[n]) == 1), None) or next(iter(left))
        line, n = [start], start
        left.discard(start)
        while True:
            n = next((m for m in ends[n] if m in left), None)
            if n is None:
                break
            left.discard(n)
            line.append(n)
        closed = line[0] in ends[line[-1]] and len(line) > 2
        pts = [seg[m] for m in line] + ([seg[line[0]]] if closed else [])
        lines.append([((p[0] + 0.5) * h + ox, (p[1] + 0.5) * h + oz) for p in pts])
    return sorted(lines, key=len, reverse=True)


def simplify(line, eps):
    """Douglas-Peucker: drop points that lie closer than eps to the line"""
    p = np.asarray(line)
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    stack = [(0, len(p) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        n = np.hypot(*d)
        q = p[a + 1:b] - p[a]
        dist = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / n if n > 1e-9 else np.hypot(q[:, 0], q[:, 1])
        m = int(np.argmax(dist))
        if dist[m] > eps:
            m += a + 1
            keep[m] = True
            stack += [(a, m), (m, b)]
    return p[keep]


def export(run, times, out, back=16.0, ahead=16.0, eps=0.02):
    """Outlines, reef, white water and a sparse arrow field of chosen moments, in the frame of the wave (0 = its steep front)"""
    P = params(run)
    paths = frames(run)
    T = np.array([header(p)[4] for p in paths])
    c = front_speed(run)
    data = dict(settings={k: P[k] for k in ("H", "A", "S", "kt", "x0", "reef0", "slope", "shelf", "d", "dx")}, speed=round(c["c"], 2), landing=round(c["land"], 3) if c["land"] else None, moments=[])
    for want in times:
        k = int(np.argmin(np.abs(T - want)))
        f = load(paths[k])
        h, j = f["h"], f["phi"].shape[1] // 2
        phi = f["phi"][:, j].astype(np.float32)
        x0 = c["x0"] + c["c"] * f["t"]
        a, b = max(0, int((x0 - back - P["ox"]) / h)), min(phi.shape[0], int((x0 + ahead - P["ox"]) / h))
        lines = [simplify(l, eps) for l in outline(np.pad(phi[a:b], 1, constant_values=1.0), h, a * h - h + P["ox"] - x0, P["oz"] - P["d"] - h) if len(l) > 14]
        gx = np.linspace(-back, ahead, 60)
        d = f["drops"]
        d = d[(d[:, 0] > a * h) & (d[:, 0] < b * h)][:: max(1, len(d) // 500)]
        m = dict(t=round(f["t"], 3), x=round(x0, 2), water=[np.round(l, 3).tolist() for l in lines],
                 reef=np.round(np.c_[gx, bed(gx + x0, P) - P["d"]], 3).tolist(),
                 drops=np.round(np.c_[d[:, 0] + P["ox"] - x0, d[:, 2] + P["oz"] - P["d"]], 2).tolist())
        b_ = f["bubbles"]
        b_ = b_[:: max(1, len(b_) // 500)]
        m["bubbles"] = np.round(np.c_[b_[:, 0] + P["ox"] - x0, b_[:, 2] + P["oz"] - P["d"]], 2).tolist() if len(b_) else []
        if os.path.exists(os.path.join(run, "w%04d.flow" % k)):
            _, (u, w) = flow(run, k, *phi.shape)
            g = max(1, int(round(0.5 / h)))
            m["flow"] = [[round((i + 0.5) * h + P["ox"] - x0, 2), round((n + 0.5) * h + P["oz"] - P["d"], 2), round(float(u[i, n]), 2), round(float(w[i, n]), 2)]
                         for i in range(a + g // 2, b, g) for n in range(g // 2, phi.shape[1], g) if phi[i, n] < -0.4 and (n + 0.5) * h > bed((i + 0.5) * h, P) + h]
        data["moments"].append(m)
    with open(out, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    return data


def front_speed(run, above=0.8):
    """Where the steep face stands `above` metres over the sea, frame by frame: speed c, place x0 at t = 0, and the first moment the tube is closed"""
    P, X, land = params(run), [], None
    for path in frames(run):
        if header(path)[4] < P["tout"] - 1e-3:  # the very first frame is always written, whatever tout says
            continue
        f = load(path)
        h = f["h"]
        p = f["phi"][:, f["phi"].shape[1] // 2].astype(np.float32)[: int((P["Lx"] - 4) / f["h"])]
        if land is None and tube(p, h, P):
            land = f["t"]
        r = p[:, int((P["d"] - P["oz"] + above) / h)] < 0
        e = (np.nonzero(r[:-1] & ~r[1:])[0] + 1) * h + P["ox"]
        if len(e):
            X.append((f["t"], e[-1] if not X else e[np.argmin(np.abs(e - X[-1][1] - 0.15))]))
    X = np.array(X)
    m = np.abs(X[:, 0] - (land or X[-1, 0])) < 0.7
    c, x0 = np.polyfit(X[m, 0], X[m, 1], 1)
    return dict(c=float(c), x0=float(x0), land=land)


# ---------------------------------------------------------------- a quick look
def sheet(run, out, every=4, x=None, z=None, wide=900):
    from PIL import Image, ImageDraw

    P, ims = params(run), []
    for path in frames(run)[::every]:
        f = load(path)
        h, j = f["h"], f["phi"].shape[1] // 2
        phi, air = f["phi"][:, j].astype(float), f["air"].astype(float).mean(1)
        X, Z = (np.arange(phi.shape[0]) + 0.5) * h + P["ox"], (np.arange(phi.shape[1]) + 0.5) * h + P["oz"]
        a = slice(*np.searchsorted(X, x)) if x else slice(None)
        b = slice(*np.searchsorted(Z, z)) if z else slice(None)
        w = np.clip(0.5 - phi[a, b], 0, 1)[..., None]
        foam = np.clip(air[a, b] * 1.5, 0, 1)[..., None]
        c = np.array([225, 232, 238]) * (1 - w) + w * (np.array([15, 75, 110]) * (1 - foam) + foam * np.array([245, 250, 250]))
        c[Z[b][None] < bed(X[a], P)[:, None]] = [70, 62, 55]
        d = f["drops"]
        if len(d):
            edges = [np.append(X[a] - h / 2, X[a][-1] + h / 2), np.append(Z[b] - h / 2, Z[b][-1] + h / 2)]
            m = np.histogram2d(d[:, 0] + P["ox"], d[:, 2] + P["oz"], bins=edges)[0] / (8 * f["phi"].shape[1])
            m = (1 - np.exp(-14 * m))[..., None]
            c = c * (1 - m) + 252 * m
        im = Image.fromarray(c.transpose(1, 0, 2)[::-1].astype(np.uint8))
        im = im.resize((wide, int(wide * im.height / im.width)), 3)
        ImageDraw.Draw(im).text((6, 4), "t = %.2f s" % f["t"], fill=(200, 30, 60))
        ims.append(im)
    rows = (len(ims) + 1) // 2
    S = Image.new("RGB", (2 * wide + 6, rows * (ims[0].height + 6)), "white")
    for i, im in enumerate(ims):
        S.paste(im, ((i % 2) * (wide + 6), (i // 2) * (im.height + 6)))
    S.save(out)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="what", required=True)
    q = s.add_parser("stats")
    q.add_argument("run", nargs="+")
    q.add_argument("--every", type=int, default=4)
    q = s.add_parser("sheet")
    q.add_argument("run")
    q.add_argument("out")
    q.add_argument("--every", type=int, default=4)
    q.add_argument("--x", type=float, nargs=2)
    q.add_argument("--z", type=float, nargs=2)
    q = s.add_parser("export")
    q.add_argument("run")
    q.add_argument("out")
    q.add_argument("--times", type=float, nargs="+", required=True)
    o = a.parse_args()
    if o.what == "sheet":
        sheet(o.run, o.out, o.every, o.x, o.z)
    elif o.what == "export":
        d = export(o.run, o.times, o.out)
        print("speed %.2f m/s, tube closes at %s s, %d moments" % (d["speed"], d["landing"], len(d["moments"])))
    else:
        for run in o.run:
            P, rows = stats(run)
            v = front_speed(run)
            print("== %s  H=%g A=%g S=%g slope=%g shelf=%g | face runs %.2f m/s, tube closes at %s" % (run, P["H"], P["A"], P["S"], P["slope"], P["shelf"], v["c"], "%.2f s" % v["land"] if v["land"] else "no moment"))
            print("    t  crest over sea  water ahead  pull off reef m/s  rise on face m/s  deepest air | tube: area m2, wide x high m, long/short, lean")
            for r in rows[:: o.every]:
                t = r["tube"]
                print("%5.2f %11.2f %13.2f %14.2f %17.2f %14.2f   | %s" % (r["t"], r["crest"], r["ahead"], r.get("pull", np.nan), r.get("rise", np.nan), r["air_deep"],
                      "%.1f  %.1f x %.1f  %.1f  %.0f" % (t["area"], t["wide"], t["high"], t["long"] / t["short"], t["lean"]) if t else "open"))


if __name__ == "__main__":
    main()
