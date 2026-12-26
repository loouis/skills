"""Build a new Cycles optical study in an empty background session."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np
import openvdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roll import surface, air_grid, concentrate, bubbles


def graph(data):
    if data.node_tree is None:
        data.use_nodes = True
    tree = data.node_tree
    tree.nodes.clear()

    def make(kind, inputs=None, **settings):
        node = tree.nodes.new("ShaderNode" + kind)
        for key, value in settings.items():
            setattr(node, key, value)
        for key, value in (inputs or {}).items():
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, node.inputs[key])
            else:
                node.inputs[key].default_value = value
        return node

    return make


def material(label):
    m = bpy.data.materials.new(label)
    return m, graph(m)


def tide(scale=1.):
    m, make = material("Water | critical angle")
    coord = make("Attribute", attribute_name="flow").outputs['Vector']
    lp = make("LightPath").outputs

    normal = make("NewGeometry").outputs['Normal']
    for size, height in [(1.25, .044), (4.5, .017), (14., .0065), (39., .0017)]:
        freq = make("VectorMath", {0: coord, 1: (size, .55 * size, size)},
                    operation="MULTIPLY").outputs[0]
        height_map = make("TexNoise", {"Vector": freq, "Scale": 1., "Detail": 2.,
                                       "Distortion": .35}).outputs['Fac']
        normal = make("Bump", {"Height": height_map, "Normal": normal,
                               "Distance": 1.48 * height * scale}).outputs[0]

    glass = make("BsdfGlass", {"IOR": 1.333, "Roughness": .006, "Normal": normal}).outputs[0]
    # Let the area above the water light scatterers directly. This omits
    # refractive focusing on indirect paths. The camera sees actual glass.
    skirt = make("Attribute", attribute_name="lip").outputs['Fac']
    bright = make("BsdfTranslucent", {"Color": (.84, .98, 1., 1.)}).outputs[0]
    bands = make("VectorMath", {0: coord, 1: (8., 1.7, 2.)},
                 operation='MULTIPLY').outputs[0]
    tufts = make("TexNoise", {"Vector": bands, "Scale": 1., "Detail": 4.,
                              "Distortion": .75}).outputs['Fac']
    tuft_ramp = make("ValToRGB", {0: tufts})
    breakup = tuft_ramp.color_ramp
    breakup.elements[0].position = .45
    breakup.elements[1].position = .61
    strand = make("Math", {0: .70, 1: skirt}, operation="MULTIPLY").outputs[0]
    patch = make("Math", {0: strand, 1: tuft_ramp.outputs[0]},
                 operation="MULTIPLY").outputs[0]
    aerated = make("MixShader", {0: patch, 1: glass, 2: bright}).outputs[0]
    helper = make("Math", {0: lp['Is Shadow Ray'], 1: lp['Is Volume Scatter Ray']},
                  operation='MAXIMUM').outputs[0]
    clear = make("BsdfTransparent").outputs[0]
    interface = make("MixShader", {0: helper, 1: aerated, 2: clear}).outputs[0]
    medium = make("VolumeCoefficients", {"Absorption Coefficients": (.285, .074, .065),
                                         "Scatter Coefficients": (.012, .037, .036),
                                         "Anisotropy": .35}).outputs[0]
    make("OutputMaterial", {"Surface": interface, "Volume": medium})
    return m


def place(data, name):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def skin(t, scale=1.):
    xyz, tags, lip = surface(t)
    nx, ny = xyz.shape[:2]
    ids = np.arange(nx*ny).reshape(nx, ny)
    top = np.stack([ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]], axis=-1)
    faces = top.reshape(-1, 4).tolist()
    boundary = (ids[:, 0], ids[-1, :], ids[::-1, -1], ids[0, ::-1])
    n = nx*ny
    foot = xyz.reshape(n, 3)[[edge[0] for edge in boundary]].copy()
    foot[:, 2] = -5
    for i, edge in enumerate(boundary):
        faces.append(edge[::-1].tolist() + [n+i, n+(i+1)%4])
    faces.append([n+3, n+2, n+1, n])
    mesh = bpy.data.meshes.new("Folded interface")
    mesh.from_pydata(np.vstack([xyz.reshape(-1, 3), foot]).tolist(), [], faces)
    if mesh.validate():
        raise RuntimeError("Invalid folded surface topology")
    for attr, kind, elem, values in [
        ("flow", "FLOAT_VECTOR", "vector", np.vstack([tags.reshape(-1, 3), foot])),
        ("lip", "FLOAT", "value", np.r_[lip.ravel(), [0.]*4]),
    ]:
        a = mesh.attributes.new(attr, kind, 'POINT')
        a.data.foreach_set(elem, values.astype(np.float32).ravel())
    mesh.polygons.foreach_set('use_smooth', np.arange(len(faces)) < len(faces)-5)
    mesh.update()
    mesh.materials.append(tide(scale))
    return place(mesh, 'Closed water')


def write_air(path, field, origin, step):
    """Write a voxel-centred optical extinction grid in scene metres."""
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    if field.ndim != 3 or not np.isfinite(field).all() or field.min() < 0:
        raise ValueError("Expected a finite, nonnegative optical field")
    grid = openvdb.FloatGrid(0.)
    grid.name = 'density'
    grid.gridClass = openvdb.GridClass.FOG_VOLUME
    transform = openvdb.createLinearTransform(float(step))
    transform.postTranslate(tuple(map(float, origin)))
    if not np.allclose(transform.indexToWorld((0.,0.,0.)), origin):
        raise RuntimeError('Grid transform moved voxel zero')
    grid.transform = transform
    grid.copyFromArray(np.ascontiguousarray(field, dtype=np.float32), tolerance=1e-4)
    openvdb.write(str(path), grids=[grid])


def add_air(path):
    v = bpy.data.volumes.new('Cloud')
    v.filepath = str(path)
    m, make = material("Air in water")
    density = make("Attribute", attribute_name="density").outputs['Fac']
    scatter = make("VolumeScatter", {"Density": density, "Anisotropy": .18,
                                     "Color": (.987, .995, 1., 1.)}).outputs[0]
    make("OutputMaterial", {"Volume": scatter})
    v.materials.append(m)
    return place(v, "Breaking roll")


def specks(t, amount):
    xyz, size, ids = bubbles(t, count=amount)
    cloud = bpy.data.pointclouds.new("Pore detail")
    cloud.resize(len(ids))
    cloud.attributes['position'].data.foreach_set('vector', xyz.astype(np.float32).ravel())
    attr = cloud.attributes.get('radius')
    if attr is None:
        attr = cloud.attributes.new('radius', 'FLOAT', 'POINT')
    attr.data.foreach_set('value', size.astype(np.float32))
    cloud.attributes.new("parcel_id", 'INT', 'POINT').data.foreach_set('value', ids.astype(np.int32))
    m, make = material('Bubbles | unresolved highlights')
    skin = make("BsdfDiffuse", {"Color": (.83, .94, 1., 1.)}).outputs[0]
    light = make("BsdfTranslucent", {"Color": (1., 1., 1., 1.)}).outputs[0]
    small = make("MixShader", {0: .78, 1: skin, 2: light}).outputs[0]
    make("OutputMaterial", {"Surface": small})
    cloud.materials.append(m)
    return place(cloud, "Carried specks")


def floor():
    bpy.ops.mesh.primitive_plane_add(size=175, location=(0., 0., -2.73))
    obj = bpy.context.object
    m, make = material("Sand ripples")
    coord = make("TexCoord").outputs['Object']
    ridges = make("TexWave", {"Vector": coord, "Scale": 1.5, "Distortion": 4.,
                              "Detail Scale": 1.5}, bands_direction='Y').outputs['Fac']
    normal = make("Bump", {"Height": ridges, "Distance": .016}).outputs[0]
    sand = make("BsdfDiffuse", {"Color": (.084, .10, .08, 1.), "Normal": normal}).outputs[0]
    make("OutputMaterial", {"Surface": sand})
    obj.data.materials.append(m)


def lighting(scene):
    scene.world = bpy.data.worlds.new('Sky | refracted horizon')
    make = graph(scene.world)
    direction = make("TexCoord").outputs["Generated"]
    z = make("SeparateXYZ", {0: direction}).outputs["Z"]
    ramp = make("ValToRGB", {0: z})
    r = ramp.color_ramp
    r.elements[0].color = (.105, .215, .43, 1.)
    r.elements[1].color = (.07, .35, .65, 1.)
    r.elements.new(.14).color = (9., 8., 7., 1.)
    r.elements.new(.21).color = (.17, .58, .9, 1.)
    sky = make("Background", {"Color": ramp.outputs[0], "Strength": 1.2}).outputs[0]
    make("OutputWorld", {"Surface": sky})
    sun = bpy.data.lights.new('Noon', 'SUN')
    sun.energy = 6.2
    sun.angle = .12
    lamp = place(sun, "Noon")
    lamp.rotation_euler = Vector((.42, -.19, -.95)).to_track_quat('-Z', 'Y').to_euler()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--time", type=float, default=0.)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--step", type=float, default=.022)
    parser.add_argument("--air", type=float, default=34.)
    parser.add_argument("--ripples", type=float, default=1.)
    parser.add_argument("--bubbles", type=int, default=465000)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--comparison", action="store_true",
                        help="Save the clear surface, the roll and a later sample as siblings")
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or bpy.data.filepath:
        parser.error("Use a fresh background process with --factory-startup")
    if not -.5 <= args.time <= .5 or not .012 <= args.step <= .08:
        parser.error("Use time -0.5 to 0.5 s and voxel size .012 to .08 m")
    if not 0 <= args.bubbles <= 1000000:
        parser.error("Use 0–1000000 bubble candidates")
    if not 0 <= args.air <= 200 or not 0 <= args.ripples <= 2:
        parser.error("Use 0–200 for air and 0–2 for ripple height")
    if not 160 <= args.width <= 4096 or args.width % 16 or not 1 <= args.samples <= 512:
        parser.error("Width must be 160–4096 in multiples of 16. Use 1–512 samples")
    if args.comparison and (args.time > .32 or args.air == 0):
        parser.error("Use a positive air level and an initial time at most .32 for a comparison")
    if args.output.is_symlink():
        parser.error("Choose a fresh output directory")
    dest = args.output.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    if args.comparison:
        for name, air, tick in [("clear", 0., args.time), ("roll", args.air, args.time),
                                ("later", args.air, args.time + .18)]:
            job = argparse.Namespace(**{**vars(args), "air": air, "time": tick})
            folder = dest/name
            folder.mkdir()
            build(job, folder)
    else:
        build(args, dest)


def build(args, dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = args.width, args.width*9//16, 100
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 96
    for key in dir(r):
        if key.startswith("use_stamp"):
            setattr(r, key, False)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = args.samples
    cy.max_bounces = 13
    cy.transmission_bounces = 8
    cy.volume_bounces = 8
    cy.volume_step_rate = .68
    cy.use_denoising = True
    cy.use_adaptive_sampling = False
    cy.sample_clamp_indirect = 10
    camera = place(bpy.data.cameras.new("Port"), "Submerged")
    camera.location = (-.18, -2.58, -1.43)
    camera.rotation_euler = Vector((-.06, 1., .28)).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 19.5
    scene.camera = camera
    lighting(scene)
    floor()
    skin(args.time, args.ripples)
    stats = dict(t=args.time, air=args.air, step=args.step, ripples=args.ripples,
                 bubble_candidates=args.bubbles if args.air else 0, width=args.width,
                 samples=args.samples, blender=bpy.app.version_string)
    if args.air:
        density, origin = air_grid(args.time, args.step)
        rho = concentrate(density, .7)
        stats.update(air_before=float(np.sum(density, dtype=float)*args.step**3),
                     air_after=float(np.sum(rho, dtype=float)*args.step**3))
        path = dest/'air.vdb'
        write_air(path, rho*args.air, origin, args.step)
        add_air(path)
        if args.bubbles:
            specks(args.time, args.bubbles)
    (dest/'study.json').write_text(json.dumps(stats, indent=2) + "\n", encoding='utf-8')
    r.filepath = str(dest/'view.jpg')
    if args.save or args.build_only:
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/'study.blend'), relative_remap=True)
    if not args.build_only:
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
