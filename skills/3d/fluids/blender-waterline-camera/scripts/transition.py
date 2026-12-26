"""Local water contact and a draining lens sheet. NumPy only, metres and seconds."""
import math
import numpy as np
from port import ease, grid_points

# Thickness of the carrier and a conservative gap for the demo's triangulated wave.
BASE = .00004
GAP = .00085
LIFE = .64


def projected_up(world):
    """Screen coordinates of world up. Intended for cameras well away from vertical."""
    up = np.asarray(world, float)[2,:2]
    length = np.linalg.norm(up)
    if length < .025:
        raise ValueError("Looking along gravity. Supply a surface flow model for this pose.")
    return up / length


def runoff(points, age, t, up, seed=13, reach=.070):
    """Thickness above the carrier. Age controls loss, shared time advects the ridges."""
    u,v = points[...,0], points[...,1]
    x,y = up[1]*u-up[0]*v, up[0]*u+up[1]*v
    if np.max(np.abs(y))+.010 > reach:
        raise ValueError("Increase the fixed reach to put bead wraps outside the full camera path")
    s = np.sin
    # Small ripples move down through a wider, slower broken sheet.
    q = y+.097*t
    z = q+.0028*s(152*x+47*q)+.0037*s(81*x-53*q)+.0015*s(261*x+36*q)
    folds = 1.25+.54*s(293*z+36*x)+.40*s(389*z-102*x)+.17*s(493*z+84*x)
    body = 1.38+.48*s(137*x+45*z)+.45*s(89*x-101*z)+.25*s(208*x+96*z+2*s(72*x))
    # An irregular window opens first near the middle. Thicker rims catch the light.
    slow = y+.087*t
    edge = (.161 + .073*np.minimum(1., (x/.041)**2) - .68*y
            + .027*s(152*x+43*slow)+.019*s(218*x-140*slow)+.008*s(489*x+76*slow))
    left = edge-age
    sheet = (.00128*folds*(1-ease((age-.018)/.108))+.00212*body)
    sheet *= ease((left+.034)/.093)
    sheet += .00145*np.exp(-(left/.022)**2)
    # Streaks share a moving field, with distinct lifetimes along the two edges.
    for i, centre in enumerate((-.043, -.027, -.015, .022, .038, .048)):
        line = centre+.0028*s(101*slow+i)+.0033*s(46*slow+i*1.4)+.0011*s(168*slow+i)
        width = .0038+.0013*s(115*slow+3*i)
        gate = 1-ease((age-(.078+.104*(abs(centre)/.05)**1.5))/.162)
        sheet += gate*.0037*np.exp(-((x-line)/width)**2)
    # Each drop follows one downward trajectory. Wrap only outside the visible patch.
    rng = np.random.default_rng(seed)
    for i in range(36):
        cx, phase, w, aspect, speed, stop = rng.uniform(
            [-.056,0.,.00094,1.7,.048,.32], [.056,2*reach-.001,.00235,4.1,.14,.62])
        cy = reach - ((speed*t+phase) % (2*reach))
        along = (y-cy)/(w*aspect)
        across = (x-cx+.00045*s(130*slow+i))/(w*(1.-.36*np.clip(along,-1.,1.)))
        bump = np.maximum(1.-along*along-across*across, 0.)**1.6
        bead = .56*w*bump*ease((age-.066)/.078)*ease((stop-age)/.11)
        sheet = np.maximum(sheet, bead)
    return sheet * ease((LIFE-age)/.05)


def closed_patch(inner, outer, allowed, height):
    """Seal an open set of grid cells, including holes and internal shorelines."""
    cells = (allowed[:-1,:-1] & allowed[1:,:-1] & allowed[:-1,1:] & allowed[1:,1:])
    # Two diagonally touching quads would leave a pinched non-manifold rim.
    while True:
        a,b,c,d = cells[:-1,:-1],cells[:-1,1:],cells[1:,:-1],cells[1:,1:]
        p,q = a & d & ~b & ~c, b & c & ~a & ~d
        if not (p.any() or q.any()):
            break
        a[p], b[q] = False, False
    if not cells.any():
        return None
    row,col = np.nonzero(cells)
    w = allowed.shape[1]
    ids = (row*w+col)[:,None]+[0,1,w+1,w]
    used, renumbered = np.unique(ids.ravel(), return_inverse=True)
    peak = float(height.ravel()[used].max())
    if peak < .000002:
        return None
    face = renumbered.reshape(-1,4)
    n = len(used)
    verts = np.concatenate([v.reshape(-1,3)[used] for v in (inner,outer)])
    faces = [face, face[:,::-1]+n]
    padded = np.pad(cells,1)
    for j,(di,dj) in enumerate(((-1,0),(0,1),(1,0),(0,-1))):
        open_side = ~padded[row+1+di,col+1+dj]
        a,b = face[open_side,j], face[open_side,(j+1)%4]
        faces.append(np.column_stack((b,a,a+n,b+n)))
    return verts,np.vstack(faces),peak


