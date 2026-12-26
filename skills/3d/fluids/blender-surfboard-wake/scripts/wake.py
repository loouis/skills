"""Moving fin and rail emitters. Metres, seconds, Z up, world space, NumPy only.

See references/method.md for the two callbacks and the limits of this model.
A rig gives *past* releases. A water field alone transports the old trail.
"""
from dataclasses import dataclass
import numpy as np


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def ease(x):
    q = np.clip(x, 0., 1.)
    return q * q * (3. - 2. * q)


def capture_grid(frame, first, seconds_per_frame, life, substeps=4):
    """Stable acquisition times with one interval of history beyond the oldest release.

    Use a fixed first-frame origin for every evaluation. A fractional frame
    can require the next key as well as the previous one for interpolation.
    """
    if (not np.isfinite([frame,first,seconds_per_frame,life]).all()
            or seconds_per_frame<=0 or life<=0
            or not isinstance(substeps,int) or substeps<1):
        raise ValueError("Check time, lifetime and substep count")
    stamp=frame-first
    start=int(np.floor(substeps*(stamp-life/seconds_per_frame)))-1
    stop=int(np.ceil(substeps*stamp))
    ticks=np.arange(start,stop+1)
    return first+ticks/substeps, (ticks/substeps)*seconds_per_frame, stamp*seconds_per_frame


@dataclass
class Edge:
    """One moving release polyline. Tip first for fins. Tail first for rails.

    side=0: fin. side=+1 or -1: rail in the direction +/- (up x travel).
    A stable positive key prevents a hidden emitter changing its neighbours.
    """
    key: int
    times: np.ndarray
    points: np.ndarray
    side: int = 0

    def __post_init__(self):
        self.times = np.asarray(self.times, dtype=float)
        self.points = np.asarray(self.points, dtype=float)
        if self.side not in (-1, 0, 1) or not isinstance(self.key, int) or self.key < 1:
            raise ValueError("Give each edge a positive integer key and side -1, 0 or 1")
        if (self.times.ndim != 1 or self.times.size < 2 or
                not np.isfinite(self.times).all() or np.any(np.diff(self.times) <= 0)):
            raise ValueError("Use two or more strictly increasing times")
        if (self.points.ndim != 3 or self.points.shape[0] != len(self.times) or
                self.points.shape[1] < 2 or self.points.shape[2] != 3 or
                not np.isfinite(self.points).all()):
            raise ValueError("Expected world positions with shape (times, markers, 3)")
        if np.any(np.linalg.norm(np.diff(self.points, axis=1), axis=2) < 1e-7):
            raise ValueError("Adjacent markers coincide")

    def sample(self, t, u):
        """Piecewise linear path and velocity at marker coordinate u in [0,1]."""
        t, u = np.broadcast_arrays(np.atleast_1d(t), np.atleast_1d(u))
        if (t.ndim != 1 or not np.isfinite(t).all() or not np.isfinite(u).all() or
                np.any((t < self.times[0]) | (t > self.times[-1]) | (u < 0) | (u > 1))):
            raise ValueError("Sample inside the edge history and span")
        k = np.clip(np.searchsorted(self.times, t, side="right") - 1, 0, len(self.times)-2)
        dt = self.times[k+1] - self.times[k]
        w = u * (self.points.shape[1]-1)
        j = np.minimum(w.astype(int), self.points.shape[1]-2)

        def at(i):
            p = self.points[i, j]
            return p + (self.points[i, j+1] - p) * (w-j)[:, None]
        a, b = at(k), at(k+1)
        v = (b-a)/dt[:, None]
        return a + v*(t-self.times[k])[:, None], v


class FlatWater:
    """Uniform horizontal current. Replace both methods for a wave."""
    def __init__(self, current=(0., 0.)):
        self.flow = np.array([*current, 0.], float)
        if self.flow.shape != (3,) or not np.isfinite(self.flow).all():
            raise ValueError("Give the two horizontal current components")

    def velocity(self, t, p):
        return np.broadcast_to(self.flow, p.shape)

    def surface(self, t, p):
        return p[:, 2], np.broadcast_to((0., 0., 1.), p.shape)


