"""Render a continuous dive and rise. Run in a fresh background Blender process."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import port
import render_demo as scene_parts
from crossing import DURATION, FPS, LENS, depth, pose, surface
from transition import Contact


def base(t, options):
    sc,cam = scene_parts.setup(options.width, options.samples, t)
    sc.render.fps = options.fps
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    cam.rotation_mode = "QUATERNION"
    cam.matrix_world = Matrix(pose(t))
    cam.data.lens = LENS
    cam.data.clip_start = .005
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 1.73
    cam.data.dof.aperture_fstop = 12.
    bpy.context.view_layer.update()
    water = scene_parts.sea(t,surface)
    port.cut_port(water,cam)
    scene_parts.lighting(sc)
    floats,flecks = scene_parts.markers(t,surface,drift=True)
    scene_parts.terrain()
    glass = scene_parts.water_glass("Wet film",False)
    next(n for n in glass.node_tree.nodes if n.type=="BSDF_GLASS").inputs["Roughness"].default_value=.002
    bpy.context.view_layer.update()
    return sc,water,floats,flecks,glass


def measure(contact, no_film):
    t = contact.time
    def water_depth(p):
        return depth(p,t)
    field, fraction = port.coverage(port.pupil_rays(160,90,lens=LENS),contact.world,water_depth)
    patch = None if no_film else contact.film(water_depth)[0]
    info = dict(seconds=t,wet=fraction,min_depth=float(field.min()),max_depth=float(field.max()),
                peak_mm=0. if patch is None else 1000*patch[2])
    return patch,info


def key_pose(cam, world, f):
    prev = cam.rotation_quaternion.copy()
    cam.matrix_world = Matrix(world)
    if prev.dot(cam.rotation_quaternion)<0.:
        cam.rotation_quaternion.negate()
    cam.keyframe_insert(data_path="location",frame=f)
    cam.keyframe_insert(data_path="rotation_quaternion",frame=f)


def expose(ob, f):
    """One closed mesh on this frame, hidden on all other integer frames."""
    ob.name = f"Runoff {f:03d}"
    for frame,off in ((f-1,True),(f,False),(f+1,True)):
        ob.hide_render = ob.hide_viewport = off
        ob.keyframe_insert(data_path="hide_render",frame=frame)
        ob.keyframe_insert(data_path="hide_viewport",frame=frame)


class Timeline:
    """Bake a native, script-free timeline into one scene. No run-time handlers."""
    def __init__(self, options):
        self.scene,self.sea,self.floats,self.flecks,self.glass = base(0.,options)
        self.scene.frame_end = round(DURATION*options.fps)
        self.scene.render.filepath="//frame-"
        self.scene.render.use_motion_blur = False
        self.basis = self.sea.shape_key_add(name="Surface 001",from_mix=False)
        self.keys = self.sea.data.shape_keys
        self.keys.use_relative = False
        self.xyz = np.empty((len(self.basis.data),3), np.float32)
        self.basis.data.foreach_get("co",self.xyz.ravel())
        self.top = self.xyz[:,2]>-3.
        self.x,self.y = self.xyz[self.top,:2].astype(float).T
        for title,sec in (("Dive",.5),("Underwater",1.11),("Rise",1.75),("Drain",2.04),("Clear",2.64)):
            self.scene.timeline_markers.new(title,frame=1+round(sec*options.fps))

    def add(self, f, contact, patch):
        cam = self.scene.camera
        t = contact.time
        self.scene["swell_seconds"] = t
        self.scene.keyframe_insert(data_path='["swell_seconds"]',frame=f)
        key_pose(cam, contact.world, f)
        key = self.basis
        if f>1:
            key = self.sea.shape_key_add(name=f"Surface {f:03d}",from_mix=False)
            self.xyz[self.top,2] = surface(self.x,self.y,t)
            key.data.foreach_set("co",self.xyz.ravel())
        key.interpolation = 'KEY_LINEAR'
        self.keys.eval_time = key.frame
        self.keys.keyframe_insert(data_path="eval_time",frame=f)
        for x,y,z,group in self.floats:
            shift = float(surface(x,y,t))-z
            for ob in group:
                ob.delta_location.z = shift
                ob.keyframe_insert(data_path="delta_location",index=2,frame=f)
        for ob,rest,phase in self.flecks:
            ob.location = rest + scene_parts.fleck_offset(t,phase)
            ob.keyframe_insert(data_path="location",frame=f)
        if patch is not None:
            expose(port.attach(cam,self.glass,patch), f)

    def save(self, out):
        sc = self.scene
        sc.frame_set(1)
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = 'CAMERA'
        bpy.context.view_layer.objects.active = sc.camera
        bpy.ops.wm.save_as_mainfile(filepath=str(out/"crossing.blend"),compress=True)


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start in a fresh background Blender with --factory-startup")
    ap = argparse.ArgumentParser()
    ap.add_argument("output",type=Path,help="new directory outside the skill")
    ap.add_argument("--width",type=int,default=640)
    ap.add_argument("--samples",type=int,default=24)
    ap.add_argument("--fps",type=int,default=FPS,help="output cadence, same three-second move")
    ap.add_argument("--substeps",type=int,default=4,help="contact samples per frame")
    ap.add_argument("--grid",type=int,default=240,help="number of horizontal port intervals")
    ap.add_argument("--frames",type=int,nargs="+",help="only render these one-based frame numbers")
    ap.add_argument("--timeline",action="store_true",help="also bake a complete editable crossing.blend")
    ap.add_argument("--build-only",action="store_true")
    ap.add_argument("--no-film",action="store_true",help="matched dry control, retain the sea")
    opt = ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if min(opt.width,opt.grid)<64 or opt.width%16 or min(opt.samples,opt.substeps)<1 or not 12<=opt.fps<=120:
        ap.error("Use a width divisible by 16, grid and width >=64, 12–120 fps, positive samples and substeps")
    last = int(DURATION*opt.fps)
    wanted = set(opt.frames or range(1,last+1))
    if min(wanted)<1 or max(wanted)>last:
        ap.error(f"Use frame numbers 1 through {last}")
    out = opt.output.resolve()
    if Path(__file__).resolve().parents[1] in (out,*out.parents):
        ap.error("Use a new output folder outside the skill")
    out.mkdir(parents=True,exist_ok=False)
    contact = Contact(resolution=opt.grid)
    rig = Timeline(opt) if opt.timeline else None
    report = []
    for tick in range(((last if rig else max(wanted))-1)*opt.substeps+1):
        t = tick/(opt.fps*opt.substeps)
        contact.sample(t,pose(t),lambda p: depth(p,t))
        f = tick//opt.substeps+1
        if tick%opt.substeps or (not rig and f not in wanted):
            continue
        patch,info = measure(contact,opt.no_film)
        report.append(dict(frame=f,**info))
        print("PORT",f,info,flush=True)
        if rig:
            rig.add(f,contact,patch)
        elif not opt.build_only:
            sc,_,_,_,glass = base(t,opt)
            port.attach(sc.camera,glass,patch)
            sc.render.filepath=str(out / f"frame-{f:03d}.png")
            bpy.ops.render.render(write_still=True)
    if rig:
        rig.save(out)
        if not opt.build_only:
            for f in sorted(wanted):
                rig.scene.frame_set(f)
                rig.scene.render.filepath=str(out / f"frame-{f:03d}.png")
                bpy.ops.render.render(write_still=True)
    (out/"coverage.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
