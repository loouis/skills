"""Build an original editable rosette and render its guides and skin in Blender."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    surface = mat.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*color, 1)
    surface.inputs["Roughness"].default_value = roughness
    return mat, surface


def build_guides():
    rng = random.Random(38)
    guides = bpy.data.curves.new("Branch centre lines", "CURVE")
    guides.dimensions = "3D"
    guides.bevel_depth = 1
    guides.bevel_resolution = 3
    guides.resolution_u = 9
    guides.use_fill_caps = True
    ends = []

    def strand(points, radii):
        spline = guides.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        for point, position, radius in zip(spline.bezier_points, points, radii):
            point.co = position
            point.handle_left_type = point.handle_right_type = "AUTO"
            point.radius = radius
        return Vector(points[-1])

    hub = Vector((0, 0, -.2))
    strand([(0, 0, -1.03), (.03, -.08, -.76), hub], [.24, .32, .34])
    for index in range(11):
        angle = math.tau * index / 11 + rng.uniform(-.085, .085)
        radial = Vector((math.cos(angle), math.sin(angle), 0))
        tangent = Vector((-radial.y, radial.x, 0))
        rise = Vector((0, 0, 1))
        length = rng.uniform(1.10, 1.57)
        height = rng.uniform(.02, .38) + .23 * math.sin(angle)
        shoulder = radial * length + rise * height + .20 * tangent
        strand([hub, hub + radial * .35 + rise * .07,
                radial * (.69 * length) + tangent * .04 + rise * (height - .18), shoulder],
               [.23, .205, .153, .109])
        for side in (-1, 1):
            reach = rng.uniform(.50, .77)
            axis = (radial * .62 + tangent * (.65 * side) + rise * rng.uniform(.45, .91)).normalized()
            fork = shoulder + axis * reach
            strand([shoulder - radial * .085, shoulder + axis * .22, fork], [.105, .099, .067])
            for finger in (-1, 0, 1):
                direction = (axis + tangent * finger * .65 + rise * rng.uniform(-.10, .55)).normalized()
                span = rng.uniform(.22, .43) * (1.13 if finger == 0 else 1)
                end = fork + direction * span
                strand([fork - axis * .045, fork + direction * (.46 * span), end - direction * .055,
                        end, end + direction * .037],
                       [.062, .048, .040, .052, .012])
                ends.append(end)
            if (index + side) % 3:
                spur = shoulder + axis * (.40 * reach)
                twist = (radial * .46 - tangent * (.68 * side) + rise * .93).normalized()
                knuckle = spur + twist * (.36 + rng.random() * .14)
                strand([spur, spur + twist * .16, knuckle], [.080, .062, .050])
                for digit in (-1, 1):
                    tip_axis = (twist + tangent * digit * .56).normalized()
                    tip = knuckle + tip_axis * rng.uniform(.17, .29)
                    strand([knuckle, knuckle + tip_axis * .09, tip], [.043, .029, .040])
                    ends.append(tip)
    obj = bpy.data.objects.new("Editable branch guides", guides)
    bpy.context.collection.objects.link(obj)
    return obj, ends


def fuse(guides):
    from mathutils.geometry import interpolate_bezier
    volume = bpy.data.metaballs.new("Smooth union of branch paths")
    volume.resolution = volume.render_resolution = .017
    volume.threshold = .67
    body = bpy.data.objects.new("Fused branching skin", volume)
    bpy.context.collection.objects.link(body)
    bpy.context.view_layer.update()
    for spline in guides.data.splines:
        chain = list(spline.bezier_points)
        carry = 0
        for first, last in zip(chain, chain[1:]):
            steps = max(3, math.ceil((last.co - first.co).length / .009))
            path = interpolate_bezier(first.co, first.handle_right, last.handle_left, last.co, steps + 1)
            for index in range(steps):
                t = index / steps
                radius = first.radius * (1 - t) + last.radius * t
                if carry <= 0:
                    element = volume.elements.new()
                    element.co = path[index]
                    element.radius = 1.32 * radius
                    carry += .56 * radius
                carry -= (path[index + 1] - path[index]).length
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    bpy.ops.object.convert(target="MESH")
    body = bpy.context.view_layer.objects.active
    for face in body.data.polygons:
        face.use_smooth = True
    return body


def color_skin(body, ends):
    from mathutils.kdtree import KDTree
    tree = KDTree(len(ends))
    for index, end in enumerate(ends):
        tree.insert(end, index)
    tree.balance()
    pigment = body.data.color_attributes.new("Tissue pigment", "FLOAT_COLOR", "POINT")
    root = Vector((.020, .070, .068))
    green = Vector((.070, .38, .28))
    amber = Vector((.94, .49, .13))
    for vertex, color in zip(body.data.vertices, pigment.data):
        x, y, z = vertex.co
        radius = math.hypot(x, y)
        tissue = root.lerp(green, min(1, max(0, radius / 1.65)))
        _, _, distance = tree.find(vertex.co)
        crest = math.exp(-((distance / .21) ** 2)) * (.88 + .09 * math.sin(11 * x + 7 * z))
        color.color = (*tissue.lerp(amber, crest), 1)
    mat, bs = material("Jade tissue and honey tips", (.06, .35, .28), .49)
    bs.inputs["Subsurface Weight"].default_value = .22
    bs.inputs["Subsurface Radius"].default_value = (1., .55, .25)
    bs.inputs["Subsurface Scale"].default_value = .065
    attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = pigment.name
    mat.node_tree.links.new(attr.outputs["Color"], bs.inputs["Base Color"])
    body.data.materials.clear()
    body.data.materials.append(mat)


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, position, power, size, tint):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy, lamp.shape, lamp.size, lamp.color = power, "DISK", size, tint
    obj = bpy.data.objects.new(name, lamp)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    aim(obj, (0, 0, 0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1:
        raise SystemExit("Pass a new output directory after --")
    out = Path(args[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any((out / name).exists() for name in ("study.blend", "surface.png", "guides.png")):
        raise SystemExit("The output directory already contains a study")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    guides, ends = build_guides()
    body = fuse(guides)
    color_skin(body, ends)
    guides.hide_render = guides.hide_viewport = True
    wires = guides.copy()
    wires.data = guides.data.copy()
    bpy.context.collection.objects.link(wires)
    wires.name = "Centre line display"
    wires.data.bevel_depth = .012
    wires.data.materials.append(material("Copper guides", (.64, .32, .11), .44)[0])
    for spline in wires.data.splines:
        for point in spline.bezier_points:
            point.radius = 1
    world = bpy.data.worlds.new("Deep teal studio")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.035, .067, .073, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .36
    light("Broad upper key", (-3.2, -3.8, 5.9), 450, 4.1, (1, .88, .73))
    light("Grazing rim", (2.1, 3.6, 3.2), 360, 2.8, (.61, .81, 1))
    light("Low fill", (3.3, -4.2, .9), 80, 3.6, (.82, .94, 1))
    bpy.ops.object.camera_add(location=(2.1, -7.6, 6.7))
    scene.camera = bpy.context.object
    aim(scene.camera, (0, 0, .45))
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 6.5
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = 960, 720
    scene.render.resolution_percentage = 100
    scene.render.use_stamp = False
    scene.render.use_stamp_filename = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = "//surface.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "study.blend"))
    for name, show_guides in (("surface", False), ("guides", True)):
        body.hide_render = show_guides
        wires.hide_render = not show_guides
        scene.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
