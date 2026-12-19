"""Pose a verified neutral puppet using native relative keys, pivots and bounded controls."""
import math
import bpy
import numpy as np
from face_controls import relative_delta, bind, rest_vectors
from movements import add_controls
from landmarks import SIDES
from study_mesh import patch, clay


def empty(name, pos, parent=None):
    obj=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=.03
    obj.parent=parent
    obj.location=pos
    return obj


def ease(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)


def eye_group(parts, roles, side, sign, radius, origin, ctl, mat):
    """Move every piece about one centre. Keep both lids in head space."""
    globe=parts[roles['eye.'+side]]
    center=origin+globe.c*radius
    r=globe.size.mean()/2
    first=empty("Aim "+side,center)
    parent=first
    for i,(name,axis,limit) in enumerate([('LookRight',2,.29),('LookLeft',2,-.29),
                                          ('LookDown',0,.206),('LookUp',0,-.206)]):
        if i:
            parent=empty(name+' '+side,(0.,0.,0.),parent)
        bind(parent,'rotation_euler',ctl,name,index=axis,scale=limit)
    bpy.context.view_layer.update()
    members=[roles['eye.'+side],*roles['inlays.'+side]]
    for key in members:
        ob=parts[key].obj
        # Preserve the original rest transform, including any non-uniform parent scale.
        world=ob.matrix_world.copy()
        inv=ob.matrix_basis.inverted()
        ob.parent=parent
        ob.matrix_parent_inverse=parent.matrix_world.inverted() @ world @ inv
    bpy.context.view_layer.update()
    for key in members:
        part=parts[key]
        M=np.array(part.obj.matrix_world)
        local=np.array([v.co[:] for v in part.obj.data.vertices])
        if np.max(abs(local@M[:3,:3].T+M[:3,3]-part.world))>1.e-4*radius:
            raise ValueError("Eye parent changed the resting surface.")
    cover=max(float(np.max(np.linalg.norm(parts[k].p-globe.c,axis=1))/r) for k in members)
    lids=[]
    lon,v=np.meshgrid(np.linspace(-math.pi/2+.0001,math.pi/2-.0001,81),np.linspace(0.,1.,33))
    c=np.cos(lon)
    for top in (True,False):
        direction=1 if top else -1
        def roll(closing,lift):
            open_angle=(.94 if top else -.92+.28*lift)-direction*.114*sign*np.sin(lon)
            closed=.085+.135*c*c+.036*sign*np.sin(lon)-direction*.053
            rim=(1.-closing)*open_angle+closing*closed
            theta=rim+v*(direction*2.44-rim)
            shell=cover+(.041 if top else .021)+.028*np.exp(-((v-.067)/.071)**2)
            def arc(dist,angle,x,cosine):
                return np.stack([dist*np.sin(x), -dist*cosine*np.cos(angle),dist*cosine*np.sin(angle)],-1)
            t=np.sin(np.linspace(0.,math.pi/2,7,endpoint=False)[:,None])
            lip=arc(.985+(shell[:1]-.985)*t,rim[:1]+direction*.054*(1-t),lon[:1],c[:1])
            return center+np.concatenate((lip,arc(shell,theta,lon,c)))*r*radius
        a,b=roll(0.,0.),roll(1.,0.)
        name=('Upper' if top else 'Lower')+' lid '+side
        obj=patch(name,None,mat,a,reverse=not top)
        lids.append(obj.name)
        def key(label,delta,channel,response='linear'):
            relative_delta(obj,label,delta.reshape(-1,3),ctl,channel,response)
        blink='Blink.'+side
        cheek='Cheek.'+side
        key('Close',b-a,blink)
        key('Arc at midpoint',roll(.5,0.)-(a+b)*.5,blink,'middle')
        if not top:
            delta=roll(0.,1.)-a
            key('Cheek support',delta,cheek)
            key('Make room at closure',-delta,(cheek,blink))
    return {'pivot':first.name,'center':center.tolist(),'radius':float(r*radius),
            'objects':[parts[k].obj.name for k in members],'lids':lids}


