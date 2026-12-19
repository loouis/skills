"""Read-only Blender rig checks. See references/checks.md for the JSON plan."""
import bpy
from pathlib import Path
import math
import sys
import json
import hashlib
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eye_visibility import sample
from plan_checks import frame_list
from motion_checks import window_motion


def coords(obj):
    out = np.empty(3 * len(obj.data.vertices), 'f')
    obj.data.vertices.foreach_get('co', out)
    points = out.reshape(-1, 3).astype(float)
    if not len(points) or not np.isfinite(points).all():
        raise ValueError(f"No finite mesh on {obj.name}")
    return points


def transform(points, matrix):
    m = np.asarray(matrix)
    out = points @ m[:3, :3].T + m[:3, 3]
    if not np.isfinite(out).all():
        raise ValueError("Invalid evaluated transform")
    return out


def stamp(attribute):
    if attribute.domain != 'POINT' or attribute.data_type != 'FLOAT_VECTOR':
        raise ValueError("Rest attribute must be a point vector")
    arr = np.empty(3 * len(attribute.data), 'f')
    attribute.data.foreach_get("vector", arr)
    if not len(arr) or not np.isfinite(arr).all():
        raise ValueError("Invalid rest coordinate array")
    return hashlib.sha256(arr.tobytes()).hexdigest()


def read_pin(scene, dg, probe):
    # Relative key, object property, node socket or object transform.
    obj = scene.objects[probe["object"]].evaluated_get(dg)
    if "key" in probe:
        value = obj.data.shape_keys.key_blocks[probe["key"]].value
    elif "property" in probe:
        value = obj[probe["property"]]
    elif "node" in probe:
        node = obj.active_material.node_tree.nodes[probe["node"]]
        pin = node.inputs[probe["input"]]
        if pin.is_linked:
            raise ValueError("Probe an unlinked driven socket, not a linked default")
        value = pin.default_value
    else:
        value = getattr(obj, probe["transform"])[probe["index"]]
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Non-finite value on {obj.name}")
    return float(value)


def topology(mesh):
    """Preserve vertex order and polygon boundaries even if a quad retriangulates."""
    h = hashlib.sha256()
    for items, prop, n in ((mesh.edges, "vertices", 2), (mesh.loops, "vertex_index", 1),
                           (mesh.polygons, "loop_total", 1)):
        data = np.empty(len(items) * n, "i")
        items.foreach_get(prop, data)
        h.update(len(data).to_bytes(8, "little"))
        h.update(data.tobytes())
    return h.hexdigest()


def audit(scene, plan):
    times = frame_list(plan)
    failures = []
    initial = {}
    stamps = {}
    layouts = {}
    errors = {}
    rows = []
    names = set(plan.get('meshes', [])) | set(plan.get('rest', {}))
    for group in plan.get('rigid', []):
        if not group["objects"]:
            raise ValueError("Declare at least one rigid mesh")
        names.update(group["objects"])
    if not names:
        raise ValueError("Pick at least one mesh to monitor")
    if plan.get("loop") and len(times) < 3:
        raise ValueError("Check at least one frame inside the loop")
    tol = float(plan.get("tolerance", 1e-5))
    if not math.isfinite(tol) or tol < 0:
        raise ValueError("Tolerance must be finite and non-negative")
    for f in times:
        scene.frame_set(math.floor(f), subframe=f-math.floor(f))
        if abs((scene.frame_current + scene.frame_subframe) - f) > 1.e-5:
            raise ValueError(f"Frame outside Blender range: {f}")
        dg = bpy.context.evaluated_depsgraph_get()
        samples = {}
        geo = {}
        for name in sorted(names):
            obj = scene.objects[name].evaluated_get(dg)
            if obj.type != 'MESH':
                raise ValueError(f"{name} is not a mesh")
            sig = topology(obj.data)
            if layouts.setdefault(name, sig) != sig:
                raise ValueError(f"Connectivity changed on {name} at {f}")
            local = coords(obj)
            world = transform(local, obj.matrix_world)
            geo[name] = (obj, local, world)
            start = initial.setdefault(name, world)
            if start.shape != world.shape:
                raise ValueError(f"Vertex count changed on {name} at {f}")
            if f == times[-1] and plan.get("loop"):
                # Test the duplicate end pose, outside the encoded loop.
                error = float(np.linalg.norm(world-start, axis=1).max())
                errors['seam/' + name] = error
                if error > tol:
                    failures.append(f"Unclosed world-space seam: {name} ({error:.7g})")
            if name in plan.get("rest", {}):
                attr = plan["rest"][name]
                digest = stamp(obj.data.attributes[attr])
                if stamps.setdefault(name, digest) != digest:
                    failures.append(f"{f}: changing rest attribute on {name}")
        for group in plan.get("rigid", []):
            host = scene.objects[group["space"]].evaluated_get(dg)
            matrix = host.matrix_world
            if group.get("bone"):
                matrix = matrix @ host.pose.bones[group["bone"]].matrix
            inv = matrix.inverted()
            for name in group["objects"]:
                obj, local, _world = geo[name]
                pts = transform(local, inv @ obj.matrix_world)
                key = (group["space"], group.get("bone", ""), name)
                before = initial.setdefault(key, pts)
                error = float(np.linalg.norm(pts-before, axis=1).max())
                label = "rigid/" + "/".join(filter(None, key))
                errors[label] = max(errors.get(label, 0.), error)
                if error > tol:
                    failures.append(f"{f}: {label} drift {error:.7g}")
        for probe in plan.get("probes", []):
            name = probe["name"]
            if name in samples:
                raise ValueError("Use unique probe names")
            value = read_pin(scene, dg, probe)
            samples[name] = value
            expected = {float(k):v for k, v in probe["expected"].items()}
            if f in expected and abs(value - expected[f]) > tol:
                failures.append(f"{f}: {name} returned {value:.7g}, expected {expected[f]}")
        windows = {}
        for win in plan.get("windows", []):
            if f not in win["frames"]:
                continue
            result = sample(scene, dg, win)
            name = win["name"]
            if name in windows:
                raise ValueError("Use unique window names")
            windows[name] = result
            closed = f in win.get("closed", [])
            if closed and result["visible"] > win.get("closed_allowance", 0):
                failures.append(f"{f}: exposed target through closed {name}")
            elif not closed and result["visible"] < win.get("min_visible", 1):
                failures.append(f"{f}: missing opening in {name}")
            if result["detached"] > win.get("max_detached", 0):
                failures.append(f"{f}: detached target pixels in {name}")
        rows.append(dict(frame=f, values=samples, windows=windows))
    motion = window_motion(plan.get("windows", []), rows, failures)
    return dict(passed=not failures, failures=failures, motion=motion, max_errors=errors,
                rest_hashes=stamps, topology_hashes=layouts, samples=rows)


if __name__ == "__main__":
    plan_path, report_path = map(Path, sys.argv[sys.argv.index("--")+1:])
    if report_path.exists():
        raise FileExistsError("Choose a fresh report path")
    plan = json.loads(plan_path.read_text())
    result = audit(bpy.context.scene, plan)
    with report_path.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
    print(len(result["samples"]), "poses,", len(result["failures"]), "failures")
    if not result["passed"]:
        raise RuntimeError("Inspect the JSON report")
