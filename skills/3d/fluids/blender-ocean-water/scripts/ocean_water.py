"""Sea water for Blender Cycles: the surface from above, the surface from below, foam lace, spray, white water, sky and render settings.

Import it from a Blender script (add this folder to sys.path). Units are metres. Tested in Blender 5.3 with Cycles.

    look = load_look('tropical')                     # or 'deep', or a path to your own copy of the JSON
    water.data.materials.append(sea_material(look))  # camera above the water
    water.data.materials.append(below_material(look))  # camera under the water; the mesh must be closed (surface, sides, bottom)
    sky(scene, look); add_sun(scene, look); render_settings(scene, look, view='above')

The materials read these attributes from the water mesh, one value for each point. A missing one counts as 0.
    rest   vector  metres. Where this bit of water was before the wave took it. EVERY pattern is drawn from it, so ripples and foam ride with the water.
    open   0..1    1 on the open sea, 0 on the steep wall of a breaking wave (long folds are drawn there)
    pull   0..1    how strongly the wave has drawn the water out; takes the grey mirror off the wall
    up     0..1    height within the wave: 0 trough, 1 crest; colours the foot
    lip    0..1    0 on the body of the sea, 1 at the far edge of a sheet thrown through the air
    sheet  vector  metres. Place on the thrown sheet: (time since it was thrown x speed, place along the crest, 0)
    fresh  0..1    where new foam lies on the sea
"""
import json, math, os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def load_look(name='tropical'):
    path = name if name.endswith('.json') else os.path.join(HERE, '..', 'assets', 'looks', name + '.json')
    with open(path) as f:
        return json.load(f)


def sun_direction(azimuth, elevation):
    """Unit vector towards the sun. Azimuth in degrees: 0 = +Y, 90 = +X."""
    a, e = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


class Nodes:
    """Short hand for shader nodes. n('Bump', Strength=.5, Normal=socket) makes the node, sets or links its inputs and returns an output.
    _name=value sets a property of the node, i0/i1/i2 address inputs by number, _out picks the output."""
    def __init__(self, tree):
        self.nodes, self.links = tree.nodes, tree.links

    def __call__(self, kind, _out=0, **kw):
        node = self.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            if k[0] == '_':
                setattr(node, k[1:], v)
        for k, v in kw.items():
            if k[0] == '_':
                continue
            socket = node.inputs[int(k[1:]) if k[0] == 'i' and k[1:].isdigit() else k.replace('_', ' ')]
            if isinstance(v, bpy.types.NodeSocket):
                self.links.new(v, socket)
            else:
                socket.default_value = v
        return node.outputs[_out]

    def math(self, op, a, b=0., c=0.): return self('Math', _operation=op, i0=a, i1=b, i2=c)
    def add(self, a, b): return self.math('ADD', a, b)
    def sub(self, a, b): return self.math('SUBTRACT', a, b)
    def mul(self, a, b): return self.math('MULTIPLY', a, b)
    def top(self, a, b): return self.math('MAXIMUM', a, b)
    def ramp(self, v, lo, hi, a=0., b=1.): return self('MapRange', _interpolation_type='SMOOTHSTEP', Value=v, From_Min=lo, From_Max=hi, To_Min=a, To_Max=b)
    def value(self, name): return self('Attribute', _out='Fac', _attribute_name=name)
    def vector(self, name): return self('Attribute', _out='Vector', _attribute_name=name)
    def stretch(self, v, k): return self('VectorMath', _operation='MULTIPLY', i0=v, i1=k)
    def dot(self, a, b): return self('VectorMath', _out='Value', _operation='DOT_PRODUCT', i0=a, i1=b)
    def noise(self, v, k, **kw): return self('TexNoise', Vector=self.stretch(v, k), Scale=1., **kw)
    def mix(self, f, a, b, how='MIX'):
        full = lambda c: c if isinstance(c, bpy.types.NodeSocket) else (*c, 1)
        return self('MixRGB', _blend_type=how, Fac=f, Color1=full(a), Color2=full(b))
    def wander(self, v, scale, by, detail=3.):
        """The place, pushed about by a soft noise: turns straight cell edges into natural ones."""
        n = self('VectorMath', _operation='SUBTRACT', i0=self('TexNoise', _out='Color', Vector=v, Scale=scale, Detail=detail), i1=(.5, .5, .5))
        return self('VectorMath', _operation='MULTIPLY_ADD', i0=n, i1=(by, by, by), i2=v)


