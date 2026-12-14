"""Source/count/scope proof for a material candidate, without Blender.

This does not validate native RNA, construct a scene or judge a rendered image.
Exact runtime mesh/normal/UV/material-copy guards remain mandatory on GitHub.
"""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import numpy as np
from audit_dirty_material_fields import ROOT, ASSET_SHA, read_glb


def main():
    module=ROOT/'car_references/video01/dirty_state_material_refinement.py'
    spec=importlib.util.spec_from_file_location('dirty_candidate_scope',module)
    candidate=importlib.util.module_from_spec(spec);spec.loader.exec_module(candidate)
    path=module.with_name('dirty_state_material_data.json');raw=path.read_bytes();data=json.loads(raw)
    assert hashlib.sha256(raw).hexdigest()==candidate.DATA_SHA
    assert data['source_asset_sha256']==ASSET_SHA==candidate.SOURCE_ASSET_SHA
    binder_path=ROOT/'car_references/video01/dirty_source_binding.py'
    binder_spec=importlib.util.spec_from_file_location('dirty_binding_scope',binder_path)
    binder=importlib.util.module_from_spec(binder_spec);binder_spec.loader.exec_module(binder)
    source_contracts=binder.source_mesh_contracts([r['source_part'] for r in data['objects']]+[binder.BODY_SOURCE_PART])
    noops={state:candidate.refine_dirty_state_materials({'root':{'vehicle_state':state}})
           for state in ('clean','repair','bare_metal',None)}
    assert all(not row['applied'] for row in noops.values())
    gltf,load=read_glb();objects=[];binding_fixtures=[]
    for row in data['objects']:
        v,n,t=load(row['mesh_index'])
        assert (len(v),len(t),t.size)==(row['vertices'],row['triangles'],row['loops'])
        assert hashlib.sha256(np.asarray(t,dtype='<i4').tobytes()).hexdigest()==row['topology_i32_sha256']
        contract=source_contracts[row['source_part']]
        assert (contract['vertices'],contract['raw_triangles'],contract['native_triangles'])==(row['vertices'],row['triangles'],row['native_triangles'])
        assert tuple(map(tuple,t))==contract['faces']
        nodes=[node for node in gltf['nodes'] if node.get('mesh')==row['mesh_index'] and node.get('extras',{}).get('sourcePart')==row['source_part']]
        assert len(nodes)==1
        selected=[];roles={}
        face_n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
        face_n/=np.maximum(np.linalg.norm(face_n,axis=1)[:,None],1e-20)
        cn=n[t].mean(1);cn/=np.maximum(np.linalg.norm(cn,axis=1)[:,None],1e-20)
        alignment=(face_n*cn).sum(1)
        for role,group in row['roles'].items():
            ids=group['faces'];assert ids and len(ids)==len(set(ids)) and min(ids)>=0 and max(ids)<len(t)
            assert role in candidate.OPTICS
            selected.extend(ids)
            roles[role]={'faces':len(ids),'opposed_source_faces':int((alignment[ids]<-.25).sum()),
                         'aligned_source_faces':int((alignment[ids]>.25).sum()),
                         'source_normal_disposition':'preserved exactly; source winding requires separate shell audit'}
        assert len(selected)==len(set(selected))==row['selected_triangles']
        objects.append({'source_part':row['source_part'],'roles':roles,'unchanged_faces':row['native_unselected_triangles'],
                        'source_raw_faces':row['triangles'],'native_unique_faces':row['native_triangles'],
                        'source_duplicate_pairs':row['source_duplicate_pairs']})
    rng=np.random.default_rng(16124)
    for part,contract in source_contracts.items():
        cases=[]
        for keep_last in (False,True):
            chosen={}
            for raw_i,face in enumerate(contract['faces']):
                key=tuple(sorted(face))
                if keep_last or key not in chosen:chosen[key]=face
            native=list(chosen.values());order=rng.permutation(len(native));native=[native[i] for i in order]
            native=[f[i%3:]+f[:i%3] for i,f in enumerate(native)]
            mapping,proof=binder.bind_native_triangles(native,contract['vertices'],contract)
            assert len(set(mapping))==contract['native_triangles']
            assert all(tuple(sorted(native[mapping[i]]))==tuple(sorted(f)) for i,f in enumerate(contract['faces']))
            row=next((r for r in data['objects'] if r['source_part']==part),None)
            if row:
                for role,selection in row['roles'].items():
                    mapped=[mapping[i] for i in selection['faces']]
                    assert len(set(mapped))==len(selection['faces'])
                    assert all(binder.face_cycle(native[mapping[i]])==binder.face_cycle(contract['faces'][i]) for i in selection['faces'])
            # A valid count alone must not admit a lost triangle plus a duplicate.
            corrupt=native.copy();corrupt[1]=corrupt[0]
            rejected=False
            try:binder.bind_native_triangles(corrupt,contract['vertices'],contract)
            except RuntimeError:rejected=True
            assert rejected
            # Reverse a source-unique triangle: geometry membership stays equal,
            # but its original orientation must still be enforced.
            index=next(i for i,f in enumerate(native) if len(contract['orientations_by_key'][tuple(sorted(f))])==1)
            wrong_winding=native.copy();wrong_winding[index]=wrong_winding[index][::-1]
            rejected=False
            try:binder.bind_native_triangles(wrong_winding,contract['vertices'],contract)
            except RuntimeError:rejected=True
            assert rejected
            cases.append({'last_duplicate_retained':keep_last,'native_triangles':len(native),
                          'permuted_cyclic_source_mapping_exact':True,'duplicate_with_same_count_rejected':True,
                          'wrong_orientation_with_same_membership_rejected':True})
        binding_fixtures.append({'source_part':part,'cases':cases})
    tree=ast.parse(module.read_text())
    forbidden_imports=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            forbidden_imports.extend(x.name for x in node.names if x.name in ('bpy','subprocess','requests'))
        if isinstance(node,ast.ImportFrom) and node.module in ('bpy','common','environment','vehicle'):
            forbidden_imports.append(node.module)
    assert not forbidden_imports
    base=ROOT/'car_references/video01/dirty_paint_refinement.py'
    base_strings={node.value for node in ast.walk(ast.parse(base.read_text()))
                  if isinstance(node,ast.Constant) and isinstance(node.value,str)}
    names=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.Call):continue
        called=node.func.id if isinstance(node.func,ast.Name) else None
        at=0 if called in ('range_input','set_input') else 1 if called=='_node' else None
        if at is None or len(node.args)<=at or not isinstance(node.args[at],ast.Constant):continue
        value=node.args[at].value
        if isinstance(value,str):
            assert value in base_strings, value
            assert len(value.encode())<=63, value
            names.append(value)
    stats=json.loads(Path(__file__).with_name('DIRTY_MATERIAL_FIELD_STATISTICS.json').read_text())
    assert stats['candidate_module_sha256']==hashlib.sha256(module.read_bytes()).hexdigest()
    assert stats['source_module_sha256']==hashlib.sha256(base.read_bytes()).hexdigest()
    assert stats['candidate_parameters']==candidate.PARAMETERS
    superseded=json.loads(Path(__file__).with_name('DIRTY_MATERIAL_R01_SUPERSEDED_BINDING.json').read_text())
    assert candidate.PARAMETERS==superseded['unchanged_required_parameters']
    assert candidate.OPTICS==superseded['unchanged_required_optics']
    rows_sha=hashlib.sha256(json.dumps(stats['rows'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert rows_sha==superseded['pre_supersession_scalar_rows_sha256']
    report={'schema':'V01_R12_DIRTY_MATERIAL_CANDIDATE_STATIC_SCOPE','status':'STATIC_SOURCE_PROOF_PASS_NATIVE_API_AND_VISUAL_PENDING',
        'candidate_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'data_sha256':candidate.DATA_SHA,
        'source_asset_sha256':ASSET_SHA,'no_op_states':noops,'exact_source_selections':objects,
        'complete_native_unique_binding_fixtures':binding_fixtures,
        'material_parameters_and_optics_byte_equivalent_to_superseded_candidate':True,
        'scalar_field_rows_sha256_unchanged':rows_sha,
        'r03_graph_node_names_present':sorted(set(names)),'candidate_scalar_parameters_shared_with_runtime':True,
        'production_files_modified':[],'production_files_added':[str(module.relative_to(ROOT)),str(path.relative_to(ROOT)),str(binder_path.relative_to(ROOT))],
        'native_guards':['5889v dirty paint geometry+topology+UV+corner-normal byte fingerprints',
            'all9 complete unique source triangle/orientation sets and exact native counts','all unselected polygon material indices unchanged',
            'all original shared material graphs unchanged','all source poses and hide flags unchanged'],
        'material_variation':'Copied dirty-state materials only. Cover/bulb transparent surface is an explicit state visibility change, not a deleted source mesh.',
        'required_native_canaries':[195,210,226], 'motion_holdouts':[188,195,202,210,217,219,226,232],
        'native_rna_checked':False,'actual_render_examined_for_this_candidate':False,'visual_pass':False,
        'known_remaining_geometry':['asymmetric hood and dropped bumper field','lower-corner trim/blanking panel absent'],
        'separate_winding_audit':'2400/4876 kidney bar source faces oppose imported normals. Candidate preserves them; mirrored shell interpretation not yet certified.'}
    target=Path(__file__).with_name('DIRTY_MATERIAL_CANDIDATE_STATIC_AUDIT.json')
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'candidate_sha256':report['candidate_sha256'],'data_sha256':candidate.DATA_SHA,
        'objects':len(objects),'copied_optic_face_assignments':sum(sum(r['faces'] for r in o['roles'].values()) for o in objects),
        'original_optic_faces_preserved':sum(o['unchanged_faces'] for o in objects),'native_pending':True},indent=2))


if __name__=='__main__':main()
