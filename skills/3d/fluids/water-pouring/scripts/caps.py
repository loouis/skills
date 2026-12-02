"""Resting surface bubbles, rupture and occasional ballistic drops. Units mm/s."""

import numpy as np
from pour import ease, skin, UNIT, G

# x and y fractions of the inner half-width, contact delay relative to
# last arrival, hold in seconds, radius in mm, bead release speed in mm/s.
EVENTS = [
    (-0.45, 0.32, 0.30, 0.60, 2.10, 146),
    (-0.30, -0.29, 0.39, 0.79, 1.62, 0),
    (-0.22, 0.03, 0.44, 1.31, 1.90, 193),
    (0.14, -0.40, 0.18, 0.13, 1.12, 0),
    (0.42, 0.15, 0.25, 0.24, 1.42, 0),
]


def split_edges(points, faces, unique, indices, mid, flag):
    """Split selected shared edges once, preserving winding and neighbouring faces."""
    mp = np.full(len(unique), -1, "i4")
    mp[flag] = len(points) + np.arange(flag.sum())
    mids = mp[indices].reshape(-1, 3)
    marks = mids >= 0
    bits = marks @ np.array([1, 2, 4])
    new = [faces[bits == 0]]
    for code in [1, 2, 4, 3, 6, 5, 7]:
        keep = bits == code
        if not np.any(keep):
            continue
        order = {1: 0, 2: 1, 4: 2, 3: 0, 6: 1, 5: 2, 7: 0}[code]
        a, b, c = np.roll(faces[keep], -order, axis=1).T
        ab, bc, ca = np.roll(mids[keep], -order, axis=1).T
        if code in (1, 2, 4):
            tri = [(a, ab, c), (ab, b, c)]
        elif code in (3, 6, 5):
            tri = [(ab, b, bc), (a, ab, c), (ab, bc, c)]
        else:
            tri = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        new.extend(np.column_stack(t) for t in tri)
    points = np.vstack((points, mid[flag]))
    faces = np.vstack(new).astype("i4")
    return points, faces


def film_material():
    """Incoherent thin film, matching media on either side. Reflection from
    both faces sums to 2F/(1+F); the remaining light transmits undeviated.
    This avoids numerically coincident refractive shells in Cycles."""
    import bpy

    mat = bpy.data.materials.new("Water | two-sided draining film")
    mat.use_nodes = True
    tree = mat.node_tree
    add = tree.nodes.new
    connect = tree.links.new
    surface = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    # Schlick approximation treats rays from either side as incident from air.
    layer = add("ShaderNodeLayerWeight")
    layer.inputs["Blend"].default_value = 0.5

    def op(kind, a, b):
        node = add("ShaderNodeMath")
        node.operation = kind
        for i, value in enumerate((a, b)):
            if isinstance(value, float):
                node.inputs[i].default_value = value
            else:
                connect(value, node.inputs[i])
        return node.outputs[0]

    f = op(
        "ADD",
        op("MULTIPLY", op("POWER", layer.outputs["Facing"], 5.0), 0.97963),
        0.02037,
    )
    response = op("DIVIDE", op("MULTIPLY", 2.0, f), op("ADD", 1.0, f))
    mirror = add("ShaderNodeBsdfAnisotropic")
    mirror.inputs["Color"].default_value = (1, 1, 1, 1)
    mirror.inputs["Roughness"].default_value = 0.009
    clear = add("ShaderNodeBsdfTransparent")
    mix = add("ShaderNodeMixShader")
    connect(response, mix.inputs[0])
    connect(clear.outputs[0], mix.inputs[1])
    connect(mirror.outputs[0], mix.inputs[2])
    connect(mix.outputs[0], surface.inputs["Surface"])
    return mat


