"""Resample an eye opening. Output colour-coded SVG silhouettes and sample counts."""
import argparse
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eye_visibility import sample
from plan_checks import frame_list


def silhouette(mask, result, label):
    """Integer horizontal runs show every sampled cell. Outline detached components."""
    h, w = mask.shape
    path = []
    for y, row in enumerate(mask):
        pairs = np.flatnonzero(np.diff(np.r_[False, row, False])).reshape(-1, 2)
        for start, end in pairs:
            path.append(f'M{start} {y}H{end}v1H{start}Z')
    marks = []
    for part in result["components"][1:]:
        x, y, right, bottom = part["box"]
        marks.append(f'<rect x="{x}" y="{y}" width="{right-x}" height="{bottom-y}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img"><title>{escape(label)}</title>'
            f'<rect width="{w}" height="{h}" fill="#143a36"/>'
            f'<path fill="#f6e8c4" shape-rendering="crispEdges" d="{"".join(path)}"/>'
            '<g fill="#f17a5b" fill-opacity=".45" stroke="#ff825e" stroke-width=".9">'
            + "".join(marks) + '</g></svg>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("window")
    parser.add_argument("out", type=Path)
    parser.add_argument("--frames", nargs="+", type=float, required=True)
    parser.add_argument("--grid", nargs=2, type=int)
    parser.add_argument("--box", nargs=4, type=float)
    parser.add_argument("--scales", nargs="+", type=int, default=[1, 2])
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    plan = json.loads(args.plan.read_text())
    frame_list(plan)
    matches = [s for s in plan.get("windows", []) if s["name"] == args.window]
    if not matches:
        parser.error("Name a window from the plan")
    spec = matches[0].copy()
    if not all(math.isfinite(f) for f in args.frames) or len(set(args.frames)) != len(args.frames):
        parser.error("Choose distinct finite frame times")
    if min(args.scales) < 1 or len(set(args.scales)) != len(args.scales):
        parser.error("Choose distinct positive integer scales")
    if args.box:
        spec["box"] = args.box
    width, height = args.grid or spec["grid"]
    if min(width, height) <= 0:
        parser.error("Use positive grid dimensions")
    left, top, right, bottom = spec["box"]
    area = (right-left)*(bottom-top)
    args.out.mkdir(parents=True, exist_ok=False)
    scene = bpy.context.scene
    rows = []
    for f in args.frames:
        scene.frame_set(math.floor(f), subframe=f-math.floor(f))
        if abs(scene.frame_current + scene.frame_subframe - f) > 1e-5:
            raise ValueError("Time outside scene range")
        dg = bpy.context.evaluated_depsgraph_get()
        for k in args.scales:
            spec["grid"] = [width*k, height*k]
            result, mask = sample(scene, dg, spec, return_mask=True)
            name = f"sample-{len(rows):03d}.svg"
            title = f"{args.window}, frame {f:g}, {width*k} by {height*k}, {result['detached']} detached samples"
            (args.out/name).write_text(silhouette(mask, result, title), encoding="utf-8")
            rows.append(dict(frame=f, grid=spec["grid"], scale=k, file=name,
                             detached_frame_fraction=area*result["detached"]/mask.size, **result))
            print(title, flush=True)
    with (args.out/"measurements.json").open("x", encoding="utf-8") as out:
        json.dump(dict(window=args.window, box=spec["box"], samples=rows), out,
                  indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
