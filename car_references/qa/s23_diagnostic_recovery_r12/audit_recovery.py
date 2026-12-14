"""Offline R12S failure measurements and diagnostic-gate checks; no Blender.

Run from the repository root with:
python -m car_references.qa.s23_diagnostic_recovery_r12.audit_recovery
The public evidence lock contains actual log/receipt hashes, never source pixels.
"""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import json

from car_references.qa.audit_v01_s23_departure_contact_history import legacy_callback
from car_references.qa.audit_v01_s23_optics_diagnostic_static import audit as optics_audit
from car_references.video01 import departure_contact_history as history
from car_references.video01 import departure_pose_diagnostic as diagnostic

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    locks=json.loads((HERE/'ACTUAL_FAILURE_EVIDENCE_LOCKS.json').read_text())
    source=ROOT/'car_references/video01/location_city.py'
    tree=ast.parse(source.read_text())
    road=next(node for node in ast.walk(tree) if isinstance(node,ast.Call)
        and isinstance(node.func,ast.Attribute) and node.func.attr=='box'
        and node.args and isinstance(node.args[0],ast.Constant)
        and node.args[0].value=='Sale road continuous surface')
    centre=ast.literal_eval(road.args[1]);size=ast.literal_eval(road.args[2])
    low=[c-s/2 for c,s in zip(centre,size)]
    high=[c+s/2 for c,s in zip(centre,size)]
    assert abs(high[2])<1.e-12
    assert not road.keywords and len(road.args)==4  # Plain native C.box; no bevel/rotation.
    path=ROOT/'car_references/video01/departure_contact_history.py'
    assert sha(path)==locks['preserved_contact_history_sha256']
    pose=legacy_callback();geometry=history.deposit_geometry(533,pose)
    rows={}
    for wheel,row in geometry.items():
        outside=[]
        for sample in row['samples']:
            point=sample['contact_world_m']
            miss=max(low[0]-point[0],point[0]-high[0],
                     low[1]-point[1],point[1]-high[1],0.)
            if miss>0:
                outside.append({'frame':sample['frame'],'contact_world_m':point,
                                'distance_outside_road_rectangle_m':miss})
        rows[wheel]={'sample_count':len(row['samples']),
            'outside_count':len(outside),'outside_samples':outside,
            'maximum_outside_distance_m':max((r['distance_outside_road_rectangle_m']
                                             for r in outside),default=0.),
            'current_contacts_by_canary':{str(f):history.rear_contact(f,wheel,pose)
                                        for f in diagnostic.ALLOWED_FRAMES}}
    assert rows['rear_left']['outside_count']==25
    assert rows['rear_right']['outside_count']==0
    assert rows['rear_left']['outside_samples'][0]['frame']==503.
    assert rows['rear_left']['outside_samples'][-1]['frame']==506.
    predicted={str(f):{w:sum(sample['frame']<=f for sample in row['outside_samples'])
                      for w,row in rows.items()}for f in diagnostic.ALLOWED_FRAMES}
    contract={'schema':diagnostic.PREBUILD_SCHEMA,'enabled':True,
        'frame_zero_based':500,'excluded_builders':list(diagnostic.EXCLUDED_BUILDERS),
        'production_history_guard_unchanged':True,'production_motion_callback_supplied':False}
    valid=0
    for frame in diagnostic.ALLOWED_FRAMES:
        value=deepcopy(contract);value['frame_zero_based']=frame
        diagnostic._validate_prebuild_contract(value,frame);valid+=1
    cases=[('missing',None,500),('wrong type',True,500)]
    mutations={'schema':'wrong','enabled':False,'frame_zero_based':True,
               'excluded_builders':['build_departure_tire_deposits'],
               'production_history_guard_unchanged':False,
               'production_motion_callback_supplied':True}
    for key,value in mutations.items():
        bad=deepcopy(contract);bad[key]=value;cases.append((key,bad,500))
    cases.append(('frame identity',deepcopy(contract),508))
    bad=deepcopy(contract);bad['frame_zero_based']=501
    cases.append(('unsupported frame',bad,501))
    rejected=[]
    for label,value,frame in cases:
        try:diagnostic._validate_prebuild_contract(value,frame)
        except RuntimeError:rejected.append(label)
        else:raise AssertionError('Prebuild contract accepted invalid case: '+label)
    helper=ROOT/'car_references/video01/departure_pose_diagnostic.py'
    helper_tree=ast.parse(helper.read_text())
    apply=next(n for n in helper_tree.body if isinstance(n,ast.FunctionDef)
               and n.name=='apply_s23_pose_diagnostic')
    checks=[n.lineno for n in ast.walk(apply)if isinstance(n,ast.Call)
            and isinstance(n.func,ast.Name)and n.func.id=='_validate_prebuild_contract']
    root_updates=[n.lineno for n in ast.walk(apply)if isinstance(n,ast.Assign)
                  and any(isinstance(t,ast.Attribute)and isinstance(t.value,ast.Name)
                          and t.value.id=='root'and t.attr=='location'for t in n.targets)]
    assert len(checks)==1 and checks[0]<min(root_updates)
    optics=optics_audit()  # Return only; do not overwrite the frozen R12S audit.
    result={'schema':'V01_R12S_STATIC_DIAGNOSTIC_BUILD_RECOVERY_OFFLINE_01',
        'status':'OFFLINE_CAUSE_AND_SCOPE_CHECK_ONLY_NATIVE_RECOVERY_PENDING',
        'actual_failure_evidence':locks,'unchanged_road_box':{'centre_m':centre,
            'size_m':size,'min_world_m':low,'max_world_m':high},
        'legacy_contact_history':rows,'predicted_old_history_outside_count_by_canary':predicted,
        'observed_failure_stage':'ordinary environment build before diagnostic helper',
        'native_failure_sample_coordinate_recorded':False,
        'interpretation':'The actual logs report the road-BVH guard exception. The unchanged source path has25 left-rear samples outside the road rectangle, sufficient to trigger that guard. Failed logs do not expose the exact first native hit/normal.',
        'diagnostic_contract_valid_cases':valid,'diagnostic_contract_invalid_cases_rejected':rejected,
        'contract_check_precedes_car_mutation':True,'optics_pure_audit':optics,
        'production_history_guard_unchanged':True,'production_motion_fixed':False,
        'source_hashes':{str(p.relative_to(ROOT)):sha(p)for p in (source,path,helper)},
        'native_runtime_guards_pending':['Builder flag is passed only for explicit env_canary diagnostic frames',
            'No legacy S23 puffs, VDB or tire deposits exist after diagnostic build',
            'All four canonical tires hit original road at each static pose',
            'Camera basis/gate and mesh/UV/material preservation checks',
            'Re-exported diagnostics and assemblers reject static pose frames'],
        'quality_pass':False}
    return result


if __name__=='__main__':
    result=run();path=HERE/'RECOVERY_OFFLINE_MEASUREMENTS.json'
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'output':str(path),'outside_counts':{w:r['outside_count']for w,r in result['legacy_contact_history'].items()},
        'maximum_outside_m':result['legacy_contact_history']['rear_left']['maximum_outside_distance_m'],
        'valid_contracts':result['diagnostic_contract_valid_cases'],
        'invalid_contracts_rejected':len(result['diagnostic_contract_invalid_cases_rejected']),
        'quality_pass':False},indent=2))
