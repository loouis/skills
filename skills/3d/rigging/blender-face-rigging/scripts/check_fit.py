"""Reopen a fitted scene to test its controls, rest field, rim and projected lid contact."""
import hashlib
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def read_array(collection, attr, dtype='f'):
    a=np.empty(len(collection)*3, dtype=dtype)
    collection.foreach_get(attr,a)
    return a.reshape(-1,3)


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def simple_ring(xz):
    # Proper crossing of non-adjacent edges, including the wrap.
    end=np.roll(xz,-1,axis=0)
    a=end-xz
    b=xz[None]-xz[:,None]
    c=a[:,0,None]*b[:,:,1]-a[:,1,None]*b[:,:,0]
    cuts=c*np.roll(c,-1,axis=1)<-1.e-17
    return not (cuts&cuts.T).any()


def bvh(obj):
    points=read_array(obj.data.vertices,'co')
    transform=np.asarray(obj.matrix_world)
    p=points@transform[:3,:3].T+transform[:3,3]
    tri=read_array(obj.data.loop_triangles,'vertices','i')
    return BVHTree.FromPolygons(p.tolist(),tri.tolist(),all_triangles=True)


def closed_test(eye,dg):
    """Inspect the full projected disc, including the edges of its applied details."""
    def trees(names):
        return [bvh(bpy.data.objects[n].evaluated_get(dg)) for n in names]
    barriers=trees(eye['lids'])
    detail=trees(eye['objects'])
    x,y,z=eye['center']
    unit=eye['radius']
    def depth(instances,point):
        hits=[t.ray_cast(point,(0.,1.,0.),4.*unit)[3] for t in instances]
        return min((h for h in hits if h is not None),default=np.inf)
    count,leaks=0,0
    for i in np.linspace(-1.08,1.08,53):
        for j in np.linspace(-1.08,1.08,53):
            point=(x+unit*i,y-2.*unit,z+unit*j)
            optic=depth(detail,point)
            if np.isfinite(optic):
                count+=1
                if depth(barriers,point)>=optic:
                    leaks+=1
    check(count>300 and leaks==0,f'Closed lid has {leaks} exposed samples out of {count}')
    return count


def triangles(verts, indices):
    a,b,c=verts[indices].transpose(1,0,2)
    return np.cross(b-a,c-a)


def surface_step(base, previous, now, label):
    """Compare the same oriented cells, including the hidden returns on the rim."""
    areas=np.linalg.norm(now,axis=1)
    ratio=areas/np.linalg.norm(base,axis=1)
    def cosine(a):
        return np.sum(a*now,axis=1)/np.maximum(np.linalg.norm(a,axis=1)*areas,1.e-25)
    rest_dot=cosine(base)
    step_dot=cosine(previous)
    check(np.isfinite(ratio).all() and np.min(ratio)>.025,f'{label} collapsed cell {ratio.argmin()}')
    check(rest_dot.min()>0,f'{label} reversed relative to rest at cell {rest_dot.argmin()}')
    check(step_dot.min()>0,f'{label} flipped since previous sample at cell {step_dot.argmin()}')
    return float(min(rest_dot.min(),step_dot.min())),float(ratio.min())


def lid_check(obj, values, pose, cache, state, stats, scale):
    """Evaluate the fitted rig directly, including its midpoint and cheek correctives."""
    name=obj.name
    if name not in cache:
        keys=obj.data.shape_keys.key_blocks
        p=read_array(keys[0].data,'co').astype(float)
        delta={key:read_array(keys[key].data,'co')-p for key in values}
        indices=read_array(obj.data.loop_triangles,'vertices','i')
        base=triangles(p/scale,indices)
        check(np.all(np.linalg.norm(base,axis=1)>0),f'Degenerate rest cell on {name}')
        cache[name]=(p,delta,indices,base)
    p,delta,indices,base=cache[name]
    goal=p.copy()
    for key,weight in values.items():
        slot=obj.data.shape_keys.key_blocks[key]
        # Blender can return zero for a nonzero product below 1e-4. Bound the
        # physical effect of that endpoint case, and keep the ideal vertex test.
        residual=abs(slot.value-weight)
        endpoint=(slot.value==0. and 0.<weight<1.e-4 and
                  np.max(np.abs(delta[key]))*weight<scale*2.e-5)
        check(not slot.mute and (residual<1.e-5 or endpoint),
              f'Check {name} / {key} at {pose}, expected {weight}, got {slot.value}')
        if endpoint and residual>=1.e-5:
            stats['tiny_zero_weights']=stats.get('tiny_zero_weights',0)+1
        goal+=weight*delta[key]
    q=read_array(obj.data.vertices,'co').astype(float)
    check(q.shape==goal.shape and np.max(abs(q-goal))<scale*2.e-5,f'Check lid mesh on {name} at {pose}')
    normal=triangles(q/scale,indices)
    dot,area=surface_step(base,state.get(name,base),normal,f'{name} at {pose}')
    state[name]=normal
    stats['lid_cells']+=len(indices)
    stats['min_lid_dot']=min(stats['min_lid_dot'],dot)
    stats['min_lid_area']=min(stats['min_lid_area'],area)


