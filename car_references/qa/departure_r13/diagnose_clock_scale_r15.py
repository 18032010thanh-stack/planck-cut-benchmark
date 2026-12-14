"""Read-only clock/acceleration diagnosis. No fit, retime, or runtime mutation."""
from pathlib import Path
import hashlib,json,math,sys,subprocess
import numpy as np
import diagnose_contour_pose_r15 as S
from car_references.video01 import departure_trajectory_r13 as OLD
HERE=Path(__file__).parent

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bounds(frames,xy):
    frames=np.array(frames,float);xy=np.array(xy,float);dt=np.diff(frames)/24
    velocities=np.diff(xy,axis=0)/dt[:,None];centres=(frames[1:]+frames[:-1])/2
    estimates=np.diff(velocities,axis=0)/(np.diff(centres)/24)[:,None]
    return [{'frames':[int(frames[i]),int(frames[i+1]),int(frames[i+2])],
        'mean_velocity_first_m_s':velocities[i].tolist(),'mean_velocity_second_m_s':velocities[i+1].tolist(),
        'peak_acceleration_lower_bound_m_s2':float(np.linalg.norm(a)),
        'vector_lower_bound_m_s2':a.tolist()}for i,a in enumerate(estimates)]

def main():
    raw=json.loads(S.OUT.read_text());q=np.array(raw['params']);f=np.linspace(500,533,1057);m=S.motion(q,f)
    speed=np.linalg.norm(m['velocity'],axis=1);acc=np.linalg.norm(m['acceleration'],axis=1)
    xy=m['location'][:,:2];distance=float(np.linalg.norm(np.diff(xy,axis=0),axis=1).sum())
    v,a=m['velocity'][:,:2],m['acceleration'][:,:2]
    curvature=(v[:,0]*a[:,1]-v[:,1]*a[:,0])/np.maximum(speed**3,1e-9)
    body_acc_long=a[:,0]*np.sin(m['yaw'])-a[:,1]*np.cos(m['yaw'])
    body_acc_lat=a[:,0]*np.cos(m['yaw'])+a[:,1]*np.sin(m['yaw'])
    body_velocity_long=v[:,0]*np.sin(m['yaw'])-v[:,1]*np.cos(m['yaw'])
    body_velocity_lat=v[:,0]*np.cos(m['yaw'])+v[:,1]*np.sin(m['yaw'])
    slip=np.degrees(np.arctan2(body_velocity_lat,body_velocity_long))
    keyframes=[500,504,508,512,515,518,522,526,530,533]
    r15bounds=bounds(keyframes,S.motion(q,keyframes)['location'][:,:2])
    previous=json.loads((HERE/'WIDEBODY_CAMERA_METRIC_SINGLE_SOLVE.json').read_text())
    oldframes=[500,504,508,512,515,518,522,526];oldxy=[previous['ego_sparse_poses'][str(fr)]['location_m'][:2]for fr in oldframes]
    r14bounds=bounds(oldframes,oldxy)
    samples=[]
    for k in(1.,2.,2.5,3.):
        samples.append({'global_physical_seconds_per_screen_second':k,'physical_elapsed500_533_s':(33/24)*k,
            'hero_speed_range_m_s':[float(speed.min()/k),float(speed.max()/k)],
            'hero_speed_range_km_h':[float(speed.min()*3.6/k),float(speed.max()*3.6/k)],
            'hero_peak_acceleration_m_s2':float(acc.max()/k**2),
            'hero_peak_body_longitudinal_acceleration_m_s2':float(abs(body_acc_long).max()/k**2),
            'hero_peak_body_lateral_acceleration_m_s2':float(abs(body_acc_lat).max()/k**2),
            'peak_yaw_rate_rad_s':float(abs(m['yaw_rate']).max()/k),
            'peak_yaw_acceleration_rad_s2':float(abs(m['yaw_acceleration']).max()/k**2),
            'van_speed_km_h':float(q[S.VAN_BASE+2]*3.6/k),'yaris_speed_km_h':float(q[S.YARIS_BASE+2]*3.6/k),
            'not_an_applied_retime':True,'physics_or_visual_pass':False})
    maxima=[]
    for lo,hi in((500,506.6),(506.6,513.2),(513.2,519.8),(519.8,526.4),(526.4,533)):
        ids=np.flatnonzero((f>=lo)&(f<=hi));i=ids[np.argmax(acc[ids])]
        maxima.append({'frame_span':[lo,hi],'max_acceleration_m_s2':float(acc[i]),'at_frame':float(f[i]),
            'jerk_one_sided_m_s3':m['jerk'][i].tolist()})
    van475=S.traffic(q,'van',475)[0].tolist();oldvan475=[-8.3,3.791302,0.]
    report={'schema':'R15_READONLY_CLOCK_IDENTIFIABILITY_AND_ACCELERATION_01','status':'NO_NEW_SOLVE_NO_CLOCK_CHANGE_NO_RUNTIME_MUTATION',
        'source_result_sha256':sha(S.OUT),'rejected_R14_source_sha256':sha(HERE/'WIDEBODY_CAMERA_METRIC_SINGLE_SOLVE.json'),
        'r15_path_length_m':distance,'screen_elapsed500_533_s':33/24,'peak_acceleration_frame':float(f[acc.argmax()]),
        'r15_piecewise_cubic_spans':maxima,'sparse_endpoint_acceleration_lower_bounds_R15':r15bounds,
        'sparse_endpoint_acceleration_lower_bounds_R14':r14bounds,
        'maximum_endpoint_lower_bound_R15_m_s2':max(r['peak_acceleration_lower_bound_m_s2']for r in r15bounds),
        'maximum_endpoint_lower_bound_R14_m_s2':max(r['peak_acceleration_lower_bound_m_s2']for r in r14bounds),
        'lower_bound_derivation':'For consecutive intervals, differences of their mean velocities are bounded by Amax times the distance between interval time centroids. Therefore norm(delta mean velocity)/delta centroid time is a lower bound on peak acceleration, independent of any interpolating spline, conditional on these metric endpoint positions.',
        'constant_clock_scale_scenarios_not_author_recovery':samples,
        'minimum_constant_scale_to_put_reported_peak_below_10_m_s2':float(math.sqrt(acc.max()/10)),
        'spatial_invariants':{'maximum_absolute_curvature_per_m':float(abs(curvature).max()),
            'minimum_local_curve_radius_m':float(1/abs(curvature).max()),'body_slip_angle_range_degrees':[float(slip.min()),float(slip.max())],
            'global_constant_clock_scaling_changes_these':False,'per_output_frame_positions_camera_projections_and_wheel_path_distance_change':False},
        'S22_counterexample':{'R15_constant_van_path_extrapolated475_m_not_candidate_activation':van475,
            'old_camera_dependent475_van_pose_m_not_truth':oldvan475,
            'difference_m':(np.array(van475)-oldvan475).tolist(),
            'global_constant_clock_scaling_resolves_this_position_conflict':False},
        'interpretation':['High acceleration is not only a spline-knot artifact: consecutive metric endpoint intervals already imply substantial acceleration. The extra peak above that lower bound can still reflect the fitted spline shape/underconstrained late yaw.',
            'A shared2..3x editorial-clock hypothesis makes all fitted speeds and accelerations numerically lower, but the images alone do not identify that clock factor. It is an inference, not an observed source edit.',
            'A global scale leaves every output-frame world pose, camera projection, total wheel path distance, path curvature and slip angle unchanged. It does not fix residuals, road registration or S22 position staging.',
            'The original24fps playback timestamps define screen time only. A claimed physical clock must bind hero, camera, both traffic vehicles, wheel derivatives, smoke birth/advection/diffusion and ages consistently.',
            'Changing only reported acceleration units would be a misleading pass. No acceptance claim or numeric relabelling is made here.',
            'The existing fixed metric camera/asset hypothesis has unresolved front-shape, rim and traffic roof residuals. A source-time-compression explanation cannot exclude camera/model bias from this evidence.'],
        'runtime_changed':False,'no_optimizer_called':True,'proposed_factor':None,'physics_pass':False,'visual_pass':False}
    knots=np.array([500,506.6,513.2,519.8,526.4,533.]);ks=S.motion(q,knots)
    exact_acc=np.linalg.norm(ks['acceleration'],axis=1);index=int(exact_acc.argmax())
    report['exact_cubic_span_endpoint_extrema']={
        'explanation':'Acceleration is affine on each cubic span; its Euclidean norm and absolute yaw acceleration are convex there, so their maximum is attained at a span endpoint. This refines frozen report sampling without refitting.',
        'peak_acceleration_m_s2':float(exact_acc.max()),'at_frame':float(knots[index]),
        'peak_yaw_acceleration_abs_rad_s2':float(abs(ks['yaw_acceleration']).max()),'checked_frames':knots.tolist()}
    if len(sys.argv)>1:
        video=Path(sys.argv[1]);digest=sha(video)
        if digest!=S.D.M.REFERENCE_SHA256:raise RuntimeError('Changed exact source video')
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
            '-show_entries','stream=r_frame_rate,avg_frame_rate,time_base,nb_frames,duration:stream_tags:format_tags',
            '-of','json',str(video)]))
        report['source_playback_metadata']=probe;report['source_video_sha256']=digest
        report['source_clock_evidence_note']='Playback metadata gives24fps and623frames. The metadata contains no declared source-to-physical editorial multiplier; this does not prove the absence of an edit.'
    out=HERE/'CLOCK_SCALE_READONLY_R15.json';out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in('r15_path_length_m','peak_acceleration_frame','maximum_endpoint_lower_bound_R15_m_s2','maximum_endpoint_lower_bound_R14_m_s2','minimum_constant_scale_to_put_reported_peak_below_10_m_s2','constant_clock_scale_scenarios_not_author_recovery','spatial_invariants','S22_counterexample')},indent=2))
if __name__=='__main__':main()