def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = Nodes(m.node_tree)
    return m, n, n.nodes.new('ShaderNodeOutputMaterial')


# ---------------------------------------------------------------- the surface

# size (1 / scale, in metres), bump distance (metres), stretch along the flow
FLAT = ((7., .0374, .55), (17., .0145, .65), (42., .0054, .80))
FOLDS = ((2.6, .0682, .07), (6.5, .0279, .10))
WALL = ((18., .0285, .28), (48., .0110, .50), (120., .0046, .80))
BELOW = ((2.4, .050, .55), (7., .022, .55), (17., .0085, .65), (42., .0032, .80))


def ripples(n, rest, look):
    """One bump on top of the other, from 40 cm down to 1 cm. No layer is strong alone."""
    flat = n.value('open')
    wall = n.sub(1., flat)
    normal = {}
    for size, high, along in FLAT:   # the open sea: small waves lying along the crest
        normal = {'Normal': n('Bump', Strength=flat, Distance=high * look['chop'], Height=n.noise(rest, (size, size * along, size), Detail=2., Roughness=.5, Distortion=.35), **normal)}
    for size, high, along in FOLDS:   # the wall: a few long folds, drawn out by the pull of the wave, one quarter of them sharpened into lines
        a = n.noise(rest, (size * along, size, size * along), Detail=2., Roughness=.5)
        line = n.math('POWER', n.sub(1., n.math('ABSOLUTE', n.math('MULTIPLY_ADD', a, 2., -1.))), 3.)
        normal = {'Normal': n('Bump', Strength=wall, Distance=high * look['folds'], Height=n('Mix', _data_type='FLOAT', i0=.25, i2=a, i3=line), **normal)}
    patchy = n.ramp(n.noise(rest, (.5, .9, .5), Detail=3.), .35, .65, .45, 1.)   # calmer and rougher places, metres wide: even ripples look like hammered metal
    for size, high, along in WALL:
        a = n.noise(rest, (size * along, size, size * along), Detail=2., Roughness=.5)
        round_ = n.noise(n('VectorMath', _operation='ADD', i0=rest, i1=(size, 3., 1.)), (size * .9, size * .6, size * .9), Detail=2., Roughness=.55)
        h = n('Mix', _data_type='FLOAT', i0=n.ramp(n.noise(rest, (1.1, 1.7, 1.1), Detail=2.), .38, .62, .3, .85), i2=round_, i3=a)
        normal = {'Normal': n('Bump', Strength=n.mul(patchy, n.math('MULTIPLY_ADD', flat, -.7, 1.)), Distance=high * look['relief'], Height=h, **normal)}
    return normal['Normal']


