"""Run in background Blender. Creates a fresh scene and writes a new directory."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from dataclasses import asdict

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pour import Pour, Settings, skin  # noqa: E402
from caps import decorate, film_material  # noqa: E402


def dielectric(name, index, rough):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    node = tree.nodes.new("ShaderNodeBsdfGlass")
    node.inputs["IOR"].default_value = index
    node.inputs["Roughness"].default_value = rough
    tree.links.new(node.outputs[0], tree.nodes.get("Material Output").inputs[0])
    return mat, node


def template():
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    bm.verts.index_update()
    verts = np.array([v.co[:] for v in bm.verts])
    faces = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    return verts, faces


class Interfaces:
    """Add only named optical interfaces to a supplied collection. Units m."""

    def __init__(self, collection, model, parent=None):
        self.model = model
        self.objects = {}
        self.v, self.f = template()
        mats = {
            "dry": dielectric("Glass to air", 1.5, 0.008)[0],
            "wet": dielectric("Glass to water", 1.5 / 1.333, 0.005)[0],
            "gas": dielectric("Liquid around air", 1.333, 0.018)[0],
            "roof": film_material(),
            "drops": dielectric("Drop to air", 1.333, 0.005)[0],
        }
        mats["pool"], self.shader = dielectric("Free surface", 1.333, 0.012)
        self.mats = mats
        for label in mats:
            mesh = bpy.data.meshes.new(label)
            obj = bpy.data.objects.new("Pour | " + label, mesh)
            collection.objects.link(obj)
            obj.parent = parent
            self.objects[label] = obj

    def put(self, label, parts, material=None):
        obj = self.objects[label]
        obj.hide_render = not parts
        if not parts:
            return
        v, f = [], []
        offset = 0
        for points, faces in parts:
            v.append(points)
            f.append(faces + offset)
            offset += len(points)
        vertices = (np.concatenate(v) * 0.001).astype("f4")
        tris = np.concatenate(f).astype("i4")
        assert np.all(np.isfinite(vertices))
        mesh = obj.data
        mesh.clear_geometry()
        mesh.vertices.add(len(vertices))
        mesh.vertices.foreach_set("co", vertices.ravel())
        mesh.loops.add(tris.size)
        mesh.loops.foreach_set("vertex_index", tris.ravel())
        mesh.polygons.add(len(tris))
        mesh.polygons.foreach_set("loop_start", np.arange(0, tris.size, 3, dtype="i4"))
        mesh.polygons.foreach_set("use_smooth", np.ones(len(tris), bool))
        mesh.materials.clear()
        mesh.materials.append(self.mats[material or label])
        mesh.update(calc_edges=True)

    def update(self, t):
        p = self.model
        dry, wet, men = p.glass(t)
        self.put("dry", [skin(dry, bottom=True)])
        self.put("wet", [skin(wet, top=True)], "dry" if p.level(t) == 0 else "wet")
        surface = p.surface(t, wet[0], men)
        pool, roofs, carriers, drops = decorate(p, t, surface, self.v)
        self.put("pool", [pool] if pool is not None else [])
        self.put("roof", roofs)
        ids, xyz, size = p.air(t)
        bodies = xyz[:, None, :] + size[:, None, :] * self.v
        # Inward normals on the air cavity, same index as water.
        self.put("gas", [(a, self.f[:, ::-1]) for a in [*bodies, *carriers]])
        self.put("drops", [(a, self.f) for a in drops])
        self.shader.inputs["Roughness"].default_value = 0.003 + 0.014 * p.energy(t)
        return dict(
            t=t,
            depth_mm=float(p.level(t)),
            gas=len(ids) + len(carriers),
            films=len(roofs),
            drops=len(drops),
        )


def panel(scene, name, center, size, rot, color, glow=True):
    # A feathered elliptical field on a rectangular card.
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(
        [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]
    )
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = center
    obj.scale = (*size, 1)
    obj.rotation_euler = rot
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    nodes, link = tree.nodes, tree.links.new
    if glow:
        co = nodes.new("ShaderNodeTexCoord")
        dist = nodes.new("ShaderNodeVectorMath")
        dist.operation = "LENGTH"
        link(co.outputs["Object"], dist.inputs[0])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].color = (*color, 1)
        ramp.color_ramp.elements[1].color = (0.008, 0.012, 0.016, 1)
        link(dist.outputs["Value"], ramp.inputs[0])
        emitter = nodes.new("ShaderNodeEmission")
        link(ramp.outputs[0], emitter.inputs[0])
        link(emitter.outputs[0], nodes.get("Material Output").inputs[0])
        obj.visible_camera = name == "Backdrop"
    else:
        shader = nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = 0.32
    mesh.materials.append(mat)
    return obj


def studio(p, view, width):
    scene = bpy.data.scenes.new("Pour study")
    scene.render.engine = "CYCLES"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.023, 0.031, 0.040)
    H, R = 0.001 * p.cfg.rim, 0.001 * p.cfg.radius
    pi = math.pi
    backdrop = panel(
        scene,
        "Backdrop",
        (0.32, 0.055, 0.071),
        (0.087, 0.135),
        (0, pi / 2, 0),
        (0.29, 0.46, 0.52),
    )
    if view == "path" or H > 0.12 or R > 0.045:
        # Extend the dark edges without stretching the central light field.
        for v in backdrop.data.vertices:
            if v.co.x < 0:
                v.co.x *= 5
            v.co.y *= 2
        backdrop.data.update()
    panel(
        scene,
        "Counter",
        (0, 0, -0.00401),
        (0.34, 0.48),
        (0, 0, 0),
        (0.027, 0.042, 0.05),
        False,
    )
    for y, c in ((-0.12, (4.0, 4.6, 5.0)), (0.14, (6.0, 5.6, 4.8))):
        panel(scene, "Silk", (0.035, y, 0.09), (0.027, 0.36), (pi / 2, 0, 0.20), c)
    panel(
        scene,
        "Edge",
        (-0.115, 0.085, 0.11),
        (0.25, 0.032),
        (0, pi / 2, -0.37),
        (5.0, 5.5, 6.0),
    )
    panel(
        scene, "Ceiling", (0.08, 0, 0.42), (0.19, 0.08), (0, 0, 0.19), (4.0, 4.0, 4.0)
    )
    panel(
        scene,
        "Rear glint",
        (0.16, -0.048, 0.165),
        (0.034, 0.19),
        (0, pi / 2, 0.09),
        (0.5, 0.65, 0.72) if view == "path" else (8.0, 9.0, 10.0),
    )
    panel(
        scene,
        "Low glint",
        (-0.11, -0.015, -0.007),
        (0.010, 0.10),
        (0, pi / 2, 0),
        (2.0, 2.0, 2.0),
    )
    panel(
        scene,
        "Back strip",
        (0.115, 0.083, 0.04),
        (0.074, 0.015),
        (0, pi / 2, 0.16),
        (6.0, 7.0, 8.0),
    )
    lens = bpy.data.cameras.new("Side")
    obj = bpy.data.objects.new("Side", lens)
    scene.collection.objects.link(obj)
    scene.camera = obj
    lens.type = "ORTHO"
    lens.clip_start = 0.00005
    if view == "surface":
        # Optical section just inside the front wall. Avoid looking through
        # the rolled lip. This deliberately bypasses the near glass.
        obj.location = (-0.87 * R, 0, 0.001 * p.H)
        lens.ortho_scale = 1.06 * R
        rise = 0.0
        height = 2 * round(width * 0.195)
    else:
        span = 0.001 * p.Z if view == "path" else H
        obj.location = (-1, 0, span * 0.5 + 0.056)
        rise = 0.055
        height = 2 * round(width * 0.5 * max(1.0, span / (2.48 * R)))
        lens.ortho_scale = max(span * 1.25, 2.60 * R * height / width)
        lens.dof.use_dof = True
        lens.dof.focus_distance = 1.0
        lens.dof.aperture_fstop = 155
    obj.rotation_euler = Vector((1, 0, -rise)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "16"
    scene.render.use_persistent_data = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.cycles.max_bounces = 16
    scene.cycles.transmission_bounces = 14
    scene.cycles.glossy_bounces = 8
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = True
    return scene


def main(args):
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", type=Path, required=True, help="new output directory")
    cli.add_argument("--config", type=Path, help="JSON with Settings overrides")
    cli.add_argument("--view", choices=["glass", "path", "surface"], default="glass")
    group = cli.add_mutually_exclusive_group()
    group.add_argument(
        "--times", type=float, nargs="+", help="absolute time in seconds"
    )
    group.add_argument(
        "--movie",
        action="store_true",
        help="render every exposure (surface starts at last arrival)",
    )
    cli.add_argument("--fps", type=int, default=24)
    cli.add_argument("--width", type=int, default=640)
    cli.add_argument("--samples", type=int, default=64)
    cli.add_argument(
        "--device",
        choices=["CPU", "METAL", "CUDA", "OPTIX", "HIP", "ONEAPI"],
        default="CPU",
    )
    opt = cli.parse_args(args)
    if not bpy.app.background:
        cli.error("use a fresh background Blender process")
    if opt.width % 2 or opt.width < 64 or opt.samples < 1 or not 1 <= opt.fps <= 240:
        cli.error("provide an even width >=64, positive samples and fps from 1 to 240")
    out = opt.out.resolve()
    if out.exists() or HERE.parent in out.parents:
        cli.error("choose a new directory outside the skill")
    p = Pour(Settings(**(json.loads(opt.config.read_text()) if opt.config else {})))
    if opt.movie:
        first = p.last if opt.view == "surface" else 0.0
        times = first + np.arange(math.ceil((p.end - first) * opt.fps) + 1) / opt.fps
    elif opt.times:
        times = opt.times
    elif opt.view == "surface":
        times = p.last + np.array([0.29, 0.55, 0.929, 1.2, 1.783, 2.5])
    else:
        times = [
            0,
            p.arrive[0] + 0.15,
            (p.start + p.stop) / 2,
            p.stop,
            p.last + 0.5,
            p.end,
        ]
    if not np.all(np.isfinite(times)) or np.min(times) < 0:
        cli.error("invalid exposure time")
    scene = studio(p, opt.view, opt.width)
    scene.cycles.samples = opt.samples
    if opt.device != "CPU":
        pref = bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type = opt.device
        if opt.device == "METAL" and hasattr(pref, "kernel_optimization_level"):
            pref.kernel_optimization_level = "OFF"
        pref.refresh_devices()
        for d in pref.devices:
            d.use = d.type == opt.device
        if not any(d.use for d in pref.devices):
            raise RuntimeError("Requested device unavailable")
        scene.cycles.device = "GPU"
    model = Interfaces(scene.collection, p)
    out.mkdir(parents=True, exist_ok=False)

    def sha(file):
        return hashlib.sha256(file.read_bytes()).hexdigest()

    manifest = dict(
        blender=bpy.app.version_string,
        device=opt.device,
        view=opt.view,
        settings=asdict(p.cfg),
        fps=opt.fps if opt.movie else None,
        width=opt.width,
        height=scene.render.resolution_y,
        samples=opt.samples,
        model_ml=p.area * p.H / 1000,
        flow_l_min=p.Q * 60 / 1e6,
        arrivals_s=[p.arrive[0], p.last],
        frames=[],
        recipe={f.name: sha(f) for f in HERE.glob("*.py")},
    )
    for i, t in enumerate(times):
        info = model.update(float(t))
        path = out / f"frame-{i:04d}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True, scene=scene.name)
        manifest["frames"].append(dict(info, file=path.name, sha256=sha(path)))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
