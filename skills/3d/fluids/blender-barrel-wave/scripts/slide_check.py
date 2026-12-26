"""Track one textured patch between consecutive pictures.

    python3 slide_check.py FRAMES --zone sea=0.06,0.70,0.47,0.97 --zone lip=0.39,0.11,0.75,0.39

Bounds are left, top, right, bottom in [0,1]. Positive displacement is right
and down. A weak, flat, undersized or clipped reading is marked unmeasured.
Use on short intervals with translation-dominated features, then inspect a crop.
"""
import argparse
import glob
import os

import numpy as np


def shift(a, b, m=16, min_corr=.35):
    """Return whole-pixel dx, dy and correlation. Reject unreliable comparisons."""
    a,b = np.asarray(a,float),np.asarray(b,float)
    if (not isinstance(m,(int,np.integer)) or m < 1 or not 0. <= min_corr <= 1
            or a.ndim!=2 or a.shape!=b.shape or min(a.shape)<2*m+8):
        raise ValueError("use matching patches with at least 2 x radius + 8 pixels per side")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("non-finite pixels")
    p,q = a-a.mean(), b-b.mean()
    def contrast(x):
        return x.std() > 1.e-7*max(1.,abs(x).max())
    if not contrast(a) or not contrast(b):
        raise ValueError("flat patch")
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    F = np.conj(np.fft.rfft2(p*w)) * np.fft.rfft2(q*w)
    F /= np.abs(F) + 1.e-3*np.abs(F).max() + 1.e-12
    c = np.fft.irfft2(F,s=a.shape,axes=(0,1))
    y,x = np.unravel_index(c.argmax(),c.shape)
    dy,dx = (int((i+n//2)%n-n//2) for i,n in zip((y,x),a.shape))
    if max(abs(dx),abs(dy))>=m:
        raise ValueError("peak at or beyond search limit")
    peak=c[y,x]
    c[np.ix_((y+np.arange(-2,3))%len(c),(x+np.arange(-2,3))%c.shape[1])]=0
    if peak<=0 or c.max()>=.9*peak:
        raise ValueError("ambiguous peak")
    A = a[m:-m,m:-m]
    B = b[m+dy:b.shape[0]-m+dy, m+dx:b.shape[1]-m+dx]
    if not contrast(A) or not contrast(B):
        raise ValueError("flat overlap")
    corr=float(np.mean(((A-A.mean())/A.std())*((B-B.mean())/B.std())))
    if not np.isfinite(corr) or corr<min_corr:
        raise ValueError("weak match")
    return dx,dy,min(corr,1.)


def main():
    from PIL import Image

    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder")
    a.add_argument("--zone",action="append",required=True,metavar="NAME=l,t,r,b")
    a.add_argument("--pattern",default="*.png")
    a.add_argument("--radius",type=int,default=16)
    a.add_argument("--min-corr",type=float,default=.35)
    o=a.parse_args()
    files=sorted(glob.glob(os.path.join(o.folder,o.pattern)))
    if len(files)<2:
        a.error("provide at least two frames, named in playback order")
    if o.radius<1 or not 0<=o.min_corr<=1:
        a.error("check search radius and correlation threshold")
    zones={}
    for zone in o.zone:
        try:
            k,bounds=zone.split("=")
            l,t,r,b=map(float,bounds.split(","))
        except ValueError:
            a.error("use NAME=left,top,right,bottom")
        if not k or k in zones or not (0<=l<r<=1 and 0<=t<b<=1):
            a.error("give each zone a unique name and increasing bounds in [0,1]")
        zones[k]=(l,t,r,b)

    def read(f):
        with Image.open(f) as im:
            return np.asarray(im.convert("L"),np.float32)
    last=read(files[0])
    for f in files[1:]:
        now,row=read(f),[]
        if last.shape!=now.shape:
            a.error("image size changed at "+os.path.basename(f))
        H,W=now.shape
        for name,(l,t,r,b) in zones.items():
            s=(slice(round(t*H),round(b*H)),slice(round(l*W),round(r*W)))
            try:
                result=shift(last[s],now[s],o.radius,o.min_corr)
                row.append("%s %+d,%+d (%.2f)" % ((name,)+result))
            except ValueError as e:
                row.append("%s unmeasured (%s)" % (name,e))
        print(os.path.basename(f),"  ".join(row))
        last=now


if __name__=="__main__":
    main()