def build(parts,layout,origin,radius):
    marks={k:np.asarray(v) for k,v in layout['points'].items()}
    roles=layout['roles']
    head=parts[roles['head']]
    ctl=empty('Face controls',origin+[0.,0.,radius*(head.hi[2]+.55)])
    ctl.empty_display_type='SPHERE'
    ctl.empty_display_size=radius*.09
    add_controls(ctl,'tongue' in roles)
    receipt={'skull':head.obj.name,'rim':layout['rim'],'scale':radius,'origin':origin.tolist(),
             'eyes':{},'upper':[parts[k].obj.name for k in roles['upperTeeth']],
             'controls':list(ctl.keys()),'objects':{k:q.obj.name for k,q in parts.items()}}
    x,y,z=head.p.T
    width=float(marks['corner.R'][0]-marks['corner.L'][0])
    center=(marks['corner.R'][0]+marks['corner.L'][0])*.5
    half=width/2.
    mid=(marks['upperLip'][2]+marks['lowerLip'][2])*.5
    gap=marks['upperLip'][2]-marks['lowerLip'][2]
    eye_z=(marks['eye.L'][2]+marks['eye.R'][2])/2.
    reach=eye_z-mid
    if reach<.12 or gap<=0 or width<=0:
        raise ValueError('Review the vertical face landmarks.')
    if any(parts[k].obj.children for k in roles['inlays.L']+roles['inlays.R']+[roles['eye.L'],roles['eye.R']]):
        raise ValueError("Isolate the eye pieces from child objects before binding.")
    for p in parts.values():
        rest_vectors(p.obj,"Face fit rest")
    def key(p,label,dp,channel,response='linear'):
        rel=np.broadcast_to(dp,p.p.shape)
        if not np.isfinite(rel).all():
            raise ValueError("Invalid shape delta.")
        relative_delta(p.obj,label,p.local_delta(rel,radius),ctl,channel,response)
    def row(w,vector):
        return w[:,None]*np.asarray(vector)
    def region(name,widths):
        return np.exp(-np.square((head.p-marks[name])/widths).sum(1))
    def sculpt(name,motion,channel=None):
        key(head,name,motion,channel or name)
    # Mouth rim membership follows the scanned boundary. Do not assume vertex IDs or row counts.
    rim=np.array(layout['rim'])
    nearest_dist=np.empty(len(x))
    from mathutils.kdtree import KDTree
    tree=KDTree(len(rim))
    for i in rim:
        tree.insert(head.p[i],int(i))
    tree.balance()
    for i,v in enumerate(head.p):
        nearest_dist[i]=tree.find(v)[2]
    h=np.clip((x-center)/half,-1.,1.)
    # A narrow mouth needs distinct upper and lower rims. At the corners they
    # share vertices. Fan the falloff out there so the smile can lift as a unit.
    corner=ease((abs(h)-.42)/.58)
    support=.77*gap + .29*width*corner
    upper=ease(.5+(z-mid)/np.maximum(support,1.e-4))
    lower=1.-upper
    front=ease((-y-.07)/.35)
    near=np.exp(-(nearest_dist/(.31*width))**2)*front
    inner=np.exp(-(nearest_dist/(.20*width))**2)*(1.-h*h)*front
    chin=region('chin',(.59*width,.63*width,.59*width))
    opening=min(.29*width,.48*reach)
    down=np.maximum(lower*near*(1.-.69*corner),chin*.76*lower)
    hinge=marks['chin'][1]+width*.85
    angle=opening/max(.12,hinge-marks['lowerLip'][1])
    turn=angle*down
    pivot=mid+.46*reach
    jaw=np.stack([np.zeros(len(x)),(y-hinge)*(np.cos(turn)-1)-(z-pivot)*np.sin(turn),
                  (y-hinge)*np.sin(turn)+(z-pivot)*(np.cos(turn)-1)],1)
    sculpt('Jaw',jaw)
    sculpt('Purse',np.stack([-.095*width*h*near,-.091*width*near,.042*width*h*h*near],1))
    sculpt('LipRaise',row(upper*inner,[0,-.009*width,.096*width]))
    sculpt('LipPress',row((lower-upper)*inner,[0,0,.39*gap]))
    sculpt('Jaw and purse',-jaw*.32*near[:,None],('Jaw','Purse'))
    sculpt('NoseUp',row(region('nose',(.31*width,.43*width,.36*reach)),[0,-.021*width,.070*width]))
    sculpt('Bridge',row(region('bridge',(.23,.39,.34)),[0,-.035,.024]))
    if 'nose' in roles:
        nose=parts[roles['nose']]
        key(nose,'Nose tip',[0,-.021*width,.070*width],'NoseUp')
        key(nose,'Bridge contact',[0,-.007,.005],'Bridge')
    if 'tongue' in roles:
        tong=parts[roles['tongue']]
        key(tong,'Follow jaw',[0,.019*width,-.19*opening],'Jaw')
        tilt=ease((tong.c[1]-tong.p[:,1])/max(tong.size[1],.001)+.5)
        key(tong,'Tongue lift',row(.55+.45*tilt,[0,-.037*width,.118*width]),'Tongue')
    mat=head.obj.active_material
    if mat is None:
        mat=clay("Lid clay","BA875D",.57,.04,0.)
    for side,sign in SIDES:
        suffix='.'+side
        def local(name,dp):
            sculpt(name+suffix,dp)
        # Keep corner influences separate and let the upper cheek support the eye.
        corner=region('corner'+suffix,(.244*width,.52*width,.285*width))
        cheek=region('cheek'+suffix,(.37,.3,.57*reach))
        smile=row(corner,[sign*.103*width,-.018*width,.145*width])
        local('Smile',smile)
        local('Drop',row(corner,[-sign*.026*width,.011*width,-.091*width]))
        scoop=row(cheek,[.012*sign,-.036,.107*reach])
        local('Cheek',scoop)
        sculpt('Lift support'+suffix,-.21*scoop*corner[:,None],('Smile'+suffix,'Cheek'+suffix))
        sculpt('Jaw release'+suffix,-.34*jaw*corner[:,None],('Smile'+suffix,'Jaw'))
        local('Forehead',row(region('forehead'+suffix,(.32,.32,.31)),[0,-.018,.065*reach]))
        flap=region('flare'+suffix,(.15,.36,.15))
        change=[sign*.031*width,-.021*width,.021*width]
        local('Flare',row(flap,change))
        if 'nose' in roles:
            w=ease(.5+sign*(nose.p[:,0]-nose.c[0])/nose.size[0])
            key(nose,'Nostril'+suffix,row(w,change),'Flare'+suffix)
        brow=region('brow'+suffix,(.29,.35,.27))
        local('BrowUp',row(brow,[0,.0,.10*reach]))
        local('BrowIn',row(brow,[-sign*.049,0,-.066*reach]))
        if 'brow'+suffix in roles:
            item=parts[roles['brow'+suffix]]
            inside=ease(.5-sign*(item.p[:,0]-item.c[0])/item.size[0])
            up=.145*reach*(.67+.45*inside)
            key(item,'Lift',np.stack([up*0,.49*up,up],1),'BrowUp'+suffix)
            key(item,'Question',row(.43+.57*inside,[-sign*.082,-.037,-.115*reach]),'BrowIn'+suffix)
            key(item,'Forehead support',[0,.006,.027*reach],'Forehead'+suffix)
        receipt['eyes'][side]=eye_group(parts,roles,side,sign,radius,origin,ctl,mat)
    return ctl,receipt


def validate_pose(parts,receipt,controls):
    scene=bpy.context.scene
    for f in (0,scene.frame_end+1):
        scene.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        if any(abs(controls[k])>1e-6 for k in receipt['controls']):
            raise ValueError("Expected a neutral seam.")
        for part in parts.values():
            ev=part.obj.evaluated_get(dg)
            p=np.empty(len(ev.data.vertices)*3,dtype='f')
            ev.data.vertices.foreach_get('co',p)
            mat=np.array(ev.matrix_world)
            error=np.max(abs(p.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]-part.world))
            if error>receipt['scale']*2.e-5:
                raise ValueError('Rest changed on '+part.obj.name)
