"""Measure visible pigment in one decoded exposure. Requires NumPy.

An independent, registered coverage map defines the sampling region. Keep the
shaded underside of a rigid part in its own label if it is meant to be dark.
"""
from numbers import Integral

import numpy as np


def _colour(value, shape):
    a = np.asarray(value)
    if (a.shape != shape or a.dtype.kind not in "iuf" or
            not np.isfinite(a).all() or np.any(a < 0) or np.any(a > 255)):
        raise ValueError("Expected finite RGB values in 0 to 255 units")
    return a.astype(np.float32, copy=False)


def visible_colour(rgb, mask, *, ceiling, drop, guard=1):
    """Report a dark interior, dark specks and the full coverage separately.

    ceiling is an inclusive per-channel RGB triple. drop is the required local
    luminance difference in display code values. An outer ring at least one
    pixel wide is always excluded, including around holes and at crop edges.
    A wider guard uses the square neighbourhood of that radius. A local dip
    always uses the eight immediate same-surface neighbours. Pass one cropped
    exposure per call. Coordinates are zero-based, relative to the crop.
    """
    m = np.asarray(mask)
    if (m.ndim != 2 or m.dtype.kind != "b" or not m.size):
        raise ValueError("Expected a nonempty rectangular boolean coverage map")
    im = _colour(rgb, m.shape + (3,))
    dark_limit = _colour(ceiling, (3,))
    if (isinstance(guard, bool) or not isinstance(guard, Integral) or guard < 1):
        raise ValueError("guard must be a positive integer")
    d = np.asarray(drop)
    if (d.ndim or d.dtype.kind not in "iuf" or not np.isfinite(d)
            or not 0 < float(d) <= 255):
        raise ValueError("drop must be a positive code difference at most 255")
    visible = int(m.sum())
    out = dict(visible=visible, interior=0, edge=visible,
               dark=None, dips=None, min_rgb=None, peak_drop=None, peak_xy=None,
               state="edge" if visible else "hidden")
    if not visible or 2 * int(guard) >= min(m.shape):
        return out

    # Erode with a square kernel via summed areas, using bounded memory.
    g = int(guard)
    k = 2 * g + 1
    s = np.pad(m, ((1, 0), (1, 0))).cumsum(0, dtype=np.int64).cumsum(1)
    count = s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]
    y, x = np.nonzero(count == k * k)
    if not len(x):
        return out
    y += g
    x += g
    pix = im[y, x]
    luma = im @ np.array([.2126, .7152, .0722], dtype=np.float32)
    neighbours = [luma[y + v, x + u] for v in (-1, 0, 1)
                  for u in (-1, 0, 1) if u or v]
    difference = np.maximum(0, np.median(np.stack(neighbours), 0) - luma[y, x])
    peak = int(np.argmax(difference))
    out.update(state="measured", interior=len(x), edge=visible - len(x),
               dark=int(np.all(pix <= dark_limit, axis=1).sum()),
               dips=int((difference >= float(d)).sum()),
               min_rgb=pix.min(0).tolist(), peak_drop=float(difference[peak]))
    if difference[peak] > 0:
        out["peak_xy"] = [int(x[peak]), int(y[peak])]
    return out
