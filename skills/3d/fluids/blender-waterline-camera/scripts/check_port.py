"""Open the generated study and check the physical boundary in the evaluated scene."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import port
from render_demo import TAKES, height


def intersections(scene, target, rays, distance=.18):
    deps=bpy.context.evaluated_depsgraph_get()
    water=scene.objects[target].evaluated_get(deps)
    tree=BVHTree.FromObject(water,deps)
    cam=scene.camera.matrix_world
    to_local=water.matrix_world.inverted() @ cam
    eye=to_local.translation
    for d in rays:
        direction=to_local.to_3x3() @ Vector(d)
        p,n,_,s=tree.ray_cast(eye,direction,distance)
        yield (p,n,s,direction)


def check(root, name, time):
    bpy.ops.wm.open_mainfile(filepath=str((root/(name+".blend")).resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    time=scene.get("swell_seconds",0.) if time is None else time
    camera=scene.camera
    d=port.pupil_rays(57,32,lens=camera.data.lens).reshape(-1,3)
    depth,f=port.coverage(d,np.asarray(camera.matrix_world),lambda p: height(p[...,0],p[...,1],time)-p[...,2])
    if name in ("split","under"):
        hits=list(intersections(scene,"Sea",d))
        estimate=np.linalg.norm(port.port_points(d),axis=1)
        wet=depth>.001
        dry=depth<-.001
        errors=np.array([abs(r[2]-s) if r[2] is not None else np.inf for s,r in zip(estimate,hits)])
        facing=np.array([n is not None and n.dot(ray)<0 for p,n,s,ray in hits])
        assert wet.any() and np.all(facing[wet]), "The cavity must point into the air"
        assert np.max(errors[wet])<.00018, np.max(errors[wet])
        assert np.all(errors[dry]>.0003), "Dry directions hit a false glass edge"
        if name=="split":
            assert wet.any() and dry.any(), "No split at this wave phase. Adjust housing height."
        else:
            assert f==1., "The underwater camera is still breaking the surface"
        print(name, "wet samples",wet.sum(),"max distance error in mm",round(float(np.max(errors[wet])*1000),3))
    elif name=="rise":
        assert not f
        film=scene.objects["Draining water"]
        assert film.parent==camera and film["peak_mm"]>0
        # On a closed patch each edge occurs twice in opposing directions.
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(film.data)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert bm.calc_volume(signed=True)>0.
        bm.free()
        assert all(n is not None and n.dot(ray)<0 for _,n,_,ray in intersections(scene,film.name,d))
        print(name,"film closure and inner interface verified")
    else:
        assert not f and not scene.objects.get("Draining water")
        print(name,"clear port verified")


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    for name in TAKES:
        check(Path(args[0]),name,float(args[1]) if len(args)>1 else None)
