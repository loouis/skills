"""Blender 5.3 Cycles point and OpenVDB adapters for spray.py."""
from pathlib import Path
import math
import numpy as np
import bpy


def _new(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    return mat, tree, tree.nodes.new('ShaderNodeOutputMaterial')


def arrange(tree, output):
    """Fan out an acyclic shader graph so its saved nodes are inspectable."""
    depth = {}
    def visit(node, level):
        if depth.get(node, -1) >= level:
            return
        depth[node] = level
        for socket in node.inputs:
            for link in socket.links:
                visit(link.from_node, level + 1)
    visit(output, 0)
    for level in range(max(depth.values())+1):
        nodes = [node for node in depth if depth[node] == level]
        heights = [max(340, 196 + 24*len(node.inputs)) for node in nodes]
        top = .5 * sum(heights)
        for node, height in zip(nodes, heights):
            node.width = 225
            node.location = -313*level, top
            node.select = False
            top -= height


def point_material():
    mat, tree, output = _new("Aerated droplets")
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .62
    for i, kind in enumerate(('Diffuse', 'Translucent')):
        bsdf = tree.nodes.new('ShaderNodeBsdf' + kind)
        bsdf.inputs['Color'].default_value = (.91, .98, 1., 1.)
        tree.links.new(bsdf.outputs[0], mix.inputs[i + 1])
    tree.links.new(mix.outputs[0], output.inputs['Surface'])
    arrange(tree, output)
    return mat


def points(name, frame, *, camera=None, width=None, max_pixels=1.75,
           near=.25, scale=1., material=None, collection=None):
    """Draw the resolved fraction, leaving the unmodified radii for mist.

    Optional perspective cap assumes horizontal fit, square pixels, an
    unscaled camera, image width in actual pixels and world units of metres.
    """
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Expected a positive scale")
    radii = frame.radius * scale
    if camera is not None:
        if (not width or width < 1 or camera.data.type != 'PERSP'
                or camera.data.sensor_fit == 'VERTICAL' or max_pixels <= 0 or near <= 0):
            raise ValueError("Expected a horizontal perspective camera and positive settings")
        m = np.asarray(camera.matrix_world.inverted())
        z = -(np.einsum('ij,j->i', frame.xyz, m[2, :3]) + m[2, 3])
        limit = np.maximum(z, 1.e-6) * (2 * math.tan(camera.data.angle_x / 2) * max_pixels / width)
        # A smooth minimum avoids a visible change in growth rate near the cap.
        radii = radii / (1 + (radii / limit)**4)**.25
        u = np.clip((z - near) / near, 0., 1.)
        radii *= u * u * (3 - 2 * u)
    kept = radii > 1.e-7
    if not np.any(kept):
        return None
    data = bpy.data.pointclouds.new(name)
    data.resize(int(kept.sum()))
    for field, dtype, prop, a in (('position', 'FLOAT_VECTOR', 'vector', frame.xyz),
                                  ('radius', 'FLOAT', 'value', radii)):
        attr = data.attributes.get(field) or data.attributes.new(field, dtype, 'POINT')
        attr.data.foreach_set(prop, np.asarray(a[kept], np.float32).ravel())
    # IDs are 55-bit values. Preserve them as two exact integers in Blender.
    for k, a in (('spray_packet', frame.ids >> 24), ('spray_member', frame.ids % 2**24)):
        attr = data.attributes.new(k, 'INT', 'POINT')
        attr.data.foreach_set('value', np.asarray(a[kept], np.int32))
    attr = data.attributes.new('spray_velocity', 'FLOAT_VECTOR', 'POINT')
    attr.data.foreach_set('vector', np.asarray(frame.velocity[kept], np.float32).ravel())
    attr = data.attributes.new('spray_age', 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.asarray(frame.age[kept], np.float32))
    data.materials.append(material or point_material())
    obj = bpy.data.objects.new(name, data)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def fog(name, field, lower, step, path, *, forward=.18, collection=None):
    """Write a new VDB with values in inverse metres. Keep it with the scene."""
    import openvdb
    path = Path(path).expanduser().resolve()
    if path.suffix.lower() != '.vdb' or path.exists():
        raise ValueError("Choose a fresh .vdb path")
    if not np.isfinite(field).all() or np.any(field < 0) or not np.isfinite(step) or step <= 0:
        raise ValueError("Invalid density grid")
    if not np.any(field):
        return None
    grid = openvdb.FloatGrid(0.)
    grid.name = 'density'
    grid.gridClass = openvdb.GridClass.FOG_VOLUME
    grid.copyFromArray(np.ascontiguousarray(field, np.float32), tolerance=1.e-6)
    xf = openvdb.createLinearTransform(voxelSize=step)
    xf.postTranslate(tuple(float(v) for v in lower))
    if not np.allclose(xf.indexToWorld((0., 0., 0.)), lower):
        raise RuntimeError("Grid is offset. Check OpenVDB translation order.")
    grid.transform = xf
    openvdb.write(str(path), grids=[grid])
    mat, tree, output = _new(name)
    source = tree.nodes.new('ShaderNodeAttribute')
    source.attribute_name = 'density'
    mist = tree.nodes.new('ShaderNodeVolumeScatter')
    mist.inputs['Color'].default_value = (.91, .985, 1., 1.)
    mist.inputs['Anisotropy'].default_value = forward
    tree.links.new(source.outputs['Fac'], mist.inputs['Density'])
    tree.links.new(mist.outputs[0], output.inputs['Volume'])
    arrange(tree, output)
    vol = bpy.data.volumes.new(name)
    vol.filepath = str(path)
    vol.materials.append(mat)
    obj = bpy.data.objects.new(name, vol)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj
