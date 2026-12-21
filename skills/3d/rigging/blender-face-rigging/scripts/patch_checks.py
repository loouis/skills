"""Inspect a local corrective on matching evaluated surfaces. Requires NumPy."""
import math
import numpy as np


def _norm(v):
    return np.linalg.norm(v, axis=-1)


def _points(source):
    array = np.asarray(source)
    if (array.dtype.kind not in "iuf" or array.ndim != 2 or array.shape[1] != 3
            or len(array) < 3 or not np.isfinite(array).all()):
        raise ValueError("Expected finite XYZ vertices")
    return array.astype(np.float64, copy=False)


def fixed_probes(before, after, indices, tolerance=0.):
    """Locate movement of points used by unrelated measurements on the same mesh."""
    a, b = _points(before), _points(after)
    ids = np.asarray(indices)
    if (a.shape != b.shape or ids.ndim != 1 or not len(ids)
            or ids.dtype.kind not in "iu" or ids.min() < 0 or ids.max() >= len(a)):
        raise ValueError("Check the paired surfaces and probe indices")
    if type(tolerance) not in (float, int) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Use a finite non-negative tolerance in mesh units")
    shift = _norm(a[ids]-b[ids])
    if not np.isfinite(shift).all():
        raise ValueError("Unresolved probe displacement")
    return dict(moved=ids[shift>tolerance].tolist(), peak=float(shift.max()))


def split_offsets(baseline, offsets, splits, *, max_aspect, protected=()):
    """Propose new deltas for reviewed (left, middle, right) edge splits.

    max_aspect limits altitude / base length in the supplied 3D metric.
    Return a copy. Never write keys or project the mesh itself onto the edge.
    """
    p, d = _points(baseline), _points(offsets)
    ids, locks = np.asarray(splits), np.asarray(protected)
    if (p.shape != d.shape or ids.ndim != 2 or ids.shape[1] != 3 or not len(ids)
            or ids.dtype.kind not in "iu" or ids.min() < 0 or ids.max() >= len(p)):
        raise ValueError("Use matching XYZ arrays and valid split triples")
    if (locks.ndim != 1 or (locks.size and
            (locks.dtype.kind not in "iu" or locks.min() < 0 or locks.max() >= len(p)))):
        raise ValueError("Check the protected indices")
    if type(max_aspect) not in (float, int) or not 0 < max_aspect < 1:
        raise ValueError("Choose an altitude/base limit between zero and one")
    left, mid, right = ids.T
    if (len(np.unique(mid)) != len(mid) or np.isin(mid, ids[:, [0, 2]]).any()
            or (locks.size and np.isin(mid, locks).any())):
        raise ValueError("Conflicting, chained or protected middle vertices")
    with np.errstate(all="ignore"):
        axis = p[right] - p[left]
        arm = p[mid] - p[left]
        squared = np.sum(axis*axis, axis=1)
        fraction = np.sum(arm*axis, axis=1) / squared
        aspect = _norm(np.cross(axis, arm)) / squared
        valid = ((fraction > 0) & (fraction < 1) & (aspect > 1e-12)
                 & (aspect <= max_aspect))
        if not valid.all():
            raise ValueError(f"Check the geometry of split {int(np.flatnonzero(~valid)[0])}")
        t = fraction[:, None]
        result = d.copy()
        result[mid] = (1-t)*d[left] + t*d[right]
    if not np.isfinite(result).all():
        raise ValueError("Unresolved offset")
    return result


def patch(before, after, triangles):
    """Compare the same pose with a corrective off and on. Triangles are fixed."""
    a, b = _points(before), _points(after)
    t = np.asarray(triangles)
    if a.shape != b.shape:
        raise ValueError("Vertex counts must match")
    if (t.ndim != 2 or t.shape[1] != 3 or not len(t) or t.dtype.kind not in 'iu'
            or t.min() < 0 or t.max() >= len(a)):
        raise ValueError("Expected nonempty triangles with valid vertex indices")
    with np.errstate(all="ignore"):
        # Make the longest edge the base, preserving winding.
        xyz = a[t]
        lengths = _norm(np.roll(xyz, -1, axis=1) - xyz)
        order = (lengths.argmax(axis=1)[:, None] + np.arange(3)) % 3
        ordered = np.take_along_axis(t, order, axis=1)

        def edges(v):
            p, q, r = v[ordered].transpose(1, 0, 2)
            return q-p, r-p

        u, v = edges(a)
        x, y = edges(b)
        base = _norm(u)
        n0, n1 = np.cross(u, v), np.cross(x, y)
        area, updated = _norm(n0), _norm(n1)
        bad = ~np.isfinite(area) | (area <= 1e-12*base**2)
        if bad.any():
            raise ValueError(f"Unresolved baseline triangle {int(np.flatnonzero(bad)[0])}")

        # Express the displacement derivative along two orthogonal unit tangents.
        along = (x-u) / base[:, None]
        projection = (v*(u/base[:, None])).sum(1)
        height = area / base
        across = ((y-v) - along*projection[:, None]) / height[:, None]
        slope = np.hypot(_norm(along), _norm(across))
        ratio = updated / area
        collapsed = ratio <= 1e-12
        cosine = ((n0/area[:, None]) * (n1/np.where(collapsed, 1., updated)[:, None])).sum(1)
        cosine = np.where(collapsed, 0., np.clip(cosine, -1., 1.))
        if not np.isfinite([slope, ratio, cosine]).all():
            raise ValueError("Unresolved surface calculation")

    def extreme(values, pick):
        i = int(pick(values))
        return dict(value=float(values[i]), triangle=i, vertices=t[i].tolist())

    return dict(count=len(t), collapsed=int(collapsed.sum()),
                turned=int(((cosine <= 0) & ~collapsed).sum()),
                min_cosine=extreme(cosine, np.argmin),
                min_area_ratio=extreme(ratio, np.argmin),
                max_area_ratio=extreme(ratio, np.argmax),
                max_gradient=extreme(slope, np.argmax))


def motion(samples, triangles):
    """Stream (frame, uncorrected, corrected) poses. Keep the worst samples for review."""
    previous = None
    report = dict(samples=0, collapsed=0, turned=0)
    for frame, before, after in samples:
        if (type(frame) not in (int, float) or not math.isfinite(frame)
                or (previous is not None and frame <= previous)):
            raise ValueError("Use increasing frame times")
        previous = frame
        if not report["samples"]:
            n = len(before)
            triangles = np.array(triangles, copy=True)
        if len(before) != n:
            raise ValueError("Vertex count changed between poses")
        row = patch(before, after, triangles)
        report["samples"] += 1
        for key in ("collapsed", "turned"):
            report[key] += row[key]
        for key in ("min_cosine", "min_area_ratio", "max_area_ratio", "max_gradient"):
            sign = 1 if key.startswith("max_") else -1
            if key not in report or sign*(row[key]["value"]-report[key]["value"]) > 0:
                report[key] = dict(frame=frame, **row[key])
    if report["samples"] < 3:
        raise ValueError("Supply at least three poses, including a transition")
    return report