def lace(n, rest, look):
    """Foam lying on the open sea: broken threads round clear holes, never on the steep wall. Old foam lies in patches some metres long; `fresh` adds new foam."""
    r = n.stretch(rest, (1., 1., .35))
    w = n.wander(r, 1.1, .75, 4.)
    fine = n.wander(w, 9., .05)
    edge = lambda v, k: n('TexVoronoi', _feature='DISTANCE_TO_EDGE', Vector=n.stretch(v, (.8, .55, .8)), Scale=k)
    grain = n.noise(r, (26., 26., 26.), Detail=8., Roughness=.75)
    gathered = n.ramp(n.noise(r, (.17, .11, .2), Detail=5., Roughness=.62), .43, .61)
    thin = n.ramp(n.noise(r, (.9, .6, .9), Detail=4., Roughness=.6), .36, .62)
    much = n.top(n.mul(n.mul(gathered, n.math('MULTIPLY_ADD', thin, .62, .38)), .60 * look['lace_old']), n.mul(n.value('fresh'), 1.05))
    holes = n.math('MULTIPLY_ADD', edge(w, .8), .55, n.math('MULTIPLY_ADD', edge(w, 2.3), .95, n.math('MULTIPLY_ADD', edge(fine, 6.8), .75, n.mul(edge(fine, 21.), .45))))
    holes = n.add(holes, n.math('MULTIPLY_ADD', grain, .8, -.36))
    bubbles = n('TexVoronoi', _feature='F1', Vector=r, Scale=75.)
    mask = n.mul(n.ramp(n.sub(much, holes), -.09, .22), n.ramp(much, .03, .16))
    mask = n.mul(mask, n.ramp(bubbles, .12, .42, n.math('MULTIPLY_ADD', much, .5, .45), 1.))
    mask = n.mul(mask, n.mul(n.value('open'), look['lace_white'] * .9))
    return mask, n.add(grain, n.mul(bubbles, .5))   # how much foam, and its relief


def thrown_sheet(n, normal, look):
    """The lip: a thin sheet of water full of air. Sunlight goes through it and comes out soft; it is crumpled, and white only where it is torn."""
    q, lip, rest = n.vector('sheet'), n.value('lip'), n.vector('rest')
    w = n.wander(q, 3., .09)
    thick = n('AmbientOcclusion', _out='AO', _inside=True, _only_local=True, _samples=8, Distance=look['sheet_thickness'])   # 0 thin, 1 thick
    def crease(size, seed):   # short broken lines
        v = n('VectorMath', _operation='ADD', i0=w, i1=(seed, seed * 1.7, seed * .6))
        line = n.math('ABSOLUTE', n.sub(n.noise(v, (size, size * .3, size * 1.5), Detail=2.5, Roughness=.5), .5))
        return n.mul(n.ramp(line, 0., .03, 1., 0.), n.ramp(n.noise(v, (size * .8, size * .5, size * .8), Detail=1.), .45, .62))
    cr = n.top(n.top(n.mul(crease(5., 3.), .9), crease(11., 7.)), n.mul(crease(24., 11.), .8))
    n1 = n('Bump', Strength=1., Distance=.065, Height=n.add(n.noise(w, (9., 3.6, 12.), Detail=5., Roughness=.62), n.mul(cr, -.35)), Normal=normal)
    n2 = n('Bump', Strength=1., Distance=.045, Height=n.add(n.noise(w, (34., 15., 44.), Detail=3., Roughness=.6, Distortion=.6), n.mul(cr, -.3)), Normal=n1)
    cloud = n.ramp(n.noise(q, (1.1, .6, 1.4), Detail=5., Roughness=.6), .3, .7)
    col = n.mix(n.math('MULTIPLY_ADD', cloud, -.35, n.ramp(thick, 0., .75)), look['sheet_thin'], look['sheet_thick'])
    col = n.mix(n.mul(cr, .75), col, look['sheet_crease'])
    lean = n.sub(n.dot(n2, (.35, .45, .82)), n.dot(n('NewGeometry', _out='Normal'), (.35, .45, .82)))   # each little face gets a light and a dark side, so the crumpling reads through the soft light
    lo, hi = look['sheet_faces']
    col = n.mix(1., col, n.mix(n.ramp(lean, -.25, .25), (lo,) * 3, (hi,) * 3), 'MULTIPLY')
    soft = n('MixShader', i0=look['sheet_front'], i1=n('BsdfTranslucent', Color=col, Normal=n2), i2=n('BsdfDiffuse', Color=col, Normal=n2))
    wet = n('MixShader', i0=n('Fresnel', IOR=1.333, Normal=n2), i1=soft, i2=n('BsdfGlossy', Roughness=.03, Normal=n2))
    # white: solid towards the rim, breaking into lace where the body begins
    grain = n('TexNoise', Vector=q, Scale=16., Detail=9., Roughness=.72)
    cells = n.stretch(n.wander(q, 1.9, .5, 4.), (.7, 1., .7))
    edge = lambda k: n('TexVoronoi', _feature='DISTANCE_TO_EDGE', Vector=cells, Scale=k)
    holes = n.math('MULTIPLY_ADD', edge(1.5), .8, n.math('MULTIPLY_ADD', edge(4.2), .8, n.mul(edge(11.), .7)))
    holes = n.add(holes, n.add(n.mul(n.sub(grain, .45), 1.1), n.mul(n.sub(n.noise(rest, (.5, 8., .5), Detail=6., Roughness=.7), .5), 1.5)))
    white = n.mul(n.ramp(n.sub(n.mul(n.ramp(lip, .02, .95), .85), holes), -.01, .05), n.ramp(lip, .2, .5))
    rim = n.mul(n.ramp(n.add(n.mul(lip, 1.15), n.mul(n.sub(grain, .5), 1.1)), .72, .98), n.ramp(lip, .35, .7))
    tear = n.mul(n.ramp(n.add(n.mul(n.noise(q, (7., 5., 7.), Detail=7., Roughness=.7), .6), n.mul(n.noise(rest, (.8, 7., .8), Detail=4., Roughness=.65), .4)), .5, .53), n.ramp(lip, .62, .86))
    thin = n.mul(n.ramp(lip, .02, .75), n.ramp(thick, .35, 1., 1., .55))   # 0 on the body of the sea, 1 on the thin sheet
    return wet, thin, n.mul(n.top(white, rim), .95), n.mul(tear, .9), grain


