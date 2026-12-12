"""Measure static reference landmarks; never supplies pixels to a Blender scene.

NCC patches at 540x960, integer maximum plus local quadratic refinement.
Forward/backward consistency and a second-peak check reject repetitions.
All reported image coordinates and residuals are converted to native pixels.
"""
from pathlib import Path
import json, hashlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, maximum_filter, sobel
from scipy.signal import fftconvolve

HERE=Path(__file__).resolve().parent
SHOTS={
    'S07':(135,[118,126,135,140,154]),
    'S10':(224,[200,212,224,236,248]),
    'S18':(489,[476,483,489,497,505]),
    'S19':(516,[506,512,516,523,531]),
    'S20':(540,[532,536,540,544,548]),
    'S21':(555,[549,552,555,560,564]),
    'S22':(574,[565,569,574,578,581]),
}

def load(frame):
    im=Image.open(HERE/'frames'/f'reference_{frame:04d}.png').convert('L').resize((540,960),Image.Resampling.LANCZOS)
    return np.asarray(im,dtype=np.float64)/255

def excluded(shot,x,y,frame):
    # Fixed title is not a world landmark. Caption and animated actors are out.
    if 140<y<200:return True
    if shot=='S10' and 200<x<350 and 560<y<760:return True
    if shot=='S19' and 215<x<310 and 390<y<590:return True
    if shot=='S07' and frame>=141 and 75<x<465 and y>290:return True
    if shot=='S22' and 140<x<330 and 310<y<460:return True # screen content
    return False

