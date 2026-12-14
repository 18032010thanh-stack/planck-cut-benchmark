"""Pure numeric audit of the bounded plate candidate; never runs Blender."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01.reaction_context_refinement import project_native
from car_references.video01.s24_plate_pose_r13 import plate_pose_override, load_frozen_data


MEASURED = {
    571: [[664,262],[411,151],[476,160],[731,276]],
    573: [[735,449],[632,526],[568,452],[666,383]],
    574: [[733,518],[690,664],[637,594],[686,451]],
    578: [[760,775],[757,1004],[819,1007],[811,773]],
    580: [[809,913],[760,1114],[826,1122],[879,934]],
    582: [[871,1042],[780,1190],[821,1207],[925,1057]],
}
CORNERS = np.array([[-.265,-.0575,0],[.265,-.0575,0],
                    [.265,.0575,0],[-.265,.0575,0]])
ORIGIN = np.array([2.1,3.2,.14])


def baseline(poses, frame):
    if frame <= poses[0][0]:
        return np.array(poses[0][1]), np.deg2rad(poses[0][2])
    if frame >= poses[-1][0]:
        return np.array(poses[-1][1]), np.deg2rad(poses[-1][2])
    for a, b in zip(poses, poses[1:]):
        if a[0] <= frame <= b[0]:
            t = (frame-a[0])/(b[0]-a[0])
            return ((1-t)*np.array(a[1])+t*np.array(b[1]),
                    np.deg2rad((1-t)*np.array(a[2])+t*np.array(b[2])))
    raise AssertionError('missing baseline interval')


def project(position, matrix, frame, legacy=False):
    return np.array([project_native(v,frame,legacy=legacy)[:2]
                     for v in CORNERS @ matrix.T + position + ORIGIN])


def main():
    module = ROOT/'car_references/video01/crash_debris.py'
    tree = ast.parse(module.read_text())
    poses = next(ast.literal_eval(n.value) for n in tree.body
                 if isinstance(n, ast.Assign) and any(isinstance(x,ast.Name) and x.id=='POSES'
                                                      for x in n.targets))['plate']
    data = load_frozen_data()
    def candidate(frame):
        value = plate_pose_override(frame,baseline_plate_poses=poses)
        if value is None:
            p,e = baseline(poses,frame)
            return p,Rotation.from_euler('xyz',e).as_matrix()
        return np.array(value['location_local_m']),np.array(value['rotation_matrix_local'])
    frame_audits = {}
    for frame in [568,570,571,573,574,576,578,580,582]:
        p,r = candidate(frame)
        bp,be = baseline(poses,frame)
        br = Rotation.from_euler('xyz',be).as_matrix()
        xy = project(p,r,frame)
        current = project(bp,br,frame)
        legacy = project(bp,br,frame,legacy=True)
        row = {'timestamp_seconds':frame/24,'candidate_corners_px':xy.tolist(),
               'baseline_current_camera_corners_px':current.tolist(),
               'old_to_current_camera_corner_component_RMS_px':float(np.sqrt(np.mean((current-legacy)**2))),
               'candidate_bbox_xyxy':np.r_[xy.min(0),xy.max(0)].tolist(),
               'candidate_position_local_m':p.tolist()}
        if frame in MEASURED:
            measured = np.array(MEASURED[frame])
            row.update({'measured_source_corners_px':measured.tolist(),
                        'corner_coordinate_order':'local(-X,-Y),(+X,-Y),(+X,+Y),(-X,+Y); z=0',
                        'candidate_corner_component_RMS_px':float(np.sqrt(np.mean((xy-measured)**2))),
                        'candidate_corner_distances_px':np.linalg.norm(xy-measured,axis=1).tolist(),
                        'baseline_corner_component_RMS_px':float(np.sqrt(np.mean((current-measured)**2))),
                        'uncertainty_px':data['source_constraints']['corner_uncertainty_px_1080'][str(frame)],
                        'calibration_or_holdout':('independent holdout' if frame==582 else
                             'translation-only calibration, rotation holdout' if frame==573 else 'calibration')})
        if frame==576:
            row['source_evidence'] = 'Nearly vertical narrow silhouette; dust makes individual corners uncertain. Candidate top/side residual remains open.'
        if frame==570:
            row['source_evidence'] = 'Top-clipped source plate; visible bottom-end residual remains material. No four-corner fit or pass is claimed.'
        frame_audits[frame] = row
    frames = np.linspace(568,590-1e-6,1409)
    values = [plate_pose_override(float(f),baseline_plate_poses=poses) for f in frames]
    ps = np.array([v['location_local_m'] for v in values])
    rs = np.array([v['rotation_matrix_local'] for v in values])
    restored = Rotation.from_euler('xyz',np.array([v['rotation_euler_xyz_radians'] for v in values])).as_matrix()
    prism = np.array([[x,y,z] for x in [-.265,.265] for y in [-.0575,.0575] for z in [-.004,.005]])
    lower = np.array([(prism@r.T+p)[:,2].min() for p,r in zip(ps,rs)])
    dt = np.diff(frames)/24
    speeds = np.linalg.norm(np.diff(ps,axis=0)/dt[:,None],axis=1)
    angular = np.linalg.norm((Rotation.from_matrix(rs[:-1]).inv()*Rotation.from_matrix(rs[1:])).as_rotvec(),axis=1)/dt
    velocity = np.diff(ps,axis=0)/dt[:,None]
    accel = np.linalg.norm(np.diff(velocity,axis=0)/((dt[:-1]+dt[1:])/2)[:,None],axis=1)
    seams = {}
    epsilon = 1e-5
    for frame in [571.,574.,578.,580.,582.,590.]:
        pl,rl=candidate(frame-epsilon);pc,rc=candidate(frame);pr,rr=candidate(frame+epsilon)
        vl=(pc-pl)/epsilon;vr=(pr-pc)/epsilon
        wl=(Rotation.from_matrix(rl).inv()*Rotation.from_matrix(rc)).as_rotvec()/epsilon
        wr=(Rotation.from_matrix(rc).inv()*Rotation.from_matrix(rr)).as_rotvec()/epsilon
        seams[frame]={'position_per_frame_derivative_jump_norm':float(np.linalg.norm(vr-vl)),
                      'rotation_body_rad_per_frame_derivative_jump_norm':float(np.linalg.norm(wr-wl)),
                      'left_limit_position_error_m':float(np.linalg.norm(pc-pl)),
                      'left_limit_rotation_error_rad':float(np.linalg.norm((Rotation.from_matrix(rl).inv()*Rotation.from_matrix(rc)).as_rotvec()))}
    late=list(np.arange(590.,622.0001,.25))
    late_none=all(plate_pose_override(f,baseline_plate_poses=poses) is None for f in late)
    assert late_none and plate_pose_override(567.999,baseline_plate_poses=poses) is None
    assert np.max(np.abs(rs.transpose(0,2,1)@rs-np.eye(3)))<1e-12
    assert np.max(np.abs(rs-restored))<1e-12 and lower.min()>0
    assert max(x['position_per_frame_derivative_jump_norm'] for x in seams.values())<1e-5
    assert max(x['rotation_body_rad_per_frame_derivative_jump_norm'] for x in seams.values())<1e-4
    artifact_paths=['car_references/video01/s24_plate_pose_r13.py',
                    'car_references/video01/data/s24_plate_pose_r13.json',
                    'car_references/video01/reaction_context_refinement.py']
    report={'schema':'V01_R13_S24_PLATE_FIXED_METRIC_NUMERIC_AUDIT_R01',
            'status':'BOUNDED_RIGID_CANDIDATE_NATIVE_AND_MOTION_PENDING',
            'reference_video_sha256':data['reference_video_sha256'],
            'historical_native_evidence':{'run':49174104829,'source_commit':'32db8c57e7504fdb5ba210d3fb77ad794262f3d9',
              'full_diagnostic_video_sha256':'fbf16271efb5f959dcda47037ab29eec283f058a45a4cc5a17e30fac66d858b3',
              'reuse_scope':'Existing plate rigid pose/geometry and S24 camera only; other historical environment appearance is not current.'},
            'source_file_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in artifact_paths},
            'baseline_semantics':{'plate_POSES_sha256':data['baseline_plate_poses_sha256'],
                                  '_make_plate_source_sha256':data['baseline_make_plate_source_sha256'],
                                  'whole_crash_debris_file_is_not_pinned':True},
            'frame_audits':frame_audits,
            'continuity_and_metric_checks':{'sample_count':len(frames),'max_orthonormal_error':float(np.max(np.abs(rs.transpose(0,2,1)@rs-np.eye(3)))),
              'native_Euler_reconstruction_max_error':float(np.max(np.abs(rs-restored))),
              'max_translation_speed_m_s':float(speeds.max()),'max_translation_acceleration_m_s2':float(accel.max()),
              'max_angular_speed_degrees_s':float(np.rad2deg(angular).max()),
              'bounding_prism_minimum_local_bottom_z_m':float(lower.min()),
              'bounding_prism_is_not_native_collision_visibility_proof':True,
              'unchanged_width_height_m':[.53,.115],'scale':1.0,'C1_join_checks':seams,
              'original_late_path_returned_without_override':late_none,'late_quarterframe_count':len(late),
              'late_floor_clamp_must_remain_original':True},
            'research_decisions':['Two joint translation candidates were evaluated: fixed9.81 gravity and constant velocity/flutter prior. The latter was frozen; no additional joint optimizer loop was used.',
              'Independent planar pose depths oscillate3.15->2.98->4.89->4.07m. These were rejected as an authored translation trajectory.',
              'Quaternion shortest-path interpolation fails the576 silhouette. The candidate uses continuous rigid axis angles in one fixed world basis instead.',
              'A single574 orientation measurement uses the two planar mirror branches; temporal silhouette chooses the retained branch. Rotation interpolation is analytic after this step.'],
            'acceptance_limits':data['limits'],
            'native_canaries':[571,574,576,580,582],
            'connected_motion_required':[568,590],
            'physical_contact_pass':False,'visual_pass':False,'motion_pass':False}
    output=Path(__file__).parent/'PLATE_NUMERIC_CANDIDATE_AUDIT.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'report':str(output),'status':report['status'],
                      'max_speed':float(speeds.max()),'max_acceleration':float(accel.max()),
                      'late_path_exact':late_none,
                      'frame_RMS_px':{f:row.get('candidate_corner_component_RMS_px') for f,row in frame_audits.items()}},indent=2))


if __name__=='__main__':
    main()
