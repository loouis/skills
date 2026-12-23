"""Builds a small generic sea and renders it from above or from below. Everything is made here; nothing is loaded.

    blender -b --factory-startup --python-exit-code 1 -P scripts/render_demo.py -- --output /tmp/sea-01 --view above [--look tropical|deep]
        [--device cpu|gpu] [--size 1280x720] [--samples 64] [--build-only] [--no-trail] [--bubbles .05]

above: one steep swell that does not break, with the sun behind it. below: a plain board seen from under the water, with its trail of bubbles.
The output folder must be new or empty."""
import argparse, json, os, sys, time
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bubble_trail as B, carried as C, ocean_water as O


def spaced(lo, hi, step, far, grow):
    """Even steps between lo and hi, then wider and wider out to `far`."""
    core = np.arange(lo, hi + step / 2, step)
    n = int(np.ceil(np.log(far * (grow - 1) / step + 1) / np.log(grow)))
    out = step * np.cumsum(grow ** np.arange(1, n + 1))
    return np.concatenate([lo - out[::-1], core, core[-1] + out])


def water_mesh(name, xs, ys, places, material, deep=None, **attributes):
    """A grid of water. deep: close it with sides and a bottom at this height, for a camera inside it."""
    nx, ny = len(xs), len(ys)
    i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)).ravel()
    faces = np.stack([i, i + ny, i + ny + 1, i + 1], 1)
    n = nx * ny
    if deep is not None:
        rim = np.concatenate([np.arange(nx) * ny, (nx - 1) * ny + np.arange(1, ny), (np.arange(nx - 1) * ny + ny - 1)[::-1], np.arange(1, ny - 1)[::-1]])
        low = places[rim].copy()
        low[:, 2] = deep
        k = len(rim)
        a, b = np.arange(k), (np.arange(k) + 1) % k
        places = np.concatenate([places, low, [[places[:, 0].mean(), places[:, 1].mean(), deep]]])
        faces = np.concatenate([faces, np.stack([rim[b], rim[a], n + a, n + b], 1)])
        cap = np.stack([n + b, n + a, np.full(k, n + k)], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(places))
    me.vertices.foreach_set('co', places.astype(np.float32).ravel())
    flat = faces.ravel()
    starts = np.arange(0, len(flat), 4)
    if deep is not None:
        starts = np.concatenate([starts, len(flat) + np.arange(0, 3 * len(cap), 3)])
        flat = np.concatenate([flat, cap.ravel()])
    me.loops.add(len(flat))
    me.loops.foreach_set('vertex_index', flat.astype(np.int32))
    me.polygons.add(len(starts))
    me.polygons.foreach_set('loop_start', starts.astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.arange(len(starts)) < (nx - 1) * (ny - 1))
    for k, v in attributes.items():
        vec = v.ndim == 2
        v = np.concatenate([v, np.zeros((len(places) - n,) + v.shape[1:])])
        me.attributes.new(k, 'FLOAT_VECTOR' if vec else 'FLOAT', 'POINT').data.foreach_set('vector' if vec else 'value', v.astype(np.float32).ravel())
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def camera(scene, place, look, lens, clip=2000.):
    cd = bpy.data.cameras.new('Camera')
    cd.lens, cd.clip_end, cd.clip_start = lens, clip, .02
    ob = bpy.data.objects.new('Camera', cd)
    scene.collection.objects.link(ob)
    ob.location = place
    ob.rotation_euler = (Vector(look) - Vector(place)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = ob
    return ob


CHOP = ((5.1, 24, .10, 1.), (3.3, -31, .09, 4.), (2.1, 12, .08, 2.), (1.4, 48, .07, 5.), (.95, -18, .06, 3.), (.62, 33, .05, .5))


def above(scene, look, t=0., coarse=1.):
    """One steep swell running towards the camera (+x), highest in the middle of the picture."""
    sea = C.Swell([(24., 0., .80, 0.), (9.5, 21, .07, 2.2)] + [(l, h, s * .62, p) for l, h, s, p in CHOP], peak=(-3., 11.))
    xs, ys = spaced(-6., 15., .05 * coarse, 500., 1.02 * coarse ** .1), spaced(-8., 8., .05 * coarse, 500., 1.02 * coarse ** .1)
    a, b = np.meshgrid(xs, ys, indexing='ij')
    lab = np.stack([a.ravel(), b.ravel()], 1)
    far = np.hypot(lab[:, 0] - 13, lab[:, 1])
    p = sea.at(lab, t, fade=1 - B.ss(18, 90, far))
    q = sea.k[0] * lab[:, 0] - sea.w[0] * t
    up = (.5 + .5 * np.cos(q)) * (.45 + .55 * np.exp(-((lab[:, 1] + 2.) / 13.) ** 2)) * B.ss(60, 25, np.abs(lab[:, 0]))
    wall = B.ss(.45, .9, up) * (np.sin(q) > 0)
    ob = water_mesh('Sea', xs, ys, p, O.sea_material(look), rest=np.c_[lab, 0 * lab[:, 0]], open=1 - wall, up=up, pull=.8 * wall)
    at = lambda x, y: sea.at(np.array([[x, y]], float), t)[0]
    c = at(15.5, 5.5)
    camera(scene, (c[0], c[1], c[2] + .75), (0., -2.6, .75), 27.)
    return ob, sea


def plain_board(scene, place, material):
    """A generic board, 1.9 m long, nose towards +x, with two fins. Returns for each fin its side, and the place (x, z) of the lower and the upper end of its trailing edge."""
    n, m = 60, 20
    x = np.linspace(-.95, .95, n)
    half = .26 * np.sqrt(np.clip(1 - (np.clip(x, 0, 1) / .955) ** 2.2, 0, 1)) * (1 - .42 * np.clip(-x / .95, 0, 1) ** 2.4)
    th = np.linspace(0, 2 * np.pi, m, endpoint=False)
    v = np.stack([np.repeat(x, m), (half[:, None] * np.cos(th)).ravel(), (.032 * np.sqrt(half / half.max())[:, None] * np.sin(th)).ravel() + np.repeat(.10 * np.clip((x - .1) / .85, 0, 1) ** 2.2, m)], 1)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1) for j in range(m)] + [tuple(range(m))]
    fins = []
    for s in (-1, 1):
        k = len(v)
        q = np.array([[-.66, .0], [-.80, .0], [-.855, -.105], [-.80, -.115]])
        v = np.concatenate([v] + [np.c_[q[:, 0], np.full(4, s * .11 + d), q[:, 1] - .025] for d in (-.004, .004)])
        f += [(k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)] + [(k + i, k + 4 + i, k + 4 + (i + 1) % 4, k + (i + 1) % 4) for i in range(4)]
        fins.append((s * .11 + place[1], (-.855 + place[0], -.13 + place[2]), (-.80 + place[0], -.025 + place[2])))
    me = bpy.data.meshes.new('Board')
    me.from_pydata((v + place).tolist(), [], f)
    me.polygons.foreach_set('use_smooth', np.arange(len(f)) < (n - 1) * m)
    me.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new('Board', me))
    return fins


