"""Procedural cross-section, submerged air and optical controls. Units are SI."""

import numpy as np


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def window(rays, normals, ior=1.333):
    """Unit directions leaving water and their validity at a single boundary.

    Camera rays point out from the lens. Normals point from water to air.
    Invalid exits (including grazing and reflected rays) return zero vectors.
    Check subsequent obstructions separately on folded surfaces.
    """
    if not np.isfinite(ior) or ior <= 1:
        raise ValueError("Expected water/air IOR > 1")

    def unit(a):
        a = np.asarray(a, float)
        if a.ndim == 0 or a.shape[-1] != 3 or not np.isfinite(a).all():
            raise ValueError("Expected finite triples")
        m = np.linalg.norm(a, axis=-1, keepdims=True)
        if np.any(m == 0):
            raise ValueError("Zero direction")
        return a / m

    v, n = unit(rays), unit(normals)
    c = (v * n).sum(axis=-1)
    bend = ior * (v - n * c[..., None])
    residual = 1 - (bend * bend).sum(axis=-1)
    ok = (c > 0) & (residual > 1e-12)
    return np.where(ok[..., None], bend + n * np.sqrt(np.maximum(0., residual))[..., None], 0.), ok


def sky_patch(ray, normal, ior, azimuth=110., elevation=8., half_width=12.):
    """A directional light test through a single smooth boundary.

    Angles are in degrees. Azimuth is measured from +X towards +Y.
    Return the unpolarised transmitted power fraction times a Gaussian sky
    patch, before occluders, absorption and scatter. This is a relative
    direction test. It omits solid-angle conversion for radiance.
    """
    if not np.isfinite([azimuth, elevation, half_width]).all():
        raise ValueError("Expected finite angular settings")
    if not (0 <= elevation <= 90 and 0 < half_width <= 90):
        raise ValueError("Expected sky elevation in [0, 90] and half-width in (0, 90]")
    outgoing, valid = window(ray, normal, ior)
    r, n = np.asarray(ray, float), np.asarray(normal, float)
    r = r / np.linalg.norm(r, axis=-1, keepdims=True)
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    ci = np.where(valid, (r*n).sum(axis=-1), 1.)
    ct = np.where(valid, (outgoing*n).sum(axis=-1), 1.)
    rs = ((ior*ci - ct)/(ior*ci + ct))**2
    rp = ((ior*ct - ci)/(ior*ct + ci))**2
    a, h, w = np.deg2rad([azimuth, elevation, half_width])
    light = np.array([np.cos(a)*np.cos(h), np.sin(a)*np.cos(h), np.sin(h)])
    angle = np.arccos(np.clip((outgoing*light).sum(axis=-1), -1., 1.))
    relative = (1 - .5*(rs + rp)) * np.exp2(-(angle/w)**2)
    return np.where(valid & (outgoing[..., 2] > 0.), relative, 0.)

def concentrate(air, strength=0.15):
    """Move entrained air into denser neighbours without crossing empty space.

    Equal-volume cells in xyz order. Each internal face contributes a single
    transfer with opposite signs. All fluxes read the same input state. A donor
    cannot lose more than strength times its contents over all six faces, and a
    receiver cannot take more than the same fraction of its spare capacity.
    """
    a = np.asarray(air, dtype=np.float32)
    if a.ndim != 3 or min(a.shape) < 1 or not np.isfinite(a).all():
        raise ValueError("Expected a finite 3D air field")
    if not (0 <= strength <= 1) or a.min() < 0 or a.max() > 1:
        raise ValueError("Strength and air fractions must be within [0, 1]")
    b = a.copy()
    for k in range(3):
        p = np.moveaxis(a, k, 0)
        q = np.moveaxis(b, k, 0)
        x, y = p[:-1], p[1:]
        bias = (y - x) / (x + y + 1e-12)
        flux = strength / 6 * np.minimum(np.minimum(x, y), 1 - np.maximum(x, y)) * bias
        q[:-1] -= flux
        q[1:] += flux
    return b


