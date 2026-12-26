"""Numerical checks on live spray before rendering.

Call compare() with two Sample objects, or run this file for an adjacent
walk through the procedural fixture. No Blender or file writes required.
"""
import argparse
import numpy as np

import spray_example as example
from spray import join, sample


def compare(previous, following, up=(0., 0., 1.)):
    """Report on persistent drops. Work in world space, with gravity down."""
    u = np.array(up, dtype=float, copy=True)
    if u.shape != (3,) or not np.isfinite(u).all() or np.linalg.norm(u) < 1e-9:
        raise ValueError("Expected a non-zero finite up direction")
    u /= np.linalg.norm(u)
    for frame in (previous, following):
        if len(np.unique(frame.ids)) != len(frame.ids):
            raise ValueError("Duplicate sample IDs")
    _, a, b = np.intersect1d(previous.ids, following.ids, return_indices=True)
    report = dict(retained=len(a), expired=len(previous.ids)-len(a),
                  appearing=len(following.ids)-len(b),born=None,reappearing=None)
    if len(a):
        dt = following.age[b]-previous.age[a]
        if np.min(dt) <= 0. or np.ptp(dt) > 1.e-6:
            raise ValueError("Check birth times or the order of the samples")
        added=np.ones(len(following.ids),dtype=bool)
        added[b]=False
        late=int(np.count_nonzero(following.age[added]>float(np.median(dt))+1.e-8))
        report.update(born=report['appearing']-late,reappearing=late)
        delta = following.xyz[b] - previous.xyz[a]
        stride = np.linalg.norm(delta, axis=1)
        residual = np.linalg.norm(delta-(previous.velocity[a] + following.velocity[b]) *
                                  (.5*dt[:, None]), axis=1)
        report.update(median_mm=float(1000*np.median(stride)),
                      falling=float(np.mean(np.einsum('ij,j->i', delta, u) < 0.)),
                      p95_residual_mm=float(1000*np.percentile(residual, 95)))
    return report


def height_profile(frame, clearance, time, *, band=.025, bins=48):
    """Projected disc area by clearance bin. Only an overdraw diagnostic.

    Ignore camera distance and occlusion. Intervals are [k*band, (k+1)*band).
    """
    if not np.isfinite(band) or band <= 0 or not isinstance(bins, int) or not 1 <= bins <= 10000:
        raise ValueError("Expected a positive band width and between 1 and 10000 bins")
    z = np.asarray(clearance(frame.xyz, np.full(len(frame.ids), time)))
    if z.shape != frame.age.shape or not np.isfinite(z).all():
        raise ValueError("Expected a finite signed clearance per droplet")
    valid = (z >= 0.) & (z < bins*band)
    return np.bincount(np.floor(z[valid]/band).astype(int),
                       weights=np.pi*frame.radius[valid]**2, minlength=bins)[:bins]


def front(frame, origin, axis, *, edges=(0., .3, .6, .9, 1.2), quantile=.92):
    """Distance along the mouth axis in each radial band, weighted by disc area.

    Returns NaN in empty bands. Use the current world-space mouth origin.
    This measures droplet positions, before occlusion or volume lighting.
    """
    center, u, edges = (np.asarray(v, dtype=float) for v in (origin, axis, edges))
    if (center.shape != (3,) or u.shape != (3,) or edges.ndim != 1 or len(edges) < 2
            or not all(np.isfinite(v).all() for v in (center, u, edges))
            or np.linalg.norm(u) < 1.e-9 or edges[0] < 0 or np.any(np.diff(edges) <= 0)
            or not 0. < quantile < 1.):
        raise ValueError("Use a mouth origin, axis, increasing radii and an interior quantile")
    u = u/np.linalg.norm(u)
    delta = frame.xyz-center
    distance = np.einsum('ij,j->i', delta, u)
    radial = np.linalg.norm(delta-distance[:, None]*u, axis=1)
    profile = np.full(len(edges)-1, np.nan)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        ii, = np.where((radial >= a) & (radial < b) & (frame.radius > 0.))
        if ii.size:
            ranked = ii[np.argsort(distance[ii])]
            w = np.cumsum(frame.radius[ranked]**2)
            profile[i] = distance[ranked[np.searchsorted(w, quantile*w[-1])]]
    return profile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--layer', choices=('impact', 'crest', 'spit'), default='impact')
    parser.add_argument('--study', action='store_true', help='Centre on the illustrated view')
    args = parser.parse_args()
    center = example.TIMES[args.layer] if args.study else .13
    times = center + np.arange(-6, 7)/72
    births = join(example.packets(times[-1], args.layer, since=times[0]))
    previous = None
    print("seconds  kept   lost    new   late  median_mm  descending  p95_residual_mm")
    for t in times:
        frame = sample(births, t, example.gap, step=.032, observations=times)
        if previous is not None:
            r = compare(previous, frame)
            print(f"{t:7.4f} {r['retained']:6d} {r['expired']:6d} {r['born']:6d} {r['reappearing']:6d}"
                  f" {r['median_mm']:10.2f} {r['falling']:10.1%} {r['p95_residual_mm']:15.3f}")
        previous = frame
        if abs(t-center) < 1.e-6:
            bins = height_profile(frame, example.gap, t, band=.05, bins=60)
            print("Area by 5 cm band in cm²:", np.trim_zeros((1.e4*bins).round(1), 'b').tolist())
            if args.layer == 'spit':
                mouth = (-.24 + example.SHORE*t, example.PEEL*t - .27, .9)
                nose = front(frame, mouth, (0., 1., 0.))
                print("92% reach (m) by 30 cm radial band:", nose.round(2).tolist())


if __name__ == '__main__':
    main()
