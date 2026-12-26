"""Local shoreward lean of a plunging sheet, in the wave's moving coordinates.

Use the same mapping for attached spray sources and the landing footprint.
The caller selects the bounds from a section through the falling sheet.
"""
from dataclasses import dataclass
import math

import numpy as np


def ease(x):
    s = np.clip(x, 0.0, 1.0)
    return s * s * (3.0 - 2.0 * s)


@dataclass(frozen=True)
class Foot:
    x: float          # shoreward location at the centre of the landing
    z: float          # height of the foot
    fall: float       # height from the foot to the fixed upper sheet
    half_width: float # full effect within half this distance, zero beyond it
    reach: float      # fade from the impact to this far into the unbroken side
    degrees: float    # angle of the extra horizontal run over the fall

    trail: float = 0. # optional fade behind landing, zero keeps full follow-through

    def __post_init__(self):
        if (not all(map(math.isfinite, vars(self).values())) or
                min(self.fall, self.half_width, self.reach) <= 0 or self.trail < 0 or abs(self.degrees) >= 89):
            raise ValueError("Use finite lengths, positive spans and a small angle")
        # The lateral fade spans half_width/2. max slope of ease = 1.5.
        if 3.0 * abs(self.run) >= self.half_width:
            raise ValueError("This lean may fold the mesh. Widen the fade or reduce the angle.")

    @property
    def run(self):
        return self.fall * math.tan(math.radians(self.degrees))

    def shift(self, points, weight=1.0):
        p = np.asarray(points, float)
        if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
            raise ValueError("Expected finite N by 3 coordinates")
        if not 0 <= weight <= 1:
            raise ValueError("Use a time weight in [0, 1]")
        x, y, z = p.T
        across = ease(2.0 * (1.0 - abs(x - self.x) / self.half_width))
        along = ease(1.0 - y / self.reach)
        if self.trail > 0.:
            along *= ease(1.0 + y / self.trail)
        up = (z - self.z) / self.fall
        # Hold the top and bottom. Fade below the surface as well.
        down = (1.0 - ease(up)) * ease(1.0 + up)
        return weight * self.run * across * along * down

    def move(self, points, weight=1.0):
        delta = self.shift(points, weight)
        out = np.array(points, dtype=float, copy=True)
        out[:, 0] += delta
        return out


def material_masks(vertices, normals, sea, height):
    """Generic grading masks. Preserve the original launch coordinates separately."""
    if not np.isfinite(height) or height <= 0:
        raise ValueError("Expected a positive height above still water")
    h = (vertices[:, 2] - sea) / height
    upward = np.clip(normals[:, 2], 0., 1.)
    flat = ease((upward - .72) / .25) * (1. - ease((h - .06) / .5))
    return {"open": flat, "up": ease((h + .20) / 1.2),
            "pull": (1. - flat) * ease((h + .25) / .55)}
