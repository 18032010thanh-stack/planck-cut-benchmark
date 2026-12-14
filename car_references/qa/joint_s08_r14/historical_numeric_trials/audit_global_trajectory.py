"""No-fit verification of global trajectory, fixed structure and heldout times."""
from pathlib import Path
import json
import math

import numpy as np

import fit_global_trajectory as G

HERE=Path(__file__).resolve().parent
RESULT=json.loads((HERE/'GLOBAL_TRAJECTORY_ONE_SOLVE.json').read_text())
P=np.array(RESULT['params']);STATE=G.model(P)
FIT_WORLD={x['feature_id']:np.array(x['world_point']) for x in RESULT['candidate']['fixed_structure_points']}


def ray(pixel,frame):
    origin,fw,right,up=G.M.camera_axes(G.camera(STATE,frame))
    direction=fw+(pixel[0]-540)/G.M.FOCAL*right-(pixel[1]-960)/G.M.FOCAL*up
    return origin,direction/np.linalg.norm(direction)


def fixed_world_from_fit_views(track,exclude=None):
    observations={166:track['source_166_xy'],**{int(f):xy for f,xy in track['targets'].items() if int(f)!=exclude}}
    assert len(observations)>=2
    matrices=[];values=[]
    for frame,pixel in observations.items():
        origin,direction=ray(pixel,frame);normal=np.eye(3)-np.outer(direction,direction)
        matrices.append(normal);values.append(normal@origin)
    point=np.linalg.solve(np.sum(matrices,axis=0),np.sum(values,axis=0))
    positive=all(float((point-ray(pixel,frame)[0])@ray(pixel,frame)[1])>0 for frame,pixel in observations.items())
    return point,positive


def stats(errors):
    e=np.asarray(errors)
    return {'count':len(e),'coordinate_rms_px':G.M.rms(e),
            'point_norm_p5_median_p95_px':np.percentile(np.linalg.norm(e,axis=1),[5,50,95]).tolist(),
            'mean_error_xy_px':e.mean(axis=0).tolist(),
            'maximum_point_error_px':float(np.linalg.norm(e,axis=1).max())}


