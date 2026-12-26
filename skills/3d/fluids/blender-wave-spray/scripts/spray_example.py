"""A small analytic break used only to demonstrate release, flight and mist.

All coordinates are world metres. The front travels along +Y. Onshore is
+X. An artist can replace the source functions with sampled edge histories.
"""
import numpy as np
from spray import ease, emit, join, sample, density

TIMES = dict(crest=-.12, impact=-.076, spit=.4)
SHORE = .88
PEEL = 4.2


def floor(x, y, t):
    return (.018 * np.sin(13*x - 7*t + .83*np.sin(4*y)) +
            .009 * np.cos(21*x - 4*y - 8*t) +
            .006 * np.sin(31*x - 10*y + 14*t))


def gap(xyz, t):
    x, y, z = xyz.T
    return z - floor(x, y, t)


def height(y):
    return 2.16 + .048 * np.sin(2.71*y) + .023 * np.sin(6.93*y)


def retreat(y, t):
    d = y - PEEL*t
    lift = ease((d + .01)/2.7)**.58
    return lift, .36*lift + 1.52*ease((d - 1.6)/2.)


def line(t):
    return .91 + SHORE*t, PEEL*t


def packets(time, layer, *, since=None):
    """Events covering [since, time] plus the full pre-roll for the first sample."""
    if since is None:
        since = time
    if not np.isfinite([time, since]).all() or not 0 <= time - since <= 1.:
        raise ValueError("Use up to one second of ordered samples per batch")
    # A shared source clock, sampled at a constant rate independent of FPS.
    step = dict(crest=.00155, impact=.0045, spit=.0028)[layer]
    for j in range(int(np.floor((since - .92) / step)), int(np.floor(time / step)) + 1):
        t = j * step
        # Stable integer for positive and negative source ticks.
        code = dict(crest=0, impact=1, spit=2)[layer]
        key = (2*abs(j) + int(j < 0))*3 + code
        r = np.random.default_rng([730, key])
        x, y = line(t)
        if layer == 'crest':
            # Continuous release all along a section of the ridge.
            y += r.uniform(-5.3, 4.3)
            start = (-.26 + SHORE*t - retreat(y, t)[1], y, height(y) + .017)
            yield emit(key, t, start, (-.28, .32, r.uniform(.62, 2.66)),
                       groups=36, strands=12, wind=(-2.28, .42, 1.25),
                       spread=(.49, .83, .52), life=.48, drag_time=.19,
                       radius=(.0004, .0023))
        elif layer == 'impact':
            # Emit only where the tip reaches the trough. A few faster heads
            # rise through a carpet of low, spreading sheets.
            y -= .18 * r.random()**2
            start = (x, y, floor(x, y, t) + .014)
            amp = (.5 + .5*np.cos(28*t + 1.2*np.sin(11*t)))**2
            f = r.random()
            if f < .30:
                # A few torn jets run ahead of the peeling contact.
                speed = (r.uniform(-.87, 1.11), 7.5 + 2.75*amp + r.uniform(-.5, .6),
                         2.55 + 2.5*amp + r.uniform(-.2, .55))
                # Narrow fingers of the splash show through the wider fan.
                width = (.14, .27, .18) if f < .22 else (.36, .52, .39)
            elif f < .63:
                speed = (r.uniform(1.9, 3.2), r.uniform(2., 3.), 1.4 + 3.9 * amp)
                width = (.72, .85, .67)
            else:
                speed = (r.uniform(2.6, 5.25), r.uniform(.8, 4.), r.uniform(.51, 2.))
                width = (.8, .83, .33)
            yield emit(key, t, start, speed, groups=60, strands=16,
                       spread=width, life=.87, drag_time=.54,
                       wind=(-.63, .49, .10), radius=(.00068, .0041))
        elif layer == 'spit' and -.12 <= t <= .28:
            # A short pressure pulse out of the mouth. Radial positions
            # and speeds give a rounded nose, with the centre advancing first.
            rho = np.sqrt(r.random())
            theta = r.uniform(-np.pi, np.pi)
            dx, dz = rho * np.cos(theta), rho * np.sin(theta)
            p = (-.24 + SHORE*t + .70*dx, y - .27, .90 + .68*dz)
            yield emit(key, t, p, (1.42 + .78*dx, 13.4 - 3.65*rho**2, 1.5 + .94*dz),
                       groups=47, strands=12, wind=(.94, 6.1, 1.45),
                       spread=(.42, .48, .32), life=.85, drag_time=.22,
                       radius=(.00054, .0027))