def shape(x, t):
    """The breaking front travels towards negative x, shore is positive y."""
    age = t + x / 4.6 + 0.2
    drift = 0.9 * t - 2.28*np.tanh(x*.40) + .077*np.sin(x*2.1 + .8*t)
    return age, drift


def surface(t, size=289):
    """Closed ocean body. The top traverses the outside, lip, cavity and trough.

    Each yz point on the curve has one address along the wet skin. The meshing
    order is independent of the local slope, including vertical tangents.
    """
    controls = np.array([
        [-100, .04], [-4, .04], [-2.8, .10], [-1.8, .31], [-.9, .75],
        [.02, 1.30], [.76, 1.48], [1.29, 1.32], [1.63, .94],
        [1.74, .55], [1.68, .11], [1.55, .12], [1.42, .48],
        [1.18, .75], [.83, .85], [.51, .71], [.26, .33], [.22, -.02],
        [.41, -.30], [.81, -.42], [1.4, -.44], [2.2, -.38], [4, -.1],
        [7, .05], [100, .04],
    ])
    # Avoid Catmull-Rom overshoot where the distant lengths jump.
    tangent = .5 * (controls[2:] - controls[:-2])
    chord = np.linalg.norm(np.diff(controls, axis=0), axis=1)
    tangent *= np.minimum(1, np.minimum(chord[1:], chord[:-1]) / np.linalg.norm(tangent, axis=1))[:, None]
    tangent = np.vstack([controls[1] - controls[0], tangent, controls[-1] - controls[-2]])
    u = np.linspace(0, len(controls)-1, size)
    j = np.minimum(u.astype(int), len(controls)-2)
    q = (u - j)[:, None]
    h = q*q*(3-2*q)
    yz = ((1-h)*controls[j] + h*controls[j+1]
          + q*(1-q)*((1-q)*tangent[j] - q*tangent[j+1]))
    xs = np.r_[-110., np.linspace(-7, 7, size), 110.]
    x = np.broadcast_to(xs[:, None], (len(xs), size))
    age, drift = shape(x, t)
    y = yz[:, 0] + drift
    broken = ramp(-.15, .42, age)
    curl = np.exp(-((u-10.4)/2.2)**2)
    z = yz[:, 1] - (.36*broken - .38*(1-broken))*curl
    z += .025 * np.sin(x * 4.2 + u * .75) + .011 * np.sin(11 * x - u * 1.9 + t)
    distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(yz, axis=0), axis=1))]
    xyz = np.stack((x, y, z), axis=-1)
    stretch = x*.13 + distance - 1.3*t
    coords = np.stack((x, stretch, np.zeros_like(x)), axis=-1)
    return xyz, coords, np.exp(-((u - 10.)/4.0)**2)[None, :] + 0 * x


def disorder(u, v, w):
    """Compact continuous waves at oblique angles. No time or frame seed."""
    return (.38*np.sin(4.7*u + 2.8*v - 3.1*w)
            + .32*np.cos(5.1*v + 1.3*w - 3.3*u)
            + .23*np.cos(5.2*w - .7*u - 3.7*v)
            + .22*np.sin(2.9*u + 3.5*v + 4.4*w))


def plume(x, y, z, t):
    """An analytic air proxy under a rolling contact, for optical studies only."""
    age, shift = shape(x, t)
    return _curl(x, y - shift - 1.56, z, age, t)


