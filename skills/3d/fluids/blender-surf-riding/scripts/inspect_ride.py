"""Measure the evaluated hull projection and sole contact on a Blender timeline.

Call from a background Blender process with a scene already open. This script
does not render or save the scene. Only the requested report file is created.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride


def pixels(scene, camera, point):
    p = world_to_camera_view(scene, camera, point)
    res = scene.render
    if not camera.data.clip_start <= p.z < camera.data.clip_end:
        raise ValueError("Hull crosses the camera clip range, review that frame separately")
    return np.array([p.x*res.resolution_x, (1.-p.y)*res.resolution_y])*res.resolution_percentage/100.


def point_at(ob, vertex):
    if vertex is None:
        return ob.matrix_world.translation
    if ob.type!="MESH" or not isinstance(vertex,int) or not 0<=vertex<len(ob.data.vertices):
        raise ValueError("Check the evaluated sole vertex index and topology")
    return ob.matrix_world @ ob.data.vertices[vertex].co


def inspect(scene, name, probes, times, reach=.15):
    """Use an unscaled rigid board with its origin on the stringer, +Z deck up."""
    if scene.camera is None or scene.render.use_border or scene.render.use_multiview:
        raise ValueError("Use one active camera and a full-frame render")
    if not math.isfinite(reach) or reach<=0:
        raise ValueError("Contact search radius must be positive")
    rows=[]
    anchors=[]
    for t in times:
        scene.frame_set(math.floor(t),subframe=float(t-math.floor(t)))
        dg=bpy.context.evaluated_depsgraph_get()
        cam=scene.camera.evaluated_get(dg)
        if cam.data.type not in ("PERSP","ORTHO"):
            raise ValueError("Use a perspective or orthographic camera")
        ob=scene.objects[name].evaluated_get(dg)
        M=ob.matrix_world
        R=np.asarray(M.to_3x3())
        if (ob.type!="MESH" or not len(ob.data.vertices)
                or not np.allclose(R.T @ R,np.eye(3),atol=1.e-5) or np.linalg.det(R)<0.):
            raise ValueError("Apply scale and shear to a rigid hull mesh")
        v=np.array([pixels(scene,cam,M @ p.co) for p in ob.data.vertices])
        centre=pixels(scene,cam,M.translation)
        row=dict(frame=float(t), centre_px=centre.tolist(), width_px=float(np.ptp(v[:,0])),
                 bounds_px=[*v.min(0).tolist(),*v.max(0).tolist()], sole=[])
        if probes:
            boat=BVHTree.FromObject(ob,dg)
            down=Vector((0,0,-1))
            inv=M.inverted()
            for i, probe in enumerate(probes):
                marker=scene.objects[probe["object"]].evaluated_get(dg)
                foot=inv @ point_at(marker,probe.get("vertex"))
                p,n,_,_=boat.ray_cast(foot-reach*down,down,2*reach)
                if p is None or n.z<.2:
                    raise ValueError(f"No upward deck face at {t}, probe {i}. Check hull, travel and normals.")
                if not rows:
                    anchors.append(foot.copy())
                delta=foot-p
                gap=n.dot(delta)
                # Subtract initial sole position in rigid deck coordinates. The current
                # deck normal lets vertical separation and sideways slip be read apart.
                _,slip=ride.contact(foot,anchors[i],n)
                row["sole"].append(dict(gap_mm=gap*1000,slip_mm=slip*1000))
        rows.append(row)
    summary=ride.travel([r["centre_px"] for r in rows],[r["width_px"] for r in rows])
    if probes:
        checks=[p for r in rows for p in r["sole"]]
        summary.update(max_gap_mm=max(p["gap_mm"] for p in checks),
                       min_gap_mm=min(p["gap_mm"] for p in checks),
                       max_slip_mm=max(p["slip_mm"] for p in checks))
    return dict(board=name,probes=probes,summary=summary,frames=rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path,help="new JSON file")
    ap.add_argument("--board",default="Board",help="name of the evaluated, rigid hull")
    ap.add_argument("--probes",type=Path,help='JSON list of {"object":"Sole","vertex":0}. Omit vertex to use origin')
    ap.add_argument("--first",type=int)
    ap.add_argument("--last",type=int)
    ap.add_argument("--substeps",type=int,default=1)
    ap.add_argument("--reach",type=float,default=.15,help="deck search radius in metres")
    opt=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if opt.output.exists() or Path(__file__).resolve().parents[1] in opt.output.resolve().parents:
        ap.error("Choose a new report outside the skill")
    sc=bpy.context.scene
    first=sc.frame_start if opt.first is None else opt.first
    last=sc.frame_end if opt.last is None else opt.last
    if first>=last or opt.substeps<1:
        ap.error("Use an increasing frame range and at least one step per frame")
    probes=json.loads(opt.probes.read_text()) if opt.probes else []
    time=np.linspace(first,last,(last-first)*opt.substeps+1)
    result=inspect(sc,opt.board,probes,time,opt.reach)
    with opt.output.open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,allow_nan=False)
        file.write("\n")
    print(json.dumps(result["summary"],indent=2))


if __name__=="__main__":
    main()
