"""Original procedural puppet geometry and material helpers for render_study.py."""
import bpy
import math
import numpy as np
from mathutils import Vector
from face_controls import rest_vectors


def empty(name, parent=None, at=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = .18
    obj.parent = parent
    obj.location = at
    return obj


def linear(hex_code):
    rgb = [int(hex_code[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in rgb)


def clay(name, color, rough=.56, relief=.14, glow=0):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes.get('Principled BSDF')
    rgba = (*linear(color), 1)
    mat.diffuse_color = rgba
    bs.inputs['Base Color'].default_value = rgba
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Specular IOR Level'].default_value = .32
    bs.inputs['Emission Color'].default_value = rgba
    bs.inputs['Emission Strength'].default_value = glow
    if relief:
        bs.inputs['Subsurface Weight'].default_value = .045
        bs.inputs['Subsurface Scale'].default_value = .026
        position = nodes.new('ShaderNodeAttribute')
        position.attribute_name = 'Model rest'
        position.location = (-820, 0)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-610, 0)
        noise.inputs['Scale'].default_value = 62.
        noise.inputs['Detail'].default_value = 2.1
        links.new(position.outputs['Vector'], noise.inputs['Vector'])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-330, -280)
        bump.inputs['Distance'].default_value = .006
        bump.inputs['Strength'].default_value = relief
        links.new(noise.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], bs.inputs['Normal'])
        pigment = nodes.new('ShaderNodeMixRGB')
        pigment.location = (-320, 200)
        pigment.inputs[1].default_value = tuple(c*.91 for c in rgba[:3])+(1.,)
        pigment.inputs[2].default_value = tuple(c*1.09 for c in rgba[:3])+(1.,)
        links.new(noise.outputs['Fac'], pigment.inputs[0])
        links.new(pigment.outputs[0], bs.inputs['Base Color'])
    return mat


def mesh(name, parent, material, points, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(np.asarray(points).reshape(-1, 3).tolist(), [], faces)
    data.update()
    data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), dtype=bool))
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(material)
    rest_vectors(obj)
    return obj


def patch(name, parent, mat, xyz, wrap=False, reverse=False):
    """A grid. Keep exactly the same row order in every corrective."""
    rows, cols = np.asarray(xyz).shape[:2]
    faces = []
    for j in range(rows-1):
        for i in range(cols if wrap else cols-1):
            a = j*cols+i
            b = j*cols+(i+1) % cols
            loop = (a, b, b+cols, a+cols)
            faces.append(loop[::-1] if reverse else loop)
    return mesh(name, parent, mat, xyz, faces)


def sphere(name, parent, mat, pos, radii, segments=56, rings=34, form=None):
    # Unique pole vertices avoid coincident rings at the ends.
    phi, lat = np.meshgrid(np.arange(segments)*math.tau/segments,
                            np.linspace(-math.pi/2, math.pi/2, rings+1)[1:-1])
    shape = np.stack([np.cos(lat)*np.sin(phi), -np.cos(lat)*np.cos(phi), np.sin(lat)], axis=-1)
    p = np.vstack((shape.reshape(-1, 3), [0, 0, -1], [0, 0, 1]))
    if form:
        p = form(p)
    faces = []
    for i in range(segments):
        other = (i+1) % segments
        start = (rings-2)*segments
        faces += [(len(p)-2, other, i), (len(p)-1, start+i, start+other)]
        for j in range(rings-2):
            a = j*segments+i
            b = j*segments+other
            faces.append((a, b, b+segments, a+segments))
    return mesh(name, parent, mat, p*radii+pos, faces)


def sweep(name, parent, mat, centers, radii, depth=1., n=20):
    """Elliptical cross sections on a smooth path in the portrait plane."""
    centers = np.asarray(centers)
    tangent = np.gradient(centers, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    side = np.cross(tangent, np.array([0., -1., 0.]))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    forward = np.cross(side, tangent)
    theta = np.arange(n)[None, :, None]*math.tau/n
    shape = (forward[:, None]*np.cos(theta)*depth + side[:, None]*np.sin(theta))
    p = centers[:, None]+np.asarray(radii)[:, None, None]*shape
    return patch(name, parent, mat, p, wrap=True)


def light(name, at, size, power, color, aim=(0, 0, .2)):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'DISK'
    data.energy, data.size = power, size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = at
    obj.rotation_euler = (Vector(aim)-obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj
