"""Trace direct transmission only as far as each visible point."""
import numpy as np


def to_points(field, lower, h, eye, hits, *, steps_per_cell=2):
    """Midpoint integration through a world-aligned XYZ grid.

    Use this for a few selected world-space mesh hits or landmarks. 'eye'
    and each row of 'hits' are world metres. 'lower' is the location of
    voxel [0,0,0]. Return a fraction per point, without in-scattered light.
    """
    field = np.asarray(field)
    a, eye, hits = (np.asarray(v, dtype=float) for v in (lower, eye, hits))
    if (field.ndim != 3 or min(field.shape) < 2 or a.shape != (3,) or eye.shape != (3,)
            or hits.ndim != 2 or hits.shape[1] != 3
            or not all(np.all(np.isfinite(v)) for v in (field, a, eye, hits, h))
            or np.any(field < 0.) or h <= 0. or not isinstance(steps_per_cell, int)
            or steps_per_cell < 1):
        raise ValueError("Expected a nonnegative XYZ volume and finite world-space inputs")
    shape = np.array(field.shape)
    low, high = a-.5*h, a+(shape-.5)*h
    result = np.ones(len(hits))
    for j, hit in enumerate(hits):
        ray = hit-eye
        length = np.linalg.norm(ray)
        moving = ray != 0.
        if length == 0. or np.any(~moving & ((eye < low) | (eye > high))):
            continue
        p, q = ((edge-eye)[moving] / ray[moving] for edge in (low, high))
        start = max(0., np.minimum(p, q).max())
        end = min(1., np.maximum(p, q).min())
        if start >= end:
            continue
        count = max(1, int(np.ceil((end-start)*length*steps_per_cell / h)))
        s = start + (end-start)*(np.arange(count)+.5)/count
        f = np.clip(((eye-a)+s[:, None]*ray)/h, 0., shape-1)
        corner = np.minimum(f.astype(np.int64), shape-2)
        w = f - corner
        sigma = np.zeros(count)
        for offset in np.ndindex(2, 2, 2):
            weight = np.prod(np.where(offset, w, 1-w), axis=1)
            sigma += weight * field[tuple((corner+offset).T)]
        result[j] = np.exp(-sigma.mean() * (end-start)*length)
    return result
