"""Validate a rig review plan before evaluating a scene."""
import math


def _fields(item, required, optional=()):
    if not isinstance(item, dict):
        raise ValueError("Use JSON objects for plans and entries")
    missing = set(required) - item.keys()
    extra = item.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"Missing fields {sorted(missing)}, unknown fields {sorted(extra)}")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _strings(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Expected a non-empty list of names")
    if any(not isinstance(s, str) or not s.strip() for s in items):
        raise ValueError("Use non-empty names")
    if len(items) != len(set(items)):
        raise ValueError("Each list needs distinct names")


def _times(items):
    if (not isinstance(items, list) or not items or not all(_number(f) for f in items)
            or items != sorted(set(items))):
        raise ValueError("Use strictly increasing finite frame times")
    return list(map(float, items))


def frame_list(plan):
    _fields(plan, ["frames"], ["meshes", "rest", "rigid", "loop", "tolerance",
                               "probes", "windows"])
    times = _times(plan['frames'])
    for name in ("rigid", "probes", "windows"):
        if not isinstance(plan.get(name, []), list):
            raise ValueError(f"Expected a list in {name}")
    if not isinstance(plan.get("loop", False), bool):
        raise ValueError("Use true or false for loop")
    tol = plan.get('tolerance', 1e-5)
    if not _number(tol) or tol < 0:
        raise ValueError("Use a finite non-negative tolerance")
    if "meshes" in plan:
        _strings(plan['meshes'])
    if "rest" in plan:
        if not isinstance(plan['rest'], dict):
            raise ValueError("Map mesh names to rest attributes")
        for mesh, attr in plan["rest"].items():
            _strings([mesh])
            _strings([attr])
    if len(times) < 2 and (plan.get('loop') or plan.get('rigid') or plan.get('rest')):
        raise ValueError("Motion checks need at least two samples")
    for group in plan.get('rigid', []):
        _fields(group, ["space", "objects"], ["bone"])
        _strings(group["objects"])
        _strings([group["space"]])
        if group["space"] in group["objects"]:
            raise ValueError("Use an independent reference space")
        if "bone" in group:
            _strings([group["bone"]])
    for p in plan.get("probes", []):
        options = [{"key"}, {"property"}, {"node", "input"}, {"transform", "index"}]
        _fields(p, ["name", "object", "expected"], set.union(*options))
        if set(p) - {"name", "object", "expected"} not in options:
            raise ValueError("Choose exactly one probe type and its required fields")
        _strings([p["object"]])
        if "transform" in p:
            count = {"location": 3, "scale": 3, "rotation_euler": 3, "rotation_quaternion": 4}
            if (p["transform"] not in count or type(p["index"]) is not int
                    or not 0 <= p["index"] < count[p["transform"]]):
                raise ValueError("Use a valid local transform component")
        if "node" in p and not ((type(p["input"]) is int and p["input"] >= 0)
                                or (isinstance(p["input"], str) and p["input"])):
            raise ValueError("Choose a scalar socket by name or number")
        if not isinstance(p["expected"], dict):
            raise ValueError("Use a map of time to expected numeric value")
        expected = {float(k): v for k, v in p["expected"].items()}
        if (not expected or not set(expected).issubset(times)
                or len(expected) != len(p["expected"])):
            raise ValueError("Probe expectations must use distinct requested frame times")
        if not all(_number(x) for x in expected.values()):
            raise ValueError("Use finite expected values")
    for spec in plan.get("windows", []):
        limits = ["closed_allowance", "max_detached", "min_visible"]
        _fields(spec, ["name", "targets", "cover", "box", "grid", "frames"],
                ["closed", "motion", *limits])
        if "motion" in spec:
            _fields(spec["motion"], [], ["max_step", "max_rate", "max_acceleration"])
            if len(_times(spec["frames"])) < 3:
                raise ValueError("Measure window motion at three or more times")
            if any(not _number(x) or x < 0 for x in spec["motion"].values()):
                raise ValueError("Use finite non-negative motion limits")
        for label in ("targets", "cover"):
            _strings(spec[label])
        if set(spec["targets"]) & set(spec["cover"]):
            raise ValueError("Targets and covering meshes must be disjoint")
        for name in limits:
            if name in spec and (type(spec[name]) is not int or spec[name] < 0):
                raise ValueError("Use non-negative integer sample counts")
        if not set(_times(spec["frames"])).issubset(times):
            raise ValueError("Window samples must use requested frame times")
        if spec.get("closed") and not set(_times(spec["closed"])).issubset(spec["frames"]):
            raise ValueError("Include every closed sample in the window frames")
        if not isinstance(spec.get("closed", []), list):
            raise ValueError("Use a list of closed frames")
        if not isinstance(spec["box"], list) or len(spec["box"]) != 4 or not all(_number(v) for v in spec["box"]):
            raise ValueError("Use four normalized camera coordinates")
        x, y, right, bottom = spec["box"]
        if not 0 <= x < right <= 1 or not 0 <= y < bottom <= 1:
            raise ValueError("Choose a positive window inside the camera frame")
        if (not isinstance(spec["grid"], list) or len(spec["grid"]) != 2
                or not all(type(i) is int and i > 0 for i in spec["grid"])):
            raise ValueError("Use positive grid dimensions")
    for label in ("windows", "probes"):
        if plan.get(label):
            _strings([p["name"] for p in plan[label]])
    return times
