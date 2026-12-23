"""Make the pictures of the public demo from nothing but this package: compile the solver, run the wave, lay it out along the crest, open the tube, draw.

    python3 render_demo.py --output NEW_FOLDER

A few minutes and about 0.4 GB. The original geometry is the simulated water itself; there is no rider, no white water and no Blender in it.
"""
import argparse
import os
import subprocess
import sys
import time

from PIL import Image

import quick_look
from run_wave import HERE

VIEWS = dict(front=((2.6, 9.0, 5.95), (1.4, -4.0, 6.4), 25), inside=((1.7, -4.6, 6.2), (1.95, 4.0, 6.4), 19))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--output", required=True)
    a.add_argument("--run", help="use this finished run instead of making one")
    o = a.parse_args()
    if os.path.isdir(o.output) and os.listdir(o.output):
        sys.exit("%s is not empty." % o.output)
    os.makedirs(o.output, exist_ok=True)
    t = time.time()
    run, field = o.run or os.path.join(o.output, "run"), os.path.join(o.output, "field.npz")
    py = lambda *c: subprocess.run([sys.executable, os.path.join(HERE, c[0])] + list(c[1:]), check=True)
    if not o.run:
        py("run_wave.py", run, "--dx", "0.12", "--crest", "1.92", "--end", "4.2")
    py("peel.py", run, field, "--opened", "--from", "-16", "--to", "16")
    for name, (eye, look, lens) in VIEWS.items():
        big = quick_look.draw(field, eye, look, lens, (1920, 1080))  # drawn larger and made smaller: smooth edges
        big.resize((1280, 720), Image.LANCZOS).save(os.path.join(o.output, name + ".jpg"), quality=90)
    print("done in %.0f s" % (time.time() - t))


if __name__ == "__main__":
    main()
