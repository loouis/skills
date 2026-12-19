"""Make two original, neutral clay puppet heads. No fitting or rig code runs here."""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from study_mesh import clay, mesh, sphere, sweep, patch


def face(material, radii, w, h, latitude, sides, pear):
    # Rings fan out from the mouth rim. Their far ends converge on a single pole.
    a = np.arange(sides)*math.tau/sides
    c, s = np.cos(a), np.sin(a)
    sy, cy = np.sin(latitude), np.cos(latitude)
    def polar(lon):
        sn = np.sin(lon)
        return np.stack((c*sn, -cy*np.cos(lon)-sy*sn*s, -sy*np.cos(lon)+cy*sn*s), -1)
    start = .79
    end = polar(start)
    rows = []
    lip_x = w*c
    lip_z = -sy+.029*c*c+h*s*(1-.28*c*c)
    for t in np.linspace(0, 1, sides//3, endpoint=False):
        x = lip_x+(end[:, 0]-lip_x)*t
        z = lip_z+(end[:, 2]-lip_z)*t
        y = -np.sqrt(1-x*x-z*z)
        y -= .042*np.exp(-((t-.058)/.069)**2) * (1-.45*c*c)
        rows.append(np.stack((x, y, z), -1))
    for t in np.linspace(start, math.pi, sides//2, endpoint=False):
        rows.append(polar(t))
    p = np.concatenate(rows+[polar(math.pi)[:1]])
    x, y, z = p.T
    x *= 1.-pear*z-.026*z**2
    y -= np.exp(-((np.abs(x)-.47)/.29)**2-((z+.13)/.25)**2)*.095*(y<0)
    y -= np.exp(-(x/.245)**2-((z+.13)/.16)**2)*.048*(y<0)
    y += np.exp(-((np.abs(x)-.385)/.24)**2-((z-.12)/.23)**2)*.043*(y<0)
    faces = []
    for i in range(len(rows)):
        for j in range(sides):
            k, m = sides*i+j, sides*i+(j+1)%sides
            if i < len(rows)-1:
                faces.append((k, k+sides, m+sides, m))
            else:
                faces.append((k, len(p)-1, m))
    return mesh("Sculpt", None, material, p*np.array(radii), faces)


def iris(at, r, inward, colors, n):
    """Disks on a sphere, with raised pinprick highlights."""
    def disk(mat, radius, height, xoffset=0., zoffset=0.):
        angle = np.arange(n)*math.tau/n
        radial = np.linspace(.0003, radius, 13)[:, None]
        x = np.cos(angle)*radial+xoffset+inward
        z = np.sin(angle)*radial+zoffset-.023
        y = -np.sqrt(height**2-x*x-z*z)
        obj = patch("Detail", None, mat, np.stack((x, y, z), -1)*r+at, wrap=True, reverse=True)
        return obj
    disk(colors["ink"], .693, 1.002)
    disk(colors["iris"], .638, 1.005)
    disk(colors["pupil"], .476, 1.009)
    disk(colors["spark"], .132, 1.012, -.236, .308)
    disk(colors["spark"], .055, 1.014, .122, .184)


def puppet(leaf):
    m = {name:clay('Paint', color, rough, relief, glow)
         for name, color, rough, relief, glow in [
             ('skin', '88BA7C' if leaf else 'E38752', .6, .22, 0),
             ('brow', '2C4837' if leaf else '61302B', .54, .18, 0),
             ('white', 'FFF6DF', .46, .025, .015),
             ('ink', '26212B', .34, .035, 0),
             ('iris', '96562F' if leaf else '39586A', .4, .05, 0),
             ('pupil', '1B141B', .33, .012, 0),
             ('spark', 'FFFCDE', .28, 0, .7),
             ('mouth', '44172B', .8, .08, 0),
             ('tongue', 'ED7874', .6, .14, 0),
             ('nose', 'E69366' if leaf else '53262A', .51, .25, 0),
             ('tooth', 'F9E9C9', .51, .033, 0),
             ('inner', 'F0AB6A' if leaf else 'FFBA85', .61, .16, 0),
             ('outfit', '345393' if leaf else '146C69', .64, .36, 0),
             ('trim', 'FDB84B' if leaf else 'FBCC7B', .6, .22, 0),
             ('foliage', '457F46', .59, .27, 0),
             ('light leaf', 'B7CB57', .56, .15, 0)]}

    rx, ry, rz = (1.08, .94, 1.16) if leaf else (1.26, 1.02, .995)
    w, h, tilt = (.33, .037, .266) if leaf else (.289, .048, .328)
    n = 124 if leaf else 104
    face(m['skin'], (rx,ry,rz), w,h,tilt,n, .2 if leaf else .085)
    mid = -math.sin(tilt)*rz
    def lump(col, at, scale, **kw):
        return sphere("Piece", None, m[col], at, scale, **kw)
    def cube(p):
        return np.sign(p)*np.abs(p)**.52

    lump('mouth', (0, -.414*ry, mid+.02*rz), (.535*rx, .398*ry, .308*rz))
    lump('tongue', (0, -.723*ry, mid-.192*rz), (.179*rx, .049*ry, .091*rz))
    for side in (-1,1):
        # Keep the enamel fixed. Bury each root beyond the maximum upper lip lift.
        lump('tooth', (side*.078*rx, -.916*ry, mid+.006+.047*rz), (.071*rx,.043*ry,.125*rz),
             segments=40, rings=24, form=cube)
        if leaf:
            lump('skin', (side*1.046,-.005,-.154),(.203,.17,.252))
            lump('inner', (side*1.096,-.107,-.164),(.109,.065,.126))
        else:
            lump('brow', (side*.926,.044,.645), (.39,.183,.393))
            lump('inner', (side*.936,-.037,.654), (.296,.14,.278))
        center = np.array((side*.416,-.821,.149) if leaf else (side*.55,-.848,.144))
        radius = .243 if leaf else .212
        lump('white', center, (radius,)*3, segments=n//2, rings=42)
        iris(center,radius,-side*.089, m, 64)
        t = np.linspace(0,1,41)
        z = (.478 if leaf else .437) + .056*np.sin(t*math.pi)-.024*t
        x = side*((.26 if leaf else .368)+(.358 if leaf else .332)*t)
        y = -ry*np.sqrt(1.-(x/(rx*(1.-(.2 if leaf else .085)*z/rz)))**2-(z/rz)**2)-.022
        sweep("Piece",None,m["brow"],np.stack((x,y,z),-1),
              (.061 if leaf else .052)*(1-.3*t)*np.sin(t*math.pi)**.42+.0002,depth=.78)
    lump('nose', (0, -ry*1.047, -.082 if leaf else -.114),
         (.135,.122,.101) if leaf else (.175,.122,.116),
         form=(None if leaf else lambda p:p*np.stack([.89+.28*p[:,2],p[:,0]*0+1,p[:,0]*0+1],-1)))
    if leaf:
        for side in (-1, 1):
            t = np.linspace(0,1,51)
            x = -.014+side*(.594 if side>0 else .426)*t
            z = 1.084+(.27 if side>0 else .21)*np.sin(t*math.pi*.81)+.083*t
            y = -.01+t*(.12 if side==1 else -.123)
            sweep("Piece",None,m["foliage" if side>0 else "light leaf"],
                  np.stack((x,y,z),-1), (.155 if side>0 else .119)*np.sin(t*math.pi)**.73+.001, depth=.85)
    else:
        for j in range(3):
            t=np.linspace(0.,1.,42)
            p=np.stack([-.28+.15*j+.216*t*t, -.08+.11*t, .895+(.24-.044*j)*t],-1)
            sweep("Piece",None,m["skin"],p,.093*np.sin(t*math.pi)**.84+.003,depth=.98)

    # Knitted collar and shoulders behind the chin.
    lump('outfit', (0,.012,-rz-.45), (1.076, .74,.567))
    lump('trim', (0,.012,-rz-.157), (.723, .583,.176))
    lump('outfit', (0,.012,-rz-.116), (.746,.586,.181))
    lump('outfit', (0,.012,-rz+.004), (.642,.527,.167))
    for i in range(-5,6):
        a=i*.202
        lump('trim' if i%3==0 else 'outfit', (.68*math.sin(a), -.53*math.cos(a), -rz-.105),
             (.055, .055,.142),segments=18, rings=16)


def save(out, variant, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    puppet(variant=='sprout')
    rng = random.Random(seed)
    objects = list(bpy.context.scene.objects)
    rng.shuffle(objects)
    for i,obj in enumerate(objects):
        obj.name = obj.data.name = 'part_%03d'%i
        # Put origins on the centroids so origins carry no semantic information.
        coords = np.array([v.co[:] for v in obj.data.vertices])
        pos = coords.mean(axis=0)
        scale = .52 if variant=='sprout' else 1.77
        offset = np.array([.12, .53, -.235]) if variant=='sprout' else np.array([-.478, -.304, .63])
        obj.data.vertices.foreach_set('co',np.require((coords-pos).ravel(),dtype='f',requirements='C'))
        obj.location = pos*scale+offset
        obj.scale = (scale,)*3
        if variant=='cub':
            mod=obj.modifiers.new("Faces","TRIANGULATE")
            bpy.context.view_layer.objects.active=obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.update()
    assert all(not ob.animation_data and not ob.data.shape_keys and not ob.parent
               for ob in bpy.context.scene.objects)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(variant+'.blend')), compress=True)


if __name__=='__main__':
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start in a fresh background process")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    save(out,'sprout',1025)
    save(out,'cub',2700)
