"""Isometric diagonal-cylinder pair research. No images or Blender execution.

The physical planar coordinates are rotated into an across-bend coordinate s
and straight generator t. A unit-speed centre line C(s) is extruded along t.
Its first fundamental form is exactly ds²+dt²: a rectangle stays a rectangle
intrinsically, including its real short/long dimensions and unaltered UVs.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('contour_inputs',HERE/'fit_pair_contours_occlusion.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
OBS=base.OBS
GATE=base.GATE
GAUSS_X,GAUSS_W=np.polynomial.legendre.leggauss(16)
NU,NV=48,12


def theta(s,amp,which):
    if which=='A':
        return amp*np.tanh((s-.03)/.25)
    return amp*(.72*np.tanh((s+.26)/.20)-.40*np.tanh((s-.28)/.18))


def unit(amp,axis,which):
    uv=np.array([(j/NU,k/NV) for j in range(NU+1) for k in range(NV+1)])
    xy=(uv-.5)*[1.,1/base.ASPECT]
    ca,sa=math.cos(axis),math.sin(axis)
    s=xy[:,0]*ca+xy[:,1]*sa
    t=-xy[:,0]*sa+xy[:,1]*ca
    u=(GAUSS_X[None,:]+1.)*s[:,None]*.5
    angles=theta(u,amp,which)
    cx=np.sum(np.cos(angles)*GAUSS_W[None,:],axis=1)*s*.5
    cz=np.sum(np.sin(angles)*GAUSS_W[None,:],axis=1)*s*.5
    points=np.column_stack((cx*ca-t*sa,cx*sa+t*ca,cz))
    points-=points.mean(axis=0)
    return points,uv


def geometry(q,which):
    u,v,w,rx,ry,rz,amp,axis=q;d=.314 if which=='A' else .350
    l,r,b,t=GATE;loc=np.array([(l+u*(r-l))*d,(t-v*(t-b))*d,-d])
    points,uv=unit(amp,axis,which)
    cam=points*((r-l)*d*w)@base.rotation((rx,ry,rz)).T+loc
    xy=np.column_stack(((cam[:,0]/-cam[:,2]-l)/(r-l)*1080,(t-cam[:,1]/-cam[:,2])/(t-b)*1920))
    # True analytic surface normal at the sample points, independent of tessellation.
    local=(uv-.5)*[1.,1/base.ASPECT];s=local[:,0]*math.cos(axis)+local[:,1]*math.sin(axis)
    a=theta(s,amp,which)
    normals=np.column_stack((-np.sin(a)*math.cos(axis),-np.sin(a)*math.sin(axis),np.cos(a)))@base.rotation((rx,ry,rz)).T
    rays=-cam/np.linalg.norm(cam,axis=1)[:,None]
    dot=np.sum(normals*rays,axis=1)
    return xy.reshape(NU+1,NV+1,2),cam,dot


def fit(which,frame,guess,locked_shape=False,rigid_reference=None):
    obs=OBS[which][frame]
    lo=np.array([.1,.03,.30,-1.0,-1.35,-.60,.12,-1.0])
    hi=np.array([1.4,1.35,1.90,1.0,1.35,.40,1.50,1.0])
    if locked_shape:
        lo[6:]=guess[6:]-1e-7;hi[6:]=guess[6:]+1e-7
    if rigid_reference is not None:
        lo[3:5]=rigid_reference[3:5]-.20;hi[3:5]=rigid_reference[3:5]+.20
    def residual(q):
        xy,cam,n=geometry(q,which);out=[]
        for key,idx in [('upper_left',(0,NV)),('lower_left',(0,0)),('right_top',(NU,NV)),('right_bottom',(NU,0))]:
            if obs.get(key):out.extend((xy[idx]-obs[key])/4.)
        for key,idx in [('top',NV),('bottom',0)]:
            if obs.get(key):out.extend(base.closest_dist(obs[key],xy[:,idx,:])/10.)
        out.extend(np.maximum(.02-n,0)*5.)
        out.extend(np.maximum(.12+cam[:,2],0)*100)
        out.extend((q[3:6]-guess[3:6])*.5)
        out.append((q[6]-guess[6])*.5)
        out.append((q[7]-guess[7])*.5)
        return np.asarray(out)
    fit=least_squares(residual,guess,bounds=(lo,hi),max_nfev=220)
    xy,cam,n=geometry(fit.x,which)
    row={'which':which,'frame':frame,'q':fit.x.tolist(),'source_contours':obs,
         'corners_pixels':{'upper_left':xy[0,NV].tolist(),'lower_left':xy[0,0].tolist(),
                           'upper_right':xy[NU,NV].tolist(),'lower_right':xy[NU,0].tolist()},
         'normal_dot_range':[float(n.min()),float(n.max())],
         'depth_range_m':[-float(cam[:,2].max()),-float(cam[:,2].min())],
         'cost':float(fit.cost),'status':'NUMERIC_CANDIDATE_NATIVE_REQUIRED'}
    return fit.x,row


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    rows=[]
    for which,guess in [('A',[.65,.72,1.15,.10,.0,-.20,1.15,-.4]),('B',[.7,.68,1.15,.05,-.35,-.07,.8,.35])]:
        candidates=[]
        for axis in (-.6,.0,.6):
            start=np.array(guess);start[-1]=axis
            q,row=fit(which,390,start);candidates.append((q,row))
        q,row=min(candidates,key=lambda x:x[1]['cost']);rows.append(row)
        print(json.dumps(row,indent=2))
        q0=q.copy();q0[:3]=[.52,.28,q[2]*.52] if which=='A' else [.67,.25,q[2]*.48]
        q,row=fit(which,386,q0,True,rigid_reference=q);rows.append(row)
        print(json.dumps(row,indent=2))
    a.output.write_text(json.dumps({'schema':'V01_R12_PAIR_DIAGONAL_DEVELOPABLE_CYLINDER',
       'camera_lens_mm':41,'isometry':'Unit-speed generalized cylinder, rotated intrinsic coordinates',
       'records':rows},indent=2)+'\n')


if __name__=='__main__':main()
