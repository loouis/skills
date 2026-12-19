"""Propose placements from geometry, then accept explicit role and front-view corrections.

This deliberately supports a small class of neutral heads. No network, classifier or
name-based lookup. L and R mean screen left and right in the survey.
"""
from collections import defaultdict
from itertools import combinations
import numpy as np
from face_input import signature

SIDES = (("L", -1), ("R", 1))


def openings(part):
    """Return simple boundary rings. Keep their vertex order on triangular or quad meshes."""
    t = part.triangles()
    edges = np.sort(np.vstack((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]])), axis=1)
    edge, count = np.unique(edges, axis=0, return_counts=True)
    if (count > 2).any():
        raise ValueError("Non-manifold surface. Repair the head on a separate copy.")
    links = defaultdict(list)
    for a, b in edge[count == 1]:
        links[int(a)].append(int(b))
        links[int(b)].append(int(a))
    left = set(links)
    while left:
        start = min(left)
        ring, cur = [], start
        while cur in left:
            if len(links[cur]) != 2:
                raise ValueError("Branching surface boundary. Weld split seams before fitting.")
            left.remove(cur)
            ring.append(cur)
            cur = next((n for n in links[cur] if n in left), start)
        if start not in links[ring[-1]]:
            raise ValueError("Broken surface boundary.")
        yield np.asarray(ring, dtype=int)


def mouth(head, eye_z, guide):
    options = []
    for ring in openings(head):
        p = head.p[ring]
        x, y, z = p.mean(0)
        width, depth, height = np.ptp(p, axis=0)
        if (len(p) >= 20 and y < -.1 and abs(x) < .28 and .12 < width < 1.55
                and .008 < height < .72 * width and z < eye_z - .08):
            options.append(ring)
    if "lip_seed" in guide:
        seed = guide["lip_seed"]
        if type(seed) is not int or seed < 0:
            raise ValueError("lip_seed must be a non-negative vertex index.")
        options = [r for r in options if seed in r]
    if len(options) != 1:
        raise ValueError("Need one horizontal open lip loop. Check the face mesh and lip_seed.")
    return options[0]


def pair(parts, overrides):
    eyes = []
    for key, obj in parts.items():
        x, y, z = obj.c
        if y > -.15 or abs(x) > .84 or abs(x) < .08 or obj.size.min() < .09 or obj.size.max() > .93:
            continue
        radius = np.mean(obj.size) / 2
        error = np.abs(np.linalg.norm(obj.p - obj.c, axis=1) / radius - 1.)
        if error.max() < .069 and len(obj.p) >= 32:
            eyes.append(key)
    options = []
    for i, j in combinations(eyes, 2):
        if parts[i].c[0] > parts[j].c[0]:
            i, j = j, i
        a, b = parts[i], parts[j]
        distance = b.c[0] - a.c[0]
        if not a.c[0] < 0 < b.c[0] or distance < .95 * max(a.size[0], b.size[0]):
            continue
        if overrides.get('eye.L', i) != i or overrides.get('eye.R', j) != j:
            continue
        symmetry = np.linalg.norm(a.c * [-1, 1, 1] - b.c) + np.linalg.norm(a.size-b.size)
        if symmetry < distance * .32:
            options.append((float(symmetry - .2 * distance - .7 * a.size[0]), i, j))
    options.sort()
    if not options or (len(options) > 1 and options[1][0]-options[0][0] < .045):
        raise ValueError("Choose an unambiguous pair of separate round eyeballs in the role guide.")
    return options[0][1:]


