"""Track first wet contact for one falling parcel or material patch."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Contact:
    time: float
    xyz: np.ndarray
    normal: np.ndarray
    water_velocity: np.ndarray
    slip: np.ndarray
    closing_speed: float

    def launch(self, forward, up_fraction=.43, forward_fraction=.58, slip_fraction=.5):
        """Return an art-directed world velocity including motion of the trough."""
        aim = np.asarray(forward, dtype=float)
        if aim.shape != (3,) or not np.isfinite(aim).all():
            raise ValueError("Expected one finite 3D forward direction")
        aim = aim - self.normal * np.dot(aim, self.normal)
        norm = np.linalg.norm(aim)
        if norm < 1.e-8:
            raise ValueError("Forward needs a component tangent to the receiving surface")
        if (not np.isfinite([up_fraction, forward_fraction, slip_fraction]).all()
                or up_fraction < 0 or forward_fraction < 0 or slip_fraction < 0):
            raise ValueError("Expected nonnegative launch factors")
        out = up_fraction * self.normal + forward_fraction * aim / norm
        return self.water_velocity + self.slip * slip_fraction + out * self.closing_speed


def first_impact(times, tip_xyz, gap, inward_velocity, normal, receiver_velocity,
                 *, min_speed=.3):
    """Find a crossing with a closing normal velocity using linear interpolation.

    Each row follows the SAME water parcel. gap is signed distance to the
    receiving water, positive in air. Supply outward normals from the trough
    and absolute velocities (falling parcel and receiving water) in m/s.
    """
    times = np.asarray(times, dtype=float)
    gap = np.asarray(gap, dtype=float)
    fields = [np.asarray(field, dtype=float) for field in
              (tip_xyz, inward_velocity, normal, receiver_velocity)]
    if (times.ndim != 1 or len(times) < 2 or gap.shape != times.shape
            or not np.isfinite(times).all() or not np.isfinite(gap).all()
            or np.any(np.diff(times) <= 0) or not np.isfinite(min_speed) or min_speed < 0
            or any(x.shape != (len(times), 3) or not np.isfinite(x).all() for x in fields)):
        raise ValueError("Use strictly increasing seconds, scalar gaps and matching XYZ rows")
    crossing, = np.where((gap[:-1] > 0.) & (gap[1:] <= 0.))
    if gap[0] <= 0. or not len(crossing):
        return None
    j = crossing[0]
    f = gap[j] / (gap[j] - gap[j+1])
    def at(field):
        return field[j] + f * (field[j+1] - field[j])
    p, v, n, w = map(at, fields)
    norm = np.linalg.norm(n)
    if norm < 1.e-8:
        raise ValueError("Check the orientation of the receiving normal")
    n /= norm
    speed = -float(np.dot(v-w, n))
    if speed <= min_speed:
        return None
    return Contact(float(at(times)), p, n, w, v-w + speed*n, speed)
