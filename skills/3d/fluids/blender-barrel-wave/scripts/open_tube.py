"""Open the tube so that somebody can ride in it, without touching the simulation.

A barrelling wave from the solver is tall and narrow, and closes soon after the lip lands. Instead of a new run, every point is moved: the lip throws
further (x), the wave stands taller (z), and the crash runs faster along the crest (y), with the round part held open for longer.
A step along the crest is also a step in time (y = V t), so stretching y only slows down or speeds up what the water does there. Nothing is torn or added.

Points are in riding metres: x from the wall (0) to the shore, y along the crest from where the lip lands (+ is still unbroken), z up.
"""
import numpy as np

OPEN = dict(x=1.5, y=1.4, z=1.15, hold=3.0, round=(0.5, 2.4))  # about 3.2 m wide, 3 m high and round until 8.5 m behind the landing, for the default wave


def _table(o):
    a, b = o["round"]
    u = np.arange(-40.0, 40.01, 0.02)
    soft = lambda q: q * q * (3 - 2 * q)
    ramp = lambda v, lo, hi: soft(np.clip((v - lo) / (hi - lo), 0, 1))
    k = o["y"] * (1 + (o["hold"] - 1) * ramp(-u, a - 0.6, a + 0.6) * (1 - ramp(-u, b - 0.7, b + 0.7)))
    Y = np.concatenate([[0.0], np.cumsum((k[1:] + k[:-1]) / 2 * 0.02)])
    return u, Y - np.interp(0, u, Y)


def tube(x, y, z, o=OPEN, sea=5.5, wall=1.0):
    """from the simulated wave to its place in the scene; `sea` = still water level, `wall` = the x that stays where it is"""
    u, Y = _table(o)
    y = np.asarray(y, float)
    far = np.where(np.abs(y) > 40, (y - np.sign(y) * 40) * o["y"], 0)
    return wall + (np.asarray(x, float) - wall) * o["x"], np.interp(y, u, Y) + far, sea + (np.asarray(z, float) - sea) * o["z"]


def back(X, Y, Z, o=OPEN, sea=5.5, wall=1.0):
    """the other way: which water of the simulation stands at a place in the scene (within 40 m of the landing)"""
    u, T = _table(o)
    return wall + (np.asarray(X, float) - wall) / o["x"], np.interp(Y, T, u), sea + (np.asarray(Z, float) - sea) / o["z"]


def speeds(c, V, o=OPEN):
    """How fast the opened wave runs over the sea, given the simulated wave's own speed c towards the shore and the speed V of the landing along the crest."""
    return c * o["x"], V * o["y"]
