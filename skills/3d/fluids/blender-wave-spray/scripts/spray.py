"""Persistent surf spray in metres and seconds. NumPy only.

Call emit() once per event, merge the resulting batches and sample any time.
World coordinates are right handed with Z up. Write callback code in the
same coordinates as the inputs. See render_demo.py for a moving source.
"""
from dataclasses import dataclass
import numpy as np


def ease(t):
    t = np.clip(t, 0., 1.)
    return t * t * (3. - 2. * t)


@dataclass(frozen=True)
class Births:
    ids: np.ndarray
    birth: np.ndarray
    origin: np.ndarray
    velocity: np.ndarray
    drag_time: np.ndarray
    radius: np.ndarray
    life: np.ndarray
    wind: np.ndarray


@dataclass(frozen=True)
class Sample:
    """IDs persist until death. Radius is in metres after the life envelope."""
    ids: np.ndarray
    xyz: np.ndarray
    velocity: np.ndarray
    radius: np.ndarray
    age: np.ndarray


def _vector(v):
    a = np.asarray(v, dtype=np.float64)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise ValueError("Expected three finite coordinates")
    return a


def emit(key, birth, origin, velocity, *, wind=(0, 0, 0), groups=80, strands=16,
         spread=(.46, .41, .55), radius=(.0006, .0032), drag_time=.42,
         life=.82, seed=123):
    """A single instantaneous packet from a point on a moving emitter.

    'spread' is a standard deviation in velocity, per axis. A group shares
    one velocity perturbation. Its members fan out in tapered filaments.
    Use a unique, stable nonnegative integer key per packet. Randomness is
    independent of evaluation time, drawing order and other packets.
    """
    if any(not isinstance(k, (int, np.integer)) or not 0 <= k < 2**31
           for k in (key, groups, strands, seed)) or not 0 < int(groups) * int(strands) <= 2**23:
        raise ValueError("Invalid ID or packet size")
    lo, hi = radius
    if not (np.isfinite([birth, lo, hi, drag_time, life]).all()
            and 0 < lo <= hi and life > 0 and drag_time > 0):
        raise ValueError("Use positive radii, life and relaxation time")
    sd = _vector(spread)
    if np.any(sd < 0):
        raise ValueError("Negative spread")
    n = int(groups) * int(strands)
    rand = np.random.default_rng([int(seed), int(key)])
    fan = np.repeat(rand.standard_normal((groups, 3)), strands, axis=0)
    u = rand.random(n)
    # Correlate speeds, timescales and directions within a filament.
    jitter = rand.normal(0., .105, (n, 3))
    base = _vector(velocity)
    velocities = base * (1 + .17 * (u - .5))[:, None] + sd * (fan + jitter)
    sizes = lo + (hi - lo) * rand.random(n)**2.8
    drag = drag_time * (.78 + .33 * sizes / hi + .1 * u)
    ids = int(key) * 2**24 + np.arange(n, dtype=np.int64)
    return Births(ids, np.full(n, float(birth)), np.tile(_vector(origin), (n, 1)),
                  velocities, drag, sizes, life * rand.uniform(.74, 1., n),
                  np.tile(_vector(wind), (n, 1)))


def join(events):
    events = list(events)
    if not events:
        raise ValueError("No events")
    batch = Births(*(np.concatenate([getattr(e, k) for e in events])
                     for k in Births.__annotations__))
    if len(np.unique(batch.ids)) != len(batch.ids):
        raise ValueError("Reused drop IDs")
    return batch


def _flight(batch, i, age):
    """Closed-form solution of dv/dt = (wind-v)/tau + gravity."""
    tau = batch.drag_time[i, None]
    dt = np.asarray(age)[..., None]
    terminal = batch.wind[i] + tau * [0., 0., -9.81]
    difference = batch.velocity[i] - terminal
    fraction = -np.expm1(-dt / tau)
    p = batch.origin[i] + terminal * dt + difference * tau * fraction
    v = batch.velocity[i] - difference * fraction
    return p, v


