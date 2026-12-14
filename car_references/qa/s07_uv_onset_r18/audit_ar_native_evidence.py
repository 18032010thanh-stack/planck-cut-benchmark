"""Read-only audit of AR actual native output after its outer-validator defect.

The original FAILED receipts and failed noble binding are never rewritten.
This proves accessible actual bytes/provenance for review, not workflow PASS.
"""
from pathlib import Path
import copy,hashlib,json,sys,subprocess
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from car_references.infra.s07_uv_onset_diagnostic_r18 import validate_completed_component_contract
from car_references.infra.render_job import png_info,exr_info,DRIVER
from car_references.infra.phone_road_uv_onset_r18 import _pair,_identity_component

base=ROOT.parent/'evidence/AR/F141_F145'
rd=next(base.glob('car-receipts-*'));fd=next(base.glob('car-frames-*'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def resolve(relative):
    p=Path(relative)
    assert not p.is_absolute() and '..'not in p.parts
    if p.parts[0]=='receipts':return rd.joinpath(*p.parts[1:])
    return fd/p.name
rows=json.loads((rd/'frame_records.json').read_text());receipt=json.loads((rd/'job_receipt.json').read_text())
config=json.loads((rd/'driver_config.json').read_text());runtime=json.loads((rd/'noble_runtime.json').read_text())
binding=json.loads((rd/'noble_runtime_binding.json').read_text())
assert receipt['status']=='FAILED_PARTIAL_OUTPUT_PRESERVED' and receipt['blender_exit_code']==0
assert receipt['invalid_frames']==[{'frame_zero_based':141,'error':"ValueError('Native crossfade requires its two ordered shot components')"}]
assert binding['status']=='FAILED_CLOSED_NO_NATIVE_SUCCESS_CLAIM'
assert config['frames']==[141,143,145]==[x['frame_zero_based']for x in rows]
assert config['plan_id']==receipt['plan_id']==runtime['plan_id']
assert config['git_sha']==receipt['git_sha']==runtime['git_sha']=='9b3fc07de1877bda55b02d0dd795260de6ddf40c'
assert str(runtime['run_id'])==str(receipt['run_id'])==str(binding['run_id'])=='49364149997'
assert runtime['blender_archive_sha256']=='4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6'
assert runtime['blender_binary_sha256']=='23fa8e83d8152f11246d7172819baa5a00e8e1e706dbc204cc85912db3f368c4'
assert (rd/'blender_driver.py').read_text()==DRIVER
original_finish=subprocess.check_output(['git','show',receipt['git_sha']+':car_references/infra/phone_road_uv_onset_r18.py'],cwd=ROOT)
finish_sha=hashlib.sha256(original_finish).hexdigest()
snapshots={x['file']:x for x in receipt['scene_files']};seen=[];results=[]
for row in rows:
    f=row['frame_zero_based'];png=fd/row['file'];info=png_info(png)
    assert info['sha256']==row['sha256']and(info['width'],info['height'],info['channels'])==(720,1280,3)
    assert (row['fps'],row['samples'],row['engine'],row['device'])==(24,32,'CYCLES','CPU')
    t=row['transition'];validate_completed_component_contract(t,f,config['request'])
    assert t['source_plan_id']==config['plan_id']and t['source_commit']==config['git_sha']
    assert t['method_module_sha256']==finish_sha
    assert t['mixed_png_sha256_before_title']==row['title_overlay']['raw_beauty_sha256']
    if f==141:_identity_component(t['components'],f)
    else:_pair(t['components'],f)
    before=resolve(t['proof']['before_file']);assert sha(before)==t['proof']['before_png_sha256']
    parts=[]
    for c in t['components']:
        assert c['source']['plan_id']==config['plan_id']and c['source']['git_sha']==config['git_sha']
        assert c['source']['run_id']=='49364149997'and c['source']['run_attempt']=='1'
        assert c['frame_zero_based']==f==c['blender_frame']and c['title_composited']is False
        assert sha(resolve(c['file']))==c['sha256']
        snap=c['scene_snapshot'];assert snap and snap['sha256']==snapshots[snap['file']]['sha256']
        assert 'REOPENED' in snap['status'];seen.append(snap['file'])
        semantic=c['native_transition_semantics'];assert semantic['scene_state_sha256_before']==semantic['scene_state_sha256_after']
        for key,proof in c['builder_metadata'].items():
            if key.endswith('_persistence')and isinstance(proof,dict)and'before'in proof:
                assert proof['before']==proof['after']
        auxiliary=c.get('auxiliary')
        if auxiliary:
            exr=exr_info(resolve(auxiliary['file']))
            assert exr['sha256']==auxiliary['sha256']==auxiliary['packed_file_sha256']
            assert (exr['width'],exr['height'])==(360,640)
        parts.append({'shot':c['shot'],'sha256':c['sha256'],'actual_snapshot':snap['file'],'snapshot_sha256':snap['sha256']})
    results.append({'frame':f,'png':str(png),'sha256':row['sha256'],'before_png':str(before),
                    'before_sha256':sha(before),'components':parts,'frame_total_seconds':row['total_seconds']})
assert len(set(seen))==5

def rejects(call):
    try:call()
    except (ValueError,RuntimeError,TypeError,KeyError):return
    raise AssertionError('Expected rejected identity contract')
t=rows[0]['transition'];negative=0
for key,value in [('zero_alpha_exact',False),('incoming_component_built',True),
                  ('TPS_resampling_performed',True),('native_component_count',2),
                  ('before_png_sha256','0'*64),('before_file','../before.png')]:
    bad=copy.deepcopy(t);bad['proof'][key]=value
    rejects(lambda bad=bad:validate_completed_component_contract(bad,141,config['request']));negative+=1
bad=copy.deepcopy(t);bad['components']=[];rejects(lambda:validate_completed_component_contract(bad,141,config['request']));negative+=1
bad=copy.deepcopy(t);bad['recipe']['alpha']=.01;rejects(lambda:validate_completed_component_contract(bad,141,config['request']));negative+=1
bad_request=copy.deepcopy(config['request']);bad_request['stage']='env_motion'
rejects(lambda:validate_completed_component_contract(t,141,bad_request));negative+=1

out={'schema':'AR_ACTUAL_NATIVE_BYTES_AUDITED_OUTER_RECEIPT_FAILURE_RETAINED','run_id':49364149997,
 'git_sha':config['git_sha'],'plan_id':config['plan_id'],'original_job_status':receipt['status'],
 'original_failed_noble_binding_status':binding['status'],'original_141_invalid_reason':receipt['invalid_frames'],
 'blender_exit_code':0,'actual_native_frames':results,'actual_individual_scene_reopen_count':5,
 'corrected_declaration_contract_negative_checks':negative,'native_snapshot_archives_not_downloaded_again':True,
 'raw_evidence_sha256':{name:sha(rd/name)for name in ['job_receipt.json','frame_records.json','driver_config.json','noble_runtime.json','noble_runtime_binding.json','blender_driver.py']},
 'png_before_components_auxiliary_hashes_and_recorded_reopen_proofs_verified':True,
 'full_successful_runtime_binding_claim':False,'workflow_status_changed':False,
 'local_Blender_or_image_finishing':False,'source_visual_pass':False,'source_motion_pass':False,'ordinary_activation':False}
path=Path(__file__).with_name('AR_NATIVE_EVIDENCE_AND_VALIDATOR_FIX.json');path.write_text(json.dumps(out,indent=2)+'\n')
(base/'AUDITED_NATIVE_EVIDENCE_RECEIPT_FAILURE_RETAINED.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'actual_frames':[r['frame']for r in results],'negative_checks':negative,'reopened_scenes':len(set(seen)),
                 'original_job_status_retained':receipt['status'],'report':str(path)}))
