#!/usr/bin/env python3
"""Assemble an explicitly approved cross-run V01 environment review.

This does not weaken the single-plan final assembler. Each selected native
frame retains its original GitHub plan/runtime/PNG identity. An independent
frame-scoped source equivalence record is mandatory for every original plan.
The output remains a silent technical review product, never an environment
acceptance gate or a final actor video.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

import assemble_video as strict
import recover_partial_outputs as partial
from assemble_github_v01 import GitHubArtifacts, RECEIPT_FILES, contact_sheet, verify_runtime_binding
from character_activation import verify_assembly_actor_mode, verify_assembly_frame_actor

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = 'V01_ENVIRONMENT_REVIEW_INTEGRATION_R01'
ADMISSION = 'APPROVED_FOR_REVIEW_ASSEMBLY_NOT_ENVIRONMENT_PASS'
OUTPUT_SCHEMA = 'V01_CROSS_RUN_ENVIRONMENT_REVIEW_R01'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
FRAME_COUNT = 623


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def digest(value, length=64):
    return isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(length)+'}',value) is not None


def dependency_path(path):
    return (path.startswith(('car_references/video01/','car_references/infra/')) and path.endswith(('.py','.json','.sh'))
            or path in {'car_references/assets/manifest.json','car_references/spec/VIDEO_01_SHOTS.json','shared/tools/render_profile.py',
                        'shared/fonts/FONT_MANIFEST.json','shared/fonts/LuckiestGuy-Regular.ttf','shared/fonts/Montserrat_700Bold.ttf'})


def current_catalog(root=ROOT):
    paths=subprocess.check_output(['git','ls-files'],cwd=root,text=True).splitlines()
    return {name:strict.sha(root/name) for name in sorted(paths) if dependency_path(name)}


def current_asset_binding(root=ROOT):
    manifest_path=root/'car_references/assets/manifest.json'
    manifest=json.loads(manifest_path.read_text())
    paths=[root/'shared/tools/decode_glb.cjs',root/'car_references/infra/prepare_assets.py']
    if any(asset.get('converter')=='approach_yaris_png'for asset in manifest['assets']):
        paths.append(root/'car_references/infra/prepare_approach_yaris.py')
    paths+=sorted((root/'shared/tools/vendor').glob('*'))
    payload={'manifest_sha256':strict.sha(manifest_path),
             'preparation_source':{str(path.relative_to(root)):strict.sha(path)for path in paths if path.is_file()}}
    key=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
    return {'asset_manifest_sha256':payload['manifest_sha256'],'asset_cache_key':'car-refs-assets-v1-'+key}


def dependency_catalog(plan):
    return {name:value for name,value in sorted(plan['source_hashes'].items()) if dependency_path(name)}


def source_delta(native,target):
    return [{'path':name,'native_sha256':native.get(name),'target_sha256':target.get(name)}
            for name in sorted(set(native)|set(target)) if native.get(name)!=target.get(name)]


def recovery_declarations(group, rows, root=ROOT, check_checkout=True):
    """An admission is per original failed job and exact selected frames."""
    entries=group.get('partial_output_recoveries',[])
    if not isinstance(entries,list):raise ValueError('Partial recovery declarations must be an explicit list')
    result={}
    for entry in entries:
        job_id=entry.get('job_id');path=Path(entry.get('path',''))
        selected=sorted(row['frame']for row in rows if row.get('source_group')==group['id'] and row.get('job_id')==job_id)
        if (not selected or job_id in result or entry.get('selected_frames')!=selected
                or path.is_absolute() or '..' in path.parts or path.suffix!='.json'
                or path.parts[:2]!=('car_references','qa')
                or not digest(entry.get('sha256')) or not digest(entry.get('recovery_id'))):
            raise ValueError('Partial recovery is not bound to one exact selected job/frame scope')
        if check_checkout and (not(root/path).resolve().is_relative_to((root/'car_references/qa').resolve())
                or not(root/path).is_file() or strict.sha(root/path)!=entry['sha256']):
            raise ValueError('Pinned partial recovery receipt is unavailable or changed')
        result[job_id]=entry
    return result


class ReceiptDirectory:
    def __init__(self,path):self.path=Path(path).resolve()
    def read(self,name):
        path=(self.path/name).resolve()
        if not path.is_relative_to(self.path):raise ValueError('Recovery member leaves its original artifact')
        return path.read_bytes()


def verify_selected_job_runtime(directory, frames_directory, plan, plan_path, group, job,
                                selected_frames, recovery=None, root=ROOT):
    """Keep successful jobs strict; only an explicit receipt admits a failed prefix."""
    directory=Path(directory)
    original_job=json.loads((directory/'job_receipt.json').read_text())
    if original_job.get('status')=='TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED':
        if recovery is not None:raise ValueError('A successful job cannot be relabelled as a partial recovery')
        return verify_runtime_binding(directory,plan,plan_path,group['run_id'],group['run_attempt'],job,
                                      group['request_sha256'],group['workflow_sha256'])
    if original_job.get('status')!='FAILED_PARTIAL_OUTPUT_PRESERVED' or recovery is None:
        raise ValueError('Failed native job requires an explicit selected-frame recovery receipt')
    if recovery.get('job_id')!=job['id'] or recovery.get('selected_frames')!=selected_frames:
        raise ValueError('Partial recovery declaration changed selected job/frame scope')
    relative=Path(recovery.get('path',''))
    if relative.is_absolute() or '..' in relative.parts or relative.parts[:2]!=('car_references','qa'):
        raise ValueError('Partial recovery receipt must remain in repository QA')
    path=root/relative
    if not path.resolve().is_relative_to((root/'car_references/qa').resolve()):
        raise ValueError('Partial recovery receipt resolves outside repository QA')
    if strict.sha(path)!=recovery['sha256']:raise ValueError('Partial recovery receipt bytes changed')
    admitted=partial.json_bytes(path.read_bytes());body=dict(admitted);recovery_id=body.pop('recovery_id',None)
    if (admitted.get('schema')!=partial.OUTPUT_SCHEMA or admitted.get('status')!=partial.STATUS
            or admitted.get('allowed_use')!=partial.USE or recovery_id!=recovery['recovery_id']
            or recovery_id!=partial.canonical_sha(body) or admitted.get('original_failures_preserved')is not True
            or any(admitted.get(key)is not False for key in ('entire_job_success_claimed','visual_pass',
                'motion_pass','environment_gate_pass','production_actors','final_video_pass'))
            or admitted.get('whole_video_QA_rounds')!=0
            or admitted.get('source_equivalence_to_other_commits')!='NOT_EVALUATED_REQUIRES_SEPARATE_FRAME_SCOPED_REVIEW'):
        raise ValueError('Partial recovery cannot grant job success, source equivalence or quality acceptance')
    declared_jobs=admitted.get('jobs',[])
    declared_frames=[frame for row in declared_jobs for frame in row.get('selected_frames',[])]
    if (not isinstance(declared_jobs,list) or not declared_jobs
            or len({row.get('job_id')for row in declared_jobs})!=len(declared_jobs)
            or len(set(declared_frames))!=len(declared_frames)
            or admitted.get('selected_frames')!=sorted(declared_frames)
            or admitted.get('selected_frame_count')!=len(declared_frames)
            or any(not partial.ordered_frames(row.get('selected_frames'))
                   or [item.get('frame')for item in row.get('frames',[])]!=row['selected_frames']for row in declared_jobs)):
        raise ValueError('Partial recovery receipt has inconsistent selected-frame coverage')
    identity=admitted.get('original',{})
    for key in ('git_sha','plan_id','plan_file_sha256','request_sha256','workflow_sha256'):
        if identity.get(key)!=group.get(key):raise ValueError('Partial recovery original source binding differs: '+key)
    for key in ('run_id','run_attempt'):
        if str(identity.get(key))!=str(group.get(key)):raise ValueError('Partial recovery run/attempt changed')
    if admitted.get('repository')!=group.get('repository',os.environ.get('GITHUB_REPOSITORY')):
        raise ValueError('Partial recovery belongs to another repository')
    if (admitted.get('verifier_sha256')!=strict.sha(Path(partial.__file__))
            or admitted.get('native_source_catalog_file_count')!=len(plan['source_hashes'])
            or admitted.get('native_asset_manifest_sha256')!=plan['asset_manifest_sha256']
            or admitted.get('native_asset_cache_key')!=plan['asset_cache_key']):
        raise ValueError('Partial recovery verifier or original dependency catalog changed')
    partial.verify_plan(Path(plan_path).read_bytes(),identity)
    pinned={row['name']:row for row in group['artifacts']}
    recorded={row['name']:row for row in admitted.get('original_artifacts',[])}
    for kind in ('receipts','frames'):
        name=f"car-{kind}-{group['run_id']}-{group['run_attempt']}-{job['id']}"
        if name not in pinned or recorded.get(name)!={key:pinned[name][key]for key in ('id','name','digest','size_in_bytes')}:
            raise ValueError('Partial recovery original artifact identity/digest differs')
    selected=[row for row in admitted.get('jobs',[])if row.get('job_id')==job['id']]
    if len(selected)!=1 or selected[0].get('selected_frames')!=selected_frames:
        raise ValueError('Partial recovery receipt does not cover exactly the selected frames')
    actual=partial.verify_job(plan,identity,job,selected_frames,ReceiptDirectory(directory),ReceiptDirectory(frames_directory))
    if actual!=selected[0]:raise ValueError('Current original artifacts differ from the admitted recovery proof')
    return {'job_id':job['id'],'frames':selected_frames,'run_id':str(group['run_id']),
            'run_attempt':str(group['run_attempt']),'file_sha256':actual['original_receipt_sha256'],
            'partial_output_recovery':{'recovery_id':recovery_id,'receipt_file':str(relative),
                'receipt_sha256':recovery['sha256'],'original_failure':actual['original_failure'],
                'original_runtime_binding':actual['original_runtime_binding'],
                'entire_job_success_claimed':False,'environment_gate_pass':False,'final_video_pass':False}}


def validate_manifest(manifest, root=ROOT, check_checkout=True):
    if (manifest.get('schema')!=SCHEMA or manifest.get('status')!=ADMISSION
            or manifest.get('reference_sha256')!=REFERENCE_SHA256
            or manifest.get('frame_count')!=FRAME_COUNT or manifest.get('fps')!=24
            or manifest.get('kind')!='ENVIRONMENT_REVIEW_ONLY'
            or manifest.get('final_video_pass') is not False
            or manifest.get('environment_gate_pass') is not False
            or manifest.get('missing_frames')!=[]):
        raise ValueError('Cross-run integration is not a complete explicit environment review admission')
    quality=manifest.get('profile',{})
    if (set(quality)!= {'width','height','samples'}
            or any(type(quality[key]) is not int or quality[key]<=0 for key in quality)
            or (quality['width'],quality['height'])not in ((720,1280),(1080,1920))
            or quality['samples']<32):
        raise ValueError('Environment review needs one explicit native image profile')
    target=manifest.get('target_source_hashes')
    if (not isinstance(target,dict) or not target
            or any(not dependency_path(name) or not digest(value) for name,value in target.items())):
        raise ValueError('The target render dependency catalog is incomplete or malformed')
    if check_checkout and target!=current_catalog(root):
        raise ValueError('The reviewed target dependencies differ from this checkout; review only affected scopes again')
    assets=manifest.get('asset_binding',{})
    if (not digest(assets.get('asset_manifest_sha256'))
            or not re.fullmatch('car-refs-assets-v1-[0-9a-f]{64}',assets.get('asset_cache_key',''))
            or check_checkout and assets!=current_asset_binding(root)):
        raise ValueError('Asset manifest/converter binding differs; explicit asset-scope review is required')
    groups=manifest.get('source_groups')
    rows=manifest.get('frame_sources')
    if not isinstance(groups,list) or not groups or not isinstance(rows,list):
        raise ValueError('Missing explicit original source groups/frame provenance')
    if [row.get('frame') for row in rows]!=list(range(FRAME_COUNT)) or any(type(row.get('frame')) is not int for row in rows):
        raise ValueError('Cross-run review must name each absolute frame0..622 exactly once')
    by_id={}
    for group in groups:
        name=group.get('id')
        if not isinstance(name,str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',name) or name in by_id:
            raise ValueError('Source group identity is missing or ambiguous')
        by_id[name]=group
        for field,length in (('git_sha',40),('plan_id',64),('plan_file_sha256',64),('request_sha256',64),('workflow_sha256',64)):
            if not digest(group.get(field),length):
                raise ValueError('Original native source group lacks a pinned '+field)
        if any(not re.fullmatch('[1-9][0-9]*',str(group.get(field,''))) for field in ('run_id','run_attempt')):
            raise ValueError('Original native source group lacks run/attempt identity')
        selected=[row['frame'] for row in rows if row.get('source_group')==name]
        proof=group.get('source_equivalence',{})
        if (not selected or group.get('selected_frames')!=selected
                or proof.get('status')!='APPROVED_FOR_EXACT_SELECTED_FRAMES'
                or proof.get('selected_frames')!=selected
                or proof.get('target_catalog_sha256')!=canonical_hash(target)
                or not digest(proof.get('native_catalog_sha256'))
                or not isinstance(proof.get('module_deltas'),list)
                or not isinstance(proof.get('rationale'),str) or len(proof['rationale'].strip())<20
                or not proof.get('review_files')):
            raise ValueError('Frame-scoped source equivalence is absent or not tied to the exact selection')
        for review in proof['review_files']:
            path=Path(review.get('path',''))
            if (path.is_absolute() or '..' in path.parts or path.parts[:2]!=('car_references','qa')
                    or not digest(review.get('sha256'))):
                raise ValueError('Equivalence evidence must be an immutable repository QA record')
            if check_checkout and (not(root/path).is_file() or strict.sha(root/path)!=review['sha256']):
                raise ValueError('Source equivalence review evidence changed or is unavailable')
        artifacts=group.get('artifacts')
        if not isinstance(artifacts,list) or not artifacts:
            raise ValueError('Selected native group has no exact GitHub artifact manifest')
        names=set();ids=set()
        for artifact in artifacts:
            if (type(artifact.get('id'))is not int or artifact['id']<=0 or artifact['id'] in ids
                    or not isinstance(artifact.get('name'),str) or artifact['name'] in names
                    or not re.fullmatch('car-(?:direct-plan|receipts|frames)-[1-9][0-9]*-[1-9][0-9]*-v01-[0-9]{3}-[0-9]{6}-[0-9]{6}',artifact['name'])
                    or not re.fullmatch('sha256:[0-9a-f]{64}',artifact.get('digest',''))
                    or type(artifact.get('size_in_bytes'))is not int or artifact['size_in_bytes']<=0):
                raise ValueError('Native artifact identity/digest/size is malformed or duplicated')
            ids.add(artifact['id']);names.add(artifact['name'])
        recovery_declarations(group,rows,root,check_checkout)
    for row in rows:
        if (row.get('source_group') not in by_id or not digest(row.get('sha256'))
                or row.get('file')!=f"frame_{row['frame']:06d}.png"
                or type(row.get('bytes'))is not int or row['bytes']<=0
                or any(row.get(key)!=quality[key] for key in quality)
                or row.get('fps')!=24 or not isinstance(row.get('job_id'),str)
                or not re.fullmatch('v01-[0-9]{3}-[0-9]{6}-[0-9]{6}',row['job_id'])):
            raise ValueError('Selected frame profile, source group or immutable PNG identity is invalid')
    return by_id


def load_original_plan(path,group,manifest):
    if strict.sha(path)!=group['plan_file_sha256']:
        raise ValueError('Original plan file bytes changed in transit')
    plan=json.loads(Path(path).read_text());identity=dict(plan);plan_id=identity.pop('plan_id')
    if canonical_hash(identity)!=plan_id or plan_id!=group['plan_id'] or plan['git_sha']!=group['git_sha']:
        raise ValueError('Original immutable plan/source identity is invalid')
    request=plan['request'];chosen=set(group['selected_frames'])
    if (request.get('stage') not in ('env_canary','env_motion','env_full')
            or request.get('audit_mode') or request.get('native_shot_overrides')
            or not chosen.issubset(request['frames'])
            or chosen.intersection(request.get('component_probe_frames',[]))
            or any(chosen.intersection(value) for key,value in request.items() if key.endswith('_diagnostic_frames') and value)):
        raise ValueError('Selected original frames are diagnostic, actor, audit, probe or missing')
    verify_assembly_actor_mode(plan,'environment')
    if any(request.get(key)!=value for key,value in manifest['profile'].items()):
        raise ValueError('Original native plan differs from the review quality profile')
    native=dependency_catalog(plan);proof=group['source_equivalence']
    if (canonical_hash(native)!=proof['native_catalog_sha256']
            or source_delta(native,manifest['target_source_hashes'])!=proof['module_deltas']):
        raise ValueError('The approved frame-scoped equivalence omits or changes a source module delta')
    if plan.get('request_sha256')!=group['request_sha256']:
        raise ValueError('Original request digest differs from its immutable plan')
    if any(plan.get(key)!=value for key,value in manifest['asset_binding'].items()):
        raise ValueError('Selected native frames used a different asset/converter binding; scope review is required')
    return plan


def verify_selected_record(row,record,summary,plan,job):
    frame=row['frame']
    if (frame not in job['frames'] or row['job_id']!=job['id']
            or record.get('frame_zero_based')!=frame or summary.get('frame_zero_based')!=frame
            or any(record.get(key)!=row[key] or summary.get(key)!=row[key]
                   for key in ('file','sha256','bytes','width','height','samples','fps'))):
        raise ValueError('Selected native record differs from the approved original PNG/frame identity')
    for native in (record,summary):
        verify_assembly_frame_actor(native,None,frame)
        metadata=native.get('builder_metadata',{})
        if native.get('pose_diagnostic_only') or metadata.get('pose_diagnostic_only'):
            raise ValueError('A diagnostic native snapshot cannot enter ordinary environment review')
    return {'frame':frame,'source_group':row['source_group'],'job_id':job['id'],
            'git_sha':plan['git_sha'],'plan_id':plan['plan_id'],
            'sha256':row['sha256'],'bytes':row['bytes'],
            'actual_individual_scene_save_reopen':record.get('scene_snapshot') is not None}


def assemble(integration_path,work,output):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Cross-run artifact collection and full environment encoding run on GitHub only')
    integration_path=Path(integration_path).resolve();manifest=json.loads(integration_path.read_text())
    groups=validate_manifest(manifest)
    if strict.sha(integration_path)!=os.environ.get('CAR_ENV_REVIEW_INTEGRATION_SHA256'):
        raise ValueError('Integration bytes differ from the published review workflow binding')
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()!=os.environ.get('GITHUB_SHA'):
        raise ValueError('Review assembly checkout differs from its published source')
    repository=os.environ.get('GITHUB_REPOSITORY','')
    if manifest.get('repository')!=repository:
        raise ValueError('Cross-repository artifact substitution is not allowed')
    work=Path(work);output=Path(output)
    if any(path.exists() and any(path.iterdir()) for path in (work,output)):
        raise ValueError('Review assembly requires empty work/output directories')
    work.mkdir(parents=True,exist_ok=True);output.mkdir(parents=True,exist_ok=True)
    selected={row['frame']:row for row in manifest['frame_sources']}
    images={};proofs=[];artifact_proofs=[];runtime_proofs=[];bundle_inputs=[];recovery_proofs=[]
    for name,group in groups.items():
        api=GitHubArtifacts(repository,group['run_id'],group['run_attempt'],os.environ.get('CAR_ASSEMBLY_TOKEN'))
        available={artifact['id']:artifact for artifact in api.list()}
        pinned={artifact['name']:artifact for artifact in group['artifacts']}
        prefix='car-direct-plan-'+api.run_id+'-'+api.attempt+'-'
        jobs=sorted({selected[f]['job_id']for f in group['selected_frames']})
        expected={f'car-{kind}-{api.run_id}-{api.attempt}-{job}'for kind in ('direct-plan','receipts','frames')for job in jobs}
        if set(pinned)!=expected:
            raise ValueError('Integration artifacts do not cover exactly the selected native jobs')
        local={}
        for artifact_name,expected_artifact in pinned.items():
            actual=available.get(expected_artifact['id'])
            if (actual is None or actual.get('workflow_run',{}).get('head_sha')!=group['git_sha']
                    or any(actual.get(key)!=expected_artifact[key]for key in ('id','name','digest','size_in_bytes'))):
                raise ValueError('Original GitHub artifact provenance differs from the approved integration')
            directory=work/name/artifact_name
            artifact_proofs.append({'source_group':name,**api.download(actual,directory)})
            local[artifact_name]=directory
        first=local[prefix+jobs[0]]/'car_render_plan.json'
        plan=load_original_plan(first,group,manifest)
        bundle_inputs.append((first,name+'/car_render_plan.json'))
        planned={job['id']:job for job in plan['jobs']}
        recoveries=recovery_declarations(group,manifest['frame_sources'])
        for job_id in jobs:
            job=planned.get(job_id)
            if job is None:raise ValueError('Selected job is absent from its native plan')
            plan_path=local[prefix+job_id]/'car_render_plan.json'
            if plan_path.read_bytes()!=first.read_bytes():
                raise ValueError('Selected source matrix does not share identical immutable plan bytes')
            receipt_directory=local[f'car-receipts-{api.run_id}-{api.attempt}-{job_id}']
            frames_directory=local[f'car-frames-{api.run_id}-{api.attempt}-{job_id}']
            chosen=sorted(set(job['frames']).intersection(group['selected_frames']))
            runtime_proof=verify_selected_job_runtime(receipt_directory,frames_directory,plan,first,
                {**group,'repository':repository},job,chosen,recoveries.get(job_id))
            runtime_proofs.append({'source_group':name,**runtime_proof})
            partial_proof=runtime_proof.get('partial_output_recovery')
            for filename in (partial.RECEIPTS if partial_proof else RECEIPT_FILES):
                bundle_inputs.append((receipt_directory/filename,name+'/'+job_id+'/'+filename))
            if partial_proof:
                recovery_proofs.append({'source_group':name,'job_id':job_id,'frames':chosen,**partial_proof})
                bundle_inputs.append((ROOT/partial_proof['receipt_file'],name+'/'+job_id+'/selected_partial_recovery.json'))
            receipt=json.loads((receipt_directory/'job_receipt.json').read_text())
            full={row['frame_zero_based']:row for row in json.loads((receipt_directory/'frame_records.json').read_text())}
            summaries={row['frame_zero_based']:row for row in receipt['frames']}
            for frame in chosen:
                row=selected[frame]
                proof=verify_selected_record(row,full[frame],summaries[frame],plan,job)
                image=frames_directory/row['file']
                actual=strict.png_info(image)
                if any(actual[key]!=row[key]for key in ('sha256','bytes','width','height')):
                    raise ValueError('Actual selected PNG differs from its immutable native receipt')
                if frame in images:raise ValueError('Duplicate selected native frame')
                images[frame]=image.resolve();proofs.append(proof)
                if partial_proof:
                    for phase in ('before','after'):
                        filename=f"resources/F{frame:06d}_{full[frame]['shot']}.{phase}.json"
                        bundle_inputs.append((receipt_directory/filename,name+'/'+job_id+'/'+filename))
    if sorted(images)!=list(range(FRAME_COUNT)):
        raise ValueError('Complete verified review coverage was not obtained')
    sequence=work/'sequence';sequence.mkdir()
    for frame,path in images.items():(sequence/f'frame_{frame:06d}.png').symlink_to(path)
    video=output/'VIDEO_01_ENVIRONMENT_REVIEW_SILENT.mp4'
    strict.encode_video(sequence,video,None,12)
    meta=strict.verify_timeline(video,manifest['profile']['width'],manifest['profile']['height'])
    if strict.audio_stream(meta)is not None:raise ValueError('Unexpected private audio in environment review')
    sheet=contact_sheet(sequence,output/'VIDEO_01_ENVIRONMENT_REVIEW_CONTACT_SHEET.jpg')
    bundle=output/'VIDEO_01_ENVIRONMENT_REVIEW_IMMUTABLE_RECEIPTS.zip'
    with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as zipped:
        zipped.write(integration_path,'approved_integration.json')
        for source,destination in bundle_inputs:zipped.write(source,destination)
    proofs.sort(key=lambda row:row['frame'])
    result={'schema':OUTPUT_SCHEMA,'status':'TECHNICAL_PASS_CROSS_RUN_ENVIRONMENT_REVIEW_NOT_ENVIRONMENT_GATE',
            'integration_sha256':strict.sha(integration_path),'target_catalog_sha256':canonical_hash(manifest['target_source_hashes']),
            'assembly_git_sha':os.environ['GITHUB_SHA'],'assembly_run_id':os.environ['GITHUB_RUN_ID'],
            'assembly_run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],'source_artifacts':artifact_proofs,'native_runtime_bindings':runtime_proofs,
            'selected_partial_output_recoveries':recovery_proofs,
            'some_original_native_jobs_remain_failed':bool(recovery_proofs),
            'original_frame_provenance':proofs,'frame_provenance_sha256':canonical_hash(proofs),
            'video':strict.output_summary(video,meta),'contact_sheet':sheet,
            'immutable_receipts':{'file':bundle.name,'sha256':strict.sha(bundle),'bytes':bundle.stat().st_size},
            'reference_sha256':REFERENCE_SHA256,'private_source_media_used_or_uploaded':False,'audio':'INTENTIONALLY_SILENT_ENVIRONMENT_REVIEW',
            'mixed_native_plans_explicitly_reviewed':True,'final_actor_video':False,'environment_gate_pass':False,
            'visual_pass':False,'motion_pass':False,'full_video_qa_rounds':0,'remaining_visual_issues':manifest.get('remaining_visual_issues',[]),
            'encoding':{'codec':'libx264','crf':12,'fps':24,'interpolation':False,'compression_visual_qa':'NOT_REVIEWED'},
            'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    (output/'VIDEO_01_ENVIRONMENT_REVIEW.receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--integration',type=Path,required=True)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--work-dir',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.check_only:
        groups=validate_manifest(json.loads(args.integration.read_text()))
        print(json.dumps({'explicit_complete_review_integration_valid':True,'source_groups':len(groups),'environment_gate_pass':False}))
        return
    if args.work_dir is None or args.output is None:parser.error('work-dir/output required')
    try:result=assemble(args.integration,args.work_dir,args.output)
    except Exception as error:
        args.output.mkdir(parents=True,exist_ok=True)
        message=(str(error)if isinstance(error,(ValueError,RuntimeError))and 'http'not in str(error).lower()else type(error).__name__)
        (args.output/'ENVIRONMENT_REVIEW_ASSEMBLY_FAILED.json').write_text(json.dumps({'status':'FAILED_CLOSED','error':message,'environment_gate_pass':False},indent=2)+'\n')
        raise SystemExit('Review assembly failed closed: '+message)from None
    print(json.dumps({'status':result['status'],'video':result['video'],'environment_gate_pass':False}))


if __name__=='__main__':main()
