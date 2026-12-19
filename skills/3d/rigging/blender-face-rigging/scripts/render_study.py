"""Make a fresh puppet scene, a reusable audit plan and requested frames."""
import argparse
import bpy
import sys
import json
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from study_mesh import clay, light, mesh
from study_face import build
from face_controls import path


def action(ctl):
    keys = {
        "Blink": [(0, 0), (13, 0), (16, .22), (18, .74), (19, 1), (22, 1),
                  (24, .62), (28, 0), (48, 0)],
        "Smile": [(0, .16), (10, .06), (18, .69), (25, 1), (32, .97), (45, .16), (48, .16)],
        "Open": [(0, .06), (11, .0), (20, .62), (27, 1.), (33, .88), (45, .06), (48, .06)],
        "Lift": [(0, .3), (4, .3), (10, 1), (19, .04), (29, .63), (45, .3), (48, .3)],
        "Look": [(0, .16), (3, .16), (7, .94), (16, .94), (21, .04), (35, .07),
                 (44, .16), (48, .16)],
        "Turn": [(0, .16), (6, .16), (13, 1), (27, .11), (35, .03), (46, .16), (48, .16)]
    }
    for name, beats in keys.items():
        for f, value in beats:
            ctl[name] = float(value)
            ctl.keyframe_insert(data_path=path(name), frame=f, group='Face')
    scene = bpy.context.scene
    for label, frame in [('Listen', 0), ('Look', 10), ('Blink', 20), ('Grin', 28), ('Loop', 48)]:
        scene.timeline_markers.new(label, frame=frame)
    scene.frame_start, scene.frame_end = 0, 47
    scene.render.fps = 24


def stage(scene, args):
    scene.world = bpy.data.worlds.new('Skylight')
    scene.world.color = (.45, .44, .53)
    lens = bpy.data.cameras.new('Portrait')
    lens.type = 'ORTHO'
    lens.ortho_scale = 4.32
    camera = bpy.data.objects.new("Camera", lens)
    scene.collection.objects.link(camera)
    camera.location = (0, -9, .035)
    camera.rotation_euler = (1.5707963268, 0, 0)
    scene.camera = camera
    mesh("Backdrop", None, clay("Apricot", "FFBD98", relief=0., glow=.35),
         [(-10, 2, -10), (10, 2, -10), (10, 2, 10), (-10, 2, 10)], [(0, 1, 2, 3)])
    light("Window", (-3.8, -4.8, 5.1), 4.5, 650., (1., .884, .755))
    light("Fill", (4., -3., 1.), 4., 320., (.75, .88, 1.))
    light("Shoulder", (1.2, 1.2, 4.9), 3., 520., (1., .82, .63))
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    if args.metal:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        devices = prefs.get_devices_for_type('METAL')
        if not any(d.type == 'METAL' for d in devices):
            raise RuntimeError("No Metal device detected")
        for device in devices:
            device.use = (device.type == 'METAL')
        scene.cycles.device = 'GPU'


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run in a new background process with no file loaded")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--size", type=int, default=640)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--metal", action="store_true")
    p.add_argument("--frames", type=int, nargs="*", default=list(range(48)))
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if any(f not in range(48) for f in args.frames) or args.size < 64 or args.samples < 1:
        p.error("Use frames 0 through 47, size >= 64, and at least one sample")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    ctl, eyes = build()
    stage(scene, args)
    action(ctl)
    bpy.context.view_layer.objects.active = ctl
    ctl.select_set(True)
    scene.frame_set(0)
    scene.render.filepath = "//frame-"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'study.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(out/'study.blend'), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    ctl = scene.objects["Controls"]
    checks = [dict(name="lid", object="Upper L", key="Close", expected={0: 0, 20: 1, 28: 0}),
              dict(name="arc", object="Upper L", key="Arc support", expected={0: 0, 20: 0, 18: .7696}),
              dict(name="jaw", object="Jaw hinge", transform="rotation_euler", index=0,
                   expected={11: 0., 27: .29})]
    windows = [dict(name=side, targets=targets, cover=lids+["Skull", "Snout", "Cheek "+side],
                    box=[x, .24, x+.294, .59], grid=[116, 138], frames=list(range(49)),
                    closed=[19, 20, 21, 22])
               for (targets, lids), side, x in zip(eyes, "LR", (.186, .502))]
    plan = dict(frames=[k/2 for k in range(97)], loop=True,
                meshes=[o.name for o in scene.objects if o.type == "MESH" and o.name != "Backdrop"],
                rigid=[dict(space="Head", objects=["Fang L", "Fang R"]),
                       dict(space="Jaw hinge", objects=["Chin", "Tongue"])],
                rest={n: "Model rest" for n in ("Upper L", "Lower R", "Cheek L", "Lip")},
                probes=checks, windows=windows)
    (out/'plan.json').write_text(json.dumps(plan, indent=2))
    tracks = []
    for f in range(48):
        scene.frame_set(f)
        values = [ctl[k] for k in ('Look', 'Lift', 'Blink', 'Smile', 'Open', 'Turn')]
        key = scene.objects["Upper L"].data.shape_keys.key_blocks["Arc support"].value
        tracks.append([round(x, 5) for x in values+[key]])
        if f in args.frames:
            scene.render.filepath = str(out/f'{f:02}.png')
            bpy.ops.render.render(write_still=True)
    (out/'tracks.json').write_text(json.dumps(tracks))
    print("Study saved", len(args.frames), "renders")


if __name__ == "__main__":
    main()
