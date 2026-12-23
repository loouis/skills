"""Run the wave in two stages, so the slow part is only the crash.

    python3 run_wave.py OUT                          the wave this skill was written with, 0.06 m cells, 3.84 m of crest (about half an hour on a busy laptop)
    python3 run_wave.py OUT --dx 0.12 --crest 1.92   a quick look at the same wave
    python3 run_wave.py OUT --slice --dx 0.12        one thin slice from start to end, to try out settings (about two minutes)
    python3 run_wave.py OUT --set H=3.0 slope=0.4    change the wave

Stage 1 is a thin slice of the run-up, which is the same everywhere along the crest. Stage 2 cuts out the part where the wave breaks, repeats it along the
crest and makes it slightly uneven, so the lip gets a torn edge. OUT must be a new or empty folder. A 0.06 m run with speeds saved writes about 6 GB.
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WAVE = dict(H=3.4, A=1.2, S=18, kt=0.16, x0=18, reef0=41, slope=0.6, shelf=1.8, cfl=1)


def build(to):
    """compile breaker.cpp unless `to` is newer; returns the program"""
    src = os.path.join(HERE, "breaker.cpp")
    if os.path.exists(to) and os.path.getmtime(to) > os.path.getmtime(src):
        return to
    cxx = os.environ.get("CXX") or shutil.which("c++") or shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        sys.exit("No C++ compiler found. Install one, or set CXX.")
    native = "-mcpu=native" if platform.machine() in ("arm64", "aarch64") else "-march=native"
    subprocess.run([cxx, "-O3", "-ffast-math", native, "-std=c++17", "-pthread", src, "-o", to], check=True)
    return to


def solve(program, out, log="log.txt", **keys):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, log), "w") as f:
        r = subprocess.run([program, out] + ["%s=%s" % k for k in keys.items()], stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit("The solver stopped. Read %s" % os.path.join(out, log))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("out")
    a.add_argument("--dx", type=float, default=0.06, help="cell size in metres")
    a.add_argument("--crest", type=float, default=3.84, help="metres along the crest")
    a.add_argument("--end", type=float, default=4.4, help="last moment, seconds")
    a.add_argument("--fps", type=float, default=30)
    a.add_argument("--slice", action="store_true", help="one thin slice, from the calm start to --end")
    a.add_argument("--program", help="where to keep the compiled solver (default: a temporary folder)")
    a.add_argument("--set", nargs="*", default=[], metavar="KEY=VALUE")
    o = a.parse_args()
    if os.path.isdir(o.out) and os.listdir(o.out):
        sys.exit("%s is not empty." % o.out)
    wave = dict(WAVE)
    wave.update(k.split("=", 1) for k in o.set)
    with tempfile.TemporaryDirectory() as tmp:
        program = build(o.program or os.path.join(tmp, "breaker"))
        thin = dict(dx=o.dx, Ly="%.6g" % (4 * o.dx), Lx=84, Lz=12)
        if o.slice:
            solve(program, o.out, **{**thin, "T": o.end, "fps": o.fps, "noise": 0.02, "flow": 0.12, **wave})
        else:
            pre = os.path.join(o.out, "run-up")
            solve(program, pre, **{**thin, "T": 1.45, "tout": 1.4, "tdump": 1.4, "noise": 0, **wave})
            cut = dict(load=os.path.join(pre, "dump.bin"), dx=o.dx, Ly=o.crest, ox=26, oz=0, Lx=40, Lz=9.6, T=o.end, tout=1.8, fps=o.fps, vel=1, seedv=0.6, shed=0.5)
            solve(program, o.out, **{**cut, **wave})
            shutil.rmtree(pre)
    print(open(os.path.join(o.out, "log.txt")).read().strip().splitlines()[-1])


if __name__ == "__main__":
    main()