def below(scene, look, t=6., coarse=1., with_trail=True, amount=1.):
    """A plain board seen from under the water. The camera is INSIDE the closed water mesh."""
    sea = C.Swell([(9., 160., .05, 1.)] + [(l, h + 100, s * .33, p) for l, h, s, p in CHOP])
    xs, ys = spaced(-6.5, 1.3, .016 * coarse, 90., 1.05), spaced(-.55, .55, .006 * coarse, 90., 1.06)
    a, b = np.meshgrid(xs, ys, indexing='ij')
    lab = np.stack([a.ravel(), b.ravel()], 1)
    p = sea.at(lab, t, fade=1 - B.ss(8, 30, np.hypot(lab[:, 0], lab[:, 1])))
    z = sea.at(np.array([[-.95, 0.], [0., 0.], [.95, 0.]]), t)[:, 2]
    material, n, out = O.new_material('Plain board')
    n.links.new(n('MixShader', i0=n('Fresnel', IOR=1.3), i1=n('BsdfDiffuse', Color=(.80, .74, .60, 1)), i2=n('BsdfGlossy', Roughness=.3)), out.inputs['Surface'])
    board = np.array([0., 0., z.mean() - .012])
    edges = plain_board(scene, board, material)
    speed, info = 7., {}
    if with_trail:
        ages = np.linspace(0, .62, 120)
        first = np.array([[-.945, 0.]])
        for _ in range(8):   # which bit of water is at the tail edge now? A bit of water does not lie at its label: guess, look, correct
            first = first - (sea.at(first, t)[:, :2] - [-.945, 0.])
        middle = np.c_[first[0, 0] - speed * ages, first[0, 1] + 0 * ages]   # the bits of water the tail has touched, by their labels: where they are NOW follows from the sea itself
        c = sea.at(middle, t)
        c[:, 2] -= max(c[0, 2] - (board[2] - .024), .002) * np.exp(-(ages / .06) ** 2)   # it leaves level from the lower edge of the tail, then comes up to the skin
        fins = [(y - c[0, 1], c[0, 2] - tip[1], tip[0] - c[0, 0], root[0] - c[0, 0]) for y, tip, root in edges]
        up = np.c_[0 * ages, 0 * ages, 0 * ages + 1.]
        line = B.Line(ages, c, up)
        side, age = p[:, 1] - np.interp(lab[:, 0], middle[::-1, 0], c[::-1, 1]), (first[0, 0] - lab[:, 0]) / speed
        k = (np.abs(side) < .5) & (age > 0) & (age < .6)
        p[k, 2] += B.folds(line, t, side[k], age[k], fins, tail=.15, life=.62)
        q, r, number = B.trail(line, t, fins, tail=.15, life=.62, amount=amount)
        O.points('Bubbles', q, r, O.bubble_material())
        info = dict(bubbles=len(q))
    ob = water_mesh('Sea', xs, ys, p, O.below_material(look), deep=-6.5, rest=np.c_[lab, 0 * lab[:, 0]])
    g = np.linspace(-85, 85, 171)
    gx, gy = np.meshgrid(g, g, indexing='ij')
    sand = water_mesh('Sand', g, g, np.stack([gx.ravel(), gy.ravel(), -5. + .12 * B.soft(gx.ravel() * .3, gy.ravel() * .3, 0. * gx.ravel(), 5)], 1), O.sand_material(look))
    camera(scene, (-1.55, -2.55, -.85), (-1.35, 0., -.18), 24.)   # low, so the trail stands against the dark mirror and not against the sky
    return ob, info


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True); p.add_argument('--view', choices=('above', 'below'), default='above'); p.add_argument('--look', default='tropical')
    p.add_argument('--device', choices=('cpu', 'gpu'), default='cpu'); p.add_argument('--size', default='1280x720'); p.add_argument('--samples', type=int); p.add_argument('--coarse', type=float, default=1.)
    p.add_argument('--azimuth', type=float); p.add_argument('--elevation', type=float); p.add_argument('--build-only', action='store_true'); p.add_argument('--no-trail', action='store_true'); p.add_argument('--bubbles', type=float, default=1., help='share of the bubbles; .05 for a quick look')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    out = os.path.abspath(a.output)
    if os.path.isdir(out) and os.listdir(out):
        raise SystemExit('the output folder already has files: ' + out)
    os.makedirs(out, exist_ok=True)
    start = time.time()
    scene = bpy.context.scene
    for ob in list(scene.collection.all_objects):
        bpy.data.objects.remove(ob)
    look = O.load_look(a.look)
    look['light'].update(azimuth=a.azimuth if a.azimuth is not None else {'above': 300., 'below': 60.}[a.view], elevation=a.elevation if a.elevation is not None else {'above': 55., 'below': 62.}[a.view])
    info = {}
    if a.view == 'above':
        above(scene, look, coarse=a.coarse)
    else:
        _, info = below(scene, look, coarse=a.coarse, with_trail=not a.no_trail, amount=a.bubbles)
    O.sky(scene, look)
    O.add_sun(scene, look, a.view)
    size = [int(v) for v in a.size.split('x')]
    O.render_settings(scene, look, a.view, samples=a.samples, device=a.device.upper(), resolution=size)
    built = time.time() - start
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'sea.blend'))
    if not a.build_only:
        scene.render.filepath = os.path.join(out, 'sea.png')
        bpy.ops.render.render(write_still=True)
    json.dump(dict(view=a.view, look=a.look, size=size, samples=scene.cycles.samples, device=a.device, build_seconds=round(built, 1), seconds=round(time.time() - start, 1), blender=bpy.app.version_string, **info), open(os.path.join(out, 'run.json'), 'w'), indent=2)
    print('finished', out)


if __name__ == '__main__':
    main()
