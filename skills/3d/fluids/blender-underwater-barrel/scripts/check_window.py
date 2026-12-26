"""Probe the first water exit on evaluated mesh geometry. No changes to the scene."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roll import window, sky_patch


# RGB classes. Only 'open' is a clear path to sky through exactly one interface.
KEY = {
    "other": (9, 25, 37),
    "inward": (245, 76, 118),
    "mirror": (30, 110, 177),
    "below horizon": (111, 80, 156),
    "water again": (239, 157, 67),
    "blocked": (83, 97, 102),
    "open": (164, 242, 229),
}
OTHER, INWARD, MIRROR, BELOW, REENTRY, BLOCKED, OPEN = range(len(KEY))


def inspect(scene, water, width=160, ior=1.333, epsilon=1e-4,
            sky=(110., 8., 12.), max_depth=None):
    """Rows run from top to bottom. Directions are in world coordinates."""
    cam = scene.camera
    if cam is None or cam.data.type != 'PERSP':
        raise ValueError('A perspective camera is required')
    dome = water.modifiers.get("Port cavity")
    if dome is not None and dome.show_viewport:
        raise ValueError("Use a fully immersed control without the dry port or its cutter")
    if water.type != 'MESH':
        raise ValueError('Specify the evaluated water mesh')
    if not (8 <= width <= 1024 and 0 < epsilon < 1):
        raise ValueError('Expected width 8–1024 and ray offset in (0, 1)')
    if max_depth is not None and (not np.isfinite(max_depth) or max_depth <= 0.):
        raise ValueError('Set a finite positive limit on the first hit or omit it')
    deps = bpy.context.evaluated_depsgraph_get()
    cam = cam.evaluated_get(deps)
    r = scene.render
    height = round(width * r.resolution_y * r.pixel_aspect_y / (r.resolution_x * r.pixel_aspect_x))
    if not 1 <= height <= 2048:
        raise ValueError("Unsupported aspect ratio")
    frustum = np.array(cam.data.view_frame(scene=scene), dtype=float)
    u, v = np.meshgrid((np.arange(width)+.5)/width, 1-(np.arange(height)+.5)/height)
    local = frustum.min(axis=0) + np.stack([u, v, np.zeros_like(v)], axis=-1)*np.ptp(frustum, axis=0)
    camera = cam.matrix_world
    eye = camera.translation.copy()
    dirs = local.reshape(-1, 3) @ np.array(camera.to_3x3().normalized()).T
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    k = np.full(len(dirs), OTHER, np.uint8)
    hit = np.zeros_like(dirs)
    n = np.zeros_like(dirs)
    outgoing = np.zeros_like(dirs)
    depth = np.zeros(len(dirs))
    for i, d in enumerate(dirs):
        ok, x, normal, _, obj, _ = scene.ray_cast(deps, eye, Vector(d))
        if not ok or obj.original != water.original:
            continue
        distance = (x - eye).length
        if max_depth is not None and distance > max_depth:
            continue
        depth[i] = distance
        if normal.dot(Vector(d)) <= 0:
            k[i] = INWARD
            continue
        hit[i], n[i], k[i] = x, normal, MIRROR
    ids = np.flatnonzero(k == MIRROR)
    if len(ids):
        out, valid = window(dirs[ids], n[ids], ior)
        outgoing[ids] = out
        k[ids[valid]] = BELOW
        for i, v in zip(ids[valid & (out[:, 2] > 0)], out[valid & (out[:, 2] > 0)]):
            ok, _, _, _, obj, _ = scene.ray_cast(deps, Vector(hit[i] + epsilon*n[i]), Vector(v))
            k[i] = OPEN if not ok else (REENTRY if obj.original == water.original else BLOCKED)
    weights = np.zeros(len(k), dtype=np.float32)
    visible = k == OPEN
    weights[visible] = sky_patch(dirs[visible], n[visible], ior, *sky)
    return dict(sky=weights.reshape(height, width), kind=k.reshape(height, width),
                direction=outgoing.reshape(height, width, 3).astype(np.float32),
                depth=depth.reshape(height, width).astype(np.float32))


def main():
    import OpenImageIO as oiio
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--water', default='Closed water')
    p.add_argument('--width', type=int, default=160)
    p.add_argument('--ior', type=float, default=1.333)
    p.add_argument('--offset', type=float, default=1e-4)
    p.add_argument('--max-depth', type=float, help='Ignore first hits beyond this scene distance')
    p.add_argument('--sky', type=float, nargs=3, default=[110., 8., 12.],
                   metavar=('AZ', 'EL', 'HALF'), help='World azimuth, elevation and half-width in degrees')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene = bpy.context.scene
    result = inspect(scene, scene.objects[args.water], args.width, args.ior, args.offset, args.sky,
                     args.max_depth)
    kind = result['kind']
    summary = {key: int((kind == i).sum()) for i, key in enumerate(KEY)}
    rgb = np.array(list(KEY.values()), dtype=np.uint8)[kind]
    if args.output.is_symlink():
        p.error("Choose a fresh output directory")
    dst = args.output.resolve()
    dst.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(dst/'directions.npz', **result)
    (dst/'counts.json').write_text(json.dumps(dict(pixels=summary, rgb=KEY, sky_degrees=args.sky,
                                                    max_depth=args.max_depth,
                                                    sky_peak=float(result['sky'].max())), indent=2) + "\n",
                                  encoding='utf-8')
    grey = np.rint(result['sky'] * 255.).astype(np.uint8)
    for name, data in [('exits.png', rgb), ('sky.png', np.repeat(grey[..., None], 3, axis=2))]:
        path = str(dst/name)
        out = oiio.ImageOutput.create(path)
        spec = oiio.ImageSpec(data.shape[1], data.shape[0], 3, oiio.UINT8)
        if not out or not out.open(path, spec):
            raise RuntimeError(f'Unable to create {name}')
        done = out.write_image(data)
        if not out.close() or not done:
            raise RuntimeError(f'Unable to finish {name}')
    print(summary, 'sky peak', float(result['sky'].max()))


if __name__ == '__main__':
    main()