def refine(v, f, centers):
    """Resolve the collar without crossing a second horizontal water plane."""
    for _ in range(6):
        edges = np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], axis=1).reshape(
            -1, 2
        )
        key = edges.min(1).astype("i8") * len(v) + edges.max(1)
        unique, index = np.unique(key, return_inverse=True)
        pair = np.c_[unique // len(v), unique % len(v)]
        a, b = v[pair[:, 0]], v[pair[:, 1]]
        mid = (a + b) * 0.5
        length = np.linalg.norm(a - b, axis=1)
        split = np.zeros(len(mid), bool)
        for pos, r in centers:
            d = np.linalg.norm(mid[:, :2] - pos, axis=1) / r
            step = np.where(d < 1.35, 0.075, 0.21) * r
            split |= (d < 3.2 + 0.6 * length / r) & (length > step)
        if not split.any():
            break
        v, f = split_edges(v, f, pair, index, mid, split)
    return v, f


def events(p, t):
    for i, (x, y, delay, hold, r, vz) in enumerate(EVENTS):
        age = t - p.last - delay
        if -0.53 < age < hold + 0.14:
            drift = np.array([0.13 * np.sin(i), 1.1 * np.cos(i * 2)])
            xy = np.array([x, y]) * p.cfg.radius + drift * ease(age / hold)
            yield i, xy, age, hold, r, vz


def burst(delta, r, b, vz):
    """Surface offsets and optional (relative position, radius) of a bead."""
    rho = np.linalg.norm(delta, axis=1) / r
    d = rho - 0.9 - 93 * b
    wave = (
        0.12
        * r
        * np.cos(3.75 * d)
        * np.exp(-((d / 1.7) ** 2) - 25 * b)
        * ease(b / 0.006)
    )
    dz = wave + (1.05 if vz else 0.43) * r * np.exp(
        -(((b - 0.013) / 0.006) ** 2) - (rho / 0.27) ** 2
    )
    drop = None
    u = b - 0.014
    if vz and u >= 0:
        high = vz > 170
        z0, bead = (0.95, 0.135) if high else (0.66, 0.12)
        velocity = np.array([14, -34]) if high else np.array([-11, 46])
        flight = (vz + np.sqrt(vz**2 + 2 * G * z0)) / G
        if u < flight:
            z = z0 + vz * u - G * u * u / 2
            drop = (np.r_[velocity * u, z], bead * ease(u / 0.0024) * ease(z / 0.2))
        else:
            lag = u - flight
            dist = np.linalg.norm(delta - velocity * flight, axis=1)
            ring = dist - 0.2 - 127 * lag
            dent = np.exp(-((dist / 0.38) ** 2) - (lag / 0.008) ** 2)
            dz += (
                bead
                * ease(lag / 0.003)
                * np.exp(-25 * lag)
                * (
                    1.8 * np.cos(4.2 * ring) * np.exp(-((ring / 1.05) ** 2))
                    - 1.2 * dent
                )
            )
    return dz * ease((0.14 - b) / 0.04), drop


def decorate(p, t, surface, unit):
    """Return edited free surface, thin roofs, carrier vertices and jet drops.

    Selected carriers have their own paths and travel into the same pocket
    as the film. Ordinary subpixel bubbles are handled by Pour.air.
    """
    active = list(events(p, t))
    if not active or surface is None:
        return surface, [], [], []
    v, f = surface
    upper = [(xy, r) for _, xy, age, _, r, _ in active if age >= 0]
    if upper:
        v, f = refine(v, f, upper)
    roofs, carriers, drops = [], [], []
    for i, xy, age, hold, r, vz in active:

        def height(xy):
            return p.level(t) + p.waves(xy[..., 0], xy[..., 1], t)

        if age < 0:
            # Match the exact lower half-pocket at contact. Compress the
            # upper hemisphere during the last 22 ms, leaving a draining film.
            life = age + 0.53
            move = ease(life / 0.50)
            path = np.array([0.0, p.y(p.level(t))]) * (1 - move) + xy * move
            gap = min(0.68 * p.level(t), 25 + 15 * np.sin(np.pi * life / 0.53)) * ease(
                -age / 0.36
            )
            w = ease(1 + age / 0.022)
            R = 0.74 * r * ease(life / 0.04)
            loc = path + R * unit[:, :2]
            z = (1 - w) * R * (unit[:, 2] - 1) + w * R * 1.45 * np.minimum(
                unit[:, 2], 0
            )
            carriers.append(np.c_[loc, height(loc) - gap + z - 0.009])
            continue

        spread = ease(age / 0.035)
        R = r * (0.74 + 0.26 * spread)
        delta = v[:, :2] - xy
        d = np.linalg.norm(delta, axis=1) / R
        b = age - hold
        collapse = np.exp(-max(b - 0.004, 0) / 0.011) * ease((0.11 - b) / 0.03)
        collar = 0.25 * spread
        pocket = (1.45 - 0.28 * spread) * np.sqrt(np.maximum(0, 1 - d * d))
        dz = R * (collar * np.exp(-2.1 * np.maximum(0, d - 1)) - pocket)
        v[:, 2] += dz * collapse * ease((1.74 - d) / 0.68)
        if b >= 0:
            displacement, drop = burst(delta, R, b, vz)
            # Dissipate the small ripple before it reaches the locked
            # three-medium contact line on the wall.
            wall = p.cfg.radius - np.linalg.norm(v[:, :2], p.cfg.exponent, axis=1)
            v[:, 2] += displacement * ease((wall - 0.02) / 3.0)
            if drop is not None and drop[1] > 0.001:
                dxyz, rad = drop
                drops.append(np.r_[xy, height(xy)] + dxyz + unit * rad)
        if b >= 0.007:
            continue

        # A low spherical film retracts off-center, pinned at the collar.
        rise = 0.015 + (0.32 + 0.13 * ease((r - 1) / 1.1)) * spread
        sphere = (1 + rise**2) / (2 * rise)
        opened = ease(b / 0.007)
        u = np.linspace(1.018, max(0.0001, opened), 18)[:, None, None]
        offset = 0.22 * np.array([np.cos(i), np.sin(i)])
        pos = u * UNIT[None, :, :] + offset * (1.018 - u) * ease(opened / 0.12)
        z = np.sqrt(np.maximum(0, sphere**2 - (pos**2).sum(-1))) - (sphere - rise)
        pos = xy + R * pos
        z = height(pos) + R * (collar * collapse + z)
        roofs.append(skin(np.dstack([pos, z]), top=b <= 0))
    return (v, f), roofs, carriers, drops
