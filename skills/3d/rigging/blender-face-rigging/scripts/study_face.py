"""Build a small original sea dragon using only editable Blender objects."""
import numpy as np
from math import pi
from face_controls import bind, slider, relative_delta, basis_coords
from study_mesh import clay, sphere, patch, sweep, empty



def aim_disk(name, pivot, mat, angle, radius, offset=(0., 0.)):
    az, el = np.meshgrid(np.linspace(0, 2*pi, 64, endpoint=False),
                         np.linspace(.0001, angle, 25))
    points = np.stack([np.cos(az)*np.sin(el), -np.cos(el), np.sin(az)*np.sin(el)], -1)
    x, z = offset
    h, v = np.cos(x), np.sin(x)
    a, b = np.cos(z), np.sin(z)
    rotation = np.array([[h, v, 0], [-v*a, h*a, b], [v*b, -h*b, a]])
    return patch(name, pivot, mat, (points @ rotation.T)*radius, wrap=True, reverse=True)


def eyelid(center, side, is_upper, head, ctl, mat):
    """Spherical strip. The midpoint corrects the chord cut by a linear shape key."""
    lon, row = np.meshgrid(np.linspace(-pi/2+.001, pi/2-.001, 85),
                           np.linspace(0., 1., 33))
    c = np.cos(lon)
    sign = 1 if is_upper else -1

    def arc(blink, cheek):
        stop = .125 + .12*c**2 + .05*side*np.sin(lon)
        start = (.90 - .13*side*np.sin(lon) if is_upper else
                 -.80 + .13*side*np.sin(lon) + .29*cheek)
        rim = start*(1-blink) + (stop-sign*.037)*blink
        angle = rim + row*(sign*2.36-rim)
        # The rounded leading edge is part of the surface, with no separate bright trim.
        r = (.468 if is_upper else .458) + .012*np.exp(-((row-.066)/.067)**2)
        # Roll the front edge back to the globe, including the two corners.
        arc_t = np.linspace(0., pi/2, 6, endpoint=False)[:, None]
        edge_r = .424+(r[:1]-.424)*np.sin(arc_t)
        edge_theta = rim[:1]+sign*.055*(1-np.sin(arc_t))
        edge = np.stack([edge_r*np.sin(lon[:1]), -edge_r*c[:1]*np.cos(edge_theta),
                         edge_r*c[:1]*np.sin(edge_theta)], -1)
        shell = np.stack([r*np.sin(lon), -r*c*np.cos(angle), r*c*np.sin(angle)], -1)
        return np.concatenate([edge, shell], axis=0)+center

    p, q = arc(0, 0), arc(1, 0)
    suffix = "L" if side < 0 else "R"
    label = ("Upper " if is_upper else "Lower ") + suffix
    obj = patch(label, head, mat, p, reverse=not is_upper)

    def add(title, xyz, channel, response='linear'):
        relative_delta(obj, title, xyz.reshape(-1, 3), ctl, channel, response)

    add("Close", q-p, "Blink")
    add("Arc support", arc(.5, 0)-(p+q)*.5, "Blink", "middle")
    if not is_upper:
        lift = arc(0, 1)-p
        add("Cheek lift", lift, "Smile")
        add("Release at closure", -lift, ("Smile", "Blink"))
    return obj


def eye_set(side, head, ctl, m):
    label = 'L' if side < 0 else 'R'
    at = np.array([side*.60, -.961, .28])
    pivot = empty("Aim "+label, head, at)
    bind(pivot, 'rotation_euler', ctl, 'Look', index=2, scale=.46, bias=-.14*side-.06)
    bind(pivot, 'rotation_euler', ctl, 'Smile', index=0, scale=-.085, bias=-.005)
    ball = sphere("White "+label, pivot, m["eye"], (0, 0, 0), (.430,)*3, 80, 56)
    ring = aim_disk("Iris rim "+label, pivot, m["ink"], .746, .432)
    iris = aim_disk("Amber "+label, pivot, m["iris"], .690, .434)
    pupil = aim_disk("Pupil "+label, pivot, m["ink"], .531, .436)
    glint = aim_disk("Spark "+label, pivot, m["light"], .128, .438, (-.25, .30))
    dot = aim_disk("Glint "+label, pivot, m["light"], .056, .439, (.22, .12))
    lids = [eyelid(at, side, b, head, ctl, m["skin" if b else "mint"]) for b in (True, False)]
    t = np.linspace(0, 1, 42)
    points = np.stack([side*(.32+.60*t), -.999+.307*t-.01*np.sin(pi*t),
                       .815+.104*np.sin(pi*t)+.025*t], -1)
    brow = sweep("Brow "+label, head, m["brow"], points,
                 .064*np.sin(pi*t)**.38+.0001, .94)
    pc = basis_coords(brow)
    x = np.abs(pc[:, 0])
    inner = np.exp(-((x-.36)/.33)**2)
    relative_delta(brow, "Lift", np.stack((0*x, .093*inner, .14*inner), -1), ctl, 'Lift')
    relative_delta(brow, "Crinkle", np.stack((side*.022*inner, -.045*inner,
                                            -.092+.055*inner), -1), ctl, 'Smile')
    return ([o.name for o in (ball, ring, iris, pupil, glint, dot)], [lid.name for lid in lids])


