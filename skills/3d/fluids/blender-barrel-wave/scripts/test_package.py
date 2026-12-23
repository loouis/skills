"""Check the whole package on a tiny wave: compile the solver, run it, and put the result through every helper.

    python3 test_package.py [--keep FOLDER]

Under a minute on a quiet laptop. The wave has 24 cm cells: right for finding broken code, far too coarse to judge a shape. Needs numpy, scipy, Pillow
and a C++17 compiler. Blender is not started; wave_to_blender.py has to be tried by hand.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

import carry
import open_tube
import peel
import ride_path
import wave_frames as wf
from film_clock import Clock
from run_wave import HERE, WAVE, build, solve

FAILED = []


def check(name, ok, says=""):
    print("%s  %-58s %s" % ("ok  " if ok else "FAIL", name, says), flush=True)
    if not ok:
        FAILED.append(name)


def run(*command):
    return subprocess.run([sys.executable] + [str(c) for c in command], capture_output=True, text=True, cwd=HERE)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--keep", help="work in this folder and leave it there")
    o = a.parse_args()
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.abspath(o.keep) if o.keep else tmp
        os.makedirs(d, exist_ok=True)
        program = build(os.path.join(d, "breaker"))
        check("solver compiles", os.path.exists(program), "%.0f s" % (time.time() - t0))

        R = os.path.join(d, "run")
        solve(program, R, **{**WAVE, "dx": 0.24, "Ly": 0.96, "Lx": 84, "Lz": 12, "T": 4.0, "tout": 2.0, "fps": 20, "noise": 0.02, "vel": 1})
        P, rows = wf.stats(R)
        v = wf.front_speed(R)
        check("wave breaks and closes a tube", v["land"] is not None and 2.4 < v["land"] < 3.3, "at %.2f s, about 2.8 with fine cells" % (v["land"] or 0))
        check("speed towards the shore", 5.5 < v["c"] < 8, "%.2f m/s, 6.5 with fine cells" % v["c"])
        n = [float((wf.load(f)["phi"] < 0).mean()) for f in (wf.frames(R)[1], wf.frames(R)[-1])]
        check("water is neither lost nor made", abs(n[1] / n[0] - 1) < 0.04, "%+.1f %% of the volume" % (100 * (n[1] / n[0] - 1)))

        c, p = Clock(), np.array([1.3, -4.0])
        q = c.sea_to_riding(*c.riding_to_sea(*p, 37), 37)
        s = c.scene_to_riding(*c.riding_to_scene(*p, 37), 37)
        check("clock: there and back", np.allclose(q, p) and np.allclose(s, p))
        y = np.linspace(-30, 30, 2001)
        Y = open_tube.tube(1.0, y, 5.5)[1]
        check("opened tube: nothing folds, and there is a way back", (np.diff(Y) > 0).all() and np.allclose(open_tube.back(1.0, Y, 5.5)[1], y, atol=1e-3))

        field = os.path.join(d, "field.npz")
        r = run("peel.py", R, field, "--opened", "--from", -10, "--to", 14)
        G = np.load(field)["G"] if r.returncode == 0 else np.ones((1, 1, 1))
        check("peel.py", r.returncode == 0 and 0.1 < (G < 0).mean() < 0.9, r.stderr[-300:] or r.stdout.strip())
        k = carry.check(R, 300)
        check("carry.py: the same water keeps its address", k["slip"] < 0.02 and k["moved"] > 0.02, "moved %.1f cm, slipped %.2f cm" % (100 * k["moved"], 100 * k["slip"]))
        path, report = ride_path.ride(ride_path.Water(field, R), first=-20, last=60)
        check("ride_path.py", len(path) == 81 and np.isfinite(list(report.values())).all(), "%.1f to %.1f m/s over the water" % (report["slowest"], report["fastest"]))
        look = os.path.join(d, "look.jpg")
        r = run("quick_look.py", field, look, "--size", 320, 180)
        check("quick_look.py", r.returncode == 0 and os.path.exists(look), r.stderr[-300:])

        from PIL import Image
        os.makedirs(os.path.join(d, "slide"), exist_ok=True)
        A = np.random.default_rng(1).integers(0, 255, (45, 100), np.uint8)
        A = np.asarray(Image.fromarray(A).resize((800, 360), 3))
        for f in range(3):
            Image.fromarray(A[:, 20 + 4 * f:660 + 4 * f]).save(os.path.join(d, "slide", "%04d.png" % f))
        r = run("slide_check.py", os.path.join(d, "slide"), "--zone", "all=0.1,0.1,0.9,0.9")
        check("slide_check.py finds a shift of 4 pixels", r.stdout.count("-4,+0") == 2, r.stderr[-300:])
        r = run("guarded_run.py", "--lock", os.path.join(d, "lock"), "--stall", 3, "--", "sleep", 60)
        check("guarded_run.py stops a job that hangs", r.returncode == 124, "exit code %d" % r.returncode)
        r = run("make_charts.py", "--out", os.path.join(d, "charts"))
        import xml.dom.minidom as xml
        done = [f for f in os.listdir(os.path.join(d, "charts"))] if r.returncode == 0 else []
        for f in done:
            xml.parse(os.path.join(d, "charts", f))
        same = done and all(open(os.path.join(d, "charts", f)).read() == open(os.path.join(HERE, "..", "assets", "charts", f)).read() for f in done)
        check("make_charts.py draws the nine charts in assets/charts", len(done) == 9 and same, r.stderr[-300:])
        for f in os.listdir(os.path.join(HERE, "..", "assets", "data")):
            json.load(open(os.path.join(HERE, "..", "assets", "data", f)))
    print("%s in %.0f s" % ("%d checks FAILED" % len(FAILED) if FAILED else "all checks passed", time.time() - t0))
    sys.exit(bool(FAILED))


if __name__ == "__main__":
    main()
