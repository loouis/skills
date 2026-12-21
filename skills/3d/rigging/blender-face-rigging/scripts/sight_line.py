"""Test a straight, continuous sight line on a projected opaque mesh.

Input coordinates are image x, image y, positive axial camera depth. Keep
both triangle windings. Use small local candidate sets, including all possible
occluders. This is a diagnostic for one segment, not a full rasterizer.
"""
from fractions import Fraction
from itertools import combinations
import numpy as np


def _inputs(points, shape, label):
    """Normalize once to binary64. Do exact arithmetic only on candidates."""
    a = np.asarray(points)
    if a.dtype.kind not in "fiu" or a.shape != shape:
        raise ValueError(f"{label} needs finite numeric values of shape {shape}")
    a = a.astype(np.float64, copy=False)
    if not np.isfinite(a).all():
        raise ValueError(f"{label} must be finite")
    return a


def _fraction(value):
    return Fraction.from_float(float(value))


def _orient(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _clip(lo, hi, start, end):
    """Intersect a closed interval with a linear nonnegative constraint."""
    if start < 0 and end < 0:
        return 1, 0
    if start < 0:
        lo = max(lo, -start / (end - start))
    if end < 0:
        hi = min(hi, start / (start - end))
    return lo, hi


def _planes(triangles, ends, name, near, far, key):
    faces = np.asarray(triangles)
    if faces.shape == (0,):
        return [], 0
    if faces.ndim != 3:
        raise ValueError(f"{name} must be a sequence of three-vertex triangles")
    faces = _inputs(faces, (len(faces), 3, 3), name)
    if (faces[:, :, 2] <= 0).any():
        raise ValueError("clip geometry in front of the camera before projecting")
    xy = faces[:, :, :2]
    selected = ((xy.min(1) <= ends.max(0)) & (xy.max(1) >= ends.min(0))).all(1)
    planes, edge_on = [], 0
    points = [tuple(map(_fraction, p)) for p in ends]
    for index in np.flatnonzero(selected):
        tri = [tuple(map(_fraction, p)) for p in faces[index]]
        det = _orient(*tri)
        if det == 0:
            edge_on += 1
            continue
        low, high = Fraction(0), Fraction(1)
        values = [Fraction(0), Fraction(0)]
        for j, (_, _, z) in enumerate(tri):
            a, b = tri[(j+1) % 3], tri[(j+2) % 3]
            u, v = (_orient(a, b, p) / det for p in points)
            low, high = _clip(low, high, u, v)
            if high < low:
                break
            values[0] += u * key(z)
            values[1] += v * key(z)
        if high < low:
            continue
        left, right = values
        low, high = _clip(low, high, key(near)-left, key(near)-right)
        if far is not None:
            low, high = _clip(low, high, left-key(far), right-key(far))
        if low <= high:
            planes.append((low, high, left, right-left, name, int(index)))
    return planes, edge_on


def _breaks(planes, ratio):
    """Split at every triangle edge, relative tolerance limit and depth tie."""
    cuts = {Fraction(0), Fraction(1)}
    for lo, hi, *_ in planes:
        cuts.update((lo, hi))
    for p, q in combinations(planes, 2):
        lo, hi = max(p[0], q[0]), min(p[1], q[1])
        if hi <= lo:
            continue
        factors = (1,) if p[4] == q[4] or ratio == 1 else (1, ratio, 1/ratio)
        for k in factors:
            delta = p[3] - k*q[3]
            if delta:
                crossing = (k*q[2] - p[2]) / delta
                if lo < crossing < hi:
                    cuts.add(crossing)
    return sorted(cuts)


def _front(planes, t):
    return max(((v + t*s, index) for lo, hi, v, s, _, index in planes
                if lo <= t <= hi), default=None)


def sight_line(start, end, target, occluders, *, projection, near,
               far=None, relative_tolerance=1e-7):
    """Check that every point of a line segment sees the target first.

    Supply Nx3x3 arrays in a single pixel coordinate system. Depth is positive
    distance along the view axis, never radial range or a normalized z buffer.
    'perspective' interpolates reciprocal depth. 'orthographic' interpolates
    depth. The near and optional far planes use the same units. All supplied
    vertices must be in front of the camera. Preclip any eye-plane crossing.

    Overlapping surfaces within relative_tolerance of each other are ambiguous.
    A failed line cannot establish disconnection. Test another path or inspect
    in 3D. Zero projected area contributes no filled surface and is counted.
    """
    if projection not in ("perspective", "orthographic"):
        raise ValueError("choose orthographic or perspective projection")
    ends = _inputs([start, end], (2, 2), "endpoints")
    if np.array_equal(*ends):
        raise ValueError("use two distinct sample locations")
    params = _inputs([near, relative_tolerance], (2,), "near and tolerance")
    near, tol = map(_fraction, params)
    if near <= 0 or tol < 0 or tol >= 1:
        raise ValueError("require a positive near plane and tolerance in [0, 1)")
    if far is not None:
        far = _fraction(_inputs([far], (1,), "far")[0])
        if far <= near:
            raise ValueError("far must exceed near")
    key = (lambda z: 1/z) if projection == "perspective" else (lambda z: -z)
    eye, ignored = _planes(target, ends, "target", near, far, key)
    other, extra = _planes(occluders, ends, "occluders", near, far, key)
    ratio = 1 + tol
    cuts = _breaks(eye + other, ratio)
    counts = dict(clear=0, missing=0, tie=0, covered=0)
    first = None
    start_state = end_state = None
    # Check closed endpoints as well as one interior point in every interval.
    # None of the ordering or tolerance inequalities can change inside a span.
    for i, point in enumerate(cuts):
        probes = [(point, "boundary")]
        if i+1 < len(cuts):
            probes.append(((point + cuts[i+1])/2, "interior"))
        for t, kind in probes:
            a, b = _front(eye, t), _front(other, t)
            state = "clear"
            if a is None:
                state = "missing"
            elif b is not None:
                za, zb = key(a[0]), key(b[0])
                if za > ratio * zb:
                    state = "covered"
                elif zb <= ratio * za:
                    state = "tie"
            if t == 0:
                start_state = state
            if t == 1:
                end_state = state
            counts[state] += 1
            if state != "clear" and first is None:
                first = dict(state=state, sample=kind, parameter=float(t),
                             point=((1-float(t))*ends[0] + float(t)*ends[1]).tolist(),
                             target_face=a[1] if a else None,
                             occluder_face=b[1] if b else None)
    return dict(clear=first is None, first_issue=first, samples=counts,
                start_state=start_state, end_state=end_state,
                intervals=len(cuts)-1, zero_area_candidates=ignored+extra)


def trace_opening(path, target, occluders, *, projection, near, far=None,
                  relative_tolerance=1e-7, box=None):
    """Check a proposed path between two visible samples at one instant.

    The path can bend. A failed segment alone is inconclusive. Optionally
    enclose the first point in a rectangle (left, top, right, bottom) with
    the last point outside. A completely invisible boundary separates the
    two points if the target is visible at both. Ties prevent a conclusion
    wherever the test relies on that location. See sight_line for inputs.
    """
    points = np.asarray(path)
    if points.ndim != 2 or len(points) < 2:
        raise ValueError("provide an ordered path of at least two locations")
    points = _inputs(points, (len(points), 2), "path")
    if np.array_equal(points[0], points[-1]):
        raise ValueError("the two features must be at distinct locations")

    def trace(a, b):
        return sight_line(a, b, target, occluders, projection=projection,
                          near=near, far=far, relative_tolerance=relative_tolerance)

    boundary = []
    if box is not None:
        left, top, right, bottom = _inputs(box, (4,), "box")
        x, y = points[0]
        u, v = points[-1]
        if not (left < x < right and top < y < bottom):
            raise ValueError("first sample must be strictly inside the box")
        if left <= u <= right and top <= v <= bottom:
            raise ValueError("last sample must be strictly outside the box")
        corners = [(left, top), (right, top), (right, bottom), (left, bottom)]
        boundary = [trace(a, b) for a, b in zip(corners, corners[1:] + corners[:1])]

    segments = [trace(a, b) for a, b in zip(points, points[1:])]
    endpoints = [segments[0]["start_state"], segments[-1]["end_state"]]
    blocked = bool(boundary) and all(
        edge["samples"]["clear"] == edge["samples"]["tie"] == 0 for edge in boundary)
    status = "inconclusive"
    if all(part["clear"] for part in segments):
        status = "connected"
    elif endpoints == ["clear", "clear"] and blocked:
        status = "separate"
    return dict(status=status, endpoints=endpoints, segments=segments, boundary=boundary)
