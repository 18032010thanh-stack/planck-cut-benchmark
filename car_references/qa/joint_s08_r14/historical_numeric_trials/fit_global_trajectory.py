"""One changed-model solve: observed temporal controls plus shared structure.

Pure numerical geometry. No Blender execution, production edits, or native pass.
The old two endpoint trials are retained and never rerun here.
"""
from pathlib import Path
import hashlib
import json
import math

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import least_squares

import fit_joint_static_camera as M
import check_joint_holdouts as H

HERE = Path(__file__).resolve().parent
TRACKS = json.loads((HERE / 'GLOBAL_TEMPORAL_TRACK_SPLIT.json').read_text())
FIT_TRACKS = [t for t in TRACKS['tracks'] if t['used_for_fit']]
CONTROL_FRAMES = (152, 156, 160, 171, 176, 181)
ALL_CONTROL_FRAMES = (152, 156, 160, 166, 171, 176, 181)
YAW_FRAMES = (152, 160, 171, 181)
BASE_OFFSET = {}
for f in CONTROL_FRAMES:
    value = H.baseline_values(f)
    value[:3] -= np.array(M.F.sunset_road_state(f)[0])
    BASE_OFFSET[f] = value
FIXED_OFFSET = M.BASE_CAM[166].copy()
FIXED_OFFSET[:3] -= M.ANCHOR_CAR
ORIGIN, FW, RIGHT, UP = M.camera_axes(M.BASE_CAM[166])
RAYS = np.array([FW + (t['source_166_xy'][0]-540)/M.FOCAL*RIGHT
                 - (t['source_166_xy'][1]-960)/M.FOCAL*UP for t in FIT_TRACKS])
RAYS /= np.linalg.norm(RAYS, axis=1)[:, None]
STATIC_BY_FRAME = {}
for frame in CONTROL_FRAMES:
    indices = [i for i,t in enumerate(FIT_TRACKS) if str(frame) in t['targets']]
    STATIC_BY_FRAME[frame] = (np.array(indices), np.array([FIT_TRACKS[i]['targets'][str(frame)] for i in indices]))
M.BODY = np.load(HERE / 'PRIVATE_CURRENT_PAINT_FRONT_HULL.npz')['vertices']
GL_NODES, GL_WEIGHTS = np.polynomial.legendre.leggauss(12)
QUADRATURE_CACHE = {}


def hermite(frames, values):
    """Same endpoint secants/interior weighted harmonic slopes as OLD._sample."""
    frames = np.asarray(frames, float); values = np.asarray(values, float)
    h = np.diff(frames); d = np.diff(values, axis=0) / h.reshape((-1,)+(1,)*(values.ndim-1))
    slopes = np.zeros_like(values); slopes[0] = d[0]; slopes[-1] = d[-1]
    for i in range(1, len(frames)-1):
        mask = d[i-1]*d[i] > 0
        w1,w2 = 2*h[i]+h[i-1],h[i]+2*h[i-1]
        a = np.where(mask,d[i-1],1.);b = np.where(mask,d[i],1.)
        slopes[i] = np.where(mask,(w1+w2)/(w1/a+w2/b),0.)
    return CubicHermiteSpline(frames,values,slopes)


def extend_keys(rows):
    """Adjacent-velocity inference through edit boundaries and native shutter."""
    rows = sorted(rows, key=lambda item:item[0])
    a,b = rows[0],rows[1];c,d = rows[-2],rows[-1]
    early = a[1] + (144-a[0])/(b[0]-a[0])*(b[1]-a[1])
    late = d[1] + (185-d[0])/(d[0]-c[0])*(d[1]-c[1])
    early_shutter = early + (143.825-144)/(a[0]-144)*(a[1]-early)
    late_shutter = late + (185.175-185)/(185-d[0])*(late-d[1])
    return [(143.825,early_shutter),(144.,early),*rows,(185.,late),(185.175,late_shutter)]


def model(p):
    v0, acceleration = p[36:38]
    yaw_values = {166:M.ANCHOR_YAW,**dict(zip(YAW_FRAMES,p[38:42]))}
    yaw_keys = extend_keys([(f,np.asarray(v)) for f,v in yaw_values.items()])
    yaw_curve = hermite([x[0] for x in yaw_keys],[x[1] for x in yaw_keys])
    offsets = {166:FIXED_OFFSET,**{frame:BASE_OFFSET[frame]+p[i*6:i*6+6]
                                 for i,frame in enumerate(CONTROL_FRAMES)}}
    camera_keys = extend_keys(list(offsets.items()))
    camera_curve = hermite([x[0] for x in camera_keys],[x[1] for x in camera_keys])
    return {'v0':v0,'acceleration':acceleration,'yaw_curve':yaw_curve,
            'yaw_keys':yaw_keys,'camera_curve':camera_curve,'camera_keys':camera_keys}