def sea_material(look, thrown=False, name='Sea from above'):
    """Opaque on purpose. Light soaks in and comes out soft (random walk subsurface), so a thin crest lights up from behind and deep water stays dark. Nothing is seen THROUGH it: that is what makes water look like glass.
    thrown=True adds the lip of a breaking wave (attributes `lip` and `sheet`). Leave it off for open sea: it is quicker."""
    a, light = look['above'], look['light']
    m, n, out = new_material(name)
    rest, flat, pull, lip = n.vector('rest'), n.value('open'), n.value('pull'), n.value('lip')
    normal = ripples(n, rest, a)
    # the colour depends on the direction you look THROUGH the water: towards the sun it is bright and green, away from it dark and blue. The ripples bend that direction, so each has a light and a dark side
    look_in = n('VectorMath', _operation='REFRACT', i0=n('VectorMath', _operation='SCALE', i0=n('NewGeometry', _out='Incoming'), Scale=-1.), i1=normal, Scale=a['bend'])
    lit = n.ramp(n.dot(look_in, tuple(sun_direction(light['azimuth'], light['elevation']))), a['dim'], a['bright'])
    col = n.mix(1., n.mix(lit, a['shade'], a['sunlit']), n.mix(n.ramp(n.value('up'), .22, .62), a['foot'], (1, 1, 1)), 'MULTIPLY')
    col = n.mix(n.mul(flat, n.ramp(n.value('up'), .15, .55, 1., 0.)), col, a['sea'])   # the flat sea seen at a low angle: mostly sky, little of its own colour
    keep = 1. - a['wall_mirror']
    body = n('BsdfPrincipled', _subsurface_method='RANDOM_WALK', Base_Color=col, Subsurface_Weight=1., Subsurface_Radius=a['reach'], Subsurface_Scale=1., IOR=1.333,
             Specular_IOR_Level=n.math('MULTIPLY_ADD', pull, -.5 * keep, .5), Specular_Tint=n.mix(pull, (1, 1, 1), (.25, .8, 1.)), Roughness=n.math('MULTIPLY_ADD', pull, .03, a['roughness']), Normal=normal)
    # one foam for the sea and the lip, so there is one colour and one relief to set
    white, relief = lace(n, rest, a)
    deep, through = .02, .25
    if thrown:
        sheet, thin, torn, tear, grain = thrown_sheet(n, normal, a)
        body = n('MixShader', i0=thin, i1=body, i2=sheet)
        white, relief = n.top(white, torn), n('Mix', _data_type='FLOAT', i0=n.ramp(lip, .02, .3), i2=relief, i3=grain)
        deep, through = n('MapRange', Value=n.ramp(lip, .02, .3), To_Min=.02, To_Max=.07), n.math('MULTIPLY_ADD', n.ramp(lip, .45, .8), .35, .25)
    bump = n('Bump', Strength=.9, Distance=deep, Height=relief)
    foam = n('MixShader', i0=through, i1=n('BsdfDiffuse', Color=(*a['foam'], 1), Normal=bump), i2=n('BsdfTranslucent', Color=(.8, .89, .91, 1)))
    surface = n('MixShader', i0=white, i1=body, i2=foam)
    if thrown:   # the rim breaks into crumbs
        surface = n('MixShader', i0=tear, i1=surface, i2=n('BsdfTransparent'))
    shadow = n('BsdfTransparent', Color=n.mix(n.ramp(lip, .02, .45), a['shadow_body'], a['shadow_sheet']))   # some sun gets through a thin sheet and lights what is behind it
    n.links.new(n('MixShader', i0=n('LightPath', _out='Is Shadow Ray'), i1=surface, i2=shadow), out.inputs['Surface'])
    return m


