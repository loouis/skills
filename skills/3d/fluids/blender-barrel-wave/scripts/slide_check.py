"""Does something slide that should stand still? Measures how parts of the picture move from one frame to the next.

    python3 slide_check.py FRAMES_DIR --zone sea=0.06,0.70,0.47,0.97 --zone lip=0.39,0.11,0.75,0.39

A zone is left, top, right, bottom, from 0 to 1. For each pair of neighbouring frames it prints the shift in pixels and how alike the two patches are after
that shift (1 = the same). With a floating camera, the near sea and its foam must stay put, and lip and landing water must move alike. When they do not, two
frames of reference were mixed up: see references/motion-and-camera.md. Needs numpy and Pillow.
"""
import argparse
import glob
import os

import numpy as np


def shift(a, b, m=16):
    """whole-pixel shift from a to b (phase correlation) and the likeness after it"""
    p, q = a - a.mean(), b - b.mean()
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    F = np.conj(np.fft.rfft2(p * w)) * np.fft.rfft2(q * w)
    F /= np.abs(F) + 1e-3 * np.abs(F).max() + 1e-12
    c = np.roll(np.fft.irfft2(F, a.shape), (m, m), (0, 1))[:2 * m + 1, :2 * m + 1]
    dy, dx = (int(v) - m for v in np.unravel_index(c.argmax(), c.shape))
    A = a[m:-m, m:-m]
    B = b[m + dy:b.shape[0] - m + dy, m + dx:b.shape[1] - m + dx]
    return dx, dy, float(np.corrcoef(A.ravel(), B.ravel())[0, 1])


def main():
    from PIL import Image

    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder")
    a.add_argument("--zone", action="append", required=True, metavar="NAME=l,t,r,b")
    a.add_argument("--pattern", default="*.png")
    o = a.parse_args()
    files = sorted(glob.glob(os.path.join(o.folder, o.pattern)))
    zones = {k: [float(v) for v in b.split(",")] for k, b in (z.split("=") for z in o.zone)}
    read = lambda f: np.asarray(Image.open(f).convert("L"), np.float32)
    last = read(files[0])
    for f in files[1:]:
        now, row = read(f), []
        H, W = now.shape
        for name, (l, t, r, b) in zones.items():
            s = (slice(int(t * H), int(b * H)), slice(int(l * W), int(r * W)))
            row.append("%s %+d,%+d (%.2f)" % ((name,) + shift(last[s], now[s])))
        print(os.path.basename(f), "  ".join(row))
        last = now


if __name__ == "__main__":
    main()
