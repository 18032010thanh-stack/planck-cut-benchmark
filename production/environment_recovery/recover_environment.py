#!/usr/bin/env python3
"""Explicit same-render-source recovery assembly. No rendering or artifact discovery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

SOURCE = '737e1aab3d330730a2f4befe2941b16c7b578d56'
REQUEST_SHA = '612b190d28de68ece8689a46b3c141fdc99dfbe3e05f27ec764ddc6e998bc04b'
CONTRACT_SHA = '88e953ea9c80caeed68f0cee3dd9b0452bfa2f01d37c7f11622e4ba138f6778f'
SCENE, TIMELINE = 'UPHILL_ENVIRONMENT_CANDIDATE.blend', 'INTERACTION_TIMELINE.json'
ATTESTATION = 'RENDER_SOURCE_ATTESTATION.json'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def verify_checkout(root, contract_path):
    require(sha(contract_path) == CONTRACT_SHA, 'Recovery source contract changed')
    contract = read(contract_path)
    require(contract['render_source_commit'] == SOURCE and contract['request_sha256'] == REQUEST_SHA,
            'This adapter accepts only the explicitly pinned original render source')
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    require(head == SOURCE, 'Render checkout must be the original exact commit')
    for name, digest in contract['bundle_files'].items():
        require(sha(root/name) == digest, 'Original source/font bytes changed: '+name)
    actual = {p.relative_to(root).as_posix() for p in (root/'uphill').iterdir()
              if p.suffix in {'.py', '.json', '.mjs', '.txt'}}
    require(actual == set(contract['source_hashes']), 'Render source closure has extra/missing files')
    request = read(root/'uphill/request.json')
    require(sha(root/'uphill/request.json') == REQUEST_SHA and request['id'] == contract['request_id']
            and request['stage'] == 'production' and request['authorized'] is True, 'Request differs')
    require(sorted(f for j in request['jobs'] for f in j['frames']) == list(range(1,455)),
            'Original request coverage differs')
    return contract, request


def validate_selection(selection, contract, request):
    require(selection.get('schema') == 'uphill.environment-recovery-selection/v1'
            and selection.get('status') == 'READY', 'Exact artifact selection is not ready')
    require(selection.get('render_source_commit') == SOURCE
            and selection.get('request_id') == request['id']
            and selection.get('request_sha256') == REQUEST_SHA
            and selection.get('source_contract_sha256') == CONTRACT_SHA, 'Selection source/request differs')
    rows = selection['workers']
    require(len(rows) == len(request['jobs']) and {r['job_id'] for r in rows} == {j['id'] for j in request['jobs']},
            'Select exactly one artifact per original job; partial/mixed-source selection is rejected')
    require(len({r['artifact_id'] for r in rows}) == len(rows), 'Duplicate selected artifact')
    for r in rows:
        require(all(type(r.get(k)) is int and r[k] > 0 for k in
                    ('artifact_id','run_id','run_attempt','workflow_job_id')), 'Fill actual artifact/run/job IDs')
        require(isinstance(r.get('workflow_commit'), str) and len(r['workflow_commit']) == 40
                and isinstance(r.get('zip_sha256'), str) and len(r['zip_sha256']) == 64,
                'Fill actual workflow SHA and artifact ZIP SHA')
    return rows


def verify_receipt(folder, selected, job, contract, finish_schema, mapping, contract_sha=CONTRACT_SHA):
    from PIL import Image
    receipts = list(folder.rglob('receipt.json'))
    require(len(receipts) == 1, 'Expected one original worker receipt')
    path, expected = receipts[0], contract['source_hashes']
    source, request_sha = contract['render_source_commit'], contract['request_sha256']
    report, records = read(path), {}
    require(report.get('schema') == 'uphill.native-render/v1' and report.get('technical_status') == 'COMPLETE'
            and report.get('actor_free') is True, 'Worker is incomplete or not actor-free')
    require(report['job'] == job and report['request_id'] == contract['request_id']
            and report['source_hashes'] == expected, 'Worker render parameters/request/source hashes differ')
    require(int(report['run_id']) == selected['run_id'] and int(report['run_attempt']) == selected['run_attempt'],
            'Original receipt run/attempt differs from selected producer')
    require(sorted(x['frame'] for x in report['frames']) == sorted(job['frames']), 'Worker frame coverage differs')
    attested = path.parent/ATTESTATION
    if selected['workflow_commit'] == source:
        require(report['source_commit'] == source and not attested.exists(), 'Original producer identity differs')
    else:
        require(attested.is_file(), 'Different workflow commit needs explicit checkout-source attestation')
        proof = read(attested)
        require(proof.get('schema') == 'uphill.render-source-attestation/v1'
                and proof['render_source_commit'] == source and proof['workflow_commit'] == selected['workflow_commit']
                and proof['source_contract_sha256'] == contract_sha and proof['request_sha256'] == request_sha
                and proof['source_hashes'] == expected and proof['receipt_sha256'] == sha(path)
                and proof['run_id'] == selected['run_id'] and proof['run_attempt'] == selected['run_attempt']
                and proof['job_id'] == job['id'] and report['source_commit'] == proof['workflow_commit'],
                'Backfill attestation does not match the untouched receipt and original source')
    raw_seen, states = {}, {}
    for item in report['frames']:
        f, rep = item['frame'], item['native_representative_frame']
        require(type(f) is int and item['file'] == f'F{f:04d}.png' and mapping[str(f)] == rep,
                'Frame filename/native representative differs')
        png = path.parent/item['file']
        require(sha(png) == item['sha256'], 'Finished frame SHA differs: '+str(f))
        with Image.open(png) as im:
            require(im.size == (1080,1920) and im.info.get('uphill_finish_schema') == finish_schema
                    and im.info.get('frame') == str(f) and im.info.get('native_sha256') == item['native_sha256']
                    and im.info.get('cue_sha256') == expected['uphill/audio_cues.json'], 'PNG provenance differs')
        raw = path.parent/f'native_F{rep:04d}.png'
        if rep not in raw_seen:
            raw_seen[rep] = sha(raw)
            states[rep] = item['native_state_sha256']
        require(item['native_sha256'] == raw_seen[rep] and item['native_state_sha256'] == states[rep]
                and item['native_reused'] is (f != rep), 'Native alias evidence differs')
        records[f] = png
    require(sha(path.parent/'asset_manifest.json') == expected['uphill/asset_manifest.json'],
            'Worker asset rights manifest differs')
    return path, report, records, attested if attested.exists() else None


def encode_verified(records, output, audio):
    """Same encoder command as original finish.assemble; overlays are not repeated."""
    sequence = output.parent/'sequence'
    sequence.mkdir()
    for f,p in records.items():
        (sequence/f'F{f:04d}.png').symlink_to(p.resolve())
    command = ['ffmpeg','-hide_banner','-loglevel','warning','-y','-framerate','24','-start_number','1',
               '-i',str(sequence/'F%04d.png'),'-i',str(audio),'-map','0:v:0','-map','1:a:0',
               '-af',f'apad,atrim=duration={454/24:.10f}','-c:a','aac','-b:a','192k',
               '-frames:v','454','-r','24','-c:v','libx264','-preset','medium','-crf','18',
               '-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    subprocess.run(command, check=True)
    shutil.rmtree(sequence)
    probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams',
                                               '-of','json',str(output)], text=True))
    streams = [x for x in probe['streams'] if x['codec_type'] == 'video']
    require(len(streams) == 1 and int(streams[0]['nb_read_frames']) == 454
            and streams[0]['r_frame_rate'] == '24/1'
            and [streams[0]['width'],streams[0]['height']] == [1080,1920], 'Encoded coverage differs')
    return probe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', required=True); p.add_argument('--selection', required=True)
    p.add_argument('--contract', default=str(Path(__file__).with_name('render_source_contract.json')))
    p.add_argument('--output', required=True)
    args = p.parse_args()
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Recovery assembly is prepared for GitHub Actions only')
    root, output = Path(args.source_root).resolve(), Path(args.output).resolve()
    contract, request = verify_checkout(root, Path(args.contract))
    selection = read(args.selection); selected = validate_selection(selection, contract, request)
    require(not output.exists(), 'Use a new recovery output directory')
    output.mkdir(parents=True); work = output/'inputs'; work.mkdir()
    sys.path.insert(0,str(root))
    from uphill.assemble_run import api, extract_artifact
    from uphill.finish import SCHEMA as finish_schema
    jobs = {j['id']:j for j in request['jobs']}
    mapping = read(root/request['native_equivalence_manifest'])['frame_to_representative']
    # Resolve only the explicitly selected attempts. No latest/run-wide success substitution.
    attempted = {}
    for run, attempt in sorted({(r['run_id'],r['run_attempt']) for r in selected}):
        listed, page = [], 1
        while True:
            data = api(f'/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100&page={page}')
            listed.extend(data['jobs'])
            if len(listed) >= data['total_count']: break
            page += 1
        attempted[run,attempt] = {j['id']:j for j in listed}
    def hydrate(row):
        state = attempted[row['run_id'],row['run_attempt']].get(row['workflow_job_id'],{})
        require(state.get('status') == 'completed' and state.get('conclusion') == 'success'
                and state.get('head_sha') == row['workflow_commit'] and row['job_id'] in state.get('name',''),
                'Selected workflow job is not a matching successful producer')
        meta = api('/actions/artifacts/'+str(row['artifact_id']))
        name = f"uphill-{row['run_id']}-{row['job_id']}-{row['run_attempt']}"
        require(meta['name'] == name and meta['workflow_run']['id'] == row['run_id']
                and meta['workflow_run']['head_sha'] == row['workflow_commit']
                and meta.get('digest','sha256:'+row['zip_sha256']) == 'sha256:'+row['zip_sha256'],
                'Selected GitHub artifact identity/digest differs')
        folder = work/row['job_id']
        extract_artifact(meta,folder,row['zip_sha256'])
        receipt, report, records, attestation = verify_receipt(
            folder,row,jobs[row['job_id']],contract,finish_schema,mapping)
        evidence = dict(row,artifact_name=name,size_in_bytes=meta['size_in_bytes'],
                        receipt_file='worker_receipts/'+row['job_id']+'.json',receipt_sha256=sha(receipt),
                        receipt_source_commit=report['source_commit'],render_source_commit=SOURCE,
                        workflow_job_name=state['name'],runner_labels=state.get('labels',[]))
        if attestation:
            evidence.update(attestation_file='worker_receipts/'+row['job_id']+'.attestation.json',
                            attestation_sha256=sha(attestation))
        return evidence,receipt,report,records,attestation
    with ThreadPoolExecutor(max_workers=4) as pool:
        workers = list(pool.map(hydrate,selected))
    records, owners = {}, {}
    for evidence,receipt,report,frames,att in workers:
        require(not set(records)&set(frames), 'Duplicate recovered frame')
        records.update(frames); owners.update({f:evidence['job_id'] for f in frames})
    require(sorted(records) == list(range(1,455)), 'Recovery requires complete454-frame coverage')
    audio_meta = api('/actions/artifacts/'+str(contract['audio']['id']))
    audio_evidence = extract_artifact(audio_meta,work/'audio',contract['audio']['zip_sha256'])
    mixes = list((work/'audio').rglob('mix.wav'))
    require(len(mixes) == 1 and sha(mixes[0]) == contract['audio']['mix_sha256'], 'Selected A01 mix differs')
    video = output/'UPHILL_ENVIRONMENT_REVIEW.mp4'; probe = encode_verified(records,video,mixes[0])
    archive_workers = [w for w in workers if jobs[w[0]['job_id']].get('archive_scene')]
    require(len(archive_workers) == 1, 'Require original archive-worker ownership')
    ae, receipt, report, _, attestation = archive_workers[0]
    scene, timeline = receipt.parent/SCENE, receipt.parent/TIMELINE
    require(report['scene']['file'] == SCENE and sha(scene) == report['scene']['sha256'], 'Archived scene differs')
    require(report['interaction_timeline']['file'] == TIMELINE
            and sha(timeline) == report['interaction_timeline']['sha256'], 'Archived interaction export differs')
    t = read(timeline)
    require(t['source_commit'] == report['source_commit'] and t['source_hashes'] == contract['source_hashes']
            and t['actor_free'] is True and t['scene'] == report['scene']
            and [f['frame'] for f in t['frames']] == list(range(1,455)), 'Archive source/timeline coverage differs')
    if attestation:
        require(read(attestation)['interaction_timeline_sha256'] == sha(timeline), 'Archive attestation differs')
    collector = dict(run_id=int(os.environ['GITHUB_RUN_ID']),run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
                     workflow_commit=os.environ['GITHUB_SHA'])
    provenance = dict(schema='uphill.explicit-worker-provenance/v1',mode='SAME_RENDER_SOURCE_EXPLICIT_SELECTION',
        render_source_commit=SOURCE,request_sha256=REQUEST_SHA,selection_sha256=sha(args.selection),
        source_contract_sha256=CONTRACT_SHA,collector=collector,workers=[w[0] for w in workers],
        archive_job_id=ae['job_id'],audio_artifact=audio_evidence,
        receipt_policy='Original receipt/timeline bytes retained; explicit attestation distinguishes workflow SHA from checkout SHA.')
    provenance_path = output/'RECOVERY_PROVENANCE.json'; write(provenance_path,provenance)
    common = dict(source_commit=SOURCE,run_id=collector['run_id'],request_id=request['id'],actor_free=True,
                  provenance_mode=provenance['mode'],render_artifacts=provenance['workers'],
                  recovery_provenance={'file':provenance_path.name,'sha256':sha(provenance_path)})
    assembled = dict(common,schema='uphill.assembled/v1',frame_count=454,fps=24,resolution=[1080,1920],
        duration_seconds=454/24,video_file=video.name,video_sha256=sha(video),source_reference_pixels_used=False,
        audio_supplied=True,audio_sha256=sha(mixes[0]),audio_auditioned=False,visual_status='NOT_REVIEWED',
        frames=[dict(frame=f,sha256=sha(records[f]),producer_job_id=owners[f]) for f in range(1,455)])
    write(video.with_suffix('.json'),assembled); write(output/'ENCODED_STREAMS.json',probe)
    candidate = dict(common,schema='uphill.environment-master-candidate/v1',status='PENDING_ACTUAL_FILM_REVIEW',
        reference_pixels_included=False,frames=454,fps=24,resolution=[1080,1920],scene_sha256=sha(scene),
        video_sha256=sha(video),interaction_timeline=report['interaction_timeline'],audio_sha256=sha(mixes[0]),
        audio_auditioned=False,audio_artifact=audio_evidence,archive_job_id=ae['job_id'])
    write(output/'ENVIRONMENT_CANDIDATE.json',candidate)
    bundle = output/'UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in contract['bundle_files']: z.write(root/name,name)
        for source,name in [(scene,SCENE),(timeline,TIMELINE),(output/'ENVIRONMENT_CANDIDATE.json','ENVIRONMENT_CANDIDATE.json'),
                            (provenance_path,provenance_path.name),(Path(args.selection),'RECOVERY_SELECTION.json'),
                            (Path(args.contract),'RENDER_SOURCE_CONTRACT.json')]: z.write(source,name)
        for e,r,_,_,att in workers:
            z.write(r,e['receipt_file'])
            if att: z.write(att,e['attestation_file'])
    # Keep the recovery result lean; native representatives remain in their original artifacts.
    shutil.rmtree(work)
    print(json.dumps(dict(status=candidate['status'],video_sha256=sha(video),source_zip_sha256=sha(bundle),
                          collector=collector,producer_artifacts=[x['artifact_id'] for x in provenance['workers']])))


if __name__ == '__main__':
    main()
