"""Camera-space visibility test for opaque, evaluated meshes in Blender."""
from collections import deque
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def components(mask):
    """8-connected lit regions, largest first. Rectangles use exclusive maxima."""
    remaining = set(zip(*np.nonzero(mask)))
    result = []
    while remaining:
        seed = remaining.pop()
        queue = deque([seed])
        top, left = seed
        bottom, right = seed
        count = 0
        while queue:
            y, x = queue.popleft()
            count += 1
            top, left = min(top, y), min(left, x)
            bottom, right = max(bottom, y), max(right, x)
            for y1 in range(y - 1, y + 2):
                for x1 in range(x - 1, x + 2):
                    if (y1, x1) in remaining:
                        remaining.remove((y1, x1))
                        queue.append((y1, x1))
        result.append(dict(pixels=count, box=[int(i) for i in (left, top, right+1, bottom+1)]))
    return sorted(result, key=lambda item: (-item["pixels"], item["box"]))


def sample(scene, depsgraph, spec, *, return_mask=False):
    """Trace primary rays through a normalized subregion of the full camera frame."""
    camera = scene.camera.evaluated_get(depsgraph)
    if camera.data.type not in {"ORTHO", "PERSP"}:
        raise ValueError("Use a perspective or orthographic camera")
    left, top, right, bottom = spec["box"]
    w, h = spec["grid"]
    if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
        raise ValueError("Use normalized full-frame bounds [left, top, right, bottom]")
    if not all(isinstance(i, int) and i > 0 for i in (w, h)):
        raise ValueError("Grid must contain two positive integer dimensions")
    targets = set(spec["targets"])
    cover = set(spec["cover"])
    if not targets or not cover or targets & cover:
        raise ValueError("List disjoint target and occluding mesh names")
    # The view frame includes the shift, sensor fit and render aspect.
    frame = np.asarray(camera.data.view_frame(scene=scene))
    x0, y0, z = frame.min(axis=0)
    x1, y1, _ = frame.max(axis=0)
    near, far = camera.data.clip_start, camera.data.clip_end
    matrix = camera.matrix_world.normalized()
    trees = []
    for name in sorted(targets | cover):
        obj = scene.objects[name].evaluated_get(depsgraph)
        if obj.type != 'MESH' or obj.hide_render:
            raise ValueError(f"Expected an enabled, opaque mesh: {name}")
        # Work in camera coordinates. This also handles nonuniform object scales.
        m = np.asarray(matrix.inverted() @ obj.matrix_world)
        points = np.empty(len(obj.data.vertices)*3, 'f')
        obj.data.vertices.foreach_get('co', points)
        points = points.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        tri = np.empty(len(obj.data.loop_triangles)*3, 'i')
        obj.data.loop_triangles.foreach_get("vertices", tri)
        tri = tri.reshape(-1, 3)
        if not len(tri) or not np.isfinite(points).all():
            raise ValueError(f"Empty or non-finite mesh: {name}")
        tree = BVHTree.FromPolygons(points.tolist(), tri.tolist(), all_triangles=True)
        trees.append((name in targets, tree))
    mask = np.zeros((h, w), dtype=bool)
    for iy in range(h):
        y = y1 - (y1-y0) * (top + (bottom-top) * ((iy+.5)/h))
        for ix in range(w):
            x = x0 + (x1-x0) * (left + (right-left) * ((ix+.5)/w))
            if camera.data.type == 'PERSP':
                ray = Vector((x, y, z)).normalized()
                if ray.z >= 0:
                    raise ValueError("Camera faces the wrong way")
                start = ray * (-near / ray.z)
                limit = (near-far) / ray.z
            else:
                ray = Vector((0, 0, -1))
                start = Vector((x, y, -near))
                limit = far - near
            for wanted, tree in trees:
                distance = tree.ray_cast(start, ray, limit)[3]
                if distance is not None and distance < limit:
                    mask[iy, ix] = wanted
                    limit = distance
    islands = components(mask)
    result = dict(visible=int(mask.sum()), detached=sum(i["pixels"] for i in islands[1:]),
                  components=islands)
    return (result, mask) if return_mask else result
