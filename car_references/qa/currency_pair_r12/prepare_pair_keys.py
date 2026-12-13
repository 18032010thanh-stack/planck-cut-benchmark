"""Prepare the bounded pair candidate from clear border fits and held poses.

Intermediate B poses remain authored through the upright-note occlusion.
No pyramid/eagle pin, source pixel, or assumed recovered particle ID is fit.
"""
from pathlib import Path
import importlib.util
import json
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('diag',HERE/'fit_pair_diagonal_cylinder.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
r390=json.loads((HERE/'DIAGONAL_CYLINDER_FIT.json').read_text())['records']
r386=json.loads((HERE/'FLUTTER_386_FIT.json').read_text())['records']
qa={};keys={}
for who in ('A','B'):
    q390=np.array(next(r['q'] for r in r390 if r['which']==who and r['frame']==390))
    q386=np.array(next(r['q'] for r in r386 if r['which']==who))
    q386[-1]=q390[-1]  # common fixed intrinsic bending direction
    keys[who]={386:q386,390:q390}


def fit_left(frame,guess,target):
    fixed=np.array(guess)
    def unpack(v):
        q=fixed.copy();q[:3]=v[:3];q[5]=v[3];return q
    def residual(v):
        xy,cam,n=m.geometry(unpack(v),'A')
        return np.r_[(xy[0,m.NV]-target[0])/4,(xy[0,0]-target[1])/4,
                     np.maximum(.02-n,0)*10,(v[3]-fixed[5])*.5]
    x=np.r_[fixed[:3],fixed[5]]
    fit=least_squares(residual,x,bounds=([.1,.1,.2,-.7],[1.2,1.6,1.8,.5]),max_nfev=100)
    q=unpack(fit.x);xy,cam,n=m.geometry(q,'A')
    qa[str(frame)]={'target':target,'projected':[xy[0,m.NV].tolist(),xy[0,0].tolist()],
        'normal_dot_range':[float(n.min()),float(n.max())],'cost':float(fit.cost)}
    return q


for frame,target in ((387,[[344,400],[188,669]]),(389,[[330,653],[191,981]])):
    a=(frame-386)/4
    q=keys['A'][386]*(1-a)+keys['A'][390]*a
    keys['A'][frame]=fit_left(frame,q,target)
    b=keys['B'][386]*(1-a)+keys['B'][390]*a
    if frame==387:b[:3]=[.80,.280,.650]
    else:b[:3]=[.750,.440,.830]
    keys['B'][frame]=b

# The broad pair reaches the lower border at392. Only the top part is visible;
# its complete hidden extent remains inferred. Keep a soft fold and real UVs.
for who in ('A','B'):
    q=keys[who][390].copy()
    q[2]=1.08 if who=='A' else 1.30
    q[0]=.48 if who=='A' else .65
    q[1]=1.14 if who=='A' else 1.12
    if who=='A':
        # The hidden right flap must fall with the paper instead of protruding
        # into the observed lower white gap. A soft unfolding/rigid turn is
        # an explicitly inferred exit, not a refit of engraving or a cutout.
        q[3]-=.30
        q[6]=1.10
    keys[who][392]=q
    clear=q.copy();clear[1]=1.85;keys[who][393]=clear

# A's visible top-left at392 is the only confidently traceable pair endpoint.
target=np.array([264.,1793.])
q=keys['A'][392].copy()
def residual(v):
    qq=q.copy();qq[:2]=v;xy,_,_=m.geometry(qq,'A');return xy[0,m.NV]-target
fit=least_squares(residual,q[:2],max_nfev=40);q[:2]=fit.x;keys['A'][392]=q
keys['A'][393][:2]=[q[0],1.85]

raw=json.loads((HERE/'LEGACY_ALL38_RAW_POSES.json').read_text())
for who,idx in (('A',2),('B',16)):
    for frame in (383,384):
        pose=raw[str(frame)][idx];q=keys[who][386].copy()
        q[:3]=[pose['u'],pose['v'],pose['width']]
        q[6]*=.75 if frame==383 else .90
        keys[who][frame]=q

out={'schema':'V01_CURRENCY_TWO_READABLE_SHEETS_R01',
     'reference_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
     'camera_lens_mm_through392':41.0,'sensor_fit':'VERTICAL','sensor_height_mm':36.0,
     'aspect_ratio':6.14/2.61,'sections_long':48,'sections_short':12,
     'pair_ids':[2,16],'clear_from_frame':393,
     'pair_identity':'Authored A/B reassignment; source particle identity and mirrored UV not recovered',
     'engraving':'Existing readable two-sided licensed scan; no pi rotation, mirror or source pixels',
     'notes':{}}
for who,idx,name,d in (('A',2,'upper_middle_wave',.314),('B',16,'support_02_upper_middle_wave',.215)):
    out['notes'][str(idx)]={'surface_label':who,'name':name,'parent_track':'upper_middle_wave',
        'input_distance':.314 if who=='A' else .350,'distance':d,
        'axis_radians':float(keys[who][390][7]),
        'theta_profile':'amp*tanh((s-.03)/.25)' if who=='A' else 'amp*(.72*tanh((s+.26)/.20)-.40*tanh((s-.28)/.18))',
        'keys':[{'frame':frame,'position':q[:3].tolist(),'rotation':q[3:6].tolist(),
                 'amplitude':float(q[6])} for frame,q in sorted(keys[who].items())]}
(HERE/'PAIR_POSE_CANDIDATE.json').write_text(json.dumps(out,indent=2)+'\n')
(HERE/'INTERMEDIATE_A_LEFT_EDGE_FIT.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps({'A_intermediate':qa,'candidate':str(HERE/'PAIR_POSE_CANDIDATE.json')},indent=2))
