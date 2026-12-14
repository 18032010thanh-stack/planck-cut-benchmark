"""Inactive final collection adapter; no renderer, scene binder or PNG finisher.

The future native worker must emit the bounded receipt described in CONTRACT.md.
Pending inputs fail before downloads. Encoding is restricted to real GitHub jobs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from PIL import Image
from uphill.assemble_run import api, extract_artifact
from uphill.finish import COUNT, FPS, SIZE, sha

REPOSITORY = '18032010thanh-stack/planck-cut-benchmark'
FINISHER = 'production/pending_uphill_actor/finish-fx-prep/process_actor_frame.py'
FINISH_SCHEMA = 'uphill.native-actor-finish/v1'
FX_STAGE = 'after_threshold_invert_before_typography'
ENVIRONMENT_SHA = '05fcb13c126c7436a91a96b9894a71e32a55c6f96c821669f880424b37d0250a'
AUDIO = dict(artifact_id=16727563315, run_id=49236448427,
             zip_sha256='134777f0379a3f87436340469090cc579a4f1e508a9f29d5a85d244663222263',
             mix_sha256='f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c')
PRODUCER_FIELDS = ('artifact_id', 'artifact_name', 'zip_sha256', 'source_commit', 'run_id',
                   'run_attempt', 'job_run_id', 'job_id', 'request_id', 'request_sha256',
                   'receipt_file', 'receipt_sha256', 'frames')


def require(value, message):
    if not value:
        raise ValueError(message)


def full_hash(value, length=64):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{'+str(length)+'}', value),
            'Concrete lowercase hash required; pending input cannot run')


def pinned_file(folder, name, expected):
    full_hash(expected)
    require(isinstance(name, str), 'Missing artifact member name')
    rel = PurePosixPath(name)
    require(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name, 'Unsafe member')
    path = folder / name
    require(path.resolve().is_relative_to(folder.resolve()) and not path.is_symlink()
            and path.is_file() and sha(path) == expected, 'Missing or changed pinned member: '+name)
    return path


def selected_frames(pin):
    return pin.get('selected_frames', pin['frames'])


def validate_repair(request, selection):
    """Optional finite replacement; never infer unchanged frames from changed code."""
    repair = request.get('scoped_repair')
    if repair is None:
        return None
    require(isinstance(repair, dict) and repair.get('schema') == 'uphill.actor-scoped-repair/v1',
            'Invalid scoped repair contract')
    require(isinstance(repair.get('baseline_manifest_file'), str), 'Missing baseline manifest file')
    full_hash(repair['baseline_manifest_sha256'])
    ranges = repair['repaired_ranges']
    require(isinstance(ranges, list) and ranges, 'Explicit repaired ranges required')
    scope = set()
    for pair in ranges:
        require(isinstance(pair, list) and len(pair) == 2
                and all(type(f) is int for f in pair) and 1 <= pair[0] <= pair[1] <= COUNT,
                'Invalid repaired range')
        values = set(range(pair[0], pair[1]+1))
        require(not scope.intersection(values), 'Repaired ranges overlap')
        scope.update(values)
    pins = selection['producers']
    repair_ids = repair['repair_artifact_ids']
    require(isinstance(repair_ids, list) and repair_ids
            and all(type(i) is int and i > 0 for i in repair_ids)
            and len(set(repair_ids)) == len(repair_ids)
            and set(repair_ids).issubset(p['artifact_id'] for p in pins), 'Invalid repair producer set')
    closures = repair['source_closures']
    require(isinstance(closures, dict) and set(closures) == {p['source_commit'] for p in pins},
            'Every selected source needs its exact full closure; no unknown sources')
    for source, closure in closures.items():
        full_hash(source, 40)
        require(isinstance(closure, dict) and set(closure) == set(request['required_source_hashes']),
                'Scoped source closure must retain the complete required path set')
        for digest in closure.values():
            full_hash(digest)
    repaired = set()
    for pin in pins:
        chosen = set(selected_frames(pin))
        if pin['artifact_id'] in repair_ids:
            require(chosen.issubset(scope), 'Repair producer selected outside declared ranges')
            require(closures[pin['source_commit']] == request['required_source_hashes'],
                    'Repair producer does not match the requested repaired source closure')
            repaired.update(chosen)
        else:
            require(not chosen.intersection(scope), 'Baseline producer selected inside repair ranges')
    require(repaired == scope, 'Replacement producers must cover exactly the declared repair ranges')
    return scope


def validate_inputs(request, selection):
    require(request.get('schema') == 'uphill.actor-delivery-request/v1'
            and request.get('authorized') is True and request.get('status') == 'READY',
            'Inactive preparation: supply the concrete authorized delivery request')
    require(isinstance(request.get('id'), str) and request['id'], 'Missing delivery request ID')
    require((request['frames'], request['fps'], request['resolution']) == (COUNT, FPS, list(SIZE))
            and request.get('actor_free') is False, 'Expected the 454/24/1080x1920 actor film')
    require(request['environment_master_sha256'] == ENVIRONMENT_SHA, 'Frozen environment changed')
    full_hash(request['dream_master_sha256'])
    required = request['required_source_hashes']
    require(isinstance(required, dict) and FINISHER in required
            and request.get('actor_authoring_path') in required, 'Actual author and finisher closure required')
    for value in required.values():
        full_hash(value)
    require(selection.get('schema') == 'uphill.actor-delivery-selection/v1'
            and selection.get('request_id') == request['id'], 'Selection/request mismatch')
    producers = selection['producers']
    require(isinstance(producers, list) and producers, 'No actual native producers selected')
    seen, frames = set(), []
    for pin in producers:
        require(type(pin['artifact_id']) is int and pin['artifact_id'] > 0
                and pin['artifact_id'] not in seen, 'Invalid/duplicate producer artifact')
        seen.add(pin['artifact_id'])
        for key in ('run_id', 'run_attempt', 'job_run_id'):
            require(type(pin[key]) is int and pin[key] > 0, 'Actual GitHub producer identity required')
        for key in ('artifact_name', 'request_id', 'job_id'):
            require(isinstance(pin[key], str) and pin[key], 'Missing producer '+key)
        full_hash(pin['source_commit'], 40)
        for key in ('zip_sha256', 'request_sha256', 'receipt_sha256'):
            full_hash(pin[key])
        require(isinstance(pin['frames'], list) and pin['frames']
                and all(type(f) is int and 1 <= f <= COUNT for f in pin['frames'])
                and len(set(pin['frames'])) == len(pin['frames']), 'Invalid whole-job frames')
        chosen = selected_frames(pin)
        require(isinstance(chosen, list) and chosen and all(type(f) is int for f in chosen)
                and len(set(chosen)) == len(chosen) and set(chosen).issubset(pin['frames']),
                'Selected frames must be a unique nonempty subset of the whole job')
        require(request.get('scoped_repair') is not None or 'selected_frames' not in pin,
                'Partial-job selection requires an explicit scoped repair')
        frames.extend(chosen)
    require(sorted(frames) == list(range(1, COUNT+1)), 'Select exactly 454 outputs once; no aliases inferred')
    return validate_repair(request, selection)


def load_baseline(request, selection, scope):
    """Read pinned actual candidate evidence; a defective baseline need not be approved."""
    if scope is None:
        return None
    repair = request['scoped_repair']
    path = pinned_file(ROOT, repair['baseline_manifest_file'], repair['baseline_manifest_sha256'])
    baseline = json.loads(path.read_text())
    require(baseline.get('schema') == 'uphill.actor-film-candidate/v1'
            and baseline.get('actor_free') is False
            and (baseline['frame_count'], baseline['fps'], baseline['resolution']) == (COUNT, FPS, list(SIZE)),
            'Baseline is not the actual complete actor-film candidate')
    full_hash(baseline['video_sha256'])
    for name in ('environment_master_sha256', 'dream_master_sha256'):
        require(baseline[name] == request[name], 'Baseline Master binding differs: '+name)
    require(baseline['audio']['mix_sha256'] == AUDIO['mix_sha256'], 'Baseline A01 audio differs')
    rows = baseline['frames']
    require(sorted(r['frame'] for r in rows) == list(range(1, COUNT+1)), 'Incomplete baseline frame map')
    by_frame = {r['frame']: r for r in rows}
    producers = {p['artifact_id']: p for p in baseline['actor_producers']}
    require(len(producers) == len(baseline['actor_producers']), 'Duplicate baseline producer')
    for frame, row in by_frame.items():
        producer = producers.get(row['actor_producer_artifact_id'])
        require(producer is not None and frame in selected_frames(producer), 'Baseline frame owner differs')
    repair_ids = set(repair['repair_artifact_ids'])
    require(not repair_ids.intersection(producers), 'Replacement must use new actual producer artifacts')
    for pin in selection['producers']:
        if pin['artifact_id'] in repair_ids:
            continue
        original = producers.get(pin['artifact_id'])
        require(original is not None and all(pin[k] == original[k] for k in PRODUCER_FIELDS),
                'Retained producer or original receipt pin differs from baseline')
        require(set(selected_frames(pin)).issubset(selected_frames(original)),
                'Cannot restore a frame excluded from the baseline selection')
    return by_frame


def validate_background(folder, frame, background):
    """Check the retained original receipt; do not relabel E08/E09 provenance."""
    path = pinned_file(folder, background['producer_receipt'], background['producer_receipt_sha256'])
    original = json.loads(path.read_text())
    producer = background['producer']
    require(original.get('schema') == 'uphill.native-render/v1'
            and original.get('actor_free') is True and original.get('technical_status') == 'COMPLETE',
            'Background must retain its original complete environment receipt')
    for key in ('source_commit', 'run_id', 'run_attempt', 'request_id'):
        require(str(original[key]) == str(producer[key]), 'Background producer mismatch: '+key)
    require(original['job']['id'] == producer['job_id'], 'Background job differs')
    require(type(producer['artifact_id']) is int and producer['artifact_id'] > 0, 'Missing BG artifact')
    full_hash(producer['zip_sha256'])
    rows = [r for r in original['frames'] if r['frame'] == frame]
    require(len(rows) == 1, 'Background receipt has no unique target-frame row')
    for key in ('native_sha256', 'native_state_sha256', 'native_representative_frame'):
        require(rows[0][key] == background[key], 'Raw background provenance mismatch: '+key)
    full_hash(background['native_sha256']); full_hash(background['native_state_sha256'])
    require(background['native_file'] == 'native_F%04d.png' % background['native_representative_frame'],
            'Background provenance must identify the raw representative, not its finished PNG')


def collect_selected(request, selection, folders):
    """Read exact selected receipts/PNGs; apply no effects, colors or typography."""
    scope = validate_inputs(request, selection)
    baseline = load_baseline(request, selection, scope)
    records, evidence = {}, []
    for pin in selection['producers']:
        folder = Path(folders[pin['artifact_id']])
        report_path = pinned_file(folder, pin['receipt_file'], pin['receipt_sha256'])
        report = json.loads(report_path.read_text())
        require(report.get('schema') == 'uphill.actor-final-render/v1'
                and report.get('technical_status') == 'COMPLETE' and report.get('actor_free') is False
                and report.get('source_reference_pixels_used') is False, 'Not a completed native actor worker')
        for key in ('source_commit', 'run_id', 'run_attempt', 'request_id', 'request_sha256'):
            require(str(report[key]) == str(pin[key]), 'Worker identity mismatch: '+key)
        require(report['job']['id'] == pin['job_id']
                and sorted(report['job']['frames']) == sorted(pin['frames'])
                and sorted(r['frame'] for r in report['frames']) == sorted(pin['frames']), 'Worker coverage differs')
        for key in ('environment_master_sha256', 'dream_master_sha256'):
            require(report[key] == request[key], 'Worker Master binding differs: '+key)
        expected_hashes = (request['scoped_repair']['source_closures'][pin['source_commit']]
                           if scope is not None else request['required_source_hashes'])
        if scope is not None:
            require(report['source_hashes'] == expected_hashes, 'Worker full source closure differs')
        for name, digest in expected_hashes.items():
            require(report['source_hashes'].get(name) == digest, 'Worker source closure differs: '+name)
        chosen = set(selected_frames(pin))
        for row in report['frames']:
            frame, finish = row['frame'], row['finishing']
            if frame not in chosen:
                continue
            require(frame not in records and row['file'] == f'F{frame:04d}.png', 'Duplicate/noncanonical output')
            path = pinned_file(folder, row['file'], row['sha256'])
            full_hash(row['native_sha256'])
            require(finish['schema'] == FINISH_SCHEMA and type(finish['count']) is int and finish['count'] == 1
                    and finish['raw_sha256'] == row['native_sha256']
                    and finish['finished_sha256'] == row['sha256'], 'PNG finishing must occur exactly once')
            validate_background(folder, frame, row['background'])
            fx = finish['fx']
            require(bool(fx) == (394 <= frame <= 397), 'Exactly F394–397 need native FX evidence')
            if fx:
                require(fx['frame'] == frame and fx['stage'] == FX_STAGE, 'Wrong impact frame/stage')
                fx_path = pinned_file(folder, fx['file'], fx['sha256'])
                fx_path_receipt = pinned_file(folder, fx['producer_receipt'], fx['producer_receipt_sha256'])
                fx_report = json.loads(fx_path_receipt.read_text())
                require(fx_report.get('schema') == 'uphill.native-impact-fx/v1'
                        and fx_report.get('frame') == frame and fx_report.get('png_sha256') == fx['sha256']
                        and fx_report.get('source_commit') == report['source_commit']
                        and str(fx_report.get('run_id')) == str(report['run_id']), 'Impact producer receipt differs')
                with Image.open(fx_path) as im:
                    require(im.format == 'PNG' and im.mode == 'RGBA' and im.size == SIZE, 'Invalid native impact layer')
                stages = finish['stage_order']
                require(stages.index('threshold') < stages.index('native_impact_rgba_after_polarity')
                        < stages.index('sharp_title_and_subtitles'), 'Impact stage order differs')
            with Image.open(path) as im:
                require(im.format == 'PNG' and im.size == SIZE and im.mode == 'RGB', 'Invalid finished actor PNG')
                expected = dict(uphill_actor_finish_schema=FINISH_SCHEMA, actor_free='false', frame=str(frame),
                                native_sha256=row['native_sha256'], finish_applied_count='1',
                                cue_sha256=expected_hashes['uphill/audio_cues.json'],
                                native_fx_sha256=fx['sha256'] if fx else '')
                require(not im.info.get('uphill_finish_schema') and all(im.info.get(k) == v for k, v in expected.items()),
                        'Finished PNG metadata differs or uses the actor-free finisher')
            records[frame] = path
            actual = dict(row, actor_producer_artifact_id=pin['artifact_id'])
            if scope is not None and frame not in scope:
                require(actual == baseline[frame], 'Retained frame evidence differs from baseline: '+str(frame))
            evidence.append(actual)
    require(set(records) == set(range(1, COUNT+1)), 'Incomplete actor film')
    return records, sorted(evidence, key=lambda r: r['frame'])


def encode_candidate(records, audio, output):
    """Reuse the existing encoder settings, bypassing the environment-only collector."""
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Actual encoding is GitHub-only')
    import imageio_ffmpeg
    require(not output.exists() and sha(audio) == AUDIO['mix_sha256'], 'Existing output or changed A01 audio')
    with tempfile.TemporaryDirectory(prefix='uphill-actor-assemble-') as folder:
        stage = Path(folder)
        for frame, path in records.items():
            (stage / f'F{frame:04d}.png').symlink_to(path.resolve())
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'warning', '-y',
            '-framerate', str(FPS), '-start_number', '1', '-i', str(stage/'F%04d.png'), '-i', str(audio),
            '-map', '0:v:0', '-map', '1:a:0', '-af', f'apad,atrim=duration={COUNT/FPS:.10f}',
            '-c:a', 'aac', '-b:a', '192k', '-frames:v', str(COUNT), '-r', str(FPS), '-c:v', 'libx264',
            '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)], check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
            '-show_streams', '-show_format', '-of', 'json', str(output)], text=True))
    video = [s for s in probe['streams'] if s['codec_type'] == 'video']
    sound = [s for s in probe['streams'] if s['codec_type'] == 'audio']
    require(len(video) == len(sound) == 1, 'Expected one video stream and the A01 audio stream')
    stream = video[0]
    require(int(stream['nb_read_frames']) == COUNT and stream['r_frame_rate'] == stream['avg_frame_rate'] == '24/1'
            and (stream['width'], stream['height']) == SIZE and stream['pix_fmt'] == 'yuv420p'
            and sound[0]['codec_name'] == 'aac' and int(sound[0]['sample_rate']) == 48000,
            'Encoded film fails the picture/audio technical contract')
    return probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('request', 'selection', 'work', 'output'):
        parser.add_argument('--'+name, required=True)
    args = parser.parse_args()
    require(os.environ.get('GITHUB_ACTIONS') == 'true' and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY,
            'This inactive adapter only encodes in the intended GitHub repository')
    require(shutil.which('ffprobe'), 'Install ffmpeg explicitly for ffprobe before assembly')
    source = os.environ['GITHUB_SHA']
    require(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == source,
            'Assembler checkout differs from the genuine GitHub source')
    for name in (args.request, args.selection):
        path = Path(name).resolve()
        require(path.is_relative_to(ROOT), 'Concrete inputs must be committed checkout files')
        require(path.read_bytes() == subprocess.check_output(['git', 'show', source+':'+path.relative_to(ROOT).as_posix()],
                                                             cwd=ROOT), 'Uncommitted request/selection')
    request = json.loads(Path(args.request).read_text()); selection = json.loads(Path(args.selection).read_text())
    require(sha(args.selection) == request['selection_sha256'], 'Selected producer document changed')
    validate_inputs(request, selection)
    if request.get('scoped_repair') is not None:
        repair = request['scoped_repair']
        baseline_path = pinned_file(ROOT, repair['baseline_manifest_file'], repair['baseline_manifest_sha256'])
        require(baseline_path.read_bytes() == subprocess.check_output(
            ['git', 'show', source+':'+baseline_path.relative_to(ROOT).as_posix()], cwd=ROOT),
            'Uncommitted baseline manifest')
    work, output = Path(args.work).resolve(), Path(args.output).resolve()
    work.mkdir(parents=True, exist_ok=False); output.mkdir(parents=True, exist_ok=False)
    def hydrate(pin):
        row = api('/actions/artifacts/'+str(pin['artifact_id']))
        job = api('/actions/jobs/'+str(pin['job_run_id']))
        require(row['name'] == pin['artifact_name'] and row['workflow_run']['id'] == pin['run_id']
                and row['workflow_run']['head_sha'] == pin['source_commit']
                and pin['artifact_name'] == f"uphill-actor-{pin['run_id']}-{pin['job_id']}-{pin['run_attempt']}"
                and job['run_id'] == pin['run_id'] and job['run_attempt'] == pin['run_attempt']
                and job['name'] == f"native ({pin['job_id']})" and job['head_sha'] == pin['source_commit']
                and job['conclusion'] == 'success', 'Selected actual GitHub producer differs')
        folder = work / str(pin['artifact_id'])
        extract_artifact(row, folder, pin['zip_sha256'])
        return pin['artifact_id'], folder
    with ThreadPoolExecutor(max_workers=4) as pool:
        folders = dict(pool.map(hydrate, selection['producers']))
    records, frames = collect_selected(request, selection, folders)
    audio_meta = api('/actions/artifacts/'+str(AUDIO['artifact_id']))
    require(audio_meta['workflow_run']['id'] == AUDIO['run_id'], 'A01 audio producer differs')
    audio_evidence = extract_artifact(audio_meta, work/'audio', AUDIO['zip_sha256'])
    mixes = list((work/'audio').rglob('mix.wav'))
    require(len(mixes) == 1 and sha(mixes[0]) == AUDIO['mix_sha256'], 'A01 mix differs')
    video = output/'UPHILL_ACTOR_FILM_REVIEW.mp4'
    probe = encode_candidate(records, mixes[0], video)
    manifest = dict(schema='uphill.actor-film-candidate/v1', status='PENDING_ACTUAL_FILM_REVIEW', actor_free=False,
        assembly_source_commit=source, assembly_run_id=os.environ['GITHUB_RUN_ID'],
        assembly_run_attempt=os.environ['GITHUB_RUN_ATTEMPT'], request_id=request['id'],
        request_sha256=sha(args.request), selection_sha256=sha(args.selection),
        frame_count=COUNT, fps=FPS, resolution=list(SIZE), duration_seconds=COUNT/FPS,
        environment_master_sha256=request['environment_master_sha256'], dream_master_sha256=request['dream_master_sha256'],
        video_file=video.name, video_sha256=sha(video), actor_producers=selection['producers'], frames=frames,
        audio=dict(AUDIO, artifact=audio_evidence), audio_auditioned=False, audio_not_auditioned=True,
        source_reference_pixels_used=False, png_finishing_performed_by_assembler=False,
        visual_status='NOT_REVIEWED', assembler_sha256=sha(__file__))
    if request.get('scoped_repair') is not None:
        baseline_copy = output/'BASELINE_ACTOR_FILM_CANDIDATE.json'
        shutil.copyfile(baseline_path, baseline_copy)
        manifest['scoped_repair'] = dict(request['scoped_repair'], baseline_evidence_file=baseline_copy.name)
    for name, value in [('ACTOR_FILM_CANDIDATE.json', manifest), ('ENCODED_STREAMS.json', probe)]:
        (output/name).write_text(json.dumps(value, indent=2)+'\n')
    print(json.dumps({'video': str(video), 'sha256': sha(video), 'status': manifest['status']}))


if __name__ == '__main__':
    main()
