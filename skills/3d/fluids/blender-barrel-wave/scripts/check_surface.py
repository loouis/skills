"""Blender background verification after exporting a wave. Optional second argument is an ocean shader script folder."""
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]), load_ui=False, use_scripts=False)
wave = bpy.context.scene.objects["Wave"]
mesh = wave.data
count = len(mesh.vertices)
assert count > 0 and len(mesh.polygons) > 0
vectors = []
for name in ("rest", "origin"):
    attr = mesh.attributes[name]
    assert attr.domain == "POINT" and attr.data_type == "FLOAT_VECTOR"
    a = np.empty((count, 3), np.float32)
    attr.data.foreach_get("vector", a.ravel())
    assert np.isfinite(a).all() and (np.ptp(a, axis=0) > 0).all()
    vectors.append(a)
np.testing.assert_array_equal(*vectors)
for name in ("open", "pull", "up"):
    a = np.empty(count, np.float32)
    mesh.attributes[name].data.foreach_get("value", a)
    assert (a >= 0).all() and (a <= 1).all() and np.ptp(a) > .01, name
if len(args) > 1:
    sys.path.insert(0, os.path.abspath(args[1]))
    import ocean_water
    material = ocean_water.sea_material(ocean_water.load_look())
    mesh.materials.append(material)
    names = {n.attribute_name for n in material.node_tree.nodes if n.type == "ATTRIBUTE"}
    assert "rest" in names, names
    print("Connected to the sea material", sorted(names))
print("Reopened wave", count, wave["wave_seconds"], wave["rest_source"])