def quadrature(frame):
    key = float(frame)
    if key not in QUADRATURE_CACHE:
        start,stop = sorted((166.,key));sign=1. if key>=166 else -1.
        cuts=[start]+[f for f in (143.825,144.,152.,160.,166.,171.,181.,185.,185.175) if start<f<stop]+[stop]
        nodes,weights=[],[]
        for a,b in zip(cuts,cuts[1:]):
            half=(b-a)/2.;mid=(a+b)/2.
            nodes.extend(mid+half*GL_NODES);weights.extend(sign*half/24*GL_WEIGHTS)
        QUADRATURE_CACHE[key]=(np.asarray(nodes),np.asarray(weights))
    return QUADRATURE_CACHE[key]


def car(state,frame):
    nodes,weights=quadrature(frame)
    angles=state['yaw_curve'](nodes)
    speeds=state['v0']+state['acceleration']*(nodes-166)/24
    disp=np.array([np.sum(weights*speeds*np.sin(angles)),
                   -np.sum(weights*speeds*np.cos(angles)),0.])
    yaw=float(state['yaw_curve'](frame))
    return M.ANCHOR_REAR+disp-M.REAR@M.rot(yaw),yaw


def camera(state,frame):
    values=state['camera_curve'](frame).copy()
    values[:3]+=car(state,frame)[0]
    return values


def project_car(points,state,frame,values=None):
    position,yaw=car(state,frame)
    return M.project_world(points@M.rot(yaw)+position,camera(state,frame) if values is None else values)


def residual(p):
    state=model(p);rows=[]
    for frame in CONTROL_FRAMES:
        values=camera(state,frame)
        optics=project_car(M.A.OPTICS,state,frame,values)
        observed=np.asarray(M.A.OBSERVED_OPTICS[frame])
        ids=[0,1,4,5] if frame in (160,171,176) else list(range(6))
        rows.extend(((optics[ids]-observed[ids])/M.SIGMA[ids,None]).ravel())
        if frame in (156,181):
            extra=project_car(np.r_[M.GLASS,M.TIRES],state,frame,values)
            rows.extend(((extra-M.EXTRA[frame])/np.array([10,10,15,15])[:,None]).ravel())
        rows.extend(((M.road(values)[:3]-np.array(M.A.OBSERVED_ROAD[frame])[:3])/12.).ravel())
        uv=project_car(M.BODY,state,frame,values);box=np.r_[uv.min(0),uv.max(0)]
        delta=box-M.A.OBSERVED_BODY[frame]
        rows.extend(np.sign(delta)*np.maximum(abs(delta)-10.,0.)/10.)
        # Metric offsets and orientation remain weak priors, not source truth.
        offset=values.copy();offset[:3]-=car(state,frame)[0]
        rows.extend((offset-BASE_OFFSET[frame])/np.array([.6,.6,.25,.08,.08,.08]))

    world=ORIGIN+np.exp(p[42:])[:,None]*RAYS
    for frame,(indices,observed) in STATIC_BY_FRAME.items():
        projected=M.project_world(world[indices],camera(state,frame))
        rows.extend(((projected-observed)/4.).ravel())
    rows.extend((p[42:]-np.log(150.))/2.)
    rows.extend([(state['v0']-M.OLD.S08_REAR_SPEED_M_PER_FRAME*24)/4.,state['acceleration']/3.])
    rows.extend((p[38:42]-[M.F.sunset_road_state(f)[1] for f in YAW_FRAMES])/.15)
    rows.append((float(state['yaw_curve'](144))-M.F.sunset_road_state(144)[1])/.07)

    # Weak finite-acceleration prior on a real camera rig; no zero-residual gate.
    controls=np.array([state['camera_curve'](f) for f in ALL_CONTROL_FRAMES])
    dt=np.diff(ALL_CONTROL_FRAMES)/24.
    slopes=np.diff(controls,axis=0)/dt[:,None]
    acc=np.diff(slopes,axis=0)/((dt[:-1]+dt[1:])*.5)[:,None]
    rows.extend((acc/np.array([8.,8.,4.,.8,.8,.8])).ravel())
    sample=np.linspace(143.825,185.175,42)
    yaw_rate=state['yaw_curve'].derivative()(sample)*24
    speed=state['v0']+state['acceleration']*(sample-166)/24
    rows.extend(np.sign(yaw_rate)*np.maximum(abs(speed*yaw_rate)-3.,0.)/1.5)
    return np.asarray(rows)


