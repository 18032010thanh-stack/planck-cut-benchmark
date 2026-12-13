"""Fit existing native prop projections to manually observed source rectangles.
No reference pixel enters the Blender scene; result is an unreviewed hypothesis.
"""
from pathlib import Path
import json,math
import numpy as np
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'qa/takeover/cleanup_projection_points.json').read_text())
cam=np.array(data['_camera']['matrix_world']);inv=np.linalg.inv(cam);focal=data['_camera']['lens']*960/36
ledger=json.loads((ROOT/'qa/takeover/character_s12_native_contacts.json').read_text())['frames'];hands={x['frame']:np.array(x['grip_world_anchors'])for x in ledger}

def world(name,params):
 row=data[name];p=np.array(row['points'])*np.array(row['root_scale'])*params[3]
 c,s=np.cos(params[2]),np.sin(params[2]);R=np.array([[c,-s,0],[s,c,0],[0,0,1]])
 return p@R.T+np.array([params[0],params[1],params[4]])
def project(p):
 v=p@inv[:3,:3].T+inv[:3,3];return np.c_[270+focal*v[:,0]/-v[:,2],480-focal*v[:,1]/-v[:,2]]
def bbox(p):
 q=project(p);q=q[(q[:,0]>=-2)&(q[:,0]<=542)&(q[:,1]>-200)&(q[:,1]<2400)];return np.r_[q.min(0),q.max(0)] if len(q) else np.array([0,0,0,0])
def solve(key,name,rect,start,lo,hi,frame=None,weights=(.3,1,1,1),contactweight=25):
 def residual(x):
  p=world(name,x);err=(bbox(p)-rect)*np.array(weights)
  if frame is not None:
   nearest=np.sqrt(((p[:,None,:]-hands[frame][None,:,:])**2).sum(2)).min(0)
   err=np.r_[err,nearest*contactweight]
  return err
 result=least_squares(residual,start,bounds=(lo,hi),max_nfev=120)
 p=world(name,result.x);row={'name':name,'source_frame':frame,'target_rect_540':rect,'params_xy_yaw_scale_z':result.x.tolist(),'projected_rect_540':bbox(p).tolist(),'residual':residual(result.x).tolist(),'native_world_bbox':[p.min(0).tolist(),p.max(0).tolist()]}
 if frame is not None:row['hand_nearest_sample_m']=np.sqrt(((p[:,None,:]-hands[frame][None,:,:])**2).sum(2)).min(0).tolist()
 return key,row
cases=[
 ('near_initial','near_wreck',[-150,477,270,790],[-1.75,5.9,.55,1.12,.025],[-2.3,5.2,.3,1.08,.024],[-1.1,6.8,.8,1.16,.026],294,(0,1,1,1),15),
 ('near_push','near_wreck',[-300,588,85,1040],[-3.1,4.4,1.2,1,.025],[-3.6,3.9,.95,.98,.024],[-2.3,5.1,1.45,1.02,.026],305,(0,1,1,.25),45),
 ('rear_mid','rear_wreck',[66,480,257,640],[-1.7,9,3.1,1,.025],[-3,6,1.8,.95,.024],[0,12,3.6,1.05,.026],300,(1,1,1,1),35),
 ('lathe','lathe',[330,463,423,580],[2.5,11,-1.0,1,.04],[1.5,8,-1.8,.8,.039],[3.8,14,.5,1.4,.041],318,(1,1,1,1),30),
 ('cover','cover',[329,541,390,585],[1.6,8.1,.0,1,.0],[.5,6,-1.6,.8,-.001],[3,10,1.6,1.3,.001],311,(1,.1,1,1),20),
 ('engine','engine',[393,501,520,610],[2.8,7.8,-.05,1,0],[1.5,5,-.7,.7,-.001],[4,10,.7,1.4,.001],None,(1,1,1,1),0),
 ('flywheel','flywheel',[255,459,305,545],[.2,11.5,0,1,0],[-1,9,-.5,.7,-.001],[2,15,.5,1.4,.001],309,(1,1,1,1),15),
 ('window_equipment','window_equipment',[419,365,449,594],[3,9,.0,1,.025],[2,7,-.8,.8,.024],[3.9,12,.8,1.2,.026],321,(1,1,1,1),10),
]
out={}
for case in cases:
 key,row=solve(*case);out[key]=row;print(key,json.dumps({k:v for k,v in row.items()if k!='native_world_bbox'}))
(ROOT/'qa/takeover/s12_layout_fit_candidate.json').write_text(json.dumps({'status':'NUMERICAL_HYPOTHESIS_VISUAL_PENDING','reference_source':'manually observed exact frame rectangles and native actor grip anchors','rows':out},indent=2)+'\n')
