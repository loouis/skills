"""Build one original waterline study. Run in factory-startup Blender, see demo/PROMPT.md."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import port

TAKES = {"split": (0.0, None), "under": (-.56, None), "rise": (.29, .19),
         "clear": (.29, .8)}


def obj(name, data):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    return o


def bind(o, material):
    o.data.materials.append(material)
    return o


def solid(name, rgb, rough=.34, metal=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb,1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    return m


def water_glass(name, haze=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    add = t.nodes.new
    link = t.links.new
    out = add("ShaderNodeOutputMaterial")
    g = add("ShaderNodeBsdfGlass")
    g.inputs["IOR"].default_value = 1.333
    g.inputs["Roughness"].default_value = .026 if haze else .01
    link(g.outputs[0],out.inputs["Surface"])
    if haze:
        vol = add("ShaderNodeVolumeCoefficients")
        vol.inputs["Absorption Coefficients"].default_value = (.49,.095,.067)
        vol.inputs["Scatter Coefficients"].default_value = (.012,.054,.068)
        vol.inputs["Anisotropy"].default_value = .26
        link(vol.outputs[0],out.inputs["Volume"])
    return m


def height(x,y,t=0.):
    # Small non-breaking patch at the housing, analytically sampled at any time.
    sin = np.sin
    a = x + .62*t
    b = y - .39*t
    h = .041*sin(4.8*a-3.2*b) + .013*sin(8.1*a+6.3*b+.35)
    h += .007*sin(23*a+13.7*b+.9*sin(9*b))+.004*sin(24*b-27*a+.2)
    h += .002*sin(50*b+5.2*sin(7*a))+.0012*sin(95*a+55*b+.7)
    return h + .0011*sin(88*b-67*a+.6*sin(48*b))


def sea(t, surface=height):
    def axis(limit, size):
        u = np.linspace(0.,np.arcsinh(limit/.067),size)
        return .067*np.sinh(u)
    x, y = axis(19,201), axis(34,261)
    X, Y = np.meshgrid(np.r_[-x[:0:-1],x], np.r_[-y[141:0:-1],y])
    Z = surface(X,Y,t)
    top = np.stack((X,Y,Z),-1).reshape(-1,3)
    ids = np.arange(len(top)).reshape(Z.shape)
    i = ids[:-1,:-1].ravel()
    w = ids.shape[1]
    f = np.column_stack((i, i+1, i+w+1, i+w))
    ring = np.r_[ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]]
    floor = top[ring].copy()
    floor[:,2] = -4
    base = np.arange(len(floor))+len(top)
    side = np.stack((np.roll(ring,-1),ring,base,np.roll(base,-1)),1)
    mesh = bpy.data.meshes.new("Wave patch")
    faces = f.tolist()+side.tolist()+[base[::-1].tolist()]
    mesh.from_pydata(np.vstack((top,floor)).tolist(),[],faces)
    mesh.update()
    mesh.shade_smooth()
    o = bind(obj("Sea",mesh),water_glass("Tropical glass"))
    # A clear shadow path is an intentional shortcut for this shallow test pool.
    o.visible_shadow = False
    return o


def strand(name, pts, r, mat):
    curve = bpy.data.curves.new(name,"CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    s = curve.splines.new("POLY")
    s.points.add(len(pts)-1)
    for point, xyz in zip(s.points, pts):
        point.co = (*xyz,1.)
    return bind(obj(name,curve),mat)


def tube(name, radius, depth, pos, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=radius,depth=depth,location=pos)
    ob=bpy.context.object
    ob.name=name
    b=ob.modifiers.new("Rounded seam","BEVEL")
    b.width=min(.011,depth/5)
    b.segments=3
    return bind(ob,mat)


def fleck_offset(t, phase):
    return Vector((-.057*t+.022*np.sin(t*2.8+phase),-.08*t,-.19+.055*t))


def markers(t, surface=height, drift=False):
    floats, flecks = [], []
    red = solid("Poppy",(.94,.051,.006),.24)
    white = solid("Ceramic",(.98,.95,.83),.3)
    ring = solid("Rubber",(.009,.025,.033),.44)
    metal = solid("Brass",(.66,.31,.09),.27,.73)
    rope = solid("Ochre rope",(.99,.47,.064),.72)
    for i,(x,y,r) in enumerate(((-.38,1.9,.294),(1.02,3.3,.195),(1.6,6.5,.219),(2.,9.1,.23))):
        before = set(bpy.context.scene.objects)
        z=float(surface(x,y,t))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=72,ring_count=44, radius=r,location=(x,y,z+.056))
        b=bpy.context.object
        b.name="Channel float"
        b.scale.z=1.22
        for m in [red,white]:
            b.data.materials.append(m)
        for p in b.data.polygons:
            p.material_index = int(.17<p.center.z/r<.53 or -.73<p.center.z/r<-.60)
        b.data.shade_smooth()
        for side in [-1,1]:
            a=z+.056+1.19*r*side
            tube("Collar",.25*r,.21*r,(x,y,a),ring)
            bpy.ops.mesh.primitive_torus_add(major_segments=56,minor_segments=10,major_radius=.17*r,minor_radius=.045*r,
                location=(x,y,a+.19*r*side),rotation=(math.pi/2,0,.27))
            bind(bpy.context.object,metal)
        v=np.linspace(0.,1.,310)
        for strand_no in range(3):
            phi=v*65*math.pi+strand_no*2*math.pi/3
            f=x-.40*v-.38*np.sin(v*3.8)+.006*np.sin(phi)
            g=y+.3*np.sin(v*3.4)+.006*np.cos(phi)
            u=z+.056-1.54*r-2.16*v
            strand("Mooring",np.column_stack((f,g,u)),.007,rope)
        floats.append((x,y,z,set(bpy.context.scene.objects)-before))
    # Bright grains close to the float locate the first submerged plane.
    rng=np.random.default_rng(156)
    mat=water_glass("Air",False)
    m=mat.node_tree.nodes
    next(n for n in m if n.type=="BSDF_GLASS").inputs["IOR"].default_value=1/1.333
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,0,-10))
    ref=bind(bpy.context.object,mat)
    ref.data.shade_smooth()
    for i in range(240):
        p=obj("Fleck",ref.data)
        a,b,c=rng.normal(size=3)
        d=rng.uniform(.05,1.0)
        p.location=(.34+.20*a+.18*np.cos(5*d),1.04+.19*b,-.08-.68*d)
        p.scale=(.0012+.0043*rng.random()**5,)*3
        if drift:
            flecks.append((p,p.location.copy(),c))
            p.location += fleck_offset(t,c)
    return floats,flecks


def terrain():
    sand = solid("Light sand",(.72,.59,.39),.76)
    nt=sand.node_tree
    n=nt.nodes.new("ShaderNodeTexVoronoi")
    n.feature="DISTANCE_TO_EDGE"
    uv=nt.nodes.new("ShaderNodeTexCoord")
    noise=nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=2.6
    noise.inputs["Detail"].default_value=2.6
    nt.links.new(uv.outputs["Object"],noise.inputs["Vector"])
    add=nt.nodes.new("ShaderNodeVectorMath")
    add.operation='MULTIPLY_ADD'
    nt.links.new(noise.outputs["Color"],add.inputs[0])
    add.inputs[1].default_value=(.39,.37,.31)
    nt.links.new(uv.outputs["Object"],add.inputs[2])
    nt.links.new(add.outputs[0],n.inputs["Vector"])
    n.inputs["Scale"].default_value=1.8
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    dark=ramp.color_ramp.elements[1]
    dark.color=(.29,.29,.235,1)
    dark.position=.055
    ramp.color_ramp.elements[0].color=(.69,.65,.44,1)
    nt.links.new(n.outputs[0],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],nt.nodes["Principled BSDF"].inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=90,location=(0,0,-2.2))
    bind(bpy.context.object,sand)
    for k, (y,tint) in enumerate([(29,(.12,.225,.235)),(23,(.092,.177,.141)),(18,(.056,.109,.073))]):
        x=np.linspace(-32,32,450)
        peak=3.55-.93*k
        height=(.31+.21*np.cos(x*1.11+k)+.14*np.sin(x*2.1)+.065*np.sin(12.5*x)+.051*np.cos(x*26)
                +peak*np.exp(-((x-15+2.6*k)/4.1)**2)+(1.34-.36*k)*np.exp(-((x+12)/4.1)**2))
        # A ridgeline with a sun-facing slope and a broken, lower shoreline.
        vs=[]
        for xi,h in zip(x,height):
            for j in range(14):
                p = j/13
                d = y - (1-p)*(1.2+.65*math.sin(xi*1.72+p*3)+.28*math.sin(7*xi+5*p))
                vs.append((xi,d,-.26+(h+.26)*p))
        m=bpy.data.meshes.new("Headland")
        m.from_pydata(vs,[],[(i,i+14,i+15,i+1) for i in range(len(vs)-14) if i%14!=13])
        m.shade_smooth()
        trees=solid("Tree line",tint,.87)
        bs=trees.node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value=(*tint,1.)
        bs.inputs["Emission Strength"].default_value=(.295-.098*k)
        bind(obj("Headland",m),trees)


def lighting(scene):
    world=bpy.data.worlds.new("Coastal sky")
    scene.world=world
    world.use_nodes=True
    t=world.node_tree
    bg=t.nodes["Background"]
    bg.inputs["Strength"].default_value=1.45
    tex=t.nodes.new("ShaderNodeTexCoord")
    sep=t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(tex.outputs["Normal"],sep.inputs[0])
    ramp=t.nodes.new("ShaderNodeValToRGB")
    flip=t.nodes.new("ShaderNodeMath")
    flip.operation='MULTIPLY'
    flip.inputs[1].default_value=-1.
    t.links.new(sep.outputs["Z"],flip.inputs[0])
    t.links.new(flip.outputs[0],ramp.inputs[0])
    noise=t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=4.
    noise.inputs["Detail"].default_value=6.
    uv=t.nodes.new("ShaderNodeVectorMath")
    uv.operation="MULTIPLY"
    uv.inputs[1].default_value=(1.,1.,4.2)
    t.links.new(tex.outputs["Normal"],uv.inputs[0])
    t.links.new(uv.outputs[0],noise.inputs["Vector"])
    clouds=t.nodes.new("ShaderNodeValToRGB")
    clouds.color_ramp.elements[0].position=.51
    clouds.color_ramp.elements[1].position=.68
    clouds.color_ramp.elements[1].color=(.69,.69,.69,1)
    t.links.new(noise.outputs[0],clouds.inputs[0])
    mix=t.nodes.new("ShaderNodeMixRGB")
    t.links.new(clouds.outputs[0],mix.inputs[0])
    t.links.new(ramp.outputs[0],mix.inputs[1])
    mix.inputs[2].default_value=(1.1,1.14,1.19,1.)
    t.links.new(mix.outputs[0],bg.inputs["Color"])
    ramp.color_ramp.elements[0].color=(.73,.88,.98,1.)
    ramp.color_ramp.elements[1].position=.38
    ramp.color_ramp.elements[1].color=(.025,.22,.82,1.)
    sun=bpy.data.lights.new("Late light","SUN")
    sun.energy=4.2
    sun.angle=.13
    sun.color=(1.,.93,.78)
    obj("Sun",sun).rotation_euler=Vector((-.65,.34,-.92)).to_track_quat("-Z","Y").to_euler()


def setup(size, samples, t):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh background process for the demonstration scene")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=12
    scene.cycles.transmission_bounces=10
    scene.cycles.volume_bounces=1
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*9/16)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=96
    scene.render.use_stamp=False
    for k in dir(scene.render):
        if k.startswith("use_stamp_") and isinstance(getattr(scene.render,k),bool):
            setattr(scene.render,k,False)
    scene.cycles.sample_clamp_indirect=5.
    scene["swell_seconds"]=t
    cam=scene.camera=obj("Camera",bpy.data.cameras.new("Port"))
    cam.data.lens=26.
    cam.data.sensor_width=36.
    cam.data.sensor_fit="HORIZONTAL"
    return scene, cam


def make(take, size, samples, t=0.):
    scene,cam=setup(size,samples,t)
    z,age=TAKES[take]
    cam.location=(0.,0.,z)
    cam.rotation_euler=Vector((0.,1.,.20 if take=="under" else -.02)).to_track_quat("-Z","Y").to_euler()
    cam.data.clip_start=.005
    cam.data.dof.use_dof=True
    cam.data.dof.focus_distance=1.73
    cam.data.dof.aperture_fstop=10. if age is None else 15.
    bpy.context.view_layer.update()
    mat=np.array(cam.matrix_world)
    d,wet=port.coverage(port.pupil_rays(lens=cam.data.lens),mat,lambda p: height(p[...,0],p[...,1],t)-p[...,2])
    water=sea(t)
    if age is None:
        port.cut_port(water,cam)
    else:
        if np.max(d)>-.005:
            raise ValueError("Sea is still too close to the lens")
        film = port.shell(age,resolution=288)
        if film is not None:
            points = np.einsum("ij,nj->ni",mat[:3,:3],film[0]) + mat[:3,3]
            if np.max(height(points[:,0], points[:,1], t)-points[:,2]) > -.001:
                raise ValueError("Overscan film intersects the water. Use local emergence times.")
        port.attach(cam, water_glass("Wet film",False), film)
    lighting(scene)
    markers(t)
    terrain()
    bpy.context.view_layer.update()
    return scene,dict(coverage=wet,min_depth=float(d.min()),max_depth=float(d.max()),age=age)


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start a fresh background process with --factory-startup")
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path,help="new directory outside the skill")
    ap.add_argument("--take",choices=[*TAKES,"all"],default="all")
    ap.add_argument("--width",type=int,default=960)
    ap.add_argument("--samples",type=int,default=24)
    ap.add_argument("--time",type=float,default=0.,help="seconds of local swell motion")
    ap.add_argument("--save",action="store_true")
    ap.add_argument("--build-only",action="store_true")
    opt=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if opt.width<64 or opt.samples<1 or not math.isfinite(opt.time):
        ap.error("Check size, samples and time")
    if Path(__file__).resolve().parents[1] in opt.output.resolve().parents:
        ap.error("Select a new directory outside the package")
    opt.output.mkdir(parents=True,exist_ok=False)
    for name in (TAKES if opt.take=="all" else [opt.take]):
        sc,report=make(name,opt.width,opt.samples,opt.time)
        print(name,report,flush=True)
        (opt.output/(name+".json")).write_text(json.dumps(report,indent=2)+"\n")
        if opt.save:
            bpy.ops.wm.save_as_mainfile(filepath=str((opt.output/(name+".blend")).resolve()),compress=True,copy=True)
        if not opt.build_only:
            sc.render.filepath=str((opt.output/(name+".jpg")).resolve())
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
