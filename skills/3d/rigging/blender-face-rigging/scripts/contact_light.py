"""Measure the visible weight of one crease or colour on a rigid surface.

These diagnostics need NumPy and registered display samples. They do not infer
geometry or correspondence from image brightness. Outputs use zero-based indices.
"""
from numbers import Real

import numpy as np


def _samples(values):
    x = np.asarray(values)
    if (x.dtype.kind not in "iuf" or not x.size or not np.isfinite(x).all()
            or x.min() < 0 or x.max() > 255):
        raise ValueError("Expected nonempty finite display samples in [0, 255]")
    return x.astype(np.float64, copy=False)


def _real(x):
    return isinstance(x, Real) and not isinstance(x, bool) and np.isfinite(float(x))


def crease_weight(luma, *, dark, light, pitch=1.0):
    """Profile a single line across an ordered sequence of normal strips.

    Each row crosses the seam from the same side. Use equally spaced taps and
    a common normal pitch in pixels. Reference dark and light levels are fixed
    across all strips. The integral of the clipped darkness is an equivalent
    width in pixels. It measures both thickness and contrast. The centre is
    the weighted mean offset from the strip midpoint, or None for no signal.
    A dark endpoint warns that the strip may be truncated or contaminated.
    """
    values = _samples(luma)
    if values.ndim != 2 or values.shape[0] < 2 or values.shape[1] < 3:
        raise ValueError("Expected at least two equal strips of three or more taps")
    if not (_real(dark) and _real(light) and 0 <= dark < light <= 255):
        raise ValueError("Use ordered dark and light anchors in [0, 255]")
    if not _real(pitch) or pitch <= 0:
        raise ValueError("Expected a positive sampling pitch")
    span = float(light) - float(dark)
    darkness = (float(light) - np.clip(values, dark, light)) / span
    mass = darkness.sum(axis=1)
    pos = np.arange(values.shape[1]) - (values.shape[1] - 1) / 2.0
    width = mass * float(pitch)
    moment = (darkness @ pos) * float(pitch)
    step = np.diff(width)
    i = int(np.abs(step).argmax())
    return {
        "width_px": width.tolist(),
        "centre_px": [float(a / b) if b > 0 else None for a, b in zip(moment, mass)],
        "edge_signal": (darkness[:, (0, -1)] > 0).any(axis=1).tolist(),
        "largest_step": {"between": [i, i + 1], "change_px": float(step[i])},
    }


def band_errors(reference, candidate, labels, *, reference_visible, candidate_visible):
    """Compare registered RGB triplets grouped by labeled surface regions.

    labels is a nonempty integer patch or list of stations. Zero is background.
    The two boolean masks mark unambiguous interiors at corresponding points.
    Include the same labels even when part of the surface is hidden in a pose.
    The signed difference is candidate minus reference in display units.
    """
    ids = np.asarray(labels)
    if (ids.ndim not in (1, 2) or not ids.size or ids.dtype.kind not in "iu"
            or ids.min() < 0 or not ids.any()):
        raise ValueError("Use one or more positive integer labels, with 0 for background")
    a, b = _samples(reference), _samples(candidate)
    if a.shape != ids.shape + (3,) or b.shape != a.shape:
        raise ValueError("Each labeled location must have an RGB triplet in both inputs")
    va, vb = np.asarray(reference_visible), np.asarray(candidate_visible)
    if any(m.dtype.kind != "b" or m.shape != ids.shape for m in (va, vb)):
        raise ValueError("Supply both boolean visibility masks on the label grid")
    delta = b - a

    def region(mask):
        common = mask & va & vb
        used = delta[common]
        return {
            "locations": int(mask.sum()),
            "reference": int((mask & va).sum()),
            "candidate": int((mask & vb).sum()),
            "matched": len(used),
            "bias_rgb": used.mean(axis=0).tolist() if len(used) else None,
            "mae_rgb": np.abs(used).mean(axis=0).tolist() if len(used) else None,
        }

    return {"total": region(ids > 0),
            "bands": {int(j): region(ids == j) for j in np.unique(ids) if j > 0}}
