"""Two-stage local face survey and binding. See references/fitting.md for the review gate."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from face_input import load, normalize
from landmarks import solve
from portrait_stage import setup, aim, shot, projection


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n',encoding='utf8')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()[:16]


def create_folder(raw):
    path=Path(raw).resolve()
    path.mkdir(parents=True,exist_ok=False)
    return path


def inspect_views(folder, model, parts, landmarks):
    """Mark both views in SVG. Keep the source render unmodified."""
    names=list(landmarks.get('points',{}))
    safe=html.escape
    rows=[]
    for i,name in enumerate(names):
        rows.append(f'<tr><th>{i+1:02d}</th><td>{safe(name)}</td><td>{safe(landmarks["method"][name])}</td></tr>')
    assigned={}
    for name,keys in landmarks.get('roles',{}).items():
        for key in keys if isinstance(keys,list) else [keys]:
            assigned[key]=name
    meshes=[]
    for key,part in parts.items():
        center=', '.join(f'{v:.3f}' for v in part.c)
        meshes.append(f'<tr><th>{key}</th><td>{safe(part.obj.name)}</td><td>{safe(assigned.get(key,""))}</td><td>{center}</td></tr>')
    views=[]
    for title,view in model["views"].items():
        coords=np.asarray(view['uv'])
        dots=[]
        occupied=[]
        for i,name in enumerate(names):
            x,y=coords @ np.array([*landmarks['points'][name],1.])
            x*=900;y*=900
            chosen="#ffe18c" if "inspect" in landmarks["method"][name] else "#ecfff5"
            px,py=x,y
            for reach in (0,33,51,70,88,110):
                angles=[-np.pi*.5,0.,np.pi,np.pi*.5,np.pi*.25,-np.pi*.25,np.pi*.75,-np.pi*.75]
                choices=[(x+reach*np.cos(t),y+reach*np.sin(t)) for t in angles]
                pt=next(((u,v) for u,v in choices if 14<u<886 and 14<v<886 and
                         all((u-a)**2+(v-b)**2>29**2 for a,b in occupied)),None)
                if pt is not None:
                    px,py=pt
                    break
            occupied.append((px,py))
            dots.append(f'<g><title>{safe(name)}</title>'
                        f'<path d="M{x:.2f} {y:.2f}L{px:.2f} {py:.2f}" stroke="#143532" stroke-width="2.4"/>'
                        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.8" fill="#fc916e" stroke="#153936" stroke-width="1.4"/>'
                        f'<circle cx="{px:.2f}" cy="{py:.2f}" r="13" fill="#143532" stroke="{chosen}" stroke-width="1.7"/>'
                        f'<text x="{px:.2f}" y="{py+4.5:.2f}" text-anchor="middle" font-weight="700" font-size="13" fill="{chosen}">{i+1}</text></g>')
        svg=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 900" font-family="sans-serif">'
             f'<image href="{title}.png" width="900" height="900"/>{"".join(dots)}</svg>')
        (folder/(title+'.svg')).write_text(svg,encoding="utf8")
        views.append(f'<div><h2>{title.capitalize()}</h2>{svg}</div>')
    code=model.get('token','')
    warning=safe(model.get('issue',''))
    state=('Inspect both projections before binding' if code else 'Fit paused')
    page=f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Neutral head survey</title><style>body{{background:#fcf7ec;color:#143532;max-width:1440px;margin:auto;padding:3vw;font:16px/1.5 system-ui}}
section{{display:grid;gap:20px;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr))}}svg{{width:100%;display:block;border-radius:12px}}
h1{{font-weight:600;letter-spacing:-.04em}}table{{border-collapse:collapse;text-align:left;width:100%;font-size:14px}}td,th{{padding:.4rem;border-bottom:1px solid #d9d4c9;overflow-wrap:anywhere}}span{{font:600 15px monospace}}
label{{cursor:pointer}}#hide:checked~section g{{display:none}}#hide:checked~section [id]{{display:none}}h2{{font-size:1rem}}output{{margin-left:1rem}}</style>
<h1>{state}</h1><p>{warning or 'Check the landmarks against the surfaces and the part assignments below. L and R follow the screen. Gold points need particular attention.'}</p>
<p>Fit ID &nbsp; <span>{code or 'none'}</span></p><input id="hide" type="checkbox"><label for="hide"> Hide markers</label><output id="pos">Move across the front view for [u, v]</output>
<section>{''.join(views)}</section>
<section><div><h2>Surface points</h2><table>{''.join(rows)}</table></div>
<div><h2>Parts</h2><table><tr><th>ID</th><th>Name</th><th>Role</th><th>Centre</th></tr>{''.join(meshes)}</table></div></section>
<script>const front=document.querySelector('svg')
front.addEventListener('pointermove',e=>{{let b=front.getBoundingClientRect()
document.querySelector('output').textContent='['+[(e.clientX-b.x)/b.width,(e.clientY-b.y)/b.height].map(v=>v.toFixed(4)).join(', ')+']'}})</script>"""
    (folder/'review.html').write_text(page,encoding='utf8')


