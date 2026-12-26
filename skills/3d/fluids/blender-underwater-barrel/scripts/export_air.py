"""Export optical extinction from a measured front or existing equal-volume air field."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_demo import write_air
from roll import concentrate, contact_grid


def convert(path, dest, peak, strength):
    if not np.isfinite(peak) or peak <= 0:
        raise ValueError("Use a finite positive peak in inverse metres")
    with np.load(path, allow_pickle=False) as data:
        o = np.asarray(data["origin"], float)
        step = float(data["step"].item())
        if o.shape != (3,) or not np.isfinite(o).all() or not np.isfinite(step) or step <= 0:
            raise ValueError("Expected a finite XYZ origin and positive cell size")
        if "air" in data:
            if "impact" in data or "age" in data:
                raise ValueError("Choose either measured air or a contact strip")
            a = data["air"]
            if "wet" in data:
                mask = data["wet"]
                if mask.dtype.kind != "b" or mask.shape != a.shape or np.any(a[~mask] != 0):
                    raise ValueError("Air must lie inside the supplied boolean wet mask")
            label = "supplied"
        else:
            a = contact_grid(data["wet"], o, step, data["impact"], data["age"],
                             crest_offset=float(data.get("crest_offset", 0.)),
                             scale=float(data.get("scale", 1.)))
            label = "procedural contact proxy"
    b = concentrate(a, strength)
    before = float(a.sum(dtype=float)*step**3)
    after = float(b.sum(dtype=float)*step**3)
    if not np.isclose(before, after, rtol=2.e-6, atol=1.e-12):
        raise RuntimeError("Redistribution changed total air")
    if not after:
        raise ValueError("Empty field. Skip the air object before impact")
    report = dict(source=label, step=step, origin=o.tolist(), grid=list(a.shape),
                  peak_per_metre=peak, strength=strength, integral_before=before,
                  integral_after=after,
                  moved_fraction=float(np.abs(b-a).sum(dtype=float)*step**3/(2*before)))
    dest.mkdir(parents=True, exist_ok=False)
    write_air(dest/'air.vdb', peak*b, o, step)
    (dest/'audit.json').write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--peak', type=float, default=38.)
    p.add_argument('--strength', type=float, default=.7)
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    print(convert(args.source, args.output.resolve(), args.peak, args.strength))
