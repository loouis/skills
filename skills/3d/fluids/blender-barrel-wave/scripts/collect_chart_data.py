"""Make the numbers behind the charts again: run the solver for every wave the charts show, measure it, and write assets/data/*.json.

    python3 collect_chart_data.py --runs FOLDER [--jobs 3] [--threads 3]

FOLDER keeps the runs (about 5 GB); a run that is already there is not made again. All of them together take about 20 minutes on ten cores.
Needs numpy and scipy. Afterwards: python3 make_charts.py
"""
import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
from scipy import ndimage as nd

import peel as P_
import wave_frames as wf
from run_wave import HERE, WAVE, build

DATA = os.path.join(HERE, "..", "assets", "data")
TRY = dict(dx=0.12, Ly=0.48, Lx=84, Lz=12, T=4.8, tout=1.6, fps=20, noise=0.02, flow=0.12)
FINE = dict(dx=0.08, Ly=0.32, Lx=84, Lz=12, fps=20, noise=0.02)
RUNS = dict(
    base=TRY, A0={**TRY, "A": 0}, A06={**TRY, "A": 0.6}, A18={**TRY, "A": 1.8}, S14={**TRY, "S": 14}, S23={**TRY, "S": 23}, H26={**TRY, "H": 2.6}, H30={**TRY, "H": 3.0}, H38={**TRY, "H": 3.8},
    sl03={**TRY, "slope": 0.3}, sl10={**TRY, "slope": 1.0}, sh14={**TRY, "shelf": 1.4}, sh24={**TRY, "shelf": 2.4}, old={**TRY, "H": 3.2, "A": 1.3, "S": 23, "reef0": 46, "slope": 1.0, "shelf": 2.0},
    fine={**FINE, "T": 5.4, "flow": 0.06}, nospray={**FINE, "T": 4.0, "tout": 2.5, "flow": 0.02, "spray": 0})
CREST = ["--dx", "0.12", "--crest", "1.92", "--end", "4.2"]  # the two-stage run behind the peeling wave


def make(program, folder, keys, threads):
    if os.path.exists(os.path.join(folder, "params.txt")):
        return
    os.makedirs(folder)
    with open(os.path.join(folder, "log"), "w") as f:
        subprocess.run([program, folder] + ["%s=%s" % k for k in {**WAVE, **keys}.items()], stdout=f, check=True, env={**os.environ, "BREAKER_THREADS": str(threads)})


def lines(phi, h, x0, P, back, ahead, eps=0.02):
    a = max(0, int((x0 - back - P["ox"]) / h))
    b = min(phi.shape[0], int((x0 + ahead - P["ox"]) / h))
    return [np.round(wf.simplify(l, eps), 2).tolist() for l in wf.outline(np.pad(phi[a:b], 1, constant_values=1.0), h, a * h - h + P["ox"] - x0, P["oz"] - P["d"] - h) if len(l) > 14]


