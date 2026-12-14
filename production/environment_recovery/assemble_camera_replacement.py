#!/usr/bin/env python3
"""Assemble one explicitly proven camera repair from original/revised artifacts; no render."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
from camera_replacement_contract import MODE, digest, require, validate_proof, valid_hash
from recover_environment import (SOURCE, CONTRACT_SHA, SCENE, TIMELINE, read, write, sha,
                                 verify_checkout, validate_selection, verify_receipt, encode_verified)


def verify_replacement_selection(selection, proof, proof_sha, baseline_selection_sha, request):
    require(selection.get('schema')=='uphill.camera-replacement-selection/v1'
            and selection.get('status')=='READY' and selection.get('proof_sha256')==proof_sha
            and selection.get('baseline_selection_sha256')==baseline_selection_sha
            and selection.get('revised_source_commit')==proof['revised_source_commit']
            and selection.get('replacement_request')==proof['replacement_request'], 'Replacement selection binding differs')
    rows=selection['workers'];jobs={j['id'] for j in request['jobs']}
    require(len(rows)==len(jobs) and {r['job_id'] for r in rows}==jobs
            and len({r['artifact_id'] for r in rows})==len(rows),'Select one artifact per scoped repair worker')
    for row in rows:
        require(re.fullmatch('[a-z0-9][a-z0-9_-]{0,70}',row['job_id']) is not None
                and all(type(row.get(k)) is int and row[k]>0 for k in ('artifact_id','run_id','run_attempt','workflow_job_id'))
                and isinstance(row.get('workflow_commit'),str) and re.fullmatch('[0-9a-f]{40}',row['workflow_commit']) is not None
                and valid_hash(row.get('zip_sha256')), 'Fill real scoped worker identities and ZIP hashes')
    return rows


def merge_frames(baseline, replacement, scope):
    require(sorted(baseline)==list(range(1,455)), 'Baseline must cover all454 positions exactly once')
    require(sorted(replacement)==scope, 'Replacement outputs differ from the declared measured scope')
    return {f:(replacement if f in replacement else baseline)[f] for f in range(1,455)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline-root','source-root','baseline-selection','replacement-selection','proof',
                 'measurements','generator','patch','replacement-contract','output'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--contract',default=str(Path(__file__).with_name('render_source_contract.json')))
    args=p.parse_args()
    require(os.environ.get('GITHUB_ACTIONS')=='true','Artifact collection/encoding runs on GitHub Actions only')
    oldroot,root,out=map(lambda x:Path(x).resolve(),(args.baseline_root,args.source_root,args.output))
    old,parent=verify_checkout(oldroot,Path(args.contract));proof=read(args.proof);new=read(args.replacement_contract)
    require(new.get('schema')=='uphill.camera-replacement-source-contract/v1'
            and set(new['bundle_files'])==set(old['bundle_files'])|{
                'uphill/camera_repair_request.json','uphill/camera_repair_equivalence_manifest.json'},
            'Unexpected file in the revised native source/font package')
    files={n:(root/n).read_bytes() for n in new['bundle_files']}
    head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    require(head==proof['revised_source_commit']==new['render_source_commit'],'Revised checkout identity differs')
    require(all(digest(files[n])==h for n,h in new['bundle_files'].items()),'Revised source/font bundle differs')
    actual={p.relative_to(root).as_posix() for p in (root/'uphill').iterdir() if p.suffix in {'.py','.json','.mjs','.txt'}}
    require(actual==set(new['source_hashes']) and new['source_hashes']==proof['revised_source_hashes'],
            'Revised worker source closure differs')
    path=proof['replacement_request']['path']
    require(new['request_id']==proof['replacement_request']['id'] and new['request_sha256']==sha(root/path),
            'Replacement source contract/request differs')
    checked=validate_proof(proof,Path(args.contract).read_bytes(),(oldroot/'uphill/native_equivalence_manifest.json').read_bytes(),
        (oldroot/'uphill/request.json').read_bytes(),files[path],files,(oldroot/'uphill/scene.py').read_bytes(),
        (oldroot/'uphill/native_equivalence.py').read_bytes(),Path(args.patch).read_bytes(),
        Path(args.measurements).read_bytes(),Path(args.generator).read_bytes())
    request,scope=checked['replacement_request'],checked['scope']
    baseline_rows=validate_selection(read(args.baseline_selection),old,parent)
    revised_rows=verify_replacement_selection(read(args.replacement_selection),proof,sha(args.proof),
                                             sha(args.baseline_selection),request)
    require(len({r['artifact_id'] for r in baseline_rows+revised_rows})==len(baseline_rows+revised_rows),
            'One artifact cannot serve as both original and replacement producer')
    require(not out.exists(),'Use a new output directory');out.mkdir(parents=True);work=out/'inputs';work.mkdir()
    sys.path.insert(0,str(oldroot))
    from uphill.assemble_run import api,extract_artifact
    from uphill.finish import SCHEMA as finish_schema
    configs={'baseline':(old,parent,read(oldroot/parent['native_equivalence_manifest']),CONTRACT_SHA,'worker_receipts'),
             'replacement':(new,request,checked['revised_audit'],sha(args.replacement_contract),'replacement_receipts')}
    attempted={}
    for run,attempt in sorted({(r['run_id'],r['run_attempt']) for r in baseline_rows+revised_rows}):
        listed=[];page=1
        while True:
            data=api(f'/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100&page={page}')
            listed.extend(data['jobs'])
            if len(listed)>=data['total_count']:break
            page+=1
        attempted[run,attempt]={j['id']:j for j in listed}
    def hydrate(task):
        group,row=task;contract,req,audit,contract_sha,receipt_dir=configs[group]
        job=next(j for j in req['jobs'] if j['id']==row['job_id'])
        state=attempted[row['run_id'],row['run_attempt']].get(row['workflow_job_id'],{})
        require(state.get('status')=='completed' and state.get('conclusion')=='success'
                and state.get('head_sha')==row['workflow_commit'] and row['job_id'] in state.get('name',''),
                'Selected job is not a matching successful actual producer')
        meta=api('/actions/artifacts/'+str(row['artifact_id']))
        name=f"uphill-{row['run_id']}-{row['job_id']}-{row['run_attempt']}"
        require(meta['id']==row['artifact_id'] and meta['name']==name and meta['workflow_run']['id']==row['run_id']
                and meta['workflow_run']['head_sha']==row['workflow_commit']
                and meta.get('digest','sha256:'+row['zip_sha256'])=='sha256:'+row['zip_sha256'], 'Artifact metadata/digest differs')
        folder=work/group/row['job_id'];extract_artifact(meta,folder,row['zip_sha256'])
        receipt,report,frames,att=verify_receipt(folder,row,job,contract,finish_schema,audit['frame_to_representative'],contract_sha)
        require(report.get('request_path')==('uphill/request.json' if group=='baseline' else path), 'Worker request path differs')
        require(report.get('native_equivalence')==dict(manifest_file=req['native_equivalence_manifest'],
                manifest_sha256=contract['source_hashes'][req['native_equivalence_manifest']]),'Worker native alias audit differs')
        evidence=dict(row,group=group,producer_key=group+':'+row['job_id'],artifact_name=name,
            size_in_bytes=meta['size_in_bytes'],render_source_commit=contract['render_source_commit'],
            receipt_file=receipt_dir+'/'+row['job_id']+'.json',receipt_sha256=sha(receipt),
            receipt_source_commit=report['source_commit'],workflow_job_name=state['name'],runner_labels=state.get('labels',[]))
        if att:evidence.update(attestation_file=receipt_dir+'/'+row['job_id']+'.attestation.json',attestation_sha256=sha(att))
        return evidence,receipt,report,frames,att
    tasks=[('baseline',r) for r in baseline_rows]+[('replacement',r) for r in revised_rows]
    with ThreadPoolExecutor(max_workers=4) as pool:workers=list(pool.map(hydrate,tasks))
    groups={'baseline':{},'replacement':{}}
    for e,receipt,report,frames,att in workers:
        for item in report['frames']:
            f=item['frame'];require(f not in groups[e['group']],'Duplicate selected output frame')
            groups[e['group']][f]=(frames[f],e,item)
    merged=merge_frames(groups['baseline'],groups['replacement'],scope)
    archive=[w for w in workers if w[0]['group']=='replacement' and w[2]['job'].get('archive_scene')]
    require(len(archive)==1,'Require one revised archive worker')
    owner,receipt,report,_,att=archive[0];scene=receipt.parent/SCENE;timeline=receipt.parent/TIMELINE;t=read(timeline)
    require(report['scene']==dict(file=SCENE,sha256=sha(scene))
            and report['interaction_timeline']['file']==TIMELINE and report['interaction_timeline']['sha256']==sha(timeline)
            and t['source_commit']==report['source_commit'] and t['source_hashes']==new['source_hashes']
            and t['actor_free'] is True and t['scene']==report['scene']
            and [x['frame'] for x in t['frames']]==list(range(1,455)), 'Revised packed scene/full timeline pairing differs')
    if att:require(read(att)['interaction_timeline_sha256']==sha(timeline),'Revised archive attestation differs')
    audio_meta=api('/actions/artifacts/'+str(old['audio']['id']))
    audio=extract_artifact(audio_meta,work/'audio',old['audio']['zip_sha256']);mixes=list((work/'audio').rglob('mix.wav'))
    require(len(mixes)==1 and sha(mixes[0])==old['audio']['mix_sha256'],'Selected A01 audio differs')
    video=out/'UPHILL_ENVIRONMENT_REVIEW.mp4';probe=encode_verified({f:r[0] for f,r in merged.items()},video,mixes[0])
    collector=dict(run_id=int(os.environ['GITHUB_RUN_ID']),run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),workflow_commit=os.environ['GITHUB_SHA'])
    provenance=dict(schema='uphill.camera-replacement-provenance/v1',mode=MODE,collector=collector,
        baseline_source_commit=SOURCE,revised_source_commit=head,parent_request=proof['parent_request'],
        replacement_request=proof['replacement_request'],replacement_frames=scope,proof_sha256=sha(args.proof),
        baseline_selection_sha256=sha(args.baseline_selection),replacement_selection_sha256=sha(args.replacement_selection),
        baseline_contract_sha256=CONTRACT_SHA,replacement_contract_sha256=sha(args.replacement_contract),
        workers=[w[0] for w in workers],archive_producer_key=owner['producer_key'],audio_artifact=audio,
        superseded_baseline_frames=[dict(frame=f,sha256=groups['baseline'][f][2]['sha256'],
                                        producer_key=groups['baseline'][f][1]['producer_key']) for f in scope],
        receipt_policy='Original receipt/timeline bytes retained. Each frame retains its actual producer identity. Camera proof is technical, not visual approval.')
    pin_path=out/'CAMERA_REPLACEMENT_PROVENANCE.json';write(pin_path,provenance)
    common=dict(source_commit=head,run_id=collector['run_id'],request_id=parent['id'],actor_free=True,
        provenance_mode=MODE,parent_request=proof['parent_request'],replacement_request=proof['replacement_request'],
        render_artifacts=provenance['workers'],camera_replacement_provenance=dict(file=pin_path.name,sha256=sha(pin_path)))
    inventory=[dict(frame=f,sha256=row[2]['sha256'],native_sha256=row[2]['native_sha256'],
        native_representative_frame=row[2]['native_representative_frame'],native_reused=row[2]['native_reused'],
        producer_key=row[1]['producer_key']) for f,row in merged.items()]
    assembled=dict(common,schema='uphill.assembled/v1',frame_count=454,fps=24,resolution=[1080,1920],
        duration_seconds=454/24,video_file=video.name,video_sha256=sha(video),source_reference_pixels_used=False,
        audio_supplied=True,audio_sha256=sha(mixes[0]),audio_auditioned=False,visual_status='NOT_REVIEWED',frames=inventory)
    write(video.with_suffix('.json'),assembled);write(out/'ENCODED_STREAMS.json',probe)
    candidate=dict(common,schema='uphill.environment-master-candidate/v1',status='PENDING_ACTUAL_FILM_REVIEW',
        reference_pixels_included=False,frames=454,fps=24,resolution=[1080,1920],scene_sha256=sha(scene),video_sha256=sha(video),
        interaction_timeline=report['interaction_timeline'],audio_sha256=sha(mixes[0]),audio_auditioned=False,
        audio_artifact=audio,archive_producer_key=owner['producer_key'])
    write(out/'ENVIRONMENT_CANDIDATE.json',candidate)
    evidence={SCENE:scene,TIMELINE:timeline,'ENVIRONMENT_CANDIDATE.json':out/'ENVIRONMENT_CANDIDATE.json',
        pin_path.name:pin_path,'CAMERA_REPLACEMENT_PROOF.json':args.proof,'CAMERA_SCOPE_MEASUREMENTS.json':args.measurements,
        'MEASUREMENT_GENERATOR.py':args.generator,'CAMERA_REPLACEMENT.patch':args.patch,
        'BASELINE_SELECTION.json':args.baseline_selection,'CAMERA_REPLACEMENT_SELECTION.json':args.replacement_selection,
        'BASELINE_SOURCE_CONTRACT.json':args.contract,'REPLACEMENT_SOURCE_CONTRACT.json':args.replacement_contract,
        'BASELINE_NATIVE_AUDIT.json':oldroot/'uphill/native_equivalence_manifest.json',
        'BASELINE_SCENE_SOURCE.py':oldroot/'uphill/scene.py','BASELINE_EQUIVALENCE_SOURCE.py':oldroot/'uphill/native_equivalence.py',
        'PARENT_REQUEST.json':oldroot/'uphill/request.json','REPLACEMENT_REQUEST.json':root/path}
    bundle=out/'UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in new['bundle_files']:z.write(root/name,name)
        for name,source in evidence.items():z.write(source,name)
        for e,r,_,_,att in workers:
            z.write(r,e['receipt_file'])
            if att:z.write(att,e['attestation_file'])
    shutil.rmtree(work)
    print(json.dumps(dict(status=candidate['status'],video_sha256=sha(video),source_zip_sha256=sha(bundle),
        retained_frames=454-len(scope),replacement_frames=len(scope),collector=collector)))


if __name__=='__main__':main()
