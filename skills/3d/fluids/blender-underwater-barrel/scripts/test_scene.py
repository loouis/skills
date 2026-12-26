"""Verify the air study after reopening its .blend with --disable-autoexec."""

import json
import tempfile
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
import openvdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_window import inspect, MIRROR, OPEN, INWARD, REENTRY
from roll import air_grid, concentrate, bubbles
from export_air import convert


def verify():
    scene = bpy.context.scene
    folder = Path(bpy.data.filepath).parent
    stats = json.loads((folder / "study.json").read_text(encoding="utf-8"))
    water = scene.objects["Closed water"]
    bm = bmesh.new()
    try:
        bm.from_mesh(water.data)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), 'Water shell is open'
        assert bm.calc_volume(signed=True) > 0., 'Inward shell winding'
    finally:
        bm.free()
    glass = [n for n in water.active_material.node_tree.nodes if n.type == 'BSDF_GLASS']
    assert len(glass) == 1 and abs(glass[0].inputs["IOR"].default_value - 1.333) < 1e-5
    assert len(water.data.attributes["flow"].data) == len(water.data.vertices)
    assert not scene.render.use_stamp and not scene.render.use_stamp_filename
    if stats['air']:
        path = Path(bpy.path.abspath(scene.objects["Breaking roll"].data.filepath)).resolve()
        assert path == (folder/'air.vdb').resolve()
        density = openvdb.read(str(path), "density")
        a, o = air_grid(stats['t'], stats['step'])
        before = a.sum(dtype=float)*stats['step']**3
        assert abs(before/stats['air_before'] - 1) < 1.e-5
        np.testing.assert_allclose(density.transform.indexToWorld((0.,0.,0.)), o)
        np.testing.assert_allclose(density.transform.voxelSize(), [stats['step']]*3)
        expected = concentrate(a, .7)*stats['air']
        actual = np.empty_like(a)
        density.copyToArray(actual)
        np.testing.assert_allclose(actual, expected, rtol=5.e-6, atol=.00011)
    if stats.get("bubble_candidates", 0):
        cloud = scene.objects["Carried specks"].data
        points, radii, ids = bubbles(stats["t"], stats["bubble_candidates"])
        assert len(cloud.points) == len(ids)
        for name, value, data, kind in [
            ('parcel_id', 'value', ids, np.int32),
            ('position', 'vector', points, np.float32),
            ('radius', 'value', radii, np.float32),
        ]:
            values = np.zeros(data.size, kind)
            cloud.attributes[name].data.foreach_get(value, values)
            np.testing.assert_allclose(values, data.ravel(), atol=1.e-6)
    elif "bubble_candidates" in stats:
        assert "Carried specks" not in scene.objects
    result = inspect(scene, water, width=120, max_depth=35.)
    assert 0 < result['depth'].max() <= 35.
    k = result["kind"]
    assert not (k == INWARD).any(), 'Check the camera side and mesh normals'
    for label in [MIRROR, REENTRY, OPEN]:
        assert (k == label).any(), f'No rays in class {label}'
    weights = result['sky']
    assert not weights[k != OPEN].any()
    assert 0. < weights.max() <= 1.
    outgoing = result['direction'][k == OPEN]
    np.testing.assert_allclose(np.linalg.norm(outgoing, axis=1), 1, atol=1.e-5)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp)/"contact.npz"
        wet = np.ones((64, 30, 36), dtype=bool)
        age = np.linspace(.9, -.2, 30)
        o = [-1.8, -.8, -2.0]
        np.savez(src, wet=wet, age=age, origin=o, step=.07,
                 impact=np.zeros((30, 2)))
        report = convert(src, Path(tmp)/"contact", 23., .6)
        assert 0 < report['moved_fraction'] < .35
        foam = np.zeros_like(wet, dtype=np.float32)
        foam[12:42, 1:4, 8:17] = .56
        src = Path(tmp)/'foam.npz'
        np.savez(src, air=foam, wet=wet, origin=o, step=.07)
        report = convert(src, Path(tmp)/"foam", 26., .9)
        assert report['moved_fraction'] == 0.
        try:
            convert(src, Path(tmp)/"foam", 26., .9)
        except FileExistsError:
            pass
        else:
            raise AssertionError("A second export should leave the first one alone")
    print("Closed water, Cycles, grids, parcels, optical paths and exports passed")


if __name__ == '__main__':
    verify()
