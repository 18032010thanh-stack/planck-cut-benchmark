"""Pure identity/remap/persistence-contract checks; never import or run Blender.

The BMesh setter/codec and an actual save/reopen remain GitHub native gates.
Synthetic UV and distinguishable per-face values stress the correspondence;
they are fixtures, not measurements claimed from the production zero-UV mesh.
"""
from __future__ import annotations
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys


ROOT=Path(__file__).resolve().parents[3]
REL='car_references/video01/dirty_kidney_winding_refinement.py'
BASELINE_SHA='ac019219990d7b743bbcda69e53a346f367670cd6d257141c68b0997e2f63230'
BASELINE_COMMIT='2083f2e887ac00355a13bfebb597da5dbfb1fdb6'
BASELINE=ROOT.parent/'analysis/dirty_normal_research_r12/dirty_kidney_winding_T1_baseline.py'
DIAGNOSTIC=ROOT.parent/'evidence/r12t1_native/car-native-audit-49191807288-1/car_native_audit/receipts/dirty_kidney_diagnostics/F000195_normal_failure.json'
DIAGNOSTIC_SHA='5a94d365b02a31b439e2e3201e7256837386b6858139c6496ccbc32a861165d0'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


class Material:
    def __init__(self,name):self.name_full=name


class Object(dict):
    type='MESH'


def fails(fn):
    try:fn()
    except RuntimeError as exc:return str(exc)
    raise AssertionError('A deliberate invalid contract was not rejected')


def make_state(m,source,faces):
    normals={(i,v):tuple(source['normals'][v]) for i,f in enumerate(faces) for v in f}
    selected_keys={m._triangle_key(source['faces'][i]) for i in source['selected_faces']}
    indices=tuple(1 if m._triangle_key(f) in selected_keys else i%3 for i,f in enumerate(faces))
    # Every corner is distinct in this synthetic UV fixture. Production has no UV.
    uv={'SYNTHETIC_CORNER_SENTINEL':{(i,v):(i/20000.,v/30000.) for i,f in enumerate(faces) for v in f}}
    edges={tuple(sorted((a,b))):False for f in faces for a,b in zip(f,f[1:]+f[:1])}
    return {'positions':source['positions'],'position_sha256':m._sha_points(source['positions']),
        'faces':tuple(faces),'normals':normals,'uv':uv,
        'materials':tuple(Material('sentinel_'+str(i)) for i in range(3)),
        'material_indices':indices,'object_material_slots':(),
        'smooth':(True,)*len(faces),'has_custom_normals':True,
        'transform':(1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.),'hide_flags':(False,False),
        'loop_indices_by_corner':{(i,v):3*i+k for i,f in enumerate(faces) for k,v in enumerate(f)},
        'geometric_normals':tuple((float(i),1.,0.) for i in range(len(faces))),
        'polygon_areas':tuple((i+1.)*1e-9 for i in range(len(faces))),
        'edge_sharp_by_vertices':edges,'normal_attributes':(('custom_normal','CORNER','INT16_2D'),)}


