"""Pure numerical/source-boundary proof. No native image acceptance."""
from pathlib import Path
import hashlib,json,sys,math
import numpy as np
from scipy.integrate import quad
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.video01 import departure_trajectory_r13 as M
from car_references.video01 import departure_wheel_motion_r13 as W
HERE=Path(__file__).resolve().parent
frames=np.linspace(494.,500.,6001)
rows=[M.kinematic_state(f)for f in frames]
v=np.array([s['velocity_world_m_per_s'][:2]for s in rows]);a=np.array([s['acceleration_world_m_per_s2'][:2]for s in rows]);yaw=np.array([s['yaw']for s in rows])
speed=np.linalg.norm(v,axis=1);acc=np.linalg.norm(a,axis=1)
forward=v[:,0]*np.sin(yaw)-v[:,1]*np.cos(yaw)
left=M._launch_path(1.),M._launch_path(1.,1),M._launch_path(1.,2),M._launch_yaw(1.),M._launch_yaw(1.,1),M._launch_yaw(1.,2)
right=M._path(0.),M._path(0.,1),M._path(0.,2),M._yaw(0.),M._yaw(0.,1),M._yaw(0.,2)
end_errors={key:float(np.max(np.abs(np.asarray(x)-y)))for key,x,y in zip(('position','velocity','acceleration','yaw','yaw_rate','yaw_acceleration'),left,right)}
initial_errors={key:float(np.max(np.abs(np.asarray(x))))for key,x in zip(('position','velocity','acceleration','yaw','yaw_rate','yaw_acceleration'),(M._launch_path(0.),M._launch_path(0.,1),M._launch_path(0.,2),M._launch_yaw(0.),M._launch_yaw(0.,1),M._launch_yaw(0.,2)))}
controls=np.array(M.LAUNCH_POSITION_CONTROL_POINTS)
checks={
 'all_translation_derivative_controls_nonpositive':bool(np.all(np.diff(controls,axis=0)<=0)),
 'nose_forward_speed_nonnegative':bool(forward.min()>=-1e-10),
 'stationary_475_through_494':all(M.launch_state(f)['speed_m_per_s']==0. and M.launch_state(f)['location']==(0.,0.,0.)for f in (475.,489.,490.,493.,494.)),
 'C2_at_launch_onset':max(initial_errors.values())<1e-9,
 'C2_vehicle_and_yaw_at_500':max(end_errors.values())<1e-9,
 'scalar_root_arc_phase_continuous':abs(M.launch_state(500)['distance_m']-M.vehicle_state(500)['distance_m'])<1e-12,
 'S22_camera_static_until_499':M.launch_camera_pose(475)['location']==M.launch_camera_pose(499)['location'] and M.launch_camera_pose(475)['target']==M.launch_camera_pose(499)['target'],
 'camera_hard_cut_matches_source':M.launch_camera_pose(499)['lens']!=M.launch_camera_pose(500)['lens'],
}
quad_error=0.;derivative_error=0.;longitudinal_residual=0.
for f in (495.3,499.75,500.,515.125,522.,532.5):
 distances=W.wheel_distances(f)
 for name in W.WHEELS:
  points=[x for x in (496.,500.)if 494.<x<f]
  independent=quad(lambda frame:W.hub_state(frame,name)['longitudinal_m_per_s']/24.,494.,f,points=points,epsabs=2e-7,limit=300)[0]
  quad_error=max(quad_error,abs(distances[name]-independent))
  h=1e-4
  derivative=(W.wheel_distances(f+h)[name]-W.wheel_distances(f-h)[name])/(2*h/24.)
  derivative_error=max(derivative_error,abs(derivative-W.hub_state(f,name)['longitudinal_m_per_s']))
  radius=W.WHEELS[name][2]
  spin_rate=derivative/radius
  longitudinal_residual=max(longitudinal_residual,abs(spin_rate*radius-W.hub_state(f,name)['longitudinal_m_per_s']))
checks['hub_distance_matches_independent_integral']=quad_error<2e-5
checks['spin_derivative_matches_longitudinal_hub_rate']=derivative_error<2e-5
before={f:W.wheel_distances(f)for f in (495.,499.,500.,515.,522.,530.)}
for f in (533.,532.,500.,475.):W.wheel_motion_state(f)
checks['wheel_prefix_immutable_under_query_order']=before=={f:W.wheel_distances(f)for f in before}
checks['both_modules_keep_no_slip_false']=not M.launch_state(499)['wheel_no_slip_pass'] and not W.wheel_motion_state(522)['wheel_no_slip_pass']
report={
 'schema':'V01_R13_LAUNCH_AND_HUB_ROLL_BOUNDARY_01',
 'source_inspection':{'sha256':M.REFERENCE_SHA256,'source_ref':'sediment://file_00000000e4d4820bb29a2f517a6401ba','video_view_window_seconds':[490/24,501/24],'fps':24,'frames_viewed':list(range(490,501)),'resolution':[540,960],'finding':'Vehicle/background stationary F490--494, first visible car motion F495, strong acceleration F496--499, hard camera cut F500','approximate_handle_x_native_px':{'494':968,'495':956,'496':896,'497':790,'498':610,'499':370},'manual_handle_x_bound_px':20,'note':'Handle X observations are approximate visual witnesses, not optimized constraints. Source animation and body framing need native cut-window review.'},
 'implementation':{'held_stationary_frames':[475,494],'C2_bridge_frames':[494,500],'camera':'Original S22 camera held fixed; source hard cut at F500 to S23 camera','ordinary_road_physics_pass':False,'wheel_no_slip_pass':False,'visual_pass':False,'motion_pass':False},
 'checks':checks,'all_numeric_checks_pass':all(checks.values()),'C2_at_500_absolute_errors':end_errors,'C2_at_494_absolute_errors':initial_errors,
 'launch_bounds':{'peak_speed_m_per_s':float(speed.max()),'peak_acceleration_m_per_s2':float(acc.max()),'peak_acceleration_frame':float(frames[np.argmax(acc)]),'nose_forward_speed_min_m_per_s':float(forward.min()),'world_velocity_x_min_max':v[:,0].min().item(), 'world_velocity_y_min_max':[float(v[:,1].min()),float(v[:,1].max())],'yaw_rad_min_max':[float(yaw.min()),float(yaw.max())],'root_arc_494_500_m':M.INITIAL_TRAVEL_METRES},
 'wheel_numeric_error':{'independent_integral_max_m':quad_error,'longitudinal_rate_max_m_per_s':derivative_error,'longitudinal_rolling_residual_max_m_per_s':longitudinal_residual},
 'wheel_distances_at_500_m':W.wheel_distances(500),'wheel_distances_at_533_m':W.wheel_distances(533),
 'material_limits':['Launch still reaches about 53 m/s^2; source motion is stylized and normal-road physical acceptance remains false.','Lateral drift remains. Matching rolling-axis velocity does not make the contact patch no-slip.','Root/camera/native appearance must be checked at actual source timestamps.','Per-wheel phase changes the frozen fit\u2019s old common 0.72m wheel phase; native tire contour and spoke appearance need recheck.'],
 'file_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in (ROOT/'car_references/video01/departure_trajectory_r13.py',ROOT/'car_references/video01/departure_wheel_motion_r13.py')},
}
report['launch_bounds']['world_velocity_x_min_max']=[float(v[:,0].min()),float(v[:,0].max())]
(HERE/'LAUNCH_AND_WHEEL_BOUNDARY_PROOF.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(checks.values()):raise SystemExit(1)
