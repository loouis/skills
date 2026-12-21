"""Coverage and colour measurements for closely spaced poses. No Blender imports."""
import argparse
import json
import math
from pathlib import Path


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def check_times(times):
    if (len(times) < 3 or not all(finite(x) for x in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("Use three or more distinct increasing sample times")


def peak(values, times, span):
    """Keep the sign as well as the bracket around the largest magnitude."""
    i = max(range(len(values)), key=lambda k: abs(values[k]))
    return dict(magnitude=abs(values[i]), signed=values[i], frames=times[i:i+span])


def reveal(times, area):
    """Use unitless fractions of a single fixed camera box, in frame time."""
    check_times(times)
    if len(area) != len(times) or not all(finite(x) and 0 <= x <= 1 for x in area):
        raise ValueError("Supply one finite area fraction from zero to one at every time")
    delta = [y-x for x, y in zip(area, area[1:])]
    rate = [d / (times[i+1]-times[i]) for i, d in enumerate(delta)]
    accel = [2*(v-u)/(times[i+2]-times[i]) for i, (u, v) in enumerate(zip(rate, rate[1:]))]
    if not all(finite(v) for v in rate + accel):
        raise ValueError("Invalid sample spacing")
    return dict(max_step=peak(delta, times, 2), max_rate=peak(rate, times, 2),
                max_acceleration=peak(accel, times, 3))


def aperture(times, globe, iris, pupil):
    """Use nested areas measured on the same visible samples, in fractions of a fixed box."""
    totals = {"globe": globe, "iris": iris, "pupil": pupil}
    out = {k: reveal(times, v) for k, v in totals.items()}
    if any(not p <= i <= g for p, i, g in zip(pupil, iris, globe)):
        raise ValueError("Pupil must be inside the iris and iris inside the visible eye")
    white = [g-i for g, i in zip(globe, iris)]
    out["white"] = reveal(times, white)
    out["samples"] = [dict(frame=t, globe=g, iris=i, pupil=p, white=w,
                           white_share=w/g if g else None)
                      for t, g, i, p, w in zip(times, globe, iris, pupil, white)]
    return out


def opening_control(controls, visible, target, current):
    """Invert one monotone sweep with other controls held at a single pose.

    Return a candidate value and its bracket. A plateau cannot identify a
    unique control. The closest value in that interval preserves the pose.
    """
    u, a = list(controls), list(visible)
    if (len(u) < 2 or len(a) != len(u) or not all(map(finite, u))
            or any(x >= y for x, y in zip(u, u[1:]))):
        raise ValueError("Supply increasing controls with one area per control")
    if not finite(current) or not u[0] <= current <= u[-1]:
        raise ValueError("The current value must lie within the measured sweep")
    if not all(finite(v) and 0 <= v <= 1 for v in [target] + a):
        raise ValueError("Visible areas must be finite fractions of the same box")
    if a[-1] < a[0]:
        a.reverse()
        u.reverse()
    if any(x > y for x, y in zip(a, a[1:])):
        raise ValueError("Area reverses within the sweep. Inspect the fold or split the range")
    if not a[0] <= target <= a[-1]:
        raise ValueError("Target outside the measured area range")
    hits = [v for v, amount in zip(u, a) if amount == target]
    if hits:
        lo, hi = min(hits), max(hits)
        value = min(hi, max(lo, current))
        kind = "plateau" if lo != hi else "measured"
    else:
        j = next(i for i, amount in enumerate(a) if amount > target)
        ratio = (target - a[j-1]) / (a[j] - a[j-1])
        lo, hi = sorted(u[j-1:j+1])
        value = (1 - ratio) * u[j-1] + ratio * u[j]
        kind = "interpolated"
    return dict(value=value, bracket=[lo, hi], kind=kind)


def outside_edits(times, before, after, intervals, tolerance=0.0):
    """Find changes outside intended open intervals, including the endpoints."""
    t, a, b = list(times), list(before), list(after)
    check_times(t)
    if (len(t) != len(a) or len(t) != len(b) or not all(map(finite, a+b))
            or not finite(tolerance) or tolerance < 0):
        raise ValueError("Match the samples and supply a non-negative tolerance")
    windows = list(intervals)
    prev = None
    for left, right in windows:
        if (not finite(left) or not finite(right) or not left < right
                or left not in t or right not in t or (prev is not None and left < prev)
                or not any(left < x < right for x in t)):
            raise ValueError("Use ordered disjoint intervals with sampled ends and interiors")
        prev = right
    return [x for x, u, v in zip(t, a, b) if abs(u-v) > tolerance
            and not any(left < x < right for left, right in windows)]


def sampling_grids(densities, samples, exposures):
    """Measure a fixed window at more than one grid spacing for a single feature."""
    d = list(densities)
    times = list(exposures)
    if (len(d) < 2 or any(type(x) is not int or x < 1 for x in d)
            or len(set(d)) != len(d)):
        raise ValueError("Provide distinct positive integer samples per pixel axis")
    if (not times or not all(map(finite, times))
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("List actual output exposures once, in order")
    rows = {}
    for frame, scale, visible, separated in samples:
        if not finite(frame) or type(scale) is not int or scale not in d:
            raise ValueError("Unknown grid or invalid time")
        if not (type(visible) is int and type(separated) is int and visible >= 0
                and (separated == 0 or 0 < separated < visible)):
            raise ValueError("Use integer cell counts including every detached component")
        group = rows.setdefault(frame, {})
        if scale in group:
            raise ValueError("Duplicate measurement at one density and time")
        group[scale] = dict(density=scale, visible_px2=visible / (scale*scale),
                            detached_px2=separated / (scale*scale))
    if any(t not in rows for t in times) or any(set(row) != set(d) for row in rows.values()):
        raise ValueError("Measure every requested grid at every time, including closed poses")
    out = []
    rendered = set(times)
    for t, row in sorted(rows.items()):
        grids = [row[k] for k in sorted(row)]
        gaps = [r["detached_px2"] for r in grids]
        visible = [r["visible_px2"] for r in grids]
        out.append(dict(frame=t, exposure=t in rendered, grids=grids,
                        flagged=any(gaps), persists=all(gaps),
                        visible_spread_px2=max(visible)-min(visible)))
    return dict(samples=out, exposure_flags=[r["frame"] for r in out if r["flagged"] and r["exposure"]],
                intermediate_flags=[r["frame"] for r in out if r["flagged"] and not r["exposure"]])


def field_response(samples):
    """Compare an expected scalar with a raw linear shader probe on the same surface."""
    rows = list(samples)
    if len(rows) < 2 or any(not isinstance(row, (list, tuple)) or len(row) != 3
                            or not all(map(finite, row)) for row in rows):
        raise ValueError("Use finite triples for two or more different poses")
    times, expected, actual = zip(*rows)
    if any(a >= b for a, b in zip(times, times[1:])) or min(expected) == max(expected):
        raise ValueError("Use increasing times and distinct expected outputs")
    error = [a-b for a, b in zip(actual, expected)]
    index = max(range(len(error)), key=lambda i: abs(error[i]))
    return dict(frame=times[index], max_abs_error=abs(error[index]), signed_error=error[index],
                expected_span=max(expected)-min(expected), observed_span=max(actual)-min(actual))


def window_motion(specs, samples, failures):
    """Add evidence without relaxing or replacing the individual visibility checks."""
    entries = {}
    for win in specs:
        if "motion" not in win:
            continue
        name = win["name"]
        count = math.prod(win["grid"])
        series = [(s["frame"], s["windows"][name]["visible"]/count)
                  for s in samples if name in s["windows"]]
        times = [t for t, _ in series]
        if times != win["frames"]:
            raise ValueError(f"Missing or unexpected samples for {name}")
        metrics = reveal(times, [v for _, v in series])
        entries[name] = metrics
        for key, limit in win["motion"].items():
            worst = metrics[key]
            if worst["magnitude"] > limit:
                failures.append(f"{name} {key} at {worst['frames']} reached "
                                f"{worst['magnitude']:.7g} above {limit:.7g}")
    return entries


def valid_rgb(rgb):
    return (isinstance(rgb, list) and len(rgb) == 3
            and all(finite(x) and 0 <= x <= 255 for x in rgb))


def compare_skin(data):
    """Compare identical surface IDs. Silhouette samples remain separate."""
    keys = {"takes", "near", "minimum_common"}
    if not isinstance(data, dict) or data.keys() != keys:
        raise ValueError("Expected takes, near and minimum_common")
    takes, near, minimum = data["takes"], data["near"], data["minimum_common"]
    if not isinstance(takes, dict) or not takes or not finite(near) or not 0 < near <= 255:
        raise ValueError("Name each take and set a high-end threshold in (0, 255]")
    if type(minimum) is not int or minimum < 1:
        raise ValueError("Choose a positive minimum_common")
    times = None
    common = None
    for name, rows in takes.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(rows, list):
            raise ValueError("Use named lists of frames")
        for row in rows:
            if not isinstance(row, dict) or row.keys() != {"frame", "points", "edge"}:
                raise ValueError("Supply frame, points and edge in each row")
            points, edge = row["points"], row["edge"]
            if (not isinstance(points, dict)
                    or not all(isinstance(pid, str) and pid.strip() and valid_rgb(rgb)
                               for pid, rgb in points.items())
                    or not isinstance(edge, list) or not edge or not all(map(valid_rgb, edge))):
                raise ValueError("Use named tracked RGB triples and a non-empty edge sample")
            common = set(points) if common is None else common.intersection(points)
        frames = [row["frame"] for row in rows]
        check_times(frames)
        if times is not None and times != frames:
            raise ValueError("Sample all takes at identical frame times")
        times = frames
    if len(common) < minimum:
        raise ValueError(f"Only {len(common)} points remain visible across every take")
    ids = sorted(common)
    results = {}
    for name, rows in takes.items():
        colours, boundary, worst_point = [], [], None
        last = {}
        for row in rows:
            p, edge = row["points"], row["edge"]
            colours.append([math.fsum(p[i][c] for i in ids)/len(ids) for c in range(3)])
            for i in ids:
                if i in last:
                    t, prev = last[i]
                    d = [abs(x-y) for x, y in zip(prev, p[i])]
                    if worst_point is None or max(d) > worst_point["step"]:
                        worst_point = dict(id=i, step=max(d), channel="RGB"[d.index(max(d))],
                                           frames=[t, row["frame"]])
                last[i] = row["frame"], p[i]
            hits = [sum(rgb[c] >= near for rgb in edge) for c in range(3)]
            boundary.append(dict(frame=row["frame"], count=len(edge),
                                 hits=hits, fractions=[n/len(edge) for n in hits]))
        luma = [.2126*r+.7152*g+.0722*b for r, g, b in colours]
        chroma = [r-b for r, _, b in colours]
        def change(series):
            return peak([y-x for x, y in zip(series, series[1:])], times, 2)
        # Compare each central observation with the line through its two neighbours.
        errors = []
        for k in range(1, len(times)-1):
            mix = (times[k]-times[k-1])/(times[k+1]-times[k-1])
            errors.append(luma[k]-((1-mix)*luma[k-1]+mix*luma[k+1]))
        results[name] = dict(mean_rgb=colours, luma_step=change(luma), red_blue_step=change(chroma),
                             luma_deviation=peak(errors, times, 3), worst_point=worst_point,
                             edge=boundary)
    return dict(points=ids, times=times, near=near, takes=results)


def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError(f"Duplicate key {k}")
        result[k] = v
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Compare skin tracks and edge samples from local renders")
    ap.add_argument("samples", type=Path)
    ap.add_argument("report", type=Path)
    args = ap.parse_args()
    data = json.loads(args.samples.read_text(encoding="utf-8"), object_pairs_hook=unique)
    report = json.dumps(compare_skin(data), allow_nan=False, indent=2)
    with args.report.open("x", encoding="utf-8") as f:
        f.write(report+"\n")