def simulate_complete_record_move(m,before,selected,plan):
    """Independent hypothetical reversal/swap of complete records, no BMesh."""
    forward=plan['before_to_after_native_index'];selected=set(selected)
    state=dict(before)
    faces=[None]*len(forward)
    for old,new in enumerate(forward):
        faces[new]=before['faces'][old][::-1] if old in selected else before['faces'][old]
    state['faces']=tuple(faces)
    for key in ('smooth','material_indices','geometric_normals','polygon_areas'):
        values=[None]*len(forward)
        for old,new in enumerate(forward):values[new]=before[key][old]
        state[key]=tuple(values)
    state['normals']={(forward[f],v):n for (f,v),n in before['normals'].items()}
    state['uv']={name:{(forward[f],v):uv for (f,v),uv in rows.items()} for name,rows in before['uv'].items()}
    state['loop_indices_by_corner']={(i,v):3*i+k for i,f in enumerate(state['faces']) for k,v in enumerate(f)}
    return state


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path,default=BASELINE)
    parser.add_argument('--diagnostic',type=Path,default=DIAGNOSTIC)
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('T1_FACE_RECORD_CANDIDATE_PROOF.json'))
    args=parser.parse_args()
    baseline_bytes=(args.baseline.read_bytes() if args.baseline.exists() else
                    subprocess.check_output(['git','show',BASELINE_COMMIT+':'+REL],cwd=ROOT))
    assert hashlib.sha256(baseline_bytes).hexdigest()==BASELINE_SHA and sha(args.diagnostic)==DIAGNOSTIC_SHA
    m=load(ROOT/REL,'candidate_pure');binder=load(ROOT/'car_references/video01/dirty_source_binding.py','binding_pure')
    source=m._source_contract();contract=binder.source_mesh_contracts([m.SOURCE_PART])[m.SOURCE_PART]
    diagnostic=json.loads(args.diagnostic.read_text())
    old_ast=ast.parse(baseline_bytes.decode());new_ast=ast.parse((ROOT/REL).read_text())
    funcs=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
    old,new=funcs(old_ast),funcs(new_ast)
    preserved=('_source_contract','_sha_points','_edge_winding','_same_cycle','_signed_volume',
               '_native_state','_diagnostic_error_stats','_normal_summary')
    assert all(old[name]==new[name] for name in preserved)
    assert m.NORMAL_VECTOR_LIMIT==.008 and m.OPPOSED_DOT_LIMIT==-.25 and m.SOURCE_POSITION_LIMIT_M==1e-6
    assert m.SELECTED_FACE_COUNT==2418 and m.SOURCE_FACE_COUNT==16128 and m.NATIVE_FACE_COUNT==16124
    assert m.SELECTED_FACE_SHA256=='8056c2c15458f29e483621df1e6947fde140bb69385a2ddba2687acabc0debd3'
    unique={}
    for face in source['faces']:unique.setdefault(m._triangle_key(face),face)
    native=tuple(unique.values());assert len(native)==16124
    cases=[]
    for offset in (0,100):
        faces=native[offset:]+native[:offset]
        # Alternate cyclic starts prove identity is not an ordered-vertices key.
        faces=tuple(f[i%3:]+f[:i%3] for i,f in enumerate(faces))
        mapping,binding=binder.bind_native_triangles(faces,len(source['positions']),contract)
        before=make_state(m,source,faces)
        selected=tuple(sorted(mapping[i] for i in source['selected_faces']))
        plan=m._fan_entry_permutation(before,source,mapping,selected)
        assert plan['changed_first_incidence_source_vertices']==[11642]
        assert len(plan['swapped_source_faces'])==2
        post=simulate_complete_record_move(m,before,selected,plan)
        aligned=m._identity_view(post,before,plan)
        assert m._raw_mapping_from_faces(post['faces'],source['faces'])==plan['raw_to_native_after']
        assert set(aligned['normals'])==set(before['normals']) and len(aligned['normals'])==48372
        for field in ('position_sha256','normals','uv','materials','material_indices','smooth',
                      'object_material_slots','has_custom_normals','transform','hide_flags',
                      'geometric_normals','polygon_areas','edge_sharp_by_vertices'):
            assert aligned[field]==before[field],field
        assert all(m._same_cycle(aligned['faces'][i],f[::-1] if i in selected else f) for i,f in enumerate(before['faces']))
        assert sum(post['faces'][i]!=before['faces'][i] for i in range(len(faces)) if i not in selected)==0
        # Normal/UV targets are indexed exactly as the production setter uses.
        targets={(m._triangle_key(before['faces'][i]),v):value for (i,v),value in before['normals'].items()}
        uv_targets={(m._triangle_key(before['faces'][i]),v):value for (i,v),value in before['uv']['SYNTHETIC_CORNER_SENTINEL'].items()}
        for i,face in enumerate(post['faces']):
            for v in face:
                assert targets[(m._triangle_key(face),v)]==post['normals'][(i,v)]
                assert uv_targets[(m._triangle_key(face),v)]==post['uv']['SYNTHETIC_CORNER_SENTINEL'][(i,v)]
        shells=[]
        for bar in source['bars']:
            ids=tuple(mapping[i] for i in bar['faces'])
            old_faces=tuple(before['faces'][i] for i in ids)
            new_faces=tuple(aligned['faces'][i] for i in ids)
            old_volume=m._signed_volume(before['positions'],old_faces)
            new_volume=m._signed_volume(aligned['positions'],new_faces)
            assert new_volume>0 and abs(abs(old_volume)-new_volume)<1e-10
            assert m._edge_winding(old_faces)==m._edge_winding(new_faces)
            shells.append({'side':bar['side'],'raw_faces':len(ids),'volume_m3':new_volume})
        bad=dict(post);bad['faces']=post['faces'][1:]+post['faces'][:1]
        mismatch=fails(lambda:m._identity_view(bad,before,plan))
        cases.append({'native_face_array_rotation_offset':offset,'alternate_cycle_starts':True,
            'resolved_native_pair':[row['native_polygon_before'] for row in plan['swapped_source_faces']],
            'changed_first_incidence_source_vertices':plan['changed_first_incidence_source_vertices'],
            'raw_to_native_before_sha256':plan['raw_to_native_before_sha256'],
            'raw_to_native_after_sha256':plan['raw_to_native_after_sha256'],
            'full_48372_corner_identity_and_normal_target_exact':True,'synthetic_uv_all_corners_exact':True,
            'all_material_smooth_area_geometric_metric_records_follow_identity':True,
            'unselected_faces_same_order_and_cycle':13706,'closed_shells':shells,
            'wrong_actual_record_order_rejected':mismatch})
        if offset==0:canonical=(before,selected,plan,post,mapping)
    before,selected,plan,post,mapping=canonical
    rejections={}
    for name,edit in (
        ('sharp_edge',lambda s:s['edge_sharp_by_vertices'].__setitem__((11641,11642),True)),
        ('one_pivot_target_normal_changed',lambda s:s['normals'].__setitem__((mapping[9244],11642),(1.,0.,0.))),
        ('one_fan_material_changed',lambda s:s.__setitem__('material_indices',tuple(2 if i==mapping[9244] else v for i,v in enumerate(s['material_indices'])))),
        ('flat_fan_face',lambda s:s.__setitem__('smooth',tuple(False if i==mapping[9244] else v for i,v in enumerate(s['smooth']))))):
        bad=copy.deepcopy(before);edit(bad)
        rejections[name]=fails(lambda:m._fan_entry_permutation(bad,source,mapping,selected))
    rejections['missing_selected_swap_face']=fails(lambda:m._fan_entry_permutation(before,source,mapping,[i for i in selected if i!=mapping[9244]]))
    shifted=list(before['faces']);a,b=mapping[9243],mapping[9244]
    shifted[b],shifted[b+1]=shifted[b+1],shifted[b]
    nonadj=make_state(m,source,shifted);nonadjmap=m._raw_mapping_from_faces(shifted,source['faces'])
    rejections['nonadjacent_native_pair']=fails(lambda:m._fan_entry_permutation(nonadj,source,nonadjmap,[nonadjmap[i] for i in source['selected_faces']]))
    identity=m._fan_entry_permutation(before,source,mapping,())
    assert not identity['applied'] and identity['raw_to_native_before']==identity['raw_to_native_after']
    # Failure evidence must map both swapped faces back to the correct actual
    # post-native records, including the complete incident fan.
    actual_row=next(row for row in diagnostic['top20_largest_corner_errors'] if row['source_vertex']==11642)
    old=actual_row['before_normal'];middle=actual_row['after_bmesh_before_setter_normal'];new_normal=actual_row['after_normal']
    failure_before=copy.deepcopy(before);failure_native=copy.deepcopy(post);middle_native=copy.deepcopy(post)
    for raw in m.FAN_ENTRY_INCIDENT_RAW_FACES:
        first=mapping[raw];last=plan['before_to_after_native_index'][first]
        failure_before['normals'][(first,11642)]=tuple(old)
        failure_native['normals'][(last,11642)]=tuple(new_normal)
        middle_native['normals'][(last,11642)]=tuple(middle)
    failure_after=m._identity_view(failure_native,failure_before,plan)
    failure_middle=m._identity_view(middle_native,failure_before,plan)
    payload=m._normal_failure_payload(failure_before,failure_after,set(selected),mapping,source,math.dist(old,new_normal),
        ['sentinel_0','sentinel_1','sentinel_2'],failure_middle,plan)
    assert payload['above_limit_corner_count']==6 and payload['stage_corner_identity_keys_unchanged']
    for row in payload['top20_largest_corner_errors'][:6]:
        raw=row['source_raw_face_ids'][0]
        assert row['source_triangle_key']==m._triangle_key(source['faces'][raw])
        assert row['native_polygon_after_setter']==plan['raw_to_native_after'][raw]
    # Pure verifier contract: substitute only the observation reader, not bpy.
    obj=Object(sourcePart=m.SOURCE_PART)
    saved={'revision':m.REVISION,'normal_vector_limit':.008,'post_native_fingerprint':m._state_fingerprint(post),
           'face_record_permutation':plan,'native_corner_normal_max_vector_error':.0001}
    vehicle={'root':{'vehicle_state':'dirty','dirty_kidney_winding_r12_json':json.dumps(saved)},'objects':[obj]}
    original_reader=m._native_state
    try:
        m._native_state=lambda _:post
        verified=m.verify_dirty_kidney_winding_persistence(vehicle)
        assert verified['verified']
        corrupted=copy.deepcopy(post);corner=next(iter(corrupted['normals']));corrupted['normals'][corner]=(0.,0.,1.)
        m._native_state=lambda _:corrupted
        rejections['post_save_normal_fingerprint_mutation']=fails(lambda:m.verify_dirty_kidney_winding_persistence(vehicle))
    finally:m._native_state=original_reader
    noops={str(state):m.refine_dirty_kidney_winding({'root':{'vehicle_state':state}}) for state in ('clean','repair','bare_metal',None)}
    assert all(not row['applied'] for row in noops.values())
    assert 'bpy' not in sys.modules and 'bmesh' not in sys.modules
    report={'schema':'V01_R12_T1_FACE_RECORD_CANDIDATE_PURE_PROOF_R01',
        'status':'PURE_IDENTITY_REMAP_CHECKS_COMPLETE_NATIVE_BMESH_CODEC_AND_REOPEN_PENDING',
        'module_sha256':sha(ROOT/REL),'probe_sha256':sha(__file__),'baseline_module_sha256':BASELINE_SHA,
        'actual_T1_diagnostic_sha256':DIAGNOSTIC_SHA,'source_asset_sha256':m.ASSET_SHA256,
        'unchanged_AST_functions':preserved,'guard_limits':{'normal_vector':.008,'position_m':1e-6,'opposed_dot':-.25},
        'source_faces':16128,'native_unique_faces':16124,'selected_faces':2418,'full_corner_targets':48372,
        'cases':cases,'invalid_contract_rejections':rejections,'identity_plan_for_empty_selection':True,
        'failure_diagnostic_synthetic_replay':{'actual_T1_corner_normals_used':True,'above_limit_corners':6,
            'max_error':payload['max_vector_error'],'source_and_actual_native_indices_correct':True},
        'persistence_verifier_synthetic_observation_test':verified,'non_dirty_exact_noops':noops,
        'production_zero_UV_contract_preserved':True,'extra_UV_data_in_this_probe_is_only_a_fixture':True,
        'local_Blender_executed':False,'native_BMesh_or_codec_pass':False,'actual_save_reopen_pass':False,'visual_pass':False}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','module_sha256','source_faces','native_unique_faces','selected_faces','full_corner_targets','native_BMesh_or_codec_pass','actual_save_reopen_pass')},indent=2))


if __name__=='__main__':main()
