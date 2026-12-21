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


def fixed_swatch(rgb, mask, centre, *, width, height, guard=1):
    """Read a fixed footprint only when the entire patch belongs to one surface.

    Pass a zero-based integer (x, y) in the registered exposure. Width and
    height count pixels and are odd. The guard expands the required visible
    area on every side but is excluded from the mean. Never snap to a
    different piece of clay as a feature disappears behind its neighbour.
    """
    m = np.asarray(mask)
    if m.ndim != 2 or m.dtype.kind != "b" or not m.size:
        raise ValueError("Expected a nonempty rectangular boolean coverage map")
    im = _colour(rgb, m.shape + (3,))
    point = np.asarray(centre, dtype=object)
    if (point.shape != (2,) or any(
            isinstance(n, bool) or not isinstance(n, Integral)
            for n in (*point, width, height, guard))):
        raise ValueError("Use an integer pixel pair, dimensions and margin")
    x, y = map(int, point)
    w, h, g = map(int, (width, height, guard))
    if w < 1 or h < 1 or w % 2 == 0 or h % 2 == 0 or g < 0:
        raise ValueError("Use positive odd dimensions and a nonnegative margin")
    left, top = x - w // 2, y - h // 2
    right, bottom = left + w, top + h
    out = dict(centre=[x, y], samples=w*h, visible=None, mean_rgb=None)
    if left < 0 or top < 0 or right > m.shape[1] or bottom > m.shape[0]:
        return dict(out, state="outside")
    count = int(m[top:bottom, left:right].sum())
    out["visible"] = count
    if count != w*h:
        return dict(out, state="partial" if count else "covered")
    if (left < g or top < g or right+g > m.shape[1] or bottom+g > m.shape[0]
            or not m[top-g:bottom+g, left-g:right+g].all()):
        return dict(out, state="margin")
    out["mean_rgb"] = im[top:bottom, left:right].mean(
        axis=(0, 1), dtype=np.float64).tolist()
    return dict(out, state="measured")


def contact_profile(samples, *, threshold):
    """Find a second shadow along a single visible strip, from seam outwards.

    Supply display luma in 0 to 255 units. The first sample is the seam.
    Stop at the first outer plane, material boundary or missing sample.
    The result indexes the supplied profile, with zero at the seam.
    """
    x = np.asarray(samples)
    level = np.asarray(threshold)
    if (level.ndim or level.dtype.kind not in "iuf" or
            not np.isfinite(level) or not 0 < float(level) <= 255):
        raise ValueError("Use a positive contrast threshold at most 255")
    if (x.ndim != 1 or x.dtype.kind not in "iuf" or
            not np.isfinite(x).all() or np.any(x < 0) or np.any(x > 255)):
        raise ValueError("Use one finite display luma profile in 0 to 255 units")
    result = dict(state="short", count=int(x.size), contrast=None,
                  ridge=None, trough=None, recovery=None, flagged=None)
    if x.size < 4:
        return result

    # A dark edge alone cannot qualify. Require a rise from contact, a
    # drop from the intervening ridge and a recovery on the outer side.
    x = x.astype(np.float64, copy=False)
    high = np.maximum.accumulate(x)
    outer = np.maximum.accumulate(x[::-1])[::-1]
    strength = np.maximum(0, np.minimum(
        high - x[0], np.minimum(high - x, outer - x),
    ))
    j = int(np.argmax(strength))
    contrast = float(strength[j])
    result.update(state="measured", contrast=contrast,
                  flagged=contrast >= float(level))
    if contrast > 0:
        result.update(ridge=int(np.argmax(x[:j])), trough=j,
                      recovery=j+1+int(np.argmax(x[j+1:])))
    return result
