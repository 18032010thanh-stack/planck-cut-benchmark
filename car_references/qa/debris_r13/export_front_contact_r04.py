"""Export the one R04 result; never invokes a pose optimizer or Blender."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import shutil
import numpy as np
from scipy.spatial.transform import Rotation
from .fit_front_contact_r04 import Model, CONTACT_FRAME
from .fit_front_aero_r03 import ORIGIN,PIVOT,R593,KNOT_FRAMES,DATA,segment_distance,hash_file

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]


def native_old(frame,com):
    source=REPO/'car_references/video01/crash_debris.py'
    tree=ast.parse(source.read_text());poses=None
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name)and t.id=='POSES'for t in node.targets):
            poses=ast.literal_eval(node.value)['front_assembly'];break
    assert poses
    if frame<=poses[0][0]:key=poses[0];p,r=np.array(key[1]),np.array(key[2])
    elif frame>=poses[-1][0]:key=poses[-1];p,r=np.array(key[1]),np.array(key[2])
    else:
        for a,b in zip(poses,poses[1:]):
            if a[0]<=frame<=b[0]:
                t=(frame-a[0])/(b[0]-a[0]);p=(1-t)*np.array(a[1])+t*np.array(b[1]);r=(1-t)*np.array(a[2])+t*np.array(b[2]);break
    rotation=Rotation.from_euler('xyz',r,degrees=True)
    return ORIGIN+p+rotation.apply(com-PIVOT),rotation.as_matrix()


def jsonable(v):
    if isinstance(v,np.ndarray):return v.tolist()
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,dict):return {k:jsonable(x)for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [jsonable(x)for x in v]
    return v


def strict_contact_physics(model,q,frames):
    """Do not let the R03 10um equality tolerance start R04 support early.

    The pose solve never calls physics(), so this tightens exported force
    accounting only; the saved objective, controls and raw result stay exact.
    """
    p=model.physics(q,frames);air=np.asarray(frames)<CONTACT_FRAME
    world_tau=np.einsum('nij,nj->ni',p['rotation'],p['required_torque_body_Nm'])
    p['aero_force_world_N'][air]=p['required_force_N'][air]
    p['aero_torque_world_Nm'][air]=world_tau[air]
    for i in np.flatnonzero(air):
        p['ground'][i]={'active':False,'contact_points_world_m':[],
            'normal_world':[0.,0.,1.],'min_gap_m':float(p['min_z_m'][i]-.14),
            'force_world_N':[0.,0.,0.],'torque_world_Nm':[0.,0.,0.],
            'strict_R04_contact_mode_not_started':True}
    omega=np.einsum('nij,nj->ni',p['rotation'],p['omega_body'])
    p['aero_power_W']=np.sum(p['aero_force_world_N']*p['velocity'],axis=1)+np.sum(p['aero_torque_world_Nm']*omega,axis=1)
    return p


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--asset',required=True);parser.add_argument('--work',required=True)
    args=parser.parse_args();work=Path(args.work);m=Model(args.asset)
    run=json.loads((work/'R04_ONE_SOLVE_RESULT.json').read_text());q=np.array(run['q_result'])
    if run['optimizer_runs']!=1 or run['nfev']>85:raise ValueError('Not the frozen one-run candidate')
    controls,rotcontrols=m.controls(q)
    cc,vv,aa,rr,ww,al=super(Model,m).state(q,[CONTACT_FRAME]);gz,gv,ga=m._ground_z(rr,ww,al)
    T=(CONTACT_FRAME-598)/24;d0=gz[0]-cc[0,2];d1=gv[0]-vv[0,2];d2=ga[0]-aa[0,2]
    blend=[10*d0-4*T*d1+.5*T*T*d2,-15*d0+7*T*d1-T*T*d2,6*d0-3*T*d1+.5*T*T*d2]
    semantic=[]
    for row in m.data['semantic_points']+m.data['holdout_semantic_points']:
        f=row['frame'];C,_,_,R,_,_=m.state(q,[f]);uv,_=m.project([m.pins[row['feature']]],f,C[0],R[0])
        oldc,oldr=native_old(f,m.com);olduv,_=m.project([m.pins[row['feature']]],f,oldc,oldr)
        semantic.append(dict(row,role='holdout'if row in m.data['holdout_semantic_points']else'fit',
            candidate_pixel=uv[0].tolist(),error_vector_px=(uv[0]-row['pixel']).tolist(),
            distance_px=float(np.linalg.norm(uv[0]-row['pixel'])),
            historical_native_projection_distance_px=float(np.linalg.norm(olduv[0]-row['pixel']))))
    curves=[]
    for fs,row in m.data['frames'].items():
        f=int(fs);C,_,_,R,_,_=m.state(q,[f]);uv,_=m.project(m.boundary.reshape(-1,3),f,C[0],R[0])
        oldc,oldr=native_old(f,m.com);old,_=m.project(m.boundary.reshape(-1,3),f,oldc,oldr)
        points=np.array(row['body_boundary_samples_px']);d=segment_distance(points,uv.reshape(-1,2,2));od=segment_distance(points,old.reshape(-1,2,2))
        curves.append({'frame':f,'role':row['role'],'samples':len(points),'RMS_px':float(np.sqrt(np.mean(d*d))),
            'max_px':float(d.max()),'historical_projection_RMS_px':float(np.sqrt(np.mean(od*od))),
            'historical_projection_max_px':float(od.max())})
    dense=np.linspace(587,606,1521);mass_rows=[];dense12=None
    for mass in [8.,12.,16.]:
        m.mass=mass;m.I=m.g['inertia']*mass/12.;p=strict_contact_physics(m,q,dense);air=dense<CONTACT_FRAME
        def maximum(values,mask=np.ones(len(dense),bool)):
            ids=np.flatnonzero(mask);i=ids[np.argmax(values[mask])];return {'value':float(values[i]),'frame':float(dense[i])}
        fn=np.linalg.norm(p['aero_force_world_N'],axis=1);tn=np.linalg.norm(p['aero_torque_world_Nm'],axis=1)
        normal=np.array([g.get('normal_force_N',0.)for g in p['ground']]);dt=(dense[1]-dense[0])/24
        mass_rows.append({'mass_kg':mass,'maximum_required_aero_force_N_air':maximum(fn,air),
            'maximum_force_budget_excess_N_air':maximum(fn-p['force_capacity_N'],air),
            'maximum_required_aero_torque_Nm_air':maximum(tn,air),
            'maximum_torque_budget_excess_Nm_air':maximum(tn-p['torque_capacity_Nm'],air),
            'maximum_positive_aero_mechanical_power_W_air':maximum(p['aero_power_W'],air),
            'maximum_ground_normal_force_N':maximum(normal),'ground_normal_impulse_Ns':float(np.trapezoid(normal,dx=dt)),
            'passive_aerodynamics_feasible_under_declared_necessary_bounds':bool(np.max(fn[air]-p['force_capacity_N'][air])<=1e-6 and np.max(tn[air]-p['torque_capacity_Nm'][air])<=1e-6 and p['aero_power_W'][air].max()<=1e-6)})
        if mass==12:dense12=p
    m.mass=12.;m.I=m.g['inertia'];p=dense12
    C,V,A,R,W,AL=m.state(q,np.arange(587,607));samples=[]
    for i,f in enumerate(range(587,607)):
        world=m.g['vertices']@R[i].T+(C[i]-R[i]@m.com)
        contact=C[i]+R[i]@m.contact_car;uv,depth=m.project(m.g['vertices']-m.com,f,C[i],R[i])
        samples.append({'frame_zero_based':f,'timestamp_seconds':f/24,'COM_world_m':C[i].tolist(),
            'piece_location_local_m':(C[i]-ORIGIN+R[i]@(PIVOT-m.com)).tolist(),
            'rotation_matrix':R[i].tolist(),'rotation_quaternion_xyzw':Rotation.from_matrix(R[i]).as_quat().tolist(),
            'velocity_world_m_s':V[i].tolist(),'acceleration_world_m_s2':A[i].tolist(),
            'omega_body_rad_s':W[i].tolist(),'alpha_body_rad_s2':AL[i].tolist(),
            'min_world_z_m':float(world[:,2].min()),'min_forward_depth_m':float(depth.min()),
            'projected_unclipped_bounds_for_QA_only':np.r_[uv.min(0),uv.max(0)].tolist(),
            'contact_vertex_world_m':contact.tolist(),'contact_gap_m':float(contact[2]-.14),
            'contact_active':f>=CONTACT_FRAME})
    joins=[]
    for f in [598.,599.,606.]:
        for h in [1e-3,1e-4,1e-5,1e-6]:
            left=m.state(q,[f-h]);right=m.state(q,[min(606,f+h)])
            joins.append({'frame':f,'epsilon_frame':h,'differences_position_velocity_acceleration_omega_alpha':[
                float(np.max(np.abs(left[i]-right[i])))for i in [0,1,2,4,5]]})
    max_acc=np.linalg.norm(p['acceleration'],axis=1);imax=int(np.argmax(max_acc));speed=np.linalg.norm(p['velocity'],axis=1)
    physical={'sample_count':len(dense),'step_output_frames':float(dense[1]-dense[0]),
        'maximum_speed_m_s':float(speed.max()),'maximum_acceleration_m_s2':float(max_acc[imax]),
        'maximum_acceleration_frame':float(dense[imax]),'maximum_angular_speed_rad_s':float(np.linalg.norm(p['omega_body'],axis=1).max()),
        'maximum_angular_acceleration_rad_s2':float(np.linalg.norm(p['alpha_body'],axis=1).max()),
        'minimum_vertex_world_z_m':float(p['min_z_m'].min()),'ground_normal_world':[0.,0.,1.],
        'C2_join_epsilon_ladder':joins,'C2_is_analytic_not_a_dynamical_pass':True,'mass_sensitivity':mass_rows,
        'physical_motion_pass':False,'inferred_mass_is_not_used_to_hide_force_or_power_failure':True}
    payload={'schema':'V01_S24_FRONT_CONTACT_R04_DIAGNOSTIC_ONLY','status':'NATIVE_GEOMETRY_AND_MOTION_DIAGNOSTIC_PENDING_PHYSICS_REJECTED',
        'asset_sha256':m.data['asset_sha256'],'reference_video_sha256':m.data['source_video_sha256'],
        'camera_source_sha256':m.data['source_camera_sha256'],'dataset_sha256':hash_file(DATA),'raw_solve_sha256':hash_file(work/'R04_ONE_SOLVE_RESULT.json'),
        'frame_range':[587,606],'post606_static_extension_until':622,'physical_seconds_per_screen_second':1.,
        'degree':3,'knots_frames':KNOT_FRAMES.tolist(),'COM_car_m':m.com.tolist(),'original_animation_pivot_car_m':PIVOT.tolist(),
        'crash_origin_world_m':ORIGIN.tolist(),'center_controls_world_m':controls.tolist(),
        'rotation_chart_controls_rad':rotcontrols.tolist(),'rotation_chart_origin_matrix':R593.as_matrix().tolist(),
        'contact_source_vertex_car_m':(m.contact_car+m.com).tolist(),'contact_frame_inferred':CONTACT_FRAME,
        'contact_ground_z_m':.14,'contact_blend_start_frame':598.,'contact_blend_coefficients_m':blend,
        'rest_support_source_vertex_indices_in_combined_geometry':m.rest['source_vertex_indices'],
        'rest_support_static_barycentrics':m.rest['static_load_barycentrics'],'rest_orientation_change_from_reviewed_old606_degrees':m.rest['normal_alignment_degrees'],
        'geometry_vertices':3331,'geometry_triangles':6105,'geometry_scale':[1.,1.,1.],
        'camera_changed':False,'mesh_changed':False,'lower_fragment_573_identity':'OPEN_NOT_CONSTRAINED',
        'quality_pass':False,'physical_motion_pass':False,'diagnostic_only':True,'known_limits':[
            'F592/F594 contour holdouts improve but still have35–38px RMS at1080x1920.',
            'F596 medium-confidence front-side corner remains~63px away; inspect full rigid silhouette natively.',
            'The explicit C2 grazing-contact bridge creates excessive airborne acceleration/power; passive aero fails even8kg.',
            'No pre587 physical history is authorized by this evaluator; fullS24 continuity remains open.',
            'Native actual mesh/camera/support/occlusion and actual24fps motion remain unverified.'],
        'sampled_motion':samples,'physical_audit_summary':physical}
    report={'schema':'V01_S24_FRONT_CONTACT_R04_AUDIT','one_new_contact_parameterization_optimizer_run':True,
        'native_render_performed':False,'solver_nfev':run['nfev'],'solver_elapsed_seconds':run['elapsed_seconds'],
        'semantic_observations':semantic,'body_boundary_comparisons':curves,'physics':physical,
        'hard593_598_anchors_preserved':True,'actual_new_ground_geometry':False,'new_contact_object':'existing Sale sidewalk slab',
        'pre587_identity_or_continuity_claimed':False,'native_acceptance':False,'motion_acceptance':False}
    (HERE/'FRONT_CONTACT_R04_CANDIDATE.json').write_text(json.dumps(jsonable(payload),indent=2)+'\n')
    (HERE/'FRONT_CONTACT_R04_AUDIT.json').write_text(json.dumps(jsonable(report),indent=2)+'\n')
    shutil.copyfile(work/'R04_ONE_SOLVE_RESULT.json',HERE/'FRONT_CONTACT_R04_RAW_SOLVE.json')
    shutil.copyfile(work/'ONE_SOLVE_RESULT.json',HERE/'FRONT_AERO_R03_REJECTED_RAW_SOLVE.json')
    # Pure geometry overlays: actual source images stay private. These are
    # neither Blender frames nor a substitute for native visibility/motion QA.
    from PIL import Image,ImageDraw
    out=work/'projection_r04';out.mkdir(exist_ok=True)
    for i,f in enumerate(range(587,607)):
        im=Image.open(work/'source'/f'F{f:04d}.png').convert('RGB');draw=ImageDraw.Draw(im)
        uv,_=m.project(m.boundary.reshape(-1,3),f,C[i],R[i])
        for edge in uv.reshape(-1,2,2):
            mid=edge.mean(0)
            if 130<mid[0]<950 and 274<mid[1]<381:continue
            draw.line([tuple(x)for x in edge],fill='#00ffff',width=3)
        for name in ['kidney_negative','kidney_positive']:
            hull=m.component(name,f,C[i],R[i]);draw.line([tuple(v)for v in hull]+[tuple(hull[0])],fill='#ffff00',width=3)
        draw.rectangle((0,1830,1080,1920),fill=(20,20,20));draw.text((15,1840),f'F{f} R04 mathematical projection ONLY | physics REJECTED | no native render',fill='white')
        im.save(out/f'PRIVATE_R04_PROJECTION_{f:06d}.png')
    board=Image.new('RGB',(540*5,1000*2),(20,20,20));bd=ImageDraw.Draw(board)
    for i,f in enumerate([587,588,590,592,593,594,596,598,600,606]):
        im=Image.open(out/f'PRIVATE_R04_PROJECTION_{f:06d}.png').resize((540,960));x=(i%5)*540;y=(i//5)*1000
        board.paste(im,(x,y+40));bd.text((x+10,y+10),f'F{f} '+('HOLDOUT'if f in [592,594,600]else'fit/check'),fill='white')
    board.save(work/'PRIVATE_R04_PROJECTION_BOARD.jpg',quality=90)
    print(json.dumps({'candidate':str(HERE/'FRONT_CONTACT_R04_CANDIDATE.json'),'candidate_sha256':hash_file(HERE/'FRONT_CONTACT_R04_CANDIDATE.json'),
        'audit':str(HERE/'FRONT_CONTACT_R04_AUDIT.json'),'max_acceleration':physical['maximum_acceleration_m_s2'],
        'max_acc_frame':physical['maximum_acceleration_frame'],'minimum_z':physical['minimum_vertex_world_z_m']},indent=2))


if __name__=='__main__':main()
