"""Compare a live Geometry Nodes nearest-surface field with the evaluated meshes.

Use from Blender. Distances are in the measuring object's local space.
Realized mesh faces only. The function never changes the scene.
"""
import math
from mathutils.bvhtree import BVHTree


def _scalar(mesh, name):
    field = mesh.attributes.get(name)
    if not field or field.domain != 'POINT' or field.data_type != 'FLOAT':
        raise ValueError(f"Expected a float on every vertex for {name}")
    return field.data


def check_contact(receiver, surface, depsgraph, distance, *, tolerance,
                  height=None, axis=2, indices=None):
    """Return discrepancies at one pose. Height is nearest minus receiver."""
    if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Set a finite nonnegative tolerance in receiver units")
    if type(axis) is not int or axis not in (0, 1, 2):
        raise ValueError("Choose one of the three local axes")
    if receiver == surface or any(o.type != 'MESH' for o in (receiver, surface)):
        raise ValueError("Choose distinct mesh objects")
    a, b = [o.evaluated_get(depsgraph) for o in (receiver, surface)]
    if not a.data.vertices or not b.data.polygons:
        raise ValueError("Need evaluated points and realized surface faces")
    try:
        transform = a.matrix_world.inverted() @ b.matrix_world
        transform.inverted()
    except ValueError as exc:
        raise ValueError("Check for a zero scale on the objects or parents") from exc
    xyz = [transform @ v.co for v in b.data.vertices]
    if any(not math.isfinite(x) for p in xyz for x in p):
        raise ValueError("Nonfinite surface")
    b.data.calc_loop_triangles()
    tris = [tuple(f.vertices) for f in b.data.loop_triangles]
    tree = BVHTree.FromPolygons(xyz, tris, all_triangles=True)
    field = _scalar(a.data, distance)
    dz = None if height is None else _scalar(a.data, height)
    n = len(a.data.vertices)
    ids = range(n) if indices is None else list(indices)
    if (not ids or any(type(i) is not int or not 0 <= i < n for i in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("Use distinct evaluated vertex indices")
    failures, alternatives = [], []
    peak_gap = peak_height = 0.
    for i in ids:
        p = a.data.vertices[i].co
        gap = field[i].value
        if not all(map(math.isfinite, p)) or not math.isfinite(gap):
            raise ValueError(f"Nonfinite point or gap at vertex {i}")
        hit, _, _, dist = tree.find_nearest(p)
        if hit is None or not math.isfinite(dist):
            raise ValueError(f"No nearest point for vertex {i}")
        error = abs(gap-dist)
        peak_gap = max(peak_gap, error)
        bad = gap < 0 or error > tolerance
        if dz is not None:
            measured = dz[i].value
            if not math.isfinite(measured):
                raise ValueError(f"Nonfinite signed height at vertex {i}")
            residual = abs(hit[axis]-p[axis]-measured)
            if residual > tolerance:
                # Two equally near faces can lie on opposite sides of a crease.
                for candidate, _, _, d in tree.find_nearest_range(p, dist+tolerance):
                    if abs(d-dist) <= tolerance and abs(d-gap) <= tolerance:
                        residual = min(residual, abs(candidate[axis]-p[axis]-measured))
                if residual <= tolerance:
                    alternatives.append(i)
            peak_height = max(peak_height, residual)
            bad |= residual > tolerance or abs(measured) > gap+tolerance
        if bad:
            failures.append(i)
    return dict(passed=not failures, tested=len(ids), failed=failures,
                other_nearest=alternatives, peak_gap_error=peak_gap,
                peak_height_error=peak_height if dz is not None else None)
