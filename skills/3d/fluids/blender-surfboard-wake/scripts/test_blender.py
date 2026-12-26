"""Blender -b --factory-startup --python-exit-code 1 -P scripts/test_blender.py"""
import sys
from pathlib import Path
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wake import cloud, FlatWater, Edge
from wake_blender import capture, add_cloud, probe_tip
import render_demo as demo


def neighboring_releases():
    """Check the three blades against the moving board in the study camera."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    demo.camera(scene, "under")
    rig, specs = demo.board()
    demo.animate(rig)
    frames = np.arange(-41, 4)
    fins = capture(specs[:3], frames, frames / 160.)
    water = FlatWater((.28, .12))
    rows = []
    for frame in range(-3, 4):
        scene.frame_set(frame)
        t = frame / 160.
        tips = []
        for edge in fins:
            data = cloud(edge, t, water, life=.23, rate=26500, radius_scale=.9)
            m = probe_tip(edge, data, t)
            assert m["direct_px"] is not None, (frame, edge.key, m)
            tips.append([*m["tip_uv"], m["direct_px"]])
        rows.append(tips)
    # These regression bounds apply only to this fixture and its fixed lens.
    a = np.asarray(rows)
    assert np.linalg.norm(np.diff(a[:, :, :2], n=2, axis=0), axis=-1).max() < 1.
    assert a[:, :, 2].max() < 3.5
    print("Distances in pixels from the projected tips, frames -3 to 3")
    print(a[:, :, 2].round(3))


def run():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run this test in a fresh process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_set(2,subframe=.375)
    rig,specs = demo.board()
    demo.animate(rig)
    frames = np.arange(-64,1)
    rig.scale = (.93,1.1,1.)
    edges = capture(specs,frames,frames/160.)
    assert scene.frame_current == 2 and abs(scene.frame_subframe-.375)<1e-6
    assert len(edges) == 5
    scene.frame_set(0)
    graph = bpy.context.evaluated_depsgraph_get()
    for (key,obj,ids,side),edge in zip(specs,edges):
        assert key == edge.key and side == edge.side
        ev = obj.evaluated_get(graph)
        p = ev.matrix_world @ ev.data.vertices[ids[0]].co
        np.testing.assert_allclose(p[:],edge.points[-1,0],atol=1e-6)
        assert ev.data.validate(verbose=False) is False
    k, ob, indices, side = specs[0]
    try:
        capture([(k,ob,[indices[0],9999999],side)],[-1,0],[-.01,0])
    except ValueError:
        assert scene.frame_current == 0
    else:
        raise AssertionError("Bad index was accepted")
    wet = FlatWater()
    material = demo.grains()
    sources = []
    for e in edges:
        data = cloud(e,0.,wet,rate=2500)
        key = data["radius"]>0
        assert key.any(), "Missing emitter"
        ob = add_cloud("Preview",data,material)
        assert len(ob.data.polygons) == 20*key.sum()
        assert not ob.data.validate(verbose=False)
        assert ob.data.materials[0] == material
        p = np.array([v.co[:] for v in ob.data.vertices[:12]])
        np.testing.assert_allclose(p.mean(axis=0),data["position"][key][0],atol=1e-6)
        for face in ob.data.polygons[:20]:
            assert np.dot(face.normal,np.array(face.center)-p.mean(axis=0))>0.
        sources.append(int(key.sum()))
    cam = bpy.data.cameras.new("Witness")
    eye = bpy.data.objects.new("Witness",cam)
    scene.collection.objects.link(eye)
    scene.camera = eye
    eye.location = (4,0,-1)
    eye.rotation_euler = (np.pi,0,0)
    cam.shift_x = .02
    scene.render.resolution_x = 720
    scene.render.resolution_y = 360
    scene.render.resolution_percentage = 50
    bpy.context.view_layer.update()
    point = Edge(9,[-1.,0.],[[[4,0,0],[4,0,.2]]]*2)
    sample = dict(born=np.array([-.001]),span=np.array([0.]),radius=np.array([.001]),
                  position=np.array([[4.002,0.,0.]]))
    clear = probe_tip(point,sample,0.)
    np.testing.assert_allclose(clear['direct_px'],.002*360*cam.lens/cam.sensor_width,rtol=1.e-5)
    bpy.ops.mesh.primitive_plane_add(size=.5,location=(4,0,-.5))
    bpy.context.view_layer.update()
    hidden = probe_tip(point,sample,0.)
    assert hidden['direct_px'] is None
    assert hidden['closest_px'] == clear['closest_px']
    print("Passed capture, proxy and line-of-sight checks", sources)
    neighboring_releases()


if __name__ == "__main__":
    run()
