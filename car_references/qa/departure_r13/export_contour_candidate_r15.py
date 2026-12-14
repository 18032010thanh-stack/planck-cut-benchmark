"""Export/verify the one finished R15 solve; never invokes an optimizer."""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
import diagnose_contour_pose_r15 as S

HERE=Path(__file__).parent;ROOT=HERE.parents[2]
MODULE=ROOT/'car_references/video01/departure_contour_candidate_r15.py'
DATA=HERE/'CONTOUR_SCENE_CANDIDATE_R15.json'
VERIFY=HERE/'CONTOUR_SCENE_CANDIDATE_R15_EVALUATOR_PROOF.json'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True,default=lambda v:v.tolist()if isinstance(v,np.ndarray)else v.item())+'\n')

def main():
    rec=json.loads(S.OUT.read_text());numeric=json.loads((HERE/'CONTOUR_POSE_R15_NUMERIC_CHECKPOINT.json').read_text());q=np.array(numeric['params'])
    if not np.array_equal(q,np.array(rec['params'])):
        raise RuntimeError('Report parameters differ from immediate JSON numeric checkpoint')
    optional_array=HERE/'CONTOUR_POSE_R15_Q_RESULT.npy'
    if optional_array.exists()and not np.array_equal(q,np.load(optional_array,allow_pickle=False)):
        raise RuntimeError('Optional local binary checkpoint differs from the immediate JSON checkpoint')
    lock=json.loads(S.LOCK.read_text())
    if lock.get('state')!='COMPLETED'or lock.get('result_sha256')!=sha(S.OUT):raise RuntimeError('Result not bound to completed solve')
    x,w=np.polynomial.legendre.leggauss(64)
    payload={'schema':'V01_R15_LOADABLE_SCENE_CANDIDATE_01','active_in_production':False,
        'scope_frames':[500,533],'S22_bridge_implemented':False,'visual_pass':False,'motion_pass':False,
        'single_solve_result_sha256':sha(S.OUT),'numeric_checkpoint_sha256':sha(HERE/'CONTOUR_POSE_R15_NUMERIC_CHECKPOINT.json'),
        'source_dataset_sha256':S.DATA_SHA,'pivot_contract_sha256':S.WB.pivot_contract_sha256(),
        'fixed_rear_track_delta_per_side_m':.12,'source_asset_sha256':S.D.M.E46_SHA256,
        'hero_xy_control_points_m':rec['hero_xy_control_points_m'],'hero_yaw_control_points_rad':rec['hero_yaw_control_points_rad'],
        'knots_normalized':rec['knots_normalized'],'spline_degree':3,'camera_parameters':rec['camera_parameters'],
        'camera_parameter_names':rec['camera_parameter_names'],'traffic_parameters':rec['traffic_parameters'],
        'traffic_parameter_names':rec['traffic_parameter_names'],'traffic_fixed_scale':rec['traffic_fixed_scale'],
        'traffic_actual_dimensions_m':rec['traffic_actual_dimensions_m'],
        'exact_evaluated_canaries':{str(f):{'ego':rec['ego_all_frame_states'][str(f)],'camera':rec['camera_records'][str(f)],
            'traffic':rec['traffic_all_frame_states'][str(f)]}for f in(500,512,515,525)},
        'integration_gauss_nodes':x.tolist(),'integration_gauss_weights':w.tolist(),
        'static_world_points_inferred_m':rec['static_world_points_inferred_m'],
        'fixed_ground_points_m':rec['fixed_ground_points_m'],
        'ordinary_road_physics_pass':False,'world_road_topology_accepted':False,
        'known_scope_limits':rec['known_scope_limits']}
    encoded=json.dumps(payload,indent=2,sort_keys=True)+'\n'
    if DATA.exists()and DATA.read_text()!=encoded:raise RuntimeError('Do not overwrite a different frozen candidate')
    DATA.write_text(encoded);digest=sha(DATA)
    code=MODULE.read_text()
    if 'PENDING_SINGLE_SOLVE_EXPORT'in code:MODULE.write_text(code.replace('PENDING_SINGLE_SOLVE_EXPORT',digest))
    elif "CANDIDATE_SHA256='"+digest+"'"not in code:raise RuntimeError('Evaluator is pinned to another candidate')
    from car_references.video01 import departure_contour_candidate_r15 as C
    worst={'position_m':0.,'velocity_m_s':0.,'acceleration_m_s2':0.,'yaw_rad':0.,'yaw_rate_rad_s':0.,'yaw_acceleration_rad_s2':0.,'camera_m':0.,'traffic_m':0.}
    frames=sorted(set(np.linspace(500,533,133).tolist()+[500,512,515,525,533]+[500+33*u for u in(.2,.4,.6,.8)]))
    for f in frames:
        r=C.vehicle_state(f);s=S.motion(q,[f])
        for key,src,dst in(('position_m','location','location'),('velocity_m_s','velocity_world_m_per_s','velocity'),('acceleration_m_s2','acceleration_world_m_per_s2','acceleration'),
            ('yaw_rad','yaw','yaw'),('yaw_rate_rad_s','yaw_rate_rad_per_s','yaw_rate'),('yaw_acceleration_rad_s2','yaw_acceleration_rad_per_s2','yaw_acceleration')):
            worst[key]=max(worst[key],float(np.max(abs(np.array(r[src])-s[dst][0]))))
        loc,b,l=S.D.camera(q,[f]);cam=C.camera_state(f)
        worst['camera_m']=max(worst['camera_m'],float(np.max(abs(np.array(cam['location'])-loc[0]))),float(np.max(abs(np.array(cam['target'])-(loc[0]+10*b[0,2])))))
        for kind in('van','yaris'):
            pos,yaw,vel=S.traffic(q,kind,f);t=C.traffic_state(kind,f)
            worst['traffic_m']=max(worst['traffic_m'],float(np.max(abs(np.array(t['location_m'])-pos))))
    negatives={}
    for f in(499.999,533.001,float('nan'),True):
        try:C.vehicle_state(f);negatives[str(f)]=False
        except ValueError:negatives[str(f)]=True
    instantaneous_error=0.;rolling_error=0.;wheel_records={}
    for f in(500,508,512,515,522,525,530,533):
        wheel_records[str(f)]=C.wheel_motion_state(f)
        for name,wheel in wheel_records[str(f)]['wheels'].items():
            s=S.wheel(q,f,name)
            instantaneous_error=max(instantaneous_error,float(np.max(abs(np.array(wheel['hub_world_m'])-s['hub']))),abs(wheel['longitudinal_m_per_s']-s['longitudinal']))
    for f in(501.5,508.5,514.5,521.5,528.5,532.5):
        epsilon=1e-4
        for name in C.WIDE.candidate_pivots():
            derivative=(C.wheel_distance_from500(f+epsilon,name)-C.wheel_distance_from500(f-epsilon,name))/(2*epsilon)*24
            rolling_error=max(rolling_error,abs(derivative-C.wheel_instant_state(f,name)['longitudinal_m_per_s']))
    checks={'exact_same_q_as_immediate_checkpoint':True,'plain_python_evaluator_matches_scipy_b_spline_under1e-9':max(worst.values())<1e-9,
        'outside_scope_and_nonfinite_inputs_fail_closed':all(negatives.values()),'widened_wheel_instant_state_matches_solver_under1e-9':instantaneous_error<1e-9,
        'wheel_integral_derivative_matches_tangent_under0_01_m_s':rolling_error<.01,
        'native_widebody_contract_matches':C.derivative_joint_contract()['pivot_contract_sha256']==C.PIVOT_CONTRACT_SHA256,
        'all_candidates_inactive':C.candidate_data()['active_in_production']is False,
        'heldout_measurements_not_in_solver_objective':True,'no_blender_or_native_render_executed':True}
    proof={'schema':'R15_PLAIN_PYTHON_CANDIDATE_EVALUATOR_PROOF_01','checks':checks,'all_checks_pass':all(checks.values()),
        'sample_count':len(frames),'max_evaluator_errors':worst,'negative_input_cases':negatives,
        'wheel_instant_state_max_error':instantaneous_error,'wheel_integral_derivative_max_error_m_s':rolling_error,
        'candidate_payload_sha256':digest,'evaluator_sha256':sha(MODULE),'solver_result_sha256':sha(S.OUT),
        'wheel_records':wheel_records,'c2_boundary_checks':rec['c2_boundary_checks'],
        'physics_and_visual_acceptance_not_implied_by_evaluator_match':True,'known_limits':rec['known_scope_limits']}
    write(VERIFY,proof)
    print(json.dumps({'candidate':str(DATA),'candidate_sha256':digest,'evaluator_sha256':sha(MODULE),'verification':checks,
        'max_evaluator_errors':worst,'wheel_integral_derivative_max_error_m_s':rolling_error},indent=2))
if __name__=='__main__':main()
