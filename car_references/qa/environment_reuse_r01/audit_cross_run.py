"""Offline cross-run admission tests with genuine mixed-plan AS source data.

Synthetic623-row contract data exercises structure only and is never saved as
an approved integration. No complete environment render/review is claimed.
"""
from pathlib import Path
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'car_references/infra'))
import assemble_environment_review as helper
import generate_environment_review_workflow as generator
import assemble_github_v01 as native


def main():
    target=helper.current_catalog();assets=helper.current_asset_binding()
    assert assets['asset_cache_key']=='car-refs-assets-v1-e81bb72cbf8929ef914ed9643ce6b086700c0c0ace3ed2d6b11c8ad514e9e6e0'
    evidence=ROOT.parent/'evidence/AS'
    plan_path=next(evidence.rglob('car_render_plan.json'));plan=json.loads(plan_path.read_text())
    directory=next(path.parent for path in evidence.rglob('job_receipt.json') if '000401-000422' in path.parent.name)
    direct=json.loads((directory/'direct_plan.json').read_text());receipt=json.loads((directory/'job_receipt.json').read_text())
    records={row['frame_zero_based']:row for row in json.loads((directory/'frame_records.json').read_text())}
    job=next(row for row in plan['jobs']if row['id']==receipt['id'])
    group={'id':'AS','git_sha':plan['git_sha'],'plan_id':plan['plan_id'],'plan_file_sha256':helper.strict.sha(plan_path),
           'request_sha256':direct['request_sha256'],'workflow_sha256':direct['workflow_sha256'],
           'run_id':str(receipt['run_id']),'run_attempt':int(receipt['run_attempt']),'selected_frames':[401,410,422],
           'source_equivalence':{'status':'APPROVED_FOR_EXACT_SELECTED_FRAMES','selected_frames':[401,410,422],
                                 'target_catalog_sha256':helper.canonical_hash(target),
                                 'native_catalog_sha256':helper.canonical_hash(helper.dependency_catalog(plan)),
                                 'module_deltas':helper.source_delta(helper.dependency_catalog(plan),target),
                                 'rationale':'Audit fixture only: exercise exact source delta verification; this object is never published as an approval.',
                                 'review_files':[{'path':'car_references/qa/stage2_20261214/AS_S19_CASH_ACTUAL_REVIEW.json',
                                                  'sha256':helper.strict.sha(ROOT/'car_references/qa/stage2_20261214/AS_S19_CASH_ACTUAL_REVIEW.json')}]}}
    manifest={'schema':helper.SCHEMA,'status':helper.ADMISSION,'reference_sha256':helper.REFERENCE_SHA256,
              'frame_count':623,'fps':24,'kind':'ENVIRONMENT_REVIEW_ONLY','final_video_pass':False,'environment_gate_pass':False,
              'missing_frames':[],'profile':{'width':720,'height':1280,'samples':32},'target_source_hashes':target,
              'asset_binding':assets,'repository':'18032010thanh-stack/planck-cut-benchmark'}
    # Genuine AS has research309 elsewhere. Its ordinary401/410/422 are legal.
    assert plan['request']['character_method_diagnostic_frames']==[309]
    helper.load_original_plan(plan_path,group,manifest)
    runtime=native.verify_runtime_binding(directory,plan,plan_path,group['run_id'],group['run_attempt'],job,
                                         group['request_sha256'],group['workflow_sha256'])
    genuine=[]
    for summary in receipt['frames']:
        frame=summary['frame_zero_based'];row={key:summary[key]for key in ('file','sha256','bytes','width','height','samples','fps')}
        row.update({'frame':frame,'source_group':'AS','job_id':job['id']})
        genuine.append(helper.verify_selected_record(row,records[frame],summary,plan,job))
    rejected=[]
    def reject(name,call):
        try:call()
        except (ValueError,KeyError):rejected.append(name)
        else:raise AssertionError('Cross-run admission accepted '+name)
    wrong=copy.deepcopy(group);wrong['selected_frames']=[309]
    reject('actual_diagnostic309_from_mixed_plan',lambda:helper.load_original_plan(plan_path,wrong,manifest))
    for name,modify in [
        ('plan_bytes',lambda g:g.update(plan_file_sha256='0'*64)),
        ('plan_id',lambda g:g.update(plan_id='0'*64)),
        ('source_commit',lambda g:g.update(git_sha='0'*40)),
        ('native_catalog',lambda g:g['source_equivalence'].update(native_catalog_sha256='0'*64)),
        ('omitted_source_delta',lambda g:g['source_equivalence']['module_deltas'].pop()),
        ('request_binding',lambda g:g.update(request_sha256='0'*64)),
        ('missing_native_frame',lambda g:g.update(selected_frames=[400])),
    ]:
        wrong=copy.deepcopy(group);modify(wrong)
        reject(name,lambda wrong=wrong:helper.load_original_plan(plan_path,wrong,manifest))
    wrong=copy.deepcopy(manifest);wrong['asset_binding']['asset_cache_key']='car-refs-assets-v1-'+'0'*64
    reject('different_asset_converter',lambda:helper.load_original_plan(plan_path,group,wrong))
    summary=receipt['frames'][0];record=records[401]
    row={key:summary[key]for key in ('file','sha256','bytes','width','height','samples','fps')}
    row.update({'frame':401,'source_group':'AS','job_id':job['id']})
    for field,value in [('sha256','0'*64),('bytes',1),('fps',30),('job_id','v01-999-000401-000422')]:
        wrong=copy.deepcopy(row);wrong[field]=value
        reject('frame_'+field,lambda wrong=wrong:helper.verify_selected_record(wrong,record,summary,plan,job))
    wrong=copy.deepcopy(record);wrong.setdefault('builder_metadata',{})['pose_diagnostic_only']=True
    reject('hidden_diagnostic_metadata',lambda:helper.verify_selected_record(row,wrong,summary,plan,job))

    # Structural-only fixture; no PNGs, jobs or integration files are forged.
    fixture=copy.deepcopy(manifest);fixture_group=copy.deepcopy(group)
    fixture_group['selected_frames']=list(range(623))
    fixture_group['source_equivalence']['selected_frames']=list(range(623))
    fixture_group['artifacts']=[{'id':1,'name':'car-frames-49368873242-1-v01-001-000401-000422','digest':'sha256:'+'1'*64,'size_in_bytes':1}]
    fixture['source_groups']=[fixture_group]
    fixture['frame_sources']=[{'frame':f,'source_group':'AS','job_id':'v01-001-000401-000422','file':f'frame_{f:06d}.png',
                               'sha256':'1'*64,'bytes':1,'width':720,'height':1280,'samples':32,'fps':24}for f in range(623)]
    helper.validate_manifest(fixture,check_checkout=False)
    reject('structural_fixture_cannot_pass_native_plan_scope',lambda:helper.load_original_plan(plan_path,fixture_group,fixture))
    mutations=[
        ('unapproved_status',lambda m:m.update(status='DRAFT')),
        ('environment_pass_claim',lambda m:m.update(environment_gate_pass=True)),
        ('final_claim',lambda m:m.update(final_video_pass=True)),
        ('source_reference',lambda m:m.update(reference_sha256='0'*64)),
        ('profile',lambda m:m['profile'].update(width=640)),
        ('gap',lambda m:m['frame_sources'].pop()),
        ('duplicate_frame',lambda m:m['frame_sources'][-1].update(frame=621)),
        ('boolean_frame',lambda m:m['frame_sources'][0].update(frame=False)),
        ('unlisted_group',lambda m:m['frame_sources'][0].update(source_group='another')),
        ('equivalence_not_approved',lambda m:m['source_groups'][0]['source_equivalence'].update(status='PENDING')),
        ('equivalence_scope',lambda m:m['source_groups'][0]['source_equivalence']['selected_frames'].pop()),
        ('target_catalog_binding',lambda m:m['source_groups'][0]['source_equivalence'].update(target_catalog_sha256='0'*64)),
        ('no_review_record',lambda m:m['source_groups'][0]['source_equivalence'].update(review_files=[])),
        ('review_path_traversal',lambda m:m['source_groups'][0]['source_equivalence']['review_files'][0].update(path='../escape')),
        ('artifact_path_traversal',lambda m:m['source_groups'][0]['artifacts'][0].update(name='../escape')),
        ('artifact_digest',lambda m:m['source_groups'][0]['artifacts'][0].update(digest='sha256:'+'z'*64)),
        ('unbound_job_path',lambda m:m['frame_sources'][0].update(job_id='../escape')),
        ('mixed_quality',lambda m:m['frame_sources'][0].update(samples=16)),
    ]
    for name,modify in mutations:
        wrong=copy.deepcopy(fixture);modify(wrong)
        reject(name,lambda wrong=wrong:helper.validate_manifest(wrong,check_checkout=False))
    draft=HERE/'CURRENT_COVERAGE.json'
    reject('coverage_proposal_is_not_assembly_admission',lambda:generator.build_workflow(draft))
    env=dict(os.environ);env.pop('PYTHONPATH',None)
    command=[sys.executable,'-s','car_references/infra/assemble_environment_review.py','--integration',str(draft),'--check-only']
    result=subprocess.run(command,cwd=ROOT,env=env,text=True,capture_output=True)
    assert result.returncode!=0 and 'ModuleNotFoundError'not in result.stderr
    template=generator.TEMPLATE.read_text();pins=re.findall(r'uses: ([^\s]+)',template)
    assert all(re.fullmatch('[^@]+@[0-9a-f]{40}',pin)for pin in pins)
    assert 'cancel-in-progress: false'in template and 'runs-on: ubuntu-24.04'in template
    assert '--audio 'not in template and '--reference 'not in template and 'CAR_ASSEMBLY_TOKEN: ${{ github.token }}'in template
    assert template.count('__INTEGRATION_PATH__')==3
    report={'schema':'V01_CROSS_RUN_ENVIRONMENT_REVIEW_PREFLIGHT','status':'OFFLINE_SOURCE_SCOPE_AND_GATES_PASS_ACTUAL623_ASSEMBLY_PENDING',
            'actual_AS_mixed_plan_ordinary401410422_admitted':True,'actual_AS_diagnostic309_excluded':True,
            'genuine_native_runtime_binding':runtime,'genuine_selected_frame_checks':genuine,
            'negative_count':len(rejected),'rejected_cases':rejected,'source_delta_catalog_complete_check':True,
            'asset_converter_and_manifest_binding_checked':assets,'standalone_entry_PYTHONPATH_unset_imports_pass':True,
            'incomplete_coverage_proposal_rejected':True,'new_review_workflow_inactive_template_only':True,'workflow_actions_pinned':pins,
            'private_source_media_used_or_uploaded':False,'new_Blender_or_AI_render':False,
            'synthetic_full_scope_contract_fixture_is_not_saved_or_native_evidence':True,
            'actual623_frame_cross_run_assembly_performed':False,'environment_gate_pass':False,'final_video_pass':False,
            'files':{str(path.relative_to(ROOT)):helper.strict.sha(path)for path in (Path(helper.__file__),Path(generator.__file__),generator.TEMPLATE)}}
    (HERE/'ASSEMBLER_PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'negative_count':len(rejected),'AS_ordinary_reuse_admitted':True,'diagnostic309_rejected':True}))


if __name__=='__main__':main()