def mouth(head, ctl, m):
    """Recessed mouth patch with a rolling vermilion border, seated on the snout."""
    jaw = empty("Jaw hinge", head, (0, -.28, -.28))
    bind(jaw, 'rotation_euler', ctl, "Open", index=0, scale=.29)
    # A recessed tongue travels on the hinge. The lower lip occludes it on closure.
    sphere("Chin", jaw, m["mint"], (0, -.407, -.364), (.651, .35, .33))
    def tongue_root(points):
        points[:, 1] += 3.5*np.maximum(0., .37-points[:, 2])**2
        return points

    sphere("Tongue", jaw, m["tongue"], (0, -1.069, -.415),
           (.365, .061, .182), 72, 40, form=tongue_root)
    lon, row = np.meshgrid(np.linspace(-pi/2, pi/2, 101), np.linspace(0., 1., 33))

    def rail(u, smile, opened):
        w = .691+.15*smile
        upper = -.511+.085*smile+(.097+.113*smile)*u*u
        lower = upper - (.011+.086*smile+.367*opened)*np.maximum(0., 1-u*u)**.67
        return w, upper, lower

    def lip(smile, opened):
        u = np.sin(lon)
        w, _, floor = rail(u, smile, opened)
        x = (w+.115*np.sin(row*pi))*u*(1.-row**2)**.49
        z = floor+row**1.35*(-1.008-.153*opened-floor)
        y = (-1.517+.53*x*x+.158*opened*(1-u*u)-.07*np.sin(row*pi)
             +.715*row**4.6+.43*u**6*(1-row))
        return np.stack((x, y, z), -1)

    def bowl(smile, opened):
        u = np.sin(lon)
        w, upper, floor = rail(u, smile, opened)
        z = (floor-.12)*(1-row)+(upper+.08)*row
        y = -1.269+.55*(w*u)**2+.196*opened*(1.-row)*(1-u*u)
        return np.stack((w*u, y, z), -1)

    for pat, title, material in ((bowl, "Mouth", "soft"), (lip, "Lip", "mint")):
        a, b, c, d = (pat(i, j) for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)))
        obj = patch(title, head, m[material], a, reverse=pat is lip)
        for key, delta, channels in (
                ("Spread", b-a, "Smile"), ("Drop", c-a, "Open"),
                ("Corner follow", d-c-b+a, ("Smile", "Open"))):
            if np.max(np.abs(delta)) > .00001:
                relative_delta(obj, key, delta.reshape(-1, 3), ctl, channels)
    for sign in (-1, 1):
        def taper(p):
            p[:, :2] *= (.82+.17*p[:, 2])[:, None]
            return p
        suffix = "L" if sign < 0 else "R"
        sphere("Fang "+suffix, head, m["eye"], (sign*.418, -1.344, -.437),
               (.125, .078, .161), form=taper)
    return jaw


