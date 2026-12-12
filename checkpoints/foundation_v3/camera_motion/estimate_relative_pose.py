"""Exploratory two-view pose from reference-only tracks and hypothesised K.
Not original production metadata. Metric scale cannot be recovered here.
"""
from pathlib import Path
import json
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
LENS={'S07':21.60521305483924,'S10':22,'S18':20.5,'S19':21,'S20':27,'S21':24,'S22':33}

def hat(v):
    x,y,z=v;return np.array([[0,-z,y],[z,0,-x],[-y,x,0]])

def norm_points(p):
    center=p.mean(0);scale=np.sqrt(2)/np.mean(np.linalg.norm(p-center,axis=1))
    t=np.array([[scale,0,-center[0]*scale],[0,scale,-center[1]*scale],[0,0,1.]])
    return np.c_[p,np.ones(len(p))]@t.T,t

def fundamental(p,q):
    a,ta=norm_points(p);b,tb=norm_points(q)
    x,y=a[:,:2].T;u,v=b[:,:2].T
    design=np.array([u*x,u*y,u,v*x,v*y,v,x,y,np.ones(len(p))]).T
    _,_,vt=np.linalg.svd(design,full_matrices=True);f=vt[-1].reshape(3,3)
    U,S,V=np.linalg.svd(f);S[-1]=0;f=U@np.diag(S)@V
    return tb.T@f@ta

def sampson(f,p,q):
    a=np.c_[p,np.ones(len(p))];b=np.c_[q,np.ones(len(q))]
    fa=a@f.T;fb=b@f
    return np.sum(b*fa,axis=1)**2/np.maximum(np.sum(fa[:,:2]**2,axis=1)+np.sum(fb[:,:2]**2,axis=1),1e-20)

def fit_f(p,q):
    rng=np.random.default_rng(120126);best=None
    for _ in range(2500):
        ids=rng.choice(len(p),8,replace=False)
        f=fundamental(p[ids],q[ids]);err=sampson(f,p,q);m=err<1.0
        if best is None or m.sum()>best[0].sum():best=(m,f)
    m=best[0];f=fundamental(p[m],q[m]);return f,m

def triangulate(p,q,R,t):
    P=np.c_[np.eye(3),np.zeros(3)];Q=np.c_[R,t];points=[]
    for a,b in zip(p,q):
        mat=np.array([a[0]*P[2]-P[0],a[1]*P[2]-P[1],b[0]*Q[2]-Q[0],b[1]*Q[2]-Q[1]])
        _,_,vt=np.linalg.svd(mat);X=vt[-1,:3]/vt[-1,3];points.append(X)
    points=np.array(points);other=points@R.T+t
    return points,(points[:,2]>0)&(other[:,2]>0)

def initial_pose(f,K,p,q):
    E=K.T@f@K;u,s,v=np.linalg.svd(E)
    if np.linalg.det(u)<0:u[:,-1]*=-1
    if np.linalg.det(v)<0:v[-1]*=-1
    w=np.array([[0,-1,0],[1,0,0],[0,0,1.]])
    candidates=[]
    for r in [u@w@v,u@w.T@v]:
        for t in [u[:,2],-u[:,2]]:
            X,pos=triangulate(p,q,r,t);candidates.append((int(pos.sum()),r,t,X))
    return max(candidates,key=lambda row:row[0])

def fit_pose(f,K,pixel_p,pixel_q):
    p=np.c_[pixel_p,np.ones(len(pixel_p))]@np.linalg.inv(K).T
    q=np.c_[pixel_q,np.ones(len(pixel_q))]@np.linalg.inv(K).T
    positive,R,t,xyz=initial_pose(f,K,p,q)
    start=np.r_[Rotation.from_matrix(R).as_rotvec(),t]
    def residual(params):
        r=Rotation.from_rotvec(params[:3]).as_matrix();v=params[3:];v=v/np.linalg.norm(v)
        e=hat(v)@r;ep=p@e.T;eq=q@e
        return np.sum(q*ep,axis=1)/np.sqrt(np.maximum(np.sum(ep[:,:2]**2,axis=1)+np.sum(eq[:,:2]**2,axis=1),1e-20))*K[0,0]
    opt=least_squares(residual,start,loss='soft_l1',f_scale=.75,max_nfev=1000)
    R=Rotation.from_rotvec(opt.x[:3]).as_matrix();t=opt.x[3:]/np.linalg.norm(opt.x[3:])
    xyz,pos=triangulate(p,q,R,t)
    if pos.sum()<len(pos)/2:t=-t;xyz,pos=triangulate(p,q,R,t)
    camera_displacement=-R.T@t;axis=R.T@np.array([0.,0.,1.])
    return {'camera_displacement_direction_anchor_view_xyz':camera_displacement.tolist(),
            'camera_optical_axis_anchor_view_xyz':axis.tolist(),
            'camera_axis_yaw_degrees':float(np.degrees(np.arctan2(axis[0],axis[2]))),
            'camera_axis_downpitch_degrees':float(np.degrees(np.arctan2(axis[1],np.hypot(axis[0],axis[2])))),
            'rotation_matrix_world_to_new_view':R.tolist(),
            'positive_depth_points':int(pos.sum()),'points':len(pos),
            'median_epipolar_residual_native_px':float(np.median(np.abs(residual(opt.x)))),
            'triangulated_positive_median_depth_in_baseline_units':float(np.median(xyz[pos,2])) if pos.any() else None,
            'warning':'Hypothesized focal length; monocular unit-baseline scale; planar/small-baseline degeneracy possible.'}

def main():
    raw=json.loads((HERE/'AUTOMATED_LANDMARK_TRACKS.json').read_text());output={}
    for name,shot in raw['shots'].items():
        output[name]={}
        for frame in [shot['frames'][0],shot['frames'][-1]]:
            tracks=[t for t in shot['tracks'] if str(frame) in t['frames']]
            if len(tracks)<12:continue
            p=np.array([t['mid_native_xy'] for t in tracks],float)
            q=np.array([t['frames'][str(frame)]['xy'] for t in tracks],float)
            f,m=fit_f(p,q);row={'matched_points':len(p),'epipolar_inliers':int(m.sum()),'focal_hypotheses':{}}
            for factor in [.85,1.,1.15]:
                focal=LENS[name]*1920/36*factor;K=np.array([[focal,0,540],[0,focal,960],[0,0,1.]])
                row['focal_hypotheses'][str(factor)]=fit_pose(f,K,p[m],q[m])
            output[name][str(frame)]=row
        print(name,json.dumps(output[name]))
    (HERE/'EXPLORATORY_TWO_VIEW_POSE.json').write_text(json.dumps({'status':'UNCALIBRATED_CAMERA_HYPOTHESES_NOT_ORIGINAL_METADATA','view_axis_convention':'Xright,Ydown,Zforward','shots':output},indent=2)+'\n')

if __name__=='__main__':main()
