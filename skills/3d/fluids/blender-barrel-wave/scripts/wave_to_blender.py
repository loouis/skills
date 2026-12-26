"""Build the peeled wave as a mesh in a new Blender file. Nothing is rendered.

    blender -b --factory-startup --python-exit-code 1 -P wave_to_blender.py -- FIELD.npz OUT.blend [--run RUN] [--n 0]

Makes one object, Wave, in riding metres (y = 0 is the landing), with matching vector attributes `rest` and `origin`: where that water lay in the sea before the wave took hold
of it. Use `rest` for every ripple, streak and scrap of foam. With --run (a solver folder made with vel=1) it is followed through the water's own speeds,
which takes minutes; without it only the open sea in front is right, because there the water hardly moves. The default time comes from FIELD.t. --n overrides it in ticks at 80 Hz.
--foot X Z FALL HALF_WIDTH REACH ANGLE adjusts the lower sheet. See references/field-to-material.md.
Build a new mesh for every film frame: the water really changes, so moving or bending one mesh will show.
"""
import argparse
import os
import sys

import bpy
import numpy as np
import openvdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_tube
from lip_foot import Foot, material_masks
from film_clock import Clock


def surface(field):
    d = np.load(field)
    G = d["G"].astype(np.float32)
    G[:, :, 0] = -0.3  # the water goes on below the grid
    grid = openvdb.FloatGrid(0.45)
    grid.copyFromArray(np.pad(G, 1, constant_values=0.45))
    pts, quads = grid.convertToQuads(isovalue=0.0)
    out = []
    for k, a in enumerate((d["x"], d["y"], d["z"])):  # grid steps to metres, on axes that may be uneven
        out.append(np.interp(pts[:, k] - 1, np.arange(-1, len(a) + 1), np.concatenate([[2 * a[0] - a[1]], a, [2 * a[-1] - a[-2]]])))
    return d, np.stack(out, 1), quads


def origin(d, p, n, run=None, near=6.0):
    c, V, sea = float(d["c"]), float(d["V"]), float(d["sea"])
    clock = Clock(c, V)
    X, Y = clock.riding_to_sea(p[:, 0], p[:, 1], n)
    rest = np.c_[X, Y, p[:, 2]]
    if run:
        from carry import Carry
        k = open_tube.OPEN if d["opened"] else dict(x=1, y=1, z=1, hold=1, round=(0.5, 2.4))
        x, y, z = open_tube.back(*p.T, o=k, sea=sea)
        C = Carry(run)
        t = np.clip(float(d["land"]) - y / (V / k["y"]), C.t[0], C.t[-1])
        q = np.c_[x + float(d["x0"]) + c / k["x"] * t - C.P["ox"], np.full(len(x), C.shape[1] * C.h / 2), z - C.P["oz"]]
        m = np.abs(p[:, 0]) < near
        s = C.origin(q[m], t[m], along=False)
        rest[m, 0] += (s[:, 0] - q[m, 0]) * k["x"]  # minus how far the water has travelled
        rest[m, 2] += (s[:, 2] - q[m, 2]) * k["z"]
    return rest


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("field")
    a.add_argument("out")
    a.add_argument("--run")
    a.add_argument("--n", type=float)
    a.add_argument("--trail",type=float,default=0.,help="optional fade in metres on the broken side")
    a.add_argument("--foot", nargs=6, type=float, metavar=("X", "Z", "FALL", "HALF_WIDTH", "REACH", "ANGLE"))
    a.add_argument("--weight", type=float, default=1.0)
    o = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if os.path.lexists(o.out):
        a.error("Choose a fresh .blend path")
    if not o.out.lower().endswith(".blend") or not os.path.isdir(os.path.dirname(os.path.abspath(o.out))):
        a.error("Use a .blend path in an existing directory")
    d, raw, quads = surface(o.field)
    n = 80 * float(d["t"]) if o.n is None else o.n
    if not np.isfinite(n):
        a.error("The water time must be finite")
    if o.trail and not o.foot:
        a.error("Use --trail with --foot")
    p = Foot(*o.foot, trail=o.trail).move(raw, o.weight) if o.foot else raw
    # Deforming the surface must not move its material addresses.
    address = origin(d, raw, n, o.run).astype(np.float32)
    if not np.isfinite(address).all():
        a.error("Invalid water coordinates")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("Wave")
    me.vertices.add(len(p))
    me.vertices.foreach_set("co", p.astype(np.float32).ravel())
    me.loops.add(4 * len(quads))
    me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(quads), 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    me.shade_smooth()
    for name in ("rest", "origin"):
        me.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", address.ravel())
    normals = np.empty((len(p), 3), np.float32)
    me.vertices.foreach_get("normal", normals.ravel())
    sea = float(d["sea"])
    masks = material_masks(p, normals, sea, max(0.1, float(d["z"][-1]) - sea))
    for name, values in masks.items():
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", values.astype(np.float32))
    me.update()
    ob = bpy.data.objects.new("Wave", me)
    ob["wave_seconds"] = n / 80.0
    ob["coordinates"] = "riding metres"
    ob["rest_source"] = "velocity backtrace near wave" if o.run else "still sea approximation"
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(o.out), compress=True)
    up = sum(q.normal.z * q.area for q in me.polygons if q.center.z > float(d["sea"]) - 1.5)
    print("Wave: %d points, %d faces, normals point %s" % (len(p), len(quads), "out" if up > 0 else "IN: flip the faces"))


if __name__ == "__main__":
    main()