def sample(batch, time, clearance=None, *, step=.02, fade=.085, observations=None):
    """Sample an arbitrary second, even out of order.

    clearance(xyz[N,3], seconds[N]) returns a signed distance per point,
    positive in air. Retire at the first sampled hit. Keep substeps small
    enough to catch the thinnest surface crossing you care about. Supply the
    same observation times (including shutter samples) on every call for a
    sequence. A hit observed between substeps then retires the drop permanently.
    """
    if not (np.isfinite([time, step, fade]).all() and step > 0 and fade > 0):
        raise ValueError("Need finite time and positive step and fade")
    if observations is not None:
        observations=np.asarray(observations,float)
        if observations.ndim!=1 or not np.isfinite(observations).all():
            raise ValueError("Provide a finite vector of sample times")
    age = time - batch.birth
    i, = np.where((age >= 0) & (age < batch.life))
    if clearance is not None and i.size:
        def distance(p, t):
            d = np.asarray(clearance(p, t))
            if d.shape != t.shape or not np.isfinite(d).all():
                raise ValueError("Clearance must return one finite distance per particle")
            return d

        i = i[distance(batch.origin[i], batch.birth[i]) >= 0.]
        # Fixed history tests from birth. A previous immersion kills the
        # particle even when a later surface has fallen below the droplet.
        for j in range(1, int(np.ceil(age[i].max(initial=0.) / step)) + 1):
            active = age[i] > (j - 1) * step
            k = i[active]
            if not k.size:
                break
            dt = np.minimum(j * step, age[k])
            p, _ = _flight(batch, k, dt)
            hits = np.zeros(len(i), dtype=bool)
            hits[active] = distance(p, batch.birth[k] + dt) <= 0.
            i = i[~hits]
        # A thin moving sheet can cross between fixed birth-relative substeps.
        # Include every preceding exposure too, even for out-of-order renders.
        if observations is not None and len(i):
            relevant=observations[(observations<time) & (observations>batch.birth[i].min())]
            for stamp in np.unique(relevant):
                active=batch.birth[i]<stamp
                k=i[active]
                if not len(k):
                    continue
                p,_=_flight(batch,k,stamp-batch.birth[k])
                hits=np.zeros(len(i),dtype=bool)
                hits[active]=distance(p,np.full(len(k),stamp))<=0.
                i=i[~hits]
    p, v = _flight(batch, i, age[i])
    # Fade by projected area. Water crossings are occluded by geometry.
    area = ease(age[i] / np.minimum(.018, batch.life[i] * .25))
    area *= ease((batch.life[i] - age[i]) / fade)
    return Sample(batch.ids[i], p, v, batch.radius[i] * np.sqrt(area), age[i])


def _tent(a, axis, cells):
    """Convolve with a unit-sum triangular kernel, zero outside the box."""
    for _ in range(2):
        pad = [(0, 0)] * 3
        pad[axis] = (cells, cells)
        b = np.pad(a, pad)
        cs = np.cumsum(b, axis=axis, dtype=np.float64)
        width = 2 * cells + 1
        stop = [slice(None)] * 3
        stop[axis] = slice(width - 1, None)
        a = cs[tuple(stop)].copy()
        stop[axis] = slice(1, None)
        a[tuple(stop)] -= cs.take(range(a.shape[axis] - 1), axis=axis)
        a = (a / width).astype(np.float32)
    return a


def density(frame, lower, shape, h, *, gain=1., blur=(1, 2, 1)):
    """Area-weighted mist in a fixed world grid. Output units are 1/m.

    The centre of voxel [0,0,0] is 'lower'. Each point contributes to eight
    neighbours, then gets two box passes per axis. 'gain' is artistic and
    dimensionless. Leave 2*blur+1 cells of clearance on either side.
    """
    lower = _vector(lower)
    if (len(shape) != 3 or len(blur) != 3 or
            any(not isinstance(q, (int, np.integer)) for q in (*shape, *blur))
            or min(shape) < 2 or min(blur) < 0 or max(blur) > 32
            or max(shape) > 2048 or int(np.prod(shape)) > 16_000_000
            or not np.isfinite([h, gain]).all() or h <= 0 or gain < 0):
        raise ValueError("Invalid grid, use at most 16 M cells")
    a = np.zeros(shape, np.float32)
    x = (frame.xyz - lower) / h
    keep = np.all((x > -1) & (x < shape), axis=1)
    x = x[keep]
    area = np.pi * frame.radius[keep]**2 * gain / h**3
    at = np.floor(x).astype(np.int32)
    w = x - at
    for offset in np.ndindex(2, 2, 2):
        ijk = at + offset
        inside = np.all((ijk >= 0) & (ijk < shape), axis=1)
        amount = area * np.prod(np.where(offset, w, 1. - w), axis=1)
        np.add.at(a, tuple(ijk[inside].T), amount[inside])
    for axis, radius in enumerate(blur):
        if radius:
            a = _tent(a, axis, radius)
    return np.maximum(a, 0.)


def transmission(field, h, axis=1):
    """Direct transmission through a complete axis-aligned column. No in-scatter."""
    if not np.isfinite(h) or h <= 0 or np.any(field < 0) or not np.isfinite(field).all():
        raise ValueError("Need nonnegative coefficients and a positive step")
    return np.exp(-h * np.sum(field, axis=axis, dtype=np.float64))
