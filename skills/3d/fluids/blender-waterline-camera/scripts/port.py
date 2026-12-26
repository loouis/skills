"""Sample a spherical camera port, subtract a dry cavity or build a draining film.

Metres, seconds, right-handed. As in a Blender camera, +X right, +Y up, -Z forward.
The sampling and film functions run with NumPy alone.
"""
import math

import numpy as np


def check_port(radius, offset):
    if not (math.isfinite(radius) and 0 <= offset < radius):
        raise ValueError("The entrance pupil must be inside the dome, 0 <= offset < radius")


def pupil_rays(nx=96, ny=54, lens=24., sensor=36., aspect=16/9):
    """Centres of a regular sensor grid, top row first. Unshifted horizontal sensor fit."""
    if min(nx, ny) < 1 or not all(math.isfinite(f) and f > 0 for f in (lens, sensor, aspect)):
        raise ValueError("Use positive sample counts, lens, sensor and aspect")
    u, v = np.meshgrid(((np.arange(nx)+.5)/nx - .5) * sensor/lens,
                       (.5 - (np.arange(ny)+.5)/ny) * sensor/lens/aspect)
    d = np.stack((u, v, -np.ones_like(u)), axis=-1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def port_points(rays, radius=.12, offset=.045):
    """Exit points for rays from the origin, in camera axes. Dome centre is behind pupil."""
    check_port(radius, offset)
    d = np.asarray(rays, dtype=float)
    if (d.ndim < 1 or d.shape[-1] != 3 or not np.isfinite(d).all()
            or not np.allclose(np.linalg.norm(d, axis=-1), 1., atol=1.e-6)):
        raise ValueError("Expected unit directions")
    b = d[..., 2] * offset
    return d * (b + np.sqrt(b*b + radius*radius - offset*offset))[..., None]


def coverage(rays, world, signed_depth, radius=.12, offset=.045):
    """signed_depth(world_points) is positive inside water. Returns sampled field and wet share."""
    mat = np.asarray(world, dtype=float)
    if (mat.shape != (4, 4) or not np.isfinite(mat).all()
            or not np.allclose(mat[3], [0, 0, 0, 1])
            or not np.allclose(mat[:3,:3].T @ mat[:3,:3], np.eye(3), atol=1.e-5)
            or np.linalg.det(mat[:3,:3]) < 0.):
        raise ValueError("Expected an unscaled camera-to-world transform")
    p = port_points(rays, radius, offset) @ mat[:3,:3].T + mat[:3,3]
    depth = np.asarray(signed_depth(p), dtype=float)
    if depth.shape != p.shape[:-1] or not np.isfinite(depth).all():
        raise ValueError("Provide one finite signed depth per sample")
    return depth, float(np.mean(depth > 0))


def ease(x):
    y = np.clip(x, 0, 1)
    return y*y*(3.-2.*y)


def thickness(x, y, age, seed=13):
    """Metres of residual water at glass coordinates x,y. Age starts when the port clears."""
    if not math.isfinite(age) or age < 0:
        raise ValueError("Film age is seconds since emergence")
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    if age >= .64:
        return np.zeros_like(x)
    # Draw through one persistent, warped field as it drains. Gravity points down the image.
    a = age
    q = y + .25*a + .66*a*a
    s = np.sin
    warp = .002*s(155*x+31*q)+.004*s(64*x-57*q)+.002*s(248*x+77*q)
    z = q + warp
    folds = (1.05+.48*s(406*z+6*x)+.36*s(673*z+52*x)+.12*s(822*z-114*x))
    broad = (1.1+.44*s(156*x+48*z)+.27*s(76*x-137*z)+.24*s(191*x+136*z+1.7*s(85*x)))
    wet = .0010*folds*(1-ease(a/.105))+.0027*broad*(1-ease(a/.24))
    for i, centre in enumerate((-.040, -.020, .013, .024, .047)):
        line = centre + .003*s(96*q+i) + .005*s(45*z+i*.6) + y*(.1-.07*i)
        spread = .0057+.0016*s(88*z+i*3)
        wet += .0043*np.exp(-((x-line)/spread)**2)*(1-ease((a-.085-.019*i)/.126))
    # Beads use persistent birth times, positions and radii. Zero slopes at the boundary.
    rng = np.random.default_rng(seed)
    for i in range(30):
        u, v, w = rng.uniform([-.060,-.018,.0010],[.060,.048,.0024])
        start, lifetime, ratio = rng.uniform([.063,.14,1.85],[.24,.39,3.75])
        dt = a-start
        if 0 < dt < lifetime:
            along = (y-v+.065*dt+.37*dt*dt)/(w*ratio)
            across = (x-u+.00033*s(174*q+i))/(w*(1.-.29*np.clip(along,-1.,1.)))
            bump = np.maximum(1.-along*along-across*across,0.)**1.8
            wet = np.maximum(wet, .43*w*ease(dt/.038)*ease((lifetime-dt)/.09)*bump)
    return wet


def grid_points(radius=.12, offset=.045, resolution=240, span=(1.,.65)):
    """Overscanned port in local metres. Unlike sensor sampling, first row is bottom."""
    check_port(radius, offset)
    if resolution < 24 or not all(math.isfinite(q) and q>0 for q in span):
        raise ValueError("Use a positive span and at least 24 intervals")
    nx, ny = resolution+1, int(round(resolution*span[1]/span[0]))+1
    if ny < 2:
        raise ValueError("Vertical span is too small at this resolution")
    x, y = np.meshgrid(np.linspace(-span[0], span[0], nx),np.linspace(-span[1], span[1], ny))
    d = np.stack((x, y, -np.ones_like(x)), -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return port_points(d, radius, offset)


def shell(age, radius=.12, offset=.045, resolution=240, seed=13, span=(1.,.65)):
    """Two faces of a closed wet patch. Return local vertices, quads and peak depth."""
    inner = grid_points(radius, offset, resolution, span)
    ny, nx = inner.shape[:2]
    r = np.array([0., 0., offset])
    wet = thickness(inner[...,0], inner[...,1], age, seed)
    if wet.max() < 1.e-6:
        return None
    # A very thin base prevents coincident faces at dry edges.
    outer = inner + (inner-r)/radius*(.00004+wet)[...,None]
    verts = np.concatenate((inner, outer)).reshape(-1,3)
    grid = np.arange(nx*ny).reshape(ny,nx)
    i = grid[:-1,:-1].ravel()
    face = np.column_stack((i, i+1, i+1+nx, i+nx))
    ring = np.r_[grid[0,:-1],grid[:-1,-1],grid[-1,:0:-1],grid[:0:-1,0]]
    b = np.roll(ring, -1)
    rim = np.column_stack((b, ring, ring+grid.size, b+grid.size))
    quads = np.concatenate((face, face[:,::-1]+grid.size, rim))
    return verts,quads,float(wet.max())


def near_limit(slope, aperture=0., radius=.12, offset=.045):
    """Conservative axial distance to the sphere for a cone of displaced rays."""
    check_port(radius, offset)
    if (not math.isfinite(slope) or slope < 0 or not math.isfinite(aperture)
            or aperture < 0 or math.hypot(offset, aperture) >= radius):
        raise ValueError("Use a positive cone and keep the aperture inside the housing")
    a, b = 1. + slope*slope, offset + slope*aperture
    return (math.sqrt(b*b + a*(radius*radius - offset*offset - aperture*aperture)) - b) / a


def camera_check(cam, radius, offset):
    import bpy
    check_port(radius, offset)
    if cam.type != "CAMERA" or cam.data.type != "PERSP":
        raise ValueError("Use a perspective camera")
    basis = np.array(cam.matrix_world)[:3,:3]
    if not np.allclose(basis.T @ basis, np.eye(3), atol=1.e-5) or np.linalg.det(basis)<0.:
        raise ValueError("Apply camera scale and remove shear")
    corners = cam.data.view_frame(scene=bpy.context.scene)
    slope = max(math.hypot(p.x, p.y)/abs(p.z) for p in corners)
    dof = cam.data.dof
    pupil = 0.
    if dof.use_dof:
        pupil = cam.data.lens/(2000.*dof.aperture_fstop)*max(1., 1./dof.aperture_ratio)
        focus = dof.focus_distance
        if dof.focus_object:
            target = dof.focus_object.matrix_world.translation
            focus = abs((cam.matrix_world.inverted() @ target).z)
        slope += pupil/max(1.e-6, focus)
    if cam.data.clip_start >= near_limit(slope, pupil, radius, offset):
        raise ValueError("Move the near clip inside the port at every frame corner")


def cut_port(water, cam, radius=.12, offset=.045, segments=128):
    """Add a live air cavity to a local closed mesh. The cutter follows the camera."""
    import bpy
    import bmesh
    camera_check(cam, radius, offset)
    if water.type != "MESH" or not water.data.polygons or segments < 32:
        raise ValueError("Use a closed water mesh and 32 or more segments")
    if water.modifiers.get("Port cavity"):
        raise ValueError("Water already has a Port cavity modifier")
    mesh = bpy.data.meshes.new("Dry housing")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments//2, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    ob = bpy.data.objects.new("Dry housing", mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = cam
    ob.location.z = offset
    ob.display_type = 'WIRE'
    ob.hide_render = True
    mod = water.modifiers.new("Port cavity", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = ob
    return mod


def add_film(camera, material, age, radius=.12, offset=.045, **options):
    """New local still-frame mesh. Call only on a dry, unobstructed port."""
    camera_check(camera, radius, offset)
    return attach(camera, material, shell(age, radius, offset, **options))


def attach(camera, material, data):
    """Add one camera-local shell in a fresh scene."""
    import bpy
    if data is None:
        return None
    v, f, peak = data
    me = bpy.data.meshes.new("Draining water")
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    # Smooth the two optical surfaces while keeping the narrow side wall flat.
    sides = f < len(v)//2
    me.polygons.foreach_set("use_smooth", (sides.all(axis=1) | (~sides).all(axis=1)))
    me.materials.append(material)
    ob = bpy.data.objects.new("Draining water", me)
    bpy.context.collection.objects.link(ob)
    ob.parent = camera
    ob.visible_shadow = False
    ob["peak_mm"] = peak*1000
    return ob
