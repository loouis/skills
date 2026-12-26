"""Measure resolved bright footprints in a matched RGB pair inside one ROI.

This measures the displayed difference, including filter and denoising effects.
It does not count physical bubbles. The command line reads 8-bit images via Pillow.
"""
import argparse
import json
from collections import deque
import numpy as np


def footprints(on, off, box, threshold=24):
    """8-connected components at a positive Rec.709 code-value luma difference."""
    on, off = np.asarray(on), np.asarray(off)
    if (on.shape != off.shape or on.ndim != 3 or on.shape[-1] != 3 or
            on.dtype != np.uint8 or off.dtype != np.uint8):
        raise ValueError("Supply two matched uint8 RGB plates of the same size")
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= on.shape[1] and 0 <= y0 < y1 <= on.shape[0]):
        raise ValueError("Box must be inside the plates, in left top right bottom order")
    if not (0 < threshold <= 255):
        raise ValueError("Use a threshold in (0,255]")
    roi = np.s_[y0:y1, x0:x1]
    red, green, blue = np.moveaxis(on[roi].astype(np.int32) - off[roi], -1, 0)
    # Use exact integer weights so a neutral step at the threshold is included.
    change = 2126 * red + 7152 * green + 722 * blue
    hit = np.pad(change >= threshold * 10000, 1)
    h,w = change.shape
    sizes = []
    cut = 0
    y,x = np.nonzero(hit)
    for i, j in zip(y.tolist(), x.tolist()):
        if not hit[i,j]:
            continue
        queue = deque([(i,j)])
        hit[i,j] = False
        count = 0
        clipped = False
        while queue:
            a,b = queue.popleft()
            count += 1
            clipped |= a in (1,h) or b in (1,w)
            for r in range(a-1,a+2):
                for c in range(b-1,b+2):
                    if hit[r,c]:
                        queue.append((r,c))
                        hit[r,c] = False
        if clipped:
            cut += 1
        else:
            sizes.append(count)
    diam = 2*np.sqrt(np.array(sizes)/np.pi)
    return dict(box=list(box), threshold=threshold, complete=len(sizes),
                touches_border=cut, affected_pixels=len(x),
                positive_coverage=float(len(x)/change.size),
                p90_equivalent_diameter_px=float(np.percentile(diam,90)) if sizes else None,
                largest_area_px=max(sizes, default=0))


def main():
    from PIL import Image
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("on", help="8-bit RGB with only the wake enabled over the control")
    p.add_argument("off", help="8-bit RGB without it")
    p.add_argument("--box", type=int, nargs=4, required=True,
                   metavar=("LEFT","TOP","RIGHT","BOTTOM"))
    p.add_argument("--threshold", type=float, default=24)
    args = p.parse_args()
    with Image.open(args.on) as a, Image.open(args.off) as b:
        print(json.dumps(footprints(a,b,args.box,args.threshold),indent=2))


if __name__ == "__main__":
    main()