def measure(a):
    """one test wave: when the tube closes, how big it is, and its outline a tenth of a second later"""
    name, folder = a
    P, rows = wf.stats(folder)
    rows = [r for r in rows if r["t"] >= 1.6 - 1e-3]
    v, r2 = wf.front_speed(folder), lambda q: {k: round(float(q[k]), 2) for k in ("area", "wide", "high", "long", "short", "lean")}
    L = v["land"]
    o = dict(name=name, **{k: P[k] for k in ("H", "A", "S", "slope", "shelf", "x0", "reef0")}, closes=L and round(L, 2), speed=round(v["c"], 2),
             lowest_ahead=round(min(r["ahead"] for r in rows), 2), pull=round(max(r["pull"] for r in rows), 2))
    f = [wf.load(p) for p in wf.frames(folder) if wf.header(p)[4] >= 1.6 - 1e-3]
    want = min(f, key=lambda q: abs(q["t"] - (L + 0.1 if L else 3.0)))
    phi = want["phi"][:, want["phi"].shape[1] // 2].astype(np.float32)
    if L:
        T = [r for r in rows if r["tube"] and L - 1e-6 <= r["t"] <= L + 1.0]
        big = max(T, key=lambda r: r["tube"]["area"])
        o.update(tube_first=r2(T[0]["tube"]), tube_largest=r2(big["tube"]), largest_after=round(big["t"] - L, 2), air_deep=round(max(r["air_deep"] for r in rows if r["t"] <= L + 1.5), 2))
    o["x"] = round(v["x0"] + v["c"] * want["t"], 2)
    o["water"] = lines(phi, want["h"], o["x"], P, 9, 9)
    o["reef"] = [[round(float(x), 2), round(float(wf.bed(x + o["x"], P) - P["d"]), 2)] for x in np.linspace(-9, 9, 37)]
    return o


def pushes(folder, t):
    """how the water of the middle slice moves and how hard it is pushed at time t: speed seen from the wave, and acceleration + gravity in g (0 = free fall, 1 = at rest)"""
    P, v = wf.params(folder), wf.front_speed(folder)
    paths = wf.frames(folder)
    k = int(np.argmin([abs(wf.header(p)[4] - t) for p in paths]))
    F = []
    for n in (k - 1, k, k + 1):
        f = wf.load(paths[n])
        phi = f["phi"][:, f["phi"].shape[1] // 2].astype(np.float32)
        s = (v["x0"] + v["c"] * f["t"]) / f["h"]
        uw = wf.flow(folder, n, *phi.shape)[1]
        F.append([nd.shift(q, (-s + 16 / f["h"], 0), order=1, mode="nearest") for q in (phi, *uw)] + [f["t"]])
    h = f["h"]
    u, w, phi = F[1][1] - v["c"], F[1][2], F[1][0]
    out = []
    S = lambda q: nd.gaussian_filter(q, 1.5)
    dt = F[2][3] - F[0][3]
    ax = (S(F[2][1]) - S(F[0][1])) / dt + u * np.gradient(S(u), h, axis=0) + w * np.gradient(S(u), h, axis=1)
    az = (S(F[2][2]) - S(F[0][2])) / dt + u * np.gradient(S(w), h, axis=0) + w * np.gradient(S(w), h, axis=1)
    push = np.hypot(ax, az + 9.81) / 9.81
    deep = nd.binary_erosion(phi < -0.3, iterations=1)
    n = int(round(0.24 / h))
    for i in range(n // 2, min(phi.shape[0], int(26 / h)), n):
        for j in range(n // 2, phi.shape[1], n):
            if deep[i, j] and (j + 0.5) * h > wf.bed((i + 0.5) * h - 16 + v["x0"] + v["c"] * F[1][3], P) + h:
                out.append([round((i + 0.5) * h - 16, 2), round((j + 0.5) * h - P["d"], 2), round(float(u[i, j]), 2), round(float(w[i, j]), 2), round(float(push[i, j]), 2)])
    x0 = v["x0"] + v["c"] * F[1][3]
    raw = wf.load(paths[k])
    return dict(t=round(F[1][3], 2), after_landing=round(F[1][3] - v["land"], 2), c=round(v["c"], 2), field=out, water=lines(raw["phi"][:, raw["phi"].shape[1] // 2].astype(np.float32), h, x0, P, 12, 10),
                reef=[[round(float(x), 2), round(float(wf.bed(x + x0, P) - P["d"]), 2)] for x in np.linspace(-12, 10, 45)])


def landing(runs):
    """the landing with and without spray, and with the false hollow taken away by peel.py"""
    out = []
    for after in (0.6, 1.1):
        for name in ("nospray", "fine"):
            folder = os.path.join(runs, name)
            P, v = wf.params(folder), wf.front_speed(folder)
            f = wf.load(min(wf.frames(folder), key=lambda q: abs(wf.header(q)[4] - (v["land"] + after))))
            x0 = v["x0"] + v["c"] * f["t"]
            d = f["drops"]
            d = d[np.abs(d[:, 0] - x0) < 9][:: max(1, len(d) // 800)]
            out.append(dict(name=name, after=round(f["t"] - v["land"], 2), water=lines(f["phi"][:, f["phi"].shape[1] // 2].astype(np.float32), f["h"], x0, P, 9, 9), drops=np.round(np.c_[d[:, 0] - x0, d[:, 2] - P["d"]], 2).tolist()))
        V = 7.0
        d = P_.peel(folder, V=V, ya=-after * V - 1.5, yb=1.5)
        j = int(np.argmin(np.abs(d["y"] + after * V)))
        h = d["x"][1] - d["x"][0]
        out.append(dict(name="peeled", after=after, water=[np.round(wf.simplify(l, 0.02), 2).tolist() for l in wf.outline(np.pad(d["G"][:, j].astype(np.float32), 1, constant_values=1.0), h, d["x"][0] - 1.5 * h, d["z"][0] - 1.5 * h - P["d"]) if len(l) > 14], drops=[]))
    return out


def crest(folder):
    """the peeling wave as a row of slices, in the simulated shape and in the opened one"""
    out = {}
    d = P_.peel(folder, ya=-14.0, yb=14.0)
    flat = dict(d=5.5, reef0=1e6, slope=0.0, shelf=0.0, ox=-26.0, oz=0.0)
    for key, opened in (("simulated", False), ("opened", True)):
        rows = []
        for j in range(0, len(d["y"]), 5):
            L = wf.outline(np.pad(d["G"][:, j].astype(np.float32), 1, constant_values=1.0), 0.12, d["x"][0] - 0.18, d["z"][0] - 0.18)
            keep = [np.asarray(wf.simplify(l, 0.025)) for l in L if len(l) > 14]
            y = float(d["y"][j])
            q = d["G"][:, j].astype(np.float32)
            q[:, :10] = -0.45  # below the reef there is nothing to measure
            t = wf.tube(q, 0.12, flat)
            size = [round(t["wide"] * (1.5 if opened else 1), 2), round(t["high"] * (1.15 if opened else 1), 2)] if t else None
            if opened:
                keep = [np.stack(P_.open_tube.tube(l[:, 0], 0, l[:, 1])[::2], 1) for l in keep]
                y = float(P_.open_tube.tube(1, y, 0)[1])
            rows.append(dict(y=round(y, 2), tube=size, water=[np.round(np.c_[l[:, 0], l[:, 1] - 5.5], 2).tolist() for l in keep]))
        out[key] = rows
    d, size = P_.peel(folder, ya=-6.0, yb=1.0, dy=0.05), []
    for j in range(0, len(d["y"]), 2):
        q = d["G"][:, j].astype(np.float32)
        q[:, :10] = -0.45
        t = wf.tube(q, 0.12, flat)
        size.append((float(d["y"][j]), t and t["wide"], t and t["high"]))
    out["sizes"] = dict(simulated=[(round(y, 2), a and round(a, 2), b and round(b, 2)) for y, a, b in size],
                        opened=[(round(float(P_.open_tube.tube(1, y, 0)[1]), 2), a and round(a * 1.5, 2), b and round(b * 1.15, 2)) for y, a, b in size])
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--runs", required=True)
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--threads", type=int, default=3)
    o = a.parse_args()
    os.makedirs(o.runs, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    program = build(os.path.join(o.runs, "breaker"))
    path = lambda n: os.path.join(o.runs, n)
    with ThreadPoolExecutor(o.jobs) as pool:
        list(pool.map(lambda n: make(program, path(n), RUNS[n], o.threads), RUNS))
    if not os.path.exists(path("crest")):
        subprocess.run([sys.executable, os.path.join(HERE, "run_wave.py"), path("crest"), "--program", program] + CREST, check=True)
    save = lambda name, d: json.dump(d, open(os.path.join(DATA, name + ".json"), "w"), separators=(",", ":"))
    with ProcessPoolExecutor(4) as pool:
        save("settings", list(pool.map(measure, [(n, path(n)) for n in RUNS if RUNS[n].get("dx") == 0.12])))
    s = wf.export(path("fine"), [0.4, 1.4, 2.0, 2.4, 2.8, 3.2, 3.6, 4.2], os.path.join(DATA, "stages.json"))
    for m in s["moments"]:
        m.pop("flow", None)
    save("stages", s)
    save("flow", pushes(path("fine"), s["landing"] + 0.1))
    save("landing", landing(o.runs))
    save("crest", crest(path("crest")))
    for f in sorted(os.listdir(DATA)):
        print(f, os.path.getsize(os.path.join(DATA, f)) // 1000, "kB")


if __name__ == "__main__":
    main()