def main():
    feature_rows=[]
    for frame in G.CONTROL_FRAMES:
        err=[];details=[]
        for track in G.TRACKS['tracks']:
            if track['used_for_fit'] or str(frame) not in track['targets']:
                continue
            point,positive=fixed_world_from_fit_views(track,exclude=frame)
            projected=G.M.project_world([point],G.camera(STATE,frame))[0]
            error=projected-track['targets'][str(frame)]
            err.append(error);details.append({'feature_id':track['feature_id'],'error_xy_px':error.tolist(),'positive_depth':positive})
        feature_rows.append({'frame':frame,**stats(err),'details':details})
    temporal=[]
    fixed={t['feature_id']:(FIT_WORLD[t['feature_id']] if t['used_for_fit'] else fixed_world_from_fit_views(t)[0]) for t in G.TRACKS['tracks']}
    source_index={tuple(t['source_166_xy']):t for t in G.TRACKS['tracks']}
    for frame in (158,163,169,174,179):
        matches=json.loads((HERE/f'PRIVATE_HOLDOUT_MATCHES_F{frame:06d}.json').read_text())
        err=[];held=[];details=[]
        # SIFT can assign two orientation descriptors to the same source
        # keypoint. Count each physical image location once, as in fit data.
        unique_matches={tuple(m['source_166_xy']):m for m in matches['matches']}
        for match in unique_matches.values():
            track=source_index.get(tuple(match['source_166_xy']))
            if track is None:
                continue
            point=fixed[track['feature_id']]
            projected=G.M.project_world([point],G.camera(STATE,frame))[0]
            error=projected-match['target_xy'];err.append(error)
            if not track['used_for_fit']:
                held.append(error)
            details.append({'feature_id':track['feature_id'],'feature_was_in_fit':track['used_for_fit'],
                            'source_166_xy':track['source_166_xy'],'observed_xy':match['target_xy'],
                            'predicted_xy':projected.tolist(),'error_xy_px':error.tolist()})
        temporal.append({'frame':frame,'all_fixed_structure_tracks':stats(err),
                         'independent_feature_subset':stats(held),'details':details,
                         'target_png_sha256':matches['target_png_sha256']})
    physical=[];eps=1e-3
    times=sorted(set(np.r_[np.arange(143.825,185.175,.125),185.175].tolist()))
    for f in times:
        position,yaw=G.car(STATE,f)
        def rear(t):
            p,y=G.car(STATE,t);return p+G.M.REAR@G.M.rot(y)
        velocity=(rear(f+eps)-rear(f-eps))/(2*eps/24)
        # The verification epsilon is allowed just outside the asserted shutter
        # interval; Hermite extrapolation continues the existing edge tangent.
        speed=STATE['v0']+STATE['acceleration']*(f-166)/24
        rate=float(STATE['yaw_curve'].derivative()(f))*24
        lateral=float(velocity@np.array([math.cos(yaw),math.sin(yaw),0.]))
        steer=[math.atan2(-rate*(y-G.M.REAR[1]),speed-rate*(x-G.M.REAR[0]))
               for x,y,z in G.M.OLD.S08_FRONT_CENTERS]
        physical.append([f,position[2],lateral,np.linalg.norm(velocity),rate,speed*rate,
                         np.mean(steer),G.camera(STATE,f)[2]])
    v=np.array(physical)
    parity=[]
    for keyname,curve in [('camera_keys',STATE['camera_curve']),('yaw_keys',STATE['yaw_curve'])]:
        keys=STATE[keyname]
        dim=6 if keyname=='camera_keys' else 1
        for channel in range(dim):
            scalar=[(f,float(value[channel]) if dim>1 else float(value)) for f,value in keys]
            for f in times:
                expected=G.M.OLD._sample(scalar,f)
                actual=float(curve(f)[channel]) if dim>1 else float(curve(f))
                parity.append(abs(expected-actual))
    report={'schema':'S08_R14_GLOBAL_TRAJECTORY_INDEPENDENT_HOLDOUT_AUDIT',
            'status':'CANDIDATE_NOT_NATIVE_OR_FULL_MOTION_ACCEPTANCE',
            'feature_holdouts_at_observed_control_frames':feature_rows,
            'temporal_holdouts_not_used_by_solver':temporal,
            'all_world_points_fixed_after_control_frame_reconstruction':True,
            'heldout_target_not_used_for_feature_depth':True,
            'source_uncertainty_not_changed':True,
            'runtime_sampler_numeric_parity_max':max(parity),
            'physical_scope_with_shutter':[times[0],times[-1]],
            'physical_ranges':{'car_z':[float(v[:,1].min()),float(v[:,1].max())],
                               'rear_lateral_velocity_absolute_max_m_s':float(abs(v[:,2]).max()),
                               'rear_speed_m_s':[float(v[:,3].min()),float(v[:,3].max())],
                               'yaw_rate_rad_s':[float(v[:,4].min()),float(v[:,4].max())],
                               'lateral_acceleration_m_s2':[float(v[:,5].min()),float(v[:,5].max())],
                               'mean_steer_degrees':np.degrees([v[:,6].min(),v[:,6].max()]).tolist(),
                               'camera_height_m':[float(v[:,7].min()),float(v[:,7].max())]},
            'fixed_F166_camera_values_error_max':float(abs(G.camera(STATE,166)-G.M.BASE_CAM[166]).max()),
            'fixed_F166_car_position_error_max':float(abs(G.car(STATE,166)[0]-G.M.ANCHOR_CAR).max()),
            'native_pass':False,'motion_pass':False}
    (HERE/'GLOBAL_TRAJECTORY_HOLDOUT_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    small={k:v for k,v in report.items() if k not in ('feature_holdouts_at_observed_control_frames','temporal_holdouts_not_used_by_solver')}
    small['feature_rows']=[{k:v for k,v in row.items() if k!='details'} for row in feature_rows]
    small['temporal_rows']=[{k:v for k,v in row.items() if k not in ('details','target_png_sha256')} for row in temporal]
    print(json.dumps(small,indent=2))


if __name__=='__main__':
    main()
