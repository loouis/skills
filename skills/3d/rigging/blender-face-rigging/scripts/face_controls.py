"""Small Blender helpers for object-property drivers and relative shape keys.

Use on a working copy. Deltas must be in the mesh's pre-modifier local space.
All shapes use Basis as their relative key. No frame handlers are installed.
"""
import math

import bpy
import numpy as np


def path(name):
    return '["' + bpy.utils.escape_identifier(name) + '"]'


def slider(control, name, initial=0.0, description=""):
    """Add a distinct float property for a normalized action."""
    if not isinstance(control, bpy.types.Object):
        raise TypeError("control must be a Blender object")
    if name in control:
        raise ValueError(f"Control already exists: {name}")
    if not 0 <= initial <= 1:
        raise ValueError("Choose a value within [0, 1]")
    control[name] = float(initial)
    control.id_properties_ui(name).update(
        min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=float(initial),
        description=description
    )


def existing_driver(owner, prop, index=0):
    """Inspect an FCurve without touching its expression."""
    animation = owner.id_data.animation_data
    if not animation:
        return None
    return animation.drivers.find(owner.path_from_id(prop), index=index)


def _curves(animation):
    """Conservatively include channels in the active action and NLA strips."""
    def strips(seq):
        for strip in seq:
            if getattr(strip, "action", None):
                yield strip.action
            if getattr(strip, "strips", None):
                yield from strips(strip.strips)
    actions = [animation.action] if animation.action else []
    for track in animation.nla_tracks:
        actions.extend(strips(track.strips))
    for action in actions:
        if hasattr(action, "layers"):
            for layer in action.layers:
                for strip in layer.strips:
                    for bag in getattr(strip, "channelbags", ()):
                        yield from bag.fcurves
        else:
            yield from action.fcurves


def _expression(control, channels, response):
    if not isinstance(control, bpy.types.Object):
        raise TypeError("control must be a Blender object")
    if isinstance(channels, str):
        channels = (channels,)
    channels = tuple(channels)
    if len(set(channels)) != len(channels) or len(channels) not in (1, 2):
        raise ValueError("Provide one or two distinct control names")
    for channel in channels:
        if not isinstance(control.get(channel), (int, float)) or not math.isfinite(control[channel]):
            raise ValueError(f"Missing or non-numeric control: {channel}")
    t = "min(max(u,0.),1.)"
    if len(channels) == 2:
        t = "(" + t + "*min(max(v,0.),1.))"
    expressions = {
        "linear": t,
        "smooth": f"{t}*{t}*(3.-2.*{t})",
        "middle": f"4.*{t}*(1.-{t})",
        "reverse": f"1.-{t}",
    }
    if response not in expressions:
        raise ValueError(f"Unknown response: {response}")
    return channels, expressions[response]


def bind(owner, prop, control, channels, response="linear", index=None, *, scale=1., bias=0.):
    """Drive an unused scalar or array component. Refuse driver and key conflicts."""
    channels, expression = _expression(control, channels, response)
    if not math.isfinite(scale) or not math.isfinite(bias):
        raise ValueError("Driver output must use finite scale and bias")
    if scale != 1. or bias != 0.:
        expression = f"{float(bias)!r}+({float(scale)!r})*({expression})"
    if len(expression) > 255:
        raise ValueError("Keep the driver expression short")
    i = 0 if index is None else index
    data_path = owner.path_from_id(prop)
    if existing_driver(owner, prop, i) is not None:
        raise ValueError(f"Driver already exists: {data_path}[{i}]")
    animation = owner.id_data.animation_data
    if animation and any(fc.data_path == data_path and fc.array_index == i
                         for fc in _curves(animation)):
        raise ValueError(f"Keyed channel already exists: {data_path}[{i}]")
    value = getattr(owner, prop)
    if index is None and not isinstance(value, (float, int)):
        raise TypeError("Choose the component index of the array")
    if index is not None and not 0 <= i < len(value):
        raise ValueError("Component index out of bounds")
    args = (prop,) if index is None else (prop, i)
    fc = owner.driver_add(*args)
    try:
        driver = fc.driver
        driver.type = 'SCRIPTED'
        for symbol, key in zip(("u", "v"), channels):
            var = driver.variables.new()
            var.name = symbol
            var.type = 'SINGLE_PROP'
            var.targets[0].id = control
            var.targets[0].data_path = path(key)
        driver.expression = expression
        if driver.expression != expression:
            raise ValueError('Blender truncated the driver expression')
    except Exception:
        owner.driver_remove(*args)
        raise
    return fc


def basis_coords(obj):
    keys = obj.data.shape_keys
    points = keys.reference_key.data if keys else obj.data.vertices
    result = np.empty(3 * len(points), dtype=np.float32)
    points.foreach_get("co", result)
    return result.reshape(-1, 3)


def relative_delta(obj, label, delta, control, channels, response="linear"):
    """Add Basis + delta, even when the rig is currently posed."""
    if obj.type != 'MESH' or obj.mode != 'OBJECT' or obj.data.users != 1:
        raise ValueError("Use a single-user mesh in Object Mode")
    keys = obj.data.shape_keys
    if keys and (not keys.use_relative or keys.key_blocks.get(label)):
        raise ValueError("Use a new name on a relative shape library")
    if not label or label == "Basis":
        raise ValueError("Give the correction a distinct name")
    channels, _ = _expression(control, channels, response)
    base = basis_coords(obj)
    delta = np.asarray(delta, dtype=np.float32)
    if delta.shape != base.shape or not np.isfinite(delta).all():
        raise ValueError("Supply one finite XYZ displacement per basis vertex")
    positions = base + delta
    if not np.isfinite(positions).all():
        raise ValueError("Displacement exceeds the mesh coordinate range")
    created = None
    if not keys:
        created = obj.shape_key_add(name="Basis", from_mix=False)
    new = obj.shape_key_add(name=label, from_mix=False)
    try:
        if new.name != label:
            raise ValueError("Blender renamed this key. Choose a shorter unique label.")
        new.relative_key = obj.data.shape_keys.reference_key
        new.data.foreach_set("co", np.ascontiguousarray(positions).ravel())
        bind(new, "value", control, channels, response)
    except Exception:
        obj.shape_key_remove(new)
        if created:
            obj.shape_key_remove(created)
        raise
    return new


def rest_vectors(obj, name="Model rest"):
    """Capture the undeformed coordinates once as a named shader attribute."""
    if obj.type != "MESH" or obj.mode != "OBJECT" or obj.data.users != 1:
        raise ValueError("Use a single-user mesh in Object Mode")
    if not name or obj.data.attributes.get(name):
        raise ValueError("Use a new name for the rest position")
    positions = basis_coords(obj)
    if not positions.size or not np.isfinite(positions).all():
        raise ValueError("Expected a finite rest mesh")
    field = obj.data.attributes.new(name, "FLOAT_VECTOR", "POINT")
    try:
        if field.name != name:
            raise ValueError("Choose a shorter unique attribute name")
        field.data.foreach_set("vector", positions.ravel())
    except Exception:
        obj.data.attributes.remove(field)
        raise
    return field
