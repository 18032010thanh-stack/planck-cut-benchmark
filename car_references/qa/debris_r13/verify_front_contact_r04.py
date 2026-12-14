"""Pure compatibility/scope proof; no fit, Blender or native render."""
from pathlib import Path
import argparse
import hashlib
import json
import tempfile
import numpy as np
from .fit_front_contact_r04 import Model
from .export_front_contact_r04 import strict_contact_physics
from ...video01 import front_shell_contact_r04 as runtime


def main():
    p=argparse.ArgumentParser();p.add_argument('--asset',required=True);args=p.parse_args()
    here=Path(__file__).resolve().parent
    run=json.loads((here/'FRONT_CONTACT_R04_RAW_SOLVE.json').read_text());q=np.array(run['q_result'])
    m=Model(args.asset);frames=np.linspace(587,606,1521);C,V,A,R,W,AL=m.state(q,frames)
    err_c=err_r=0.;contact=[]
    for i,f in enumerate(frames):
        row=runtime.evaluate_pose(f,diagnostic_only=True)
        err_c=max(err_c,float(np.max(np.abs(np.array(row['COM_world_m'])-C[i]))))
        err_r=max(err_r,float(np.max(np.abs(np.array(row['rotation_matrix'])-R[i]))))
        if f>=599:contact.append(row['contact_vertex_world_m'])
    contact=np.array(contact);worldz=np.einsum('nij,vj->nvi',R,m.hull)[:,:,2]+C[:,None,2]
    negatives=[]
    for frame,flag in [(573,True),(623,True),(587,False),(float('nan'),True)]:
        try:runtime.evaluate_pose(frame,diagnostic_only=flag)
        except ValueError:negatives.append({'frame':str(frame),'diagnostic_only':flag,'rejected':True})
        else:raise AssertionError('Scope guard accepted an invalid request')
    oldpath=runtime.PAYLOAD_PATH;oldcache=runtime._CACHE
    with tempfile.TemporaryDirectory()as td:
        changed=Path(td)/'changed.json';changed.write_bytes(oldpath.read_bytes()+b'\n')
        runtime.PAYLOAD_PATH=changed;runtime._CACHE=None
        try:runtime.payload()
        except RuntimeError:tamper=True
        else:raise AssertionError('Payload hash guard accepted changed bytes')
        finally:runtime.PAYLOAD_PATH=oldpath;runtime._CACHE=oldcache
    air_counts=[];post_contact=[]
    for mass in [8.,12.,16.]:
        m.mass=mass;m.I=m.g['inertia']*mass/12.;pp=strict_contact_physics(m,q,frames)
        air=frames<599;ground=~air
        air_counts.append(sum(g['active']for f,g in zip(frames,pp['ground'])if f<599))
        post_contact.append({'mass_kg':mass,
            'maximum_residual_aero_force_N_after_contact':float(np.linalg.norm(pp['aero_force_world_N'][ground],axis=1).max()),
            'maximum_residual_aero_torque_Nm_after_contact':float(np.linalg.norm(pp['aero_torque_world_Nm'][ground],axis=1).max()),
            'maximum_positive_aero_power_W_after_contact':float(pp['aero_power_W'][ground].max()),
            'air_phase_ground_force_allocations':int(air_counts[-1])})
    checks={'runtime_matches_immutable_pose_within_1e_11':max(err_c,err_r)<1e-11,
        'all_scope_negative_checks_reject':all(x['rejected']for x in negatives),
        'changed_payload_bytes_rejected':tamper,
        'all_exact_metric_vertices_above_slab':float(worldz.min())>=.14-1e-12,
        'actual_source_contact_corner_on_slab_after599':float(np.max(np.abs(contact[:,2]-.14)))<1e-12,
        'contact_path_inside_existing_slab_XY_bounds':bool(np.all((contact[:,0]>=1.15)&(contact[:,0]<=5.35)&(np.abs(contact[:,1])<=90))),
        'no_support_force_before_explicit_contact_mode':not any(air_counts),
        'stable_rest_support_weights_positive':min(m.rest['static_load_barycentrics'])>0,
        'exact_licensed_geometry_counts':(len(m.g['vertices']),len(m.g['triangles']))==(3331,6105)}
    if not all(checks.values()):raise AssertionError(checks)
    proof={'schema':'V01_S24_FRONT_CONTACT_R04_PURE_INTEGRATION_PROOF','checks':checks,
        'maximum_COM_runtime_difference_m':err_c,'maximum_rotation_matrix_runtime_difference':err_r,
        'sample_count':len(frames),'minimum_mesh_world_z_m':float(worldz.min()),
        'contact_path_bounds_world_m':np.r_[contact.min(0),contact.max(0)].tolist(),
        'source_asset_sha256':m.data['asset_sha256'],'runtime_source_sha256':hashlib.sha256(Path(runtime.__file__).read_bytes()).hexdigest(),
        'candidate_payload_sha256':runtime.PAYLOAD_SHA256,'raw_solve_source_hash_preserved':
            hashlib.sha256(Path(__file__).with_name('fit_front_contact_r04.py').read_bytes()).hexdigest()==run['script_sha256'],
        'negative_cases':negatives,'post_contact_residual_wrenches':post_contact,
        'native_Blender_executed':False,'native_existing_slab_BVH_pending':True,
        'physical_motion_pass':False,'overall_visual_pass':False,
        'scope':'Proof of exact evaluator, rigid geometry and narrow diagnostic guards; not a force/motion acceptance.'}
    out=here/'FRONT_CONTACT_R04_INTEGRATION_PROOF.json';out.write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof,indent=2))


if __name__=='__main__':main()