def build():
    palette = {
        'skin': '51B699', 'mint': '79C7A0', 'light': 'FFF7DC', 'eye': 'FFF3DE',
        'iris': '91492F', 'ink': '211731', 'brow': '14534E', 'soft': '481C34',
        'tongue': 'ED7762', 'petal': 'FF723E', 'horn': 'FFBE4B', 'cream': 'F8D98A',
        'dot': 'FA9254', 'nostril': '1D665C', 'bib': '255457'
    }
    m = {name: clay(name.title(), code) for name, code in palette.items()
         if name not in ('eye', 'light', 'ink', 'iris')}
    for name in ('eye', 'light', 'ink', 'iris'):
        m[name] = clay(name.title(), palette[name], .31, 0., 1.2 if name == 'light' else .02)
    ctl = empty("Controls")
    controls = {'Blink': 'Close both lids', 'Smile': 'Lift cheeks and spread the mouth',
                'Open': 'Rotate the jaw and release the lower lip',
                'Lift': 'Raise the inner ends of both brows',
                'Look': 'Aim the eyes to screen right', 'Turn': 'Follow with the head'}
    for prop, desc in controls.items():
        slider(ctl, prop, description=desc)
    head = empty("Head")
    bind(head, 'rotation_euler', ctl, 'Turn', index=2, scale=.134, bias=-.049)
    bind(head, 'rotation_euler', ctl, 'Open', index=0, scale=-.117, bias=.018)
    bind(head, 'rotation_euler', ctl, 'Turn', index=1, scale=.098, bias=-.034)
    bind(head, 'location', ctl, 'Smile', index=2, scale=.068)
    sphere("Skull", head, m["skin"], (0, 0, .12), (1.40, 1.05, 1.24), 96, 64)
    targets = []
    for sign in (-1, 1):
        label = 'L' if sign < 0 else 'R'
        # Rounded triangular horns and two pairs of ear fins.
        t = np.linspace(0, 1, 40)
        arc = np.stack((sign*(.76+.32*t-.23*t*t), -.08+.13*t,
                        .97+.78*t-.09*t*t), axis=1)
        sweep("Horn "+label, head, m['horn'], arc, .242*(1-t)**.61+.001, 1, 48)
        for j in range(2):
            arc = np.stack((sign*(1.04+(.89-.11*j)*t), .12+.088*t,
                            .31-.32*j+(.55-.48*j)*t*t-.076*np.sin(pi*t)), axis=1)
            sweep("Fin "+label+str(j), head, m['petal' if j else 'horn'],
                  arc, .29*np.sin(t*pi)**.65+.001, .48, 32)
        cheek = sphere("Cheek "+label, head, m["skin"], (sign*.763, -.701, -.207),
                       (.58, .482, .548), 72, 42)
        xyz = basis_coords(cheek)
        lift = np.exp(-((xyz[:, 2]+.17)/.39)**2)
        relative_delta(cheek, 'Lift', np.stack((sign*.025*lift, -.046*lift, .108*lift), -1),
                       ctl, 'Smile')
        for j, (x, z, r) in enumerate(((1.004, -.18, .054), (1.135, -.234, .04),
                                        (1.008, -.315, .036))):
            y = -.701-.482*np.sqrt(1-((x-.763)/.58)**2-((z+.207)/.51)**2)
            dot = sphere("Spot "+label+str(j), head, m["dot"], (sign*x, y, z),
                         (r, .022, r), 24, 16)
            relative_delta(dot, 'Follow', np.broadcast_to(
                [sign*.025, -.046, .108], basis_coords(dot).shape), ctl, "Smile")
        targets.append(eye_set(sign, head, ctl, m))
    mouth(head, ctl, m)
    snout = sphere("Snout", head, m["mint"], (0, -1.107, -.214), (.843, .459, .344), 92, 52)
    xyz = basis_coords(snout)
    fac = np.exp(-((xyz[:, 2]+.431)/.235)**2)
    relative_delta(snout, 'Grin', np.stack((.21*xyz[:, 0]*fac, -.016*fac,
                   fac*(.062+.059*xyz[:, 0]**2)), -1), ctl, 'Smile')
    for sign in (-1, 1):
        label = 'L' if sign < 0 else 'R'
        sphere("Nostril "+label, head, m["nostril"], (sign*.252, -1.530, -.138),
               (.061, .029, .045), 36, 22)
    for i, (x, z, r) in enumerate(((0, 1.05, .085), (-.15, .96, .049), (.15, .96, .049))):
        y = -1.05*np.sqrt(1-(x/1.40)**2-((z-.12)/1.24)**2)
        sphere("Scale "+str(i), head, m["mint"], (x, y, z), (r, .055, r), 32, 20)
    sphere("Shoulders", None, m["skin"], (0, .15, -2.15), (1.42, 1.03, 1.58), 80, 44)
    sphere("Chest", None, m["cream"], (0, -.63, -2.15), (.867, .42, 1.40))
    for j in range(3):
        sphere("Plate "+str(j), None, m["horn" if j == 0 else "cream"],
               (0, -.632, -1.17-.284*j), (.739+.081*j, .372+.048*j, .235))
    return ctl, targets
