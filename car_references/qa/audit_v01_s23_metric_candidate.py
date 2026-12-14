"""Offline original-mesh projection and motion audit; never imports Blender."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import numpy as np
from scipy.spatial import ConvexHull
import native_s23_rigid_projection as P

ROOT=Path(__file__).resolve().parents[2]
QA=Path(__file__).resolve().parent

def module(name, relative):
    spec=importlib.util.spec_from_file_location(name,ROOT/relative)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value

M=module('departure_metric','car_references/qa/rejected_s23_metric_pchip.py')
H=module('departure_history','car_references/video01/departure_contact_history.py')
DATA=json.loads((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_text())
SUPPLEMENT=json.loads((QA/'V01_R12_S23_METRIC_SOURCE_SUPPLEMENT.json').read_text())
ROOF=next(p['vertices']for p in P.PARTS if p['material']=='Car_Paint_-_All_Colors')
ROOF=ROOF[ROOF[:,2]>1.18]

def project(points, frame):
    right,up,forward=M.camera_basis(frame)
    q=(np.asarray(points)-np.array(M.CAMERA_LOCATION))@np.array([right,up,forward]).T
    f=1920*M.LENS_MM/M.SENSOR_HEIGHT_MM
    return np.c_[540+f*q[:,0]/q[:,2],960-f*q[:,1]/q[:,2]]

def state(frame):
    position,yaw,travel=M.pose_at_frame(frame)
    return {'position':np.array(position),'yaw':yaw,'travel':travel,'steer':M.steering_at_frame(frame)}

def contour_error(points, target):
    hull=points[ConvexHull(points).vertices];a=hull;b=np.roll(hull,-1,axis=0);d=b-a
    delta=target[:,None,:]-a[None,:,:]
    t=np.clip(np.sum(delta*d[None,:,:],axis=2)/np.sum(d*d,axis=1)[None,:],0,1)
    close=a[None,:,:]+t[:,:,None]*d[None,:,:]
    return np.linalg.norm(target[:,None,:]-close,axis=2).min(axis=1)

def audit():
    data_hash=hashlib.sha256((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_bytes()).hexdigest()
    if data_hash!=M.LANDMARK_DATASET_SHA256:raise AssertionError('Locked measured source dataset changed')
    source_path=ROOT/'car_references/assets/road-bmw-m3-e46.glb'
    if hashlib.sha256(source_path.read_bytes()).hexdigest()!=M.SOURCE_ASSET_SHA256:raise AssertionError('Source geometry changed')
    rows=[]
    for frame in (500,504,508,512,515,518,522,526,530,533):
        s=state(frame);pins=P.world_pins(s);native=P.pins(frame)[0]
        features={}
        for name,obs in DATA['frames'].get(str(frame),{}).get('observations',{}).items():
            pred=project([pins[name]],frame)[0];target=np.array(obs['pixel'])
            features[name]={'source_pixel':obs['pixel'],'manual_bound_px':obs['measurement_bound_px'],
                           'source_visibility':obs['visibility'],'dataset_fit_eligible':obs['rigid_fit_eligible'],
                           'predicted_pixel':pred.tolist(),'error_vector_px':(pred-target).tolist(),
                           'legacy_error_vector_px':(native[name]-target).tolist()}
        roof=project(P.rotate(ROOF,s['yaw'])+s['position'],frame)
        old=P.project(P.rotate(ROOF,P.baseline(frame)['yaw'])+P.baseline(frame)['position'],frame)
        obs=SUPPLEMENT['roof_upper_envelope'].get(str(frame))
        roof_row={'predicted_top_y_px':float(roof[:,1].min()),'legacy_top_y_px':float(old[:,1].min()),
                  'identity':'Minimum projection over actual native painted roof, not one fixed corner vertex'}
        if obs:roof_row.update(obs,error_px=float(roof[:,1].min()-obs['source_y_px']),
                              legacy_error_px=float(old[:,1].min()-obs['source_y_px']))
        panel=np.array([[.26,2.159,.809],[-.26,2.159,.809],[-.26,2.159,.699],[.26,2.159,.699]])
        panel_uv=project(P.rotate(panel,s['yaw'])+s['position'],frame)
        src=DATA['frames'].get(str(frame),{}).get('plate_panel',{}).get('corners')
        rows.append({'frame':frame,'pose':M.motion_contract(frame),'features':features,'roof':roof_row,
                     'panel_diagnostic_only':{'predicted_corners':panel_uv.tolist(),
                        'centre_error_px':(panel_uv.mean(0)-np.array(src).mean(0)).tolist() if src else None,
                        'not_used_for_pose_or_depth':True}})
    tire=next(p['vertices']for p in P.PARTS if p['wheel']=='rear_left'and p['material']=='tire-low')
    pivot=np.array(P.PIVOTS['rear_left'])
    tire=P.NATIVE.rotate_x(tire-pivot,M.INITIAL_TRAVEL_M/M.LEGACY_SPIN_RADIUS_M)+pivot+[0,-.72,0]
    target=np.array(SUPPLEMENT['F500_rear_tire_visible_lower_contour']['points_px'])
    contour=contour_error(project(tire,500),target)
    static=[]
    for name,track in DATA['frozen_camera_evidence']['static_tracks'].items():
        origin,ray=M.pixel_ray(515,track['515']['xy'])
        point=np.array(origin)+np.array(ray)*100.
        errors=[]
        for frame in range(500,534):
            pred=project([point],frame)[0];errors.append((pred-np.array(track[str(frame)]['xy'])).tolist())
        static.append({'name':name,'seed_frame':515,'ray_distance_m':'Unobservable with fixed camera;100m used only for numerical projection',
                       'errors_px':errors,'component_rms_px':float(np.sqrt(np.mean(np.array(errors)**2)))})
    all_static=np.array([r['errors_px']for r in static])
    front_holds={str(row['frame']):row['features']['front_right_ground']['error_vector_px'][1]
                 for row in rows if row['frame']in (512,518)}
    # Whole path kinematics. A reference stylization can require acceleration
    # beyond ordinary road use; expose it rather than asserting weight/contact.
    frames=np.linspace(500,533,529);kinematics=[]
    for frame in frames:
        s=state(frame);v=np.array(M.sample_pose(frame,1))*24.;a=np.array(M.sample_pose(frame,2))*24.**2
        forward=np.array([math.sin(s['yaw']),-math.cos(s['yaw'])]);axle=np.array([math.cos(s['yaw']),math.sin(s['yaw'])])
        wheels={}
        for name,pivot in P.PIVOTS.items():
            offset=P.rotate(np.array(pivot),s['yaw'])[:2]
            wv=v[:2]+v[2]*np.array([-offset[1],offset[0]])
            steer=s['steer']if name.startswith('front') else 0.
            tyre_forward=P.rotate(np.r_[forward,0],steer)[:2]
            tyre_axle=P.rotate(np.r_[axle,0],steer)[:2]
            lon=float(wv@tyre_forward);lat=float(wv@tyre_axle)
            wheels[name]={'longitudinal_m_per_s':lon,'lateral_m_per_s':lat,
                          'slip_angle_deg':math.degrees(math.atan2(lat,lon))if np.linalg.norm(wv)>1.e-8 else 0.,
                          'common_tread_speed_minus_longitudinal_m_per_s':float(np.linalg.norm(v[:2])-lon)}
        kinematics.append({'frame':float(frame),'speed_m_per_s':float(np.linalg.norm(v[:2])),
                           'acceleration_m_per_s2':float(np.linalg.norm(a[:2])),
                           'yaw_rate_deg_per_s':math.degrees(v[2]),'wheels':wheels})
    # Full integer frame prefix preservation, including every intermediate
    # frame. This is a mathematical history proof, not native contact proof.
    previous=None;prefix_error=0.;uv_error=0.
    for frame in range(500,534):
        geometry=H.deposit_geometry(frame,M.pose_at_frame)
        if previous:
            for name in H.REAR:
                n=len(previous[name]['vertices'])
                prefix_error=max(prefix_error,float(np.max(np.abs(np.array(geometry[name]['vertices'][:n])-previous[name]['vertices']))))
                uv_error=max(uv_error,float(np.max(np.abs(np.array(geometry[name]['uvs'][:n])-previous[name]['uvs']))))
        previous=geometry
    continuous=[]
    for frame,_ in M.POSE_KEYS[1:-1]:
        epsilon=1.e-7
        continuous.append({'frame':frame,
            'position_jump_upper_m_rad':float(np.max(np.abs(np.array(M.sample_pose(frame-epsilon))-M.sample_pose(frame+epsilon)))),
            'velocity_jump_upper_per_frame':float(np.max(np.abs(np.array(M.sample_pose(frame-epsilon,1))-M.sample_pose(frame+epsilon,1))))})
    dense=np.array([M.sample_pose(t)[:2]for t in np.linspace(500,533,33*128+1)])
    dense_distance=.72+float(np.linalg.norm(np.diff(dense,axis=0),axis=1).sum())
    sample_location=[M.camera_pose(f)['location']for f in range(500,534)]
    basis_error=max(float(np.max(np.abs(np.array(M.camera_basis(f))@np.array(M.camera_basis(f)).T-np.eye(3))))for f in (500,515,533))
    assert prefix_error==0. and uv_error==0.
    assert all(x==M.CAMERA_LOCATION for x in sample_location)
    assert M.pose_at_frame(500)==((0.,-.72,0.),0.,.72)
    assert M.sample_pose(500,1)==(0.,0.,0.)
    assert basis_error<1.e-12
    for frame in (499,534):
        try:M.camera_pose(frame)
        except ValueError:pass
        else:raise AssertionError('Cross-shot camera mutation risk')
    output={'schema':'V01_R12_S23_METRIC_CANDIDATE_PURE_AUDIT_01',
        'status':'REJECTED_ACCELERATION_MODEL_DO_NOT_INTEGRATE','quality_pass':False,
        'source_reference_sha256':M.REFERENCE_SHA256,'asset_sha256':M.SOURCE_ASSET_SHA256,
        'locked_dataset_sha256':data_hash,'rejected_reconstruction_module_sha256':hashlib.sha256(Path(M.__file__).read_bytes()).hexdigest(),
        'source_supplement_sha256':hashlib.sha256((QA/'V01_R12_S23_METRIC_SOURCE_SUPPLEMENT.json').read_bytes()).hexdigest(),
        'camera_model':M.camera_pose(515),'rows':rows,
        'source_static_tracks':static,'static_component_rms_px':float(np.sqrt(np.mean(all_static**2))),
        'independent_front_y_holdout_error_px':front_holds,
        'F500_tire_contour_distances_px':contour.tolist(),
        'pure_invariants':{'history_maximum_vertex_delta_m':prefix_error,'history_maximum_uv_delta_m':uv_error,
                          'camera_orthonormal_error':basis_error,'camera_position_and_lens_fixed':True,
                          'canonical_car_scale_preserved':True,'all_pose_root_z_zero':True,
                          'exact_start_pose_and_phase_preserved':True,'zero_start_velocity_prior':True,
                          'C1_continuity_epsilon_checks':continuous,
                          'curved_arc_8_vs128_samples_per_frame_error_m':M.pose_at_frame(533)[2]-dense_distance},
        'kinematic_summary':{'peak_speed_m_per_s':max(r['speed_m_per_s']for r in kinematics),
              'peak_acceleration_m_per_s2':max(r['acceleration_m_per_s2']for r in kinematics),
              'peak_absolute_yaw_rate_deg_per_s':max(abs(r['yaw_rate_deg_per_s'])for r in kinematics),
              'wheel_ranges':{name:{key:[min(r['wheels'][name][key]for r in kinematics),max(r['wheels'][name][key]for r in kinematics)]
                   for key in ('longitudinal_m_per_s','lateral_m_per_s','slip_angle_deg','common_tread_speed_minus_longitudinal_m_per_s')}
                   for name in P.PIVOTS},
              'ordinary_road_dynamics_validated':False,
              'limits':'Reference action is compressed; pure world support does not prove realistic acceleration. Preserve drift, inspect full-speed native clip and decide physics tradeoff with visual evidence.'},
        'kinematic_frame_samples':[r for r in kinematics if abs(r['frame']-round(r['frame']))<1.e-9],
        'pending':['Native Blender actual camera/root/scale/tire vertices/floor polygon witness',
                   'Context fixed-world registration and full background image inspection',
                   'Early roof and F530 holdouts','Native F500/508/515/522/530 plus full34-frame24FPS clip',
                   'Three independent environment QA rounds; no still-only pass']}
    return output

if __name__=='__main__':
    result=audit();(QA/'V01_R12_S23_METRIC_CANDIDATE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({key:result[key]for key in ('status','quality_pass','static_component_rms_px',
          'independent_front_y_holdout_error_px','pure_invariants','kinematic_summary')},indent=2))
