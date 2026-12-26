"""Tools for fitting a board to water and a two-link leg to a planted ankle.

Use metres, seconds and radians. Deck local axes are X nose, Y left and Z up.
The pure functions require NumPy only.
"""
import math
import numpy as np


def vec(x):
    x = np.asarray(x, dtype=float)
    if x.shape != (3,) or not np.all(np.isfinite(x)):
        raise ValueError("Expected one finite 3D point")
    return x


def unit(x):
    d = np.linalg.norm(vec(x))
    if d < 1.e-8:
        raise ValueError("Direction is undefined")
    return x / d


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t**3 * (10. - 15.*t + 6.*t*t)


def pose_time(output, start, end, skip):
    """Progressively advance a performance by skip seconds over [start, end].

    The first two derivatives match ordinary time at both joins. Apply to pose
    only. Resample the sea, camera exposure, spray and contacts separately.
    """
    t = np.asarray(output, dtype=float)
    if (not np.isfinite(t).all() or not np.isfinite([start,end,skip]).all()
            or start >= end or skip < 0):
        raise ValueError("Require increasing times and a non-negative skip")
    return t + skip*smooth((t-start)/(end-start))


def knee(hip, ankle, pole, thigh, shin):
    """World or local positions in one frame. Pole is a point on the bend side."""
    a, b, p = map(vec, (hip, ankle, pole))
    distance = np.linalg.norm(b-a)
    if (not np.isfinite([thigh, shin]).all() or
            not abs(thigh-shin)+1.e-7 < distance < thigh+shin-1.e-7):
        raise ValueError("Unreachable or locked leg. Move the hip or the stance.")
    line = (b-a)/distance
    side = unit(p-a-line*np.dot(p-a,line))
    x = (thigh**2 - shin**2 + distance**2)/(2*distance)
    return a + x*line + math.sqrt(max(0., thigh**2-x*x))*side


def sample(plane, xy):
    z = np.asarray(plane(xy[...,0], xy[...,1]), dtype=float)
    if z.shape != xy.shape[:-1] or not np.isfinite(z).all():
        raise ValueError("Return one finite support height per position")
    return z


def seat(position, velocity, surface, underside, roll=0., trim=0., wet=.46):
    """Find a deck transform given a surf line and samples on the lower hull.

    Supply one local wettable surface z=surface(x,y). Sample both rails and
    stringer under the stance. wet is the requested fraction at or below water.
    Return deck origin, orthonormal basis (columns), and signed freeboard in m.
    """
    p = np.asarray(position, float)
    v = np.asarray(velocity, float)
    feet = np.asarray(underside, float)
    if (p.shape != (2,) or v.shape != (2,) or not np.isfinite([p,v]).all()
            or np.linalg.norm(v)<1.e-7 or feet.ndim!=2 or feet.shape[1]!=3
            or len(feet)<3 or not np.isfinite(feet).all()
            or np.linalg.matrix_rank(feet[:,:2]-feet[:,:2].mean(0))<2
            or not 0.<wet<1. or not np.isfinite([roll,trim]).all()):
        raise ValueError("Check horizontal position, velocity, hull footprint and wet fraction")
    d = .02
    h = sample(surface, p + d*np.array([[1,0],[-1,0],[0,1],[0,-1]]))
    dx, dy = (h[0]-h[1])/(2*d), (h[2]-h[3])/(2*d)
    z = unit([-dx,-dy,1.])
    x = unit([v[0],v[1],dx*v[0]+dy*v[1]])
    y = unit(np.cross(z,x))
    x, z = x*math.cos(trim)+z*math.sin(trim), z*math.cos(trim)-x*math.sin(trim)
    y, z = y*math.cos(roll)+z*math.sin(roll), z*math.cos(roll)-y*math.sin(roll)
    if z[2] <= 0.:
        raise ValueError("Upside-down deck")
    axes = np.column_stack((x,y,z))
    offsets = feet @ axes.T
    needs = sample(surface, offsets[:,:2]+p) - offsets[:,2]
    height = np.quantile(needs, 1.-wet)
    return np.r_[p,height], axes, height-needs


def contact(sole, target, deck_normal):
    """Signed separation above a matched deck point and in-plane slip distance."""
    delta = vec(sole)-vec(target)
    n = unit(deck_normal)
    gap = np.dot(delta, n)
    return float(gap), float(np.linalg.norm(delta-gap*n))


def travel(centres, widths):
    """Summarize ordered, pre-occlusion projections in pixels. No aesthetic score."""
    c, w = np.asarray(centres, float), np.asarray(widths, float)
    if (c.ndim!=2 or c.shape[1]!=2 or len(c)<2 or w.shape!=(len(c),)
            or not np.isfinite(c).all() or not np.isfinite(w).all() or np.min(w)<=0):
        raise ValueError("Supply two or more finite pixel pairs and positive hull widths")
    return dict(delta_px=(c[-1]-c[0]).tolist(), path_px=float(np.linalg.norm(
        np.diff(c,axis=0),axis=1).sum()), width_end_ratio=float(w[-1]/w[0]),
        min_width_ratio=float(min(w)/w[0]), travel_in_boards=float(np.linalg.norm(
        c[-1]-c[0])/w[0]))


def from_track(row, deck_clearance=.046):
    """Convert one Blender Barrel Wave ride_path row to a deck pose in riding space.

    The incoming deck field is a normal. The up field is the rider's balance cue.
    Apply the same riding-to-world transform to the complete result as to the wave.
    """
    if not np.isfinite(deck_clearance):
        raise ValueError("Clearance must be finite")
    z = unit(row["deck"])
    forward = vec(row["nose"])
    x = unit(forward-z*np.dot(z,forward))
    return vec(row["loc"])+deck_clearance*z, np.column_stack((x,np.cross(z,x),z))
