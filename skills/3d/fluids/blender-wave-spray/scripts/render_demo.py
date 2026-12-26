"""Build an isolated surf spray study in a new, empty output directory."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import spray_example as example
import blender_spray as spray


def mesh(name, xyz):
    ny, nx, _ = xyz.shape
    base = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx)[:-1, :-1].ravel()
    corners = base[:, None] + np.array([0, nx, nx+1, 1], np.int32)
    data = bpy.data.meshes.new(name)
    data.vertices.add(ny * nx)
    data.vertices.foreach_set('co', xyz.astype(np.float32).ravel())
    data.loops.add(corners.size)
    data.loops.foreach_set('vertex_index', corners.ravel())
    data.polygons.add(base.size)
    data.polygons.foreach_set('loop_start', 4*np.arange(base.size, dtype=np.int32))
    data.polygons.foreach_set('use_smooth', np.ones(base.size, dtype=bool))
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def water(t):
    xyz, address, light, lace = example.wave(t)
    ob = mesh("Curl study", xyz)
    for name, typ, prop, a in [('Flow', 'FLOAT_VECTOR', 'vector', address),
                                ('Glow', 'FLOAT', 'value', light),
                                ('Froth', 'FLOAT', 'value', lace)]:
        attr = ob.data.attributes.new(name, typ, 'POINT')
        attr.data.foreach_set(prop, a.astype(np.float32).ravel())
    m, nt, out = spray._new("Sea")
    def op(kind, inputs, socket=0, **properties):
        node = nt.nodes.new('ShaderNode' + kind)
        for k, v in properties.items():
            setattr(node, k, v)
        for k, v in inputs.items():
            if isinstance(v, bpy.types.NodeSocket):
                nt.links.new(v, node.inputs[k])
            else:
                node.inputs[k].default_value = v
        return node.outputs[socket]
    def attr(k):
        return op('Attribute', {}, 'Fac', attribute_name=k)
    def fn(operation, *args):
        return op('Math', dict(enumerate(args)), operation=operation)
    def mix(a, b, f):
        return op('MixRGB', {0:f, 1:a, 2:b})
    def ramp(input, low, high):
        return op('MapRange', {'Value':input, 'From Min':low, 'From Max':high},
                  clamp=True)
    def noise(vec, scale):
        return op('TexNoise', {'Vector':vec, 'Scale':scale, 'Detail':5., 'Roughness':.58})
    p = op('Attribute', {}, 'Vector', attribute_name='Flow')
    q = op('VectorMath', {0:p, 1:(.56, 2.6, .7)}, operation='MULTIPLY')
    bend = noise(p, 2.7)
    rough = noise(q, 5.)
    fine = noise(p, 49.)
    a = op('Bump', {'Strength':.52, 'Distance':.056, 'Height':rough})
    b = op('Bump', {'Strength':.48, 'Distance':.012, 'Height':fine, 'Normal':a})
    foam = fn('ADD', attr('Froth'),
              fn('MULTIPLY_ADD', fn('ADD', bend, rough), 1.12, -1.11))
    foam = fn('ADD', foam, fn('MULTIPLY_ADD', fine, .61, -.305))
    foam = ramp(foam, .27, .75)
    light = fn('ADD', attr('Glow'), fn('MULTIPLY_ADD', bend, .57, -.29))
    color = mix((.002,.046,.072,1), (.008,.31,.35,1), light)
    color = mix(color, (.063,.54,.54,1), ramp(light, .69, 1.4))
    body = op('BsdfPrincipled', {'Base Color':color, 'Normal':b,
                 'Roughness':.185, 'IOR':1.333, 'Emission Color':color,
                 'Emission Strength':.36})
    froth = op('BsdfPrincipled', {'Base Color':(.82,.93,.96,1),
               'Roughness':.62, 'Normal':b, 'Subsurface Weight':.05})
    nt.links.new(op('MixShader', {0:foam, 1:body, 2:froth}), out.inputs['Surface'])
    spray.arrange(nt, out)
    ob.data.materials.append(m)


def camera_and_light(scene, name='impact'):
    lens = bpy.data.cameras.new('View')
    cam = bpy.data.objects.new('View', lens)
    scene.collection.objects.link(cam)
    origin, target, lens.lens = {
        'crest': ((4.8, 5.2, 1.32), (.18, .56, 1.93), 79.),
        'impact': ((1.45, 5.35, .93), (.89, -.23, .74), 51.),
        'spit': ((2.04, 8.3, .71), (.44, 1.19, 1.12), 44.),
    }[name]
    cam.location = origin
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    lens.sensor_fit = 'HORIZONTAL'
    scene.camera = cam
    sun = bpy.data.lights.new('Rim', 'SUN')
    sun.energy, sun.angle = 7., .065
    ob = bpy.data.objects.new('Rim', sun)
    scene.collection.objects.link(ob)
    ob.rotation_euler = Vector((.35, .65, -.78)).to_track_quat('-Z','Y').to_euler()
    key = bpy.data.lights.new('Soft sun', 'SUN')
    key.energy, key.angle = 2.0, .46
    front = bpy.data.objects.new('Soft sun', key)
    scene.collection.objects.link(front)
    front.rotation_euler = Vector((-.69, -.85, -.49)).to_track_quat('-Z','Y').to_euler()
    # Light just the mist from the open end of the barrel.
    fill = bpy.data.lights.new('Mouth light', 'SUN')
    fill.energy, fill.angle = 10., .20
    lamp = bpy.data.objects.new('Mouth light', fill)
    lamp.visible_diffuse = lamp.visible_glossy = lamp.visible_transmission = False
    scene.collection.objects.link(lamp)
    lamp.rotation_euler = Vector((-.18, -1., -.085)).to_track_quat('-Z','Y').to_euler()
    world = scene.world = bpy.data.worlds.new('Sky')
    if not world.node_tree:
        world.use_nodes = True
    nt = world.node_tree
    coords = nt.nodes.new('ShaderNodeTexCoord')
    axis = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(coords.outputs['Generated'], axis.inputs[0])
    gradient = nt.nodes.new('ShaderNodeValToRGB')
    ramp = gradient.color_ramp
    ramp.elements[0].color = (.17, .50, 1.0, 1.)
    ramp.elements[1].position = .30
    ramp.elements[1].color = (.075, .26, .56, 1.)
    nt.links.new(axis.outputs['Z'], gradient.inputs[0])
    nt.links.new(gradient.outputs[0], nt.nodes['Background'].inputs[0])
    spray.arrange(nt, nt.nodes['World Output'])
    bpy.context.view_layer.update()
    return cam


def draw(name, stem, t, out, width, samples, save, layers, observations):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.volume_bounces = 4
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = width, width*9//16
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.render.use_stamp = False
    for k in dir(scene.render):
        if k.startswith('use_stamp_') and k != 'use_stamp_note':
            setattr(scene.render, k, False)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.65
    camera = camera_and_light(scene, name)
    water(t)
    packets, mist, lower, h = example.clouds(t,observations)
    print("Spray study", name, t, {k: len(p.ids) for k, p in packets.items()},
          "Peak density", mist.max(), flush=True)
    white = spray.point_material()
    for k, frame in packets.items():
        if layers in ('wave', 'mist'):
            continue
        spray.points(k.title(), frame, width=width, camera=camera, material=white,
                     scale=dict(crest=1.21, impact=1.46, spit=1.20)[k])
    if layers in ('all', 'mist'):
        spray.fog('Veil', mist, lower, h, out/(stem + '.vdb'))
    scene.render.filepath = str(out / (stem + '.jpg'))
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / (stem + '.blend')), relative_remap=True)
    bpy.ops.render.render(write_still=True)


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh background instance with --factory-startup")
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--view', choices=['all', *example.TIMES], default='all')
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--samples', type=int, default=32)
    p.add_argument('--save', action='store_true')
    p.add_argument('--layers', choices=['all','wave','points','mist'], default='all')
    p.add_argument('--frames', type=int, default=1, help='Samples centred on each study time')
    p.add_argument('--rate', type=float, default=72., help='Samples per physical second')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.width < 160 or args.width % 16 or args.samples < 1:
        p.error("Width should be a multiple of 16, at least 160. Samples must be positive.")
    if args.frames < 1 or not np.isfinite(args.rate) or args.rate <= 0:
        p.error("Use a positive frame count and sampling rate")
    if (args.frames - 1) * .5 / args.rate > .25:
        p.error("Keep samples inside the fixture, within 0.25 seconds of each view")
    out = args.out.expanduser().resolve()
    if Path(__file__).resolve().parents[1] in out.parents:
        p.error("Choose an output outside this skill")
    out.mkdir(parents=True, exist_ok=False)
    for name, t in example.TIMES.items():
        if args.view in ('all', name):
            times = t + (np.arange(args.frames) - (args.frames-1)*.5) / args.rate
            for i,stamp in enumerate(times):
                stem = name if args.frames == 1 else f"{name}-{i:04d}"
                draw(name, stem, stamp, out, args.width, args.samples, args.save, args.layers, times)


if __name__ == '__main__':
    main()
