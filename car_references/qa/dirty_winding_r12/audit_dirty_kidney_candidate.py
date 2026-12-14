"""Pure source/scope/face-correspondence proof for the native winding helper.

The production BMesh operation is intentionally not executed locally. Actual
corner-normal re-encoding, material retention and RNA remain native gates.
"""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import math
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'car_references/qa/dirty_state_r12'))
from audit_dirty_material_fields import read_glb


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def main():
    path=ROOT/'car_references/video01/dirty_kidney_winding_refinement.py'
    m=load_module(path,'dirty_kidney_production_numeric')
    source=m._source_contract();gltf,load=read_glb();v,n,t=load(8)
    assert np.array_equal(v,np.array(source['positions']))
    assert np.array_equal(n,np.array(source['normals']))
    assert np.array_equal(t,np.array(source['faces']))
    assert len(set(tuple(sorted(f)) for f in source['faces']))==16124
    binder=load_module(ROOT/'car_references/video01/dirty_source_binding.py','dirty_kidney_binding_numeric')
    binding_contract=binder.source_mesh_contracts([m.SOURCE_PART])[m.SOURCE_PART]
    assert len(binding_contract['duplicates'])==4
    previous_audit=json.loads(Path(__file__).with_name('KIDNEY_CLOSED_SHELL_AUDIT.json').read_text())
    prior_selected=sorted(i for row in previous_audit['rows'] if row['side']=='minus_x' for i in row['face_indices'])
    assert prior_selected==list(source['selected_faces'])
    noops={state:m.refine_dirty_kidney_winding({'root':{'vehicle_state':state}}) for state in ('clean','repair','bare_metal',None)}
    assert all(not r['applied'] for r in noops.values())
    # Execute only the existing pure attachment functions from the current
    # vehicle source; no bpy import or scene construction occurs.
    vehicle=ROOT/'car_references/video01/vehicle.py';tree=ast.parse(vehicle.read_text())
    names={'_dirty_panel_position','_dirty_attachment_position'}
    functions=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names]
    assert len(functions)==2
    scope={'math':math};exec(compile(ast.Module(body=functions,type_ignores=[]),str(vehicle),'exec'),scope)
    move=scope['_dirty_attachment_position'];points=v.copy()
    for bar in source['bars']:
        for i in bar['vertices']:points[i]=move(source['positions'][i],'kidney_grille')
    cases=[];rng=np.random.default_rng(161242418)
    for permuted in (False,True):
        by_key={}
        for face in source['faces']:
            key=tuple(sorted(face))
            if permuted or key not in by_key:by_key[key]=face
        native=list(by_key.values())
        if permuted:
            native=[native[i] for i in rng.permutation(len(native))]
            native=[f[i%3:]+f[:i%3] for i,f in enumerate(native)]
        mapping,binding_proof=binder.bind_native_triangles(native,len(points),binding_contract)
        native=np.asarray(native,dtype=int);modified=native.copy()
        selected=np.array(sorted(mapping[i] for i in source['selected_faces']))
        assert len(set(selected))==2418
        modified[selected]=modified[selected,::-1]
        unchanged=np.ones(len(native),dtype=bool);unchanged[selected]=False
        assert np.array_equal(native[unchanged],modified[unchanged]) and int(unchanged.sum())==13706
        rows=[]
        for bar in source['bars']:
            ids=[mapping[i] for i in bar['faces']]
            old=tuple(tuple(int(v) for v in native[i]) for i in ids);new=tuple(tuple(int(v) for v in modified[i]) for i in ids)
            a,b=m._edge_winding(old),m._edge_winding(new)
            assert a==b and a['boundary_edges']==a['nonmanifold_edges']==a['same_direction_edges']==0
            before=m._signed_volume(points,old);after=m._signed_volume(points,new)
            assert after>0 and abs(abs(before)-after)<1e-10
            assert all(m._same_cycle(y,x[::-1] if bar['side']=='minus_x' else x) for x,y in zip(old,new))
            rows.append({'side':bar['side'],'vertices':len(bar['vertices']),'faces':len(ids),
                'volume_before_dirty_m3':before,'volume_after_dirty_m3':after,'edge_report':a})
        # Original native polygon index/source vertex identity is independent
        # of selected winding and an arbitrary cyclic loop start.
        keys_before={(i,int(vertex)) for i,face in enumerate(native) for vertex in face}
        keys_after={(i,int(vertex)) for i,face in enumerate(modified) for vertex in np.roll(face,1)}
        assert keys_before==keys_after and len(keys_after)==16124*3
        cases.append({'permuted_with_last_duplicate_retained':permuted,'binding_proof':binding_proof,
            'native_faces':len(native),'source_face_selection_maps_exactly':True,'corner_identity_keys':len(keys_after),
            'unselected_native_faces_exactly_preserved':int(unchanged.sum()),'post_attachment_shells':rows})
    material_manifest=ROOT/'car_references/qa/dirty_state_r12/DIRTY_MATERIAL_FROZEN_FILES.json'
    manifest=json.loads(material_manifest.read_text())
    assert all(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'] for r in manifest['files'])
    report={'schema':'V01_R12_DIRTY_KIDNEY_CANDIDATE_PURE_SCOPE_PROOF','status':'PURE_SOURCE_PROOF_PASS_NATIVE_BMESH_AND_RENDER_PENDING',
        'module_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_asset_sha256':m.ASSET_SHA256,
        'independent_parser_source_positions_normals_faces_equal':True,'source_face_indices_match_closed_shell_audit':True,
        'selected_negative_shells':10,'selected_negative_triangles':len(selected),
        'source_raw_triangles':len(t),'native_validated_triangles':16124,
        'selected_face_id_sha256':m.SELECTED_FACE_SHA256,'unselected_triangles_exactly_preserved':int(unchanged.sum()),
        'native_corner_identity_keys':len(keys_after),'hypothetical_corner_identity_preserved_under_reversal_and_cyclic_start':True,
        'dirty_shared_attachment_function_ast_sha256':hashlib.sha256(ast.dump(ast.Module(body=functions,type_ignores=[]),include_attributes=False).encode()).hexdigest(),
        'source_uv_attribute_absent':set(gltf['meshes'][8]['primitives'][0]['attributes'])=={'POSITION','NORMAL'},
        'validated_native_binding_and_reversal_cases':cases,'early_return_states':noops,
        'material_candidate_frozen_payloads_unchanged':True,'material_manifest_sha256':hashlib.sha256(material_manifest.read_bytes()).hexdigest(),
        'api':'refine_dirty_kidney_winding(vehicle), after refine_dirty_state_materials(vehicle)',
        'diagnostics_key':'dirty_kidney_winding_r12','required_canaries':[195,210,226],
        'native_guard_limits':{'source_attachment_position_m':m.SOURCE_POSITION_LIMIT_M,'normal_vector_reencoding':m.NORMAL_VECTOR_LIMIT,'opposed_dot_unchanged':m.OPPOSED_DOT_LIMIT},
        'anomaly_policy':'Report actual source-preserved corner anomalies and the predicted native list before re-encoding. No relaxed dot threshold, isolated face flips, or forced zero-anomaly count.',
        'local_Blender_executed':False,'native_API_pass':False,'visual_pass':False}
    target=Path(__file__).with_name('DIRTY_KIDNEY_CANDIDATE_SCOPE_PROOF.json')
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','module_sha256','selected_negative_triangles','unselected_triangles_exactly_preserved','native_corner_identity_keys','material_candidate_frozen_payloads_unchanged')},indent=2))


if __name__=='__main__':main()