def below_material(look, name='Sea from below'):
    """Clear water for a camera INSIDE a closed water mesh: a window to the sky straight up, a mirror at flat angles, and a body that swallows red first and glows softly."""
    b = look['below']
    m, n, out = new_material(name)
    rest, normal = n.vector('rest'), {}
    calm = n.sub(1., n.value('calm'))   # 1 on `calm` = no ripples there; lower them a little between lens and subject, never to nothing
    for size, high, along in BELOW:   # the same ripples as above but half as high: from below every slope counts double
        normal = {'Normal': n('Bump', Strength=calm, Distance=high * b['ripples'], Height=n.noise(rest, (size, size * along, size), Detail=2., Roughness=.5, Distortion=.35), **normal)}
    lp = n('LightPath').node.outputs
    soft = n.top(n.top(lp['Is Shadow Ray'], lp['Is Diffuse Ray']), lp['Is Volume Scatter Ray'])   # sunlight comes straight in: refracted light paths would never be found
    surface = n('MixShader', i0=soft, i1=n('BsdfGlass', IOR=1.333, Roughness=0., Normal=normal['Normal']), i2=n('BsdfTransparent', Color=(.93, .95, .95, 1)))
    n.links.new(surface, out.inputs['Surface'])
    top = max(b['absorb'])
    swallow = n('VolumeAbsorption', Color=(*[1 - q / top for q in b['absorb']], 1), Density=top)   # so that light left after d metres is exp(-absorb * d) for each colour
    glow = n('VolumeScatter', Color=(*b['haze_colour'], 1), Density=b['haze'], Anisotropy=b['haze_forward'])
    n.links.new(n('AddShader', i0=swallow, i1=glow), out.inputs['Volume'])
    return m


# ---------------------------------------------------------------- foam, drops, bubbles, white water

def points(name, places, radii, material, collection=None):
    """A point cloud. Use it for every drop and bubble: hundreds of thousands cost next to nothing."""
    import numpy as np
    pc = bpy.data.pointclouds.new(name)
    pc.resize(len(places))
    (pc.attributes.get('position') or pc.attributes.new('position', 'FLOAT_VECTOR', 'POINT')).data.foreach_set('vector', np.asarray(places, np.float32).ravel())
    (pc.attributes.get('radius') or pc.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.asarray(radii, np.float32).ravel())
    pc.materials.append(material)
    ob = bpy.data.objects.new(name, pc)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def bubble_material(name='Bubbles', white=1.):
    """Far below a pixel in size, so never glass: soft white that lets four fifths of the light through."""
    m, n, out = new_material(name)
    n.links.new(n('MixShader', i0=.8, i1=n('BsdfDiffuse', Color=(.92 * white, .96 * white, .97 * white, 1)), i2=n('BsdfTranslucent', Color=(.96 * white, .985 * white, .985 * white, 1))), out.inputs['Surface'])
    return m


