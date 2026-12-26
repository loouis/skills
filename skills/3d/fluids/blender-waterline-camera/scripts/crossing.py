"""One continuous, original three-second camera move. Metres and seconds, Z up."""
import math
import numpy as np

DURATION = 3.
FPS = 24
LENS = 26.


def surface(x, y, t):
    """Single-valued sea with a diagonal foreground crest moving toward the lens."""
    sin = np.sin
    u = x + .46*t
    v = y + .51*t
    h = .026*sin(3.6*u-4.8*v) + .013*sin(7.1*u+6.3*v+.35)
    h += .005*sin(19*u+13.7*v+.9*sin(9*v))+.003*sin(24*v-21*u+.2)
    h += .0019*sin(44*v+4.2*sin(7*u))+.0009*sin(92*u+55*v+.7)
    h += .0008*sin(79*v-57*u+.6*sin(42*v))
    front = 1.08*x + y + .84*(t-.5) - .186 + .024*sin(6*x+3*t)
    h += .036*np.tanh(6.4*x-.31)*np.exp(-((y-.14-.66*(1.8-t))/.35)**2)
    return h + .143*np.exp(-(front/.255)**2 - (.37*x)**2)


def pose(t):
    """Continuous pupil path in world space. A modest roll settles as the port drains."""
    from math import sin, cos
    x = .037*sin(2.7*t-.68)
    y = -.131+.114*t
    # Gentle changes of velocity at the surface, faster in the middle of the dip.
    z = curve(t, [
        (0., .23, -.04), (.35, .106, -.143), (.5, .095, -.058), (.59, .080, -.43), (.72, -.065, -1.5),
        (1.11, -.52, -.065), (1.32, -.47, .52), (1.67, -.078, .70),
        (1.8, -.020, .33), (1.94, .058, 1.18), (2.41, .297, .08),
        (3., .285, -.055)])
    pitch = math.atan((.035-z)/2.35) + .012*sin(5*t+.2)
    yaw = -.014-.028*sin(2*t-.4)
    roll = .046*sin(3*t-.4)*math.exp(-.48*t)
    forward = np.array([sin(yaw)*cos(pitch), cos(yaw)*cos(pitch), sin(pitch)])
    right = np.array([cos(yaw),-sin(yaw),0.])
    up = np.cross(right,forward)
    result = np.eye(4)
    result[:3,:3] = np.stack((cos(roll)*right+sin(roll)*up, cos(roll)*up-sin(roll)*right, -forward), axis=1)
    result[:3,3] = x,y,z
    return result


def curve(t, keys):
    """Cubic Hermite interpolation of (time, height, speed) knots."""
    for (a, p, v), (b, q, w) in zip(keys, keys[1:]):
        if a <= t <= b:
            x = (t-a)/(b-a)
            return p+(q-p)*x*x*(3-2*x)+(b-a)*x*(1-x)*((1-x)*v-x*w)
    raise ValueError("Use a time in the shot")


def depth(points, t):
    x,y,z = np.moveaxis(points, -1, 0)
    return surface(x,y,t)-z
