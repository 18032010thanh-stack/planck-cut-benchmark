"""Instrumentation-only AST proof and seeded three-stage diagnostic fixture.

No bpy, BMesh, scene construction or local Blender is executed. This fixture
validates failure evidence, not the unmeasured native re-encoding outcome.
"""
from pathlib import Path
import ast
import copy
import hashlib
import importlib.util
import json
import math
import subprocess

ROOT=Path(__file__).resolve().parents[3]
REL='car_references/video01/dirty_kidney_winding_refinement.py'
BASE_COMMIT='6d8041965f586ec9c5ceda1cf4f99d1b8d0a5356'
BASE_SHA='71583db84d139bce46f1807222db80d9f8af58d6af5d678856a3dd7a3414b5d2'

def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def dump(node):return ast.dump(node,include_attributes=False)

def main():
    old_raw=subprocess.check_output(['git','show',BASE_COMMIT+':'+REL],cwd=ROOT)
    assert hashlib.sha256(old_raw).hexdigest()==BASE_SHA
    new_raw=(ROOT/REL).read_bytes();old=ast.parse(old_raw);new=ast.parse(new_raw)
    old_f={n.name:n for n in old.body if isinstance(n,ast.FunctionDef)}
    new_f={n.name:n for n in new.body if isinstance(n,ast.FunctionDef)}
    changed=[]
    for name in old_f:
        if dump(old_f[name])!=dump(new_f[name]):changed.append(name)
    assert changed==['_native_state','_reverse_subset','refine_dirty_kidney_winding'],changed
    state=copy.deepcopy(new_f['_native_state']);a=old_f['_native_state'].body[-1].value;b=state.body[-1].value
    keep={k.value for k in a.keys};pairs=[(k,v) for k,v in zip(b.keys,b.values) if k.value in keep]
    b.keys=[k for k,v in pairs];b.values=[v for k,v in pairs]
    assert dump(state)==dump(old_f['_native_state'])
    reverse=copy.deepcopy(new_f['_reverse_subset'])
    reverse.body=[n for n in reverse.body if not (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='after_bmesh_diagnostic' for t in n.targets)) and not(isinstance(n,ast.Return) and isinstance(n.value,ast.Name) and n.value.id=='after_bmesh_diagnostic')]
    assert dump(reverse)==dump(old_f['_reverse_subset'])
    fn=copy.deepcopy(new_f['refine_dirty_kidney_winding'])
    old_guard=next(n for n in old_f['refine_dirty_kidney_winding'].body if isinstance(n,ast.If) and isinstance(n.test,ast.Compare) and isinstance(n.test.left,ast.Name) and n.test.left.id=='normal_error')
    class StripDiagnostics(ast.NodeTransformer):
        def visit_Assign(self,n):
            if any(isinstance(t,ast.Name) and t.id=='after_bmesh_diagnostic' for t in n.targets):
                return ast.Expr(value=n.value) if isinstance(n.value,ast.Call) else None
            return self.generic_visit(n)
        def visit_If(self,n):
            if isinstance(n.test,ast.Compare) and isinstance(n.test.left,ast.Name) and n.test.left.id=='normal_error':
                assert dump(n.test)==dump(old_guard.test)
                assert isinstance(n.body[0],ast.Try) and isinstance(n.body[-1],ast.Raise)
                assert all(isinstance(h.body[-1],ast.Raise) for h in n.body[0].handlers)
                return copy.deepcopy(old_guard)
            return self.generic_visit(n)
    fn=StripDiagnostics().visit(fn)
    assert dump(fn)==dump(old_f['refine_dirty_kidney_winding'])
    old_constants={n.targets[0].id:dump(n.value) for n in old.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)}
    new_constants={n.targets[0].id:dump(n.value) for n in new.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)}
    assert all(new_constants[k]==v for k,v in old_constants.items())
    m=load(ROOT/REL,'dirty_kidney_diagnostic_pure')
    binder=load(ROOT/'car_references/video01/dirty_source_binding.py','dirty_binding_diagnostic_pure')
    source=m._source_contract();contract=binder.source_mesh_contracts([m.SOURCE_PART])[m.SOURCE_PART]
    unique={}
    for face in source['faces']:unique.setdefault(tuple(sorted(face)),face)
    faces=tuple(unique.values());mapping,proof=binder.bind_native_triangles(faces,len(source['positions']),contract)
    selected={mapping[i] for i in source['selected_faces']}
    positive={mapping[i] for bar in source['bars'] if bar['side']=='plus_x' for i in bar['faces']}
    keys=[(i,v) for i,face in enumerate(faces) for v in face]
    edges={tuple(sorted((a,b))):False for f in faces for a,b in zip(f,f[1:]+f[:1])}
    before={'normals':{k:source['normals'][k[1]] for k in keys},'faces':faces,
            'positions':source['positions'],'position_sha256':source['source_position_sha256'],
            'loop_indices_by_corner':{k:i for i,k in enumerate(keys)},
            'geometric_normals':tuple((0.,0.,1.) for f in faces),
            'polygon_areas':tuple(.001 for f in faces),'smooth':tuple(i%3!=0 for i in range(len(faces))),
            'material_indices':tuple(int(i in selected) for i in range(len(faces))),
            'edge_sharp_by_vertices':edges,'normal_attributes':(('sharp_edge','EDGE','BOOLEAN'),),
            'has_custom_normals':True}
    mid=copy.deepcopy(before);after=copy.deepcopy(before)
    selected_key=next(k for k in keys if k[0] in selected)
    positive_key=next(k for k in keys if k[0] in positive)
    n=before['normals'][selected_key];mid['normals'][selected_key]=tuple(-x for x in n)
    after['normals'][selected_key]=(n[0]+.02,n[1],n[2])
    after['normals'][positive_key]=tuple(-x for x in before['normals'][positive_key])
    edge1,edge2=list(edges)[:2];mid['edge_sharp_by_vertices'][edge1]=True
    after['edge_sharp_by_vertices'][edge1]=True;after['edge_sharp_by_vertices'][edge2]=True
    max_error=max(math.dist(n,after['normals'][k]) for k,n in before['normals'].items())
    payload=m._normal_failure_payload(before,after,selected,mapping,source,max_error,['baseline','dirty_bars'],mid)
    assert payload['corner_count_before']==payload['corner_count_after']==48372
    assert payload['above_limit_corner_count']==2
    assert {tuple(row[:2]) for row in payload['above_limit_corner_keys_and_errors']}=={selected_key,positive_key}
    assert payload['group_statistics']['negative_kidney']['above_unchanged_limit_count']==1
    assert payload['group_statistics']['positive_kidney']['above_unchanged_limit_count']==1
    assert payload['group_statistics']['other_grille']['above_unchanged_limit_count']==0
    assert payload['sharp_edges_before_to_after_bmesh']['changed_keys']==[edge1]
    assert payload['sharp_edges_after_bmesh_to_after_setter']['changed_keys']==[edge2]
    assert payload['top20_largest_corner_errors'][0]['native_polygon']==positive_key[0]
    assert payload['top20_largest_corner_errors'][1]['native_polygon']==selected_key[0]
    assert math.isclose(payload['top20_largest_corner_errors'][1]['vector_error'],.02,abs_tol=1e-10)
    assert all(row['source_raw_face_ids'] for row in payload['top20_largest_corner_errors'])
    json.dumps(payload,allow_nan=False)
    assert m._diagnostic_error_stats([0.,.004,.008,.02])['above_unchanged_limit_count']==1
    assert m._diagnostic_error_stats([float('nan'),float('inf'),.02])['nonfinite_count']==2
    noops={s:m.refine_dirty_kidney_winding({'root':{'vehicle_state':s}}) for s in ('clean','repair','bare_metal',None)}
    assert all(not x['applied'] for x in noops.values())
    material_path=ROOT/'car_references/qa/dirty_state_r12/DIRTY_MATERIAL_FROZEN_FILES.json'
    material_manifest=json.loads(material_path.read_text())
    assert all(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'] for r in material_manifest['files'])
    primary=ROOT.parent/'analysis/dirty_normal_research_r12/rna_mesh_v4_3_2.cc'
    primary_text=primary.read_text();assert '"use_edge_sharp"' in primary_text and 'rna_MeshEdge_use_edge_sharp_get' in primary_text
    report={'schema':'V01_R12_DIRTY_KIDNEY_NORMAL_DIAGNOSTIC_INSTRUMENTATION_AUDIT_R01',
        'status':'STATIC_AND_PURE_DIAGNOSTIC_FIXTURE_PASS_NATIVE_FAILURE_VALUES_PENDING',
        'base_T_commit':BASE_COMMIT,'base_module_sha256':BASE_SHA,
        'instrumented_module_sha256':hashlib.sha256(new_raw).hexdigest(),
        'unchanged_repair_algorithm_after_stripping_diagnostic_reads_and_failure_export':True,
        'unchanged_original_constants_and_guard_thresholds':True,
        'guard_still_raises_on_diagnostic_success_and_failure':True,
        'original_native_state_fields_unchanged':True,
        'three_stage_diagnostic_read_path':['original','after_BMesh_before_custom_setter','after_custom_setter'],
        'seeded_fixture_original_source_corner_keys':48372,
        'seeded_fixture_selected_corner_error':.02,
        'seeded_fixture_other_positive_kidney_corner_error':payload['top20_largest_corner_errors'][0]['vector_error'],
        'seeded_fixture_above_limit_keys':payload['above_limit_corner_keys_and_errors'],
        'seeded_sharp_edge_changes_separated_by_stage':True,
        'seeded_fixture_is_not_native_measurement':True,
        'fixture_group_statistics':payload['group_statistics'],
        'top20_key_and_raw_source_membership_verified':True,
        'diagnostics_count_nonfinite_values_without_zero_fill':True,
        'native_source_unique_binding':proof,
        'material_frozen_files_unchanged':True,
        'early_return_states':noops,
        'normal_vector_limit_unchanged':m.NORMAL_VECTOR_LIMIT,
        'primary_RNA':{'url':'https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_mesh.cc',
                       'git_blob_sha':'9e62912acba6f01c4238851ef51e1b5136530f13',
                       'local_sha256':hashlib.sha256(primary.read_bytes()).hexdigest(),
                       'use_edge_sharp_getter_lines':[1351,1357],'RNA_definition_lines':[2109,2111]},
        'native_retry_frames':[195],'local_Blender_executed':False,'native_API_pass':False,
        'visual_pass':False,'algorithm_fix_claimed':False}
    target=Path(__file__).with_name('DIRTY_KIDNEY_NORMAL_FAILURE_INSTRUMENTATION_AUDIT.json')
    target.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:report[k] for k in ['status','instrumented_module_sha256','unchanged_repair_algorithm_after_stripping_diagnostic_reads_and_failure_export','guard_still_raises_on_diagnostic_success_and_failure','material_frozen_files_unchanged']},indent=2))

if __name__=='__main__':main()
