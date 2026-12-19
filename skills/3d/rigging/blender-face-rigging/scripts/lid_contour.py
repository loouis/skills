"""Compare two visible upper-lid contours in registered camera coordinates.

Supply image coordinates where y increases down. Use the same increasing x
samples, from one side of a visible open eye to the other. This checks traced
curves. It cannot identify a crease, judge performance or infer occluded points.
"""
import math
from numbers import Real


def _line(x, expected, observed):
    def chord_offsets(values):
        width = x[-1] - x[0]
        return [values[0] + (values[-1] - values[0]) * ((u - x[0]) / width) - y
                for u, y in zip(x, values)]

    def intervals(values):
        return [math.atan2(b - a, v - u)
                for u, v, a, b in zip(x, x[1:], values, values[1:])]

    def peak(series, abscissas):
        i = max(range(len(series)), key=lambda k: abs(series[k]))
        return {"x": abscissas[i], "signed": series[i]}

    raw = [b - a for a, b in zip(expected, observed)]
    a, b = map(chord_offsets, (expected, observed))
    arc = [v - u for u, v in zip(a, b)]
    first, second = map(intervals, (expected, observed))
    turn = [math.degrees((w - v) - (t - s))
            for s, t, v, w in zip(first, first[1:], second, second[1:])]
    values = raw + a + b + arc + turn
    if not all(math.isfinite(v) for v in values):
        raise ValueError("Use a finite coordinate range")
    return {
        "mean_absolute_offset": math.fsum(abs(v) / len(raw) for v in raw),
        "largest_offset": peak(raw, x),
        "reference_rise": max(a),
        "observed_rise": max(b),
        "largest_rise_change": peak(arc, x),
        "largest_turn_change_degrees": peak(turn, x[1:-1]),
    }


def compare_lid(x, reference_crease, reference_rim, crease, rim):
    """Measure each boundary and the band between them in the same view.

    All distances use the input units. A positive raw offset moves down.
    A negative rise change flattens that part relative to its endpoint chord.
    Turning is sensitive to spacing. Compare only on the same sample grid.
    """
    rows = [list(v) for v in (x, reference_crease, reference_rim, crease, rim)]
    if len(rows[0]) < 3 or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Supply at least three matched samples on each boundary")
    if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v)
           for row in rows for v in row):
        raise ValueError("Use finite numerical coordinates and split at missing samples")
    x, before_a, before_b, after_a, after_b = ([float(v) for v in row] for row in rows)
    if any(u >= v for u, v in zip(x, x[1:])) or not math.isfinite(x[-1] - x[0]):
        raise ValueError("Use strictly increasing x within a finite span")
    result = {"samples": len(x), "crease": _line(x, before_a, after_a),
              "rim": _line(x, before_b, after_b)}
    for name, a, b in (("reference", before_a, before_b), ("observed", after_a, after_b)):
        widths = [j - i for i, j in zip(a, b)]
        if not all(math.isfinite(v) for v in widths):
            raise ValueError("Use a finite band width")
        i = min(range(len(x)), key=widths.__getitem__)
        result[name + "_band"] = {
            "minimum": widths[i], "x": x[i],
            "crossings": [u for u, v in zip(x, widths) if v < 0],
            "touches": [u for u, v in zip(x, widths) if v == 0],
        }
    return result
