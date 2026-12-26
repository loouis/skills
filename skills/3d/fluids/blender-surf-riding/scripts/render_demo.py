"""Build a keyframed board and a small articulated wooden surfer in a fresh process."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_example as example
import ride


def mesh(name, points, faces, materials, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    for m in materials:
        data.materials.append(m)
    data.shade_smooth()
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    return ob


def solid(name, color, rough=.34, metal=0.):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color,1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = m.diffuse_color
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    return m


def paint():
    return dict(
        ash=solid("Honey ash",(.645,.308,.110),.315),
        skin=solid("Oiled maple",(.725,.404,.176),.33),
        joint=solid("Teak",(.24,.084,.028)),
        screw=solid("Brass",(.62,.344,.099),.26,.83),
        shorts=solid("Marine",(.014,.034,.083),.57),
        shirt=solid("Ochre",(.97,.336,.020),.56),
        welt=solid("Bound edge",(.98,.79,.40),.35),
        rail=solid("Vermilion pin line",(.93,.090,.027)),
        hull=solid("Milk white",(.948,.92,.82),.185),
        inlay=solid("Stringer",(.47,.27,.089))
    )


def lathe(name, rings, materials, parent, n=32):
    """Rounded lathe. Rings are height, width, depth, optional material and Y offset."""
    vs, faces, idx = [], [], []
    for i,ring in enumerate(rings):
        z,w,d = ring[:3]
        off = ring[4] if len(ring)>4 else 0.
        for k in range(n):
            a = k*math.tau/n
            vs.append((w*math.cos(a),d*math.sin(a)+off,z))
            if i:
                u,v = (i-1)*n+k,(i-1)*n+(k+1)%n
                faces.append((u,v,v+n,u+n))
                idx.append(rings[i-1][3] if len(rings[i-1])>3 else 0)
    faces.extend([list(reversed(range(n))),list(range(len(vs)-n,len(vs)))])
    ob = mesh(name,vs,faces,materials,parent)
    for poly,material in zip(ob.data.polygons,idx):
        poly.material_index=material
    for poly in list(ob.data.polygons)[-2:]:
        poly.use_smooth=False
    return ob


def ball(name, size, material, parent):
    x,y,z = size
    return lathe(name, [(z*math.sin(a),x*math.cos(a),y*math.cos(a))
                         for a in np.linspace(-1.536,1.536,17)],[material],parent)


def board(c):
    n=241
    v,f,colors=[],[],[]
    # Cross section goes from the centre of the deck round the left rail,
    # across the underside and back up the other rail.
    q = [0.,.009,.022,.24,.51,.79,.88,.935,.962,.992,1.,.983,.93,.845,.7,.46,.22,0.]
    for i,a in enumerate(np.linspace(-1.558,1.558,n)):
        x=.02+.95*math.sin(a)
        top=float(example.rocker(x))
        thick=max(.08, min(1.,math.cos(a)*2.3))
        half=[]
        for k,w in enumerate(q):
            h=top if k<6 else (top-[.0006,.0025,.005,.012,.020,.026,.035][k-6]*thick
                                      if k<13 else top+(float(example.floor(x,w))-top)*thick)
            half.append((x,w*float(example.width(x)),h))
        ring=half+[(a,-b,h) for a,b,h in reversed(half[1:-1])]
        v.extend(ring)
        m=len(ring)
        if not i:
            continue
        for k in range(m):
            b=(i-1)*m+k
            d=(i-1)*m+(k+1)%m
            f.append((b,b+m,d+m,d))
            j=min(k,m-1-k)
            colors.append(1 if j in (7,8,9,10,11) or 174<i<=177
                          else 2 if j==0 else 0)
    f.extend([list(range(m)),list(reversed(range(len(v)-m,len(v))))])
    ob = mesh("Board",v,f,[c["hull"],c["rail"],c["inlay"]])
    for poly,k in zip(ob.data.polygons,colors):
        poly.material_index=k
    return ob


def rider(root, c):
    parts={}
    def sphere(name,size,color):
        ob=parts[name]=ball(name,size,c[color],root)
        return ob

    def make(name,profile,*colors):
        ob=parts[name]=lathe(name,profile,[c[k] for k in colors],root)
        return ob

    make("Torso", [(-.026,.128,.10),(.044,.129,.104),(.074,.133,.105,1),
        (.086,.134,.105),(.141,.133,.10),(.244,.145,.102),
        (.31,.165,.113),(.38,.183,.117),(.424,.196,.113),(.456,.195,.1),
        (.480,.149,.092),(.491,.094,.075,1),(.497,.076,.063,1)], "shirt","welt")
    sphere("Waist",(.158,.120,.117),"shorts")
    sphere("Neck",(.058,.056,.077),"joint")
    make("Head",[(-.127,.038,.049,0,-.026),(-.119,.062,.074,0,-.019),
        (-.086,.077,.092,0,-.010),(-.022,.092,.103),
        (.035,.095,.104),(.075,.085,.091),(.111,.052,.055),
        (.123,.02,.023)],"skin")
    for side in [-1,1]:
        disc=ball("Ear",(.01,.018,.024),c["ash"],parts["Head"])
        disc.location=(side*.09,.005,-.02)

    for s,(x,y,ang) in example.FEET.items():
        sphere(s+"Knee",(.058,.057,.06),"joint")
        sphere(s+"Ankle",(.041,.040,.040),"joint")
        sphere(s+"Shoulder",(.079,.078,.077),"shirt")
        sphere(s+"Elbow",(.041,.040,.042),"joint")
        sphere(s+"Wrist",(.026,.026,.027),"joint")
        # Every segment has a constant length. Rotate each between solved ends.
        make(s+"Thigh",[(.006,.068,.073),(.038,.091,.094),(.115,.098,.101),
            (.205,.093,.096),(.256,.09,.09,1),(.266,.09,.09,2),
            (.271,.074,.072,2),(.318,.07,.068,2),(.38,.062,.061,2),
            (.403,.048,.048,2)],"shorts","welt","ash")
        make(s+"Shin",[(.039,.045,.045),(.075,.06,.063),(.135,.061,.059),
            (.207,.054,.054),(.330,.037,.037),(.397,.032,.032),(.412,.031,.031)],"skin")
        make(s+"Arm",[(.005,.069,.068),(.084,.072,.068),(.123,.069,.065,1),
            (.133,.069,.064,2),(.138,.054,.053,2),(.18,.051,.052,2),
            (.24,.043,.043,2),(.285,.035,.034,2)],"shirt","welt","ash")
        make(s+"Forearm",[(.024,.034,.034),(.064,.044,.045),(.119,.041,.04),
            (.215,.026,.026),(.252,.022,.022)],"skin")
        make(s+"Palm",[(.012,.019,.016),(.034,.034,.018),(.074,.032,.016),
             (.104,.024,.012),(.121,.012,.009)],"ash")
        foot=make(s+"Foot",[(0.,.045,.116,0,-.055),(.008,.051,.122,0,-.055),
            (.022,.053,.124,0,-.055),(.037,.052,.113,0,-.048),
            (.054,.048,.083,0,-.018),(.074,.04,.049)],"ash")
        foot.location=(x,y,0.)
        foot.rotation_euler.z=ang
        # The ankle and heel are fixed relative to the deck. Use actual sole vertices
        # for contact checks after evaluation, including subframes.
        for joint,r in (("Knee",.0565),("Elbow",.04)):
            bolt=ball(s+joint+"Pin",(.012,.004,.012),c["screw"],parts[s+joint])
            bolt.location=(0.,-r,0.)
    return parts

def key_pose(ob, point, orient, frame, past):
    ob.rotation_mode='QUATERNION'
    q=orient.copy()
    if ob.name in past and past[ob.name].dot(q)<0.:
        q.negate()
    past[ob.name]=q
    ob.location=point
    ob.rotation_quaternion=q
    for path in ("location","rotation_quaternion"):
        ob.keyframe_insert(data_path=path,frame=frame)


def animate(root,part,cam):
    past={}
    def rotation(v):
        return Vector((0.,0.,1.)).rotation_difference(Vector(v))
    def basis(x,z):
        x,z=ride.unit(x),ride.unit(z)
        y=ride.unit(np.cross(z,x))
        return Matrix(np.column_stack((np.cross(y,z),y,z))).to_quaternion()
    for frame in range(1,example.LAST+1):
        base,R,j,(left,across,up),view,levels=example.solve((frame-1)/example.FPS)
        key_pose(root,base,Matrix(R).to_quaternion(),frame,past)
        q=basis(across,up)
        key_pose(part["Waist"],j["Pelvis"],basis(left,[0.,0.,1.]),frame,past)
        key_pose(part["Torso"],j["Pelvis"],q,frame,past)
        key_pose(part["Neck"],j["Neck"],q,frame,past)
        # Look along the new line before the board reaches it.
        look=.96+.22*math.sin(math.pi*(frame+4)/example.LAST)
        head=basis([math.cos(look),math.sin(look),0.],
                   .185*up+.815*R.T[:,2]+[.038,-.033,0.])
        key_pose(part["Head"],j["Head"],head,frame,past)
        for s in example.FEET:
            for pivot in ("Knee","Ankle","Shoulder","Elbow","Wrist"):
                key_pose(part[s+pivot],j[s+pivot],basis(left,[0.,0.,1.]),frame,past)
            for piece,a,b in (("Thigh","Hip","Knee"),("Shin","Knee","Ankle"),
                              ("Arm","Shoulder","Elbow"),("Forearm","Elbow","Wrist"),
                              ("Palm","Wrist","Hand")):
                key_pose(part[s+piece],j[s+a],rotation(j[s+b]-j[s+a]),frame,past)
        eye,aim=view
        key_pose(cam,eye,Vector(aim-eye).to_track_quat('-Z','Y'),frame,past)


def ocean():
    # Static support under the board. Irregularities and a higher shoulder live off the line.
    x,y = np.meshgrid(np.linspace(-22,30,370),np.linspace(-15,10,221))
    z=example.bank(x,y)
    z+=ride.smooth((y-.65)/3.)*(.063*np.sin(3*y+.68*x)+.11*np.sin(.82*y-.47*x)
         +.014*np.sin(9.3*y+4.8*x)+.36*(np.sin(.55*x+1.3)+1.))
    v=np.column_stack((x.ravel(),y.ravel(),z.ravel()))
    n=x.shape[1]
    i=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    f=np.column_stack((i,i+1,i+1+n,i+n))
    mat=solid("Teal face",(.022,.192,.224))
    t=mat.node_tree
    add=t.nodes.new
    link=t.links.new
    bs=t.nodes.get('Principled BSDF')
    bs.inputs["Roughness"].default_value=.138
    bs.inputs["IOR"].default_value=1.333
    bs.inputs["Coat Weight"].default_value=.285
    bs.inputs["Coat Roughness"].default_value=.09
    geo=add("ShaderNodeNewGeometry")
    move=add("ShaderNodeVectorMath")
    move.operation='ADD'
    link(geo.outputs['Position'],move.inputs[0])
    for frame in (1,13,25,37):
        move.inputs[1].default_value=(.008*(frame-1),-.035*(frame-1),0.)
        move.inputs[1].keyframe_insert(data_path="default_value",frame=frame)
    stretch=add("ShaderNodeVectorMath")
    stretch.operation='MULTIPLY'
    link(move.outputs[0],stretch.inputs[0])
    stretch.inputs[1].default_value=(1.,2.75,1.1)

    def noise(pos,scale,dist):
        a=add("ShaderNodeTexNoise")
        a.inputs["Scale"].default_value=scale
        a.inputs["Detail"].default_value=4.
        a.inputs["Roughness"].default_value=.59
        a.inputs["Distortion"].default_value=dist
        link(pos,a.inputs["Vector"])
        return a.outputs[0]

    big=noise(move.outputs[0],.55,.33)
    small=noise(stretch.outputs[0],2.8,.74)
    ripple=noise(stretch.outputs[0],17.,.38)
    hues=add("ShaderNodeValToRGB")
    ramp=hues.color_ramp
    ramp.elements[0].position=.225
    ramp.elements[0].color=(.001,.018,.074,1)
    ramp.elements[1].position=.82
    ramp.elements[1].color=(.034,.398,.338,1)
    ramp.elements.new(.54).color=(.003,.135,.148,1)
    link(big,hues.inputs[0])
    lace=add("ShaderNodeValToRGB")
    lace.color_ramp.elements[0].position=.661
    lace.color_ramp.elements[1].position=.784
    link(small,lace.inputs[0])
    blend=add("ShaderNodeMixRGB")
    link(lace.outputs[0],blend.inputs[0])
    link(hues.outputs[0],blend.inputs[1])
    blend.inputs[2].default_value=(.70,.88,.84,1)
    link(blend.outputs[0],bs.inputs["Base Color"])
    fine=add("ShaderNodeBump")
    fine.inputs["Distance"].default_value=.0015
    fine.inputs["Strength"].default_value=.235
    link(ripple,fine.inputs["Height"])
    bump=add("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.025
    bump.inputs["Strength"].default_value=.52
    link(small,bump.inputs["Height"])
    link(fine.outputs[0],bump.inputs["Normal"])
    link(bump.outputs[0],bs.inputs["Normal"])
    return mesh("Bank",v.tolist(),f.tolist(),[mat])


def wash():
    """Leave a short contact mark on the support, indexed by the time the board passed."""
    mat=bpy.data.materials.new("Contact on the face")
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    nodes.clear()
    add=nodes.new
    link=mat.node_tree.links.new
    def calc(op, a, b):
        node=add("ShaderNodeMath")
        node.operation=op
        for i,socket in enumerate((a,b)):
            if isinstance(socket,(int,float)):
                node.inputs[i].default_value=socket
            else:
                link(socket,node.inputs[i])
        return node.outputs[0]
    def value(name):
        attr=add("ShaderNodeAttribute")
        attr.attribute_name=name
        return attr.outputs["Fac"]
    clock=add("ShaderNodeValue").outputs[0]
    # The field stays on the water. Only the visibility envelope advances.
    for frame in range(1,example.LAST+1):
        clock.default_value=(frame-1)/example.FPS
        clock.keyframe_insert(data_path="default_value",frame=frame)
    age=calc("SUBTRACT",clock,value("laydown"))
    grow=calc("MULTIPLY",calc("MAXIMUM",age,0.),.43)
    width=calc("ADD",.04,grow)
    cross=calc("SUBTRACT",value("across"),grow)
    radial=calc("DIVIDE",calc("ABSOLUTE",cross,0.),width)
    intensity=calc("MULTIPLY",value("wetness"),calc("LESS_THAN",age,.48))
    intensity=calc("MULTIPLY",intensity,calc("GREATER_THAN",age,0.))
    fade=calc("MULTIPLY",calc("SUBTRACT",1.,calc("DIVIDE",age,.48)),intensity)
    v=add("ShaderNodeNewGeometry").outputs["Position"]
    def turbulence(k):
        n=add("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value=k
        n.inputs["Detail"].default_value=3.
        n.inputs["Roughness"].default_value=.66
        link(v,n.inputs["Vector"])
        return n.outputs[0]
    grain=calc("ADD",turbulence(11.),turbulence(93.))
    foam=calc("SUBTRACT",grain,calc("ADD",.80,calc("MULTIPLY",radial,.38)))
    factor=calc("MULTIPLY",calc("MAXIMUM",0.,fade),calc("MULTIPLY",foam,4.))
    blend=add("ShaderNodeMixShader")
    link(factor,blend.inputs[0])
    clear=add("ShaderNodeBsdfTransparent")
    white=add("ShaderNodeBsdfDiffuse")
    white.inputs["Color"].default_value=(.78,.93,.91,1)
    link(clear.outputs[0],blend.inputs[1])
    link(white.outputs[0],blend.inputs[2])
    link(blend.outputs[0],add("ShaderNodeOutputMaterial").inputs[0])
    times=np.linspace(-.54,1.55,225)
    offsets=np.linspace(-.40,.55,31)
    lattice=np.arange(len(times)*len(offsets)).reshape(-1,len(offsets))
    i=lattice[:-1,:-1].ravel()
    n=len(offsets)
    faces=np.column_stack((i,i+n,i+n+1,i+1))
    for sign in (-1,1):
        vertices=[]
        attrs=[]
        for t in times:
            _,tangent=example.line(t)
            # Recover the pose used for this release, including the previous half second.
            p,R,*_=example.solve(t)
            x=-.49
            row=np.linspace(.26,.84,16)
            band=p+np.column_stack((x+0.*row,sign*row*example.width(x),example.floor(x,row)))@R.T
            wet=example.bank(band[:,0],band[:,1])-band[:,2]
            weight=ride.smooth(wet/.009)
            # A dry part of the board contributes no foam. A soft edge avoids a jump.
            centre=np.average(band[:,:2],axis=0,weights=weight+1.e-4)
            delta=sign*ride.unit([-tangent[1],tangent[0],0.])[:2]
            xy=centre + offsets[:,None]*delta
            z=example.bank(xy[:,0],xy[:,1])+.0028
            vertices.extend(np.column_stack((xy,z)).tolist())
            attrs.extend((t,u,float(weight.mean())) for u in offsets)
        ob=mesh("Left wash" if sign>0 else "Right wash",vertices,
                (faces if sign>0 else faces[:,::-1]).tolist(),[mat])
        ob.visible_shadow=False
        for name,column in zip(("laydown","across","wetness"),zip(*attrs)):
            ob.data.attributes.new(name,"FLOAT","POINT").data.foreach_set("value",np.array(column,np.float32))


def illuminate(sc):
    world=sc.world=bpy.data.worlds.new("Open sky")
    world.use_nodes=True
    bg=world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.47,.704,.97,1.)
    bg.inputs[1].default_value=.82
    def light(name,mode,pos,energy,rgb,size):
        source=bpy.data.lights.new(name,mode)
        ob=bpy.data.objects.new(name,source)
        bpy.context.collection.objects.link(ob)
        ob.location=pos
        source.energy=energy
        source.color=rgb
        ob.rotation_euler=(Vector((3.2,0.,.6))-ob.location).to_track_quat("-Z","Y").to_euler()
        if mode=="SUN":
            source.angle=size
        else:
            ob.visible_glossy=False
            source.shape="RECTANGLE"
            source.size=size
            source.size_y=size*.3
    light("Sun","SUN",(7.9,-4.,6.4),2.74,(1.,.865,.681),.085)
    light("Light over the crest","AREA",(.6,3.4,4.65),700.,(.78,.938,1.),7.)
    light("Soft front","AREA",(5.2,-3.5,4.),230.,(1.,.938,.87),6.)


def build(opt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.use_denoising=True
    sc.cycles.samples=opt.samples
    sc.cycles.max_bounces=6
    sc.cycles.sample_clamp_indirect=5.
    sc.render.resolution_x=opt.width
    sc.render.resolution_y=round(opt.width*9/16)
    sc.render.resolution_percentage=100
    sc.render.fps=example.FPS
    sc.frame_end=example.LAST
    sc.view_settings.view_transform="AgX"
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.render.image_settings.file_format="JPEG"
    sc.render.image_settings.quality=96
    for k in dir(sc.render):
        if k.startswith("use_stamp") and isinstance(getattr(sc.render,k),bool):
            setattr(sc.render,k,False)
    cam=sc.camera=bpy.data.objects.new("Tracking camera",bpy.data.cameras.new("46 mm"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens=46.
    cam.data.dof.use_dof=True
    cam.data.dof.focus_distance=4.91
    cam.data.dof.aperture_fstop=6.3
    color=paint()
    root=board(color)
    parts=rider(root,color)
    animate(root,parts,cam)
    ocean()
    if not opt.dry:
        wash()
    illuminate(sc)
    for name,frame in example.TAKES.items():
        sc.timeline_markers.new(name.title(),frame=frame)
    sc.frame_set(example.TAKES["turn"])
    return sc


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start a fresh background process with --factory-startup")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path,help="new folder outside the skill")
    ap.add_argument("--width",type=int,default=960)
    ap.add_argument("--samples",type=int,default=24)
    ap.add_argument("--take",choices=[*example.TAKES,"all"],default="all")
    ap.add_argument("--dry",action="store_true",help="hide the illustrative contact foam")
    ap.add_argument("--motion",action="store_true",help="render every integer frame in the study")
    ap.add_argument("--build-only",action="store_true")
    ap.add_argument("--save",action="store_true")
    opt=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if opt.motion and (opt.take!="all" or opt.build_only):
        ap.error("Choose a still, a build check or motion")
    if opt.width<64 or opt.samples<1:
        ap.error("Use a positive sample count and at least 64 pixels in width")
    root=opt.output.resolve()
    if Path(__file__).resolve().parents[1] in root.parents:
        ap.error("Use a new directory outside this skill")
    root.mkdir(parents=True,exist_ok=False)
    sc=build(opt)
    if opt.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(root/"ride.blend"),compress=True)
    if not opt.build_only:
        shots=({f"pose-{i:03d}":i for i in range(1,example.LAST+1)} if opt.motion
               else example.TAKES if opt.take=="all" else {opt.take:example.TAKES[opt.take]})
        for name,frame in shots.items():
            sc.frame_set(frame)
            sc.render.filepath=str(root/(name+".jpg"))
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
