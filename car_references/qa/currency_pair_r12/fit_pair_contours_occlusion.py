"""Bounded developable-paper diagnostics; no Blender, images or texture input.

The sparse manually observed boundary coordinates are uncertain. They constrain
native complete rectangular sheets, not cut-out masks. The engraving positions
are explicitly NOT fit because the source reverse appears mirrored. The output
is a candidate for native rendering, never an acceptance score.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

ASPECT = 6.14 / 2.61
LENS = 41.0
T = 18.0 / LENS
GATE = (-T*9/16, T*9/16, -T, T)
S = (np.arange(24)+.5)/24


def tangent(s, amp, which):
    if which == 'A':
        return amp*np.tanh((s-.60)/.24)
    return amp*(.72*np.tanh((s-.24)/.20)-.40*np.tanh((s-.78)/.18))


def unit(amp, which):
    angles = tangent(S, amp, which)
    centre = np.vstack(([0.,0.], np.cumsum(np.column_stack((np.cos(angles),np.sin(angles)))/24,axis=0)))
    centre -= centre.mean(axis=0)
    points = np.array([(x,q/ASPECT,z) for x,z in centre for q in (-.5,0.,.5)])
    return points


def rotation(angles):
    a,b,c = angles
    rx=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
    ry=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]])
    rz=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]])
    return rz@ry@rx


def geometry(q, which):
    u,v,w,rx,ry,rz,amp = q
    d = .314 if which=='A' else .350
    l,r,b,t=GATE
    loc=np.array([(l+u*(r-l))*d,(t-v*(t-b))*d,-d])
    cam=(unit(amp,which)*((r-l)*d*w))@rotation((rx,ry,rz)).T+loc
    xy=np.column_stack(((cam[:,0]/-cam[:,2]-l)/(r-l)*1080,(t-cam[:,1]/-cam[:,2])/(t-b)*1920))
    normals=[]
    for j in range(24):
        p=cam[[j*3,j*3+3,j*3+4]]
        n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
        eye=-p.mean(axis=0);eye/=np.linalg.norm(eye)
        normals.append(float(n@eye))
    return xy.reshape(25,3,2),cam,np.array(normals)


def closest_dist(observations, polyline):
    a=polyline[:-1];d=polyline[1:]-a
    p=np.asarray(observations,float)
    z=p[:,None,:]-a[None,:,:]
    h=np.clip(np.sum(z*d[None,:,:],axis=2)/np.maximum(1e-12,np.sum(d*d,axis=1)),0,1)
    delta=z-h[:,:,None]*d[None,:,:]
    return np.sqrt(np.min(np.sum(delta*delta,axis=2),axis=1))


# Observed source contours at1080x1920, not assumed exact recovered vertices.
# Where another sheet occludes a border, no coordinate is supplied.
OBS={
 'A':{
   390:{'upper_left':[305,1095],'lower_left':[205,1565],
        'top':[[350,1150],[445,1200],[525,1230],[585,1245]],
        'bottom':[[265,1578],[370,1585],[480,1558],[570,1515]]},
   389:{'upper_left':[330,653],'lower_left':[191,981],
        'top':[], 'bottom':[]},
   387:{'upper_left':[344,400],'lower_left':[188,669],
        'top':[], 'bottom':[]},
   386:{'upper_left':[351,426],'lower_left':[270,632],
        'top':[[408,472],[480,497]],
        'bottom':[[330,646],[410,657],[510,678],[588,692]]},
 },
 'B':{
   390:{'upper_left':None,'lower_left':None,
        'top':[[385,1110],[555,1090],[730,1061],[860,1055]],
        'bottom':[[600,1400],[720,1457],[850,1547],[970,1630],[1068,1693]],
        'right_top':[1110,1075],'right_bottom':[1068,1693]},
   389:{'upper_left':None,'lower_left':None,'top':[], 'bottom':[]},
   387:{'upper_left':None,'lower_left':None,'top':[], 'bottom':[]},
   386:{'upper_left':None,'lower_left':None,
        'top':[[674,354],[810,337],[965,312]],
        'bottom':[[680,600],[800,588],[963,550]],
        'right_top':[973,311],'right_bottom':[972,552]},
 },
}


def fit(which,frame,guess,locked_shape=False):
    obs=OBS[which][frame]
    lo=[.10,.05,.90 if which=='A' and frame==390 else .35,-1.25,-1.35,-.55,.15]
    hi=[1.40,1.30,1.85,1.25,1.35,.35,1.65]
    def residual(q):
        xy,cam,n=geometry(q,which)
        out=[]
        for key,idx in [('upper_left',(0,2)),('lower_left',(0,0)),('right_top',(24,2)),('right_bottom',(24,0))]:
            if obs.get(key):out.extend((xy[idx]-obs[key])/4.)
        for key,idx in [('top',2),('bottom',0)]:
            if obs.get(key):out.extend(closest_dist(obs[key],xy[:18 if which=='A' else 25,idx,:])/10.)
        out.extend(np.maximum(.035-n,0)*50)
        out.extend(np.maximum(.10+cam[:,2],0)*500)
        # No extreme rigid pose or extra bend just to match a tiny contour.
        out.extend((q[3:6]-guess[3:6])*1.5)
        out.append((q[6]-guess[6])*(10 if locked_shape else 1.5))
        return np.asarray(out)
    result=least_squares(residual,guess,bounds=(lo,hi),max_nfev=180)
    xy,cam,n=geometry(result.x,which)
    row={'which':which,'frame':frame,'q':result.x.tolist(),'source_contours':obs,
         'corners_pixels':{'upper_left':xy[0,2].tolist(),'lower_left':xy[0,0].tolist(),
                           'upper_right':xy[24,2].tolist(),'lower_right':xy[24,0].tolist()},
         'normal_dot_range':[float(n.min()),float(n.max())],
         'depth_range_m':[-float(cam[:,2].max()),-float(cam[:,2].min())],
         'cost':float(result.cost),'status':'NUMERIC_CANDIDATE_NATIVE_REQUIRED'}
    return result.x,row


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    rows=[]
    guesses={
      'A':np.array([.69,.70,1.2,.10,-.2,-.20,.90]),
      'B':np.array([.73,.68,1.25,.10,-.65,-.06,.7]),
    }
    for which in ('A','B'):
        q,row=fit(which,390,guesses[which]);rows.append(row)
        print(json.dumps(row,indent=2))
        q0=q.copy();q0[:3]=[.60,.28,.78] if which=='A' else [.68,.25,.76]
        q0[3:6]=q[3:6]
        q,row=fit(which,386,q0,True);rows.append(row)
        print(json.dumps(row,indent=2))
    args.output.write_text(json.dumps({'schema':'V01_R12_PAIR_CONTOUR_FIT_CANDIDATE','camera_lens_mm':LENS,
        'curve_space':'Unit-arc smooth native strip; no texture or source mask input',
        'source_uncertainty_px':'7–20; hidden endpoints omitted',
        'engraving_pins_fit':False,'engraving_reason':'Source mirrored ambiguity; no physically false mirror',
        'records':rows},indent=2)+'\n')


if __name__=='__main__':main()
