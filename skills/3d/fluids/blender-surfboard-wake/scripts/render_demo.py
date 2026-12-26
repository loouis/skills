"""Generic contact fixture for the wake method. Run from a fresh Blender process.

blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --output ../wake-draft --view under --width 480 --samples 8
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wake import FlatWater, cloud, apparent_diameter
from wake_blender import capture, add_cloud, probe_tip


def surface(name, colour, gloss=.26, light=0., metallic=0.):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*colour, 1.)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = gloss
    bs.inputs["Emission Color"].default_value = (*colour, 1.)
    bs.inputs["Emission Strength"].default_value = light
    return m


def grains():
    # Pearlescent unresolved points. Their brightness is a scattering proxy.
    m = surface("Tiny air pockets", (.33,.69,.75), .115, .57)
    n, l = m.node_tree.nodes, m.node_tree.links
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.24,.47,.55,1.)
    ramp.color_ramp.elements[1].color = (.89,.99,1.,1.)
    ramp.color_ramp.elements[1].position = .64
    face = n.new("ShaderNodeLayerWeight")
    l.new(face.outputs["Facing"], ramp.inputs[0])
    l.new(ramp.outputs["Color"], n["Principled BSDF"].inputs["Emission Color"])
    opacity = n.new("ShaderNodeMapRange")
    opacity.inputs["To Min"].default_value = .23
    opacity.inputs["To Max"].default_value = .9
    l.new(face.outputs["Facing"], opacity.inputs["Value"])
    mix = n.new("ShaderNodeMixShader")
    l.new(opacity.outputs[0], mix.inputs[0])
    l.new(n.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
    l.new(n["Principled BSDF"].outputs[0],mix.inputs[2])
    l.new(mix.outputs[0],n["Material Output"].inputs[0])
    return m


def paint():
    # The chevrons follow the hull independent of its triangle resolution.
    m = surface("Lacquer", (.86,.93,.85),.24,light=.10)
    n, l = m.node_tree.nodes, m.node_tree.links
    t = n.new("ShaderNodeVectorMath")
    t.operation="DOT_PRODUCT"
    t.inputs[1].default_value=(-1/1.82, .128, 0.)
    l.new(n.new("ShaderNodeTexCoord").outputs["Object"],t.inputs[0])
    palette = n.new("ShaderNodeValToRGB")
    ramp = palette.color_ramp
    ramp.interpolation="CONSTANT"
    pool = (.012,.158,.19,1.)
    cream = (.86,.93,.85,1.)
    gold = (.99,.36,.024,1.)
    ramp.elements[0].color = pool
    ramp.elements[1].color = cream
    for q, col in [(.187,cream),(.193,gold),(.217,cream),(.224,pool),(.231,cream)]:
        ramp.elements.new(q).color = col
    l.new(t.outputs["Value"],palette.inputs[0])
    l.new(palette.outputs["Color"],n["Principled BSDF"].inputs["Base Color"])
    l.new(palette.outputs["Color"],n["Principled BSDF"].inputs["Emission Color"])
    return m


def mesh(name, verts, faces, materials, marks=None, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    for m in materials:
        data.materials.append(m)
    data.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    if marks is not None:
        data.polygons.foreach_set("material_index", np.array(marks, np.int32))
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def board():
    rig = bpy.data.objects.new("Turn", None)
    bpy.context.scene.collection.objects.link(rig)
    ivory = paint()
    stripe = surface("Citrus", (1.,.39,.025), light=.15)
    dark = surface("Carbon", (.01,.021,.032), gloss=.21)
    pin = surface("Stringer", (.42,.33,.18))
    verts, faces, colours = [], [], []
    # Elliptical sections flattened on the underside. Local +X points aft.
    rings, m = 228, 48
    for i in range(rings+1):
        u = i/rings
        x = -1.82*u
        w = .235*(1-.91*abs(2*u-1)**2.4)**.65*(1-.82*u**19)
        w *= .72+.28*min(1.,u*110.)**.40
        z = .054*u**6+.015*(1-u)**7
        thick = .028*(1-.52*abs(2*u-1)**3)
        for j in range(m):
            a = 2*np.pi*j/m
            y = w*np.cos(a)
            if j in (m//4+1,3*m//4+1): y = .002*np.sign(y)
            verts.append((x,y,z+thick*np.sign(np.sin(a))*abs(np.sin(a))**.66))
            if i < rings:
                k = i*m+j
                nxt = i*m+(j+1)%m
                faces.append((k,nxt,nxt+m,k+m))
                slot = int(u > .26 and j in (m//4,3*m//4))
                colours.append(slot)
    faces.extend([tuple(reversed(range(m))),tuple(range(m*rings, m*(rings+1)))])
    colours.extend([0,0])
    # Parameterisation is tail to nose, outward order is the reverse here.
    hull = mesh("Shortboard",verts,[tuple(reversed(f)) for f in faces],
                [ivory,pin],colours,rig)
    specs = []
    for k, (x,y) in enumerate([(-.069,0.),(-.254,-.128),(-.254,.128)]):
        v, f, marks, blade = [], [], [], []
        steps, sides = 32, 20
        for i in range(steps+1):
            t = i/steps
            edge = x + .043*t**2.2
            chord = .124*(1-.39*t-.58*t**6)
            half = .005*(1-.90*t**3)
            z = -.016-.110*t
            blade.append(len(v))
            for j in range(sides):
                a = 2*np.pi*j/sides
                v.append((edge+.5*chord*(np.cos(a)-1.),
                          y*(1.+.139*t)+half*np.sin(a)*(1.-.38*np.cos(a)), z))
                if i < steps:
                    b = i*sides+j
                    nxt = i*sides+(j+1)%sides
                    f.append((b,b+sides,nxt+sides,nxt))
                    marks.append(int(t >= .89))
        f.extend([tuple(range(sides)),tuple(reversed(range(steps*sides,(steps+1)*sides)))])
        marks.extend([0,1])
        fin = mesh(f"Foil {k+1}",v,f,[dark,stripe],marks,rig)
        specs.append((k+1,fin,blade[::-1],0))
    # Submerged edge samples of the two rear rails. +side is -Y for this board.
    for j,side in ((m//2+5,1),(m-5,-1)):
        specs.append((4+(side<0),hull,[m*i+j for i in range(6,49,4)],side))
    return rig,specs


def animate(rig):
    for i in range(-65,36):
        t = i/160.
        rig.location = (-7.5*t, 2.9*t+2.8*t*t, -.011)
        rig.rotation_euler = (.038+.03*math.sin(t*7), .015, -.36-.66*t)
        rig.keyframe_insert("location",frame=i)
        rig.keyframe_insert("rotation_euler",frame=i)


def water(above,batches):
    # Smooth local contact patch with a corrugated surface beyond it.
    x, y = np.meshgrid(np.linspace(-5.,5.,601),np.linspace(-4.,5.,541))
    x += np.sign(x)*np.maximum(np.abs(x)-3.,0.)**3*2.
    y += np.sign(y)*np.maximum(np.abs(y)-3.,0.)**3*2.
    r = np.hypot(x,y)
    mask = np.clip((r-.9)/1.7,0,1)
    side = np.clip((np.abs(y+.39*x)-.23)/.55,0,1)
    rng = np.random.default_rng(19)
    z = np.zeros_like(x)
    for i in range(52):
        length = .05*36**(i/52.)
        angle = rng.normal(.38,.8)
        z += (.0069*length*np.cos((x*np.sin(angle)+y*np.cos(angle))*2*np.pi/length+rng.random()*6.28))
    z *= .08+.45*mask+.72*side
    z += .12*np.cos(1.12*x+1.8*y)*side**2
    # In the top study, collect returning grains on the rendered surface.
    # The pressure ridge is an illustrative response, not part of the solver.
    if above:
        signal = np.zeros_like(x)
        for key, data in batches:
            if key<=3:
                continue
            use=data["wet"]
            p=data["position"][use]
            col=np.searchsorted(x[0],p[:,0])
            row=np.searchsorted(y[:,0],p[:,1])
            np.add.at(signal,(row,col),(1000*data["radius"][use])**2)
        for axis in [0,1,0,1]:
            signal = (np.roll(signal,-1,axis)+2*signal+np.roll(signal,1,axis))*.25
        # Keep thin channels of untouched water between the ridges.
        # Wind ripples give the banks relief in the surface study.
        cover = 1.-np.exp(-.135*signal)
        z += .012*cover
        out = np.clip((np.abs(y+.39*x)-.19)/.11,0.,1.)
        z += (.25*out+.62*cover)*(.007*np.cos(21*x+38*y+.64*np.cos(27*x))+
                                     .004*np.sin(69*y-14*x+.36*np.sin(29*y)))
        for key,data in batches:
            if key<=3:
                continue
            use=data["wet"]
            p=data["position"][use]
            ci=np.searchsorted(x[0],p[:,0])-1
            ri=np.searchsorted(y[:,0],p[:,1])-1
            a=(p[:,0]-x[0,ci])/(x[0,ci+1]-x[0,ci])
            b=(p[:,1]-y[ri,0])/(y[ri+1,0]-y[ri,0])
            data["position"][use,2]=((1-b)*((1-a)*z[ri,ci]+a*z[ri,ci+1])+
                                      b*((1-a)*z[ri+1,ci]+a*z[ri+1,ci+1]))
    verts = np.stack([x,y,z], axis=-1).reshape(-1,3)
    i = np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    m = x.shape[1]
    faces = np.stack([i,i+1,i+1+m,i+m],axis=1)
    if above:
        mat = surface("Blue face",(.002,.046,.065),.095,metallic=.16)
    else:
        mat = bpy.data.materials.new("Refracting window")
        if mat.node_tree is None:
            mat.use_nodes = True
        n, l = mat.node_tree.nodes, mat.node_tree.links
        glass = n.new("ShaderNodeBsdfGlass")
        glass.inputs["IOR"].default_value = 1.333
        glass.inputs["Roughness"].default_value = .017
        glass.inputs["Color"].default_value = (.74,.985,1.,1.)
        l.new(glass.outputs[0],n["Material Output"].inputs["Surface"])
    n,l = mat.node_tree.nodes,mat.node_tree.links
    tex = n.new("ShaderNodeTexNoise")
    coord = n.new("ShaderNodeTexCoord")
    l.new(coord.outputs["Object"],tex.inputs["Vector"])
    tex.inputs["Scale"].default_value=18.
    tex.inputs["Detail"].default_value=3.
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.0032
    bump.inputs["Strength"].default_value=.42
    l.new(tex.outputs["Fac"],bump.inputs["Height"])
    l.new(bump.outputs["Normal"],(n["Principled BSDF"] if above else glass).inputs["Normal"])
    sheet = mesh("Ripple surface",verts,faces,[mat])
    sheet.visible_shadow = False
    if above:
        sheet.data.attributes.new("foam","FLOAT","POINT").data.foreach_set(
            "value", cover.astype(np.float32).ravel())
        source = n.new("ShaderNodeAttribute")
        source.attribute_name = "foam"
        pore = n.new("ShaderNodeTexNoise")
        l.new(coord.outputs["Object"],pore.inputs["Vector"])
        pore.inputs["Scale"].default_value=240.
        pore.inputs["Detail"].default_value=3.
        mask = n.new("ShaderNodeMath")
        mask.operation="MULTIPLY"
        l.new(source.outputs["Fac"],mask.inputs[0])
        pocket = n.new("ShaderNodeTexNoise")
        l.new(coord.outputs["Object"],pocket.inputs["Vector"])
        pocket.inputs["Scale"].default_value=33.
        pocket.inputs["Detail"].default_value=4.5
        veins = n.new("ShaderNodeMapRange")
        for field,value in [("From Min",.34), ("From Max",.67), ("To Min",.10), ("To Max",1.61)]:
            veins.inputs[field].default_value=value
        l.new(pocket.outputs["Fac"],veins.inputs["Value"])
        detail = n.new("ShaderNodeMath")
        detail.operation="MULTIPLY"
        l.new(pore.outputs["Fac"],detail.inputs[0])
        l.new(veins.outputs[0],detail.inputs[1])
        l.new(detail.outputs[0],mask.inputs[1])
        tint = n.new("ShaderNodeValToRGB")
        tint.color_ramp.elements[0].color=(.002,.046,.065,1.)
        tint.color_ramp.elements[0].position=.034
        tint.color_ramp.elements[1].color=(.62,.91,.93,1.)
        tint.color_ramp.elements[1].position=.63
        l.new(mask.outputs[0],tint.inputs["Fac"])
        l.new(tint.outputs["Color"],n["Principled BSDF"].inputs["Base Color"])


def sky(scene,above):
    world = bpy.data.worlds.new("Backlight")
    if world.node_tree is None:
        world.use_nodes = True
    scene.world = world
    n,l = world.node_tree.nodes,world.node_tree.links
    coord = n.new("ShaderNodeTexCoord")
    xyz = n.new("ShaderNodeSeparateXYZ")
    l.new(coord.outputs["Normal"],xyz.inputs[0])
    m = n.new("ShaderNodeMath")
    m.operation="MULTIPLY_ADD"
    m.inputs[1].default_value=-.5
    m.inputs[2].default_value=.5
    l.new(xyz.outputs["Z"],m.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    c = ramp.color_ramp
    c.elements[0].color = (.002,.039,.086,1.)
    c.elements[1].color = (.7,1.,1.,1.)
    for pos,color in [(.34,(.007,.23,.36)),(.51,(.28,.85,1.)),(.66,(.12,.59,.91))]:
        c.elements.new(pos).color = (*color,1.)
    l.new(m.outputs[0],ramp.inputs[0])
    l.new(ramp.outputs[0],n["Background"].inputs[0])
    n["Background"].inputs[1].default_value=1.36
    for place,size,power in [((-.8,1.8,3.5),1.,260.),((-.9,-1.2,-2.2),2.4,50.)]:
        lamp = bpy.data.lights.new("Soft sun","AREA")
        lamp.shape = "DISK"
        if above and place[2]>0:
            place, power = (-2.36,-.33,3.25), 133.
        lamp.energy = power
        if hasattr(lamp,"specular_factor"): lamp.specular_factor=.2
        lamp.size = size
        ob = bpy.data.objects.new(lamp.name,lamp)
        scene.collection.objects.link(ob)
        ob.location = place
        ob.rotation_euler = (-Vector(place)).to_track_quat("-Z","Y").to_euler()


def camera(scene, view):
    eye, aim, focal = {
        "under":((-.45,-1.30,-1.10),(-.408,.10,-.050),25.),
        "fins": ((.015,-.62,-.57),(.04,-.040,-.09),25.),
        "rail": ((-.24,-.937,.692),(-.145,.065,-.01),26.)
    }[view]
    cam=bpy.data.cameras.new("Detail")
    ob=bpy.data.objects.new("Detail",cam)
    scene.collection.objects.link(ob)
    scene.camera=ob
    cam.lens=focal
    ob.location=eye
    ob.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
    return eye, aim, focal


def make(args):
    root = Path(args.output).expanduser().resolve()
    if Path(__file__).resolve().parents[1] in (root,*root.parents):
        raise ValueError("Choose a fresh output directory outside the skill")
    if not 1 <= args.samples <= 512 or args.width < 160 or args.width % 16:
        raise ValueError("Use a 16:9 width divisible by 16 and 1 to 512 samples")
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start in a fresh Blender process with --factory-startup")
    root.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=5
    scene.cycles.transparent_max_bounces=14
    scene.cycles.use_adaptive_sampling=False
    scene.render.resolution_percentage=100
    scene.render.resolution_x=args.width
    scene.render.resolution_y=args.width*9//16
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=96
    for prop in dir(scene.render):
        if prop.startswith("use_stamp") and isinstance(getattr(scene.render,prop),bool):
            setattr(scene.render,prop,False)
    scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    eye, aim, focal = camera(scene, args.view)
    sky(scene,args.view=="rail")
    rig,specs = board()
    animate(rig)
    scene.frame_set(args.frame)
    times=np.arange(args.frame-38,args.frame+1)/160.
    edges=capture(specs,np.arange(args.frame-38,args.frame+1),times)
    report={}
    mat=grains()
    wet=FlatWater((.28,.12))
    batches = []
    for e in edges:
        data=cloud(e,args.frame/160.,wet,life=.23,rate=26500 if not e.side else 22000,
                   radius_scale=.9 if not e.side else .83)
        pts=data["position"]
        z=(pts-np.array(eye)) @ np.array((Vector(aim)-Vector(eye)).normalized())
        visible=z>.1
        d=apparent_diameter(data["radius"][visible],focal*args.width/36,z[visible])
        report[e.key]=dict(count=len(pts),p90_geometric_px=float(np.percentile(d,90)))
        batches.append((e.key,data))
    water(args.view=="rail",[] if args.no_air else batches)
    bpy.context.view_layer.update()
    for e,(key,data) in zip(edges,batches):
        if not e.side:
            report[key]["release"] = probe_tip(e,data,args.frame/160.)
    if not args.no_air:
        for key,data in batches:
            if args.view=="fins" and key>3:
                continue
            if args.view=="rail" and key<=3:
                continue
            add_cloud("Stream "+str(key),data,mat)
    report["view"]=args.view
    report["rendered_streams"] = [int(obj.name.split()[-1]) for obj in scene.objects
                                   if obj.name.startswith("Stream ")]
    report["frame"]=args.frame
    report["air_enabled"]=not args.no_air
    report["seed"]=3
    (root/"measurements.json").write_text(json.dumps(report,indent=2))
    print("ESTIMATES",report,flush=True)
    scene.render.filepath=str(root/(args.view+".jpg"))
    if args.save_still:
        rig.animation_data_clear()
        bpy.ops.wm.save_as_mainfile(filepath=str(root/"still.blend"), compress=True)
    if not args.build_only:
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,help="New directory outside this package")
    p.add_argument("--view",choices=["under","fins","rail"],default="under")
    p.add_argument("--width",type=int,default=1280,help="Width divisible by 16 (default 1280)")
    p.add_argument("--samples",type=int,default=64,help="Cycles samples per pixel (default 64)")
    p.add_argument("--frame",type=int,choices=range(-20,21),default=0,metavar="N",
                   help="Pose at N/160 seconds, from -20 to 20 (default 0)")
    p.add_argument("--no-air",action="store_true",help="Hide generated particles and rail foam for a matched control")
    p.add_argument("--build-only",action="store_true",help="Measure without rendering")
    p.add_argument("--save-still",action="store_true",help="Also save a static Blender scene")
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["--help"]
    try:
        make(p.parse_args(argv))
    except FileExistsError as exc:
        p.error(f"Choose a fresh destination. Already present: {exc.filename}")