def _curl(x, cx, z, age, t):
    mature = ramp(-.28, .55, age)
    side = x + .17*t
    # Invert a cross-section vortex around the local impact centre.
    cz = z + .59 + .48*mature
    radius = np.hypot(cx, cz)
    angle = -(.83 + 2.2*t + .4*np.sin(side * 3.1)) / (1 + 1.8*radius*radius)
    a, b = np.cos(angle), np.sin(angle)
    v = cx*a - cz*b
    w = cz*a + cx*b
    broad = disorder(side*1.27, v*.94, w*.61)
    fine = disorder(2.8*side - .63*broad, v*1.72, w*1.91 - .41*broad)
    d = .24*broad + .093*fine
    u1 = side + d*.62
    v1 = v + .16*disorder(w*1.62, side, v*1.32) + .063*fine
    w1 = w + .12*disorder(v, w*2.27, side*1.52) + .07*fine
    n = disorder(u1*4.8, v1*4., w1*3.1)
    grain = disorder(u1*12.+n, v1*10., w1*7.5)
    cut = d + .10*n + .064*grain
    # Broader near the impact. Lower flutes turn with the cross-section.
    body = .65*mature + .15 - np.hypot(v + .03, w*1.07) + 1.3*cut
    split = disorder(u1*2.77 + .48*n, v1*.94, w1*.49)
    fork = ramp(-.35, .46, split + .30*fine + .25*n + .18*grain)
    slit = ramp(-.28, .32, split - .35*fine + .2*n)
    rim = .21 - np.abs(body + .035)
    core = ramp(.0, .34, body)
    edge = ramp(.0, .22, rim) * ramp(-.26, .5, broad + .44*fine + .28*n)
    lane = ramp(-.55, .3, .24 + fine + .58*n + .48*grain)
    column = ramp(-.10, .22, .31 + .20*mature + .8*cut - np.abs(cx))
    foot = ramp(-.7, .55, cz + .8*cut)
    cloud = (.56*core + .78*edge + .68*column*foot) * (.04+1.21*fork)
    # Keep the cloud under the trough and tear the submerged edge.
    top = ramp(.39, .57, -z - .035*np.sin(2.3*x + cx))
    # Form narrower branches into the base where the main fold opens.
    fingers = ramp(-.08, .04, body + .19 + .07*n) * slit
    filaments = ramp(.52, 1., grain + .5*n + .3*broad) * fingers
    young = disorder(5.9*u1 + .55*n, 2.61*v1 + .53*fine, 2.4*w1)
    pores = ramp(-.24, .42, grain + .5*fine - .35*n + .13)
    branching = ramp(-.15, .25, split + .2*grain + .9*young)
    stem = cloud*(.02 + .98*lane)*(.06 + 1.28*pores)*(.038 + 1.08*branching)
    return np.minimum(1., stem + .66*filaments) * ramp(-.20, .21, age + .42*cut) * top


def contact_grid(wet, origin, step, impact, age, *, crest_offset=0., scale=1.):
    """Attach an illustrative near-field roll to measured impact samples.

    Coordinate contract for a host wave: X towards shore, Y along the crest,
    Z up. wet is a boolean XYZ array containing safe underwater voxel centres
    with dry boundaries inset by the interpolation footprint. impact[j] is
    the (X, Z) source advected to this instant at Y index j. age[j] is
    physical time after contact on that line. A nonpositive age disables it.
    crest_offset converts local crest coordinates to water-travel coordinates.
    All lengths are in metres. scale changes the dimensions of the vortex.

    The output is a shaped, normalised density proxy, not a prediction of
    mixing or a volume-preserving integrator across frames.
    """
    mask = np.asarray(wet)
    if mask.dtype.kind != 'b' or mask.ndim != 3 or min(mask.shape) < 4:
        raise ValueError("Use a boolean XYZ wet mask with at least four cells per axis")
    sizes = mask.shape
    o = np.asarray(origin, float)
    source = np.asarray(impact, float)
    age = np.asarray(age, float)
    if o.shape != (3,) or source.shape != (sizes[1], 2) or age.shape != (sizes[1],):
        raise ValueError("Expected an XYZ origin and one XZ source and age per Y index")
    if not all(np.isfinite(v).all() for v in [o, source, age, step, crest_offset, scale]):
        raise ValueError("The grid and all contacts must be finite")
    if step <= 0 or scale <= 0:
        raise ValueError("Cell size and scale must be positive")
    axes = [(np.arange(n, dtype=float) * step + coord) for n, coord in zip(sizes, o)]
    field = np.zeros(sizes, dtype=np.float32)
    x, z = axes[0][:, None, None], axes[2][None, None, :]
    for j in range(0, sizes[1], 16):
        v = slice(j, j+16)
        seconds = age[None, v, None]
        if not np.any(seconds > 0.):
            continue
        # Rotate the proxy from crest-right into shore-first coordinates.
        side = -(axes[1][None, v, None] + crest_offset) / scale
        down = (z - source[None, v, 1, None]) / scale
        margin = np.maximum(0., seconds)
        centre = (x - source[None, v, 0, None]) / scale
        a = _curl(side, centre, down - .46, margin, margin)
        field[:, v] = a * mask[:, v] * ramp(0, .115, seconds)
    # Fade the edges of the simulation box. A near/far pair can instead use
    # complementary weights, w*near + (1-w)*far, on the overlap.
    for axis, count in enumerate(sizes):
        cells = np.arange(count)
        weight = ramp(0, min(4, (count-1)/2), np.minimum(cells, count-1-cells))
        np.moveaxis(field, axis, -1)[...] *= weight
    return field