def survey(opts):
    parts=load(opts.source)
    guide=read(opts.guide) if opts.guide else {}
    if not isinstance(guide,dict) or set(guide)-{'head','roles','lip_seed','points'}:
        raise ValueError('Unknown guide key')
    skull,origin,radius=normalize(parts,guide.get('head'))
    folder=create_folder(opts.output)
    model={'views':{},'guide':guide,'head':skull,'parts':{
        k:{'name':p.obj.name,'centre':p.c.tolist(),'size':p.size.tolist()} for k,p in parts.items()}}
    scene=bpy.context.scene
    cam=setup(scene,origin,radius,opts.size,opts.samples,opts.metal)
    for title,yaw in [('front',0),('oblique',36)]:
        aim(cam,origin,radius,yaw)
        shot(scene,folder/(title+'.png'))
        model['views'][title]={'uv':(np.array(projection(cam)) @ np.block(
            [[np.eye(3)*radius, origin[:,None]],[np.zeros((1,3)), np.ones((1,1))]])).tolist()}
    try:
        layout=solve(parts,skull,guide)
    except ValueError as err:
        model['issue']=str(err)
        write(folder/'survey.json',model)
        inspect_views(folder,model,parts,{})
        raise
    model['fit']=layout
    model['token']=digest(layout)
    write(folder/'survey.json',model)
    inspect_views(folder,model,parts,layout)
    print('Proposals only. Inspect both views in',folder/'review.html')


def bind_reviewed(opts):
    packet=read(Path(opts.study)/'survey.json')
    parts=load(opts.source)
    guide=packet['guide']
    head,origin,radius=normalize(parts,guide.get('head'))
    layout=solve(parts,head,guide)
    if (opts.reviewed!=digest(layout) or opts.reviewed!=packet.get('token') or packet.get('fit')!=layout):
        raise ValueError("Unreviewed or stale fit. Survey the exact input and inspect both views again.")
    from face_bind import build, validate_pose
    from movements import animate
    folder=create_folder(opts.output)
    scene=bpy.context.scene
    cam=setup(scene,origin,radius,opts.size,opts.samples,opts.metal)
    aim(cam,origin,radius,opts.angle)
    controls,receipt=build(parts,layout,origin,radius)
    animate(controls,opts.recipe,read(opts.motion) if opts.motion else None)
    receipt.update({'fit':opts.reviewed,'controller':controls.name,'recipe':'custom' if opts.motion else opts.recipe})
    validate_pose(parts,receipt,controls)
    scene.frame_set(0)
    scene.render.filepath='//renders/'
    bpy.ops.object.select_all(action='DESELECT')
    controls.select_set(True)
    bpy.context.view_layer.objects.active=controls
    saved=bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Fitted.blend'),compress=True,copy=True)
    if 'FINISHED' not in saved:
        raise RuntimeError('Save failed.')
    write(folder/'binding.json',receipt)
    print("Saved provisional rig. Verify the copy before use.")


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    modes=parser.add_subparsers(dest='mode',required=True)
    for mode in ('survey','bind'):
        p=modes.add_parser(mode)
        p.add_argument('source',type=Path)
        p.add_argument('output',type=Path)
        p.add_argument('--size',type=int,default=720)
        p.add_argument('--samples',type=int,default=16)
        p.add_argument('--metal',action='store_true')
        if mode=='survey':
            p.add_argument('--guide')
        else:
            p.add_argument('--study',required=True)
            p.add_argument('--reviewed',required=True)
            movement=p.add_mutually_exclusive_group()
            movement.add_argument('--recipe',choices=['curious','delight','doubt'],default='curious')
            movement.add_argument('--motion')
            p.add_argument('--angle',type=float,default=0.)
    opts=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not 128<=opts.size<=4096 or not 1<=opts.samples<=4096:
        raise ValueError('Check resolution and sample count')
    (survey if opts.mode=='survey' else bind_reviewed)(opts)