def inspect(substeps=2):
    check(1<=substeps<=16,'Choose 1–16 samples per frame')
    scene=bpy.context.scene
    folder=Path(bpy.data.filepath).parent
    info=json.loads((folder/'binding.json').read_text())
    parts=bpy.data.objects
    ctl=parts[info['controller']]
    head=parts[info['skull']]
    rig=[*scene.objects,*[o.data.shape_keys for o in scene.objects if o.type=='MESH' and o.data.shape_keys]]
    ds=[driver for obj in rig if obj.animation_data for driver in obj.animation_data.drivers]
    check(ds and len(info['controls'])>=26,"Missing rig components")
    scale=info['scale']
    root=np.array(info['origin'])
    rim=info['rim']
    seen={}
    frozen={}
    stats={'positions':0,'recipe':info['recipe'],'controls':len(info['controls']),'drivers':len(ds),
           'min_relative_area':1.,'max_relative_area':1.,'min_normal_dot':1.,'max_rigid_error':0.,
           'closed_samples':0,'blink_checks':0,'range':0.}
    stats.update(lid_cells=0,tiny_zero_weights=0, min_lid_dot=1., min_lid_area=1., samples_per_frame=substeps)
    lid_cache={}
    previous={}
    end=scene.frame_end+1
    check(scene.frame_start==0 and 4<=end<=2400,'Unexpected study length')
    moving=set()
    for i in range(substeps*end+1):
        pose=i/substeps
        scene.frame_set(i//substeps,subframe=(i%substeps)/substeps)
        dg=bpy.context.evaluated_depsgraph_get()
        def world(name):
            obj=parts[name].evaluated_get(dg)
            m=np.array(obj.matrix_world)
            p=read_array(obj.data.vertices,'co')@m[:3,:3].T+m[:3,3]
            check(np.isfinite(p).all(),f'{name} has invalid points at {pose}')
            return (p-root)/scale
        check(all(k.is_valid and k.driver.is_valid for k in ds),f'Driver error at {pose}')
        active=[ctl[k] for k in info['controls']]
        moving.update(k for k in info['controls'] if ctl[k]>1.e-5)
        check(all(-1.e-6<=k<=1.000001 for k in active),f'Out of range at {pose}')
        if i in (0,substeps*end):
            check(max(map(abs,active))<1.e-6,'Neutral endpoints required')
        for name in info['objects'].values():
            obj=parts[name].evaluated_get(dg)
            a=read_array(obj.data.attributes['Face fit rest'].data,'vector')
            digest=hashlib.sha256(a.tobytes()).digest()
            check(digest==frozen.setdefault(name,digest),f'Rest changed on {name}')
            if i in (0,substeps*end):
                p=world(name)
                check(np.max(abs(p-seen.setdefault(name,p)))<2.e-5,f'Nonmatching wrap on {name}')
                local=read_array(obj.data.vertices,'co')
                check(np.allclose(a,local,atol=2.e-6,rtol=2.e-6),f'Neutral differs from rest on {name}')
        p=world(head.name)
        mouth=p[rim][:,[0,2]]
        check(simple_ring(mouth),f'Mouth boundary crosses at {pose}')
        if not i:
            tri=read_array(head.data.loop_triangles,'vertices','i')
            start=p
        stats['range']=max(stats['range'],float(abs(p-start).max()))
        a,b,c=p[tri].transpose((1,0,2))
        n=np.cross(b-a,c-a)
        size=np.linalg.norm(n,axis=1)
        if not i:
            keep=size>1.e-10
            base_area=size[keep]
            base=n[keep]/base_area[:,None]
        relative=size[keep]/base_area
        dot=(base*n[keep]).sum(1)/np.maximum(size[keep],1.e-15)
        stats['min_normal_dot']=min(stats['min_normal_dot'],float(dot.min()))
        stats['min_relative_area']=min(stats['min_relative_area'],float(relative.min()))
        stats['max_relative_area']=max(stats['max_relative_area'],float(relative.max()))
        check(relative.min()>.08 and relative.max()<8 and dot.min()>0,
              f'Inspect folding at {pose}, area range {relative.min():.3f} to {relative.max():.3f}, normal dot {dot.min():.3f}')
        def rigid_test(actual,goal,label):
            error=float(np.max(abs(actual-goal)))
            stats['max_rigid_error']=max(stats['max_rigid_error'],error)
            check(error<2.e-5,f'Rigid drift on {label} at {pose}')
        for n in info['upper']:
            rigid_test(world(n),seen[n],n)
        for side,eye in info['eyes'].items():
            center=(np.asarray(eye['center'])-root)/scale
            # Independent model of the yaw then pitch pivots. Also checks driver signs.
            yaw=.29*(ctl['LookRight']-ctl['LookLeft'])
            pitch=.206*(ctl['LookDown']-ctl['LookUp'])
            a,b=np.cos(yaw),np.sin(yaw)
            u,v=np.cos(pitch),np.sin(pitch)
            turn=np.array([[a,-b,0],[b,a,0],[0,0,1]])@np.array([[1,0,0],[0,u,-v],[0,v,u]])
            for n in eye['objects']:
                rigid_test(world(n),(seen[n]-center)@turn.T+center,n)
            blink=ctl['Blink.'+side]
            cheek=ctl['Cheek.'+side]
            values={'Close':blink,'Arc at midpoint':4.*blink*(1.-blink)}
            for j,name in enumerate(eye['lids']):
                if j:
                    values.update({'Cheek support':cheek,'Make room at closure':cheek*blink})
                lid_check(parts[name].evaluated_get(dg),values,pose,lid_cache,previous,stats,scale)
            if blink>.9999:
                stats['closed_samples']+=closed_test(eye,dg)
                stats['blink_checks']+=1
        stats['positions']+=1
    check(moving,'No control left the rest pose.')
    if any(not key.startswith(('Look','Blink.','Tongue')) for key in moving):
        check(stats['range']>1.e-6,'The skin never moved')
    if info['recipe'] in ('curious','delight','doubt'):
        check(stats['blink_checks']>=2,'Missing blink')
    print(json.dumps(stats,indent=2))
    return stats


if __name__=='__main__':
    import argparse
    import sys
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--substeps',type=int,default=2,choices=range(1,17))
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    inspect(args.substeps)
