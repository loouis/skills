"""Compare hue at common lightness levels on two sRGB review images.

python3 -B scripts/match_water.py A.png B.png --a .2 .3 .4 .6 --b .5 .2 .6 .4
Regions run from left,top to right,bottom, in fractions of each image.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def crop(path, box):
    l,t,r,b = box
    if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
        raise ValueError("Use 0 <= left < right <= 1 and 0 <= top < bottom <= 1")
    with Image.open(path) as im:
        if im.mode != "RGB":
            raise ValueError("Provide an opaque 8-bit RGB review image converted to sRGB")
        w,h=im.size
        bounds = (int(l*w), int(t*h), int(np.ceil(r*w)), int(np.ceil(b*h)))
        return np.asarray(im.crop(bounds))


def samples(rgb, sat=.12):
    """Hue on the display RGB wheel and perceptual lightness from linear luminance."""
    if rgb.dtype != np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or not rgb.size:
        raise ValueError("Expected H x W x 3 uint8")
    a=rgb.reshape(-1,3).astype(np.float32)/255.
    hi=a.max(axis=1)
    delta=hi-a.min(axis=1)
    good=(hi>.02) & (delta>=sat*hi) & (delta>0)
    r,g,b=a.T
    hue=np.choose(a.argmax(axis=1), [g-b, b-r+2*delta, r-g+4*delta])
    hue=60*hue/np.maximum(delta,1.e-6) % 360
    lin=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
    y=(.2126*lin[:,0]+.7152*lin[:,1]+.0722*lin[:,2]).astype(float)
    light=np.where(y>(6/29)**3,116*np.cbrt(y)-16,(29/3)**3*y)
    return light[good],np.exp(1j*np.deg2rad(hue[good])),float(np.median(light))


def compare(a,b,low=10.,high=86.,width=4.,min_pixels=32,sat=.12):
    if not (0<=low<high<=100 and .25<=width<=100 and min_pixels>=1 and 0<=sat<=1):
        raise ValueError("Check the L* range, bin size, saturation and minimum sample count")
    x,u,la=samples(a,sat)
    y,v,lb=samples(b,sat)
    bins=[]
    for lower in np.arange(low,high,width):
        upper=min(high,lower+width)
        p=u[(x>=lower)&(x<upper)]
        q=v[(y>=lower)&(y<upper)]
        if min(p.size,q.size) >= min_pixels:
            bins.append((p.mean(),q.mean(),min(p.size,q.size)))
    result={"median_lightness":[round(la,2),round(lb,2)],
            "shared_bins":len(bins),"matched_weight":sum(k for _,_,k in bins)}
    if not bins:
        return dict(result,status="insufficient shared lightness")
    # Each side receives exactly the same per-bin weight. Avoid bias from a large bright patch.
    z=np.average(np.array([[p,q] for p,q,_ in bins]),axis=0,weights=[k for _,_,k in bins])
    result["hue_concentration"]=np.abs(z).round(3).tolist()
    if min(abs(z)) < .75:
        return dict(result,status="mixed colours, narrow the regions")
    hue=(np.angle(z,deg=True)+360)%360
    shift=(hue[1]-hue[0]+180)%360-180
    return dict(result,status="measured",hue_degrees=(hue.round(2)%360).tolist(),
                shift_degrees=round(float(shift),2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("first",type=Path)
    p.add_argument("second",type=Path)
    p.add_argument("--a",nargs=4,type=float,required=True)
    p.add_argument("--b",nargs=4,type=float,required=True)
    p.add_argument("--lightness",nargs=2,type=float,default=(10.,86.))
    p.add_argument("--bin-width",type=float,default=4.)
    p.add_argument("--min-pixels",type=int,default=32)
    p.add_argument("--saturation",type=float,default=.12)
    opt=p.parse_args()
    result=compare(crop(opt.first,opt.a),crop(opt.second,opt.b),*opt.lightness,
                   opt.bin_width,opt.min_pixels,opt.saturation)
    print(json.dumps(result,indent=2,allow_nan=False))