def candidates(im,shot,mid):
    gx=sobel(im,axis=1)/8;gy=sobel(im,axis=0)/8
    xx=gaussian_filter(gx*gx,1.2);yy=gaussian_filter(gy*gy,1.2);xy=gaussian_filter(gx*gy,1.2)
    response=xx*yy-xy*xy-.045*(xx+yy)**2
    local=(response==maximum_filter(response,size=11))&(response>np.max(response)*.002)
    ys,xs=np.where(local);order=np.argsort(response[ys,xs])[::-1]
    chosen=[];grid={}
    for idx in order:
        x,y=int(xs[idx]),int(ys[idx])
        if min(x,540-x,y,960-y)<22 or excluded(shot,x,y,mid):continue
        key=(x//90,y//120)
        if grid.get(key,0)>=4:continue
        if any((x-a)**2+(y-b)**2<17**2 for a,b in chosen):continue
        chosen.append((x,y));grid[key]=grid.get(key,0)+1
        if len(chosen)>=150:break
    return chosen

def sums(im,h,w):
    integ=np.pad(im,((1,0),(1,0))).cumsum(0).cumsum(1)
    return integ[h:,w:]-integ[:-h,w:]-integ[h:,:-w]+integ[:-h,:-w]

def match(a,b,x,y,radius=12,search=85):
    x=int(round(x));y=int(round(y))
    if x<radius or y<radius or x+radius>=a.shape[1] or y+radius>=a.shape[0]:return None
    patch=a[y-radius:y+radius+1,x-radius:x+radius+1]
    template=patch-patch.mean();denom=float(np.sum(template**2))
    if denom<.02:return None
    x0=max(0,x-radius-search);y0=max(0,y-radius-search)
    x1=min(b.shape[1],x+radius+search+1);y1=min(b.shape[0],y+radius+search+1)
    window=b[y0:y1,x0:x1];h,w=patch.shape;n=h*w
    numerator=fftconvolve(window,template[::-1,::-1],mode='valid')
    variance=np.maximum(sums(window**2,h,w)-sums(window,h,w)**2/n,1e-12)
    corr=numerator/np.sqrt(denom*variance)
    iy,ix=np.unravel_index(np.argmax(corr),corr.shape);score=float(corr[iy,ix])
    if ix==0 or iy==0 or ix+1==corr.shape[1] or iy+1==corr.shape[0]:return None
    second=corr.copy();second[max(0,iy-4):iy+5,max(0,ix-4):ix+5]=-1
    margin=score-float(np.max(second))
    def sub(v0,v1,v2):
        d=v0-2*v1+v2
        return float(np.clip(.5*(v0-v2)/d,-.65,.65)) if abs(d)>1e-12 else 0.
    dx=sub(corr[iy,ix-1],score,corr[iy,ix+1]);dy=sub(corr[iy-1,ix],score,corr[iy+1,ix])
    return (x0+ix+radius+dx,y0+iy+radius+dy,score,margin)

def fit_similarity(p,q):
    # q = scale R p + translation; ordinary least squares.
    rows=[];rhs=[]
    for (x,y),(u,v) in zip(p,q):
        rows.extend([[x,-y,1,0],[y,x,0,1]]);rhs.extend([u,v])
    a,b,tx,ty=np.linalg.lstsq(np.asarray(rows),np.asarray(rhs),rcond=None)[0]
    return np.array([[a,-b,tx],[b,a,ty]])

def predict(matrix,p):return np.c_[p,np.ones(len(p))]@matrix.T

def robust_similarity(p,q):
    if len(p)<4:return None
    rng=np.random.default_rng(120126);best=None
    for _ in range(600):
        idx=rng.choice(len(p),3,replace=False);m=fit_similarity(p[idx],q[idx])
        err=np.linalg.norm(predict(m,p)-q,axis=1);inliers=err<2.5
        if best is None or inliers.sum()>best[0].sum():best=(inliers,m)
    mask=best[0];m=fit_similarity(p[mask],q[mask]);err=np.linalg.norm(predict(m,p)-q,axis=1)
    center=np.array([[540,960.]])
    return {'matrix':m.tolist(),'scale':float(np.hypot(m[0,0],m[1,0])),
            'roll_degrees':float(np.degrees(np.arctan2(m[1,0],m[0,0]))),
            'native_center_shift_px':(predict(m,center)-center)[0].tolist(),
            'inliers':int(mask.sum()),'tracks':len(p),'inlier_median_residual_px':float(np.median(err[mask])),
            'all_tracks_median_residual_px':float(np.median(err))}

def run():
    result={'schema':1,'status':'REFERENCE_MEASUREMENT_ONLY_NOT_UNIQUE_3D_CAMERA_RECOVERY',
      'resolution':[1080,1920],'source_frame_indexing':'one_based',
      'algorithm':'25x25 grey NCC at540x960; second peak gap>.025; correlation>.84; backward consistency<1.6native pixels; deterministic similarity RANSAC2.5native pixel threshold',
      'notes':['Fixed title, captions, visibleactors and monitorcontent excluded from candidate masks.',
               'Some surviving near-planar local matches may still be wrong; inspect labeled overlays and semantic landmark choices.',
               'Similarity is a summary of dominant image movement, not evidence of optical zoom or original camera technology.'],
      'shots':{}}
    for shot,(mid,frames) in SHOTS.items():
        ims={f:load(f) for f in frames};a=ims[mid];pts=candidates(a,shot,mid)
        tracks=[]
        for idx,(x,y) in enumerate(pts):
            rec={'id':idx,'mid_native_xy':[2*x,2*y],'frames':{str(mid):{'xy':[2*x,2*y],'ncc':1.,'back_error_px':0.}}}
            for f in frames:
                if f==mid or excluded(shot,x,y,f):continue
                matched=match(a,ims[f],x,y)
                if not matched:continue
                u,v,ncc,margin=matched
                if ncc<.84 or margin<.025:continue
                backward=match(ims[f],a,u,v,search=85)
                if not backward:continue
                back_error=np.hypot(backward[0]-x,backward[1]-y)*2
                if back_error>1.6:continue
                rec['frames'][str(f)]={'xy':[2*u,2*v],'ncc':ncc,'peak_margin':margin,'back_error_px':float(back_error)}
            if len(rec['frames'])>1:tracks.append(rec)
        fits={}
        for f in frames:
            if f==mid:continue
            valid=[t for t in tracks if str(f) in t['frames']]
            p=np.array([t['mid_native_xy'] for t in valid]);q=np.array([t['frames'][str(f)]['xy'] for t in valid])
            fits[str(f)]=robust_similarity(p,q)
        inputs=[]
        for f in frames:
            path=HERE/'frames'/f'reference_{f:04d}.png';inputs.append({'frame':f,'path':str(path.relative_to(HERE)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        result['shots'][shot]={'anchor_frame':mid,'frames':frames,'input_frames':inputs,'tracks':tracks,'dominant_similarity_from_anchor':fits}
        image=Image.open(HERE/'frames'/f'reference_{mid:04d}.png').convert('RGB').resize((540,960));d=ImageDraw.Draw(image)
        for tr in tracks:
            x,y=np.array(tr['mid_native_xy'])/2
            if str(frames[0]) not in tr['frames'] or str(frames[-1]) not in tr['frames']:continue
            d.ellipse((x-3,y-3,x+3,y+3),fill='#fffc00');d.text((x+4,y-5),str(tr['id']),fill='#fffc00',stroke_fill='black',stroke_width=1)
            q=np.array(tr['frames'][str(frames[-1])]['xy'])/2
            d.line((x,y,q[0],q[1]),fill='#ff3030',width=2)
        image.save(HERE/f'{shot}_TRACKED_LANDMARKS.jpg',quality=94)
        print(shot,'tracks',len(tracks),'fits',json.dumps(fits))
    (HERE/'AUTOMATED_LANDMARK_TRACKS.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':run()