def drop_material(name='Drops'):
    """Drops thrown through the air. Seen from metres away they are white specks; only within reach of the lens are they clear."""
    m, n, out = new_material(name)
    n.links.new(n('MixShader', i0=.55, i1=n('BsdfDiffuse', Color=(.95, .975, .98, 1)), i2=n('BsdfTranslucent', Color=(.95, .98, .985, 1))), out.inputs['Surface'])
    return m


def white_water_material(look, strength=1., name='White water', forward=None):
    """For a volume with a `density` grid (scatter for each metre). White water swallows almost nothing: brightness comes from many bounces, so give it 14 or more above water and about 36 below."""
    b = look['below']
    m, n, out = new_material(name)
    n.links.new(n('VolumeScatter', Color=(*b['white_colour'], 1), Density=n.mul(n.value('density'), strength), Anisotropy=b['white_forward'] if forward is None else forward), out.inputs['Volume'])
    return m


def sand_material(look, name='Sand'):
    m, n, out = new_material(name)
    p = n('NewGeometry', _out='Position')
    a, b = n('TexNoise', Vector=p, Scale=2.2, Detail=8., Roughness=.6), n('TexNoise', Vector=p, Scale=13., Detail=6., Roughness=.65)
    col = n.mix(n.mul(n.ramp(a, .42, .68), n.ramp(b, .40, .66)), *look['below']['sand'])
    n.links.new(n('BsdfDiffuse', Color=col, Normal=n('Bump', Strength=1., Distance=.05, Height=b)), out.inputs['Surface'])
    return m


# ---------------------------------------------------------------- light and render

def clouds(n, colour, k):
    """Thin fair-weather clouds painted into the sky: low heaps near the horizon and long high streaks. They matter most as what the water mirrors."""
    x, y, z = n('SeparateXYZ', Vector=n('TexCoord', _out='Generated')).node.outputs
    c, s = math.cos(math.radians(k['turn'])), math.sin(math.radians(k['turn']))
    X, Y = n.add(n.mul(x, c), n.mul(y, s)), n.sub(n.mul(y, c), n.mul(x, s))
    far = n.add(n.top(z, 0.), .055)
    plane = lambda sx, sy, off: n('CombineXYZ', X=n.mul(n.math('DIVIDE', X, far), sx), Y=n.mul(n.math('DIVIDE', Y, far), sy), Z=off)
    P = plane(.34, .34, 3.)
    th = .60 - .16 * k['cover']
    body = dict(Scale=1., Detail=9., Roughness=.58, Distortion=.15)
    heap = n.ramp(n.add(n.mul(n('TexNoise', Vector=P, **body), .75), n.mul(n('TexNoise', Vector=plane(.09, .09, 8.), Scale=1., Detail=2.), .25)), th, th + .11)
    heap = n.mul(heap, n.mul(n.ramp(z, .012, .05), n.ramp(z, .12, .55, 1., 0.)))
    w = n('VectorMath', _operation='MULTIPLY_ADD', i0=n('TexNoise', _out='Color', Vector=plane(.5, .5, 1.), Scale=.8, Detail=2.), i1=(.9, .9, 0.), i2=plane(.16, 1.05, 5.))
    veil = n.mul(n.ramp(n('TexNoise', Vector=w, Scale=1., Detail=8., Roughness=.62), .46, .78), n.ramp(n('TexNoise', Vector=plane(.12, .2, 2.), Scale=1., Detail=2.), .42, .62))
    veil = n.mul(veil, n.mul(n.ramp(z, .03, .2), k['veil']))
    shade = n.ramp(n('TexNoise', Vector=n('VectorMath', _operation='ADD', i0=P, i1=(.05, -.07, 0.)), **body), th - .02, th + .22, 1., .62)
    white = k['white']
    lit = n('CombineXYZ', X=n.mul(shade, white * .96), Y=n.mul(shade, white * .99), Z=n.mul(shade, white * 1.04))
    return n.mix(veil, n.mix(n.mul(heap, .86), colour, lit), (white * .93, white * .97, white * 1.02))