class Contact:
    """Stream rigid camera poses in time order. Use a fresh instance when seeking back."""
    def __init__(self, resolution=240, span=(1.,.65), radius=.12, offset=.045, seed=13, reach=.070):
        self.points = grid_points(radius,offset,resolution,span)
        self.radius, self.offset = radius, offset
        self.normals = (self.points - [0.,0.,offset])/radius
        if not math.isfinite(reach) or reach<=.010:
            raise ValueError("Set a fixed bead range beyond the upper and lower edges")
        self.seed, self.reach = seed, reach
        self.time = self.depth = self.world = None
        self.released = np.full(self.points.shape[:2], -np.inf)

    def _depth(self, points, signed_depth, world):
        p = np.einsum("ij,...j->...i",world[:3,:3],points) + world[:3,3]
        # Keep this sample even if the host reuses its output buffer.
        d = np.array(signed_depth(p),dtype=float,copy=True)
        if d.shape != self.released.shape or not np.isfinite(d).all():
            raise ValueError("Return one finite signed water depth per port point")
        return d

    def sample(self, t, world, signed_depth):
        """Use uncut water, positive inside. Interpolate the latest exit of each point."""
        if not math.isfinite(t) or (self.time is not None and t <= self.time):
            raise ValueError("Advance time strictly or replay from a fresh Contact")
        m = np.asarray(world, float)
        if (m.shape != (4,4) or not np.isfinite(m).all() or not np.allclose(m[3],[0,0,0,1])
                or not np.allclose(m[:3,:3].T @ m[:3,:3],np.eye(3),atol=1.e-5)
                or np.linalg.det(m[:3,:3]) < 0.):
            raise ValueError("Expected a rigid camera-to-world transform")
        d = self._depth(self.points, signed_depth, m)
        self.world = m.copy()
        if self.depth is not None:
            leave = (self.depth > 0.) & (d <= 0.)
            a = self.depth[leave]
            self.released[leave] = self.time+(t-self.time)*(a/(a-d[leave]))
        self.released[d > 0.] = -np.inf
        self.depth, self.time = d,t

    def film(self, signed_depth, gap=GAP, extra=None):
        """Build a dry-side-only patch for the current sample. Return mesh and thickness."""
        if self.time is None or not math.isfinite(gap) or gap <= BASE:
            raise ValueError("Sample first and allow a positive gap larger than the carrier")
        age = self.time - self.released
        active = (self.depth < -gap) & (age < LIFE)
        amount = np.zeros_like(age)
        if active.any():
            amount = runoff(self.points,np.minimum(age,LIFE),self.time,
                            projected_up(self.world),self.seed,self.reach)
        if extra is not None:
            extra = np.asarray(extra,float)
            if extra.shape!=age.shape or not np.isfinite(extra).all() or np.any(extra<0):
                raise ValueError("Extra film must be a nonnegative thickness per point")
            amount = np.maximum(amount,extra)
            active |= (self.depth < -gap) & (extra>0.)
        if not active.any():
            return None, np.zeros_like(age)
        # Taper at the meniscus and reject any remaining wet outer points.
        room = np.maximum(0.,(-self.depth-gap)*.52-BASE)
        amount = np.where(active, np.minimum(amount,room),0.)
        outer = self.points + self.normals*(BASE+amount)[...,None]
        support = active if extra is None else (self.depth < -gap)
        safe = support & (self._depth(outer,signed_depth,self.world) < -gap)
        amount[~safe] = 0.
        # Keep a narrow flat rim around each live patch. A last bead must not leave
        # two additional refractive surfaces across the entire dry image.
        band = np.pad(amount>2.e-6,1)
        nearby = np.logical_or.reduce([band[i:i+age.shape[0],j:j+age.shape[1]]
                                      for i in range(3) for j in range(3)])
        return closed_patch(self.points,outer,safe & nearby,amount),amount
