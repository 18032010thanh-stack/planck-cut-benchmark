"""Independent read-only audit of V receipt/source maps and saved artifact.

No Blender, rendering, scene modification or mesh re-encoding is performed.
Native measurements remain attributed to the pinned GitHub guard execution.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[3]
DEFAULT=ROOT.parent/'evidence/r12v_native/car-native-audit-49194462374-1'
RUN='49194462374'
COMMIT='064b400bfd6acd8dbd4e21e1794c3c0df54df8a5'
MODULE='car_references/video01/dirty_kidney_winding_refinement.py'
MODULE_SHA='9bfe6af56be32b64ea609e1ec47a9807d3b12bda19f4223989c7c55c0ad66d34'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def hash_i32(values):return hashlib.sha256(b''.join(struct.pack('<i',int(v)) for v in values)).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact',type=Path,default=DEFAULT)
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('ACTUAL_V_NATIVE_RECEIPT_REVIEW.json'))
    args=parser.parse_args();base=args.artifact
    integrity=json.loads((base/'DOWNLOAD_INTEGRITY.json').read_text())
    archive=Path(integrity['archive_path'])
    assert str(integrity['run_id'])==RUN and integrity['github_digest_matched'] and integrity['archive_size_matched']
    assert sha(archive)==integrity['archive_sha256'] and archive.stat().st_size==integrity['archive_bytes']==integrity['github_bytes']
    checked=[]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for row in integrity['members']:
            path=base/row['file'];data=path.read_bytes()
            assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
            assert z.read(row['file'])==data
            checked.append({'file':row['file'],'sha256':row['sha256'],'bytes':row['bytes']})
    receipt_path=base/'car_native_audit/receipts/native_F000195.json'
    summary=json.loads((base/'car_native_audit/receipts/native_audit_summary.json').read_text())
    receipt=json.loads(receipt_path.read_text());plan=json.loads((base/'car_render_plan.json').read_text())
    assert summary['git_sha']==receipt['source']['git_sha']==plan['git_sha']==COMMIT
    assert summary['run_id']==receipt['source']['run_id']==RUN and summary['run_attempt']=='1'
    assert summary['plan_id']==receipt['source']['plan_id']==plan['plan_id']
    assert len(summary['frames'])==1 and summary['frames'][0]['frame']==195
    assert summary['frames'][0]['receipt_sha256']==sha(receipt_path)
    assert summary['blender_version']=='4.3.2' and summary['saved_scene_reopen_checked']
    assert summary['beauty_render_count']==summary['auxiliary_render_count']==0
    assert not summary['visual_pass'] and not summary['motion_pass'] and not summary['environment_pass']
    assert not receipt['source']['rendered_pixels_exist']
    assert plan['source_hashes'][MODULE]==MODULE_SHA and sha(ROOT/MODULE)==MODULE_SHA
    pinned=[]
    for rel in (MODULE,'car_references/infra/dirty_winding_persistence.py','car_references/infra/native_structure_audit.py'):
        data=subprocess.check_output(['git','show',COMMIT+':'+rel],cwd=ROOT)
        digest=hashlib.sha256(data).hexdigest();assert digest==plan['source_hashes'][rel]
        pinned.append({'path':rel,'sha256':digest})
        if rel.endswith('native_structure_audit.py'):
            text=data.decode()
            assert 'bpy.ops.wm.save_as_mainfile' in text and 'bpy.ops.wm.open_mainfile' in text
            assert 'load_ui=False, use_scripts=False' in text
    spec=importlib.util.spec_from_file_location('v_pure_source',ROOT/MODULE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    source=module._source_contract()
    metadata=receipt['builder_metadata'];w=metadata['dirty_kidney_winding_refinement'];p=w['face_record_permutation']
    before=tuple(p['raw_to_native_before']);after=tuple(p['raw_to_native_after']);forward=tuple(p['before_to_after_native_index'])
    assert len(before)==len(after)==16128 and len(forward)==16124
    assert set(before)==set(after)==set(forward)==set(range(16124))
    assert all(forward[forward[i]]==i for i in range(16124))
    assert tuple(forward[i] for i in before)==after
    assert [i for i,v in enumerate(forward) if i!=v]==[9243,9244]
    assert [i for i,(a,b) in enumerate(zip(before,after)) if a!=b]==[9243,9244]
    assert hash_i32(before)==p['raw_to_native_before_sha256']
    assert hash_i32(after)==p['raw_to_native_after_sha256']
    assert hash_i32(forward)==p['before_to_after_native_index_sha256']
    assert hash_i32(v for face in source['faces'] for v in face)==p['raw_source_topology_i32_sha256']
    assert p['reference_edges_before_after']==[[11642,11641],[11642,11643]]
    assert not p['target_normals_modified'] and not p['new_sharp_edges']
    def triangles(mapping):
        result={}
        for raw,native in enumerate(mapping):
            key=tuple(sorted(source['faces'][raw]))
            if native in result:assert result[native]==key
            result[native]=key
        assert len(set(result.values()))==16124
        return tuple(result[i] for i in range(16124))
    pre_triangles=triangles(before);post_triangles=triangles(after)
    def first_incidence(faces):
        first={}
        for face in faces:
            for vertex in face:first.setdefault(vertex,face)
        return first
    old_first=first_incidence(pre_triangles);new_first=first_incidence(post_triangles)
    changed=sorted(v for v in old_first if old_first[v]!=new_first[v])
    assert changed==p['changed_first_incidence_source_vertices']==[11642]
    selected={before[raw] for raw in source['selected_faces']}
    assert len(selected)==2418 and {9243,9244}<=selected
    assert all(pre_triangles[i]==post_triangles[i] for i in range(16124) if i not in selected)
    assert hash_i32(sorted(selected))==w['selected_native_face_ids_sha256']
    for swap in p['swapped_source_faces']:
        raw=swap['raw_source_face'];assert list(source['faces'][raw])==swap['source_cycle']
        assert list(sorted(source['faces'][raw]))==swap['source_triangle_key']
        assert before[raw]==swap['native_polygon_before'] and after[raw]==swap['native_polygon_after']
    corner_keys=sorted((i,v) for i,face in enumerate(post_triangles) for v in face)
    assert len(corner_keys)==48372
    assert hash_i32(v for key in corner_keys for v in key)==w['post_native_fingerprint']['native_corner_identity_i32_sha256']
    phase='BEFORE_WINDING_AND_FACE_RECORD_PERMUTATION'
    assert w['preceding_material_receipt_phase']==p['preceding_material_receipt_map_phase']==phase
    assert w['complete_unique_source_triangle_binding']['phase']==phase
    mat=metadata['dirty_state_material_refinement']
    assert hashlib.sha256(json.dumps(mat,sort_keys=True,separators=(',',':')).encode()).hexdigest()==w['preceding_material_receipt_canonical_json_sha256']
    optic=next(row for row in mat['optics'] if row['source_part']==w['source_part'])
    assert optic['complete_source_triangle_binding']['raw_to_native_index_mapping_sha256']==p['raw_to_native_before_sha256']
    assert w['post_source_triangle_binding']['raw_to_native_index_mapping_sha256']==p['raw_to_native_after_sha256']
    assert w['normal_vector_limit']==.008 and math.isfinite(w['native_corner_normal_max_vector_error'])
    assert w['native_corner_normal_max_vector_error']<=.008
    assert w['source_attachment_position_limit_m']==1e-6 and w['native_source_attachment_position_max_error_m']<=1e-6
    assert w['sharp_edge_count']==w['post_native_fingerprint']['sharp_edge_count']==0 and w['sharp_edges_unchanged']
    assert w['mesh_uv_layers']==0 and w['post_native_fingerprint']['uv_float32_sha256']=={}
    assert w['position_sha256_unchanged']==w['post_native_fingerprint']['position_sha256']
    assert w['reversed_shells']==10 and w['positive_shells_preserved']==10 and len(w['shells'])==20
    assert w['reversed_triangles']==2418 and w['unselected_triangles_preserved']==13706
    assert w['all_material_refs_indices_and_smooth_flags_unchanged'] and w['all_transforms_and_hide_flags_unchanged']
    for shell in w['shells']:
        assert shell['edge_before']==shell['edge_after']
        edge=shell['edge_after'];assert edge['boundary_edges']==edge['nonmanifold_edges']==edge['same_direction_edges']==0
        assert shell['volume_after_m3']>0 and abs(abs(shell['volume_before_m3'])-shell['volume_after_m3'])<1e-10
    assert w['diagnostic_threshold_unchanged']==-.25 and w['near_threshold_native_encoding_cases']==[]
    assert sorted(w['final_bar_normal_summary']['opposed_faces'])==sorted(w['predicted_native_anomalies_before_reencoding'])
    assert w['final_bar_normal_summary']['opposed_count']==len(w['remaining_normal_anomalies'])==9
    reopen=metadata['dirty_winding_actual_save_reopen']
    assert reopen['actual_native_save_reopen_performed'] and reopen['before']==reopen['after']
    for stage in ('before','after'):
        r=reopen[stage];assert r['verified'] and r['native_fingerprint_exact'] and r['verification_only_no_mesh_changes']
        assert r['post_raw_to_native_mapping_sha256']==p['raw_to_native_after_sha256']
        assert r['normal_bound_transferred_by_exact_float32_corner_normals']==.008
        assert r['native_corner_normal_max_vector_error']==w['native_corner_normal_max_vector_error']
    blend=base/'car_native_audit'/reopen['blend_file']
    assert sha(blend)==reopen['blend_sha256'] and blend.stat().st_size==reopen['blend_bytes']
    report={'schema':'V01_R12V_INDEPENDENT_NATIVE_RECEIPT_REVIEW_R01',
        'status':'ACTUAL_NATIVE_CONSTRUCTION_AND_REOPEN_GUARDS_VERIFIED_NOT_VISUAL_OR_MOTION_PASS',
        'run_id':RUN,'attempt':1,'source_commit':COMMIT,'blender_version':'4.3.2',
        'probe_sha256':sha(__file__),'archive_sha256':sha(archive),'archive_bytes':archive.stat().st_size,
        'archive_CRC_rechecked':True,'github_digest_and_size_match_in_download_receipt':True,
        'all_extracted_members_match_archive_and_recorded_hashes':checked,
        'receipt_sha256':sha(receipt_path),'source_modules_checked_at_pinned_git_commit':pinned,
        'map_proof':{'raw_source_faces':16128,'native_unique_faces':16124,'corners':48372,
            'raw_to_native_before_sha256':hash_i32(before),'raw_to_native_after_sha256':hash_i32(after),
            'permutation_sha256':hash_i32(forward),'changed_native_records':[9243,9244],
            'changed_raw_source_faces':[9243,9244],'changed_first_incidence_vertices':changed,
            'swapped_source_faces':p['swapped_source_faces'],'unselected_records_exact_identity':13706,
            'source_corner_fingerprint_matches_complete_post_mapping':True,
            'preceding_material_receipt_hash_and_prephase_binding_verified':True},
        'native_measurements':{'normal_max_vector_error':w['native_corner_normal_max_vector_error'],'normal_limit':.008,
            'source_attachment_position_max_error_m':w['native_source_attachment_position_max_error_m'],'position_limit_m':1e-6,
            'zero_sharp_edges':True,'twenty_closed_positive_volume_shells':True,
            'reversed_triangles':2418,'preserved_positive_shells':10,'production_UV_layers':0,
            'remaining_authored_opposed_faces':w['final_bar_normal_summary'],
            'remaining_anomalies_equal_predicted_native_list':True,'near_threshold_cases':[],
            'corner_normals_for_the_six_pivot_corners_not_separately_reported_on_success':True},
        'actual_save_reopen':{'performed_by_pinned_native_driver':True,'before_after_receipts_equal':True,
            'exact_post_native_fingerprint_verified_both_stages':True,'blend_sha256':sha(blend),'blend_bytes':blend.stat().st_size},
        'beauty_renders':0,'auxiliary_renders':0,'local_Blender_executed_by_this_audit':False,
        'independent_blend_mesh_reevaluation_performed_by_this_audit':False,
        'limits':'This audit verifies actual receipt/source consistency and artifact bytes. Native mesh measurements are from the pinned GitHub guards, not an independent local Blender evaluation.',
        'visual_pass':False,'motion_pass':False,'whole_environment_pass':False,'remaining_beauty_canaries':[195,210,226]}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'normal_max':w['native_corner_normal_max_vector_error'],
        'changed_first_incidence_vertices':changed,'actual_saved_scene_hash_verified':sha(blend),
        'visual_pass':False},indent=2))


if __name__=='__main__':main()