def air_grid(t, step=.022):
    """Return normalised proxy air and voxel-zero centre in metres."""
    if not np.isfinite(t) or abs(t) > .5 or not .012 <= step <= .08:
        raise ValueError("Study interval is ±0.5 s with a grid step from .012 to .08 m")
    lo, hi = np.array([-4., -1.25, -2.64]), np.array([6., 4.24, -.27])
    x, y, z = [np.arange(a, b, step, dtype=np.float32) for a, b in zip(lo, hi)]
    grid = np.zeros((x.size, y.size, z.size), np.float32)
    # The lowest allowed wet skin across all the profiles in this study is
    # about -0.49 m. One extra voxel keeps the interpolated field submerged.
    ceilings = ramp(.49 + step, .61 + step, -z)
    ends = [x[-1], y[-1], z[-1]]
    # Chunking changes only memory use, not the surface or birth times.
    for i in range(0, x.size, 16):
        slab = x[i:i+16, None, None]
        y1, z1 = y[None, :, None], z[None, None, :]
        a = plume(slab, y1, z1, t)
        for k, c in enumerate((slab, y1, z1)):
            a *= ramp(.02, .3, np.minimum(c - lo[k], ends[k] - c))
        grid[i:i+len(slab)] = a * ceilings
    return grid, lo


def bubbles(t, count=290000, seed=242):
    """Point details carried with the inverse vortex of the volume.

    Returns xyz, radii and stable particle IDs. A deterministic set of source
    positions is used for every frame. Opacity follows air by shrinking radii.
    """
    rng = np.random.default_rng(seed)
    rest = rng.uniform((-3.6, -1.55, -1.35), (4.45, 1.55, 1.35), size=(count, 3))
    side, v, w = rest.T
    x = side - .17*t
    age, shift = shape(x, t)
    phi = (.83 + 2.2*t + .4*np.sin(side*3.1)) / (1 + 1.8*(v*v + w*w))
    y = v*np.cos(phi) - w*np.sin(phi) + shift + 1.56
    z = w*np.cos(phi) + v*np.sin(phi) - .59 - .48*ramp(-.28, .55, age)
    air = plume(x, y, z, t)
    veil = ramp(.001, .045, air) * (1 - ramp(.08, .61, air))
    veil *= ramp(.53, .67, -z) * ramp(-2.66, -2.34, z)
    # A few loose individual specks just outside the foam.
    loose = ramp(-.32, .25, age) * ramp(1.4, .88, np.hypot(v, w))
    loose *= ramp(.54, .83, -z) * ramp(-2.5, -2.16, z)
    weight = np.maximum(veil, .68*loose)
    size = (.0010 + .00380*rng.uniform(size=count)**3) * weight
    ids = np.flatnonzero(size > .00008)
    return np.stack((x[ids], y[ids], z[ids]), axis=-1), size[ids], ids
