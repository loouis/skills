"""Reopen a generated timeline and test its evaluated geometry in Blender."""
from pathlib import Path
import json
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_port import intersections
from crossing import depth, pose, surface, LENS
import port


def film_check(film, sea, t, partial):
    bm = bmesh.new()
    bm.from_mesh(film.data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert all(v.is_manifold for v in bm.verts)
    assert bm.calc_volume(signed=True)>0.
    bm.transform(film.matrix_world)
    if partial:
        deps = bpy.context.evaluated_depsgraph_get()
        # The test ocean has an identity world transform.
        water = BVHTree.FromObject(sea,deps)
        assert not water.overlap(BVHTree.FromBMesh(bm)), "Film intersects the cut sea"
    xyz = np.empty(len(film.data.vertices)*3,dtype=np.float32)
    film.data.vertices.foreach_get("co",xyz)
    mat = np.asarray(film.matrix_world)
    world = np.einsum("ij,nj->ni",mat[:3,:3],xyz.reshape(-1,3)) + mat[:3,3]
    assert depth(world,t).max()<-.0007, "Overscan sheet in the sea"
    bm.free()


def check(root):
    report = json.loads((root/"coverage.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(root/"crossing.blend"),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    assert sc.frame_start==1 and sc.frame_end==len(report)==3*sc.render.fps
    camera,sea = sc.camera,sc.objects["Sea"]
    rays = port.pupil_rays(57,32,lens=LENS).reshape(-1,3)
    expected = np.linalg.norm(port.port_points(rays),axis=1)
    sheets = [o for o in sc.objects if o.name.startswith("Runoff ")]
    assert sea.modifiers["Port cavity"].object.parent==camera
    partial = wet_count = checks = 0
    worst = 0.
    for info in report:
        f,t = info["frame"],info["seconds"]
        assert abs(t-(f-1)/sc.render.fps)<1.e-8
        sc.frame_set(f)
        assert abs(sc["swell_seconds"]-t)<1.e-6
        np.testing.assert_allclose(np.asarray(camera.matrix_world),pose(t),atol=1.e-6)
        port.camera_check(camera,.12,.045)
        assert abs(sea.data.shape_keys.eval_time-sea.data.shape_keys.key_blocks[f-1].frame)<.001
        marker = sc.objects["Channel float"].matrix_world.translation
        assert abs(marker.z-surface(marker.x,marker.y,t)-.056)<.0001
        active = [o for o in sheets if not o.hide_render]
        assert len(active)==int(info["peak_mm"]>0.), f"Incorrect film count at {f}"
        if active:
            ob = active[0]
            assert ob.parent==camera and not ob.hide_viewport
            assert abs(ob["peak_mm"]-info["peak_mm"])<1.e-5
            film_check(ob,sea,t,info["max_depth"]>-.02)
        split = 0.<info["wet"]<1.
        partial += int(split)
        if not split and f not in (1,sc.render.fps,sc.frame_end):
            continue
        d,_ = port.coverage(rays,np.asarray(camera.matrix_world),lambda p: depth(p,t))
        hits = list(intersections(sc,"Sea",rays))
        error = np.array([abs(s-q) if s is not None else np.inf for (_,_,s,_),q in zip(hits,expected)])
        facing = np.array([n is not None and n.dot(ray)<0 for _,n,_,ray in hits])
        wet,dry = d>.001,d<-.001
        if wet.any():
            assert np.all(facing[wet]), f"Outward cavity normal at frame {f}"
            worst = max(worst,float(error[wet].max()))
            assert worst<.00018, (f,worst)
        assert np.all(error[dry]>.0003), f"False air boundary at frame {f}"
        wet_count += int(wet.sum())
        checks += int(wet.sum()+dry.sum())
        print(f"Frame {f}, {int(wet.sum())} submerged rays",flush=True)
    assert partial>=4 and wet_count>0
    print(f"{len(report)} frames, {partial} partial, {len(sheets)} films, {checks} tested rays, "
          f"max submerged distance error {1000*worst:.3f} mm",flush=True)


if __name__=="__main__":
    check(Path(sys.argv[sys.argv.index("--")+1]).resolve())