def solve(parts, skull, guide):
    override = guide.get("roles", {})
    if not isinstance(override,dict) or not isinstance(guide.get('points',{}),dict):
        raise ValueError("Expected mappings for roles and points.")
    if 'head' in override:
        raise ValueError("Set head at the top level of the guide.")
    roles = {"head": skull}
    head = parts[skull]
    marks = {}
    methods = {}
    def mark(name, xyz, method):
        marks[name] = np.asarray(xyz, dtype=float)
        methods[name] = method
    def choose(role, options, required=True):
        key = override.get(role)
        if role in override and key is None and not required:
            return None
        if key is None and options:
            key = min(options)[-1]
        if key is None and not required:
            return None
        if key not in parts or key in roles.values():
            raise ValueError(f"Choose a distinct mesh for {role} in the role guide.")
        roles[role] = key
        return parts[key]

    ids = pair(parts, override)
    for (side, sign), key in zip(SIDES, ids):
        roles['eye.'+side] = key
    balls = [parts[k] for k in ids]
    eye_z = np.mean([q.c[2] for q in balls])
    ring = mouth(head, eye_z, guide)
    rim = head.p[ring]
    lo, hi = rim.min(axis=0), rim.max(axis=0)
    mx = (lo[0]+hi[0])*.5
    mz = (lo[2]+hi[2])*.5
    width = hi[0] - lo[0]
    span = balls[1].c[0]-balls[0].c[0]
    gap = eye_z-mz
    if gap < .19*span or abs(mx) > .24*span:
        raise ValueError("The proposed eye and mouth axes disagree. Recheck the head orientation.")
    for axis, sign, name in [(0, -1, 'corner.L'), (0, 1, 'corner.R'),
                             (2, 1, 'upperLip'), (2, -1, 'lowerLip')]:
        cost = sign*rim[:, axis]
        if axis == 2:
            cost = cost - .5 * abs(rim[:, 0]-mx)
        mark(name, rim[np.argmax(cost)], 'lip boundary')
    nose = choose("nose", [(abs(p.c[0]-mx)+abs(p.c[2]-(eye_z-.52*gap))+.1*p.c[1], k)
                 for k, p in parts.items() if k not in roles.values() and
                 abs(p.c[0]-mx)<.19*span and mz+.15*gap<p.c[2]<eye_z+.13*gap and
                 p.c[1]<-.28 and .055*span<p.size[0]<.75*span], required=False)
    if nose:
        mark("nose", nose.p[nose.p[:, 1].argmin()], 'frontmost nose point')
    else:
        mark("nose", head.front(mx, eye_z-.54*gap), 'inspect integrated nose')
    mark('chin', head.front(mx, max(head.lo[2]+.16*gap, lo[2]-.49*gap)), 'surface ray')
    mark('bridge', head.front(mx, eye_z+.06*gap), 'surface ray')
    for (side, sign), eye in zip(SIDES, balls):
        x, y, z = eye.c
        r = eye.size.mean() / 2
        mark('eye.'+side, eye.c, 'globe centre')
        if r < .06 or r > .48:
            raise ValueError('Implausible globe radius.')
        inside = []
        for k, item in parts.items():
            if k in roles.values() or item.size.max() > 1.8*r or item.c[1] >= y-.32*r:
                continue
            d = np.linalg.norm(item.p-eye.c, axis=1)/r
            if np.quantile(abs(d-1.), .99) < .079:
                inside.append(k)
        role = 'inlays.'+side
        group = override.get(role, sorted(inside))
        if not isinstance(group, list) or any(k not in inside for k in group) or len(set(group))!=len(group):
            raise ValueError('A pupil, glint or iris is away from its sphere. Inspect the eye pieces.')
        if set(group)!=set(inside):
            raise ValueError("Review every patch on the globe. A partial binding can detach an eye mark.")
        roles[role] = group
        mark("lidTop."+side, eye.c+[0, -.6*r, .8*r], 'sphere guide')
        mark("lidBottom."+side, eye.c+[0, -.6*r, -.8*r], 'sphere guide')
        brow = choose("brow."+side, [(abs(o.c[0]-x)+abs(o.c[2]-(z+1.55*r)), k)
                     for k,o in parts.items() if k not in roles.values() and o.c[0]*sign>0
                     and o.c[1]<-.19 and abs(o.c[0]-x)<r*1.4 and r*.8 < o.c[2]-z < 3.65*r
                     and .62*r<o.size[0]<3.55*r and o.size[0]>1.5*o.size[2]], required=False)
        at = brow.c if brow else head.front(x, z+1.36*r)
        mark('brow.'+side, at, 'mesh centre' if brow else 'inspect integrated brow')
        mark('forehead.'+side, head.front(.76*at[0], .63*at[2]+.37*head.hi[2]), 'surface ray')
        mark('cheek.'+side, head.front(x+.47*r*sign, mz+.39*gap), 'surface ray')
        mark('flare.'+side, head.front(mx+sign*.155*span, marks['nose'][2]), 'surface ray')
    # Treat dentistry as a fixed upper group only after checking the survey.
    taken={k for val in roles.values() for k in (val if isinstance(val,list) else [val])}
    candidates=[k for k,p in parts.items() if k not in taken and abs(p.c[0]-mx)<.57*width
                and abs(p.c[2]-mz)<.18*width and p.c[1]<-.24
                and .035*width<p.size[0]<.43*width and p.size[1]<.35*width
                and .05*width<p.size[2]<.51*width]
    teeth=override.get('upperTeeth', sorted(candidates))
    if not isinstance(teeth,list) or any(k not in parts or k in taken for k in teeth):
        raise ValueError("Choose separate fixed upper teeth.")
    roles['upperTeeth']=teeth
    for j,k in enumerate(teeth):
        mark('fixedTooth.'+str(j+1),parts[k].c,'verify upper arch')
    tongue=choose("tongue", [(abs(p.c[0]-mx)+abs(p.c[2]-mz+.23*width),k)
                   for k,p in parts.items() if k not in taken and k not in teeth
                   and abs(p.c[0]-mx)<.12*width and .34*width<p.size[0]<.91*width
                   and .075*width<mz-p.c[2]<.49*width and p.c[1]<-.12
                   and p.size[2]<.52*width],required=False)
    if tongue:
        mark("tongue",tongue.c,"inspect tongue behind the lips")
    if set(override)-set(roles)-{"nose","tongue","brow.L","brow.R"}:
        raise ValueError('Unknown role. Check the survey identifiers.')
    for label, xy in guide.get("points", {}).items():
        if label.split('.')[0] not in ('chin','bridge','cheek','flare','forehead','nose','brow') or label not in marks:
            raise ValueError(f"Use an identified surface point, not a hinge or boundary, for {label}")
        if not isinstance(xy,list) or any(type(v) not in (float,int) for v in xy):
            raise ValueError("Expected numeric front coordinates.")
        q = np.asarray(xy, dtype=float)
        if q.shape != (2,) or not np.all((q>=0.) & (q<=1.)):
            raise ValueError("Expected a finite [u, v] pair in the square front view.")
        selected = parts[roles[label]] if label in roles else head
        mark(label, selected.front((q[0]-.5)*3.16, (.5-q[1])*3.16), 'reviewed surface ray')
    used = [i for val in roles.values() for i in (val if isinstance(val,list) else [val])]
    if len(set(used)) != len(used):
        raise ValueError("A mesh was assigned twice.")
    if any(marks[k+'.L'][0] >= marks[k+'.R'][0] for k in ('eye','cheek','corner','brow','flare','forehead')):
        raise ValueError("Screen sides crossed. Check orientation and guide.")
    return {'schema':1,'model':signature(parts),'roles':roles,'points':{k:v.tolist() for k,v in marks.items()},
            'method':methods,'rim':ring.tolist()}
