"""Headless smoke test for point radius, volume transform and scene reopening."""
from pathlib import Path
import sys
import tempfile
import bpy
import numpy as np
import openvdb

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spray import emit, sample, density
import blender_spray as adapter
import render_demo

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Start Blender in a fresh background session")
bpy.ops.wm.read_factory_settings(use_empty=True)
camera = render_demo.camera_and_light(bpy.context.scene)
render_demo.water(.13)
packet = emit(5, 0., (0., 0., 1.), (1., 0., 1.), groups=5, strands=8)
frame = sample(packet, .1)
obj = adapter.points("Test drops", frame, width=960, camera=camera)
assert len(obj.data.points) == len(frame.ids)
assert adapter.points("Hidden", sample(packet, -1.)) is None
lo = (-.8, -.5, .25)
h = .05
vol = density(frame, lo, (41, 23, 38), h)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    vdb = root / 'veil.vdb'
    layer = adapter.fog('Fog test', vol, lo, h, vdb)
    try:
        adapter.fog('Overwrite', vol, lo, h, vdb)
    except ValueError:
        pass
    else:
        raise AssertionError("Should have refused replacement")
    grid = openvdb.read(str(vdb), gridname='density')
    q = tuple(int(x) for x in np.unravel_index(np.argmax(vol), vol.shape))
    np.testing.assert_allclose(grid.transform.indexToWorld(q), np.asarray(lo)+np.asarray(q)*h,
                               atol=1.e-6)
    np.testing.assert_allclose(grid.getAccessor().getValue(q), vol[q])
    bpy.ops.wm.save_as_mainfile(filepath=str(root / 'test.blend'), relative_remap=True)
    bpy.ops.wm.open_mainfile(filepath=str(root / 'test.blend'))
    assert len(bpy.data.objects['Test drops'].data.points) == len(frame.ids)
    pc = bpy.data.objects['Test drops'].data
    def read_ids(k):
        a = np.zeros(len(pc.points), np.int32)
        pc.attributes[k].data.foreach_get('value', a)
        return a.astype(np.int64)
    restored_ids = (read_ids('spray_packet') << 24) + read_ids('spray_member')
    np.testing.assert_array_equal(restored_ids, frame.ids)
    restored = bpy.data.objects['Fog test'].data
    assert Path(bpy.path.abspath(restored.filepath)).resolve() == vdb.resolve()
    restored.grids.load()
    assert 'density' in restored.grids
    assert bpy.data.objects['Curl study'].data.attributes['Froth']
    for obj_name in ('Fog test', 'Test drops', 'Curl study'):
        tree = bpy.data.objects[obj_name].data.materials[0].node_tree
        assert len({tuple(n.location) for n in tree.nodes}) == len(tree.nodes)
    def read_values(k, component, columns):
        a = np.zeros((len(pc.points), columns), np.float32)
        pc.attributes[k].data.foreach_get(component, a.ravel())
        return a
    np.testing.assert_allclose(read_values('spray_velocity', 'vector', 3),
                               frame.velocity, atol=1.e-6)
    np.testing.assert_allclose(read_values('spray_age', 'value', 1).ravel(), frame.age)
    radius = read_values('radius', 'value', 1).ravel()
    assert np.all(radius > 0.) and np.all(radius <= frame.radius+1.e-9)
    print("Point and volume test passed, including saved scene")
    bpy.ops.wm.read_factory_settings(use_empty=True)