def boundary(water, t, p):
    d, n = water.surface(t, p)
    d, n = np.asarray(d), np.asarray(n)
    if (d.shape != t.shape or n.shape != p.shape or
            not np.isfinite(d).all() or not np.isfinite(n).all() or
            np.any(np.abs(np.linalg.norm(n, axis=1) - 1.) > .01)):
        raise ValueError("Expected signed distance and unit outward normal at each point")
    return d, n


def drift(water, t, p):
    v = np.asarray(water.velocity(t, p))
    if v.shape != p.shape or not np.isfinite(v).all():
        raise ValueError("Return a finite velocity for each position")
    return v


def births(key, seed, rate, t, life):
    """One stable random packet per time slot even across t=0 and in reverse."""
    lo, hi = int(np.floor((t-life)*rate)), int(np.floor(t*rate))
    slots = np.arange(lo, hi+1, dtype=np.int64)
    q = np.empty((len(slots), 14))
    # Blocks keep memory and seeking costs independent of shot length.
    for b in np.unique(slots // 1024):
        row = slots // 1024 == b
        rng = np.random.default_rng([seed, key, int(b) % (1 << 64)])
        q[row] = rng.random((1024, q.shape[1]))[slots[row] % 1024]
    born = (slots + q[:, 0]) / rate
    use = (born <= t) & (born > t - life)
    return slots[use], born[use], q[use]


def advect(water, pos, birth, now, step, on_surface=False):
    """Midpoint integration on a per-birth clock, with a final fractional step."""
    p = pos.copy()
    for j in range(int(np.ceil((now-birth).max(initial=0.) / step))):
        tick = birth + j*step
        i = tick < now
        if not i.any():
            break
        t = tick[i]
        h = np.minimum(now-t, step)
        mid = p[i] + .5*h[:, None]*drift(water, t, p[i])
        p[i] += h[:, None]*drift(water, t+.5*h, mid)
        if on_surface:
            d, n = boundary(water, t+h, p[i])
            p[i] -= d[:, None]*n
    return p


def flight(water, start, velocity, birth, now, step):
    """Ballistic drops. Stop at the first bracketed return to the water."""
    def at(k, dt):
        p = start[k]+dt[:,None]*velocity[k]
        p[:,2] -= 4.905*dt**2
        return p

    age = now-birth
    landed = np.zeros(len(birth),bool)
    stop = age.copy()
    for j in range(int(np.ceil(age.max(initial=0.) / step))):
        i = np.flatnonzero((~landed) & (age>j*step))
        if len(i)==0:
            break
        h = np.minimum(age[i], (j+1)*step)
        d, _ = boundary(water, birth[i]+h, at(i, h))
        hit = i[d<=0.]
        if len(hit):
            hi = h[d<=0.]
            lo = hi*0.+j*step
            for _ in range(10):
                m = (lo+hi)/2
                sd, _ = boundary(water,birth[hit]+m,at(hit, m))
                hi, lo = np.where(sd<=0., m, hi), np.where(sd>0., m, lo)
            stop[hit] = hi
            landed[hit] = True
    p = at(np.arange(len(age)), stop)
    if landed.any():
        t = birth[landed] + stop[landed]
        d, n = boundary(water, t, p[landed])
        hit = p[landed]-d[:,None]*n
        p[landed] = advect(water, hit, t, now, step, on_surface=True)
    return p, landed


def cloud(edge, now, water, *, seed=3, rate=36000, life=.21,
          step=1/100, speed_scale=7., radius_scale=1., peel=0.):
    """Evaluate one edge. Returns arrays indexed by persistent slot ID.

    Nominal candidate rate per simulation second. 'peel' is an optional signed
    lateral deflection in metres, tapering to zero 14 cm from the blade.
    """
    if not np.all(np.isfinite([now, life, step, speed_scale, radius_scale, peel])):
        raise ValueError("Non-finite wake setting")
    if (not isinstance(seed, int) or seed < 0 or not isinstance(rate, int) or
            rate < 1 or min(life, step, speed_scale, radius_scale) <= 0):
        raise ValueError("Use a nonnegative seed and positive rates, scales and times")
    if edge.times[0] > now-life+1e-9 or edge.times[-1] < now-1e-9:
        raise ValueError("Capture the entire release history before sampling the wake")
    ids, b, q = births(edge.key, seed, rate, now, life)
    fin = edge.side == 0
    # Most fin emissions are near the tip, a few trace the upper trailing edge.
    u = q[:, 1]**4 if fin else q[:, 1]**1.8
    origin, board = edge.sample(np.clip(b, edge.times[0], edge.times[-1]), u)
    d, up = boundary(water, b, origin)
    relative = board - drift(water, b, origin)
    tangent = relative - up*(relative*up).sum(1)[:, None]
    speed = np.linalg.norm(tangent, axis=1)
    # Cut off emissions on a dry blade. A rail sprays only at wet contact.
    touch = ease(-d/.006) if fin else ease(-d/.004)*ease((d+.052)/.035)
    probability = touch*np.clip((speed-.16)/speed_scale, 0., 1.)
    use = q[:, 2] < probability
    ids, b, q, origin, d, up, tangent, speed, u = (
        v[use] for v in (ids, b, q, origin, d, up, tangent, speed, u))
    age = now-b
    s = age*speed
    side = np.cross(up, unit(tangent))
    # Emission neighbours form coherent patches along each strand.
    phase = edge.key*4.7 + 2*np.pi*b
    vein = np.floor(q[:, 3]*5)*2*np.pi/5.
    pulse = np.sin(7*phase + vein) + .51*np.sin(23*phase) + .18*np.sin(53*phase)
    burst = .19 + .81*ease(.55 + .49*pulse)
    if fin:
        p = advect(water, origin, b, now, step)
        spread = (1-np.exp(-s/.19))*(.003 + .020*s)
        spin = vein + 14*age + 5*phase + .19*q[:, 4]
        width = spread*(.32 + 2.4*q[:, 5]**3)
        lateral = width*(q[:, 6]+q[:, 7]-1.) + spread*(.6*np.sin(spin)+.52*pulse)
        lateral += peel*np.sin(np.pi*np.minimum(s/.14, 1.))**2*(q[:, 8] < .28)
        rise = width*(q[:, 8]+q[:, 9]-1.) + spread*.49*np.cos(spin)
        rise += .52*np.maximum(-d, 0.)*(1.-np.exp(-age/.17))
        p = p + side*lateral[:, None] + up*rise[:, None]
        # Exclude air that has left the water. Surface froth is a separate layer.
        dist, _ = boundary(water, np.full_like(b, now), p)
        gap = .18+.82*ease(.43+.58*np.sin(19.*phase)+.28*np.cos(37.*phase))
        strength = ease(-dist/.002)*(.49+.51*burst)*(1.-(1.-gap)*ease(s/.13))
        radius = .00028 + .00108*q[:, 10]**2.6 + .00036*q[:, 11]**9
        wet = dist < 0.
    else:
        # Lift from the wet rail, then return along world gravity.
        start = origin - d[:, None]*up
        lift = speed*(.012+.125*q[:, 6]**2)*(.58+.6*burst)
        lateral = edge.side*speed*(.048+.245*q[:, 7])*(.7+.55*burst)
        launch = side*lateral[:, None] + .5*tangent + drift(water, b, start) + lift[:,None]*up
        p, wet = flight(water, start, launch, b, now, step)
        strength = (.25+.75*burst)*np.where(wet, .75, 1.)
        radius = (.0005+.00142*q[:, 10]**2+.0011*q[:, 11]**8)*np.where(wet, 1.20, 1.)
    # Shrinking cross-section gives a continuous ageing envelope.
    strength *= 1.-ease((age/life-.4)/.6)
    r = radius*radius_scale*np.sqrt(np.maximum(0., strength))
    return dict(id=ids, born=b, source=origin, span=u, position=p, radius=r, wet=wet)


def apparent_diameter(radius, focal_px, axial_depth):
    """Pinhole estimate in pixels before the filter, near the optical axis."""
    if (not np.all(np.isfinite(axial_depth)) or np.any(np.asarray(axial_depth) <= 0)
            or not np.all(np.isfinite(radius)) or np.any(np.asarray(radius) < 0)
            or not np.isfinite(focal_px) or focal_px <= 0):
        raise ValueError("Expected non-negative radii, positive depth and focal length")
    return np.asarray(radius) * (2*focal_px) / np.asarray(axial_depth)
