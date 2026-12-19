"""Run in a separate factory-startup Blender background process."""
import bpy
import sys
import math
import tempfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from face_controls import slider, bind, path, basis_coords, relative_delta, existing_driver, rest_vectors
from eye_visibility import components, sample
from inspect_eye import silhouette
from xml.etree import ElementTree
from audit_face import audit, frame_list, topology


def reject(func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except (ValueError, TypeError):
        return
    raise AssertionError(f"{func.__name__} accepted invalid data")


def empty(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def slab(name, center, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    return obj


def contact_test():
    # A deliberately anisotropic scale and two equidistant patches exercise
    # receiver-space measurement, opposite signs and ambiguous projections.
    from contact_field import check_contact
    scene = bpy.context.scene
    def mesh(name, points, faces):
        data = bpy.data.meshes.new(name)
        data.from_pydata(points, [], faces)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        return obj
    a = mesh("Probe", [(0., 0., 0.), (0., .1, .1), (.1, 0., -.1)], [])
    a.location = (1., 0., 0.)
    a.scale = (.75, 2., 2.)
    vertices = [(x, y, z) for z in (-1., 1.) for x, y in
                ((0., -1.), (2., -1.), (2., 1.), (0., 1.))]
    b = mesh("Shelves", vertices, [(0, 1, 2, 3), (4, 5, 6, 7)])
    for field in ("gap", "rise"):
        a.data.attributes.new(field, 'FLOAT', 'POINT')
    def fields(gap, rise):
        for label, values in zip(("gap", "rise"), (gap, rise)):
            data = a.data.attributes[label].data
            for elem, value in zip(data, values):
                elem.value = value
        a.data.update()
    def test(**custom):
        bpy.context.view_layer.update()
        args = dict(tolerance=1e-5, height='rise')
        args.update(custom)
        return check_contact(a, b, bpy.context.evaluated_depsgraph_get(), 'gap', **args)
    fields((.5, .4, .4), (.5, .4, -.4))
    positive = test()
    assert positive["passed"] and positive["tested"] == 3
    fields((.5, .4, .4), (-.5, .4, -.4))
    negative = test()
    assert negative["passed"] and {0} == set(positive["other_nearest"] + negative["other_nearest"])
    fields((.5, .4, .4), (-.5, -.4, -.4))
    assert test()["failed"] == [1]
    assert test(height=None)["passed"] and test(indices=[0, 2])["passed"]
    fields((.5, .4, .4), (-.5, .4, -.4))
    b.location.z = .2
    assert test()["failed"] == [0, 1, 2]
    fields((.4, .5, .3), (-.4, .5, -.3))
    assert test()["passed"]
    reject(test, indices=[0, 0])
    reject(test, indices=[])
    reject(test, axis=3)
    reject(test, tolerance=-1)
    reject(test, height="missing")
    a.scale.z = 0.
    reject(test)
    print("PASS  Live distance and height, ties, nonuniform scale, stale contact and invalid fields")


def check():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run in a fresh background process, no input file")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = 200
    cam = bpy.data.objects.new("Lens", bpy.data.cameras.new("Lens"))
    scene.collection.objects.link(cam)
    cam.location = (0, 0, 5)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 4
    scene.camera = cam
    head = empty("Head")
    ctl = empty("Controls")
    eye = slab("Eye", (0, 0, 0), (2., 2., .1))
    eye.parent = head
    cover = slab("Cover", (0, 0, .3), (.5, 2.5, .14))
    tooth = slab("Tooth", (0, -1, 0), (.2, .12, .05))
    tooth.parent = head
    surface = slab("Surface", (0, -2, 0), (.3, .4, .1))
    name = 'Turn "clockwise"'
    slider(ctl, name)
    slider(ctl, "Cheek", 1.0)
    reject(slider, ctl, name)
    reject(slider, ctl, "Wrong", -1.)
    reject(bind, eye, 'location', ctl, "Absent", index=0)
    reject(bind, eye, 'location', ctl, name)
    reject(bind, eye, 'location', ctl, name, index=3)
    for f, t in ((-1, 0.), (0, .5), (1, 1.), (2, 0.)):
        ctl[name] = t
        ctl.keyframe_insert(data_path=path(name), frame=f)
        head.location.x = .3*t
        head.keyframe_insert(data_path="location", index=0, frame=f)
        head.rotation_euler.z = .1*t
        head.keyframe_insert(data_path="rotation_euler", index=2, frame=f)
    reject(bind, head, "location", ctl, name, index=0)
    drv = bind(ctl, "rotation_euler", ctl, name, "reverse", index=0)
    original = drv.driver.expression
    assert existing_driver(ctl, "rotation_euler", 0) == drv
    reject(bind, ctl, 'rotation_euler', ctl, name, index=0)
    assert drv.driver.expression == original
    assert existing_driver(ctl, "rotation_euler", 1) is None
    base = basis_coords(surface)
    rest_vectors(surface, "Rest")
    reject(rest_vectors, surface, "Rest")
    bind(ctl, "rotation_euler", ctl, name, "linear", index=2, scale=-.5, bias=.1)
    reject(bind, ctl, "rotation_euler", ctl, name, index=1, scale=math.inf)
    reject(relative_delta, surface, "Bad", base[:2], ctl, name)
    reject(relative_delta, surface, "Bad", base*np.nan, ctl, name)
    reject(relative_delta, surface, "Bad", base, ctl, name, "unknown")
    assert not surface.data.shape_keys
    move = np.zeros_like(base)
    move[:, 0] = .3
    key = relative_delta(surface, "Roll", move, ctl, name)
    assert existing_driver(key, "value")
    reject(relative_delta, surface, "Roll", move, ctl, name)
    scene.frame_set(1)
    corrective = relative_delta(surface, "Arc", move*.5, ctl, name, "middle")
    np.testing.assert_allclose(np.array([p.co[:] for p in corrective.data]),
                               base+move*.5, atol=1e-6)
    relative_delta(surface, "Meet", move*.15, ctl, [name, "Cheek"], "smooth")
    material = bpy.data.materials.new("Soft clay")
    if not material.node_tree:
        material.use_nodes = True
    surface.data.materials.append(material)
    factor = material.node_tree.nodes.new("ShaderNodeValue")
    factor.name = "Readout"
    math_node = material.node_tree.nodes.new("ShaderNodeMath")
    math_node.name = "Gain"
    bind(math_node.inputs[0], "default_value", ctl, name)
    probes = [
        dict(name="turn", object="Controls", property=name, expected={"0": .5}),
        dict(name="range", object="Controls", transform="rotation_euler", index=2,
             expected={"-1": .1, "0": -.15, "1": -.4}),
        dict(name="turn back", object="Controls", transform="rotation_euler", index=0,
             expected={"-1": 1., "0": .5, "1": 0.}),
        dict(name="roll", object="Surface", key="Roll", expected={"-1": 0., "1": 1.}),
        dict(name="arc", object="Surface", key="Arc", expected={"-1": 0., "0": 1., "1": 0.}),
        dict(name="meet", object="Surface", key="Meet", expected={"0": .5, "1": 1.}),
        dict(name="pigment", object="Surface", node="Gain", input=0,
             expected={"-1": 0., "1": 1.})
    ]
    plan = dict(frames=[-1, -.5, 0, .5, 1, 2], loop=True,
                rigid=[dict(space="Head", objects=["Tooth"])],
                rest={"Surface": "Rest"}, probes=probes)
    for extra in (dict(frames=[]), dict(frames=[math.nan]), dict(frames=[0, 0]),
                  dict(frames=[2, 1]), dict(tolerance=-1), dict(rets={}),
                  dict(loop="true"), dict(probes=[probes[0]]*2),
                  dict(probes=[dict(probes[0], key="Arc")]),
                  dict(rigid=[dict(space="Tooth", objects=["Tooth"])])):
        reject(frame_list, {**plan, **extra})
    # Testing the reopened file catches dependencies on callbacks and driver namespaces.
    with tempfile.TemporaryDirectory(prefix="face-rig-test-") as tmp:
        scene_path = str(Path(tmp)/"test.blend")
        bpy.ops.wm.save_as_mainfile(filepath=scene_path)
        bpy.ops.wm.open_mainfile(filepath=scene_path, load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        result = audit(scene, plan)
        assert result["passed"], result["failures"]
        bad = audit(scene, dict(plan, probes=[dict(probes[0], expected={"0": .2})]))
        assert not bad["passed"] and "turn" in bad["failures"][0]
        # Changing only the rest channel must fail, even when the geometry is identical.
        surface = scene.objects["Surface"]
        def slip(scene, *unused):
            point = surface.data.attributes["Rest"].data[0]
            point.vector.x = .03 if scene.frame_current == 1 else 0.

        saved = surface.data.attributes["Rest"].data[0].vector.x
        bpy.app.handlers.frame_change_pre.append(slip)
        try:
            bad = audit(scene, plan)
            assert any("changing rest" in f for f in bad["failures"]), bad["failures"]
        finally:
            bpy.app.handlers.frame_change_pre.remove(slip)
            surface.data.attributes["Rest"].data[0].vector.x = saved
        # Validity alone cannot detect a constant expression on an animated input.
        fc = existing_driver(surface.data.shape_keys.key_blocks["Roll"], "value")
        assert fc is not None
        old_expr = fc.driver.expression
        fc.driver.expression = "0.0"
        try:
            bad = audit(scene, plan)
            assert any("roll returned" in f for f in bad["failures"]), bad["failures"]
        finally:
            fc.driver.expression = old_expr
        assert audit(scene, plan)["passed"]
        tooth = scene.objects["Tooth"]
        tooth.location.y = -1.
        tooth.keyframe_insert(data_path="location", index=1, frame=-1)
        tooth.location.y = -.8
        tooth.keyframe_insert(data_path="location", index=1, frame=1)
        bad = audit(scene, plan)
        assert any("rigid/" in f for f in bad["failures"])
        assert any("seam:" in f for f in bad["failures"])
        cover = scene.objects["Cover"]
        window = dict(name="lid", targets=["Eye"], cover=["Cover"],
                      box=[0., 0., 1., 1.], grid=[64, 64], frames=[-1])
        test = dict(frames=[-1], meshes=["Eye"], windows=[window])
        for lens in ("ORTHO", "PERSP"):
            scene.camera.data.type = lens
            cover.location.x = 0.
            result = audit(scene, test)
            result0 = result["samples"][0]["windows"]["lid"]
            assert not result["passed"] and len(result0["components"]) == 2
            dg = bpy.context.evaluated_depsgraph_get()
            areas = []
            for res in (64, 128, 256):
                row, visible = sample(scene, dg, dict(window, grid=[res, res]), return_mask=True)
                assert len(row["components"]) == 2
                areas.append(row["detached"]/(res*res))
                svg = ElementTree.fromstring(silhouette(visible, row, "A < B & C"))
                assert svg[0].text == "A < B & C"
                assert len(svg[-1]) == 1
            assert abs(areas[-1]-areas[-2]) < .012
            cover.location.x = .85
            assert audit(scene, test)["passed"]
            window["closed"] = [-1]
            assert not audit(scene, test)["passed"]
            cover.location.x = 0.
            cover.scale.x = 2.5
            assert audit(scene, test)["passed"]
            cover.scale.x = .5
            del window["closed"]
        # A single connected opening can still reveal a pupil too quickly.
        # Keep contact checks on and put a sudden change between two holds.
        cover.scale.x = 2.5
        # Sample after the independent head movement has settled at frame 2.
        for f, x in ((3, 0.), (4, 0.), (5, 4.), (6, 4.)):
            cover.location.x = x
            cover.keyframe_insert(data_path="location", index=0, frame=f)
        motion_win = dict(window, frames=[3, 4, 5, 6], closed=[3, 4], motion={})
        transition = dict(test, frames=motion_win["frames"], windows=[motion_win])
        measured = audit(scene, transition)
        assert measured["passed"], measured["failures"]
        velocity = measured["motion"]["lid"]["max_rate"]
        assert velocity["frames"] == [4, 5] and velocity["signed"] > 0
        motion_win["motion"]["max_rate"] = .5 * velocity["magnitude"]
        failed = audit(scene, transition)
        assert len(failed["failures"]) == 1 and "lid max_rate" in failed["failures"][0]
        cover.animation_data_clear()
        cover.scale.x = .5
        cover.location.x = 0.
        reject(frame_list, dict(test, windows=[dict(window, targets=["Cover"])]))
        reject(frame_list, dict(test, windows=[dict(window, box=[0., .1, 1.1, .5])]))
        reject(frame_list, dict(test, windows=[dict(window, closed=[1])]))
        reject(frame_list, dict(test, windows=[dict(window, grid=[0, 1])]))
        reject(audit, scene, dict(test, windows=[dict(window, box=[0, 1, 1, 0])]))
        # Changing an edge endpoint changes connectivity even at constant point count.
        copy = cover.data.copy()
        old = topology(copy)
        copy.edges[0].vertices[0] = (copy.edges[0].vertices[0]+1) % len(copy.vertices)
        assert old != topology(copy)
    contact_test()
    diag = components(np.eye(3, dtype=bool))
    assert diag == [{"pixels": 3, "box": [0, 0, 3, 3]}]
    print("PASS  Drivers, deltas, rest drift, reopened controls, visibility, reveal timing, SVG maps, topology, rigid spaces and seam")


if __name__ == '__main__':
    check()
