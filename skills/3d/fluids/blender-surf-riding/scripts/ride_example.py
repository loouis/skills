"""A short, analytical surf line for the Blender example. Units are metres and seconds."""
import numpy as np
import ride

FPS = 24
LAST = 37
TAKES = {"load": 5, "turn": 18, "release": 33}
FEET = {"Back": (-.343, .006, .14), "Front": (.285, -.006, .56)}
THIGH, SHIN = .446, .435


def bank(x,y):
    """Static curved riding face. No breaking-water simulation needed to study a stance."""
    return .046*y+.242*np.logaddexp(0., (y-.07)/.52)


def rocker(x):
    x = np.asarray(x)
    return .115*(np.maximum(x-.50,0.)/.48)**2 + .040*(np.maximum(-x-.5,0.)/.43)**2


def width(x):
    u = (np.asarray(x)-.02)/.95
    return .247*np.maximum(0.,1.-u*u)**.674*(1.-.12*u)


def floor(x, v):
    return rocker(x)-(.064-.018*(np.asarray(x)/.95)**2)*(1.-.44*np.asarray(v)**2)


def footprint():
    x,v = np.meshgrid(np.linspace(-.53,.53,17),[-.84,-.45,0.,.45,.84])
    return np.column_stack((x.ravel(), (v*width(x)).ravel(), floor(x,v).ravel()))


def pulse(t, centre, length):
    return np.exp(-((t-centre)/length)**2)


def line(s):
    """Eased exit, with an analytic derivative so the nose follows the turn."""
    u = (s-.35)/1.10
    cut = ride.smooth(u)
    rate = 30.*u*u*(1-u)**2/1.10 if 0.<u<1. else 0.
    return [4.15*s,.22+.175*s-1.2*cut], [4.15,.175-1.2*rate]


def solve(t):
    p,v = line(t)
    load = pulse(t,.43,.28)
    turn = pulse(t,.72,.26)
    release = ride.smooth((t-.68)/.75)
    press = np.radians(-3.*pulse(t,.245,.17)+8.5*turn-2.*pulse(t,1.25,.2))
    base, R, levels = ride.seat(p,v,bank,footprint(),press,np.radians(1.35+.65*load))
    pelvis = np.array([-.027-.094*load+.093*release, .070-.109*turn,
                       .772-.175*load-.14*turn+.056*release])
    # Open the chest towards travel and tuck the back knee through the front.
    yaw = .295+.11*load+.15*turn+.25*release
    shoulders = yaw+.22+.19*turn
    axis = lambda a: np.array([np.cos(a),np.sin(a),0.])
    left = axis(yaw)
    across = axis(shoulders)
    low = .50*load+.5*turn
    up = ride.unit([.15+.18*low, .072-.55*low-.18*turn, 1.])
    across = ride.unit(across - up*np.dot(across,up))
    chest = pelvis + .455*up
    joints = dict(Pelvis=pelvis, Chest=chest, Neck=chest+.090*up,
                  Head=chest+.21*up+[.024,-.018,0.])
    for name,(x,y,angle) in FEET.items():
        sign = 1. if name=="Front" else -1.
        hip = pelvis + sign*.108*left
        ankle = np.array([x,y,.085])
        goal = ankle + ([.67,-.74,.24] if sign>0 else [.80,-.72,.13])
        shin = ride.knee(hip,ankle,goal,THIGH,SHIN)
        shoulder = chest + sign*.187*across
        if sign>0:
            a = ride.unit([.74+.18*turn,.12+.33*turn,-.33-.36*release])
            b = ride.unit([.89,-.30-.23*release,-.32+.31*turn+.3*release])
        else:
            a = ride.unit([-.77,-.05-.18*load,-.55+.22*turn-.23*release])
            b = ride.unit([-.24-.5*turn,-.71+.26*turn,-.58+.1*release])
        elbow = shoulder+.312*a
        wrist = elbow+.269*b
        for part,j in zip(("Hip","Knee","Ankle","Shoulder","Elbow","Wrist","Hand"),
                          (hip,shin,ankle,shoulder,elbow,wrist,wrist+.123*b+[0.,0.,-.03])):
            joints[name+part] = j
    # Give the camera its own inertia. Delay the aim as the rider finds the open face.
    lag = ride.smooth((t-.42)/1.03)
    eye = base + [1.36-.68*lag,-4.64-.24*lag,1.13+.10*lag]
    target = base + [.075-.53*lag,.035,.712-.113*low+.056*release]
    return base, R, joints, (left,across,up), (eye,target), levels
