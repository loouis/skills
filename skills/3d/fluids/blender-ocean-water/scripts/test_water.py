"""Builds every material and a tiny patch of sea in the background, checks them, and renders four stamps on the processor. No graphics chip.

    blender -b -t 4 --factory-startup --python-exit-code 1 -P scripts/test_water.py"""
import os, sys, tempfile, time
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocean_water as O, render_demo as R

start, bad = time.time(), []


def check(name, ok, note=''):
    print('ok  ' if ok else 'FAIL', name, note)
    if not ok:
        bad.append(name)


def stamp(name):
    s = bpy.context.scene
    s.render.filepath = os.path.join(tempfile.mkdtemp(), name + '.png')
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(s.render.filepath)
    a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3] * 255
    os.remove(s.render.filepath)
    return a


seen = {}
for view, name in (('above', 'tropical'), ('above', 'deep'), ('below', 'tropical')):
    key = view + ' ' + name
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, look = bpy.context.scene, O.load_look(name)
    look['light'].update(azimuth={'above': 300., 'below': 60.}[view], elevation=55. if view == 'above' else 62.)
    ob = (R.above(scene, look, coarse=5.) if view == 'above' else R.below(scene, look, coarse=5., amount=.03))[0]
    O.sky(scene, look); O.add_sun(scene, look, view)
    O.render_settings(scene, look, view, samples=6, resolution=(96, 54))
    names = set(ob.data.attributes.keys())
    check(view + ': attributes', {'rest'} <= names and (view == 'below' or {'open', 'up', 'pull'} <= names), '%d points' % len(ob.data.vertices))
    m = ob.data.materials[0]
    links = [l for l in m.node_tree.links if not l.is_valid]
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    check(view + ': material', not links and out.inputs['Surface'].is_linked and out.inputs['Volume'].is_linked == (view == 'below'), '%d nodes' % len(m.node_tree.nodes))
    check(view + ': no blocker sets', not any(getattr(o.light_linking, 'blocker_collection', None) for o in scene.objects))
    if view == 'below':
        import bmesh
        b = bmesh.new(); b.from_mesh(ob.data)
        check('below: the water is closed', all(e.is_manifold for e in b.edges) and b.calc_volume(signed=True) > 0)
        b.free()
        v = np.array([q.co for q in bpy.data.objects['Board'].data.vertices])
        pc = bpy.data.pointclouds['Bubbles']
        at = np.zeros(3 * len(pc.points), np.float32)
        pc.attributes['position'].data.foreach_get('vector', at)
        at = at.reshape(-1, 3)
        tail, tips = v[:, 0].min(), [v[60 * 20 + k + 2] for k in (0, 8)]
        gaps = [np.linalg.norm(at - q, axis=1).min() for q in tips]
        skin = at[at[:, 2] > v[:, 2].min() + .06]
        behind = tail - skin[skin[:, 0] < tail, 0].max()
        check('below: the trail starts on the board', behind < .01 and max(gaps) < .02, '%.0f mm behind the tail, %.0f and %.0f mm from the fin tips' % (1000 * behind, *[1000 * q for q in gaps]))
        check('below: bubbles', len(bpy.data.pointclouds['Bubbles'].points) > 10000, str(len(bpy.data.pointclouds['Bubbles'].points)))
    a = stamp(view)
    water = a[30:] if view == 'above' else a
    r, g, bl = seen[key] = water.reshape(-1, 3).mean(0)
    check(key + ': renders as water', 15 < g < 235 and bl > r and g > r, 'mean colour %d %d %d' % (r, g, bl))

check('the deep look is darker', seen['above deep'].sum() < .8 * seen['above tropical'].sum())

# the lip of a breaking wave: a thin curved sheet, lit from behind
bpy.ops.wm.read_factory_settings(use_empty=True)
scene, look = bpy.context.scene, O.load_look('tropical')
look['light'].update(azimuth=20., elevation=35.)
u, v = np.meshgrid(np.linspace(0, 1, 60), np.linspace(-1.5, 1.5, 90), indexing='ij')
th = u.ravel() * 2.4
front = np.stack([1.2 * np.sin(th), v.ravel(), 1.2 * np.cos(th)], 1)
R.water_mesh('Lip', np.arange(60), np.arange(90), front, O.sea_material(look, thrown=True), rest=np.stack([3 * u.ravel(), v.ravel(), 0 * th], 1), sheet=np.stack([3 * u.ravel(), v.ravel(), 0 * th], 1), lip=u.ravel(), pull=1 - u.ravel(), up=1 - .5 * u.ravel())
R.camera(scene, (5., -2.5, .8), (.6, 0., .2), 30.)
O.sky(scene, look); O.add_sun(scene, look)
O.render_settings(scene, look, samples=6, resolution=(96, 54))
r, g, bl = stamp('lip')[14:40, 34:62].reshape(-1, 3).mean(0)
check('lip: light comes through', g > 90 and bl > 90, 'mean colour %d %d %d' % (r, g, bl))

bpy.ops.wm.read_factory_settings(use_empty=True)
for make in (lambda: O.white_water_material(O.load_look('deep')), O.drop_material, O.bubble_material, lambda: O.sea_material(O.load_look('deep'), thrown=True), lambda: O.sand_material(O.load_look('deep'))):
    m = make()
    check('builds ' + m.name, all(l.is_valid for l in m.node_tree.links))
print('%s in %.0f s' % ('ALL PASSED' if not bad else 'FAILED: ' + ', '.join(bad), time.time() - start))
if bad:
    raise SystemExit(1)