def sky(scene, look):
    """A physical sky with thin clouds. The camera sees it at another strength than the water does, so the sky keeps its blue while the water stays bright."""
    q = look['light']
    w = bpy.data.worlds.new('Sky over the sea')
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    out = n.nodes.new('ShaderNodeOutputWorld')
    tex = n('TexSky').node
    tex.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in tex.bl_rna.properties['sky_type'].enum_items else 'NISHITA'
    tex.sun_disc = False   # the sun is a lamp of its own
    tex.sun_elevation = math.radians(q['elevation'])
    tex.sun_rotation = math.radians(q['azimuth'])
    seen = n('LightPath', _out='Is Camera Ray')
    colour = n('HueSaturation', Color=tex.outputs[0], Saturation=n('MapRange', Value=seen, To_Min=1., To_Max=q['sky_saturation']))
    if q.get('clouds'):
        colour = clouds(n, colour, q['clouds'])
    n.links.new(n('Background', Color=colour, Strength=n('MapRange', Value=seen, To_Min=q['sky'], To_Max=q['sky_seen'])), out.inputs['Surface'])
    return w


def add_sun(scene, look, view='above'):
    q = look['light']
    lamp = bpy.data.lights.new('Sun', 'SUN')
    lamp.energy, lamp.color = q['sun_strength'], q['sun_colour']
    lamp.angle = math.radians(q['sun_angle'] if view == 'above' else q['sun_angle_below'])
    ob = bpy.data.objects.new('Sun', lamp)
    scene.collection.objects.link(ob)
    ob.rotation_euler = sun_direction(q['azimuth'], q['elevation']).to_track_quat('Z', 'Y').to_euler()
    return ob


def render_settings(scene, look, view='above', samples=None, device='CPU', resolution=(1280, 720), film=False, white_water=False):
    """view: 'above' or 'below'. film=True: samples go where the picture needs them, for a clip."""
    r, c, q = scene.render, scene.cycles, look['light']
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = *resolution, 100
    r.use_motion_blur = False
    r.image_settings.file_format = 'PNG'
    c.samples = samples or {'above': 64, 'below': 48}[view]
    if film:
        c.samples = samples or {'above': 32, 'below': 36}[view]
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .1 if film and view == 'above' else .02
    c.adaptive_min_samples = 12 if film else 0
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_direct, c.sample_clamp_indirect = 25., 8. if view == 'above' else 6.   # 25 stops blinking sun glints without dulling the sky; at 6 the horizon goes dark
    c.volume_bounces = 36 if view == 'below' and white_water else 14 if white_water else 6
    c.max_bounces = max(24, c.volume_bounces + 10)
    c.transmission_bounces, c.glossy_bounces, c.transparent_max_bounces = (16, 8, 16) if view == 'above' else (12, 6, 16)
    c.use_light_tree = view == 'above'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = q['look']
    scene.view_settings.exposure = q['exposure']
    c.device = 'CPU'
    if device != 'CPU':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                if hasattr(prefs, 'kernel_optimization_level'):
                    prefs.kernel_optimization_level = 'OFF'   # 'FULL' compiles new code for every new scene and gained nothing here
                c.device = 'GPU'
                break
        else:
            raise SystemExit('no graphics device found: use device="CPU"')