def clouds(time, observations=None):
    """Live points and a softer unresolved component, from the same flights."""
    gains = dict(crest=(1.15, (2, 2, 1)), impact=(2.4, (2, 3, 2)), spit=(5.3, (1, 3, 1)))
    point_layers = {}
    for kind in gains:
        events = list(packets(time, kind))
        if events:
            live = sample(join(events), time, gap, step=.032, observations=observations)
            if len(live.ids):
                point_layers[kind] = live
    if not point_layers:
        raise ValueError("No live spray at this time. Check release times and lifetimes.")

    # Crop an infinite world lattice, always moving by integral cells.
    # Leave a margin outside the entire support of the widest filter.
    h = .043
    padding = 2*np.max([blur for _, blur in gains.values()], axis=0) + 3
    minimum = np.min([a.xyz.min(0) for a in point_layers.values()], axis=0)
    maximum = np.max([a.xyz.max(0) for a in point_layers.values()], axis=0)
    offset = np.floor(minimum/h).astype(int) - padding
    lower = offset*h
    size = tuple(np.ceil(maximum/h).astype(int) - offset + padding + 1)
    x, y, z = np.ix_(*[(i + np.arange(n, dtype=np.float32))*h for i, n in zip(offset, size)])
    mist = None
    for kind, live in point_layers.items():
        gain, blur = gains[kind]
        a = density(live, lower, size, h, gain=gain, blur=blur)
        if kind == 'spit':
            # Keep an air gap low and a thin rim around the soft body.
            d = np.hypot((x + .24 - SHORE*time)/1.07, (z - 1.02)/.97)
            # Three lengths of coherent lanes carried out of the mouth.
            # Their average is fixed across the pulse.
            longwave = y - 8.5*time
            f = (np.sin(7*x + 3*longwave + 1.9*np.cos(6*z - 3*x)) +
                 .83*np.sin(18*z - 5*longwave + 2.3*np.cos(11*x + 5*longwave)) +
                 .65*np.cos(32*x - 8*longwave + 2.*np.cos(23*z + 7*x)))
            a *= (.12 + 1.65*ease((.8+f)/1.7))
            a *= ease((1.09 + .12*f - d) / .39) * ease((z - .10) / .33)
            a *= ease((time + .12) / .28)
        if mist is None:
            mist = a
        else:
            mist += a
    mist *= ease((z - floor(x, y, time)) / .045)
    return point_layers, mist, lower, h


def wave(time):
    """Loft a moving profile through an analytic waterline. No liquid bake."""
    xs, ys = line(time)
    u = np.linspace(1., 21., 491)
    y = np.r_[np.linspace(-75.,-9.,140,endpoint=False), np.linspace(-9., 8., 1101)][:, None]
    d = y - ys
    lift, shift = retreat(y, time)
    # Profile from shore, over the face, under the tip, then back to sea.
    def spl(points):
        i = np.minimum(np.floor(u).astype(int), len(points)-3)
        g = u - i
        p = np.column_stack([np.broadcast_to(v, y.shape) for v in points])
        a, b, c, e = (p[:, i + k] for k in (-1, 0, 1, 2))
        return b + .5*g*(c-a + g*(2*a-5*b+4*c-e + g*(-a+3*b-3*c+e)))
    x = spl([35., 24., 10., 4., 2., 1., .1, -.7, -1.29, -1.44,
             -1.19, -.68, -.13, .32, .63, .80, .91, 1.04, .99, .75, .30, -.26, -1., -2.])
    z = spl([0., 0., 0., 0., 0., 0., 0., .022, .32, .84, 1.40, 1.77,
             1.92, 1.81, 1.45 + .26*lift, .84 + .78*lift, 1.51*lift,
             .04+1.5*lift, 1.05+.67*lift, 1.69+.17*lift, 2.04, 2.16, 2.01, 1.81])
    y = np.broadcast_to(y, x.shape)
    upper = ease((u - 7.) / 6.)
    # At the unbroken end retract the hollow, preserving the high ridge.
    x -= upper * shift
    x += SHORE*time
    z *= height(y) / 2.16
    # Break the smooth curtain with moving bulges and thin lanes.
    lobe = np.exp(-((u-15.6)/1.6)**2)
    var = 9.*y + .9*np.sin(6.*y - 4.*time) + .43*u - 9.*time
    x += lobe * (.043*np.sin(var) + .02*np.sin(2.2*var)) * lift
    z += lobe * (.038*np.sin(1.6*var) + .052*np.cos(var)) * ease(lift/.4)
    # Irregularities small compared with the chosen profile.
    x += upper * (.011*np.sin(17*y + u*.77 - 10*time) + .006*np.cos(32*y - 2*u + 13*time))
    tip = np.exp(-((u-16.)/.73)**2)
    z += floor(x, y, time) * (1 - upper + tip)
    z += upper * (.013*np.sin(15*y + u*1.1 - 9*time) + .006*np.cos(28*y - u*3 + 6*time))
    # Surface coordinates travel up the wall. These are illustrative.
    face = ease((u - 6.)/3.)
    q = (1 - face) * -x + face * (u*.45 - 4.62)
    tex = np.stack([q - 2.*time, y, .19*z], axis=-1)
    lace = (.56 * ease((u-12.)/4.) * ease((19.8-u)/3.) * (1.-.65*lift)
            + .36 * ease((u-18.)/3.)
            + (.56 + .12*np.sin(5*y+8*x) + .09*np.sin(17*y-15*x)) * ease((1.84 - abs(x - xs - .34)) / 1.5) *
            ease((.34 - d) / 1.2) * (1 - face))
    light = np.clip(.17 + .68*upper + .32*ease((u-11.)/5.)
                    - .27*np.exp(-((u-9.)/2.)**2), 0., 1.) + y*0
    return np.stack([x, y, z], axis=-1), tex, light, lace
