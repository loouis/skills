"""Optional transfer of airborne water to a dry camera port. No Blender dependency."""
from dataclasses import dataclass
import numpy as np
from port import check_port, ease
from transition import projected_up


@dataclass(frozen=True)
class Hit:
    source: int
    seconds: float
    point: tuple
    radius: float


def local(sample, matrix):
    xyz, r, ids = np.asarray(sample.xyz,float), np.asarray(sample.radius,float), np.asarray(sample.ids)
    m = np.asarray(matrix,float)
    if (ids.ndim!=1 or r.shape!=ids.shape or xyz.shape!=(len(ids),3)
            or not np.issubdtype(ids.dtype,np.integer) or len(np.unique(ids))!=len(ids)
            or not np.isfinite(r).all() or not np.isfinite(xyz).all() or (r<0.).any()):
        raise ValueError("Use unique integer IDs and finite world positions and radii in metres")
    if (m.shape!=(4,4) or not np.isfinite(m).all() or not np.allclose(m[3],[0,0,0,1])
            or not np.allclose(m[:3,:3].T@m[:3,:3],np.eye(3),atol=1.e-5)
            or np.linalg.det(m[:3,:3])<0):
        raise ValueError("Use unscaled camera-to-world matrices")
    return np.einsum("nj,ji->ni",xyz-m[:3,3],m[:3,:3]),r,ids


def strikes(a,b,ta,tb,cam_a,cam_b,radius=.12,offset=.045,span=(1.,.65)):
    """First entering roots for matching spray IDs, including complete between-sample passes."""
    check_port(radius,offset)
    if not np.isfinite([ta,tb,*span]).all() or tb<=ta or len(span)!=2 or min(span)<=0:
        raise ValueError("Use two ordered times and a positive overscan span")
    p0,r0,id0 = local(a,cam_a)
    p1,r1,id1 = local(b,cam_b)
    ids,i,j = np.intersect1d(id0,id1,assume_unique=True,return_indices=True)
    centre = np.array([0.,0.,offset])
    q, v = p0[i]-centre, p1[j]-p0[i]
    r, dr = radius+r0[i], r1[j]-r0[i]
    # Solve |q + u*v|² = (r + u*dr)² using the stable smaller root.
    A = np.sum(v*v,axis=1)-dr*dr
    B = np.sum(q*v,axis=1)-r*dr
    C = np.sum(q*q,axis=1)-r*r
    disc = B*B-A*C
    denom = -B+np.sqrt(np.maximum(0.,disc))
    hits = []
    for k in np.flatnonzero((disc>0.) & (C>0.) & (denom>=C)):
        u = C[k]/denom[k]
        size = r0[i[k]] + dr[k]*u
        point = centre + radius*(q[k]+u*v[k])/(radius+size)
        if size>0. and point[2]<0. and np.all(np.abs(point[:2])<=-point[2]*np.asarray(span)):
            hits.append(Hit(int(ids[k]),float(ta+(tb-ta)*u),tuple(point),float(size)))
    return hits


def deposits(contact,hits):
    """Spread, contract, then slide. Keep this layer in metres on the same port grid."""
    if contact.time is None:
        raise ValueError("Sample the port before placing hits")
    out = np.zeros_like(contact.depth)
    up = projected_up(contact.world)
    right = up[1],-up[0]
    for hit in hits:
        age = contact.time-hit.seconds
        if not 0. < age < .48:
            continue
        dx = contact.points[...,0]-hit.point[0]
        dy = contact.points[...,1]-hit.point[1]
        across = dx*right[0]+dy*right[1]
        along = dx*up[0]+dy*up[1]+.012*age+.17*age**2
        settle = ease((age-.015)/.069)
        w = hit.radius*(2.24-1.18*settle)
        v = along/(hit.radius*(1.38+1.75*settle))
        u = across/(w*(1.-.30*np.clip(v,-1.,1.)*settle))
        profile = np.maximum(0.,1.-u*u-v*v)**1.7
        water = .65*hit.radius*ease(age/.014)*ease((.48-age)/.13)*profile
        # Water that has covered this region since impact has washed the deposit away.
        live = (contact.depth<0.) & (contact.released<hit.seconds)
        out = np.maximum(out,np.where(live,water,0.))
    return out
