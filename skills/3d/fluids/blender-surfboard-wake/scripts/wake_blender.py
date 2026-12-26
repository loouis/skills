"""Blender helpers for evaluated releases and small subpixel proxies."""
import bpy
import numpy as np
from math import floor
from wake import Edge


def capture(specs, frames, times):
    """Read mesh vertices without changing the current scene's final time.

    specs: [(integer key, mesh object, [ordered evaluated indices], side), ...].
    frames: Blender frames including subframes. times: matching physical seconds.
    Return a list of Edge instances. Objects must have stable evaluated topology.
    """
    scene = bpy.context.scene
    frames, times = np.asarray(frames, float), np.asarray(times, float)
    if frames.ndim != 1 or frames.shape != times.shape or not np.isfinite(frames).all():
        raise ValueError("Supply one finite Blender frame per physical time")
    specs = list(specs)
    if len(set(e[0] for e in specs)) != len(specs):
        raise ValueError("Give every emitter a distinct key")
    points = [[] for _ in specs]
    lengths = {}
    restore = scene.frame_current, scene.frame_subframe
    try:
        for f in frames:
            scene.frame_set(floor(f), subframe=float(f-floor(f)))
            deps = bpy.context.evaluated_depsgraph_get()
            for j, (key, obj, ids, _) in enumerate(specs):
                ev = obj.evaluated_get(deps)
                if ev.type != 'MESH':
                    raise ValueError("Use mesh objects with stable marker indices")
                mesh = ev.to_mesh()
                try:
                    vs = mesh.vertices
                    if lengths.setdefault(key, len(vs)) != len(vs):
                        raise ValueError("Vertex count changed during the shot")
                    if any(k < 0 or k >= len(vs) for k in ids):
                        raise ValueError("Check the evaluated marker indices")
                    points[j].append([tuple(ev.matrix_world @ vs[k].co) for k in ids])
                finally:
                    ev.to_mesh_clear()
    finally:
        scene.frame_set(restore[0], subframe=restore[1])
    return [Edge(key, times, p, side) for p, (key, _, _, side) in zip(points, specs)]


def add_cloud(label, data, material, collection=None):
    """Build one batch of smooth icosahedra for a renderer with real depth tests.

    Centred in scene metres. An unclipped sphere here has the supplied outer
    radius; use a resolved bubble shader/mesh for extreme close-ups.
    """
    p, r = data['position'], data['radius']
    if p.shape != (len(r), 3) or not np.isfinite(p).all() or not np.isfinite(r).all() or (r < 0).any():
        raise ValueError("Invalid particle positions or radii")
    keep = r > 0
    if not keep.any():
        return None
    a = (1.+np.sqrt(5.))/2
    unit = np.array([(-1,a,0),(1,a,0),(-1,-a,0),(1,-a,0),(0,-1,a),(0,1,a),
                     (0,-1,-a),(0,1,-a),(a,0,-1),(a,0,1),(-a,0,-1),(-a,0,1)])/np.sqrt(1.+a*a)
    tri = np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),
                    (5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),
                    (3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)], np.int32)
    count = int(keep.sum())
    co = (p[keep, None] + unit*r[keep, None, None]).astype(np.float32).ravel()
    indices = (tri + np.arange(count, dtype=np.int32)[:, None, None]*12).ravel()
    mesh = bpy.data.meshes.new(label)
    mesh.vertices.add(count*12)
    mesh.vertices.foreach_set("co", co)
    mesh.loops.add(count*60)
    mesh.loops.foreach_set("vertex_index", indices)
    mesh.polygons.add(count*20)
    mesh.polygons.foreach_set("loop_start", np.arange(0, count*60, 3, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(count*20, bool))
    mesh.update(calc_edges=True)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(label, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def probe_tip(edge, data, time, count=32):
    """Pinhole geometry check before adding cloud proxies, full frame only.

    Among the nearest projected, nonzero centres born in the last 12 ms on
    the tip half of the blade, check up to count unobstructed camera segments.
    A missing result means no direct sample. It says nothing about refraction.
    """
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    if scene.camera is None or scene.camera.data.type != 'PERSP' or scene.render.use_border:
        raise ValueError("Use a full-frame perspective camera")
    if edge.side or count < 1:
        raise ValueError("Choose a fin and at least one candidate")
    cam = scene.camera.evaluated_get(deps)
    r = scene.render
    width = int(r.resolution_x*r.resolution_percentage/100)
    height = int(r.resolution_y*r.resolution_percentage/100)
    m = cam.calc_matrix_camera(deps, x=width, y=height,
                               scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y)
    clip = np.array(m @ cam.matrix_world.normalized().inverted())
    eye = np.array(cam.matrix_world.translation)
    tip = edge.sample([time],[0.])[0]
    age = time-data["born"]
    pick = ((age>=0.) & (age<=.012) & (data["span"]<.5) & (data["radius"]>0.))
    p = np.concatenate([tip, data["position"][pick]],axis=0)
    h = np.c_[p,np.ones(len(p))] @ clip.T
    ndc = h[:,:3] / np.where(h[:,3:]>0., h[:,3:], np.inf)
    inside = (h[:,3]>0.) & (np.abs(ndc)<=1.).all(1)
    uv = (.5+ndc[:,:2]*[.5,-.5])*[width,height]
    good = np.where(inside)[0]
    report = dict(tip_uv=uv[0].tolist() if inside[0] else None,
                  closest_px=None, direct_px=None, rays=0)
    if not inside[0] or len(good)<2:
        return report
    delta = np.linalg.norm(uv-uv[0],axis=1)
    good = good[1:]
    report["closest_px"] = float(delta[good].min())
    for i in good[np.argsort(delta[good])[:count]]:
        direction = p[i]-eye
        distance = float(np.linalg.norm(direction))
        report["rays"] += 1
        blocked = scene.ray_cast(deps,eye,direction/distance,distance=max(0.,distance-1.e-5))[0]
        if not blocked:
            report["direct_px"] = float(delta[i])
            break
    return report