def report(p):
    state=model(p);rows=[]
    for frame in ALL_CONTROL_FRAMES:
        cam=camera(state,frame);opt=project_car(M.A.OPTICS,state,frame,cam)
        uv=project_car(M.BODY,state,frame,cam);box=np.r_[uv.min(0),uv.max(0)]
        road=M.road(cam)-M.A.OBSERVED_ROAD[frame]
        row={'frame':frame,'camera_absolute_xyz_heading_pitch_roll':cam.tolist(),
             'car_position':car(state,frame)[0].tolist(),'car_yaw':car(state,frame)[1],
             'optics_all_rms_px':M.rms(opt-M.A.OBSERVED_OPTICS[frame]),
             'optics_errors_px':(opt-M.A.OBSERVED_OPTICS[frame]).tolist(),
             'fog_centres_are_holdout':frame in (160,171,176),
             'fog_centres_rms_px':M.rms((opt-M.A.OBSERVED_OPTICS[frame])[2:4]),
             'body_bbox_error_px':(box-M.A.OBSERVED_BODY[frame]).tolist(),
             'road_fit_rows_rms_px':M.rms(road[:3]),
             'road_bottom_row_holdout_rms_px':M.rms(road[3]),'road_all_rms_px':M.rms(road)}
        if frame in M.EXTRA:
            extra=project_car(np.r_[M.GLASS,M.TIRES],state,frame,cam)
            row['glass_rms_px']=M.rms(extra[:2]-np.array(M.EXTRA[frame])[:2])
            row['tire_proxy_rms_px']=M.rms(extra[2:]-np.array(M.EXTRA[frame])[2:])
        rows.append(row)
    world=ORIGIN+np.exp(p[42:])[:,None]*RAYS
    return {'rows':rows,'camera_offset_keys':[(f,v.tolist()) for f,v in state['camera_keys']],
            'yaw_keys':[(f,float(v)) for f,v in state['yaw_keys']],
            'speed_at_166_m_s':state['v0'],'acceleration_m_s2':state['acceleration'],
            'fixed_structure_points':[{'feature_id':row['feature_id'],
                                       'source_166_xy':row['source_166_xy'],
                                       'world_point':world[i].tolist(),
                                       'inferred_depth_m':float(np.exp(p[42+i]))}
                                      for i,row in enumerate(FIT_TRACKS)]}


def main():
    initial=[];low=[];high=[]
    for f in CONTROL_FRAMES:
        value=H.camera_values(f);value[:3]-=M.car(H.P,f)[0]
        initial.extend(value-BASE_OFFSET[f]);z=BASE_OFFSET[f][2]
        low.extend([-.8,-.8,.65-z,-.15,-.12,-.08]);high.extend([.8,.8,1.45-z,.15,.12,.08])
    initial.extend([M.OLD.S08_REAR_SPEED_M_PER_FRAME*24+H.P[12],H.P[13],*[M.car(H.P,f)[1] for f in YAW_FRAMES]])
    low.extend([6.,-3.,*[M.F.sunset_road_state(f)[1]-.2 for f in YAW_FRAMES]])
    high.extend([18.,3.,*[M.F.sunset_road_state(f)[1]+.2 for f in YAW_FRAMES]])
    old_depths={tuple(x['source_166_xy']):x['inferred_depth_m'] for x in H.TRIAL['shared_structure_points']}
    initial.extend([np.log(old_depths.get(tuple(t['source_166_xy']),150.)) for t in FIT_TRACKS])
    low.extend([np.log(40.)]*len(FIT_TRACKS));high.extend([np.log(450.)]*len(FIT_TRACKS))
    start=np.asarray(initial);lower=np.asarray(low);upper=np.asarray(high)
    fit=least_squares(residual,start,bounds=(lower,upper),
                      x_scale=np.r_[np.tile([.25,.25,.15,.04,.04,.04],len(CONTROL_FRAMES)),2.,2.,np.full(4,.05),np.ones(len(FIT_TRACKS))],
                      loss='soft_l1',f_scale=1.,max_nfev=100,
                      ftol=1e-7,xtol=1e-8,gtol=1e-7,verbose=1)
    result={'schema':'S08_R14_GLOBAL_OBSERVED_TEMPORAL_CAMERA_CAR_STRUCTURE_ONE_SOLVE',
            'status':'NUMERIC_CANDIDATE_PENDING_INDEPENDENT_HOLDOUTS',
            'source_file_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'track_split_sha256':hashlib.sha256((HERE/'GLOBAL_TEMPORAL_TRACK_SPLIT.json').read_bytes()).hexdigest(),
            'fit_nfev':fit.nfev,'fit_success':bool(fit.success),'fit_message':fit.message,
            'fit_cost':fit.cost,'active_bounds':fit.active_mask.tolist(),
            'params':fit.x.tolist(),'candidate':report(fit.x),
            'production_modified':False,'native_rendered':False,
            'fixed_F166_anchor_and_lens_and_world_road':True,
            'car_positions_integrated_from_rear_no_slip_not_independent_keys':True,
            'controls':{'camera':list(ALL_CONTROL_FRAMES),'car_yaw':[152,160,166,171,181]},
            'heldout_feature_count':len(TRACKS['tracks'])-len(FIT_TRACKS),
            'independent_temporal_frames_not_fit':[158,163,169,174,179],
            'preserved_metric_car_geometry':True,'source_uncertainty_not_relaxed':True}
    (HERE/'GLOBAL_TRAJECTORY_ONE_SOLVE.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('fit_nfev','fit_success','fit_cost','active_bounds')},indent=2))
    for row in result['candidate']['rows']:
        print({k:row[k] for k in ('frame','optics_all_rms_px','fog_centres_rms_px','body_bbox_error_px','road_all_rms_px','road_bottom_row_holdout_rms_px')})


if __name__=='__main__':
    main()
