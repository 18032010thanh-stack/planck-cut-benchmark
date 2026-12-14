#!/usr/bin/env python3
"""Freeze a reviewed Uphill environment; never build, render, publish, or approve it."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import zipfile

COUNT, FPS, SIZE = 454, 24, [1080, 1920]
SCENE = 'UPHILL_ENVIRONMENT_CANDIDATE.blend'
TIMELINE = 'INTERACTION_TIMELINE.json'
CANDIDATE = 'ENVIRONMENT_CANDIDATE.json'
REVIEW_SCHEMA = 'uphill.environment-whole-film-review/v1'
# Exact current environment surface. Unknown code must not silently enter a master.
SOURCE_NAMES = set('''__init__.py assemble_run.py audio.py audio_cues.json
audio_request.json audio_requirements.txt audit_equivalence.py cabin.py city.py
correction_request.json decode_meshopt.mjs finish.py interaction_timeline.py native.py
native_equivalence.py native_equivalence_manifest.json plan.py prepare_assets.py
render.py request.json requirements.txt scene.py vehicles.py asset_manifest.json
REFERENCE_CONTRACT.json README.md E05_OBSERVED_CORRECTIONS.json E06_BODY_CORRECTION.json
E06_PRODUCTION_DECISION.json PICKUP_ASSET_DECISION.md
camera_repair_request.json camera_repair_equivalence_manifest.json'''.split())
FONT_NAMES = {'Lilita.ttf', 'Montserrat.ttf', 'lilitaone-license.txt', 'montserrat-license.txt'}
EXCLUDE = {'fonts/AstraSubHeavy.ttf'}  # Unused by Uphill; avoid unrelated font baggage.
ALLOWED = {SCENE, TIMELINE, CANDIDATE} | {'uphill/'+x for x in SOURCE_NAMES} | {
    'fonts/'+x for x in FONT_NAMES} | EXCLUDE
RECOVERY_FILES = {'RECOVERY_PROVENANCE.json', 'RECOVERY_SELECTION.json', 'RENDER_SOURCE_CONTRACT.json'}
ALLOWED |= RECOVERY_FILES | {f'worker_receipts/environment-{i:02d}{suffix}.json'
                            for i in range(1,21) for suffix in ('', '.attestation')}
CAMERA_FILES = set('''CAMERA_REPLACEMENT_PROVENANCE.json CAMERA_REPLACEMENT_PROOF.json
CAMERA_SCOPE_MEASUREMENTS.json MEASUREMENT_GENERATOR.py CAMERA_REPLACEMENT.patch
BASELINE_SELECTION.json CAMERA_REPLACEMENT_SELECTION.json BASELINE_SOURCE_CONTRACT.json
REPLACEMENT_SOURCE_CONTRACT.json BASELINE_NATIVE_AUDIT.json BASELINE_SCENE_SOURCE.py
BASELINE_EQUIVALENCE_SOURCE.py PARENT_REQUEST.json REPLACEMENT_REQUEST.json'''.split())
ALLOWED |= CAMERA_FILES
CAMERA_MODE = 'DECLARED_CAMERA_AND_LAUNCH_REPAIR'
REQUIRED_SOURCE = set('''__init__.py cabin.py city.py native.py scene.py vehicles.py finish.py
interaction_timeline.py prepare_assets.py decode_meshopt.mjs requirements.txt asset_manifest.json
request.json REFERENCE_CONTRACT.json audio_cues.json'''.split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n',
                          encoding='utf-8')


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def exact_frames(values, label):
    require(all(type(x) is int for x in values) and sorted(values) == list(range(1, COUNT+1)),
            label+' must contain each integer frame 1–454 exactly once')


def unpack(source, stage):
    seen = set()
    with zipfile.ZipFile(source) as archive:
        for item in archive.infolist():
            name, rel = item.filename, PurePosixPath(item.filename)
            receipt = re.fullmatch(r'replacement_receipts/[a-z0-9][a-z0-9_-]{0,70}(?:\.attestation)?\.json', name)
            require(not item.is_dir() and name == rel.as_posix() and (name in ALLOWED or receipt)
                    and not rel.is_absolute() and '..' not in rel.parts and '\\' not in name,
                    'Unexpected or unsafe source ZIP member: '+name)
            require(name.casefold() not in seen, 'Duplicate source ZIP member: '+name)
            require((item.external_attr >> 16) & 0o170000 != 0o120000, 'ZIP symlink: '+name)
            seen.add(name.casefold())
            target = stage/name
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst, length=1024*1024)
    required = {SCENE, TIMELINE, CANDIDATE} | {'fonts/'+x for x in FONT_NAMES} | {
        'uphill/'+x for x in REQUIRED_SOURCE}
    require({x.casefold() for x in required} <= seen,
            'Source ZIP is missing native evidence/source or required fonts/rights')


def probe_video(path):
    command = ['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', str(path)]
    data = json.loads(subprocess.check_output(command, text=True))
    video = [s for s in data['streams'] if s['codec_type'] == 'video']
    require(len(video) == 1, 'Review movie must have exactly one video stream')
    v = video[0]
    require(int(v['nb_read_frames']) == COUNT and v['r_frame_rate'] == '24/1'
            and v.get('avg_frame_rate') == '24/1' and [v['width'], v['height']] == SIZE,
            'Actual movie does not match 454 frames / 24 FPS / 1080×1920')
    return any(s['codec_type'] == 'audio' for s in data['streams'])


def verify_recovery(stage, c, a, request, timeline):
    """Preserve real worker identities; the top-level run is the recovery collector."""
    pin = c.get('recovery_provenance', {})
    require(pin == a.get('recovery_provenance') and pin.get('file') == 'RECOVERY_PROVENANCE.json'
            and pin.get('sha256') == sha(stage/pin['file']), 'Recovery provenance pairing differs')
    p, s, contract = (read_json(stage/n) for n in
                     ('RECOVERY_PROVENANCE.json','RECOVERY_SELECTION.json','RENDER_SOURCE_CONTRACT.json'))
    require(p.get('schema') == 'uphill.explicit-worker-provenance/v1'
            and p.get('mode') == c['provenance_mode'] == a.get('provenance_mode')
            and p['render_source_commit'] == c['source_commit'] == contract['render_source_commit']
            and p['request_sha256'] == sha(stage/'uphill/request.json') == contract['request_sha256']
            and p['selection_sha256'] == sha(stage/'RECOVERY_SELECTION.json')
            and p['source_contract_sha256'] == sha(stage/'RENDER_SOURCE_CONTRACT.json'),
            'Recovery source/selection/request contract differs')
    require(s.get('status') == 'READY' and s['render_source_commit'] == c['source_commit']
            and s['source_contract_sha256'] == p['source_contract_sha256']
            and s['request_id'] == c['request_id'] and s['request_sha256'] == p['request_sha256'],
            'Recovery selection is incomplete or names another source')
    require(contract['source_hashes'] == timeline['source_hashes']
            and all(sha(stage/n) == h for n,h in contract['bundle_files'].items()),
            'Recovered native source/font snapshot changed')
    rows, jobs = p['workers'], {j['id']:j for j in request['jobs']}
    require(rows == c['render_artifacts'] == a.get('render_artifacts') and len(rows) == len(jobs)
            and {r['job_id'] for r in rows} == set(jobs)
            and len({r['artifact_id'] for r in rows}) == len(rows), 'Recovery producer inventory differs')
    chosen = {r['job_id']:r for r in s['workers']}
    require(len(s['workers']) == len(jobs) and set(chosen) == set(jobs), 'Recovery job selection differs')
    archived = None
    for r in rows:
        require(all(r.get(k) == v for k,v in chosen[r['job_id']].items())
                and valid_hash(r['zip_sha256']) and r['render_source_commit'] == c['source_commit']
                and r['artifact_name'] == f"uphill-{r['run_id']}-{r['job_id']}-{r['run_attempt']}",
                'Recovery artifact identity differs')
        require(r['receipt_file'] == 'worker_receipts/'+r['job_id']+'.json'
                and sha(stage/r['receipt_file']) == r['receipt_sha256'], 'Original receipt changed')
        report = read_json(stage/r['receipt_file'])
        require(report['technical_status'] == 'COMPLETE' and report['actor_free'] is True
                and report['job'] == jobs[r['job_id']] and report['request_id'] == c['request_id']
                and report['source_hashes'] == timeline['source_hashes']
                and int(report['run_id']) == r['run_id'] and int(report['run_attempt']) == r['run_attempt']
                and report['source_commit'] == r['receipt_source_commit']
                and sorted(f['frame'] for f in report['frames']) == sorted(jobs[r['job_id']]['frames']),
                'Original recovered receipt identity/coverage differs')
        if r['workflow_commit'] != c['source_commit']:
            name = 'worker_receipts/'+r['job_id']+'.attestation.json'
            require(r.get('attestation_file') == name and sha(stage/name) == r['attestation_sha256'],
                    'Different workflow SHA needs its immutable render-source attestation')
            att = read_json(stage/name)
            require(att.get('schema') == 'uphill.render-source-attestation/v1'
                    and att['render_source_commit'] == c['source_commit']
                    and att['workflow_commit'] == r['workflow_commit'] == report['source_commit']
                    and att['run_id'] == r['run_id'] and att['run_attempt'] == r['run_attempt']
                    and att['job_id'] == r['job_id'] and att['receipt_sha256'] == r['receipt_sha256']
                    and att['source_hashes'] == timeline['source_hashes']
                    and att['request_sha256'] == p['request_sha256']
                    and att['source_contract_sha256'] == p['source_contract_sha256'],
                    'Render-source/workflow distinction is not supported by the attestation')
            if jobs[r['job_id']].get('archive_scene'):
                require(att['interaction_timeline_sha256'] == sha(stage/TIMELINE), 'Archive attestation differs')
        else:
            require(report['source_commit'] == c['source_commit'], 'Original producer source differs')
        if jobs[r['job_id']].get('archive_scene'):
            archived = report
            require(p['archive_job_id'] == r['job_id'], 'Archive owner differs')
    require(archived and timeline['source_commit'] == archived['source_commit']
            and archived['scene'] == timeline['scene'], 'Raw timeline is not paired with its real archive worker')
    collector = p['collector']
    require(collector['run_id'] == int(c['run_id']) and type(collector['run_attempt']) is int
            and collector['run_attempt'] > 0, 'Recovery collector identity differs')
    return collector['run_attempt'], dict(run_identity_role='recovery_collector',
        collector_workflow_commit=collector['workflow_commit'], producer_provenance_sha256=pin['sha256'])


def validate_inputs(args, stage):
    c, a = read_json(args.candidate), read_json(args.assembled)
    require(c.get('schema') == 'uphill.environment-master-candidate/v1'
            and c.get('status') == 'PENDING_ACTUAL_FILM_REVIEW', 'Unexpected candidate schema/status')
    require(c.get('actor_free') is True and c.get('reference_pixels_included') is False,
            'Candidate lacks actor-free/reference-exclusion provenance')
    require((c.get('frames'), c.get('fps'), c.get('resolution')) == (COUNT, FPS, SIZE),
            'Candidate picture contract mismatch')
    require(re.fullmatch('[0-9a-f]{40}', c.get('source_commit', '')) is not None,
            'Expected full source commit SHA')
    require(a.get('schema') == 'uphill.assembled/v1' and a.get('actor_free') is True
            and a.get('source_reference_pixels_used') is False, 'Unexpected assembled-film provenance')
    for k in ('source_commit', 'run_id', 'request_id'):
        require(str(c[k]) == str(a[k]), 'Candidate/assembled identity mismatch: '+k)
    require((a.get('frame_count'), a.get('fps'), a.get('resolution')) == (COUNT, FPS, SIZE)
            and abs(a['duration_seconds']-COUNT/FPS) < 1e-7, 'Assembly coverage contract mismatch')
    exact_frames([x['frame'] for x in a['frames']], 'Assembled frame inventory')
    require(all(valid_hash(x.get('sha256')) for x in a['frames']), 'Invalid assembled frame hash')
    video_sha = sha(args.video)
    require(video_sha == c.get('video_sha256') == a.get('video_sha256'), 'Review video SHA mismatch')
    require(c.get('audio_sha256') == a.get('audio_sha256'), 'Audio timing-reference identity mismatch')
    has_audio = probe_video(args.video)
    require(has_audio == bool(a.get('audio_supplied')), 'Movie/assembly audio-presence mismatch')
    source_zip_sha = sha(args.source_zip)
    unpack(args.source_zip, stage)
    require(source_zip_sha == sha(args.source_zip), 'Source ZIP changed during verification')
    require(sha(stage/CANDIDATE) == sha(args.candidate), 'Embedded candidate bytes differ')
    require(sha(stage/SCENE) == c.get('scene_sha256'), 'Native scene SHA mismatch')
    t, ie = read_json(stage/TIMELINE), c['interaction_timeline']
    require(ie.get('file') == TIMELINE and ie.get('sha256') == sha(stage/TIMELINE)
            and ie.get('frames') == COUNT and ie.get('actor_free') is True, 'Timeline receipt mismatch')
    require(t.get('schema') == 'uphill.interaction-timeline/v1' and t.get('actor_free') is True
            and t.get('frame_count') == COUNT
            and t.get('fps') == FPS and t['occlusion_basis']['resolution'] == SIZE,
            'Timeline identity/picture contract mismatch')
    require(t['scene'] == {'file': SCENE, 'sha256': c['scene_sha256']}, 'Scene/timeline pairing differs')
    exact_frames([x['frame'] for x in t['frames']], 'Interaction timeline')
    require(len(t['anchors']) == ie['anchors'] and len(t['dynamic_objects']) == ie['dynamic_objects'],
            'Timeline object/anchor inventory differs from receipt')
    hashes = t['source_hashes']
    actual_sources = {p.relative_to(stage).as_posix() for p in (stage/'uphill').iterdir()
                      if p.suffix in {'.py', '.json', '.mjs', '.txt'}}
    require(set(hashes) == actual_sources, 'Native source hash closure differs from bundled source')
    require(all(valid_hash(h) and sha(stage/p) == h for p, h in hashes.items()), 'Source file SHA mismatch')
    contract = read_json(stage/'uphill/REFERENCE_CONTRACT.json')
    require(t['reference_contract_sha256'] == sha(stage/'uphill/REFERENCE_CONTRACT.json')
            and t['source_reference_sha256'] == contract['source_sha256']
            and contract.get('reference_pixels_in_output') is False, 'Reference contract pairing differs')
    require(t['shots'] == contract['shots'] and len(t['shots']) == 24, 'Shot contract mismatch')
    shot_frames = [f for s in t['shots'] for f in range(s['start_frame'], s['end_frame']+1)]
    exact_frames(shot_frames, 'Shot ranges')
    names = {f: s['name'] for s in t['shots'] for f in range(s['start_frame'], s['end_frame']+1)}
    require(all(x['shot'] == names[x['frame']] and abs(x['time_seconds']-(x['frame']-1)/FPS) < 1e-7
                for x in t['frames']), 'Timeline shot/time membership differs')
    request = read_json(stage/('PARENT_REQUEST.json' if c.get('provenance_mode') == CAMERA_MODE else 'uphill/request.json'))
    require(request.get('authorized') is True and request.get('stage') == 'production'
            and request.get('id') == c['request_id'], 'Require the actual authorized production request')
    exact_frames([f for j in request['jobs'] for f in j['frames']], 'Production job partition')
    require(sum(j.get('archive_scene', False) is True for j in request['jobs']) == 1,
            'Production request must have one native scene owner')
    identity_extension = {}
    if c.get('provenance_mode') == CAMERA_MODE:
        from camera_replacement_contract import verify_packaged_replacement
        require(not any((stage/n).exists() for n in RECOVERY_FILES),'Undeclared same-source recovery evidence')
        attempt, identity_extension = verify_packaged_replacement(stage,c,a,t)
    elif c.get('provenance_mode') == 'SAME_RENDER_SOURCE_EXPLICIT_SELECTION':
        require(not any((stage/n).exists() for n in CAMERA_FILES),'Undeclared camera replacement evidence')
        attempt, identity_extension = verify_recovery(stage,c,a,request,t)
    else:
        require(not c.get('provenance_mode') and not any((stage/n).exists() for n in RECOVERY_FILES)
                and not any((stage/n).exists() for n in CAMERA_FILES)
                and t['source_commit'] == c['source_commit'], 'Unsupported or undeclared producer provenance')
        artifacts = c['render_artifacts']
        attempts = {x['artifact_name'].rsplit('-', 1)[-1] for x in artifacts}
        require(len(attempts) == 1 and next(iter(attempts)).isdigit(), 'Worker run attempt is ambiguous')
        attempt = int(next(iter(attempts)))
        require(attempt > 0, 'Invalid run attempt')
        expected = {f"uphill-{c['run_id']}-{j['id']}-{attempt}" for j in request['jobs']}
        require(len(artifacts) == len(expected) and {x['artifact_name'] for x in artifacts} == expected
                and len({x['artifact_id'] for x in artifacts}) == len(artifacts)
                and all(valid_hash(x['zip_sha256']) for x in artifacts), 'Worker artifact identity differs')
    rights = read_json(stage/'uphill/asset_manifest.json')
    require(rights.get('assets') and rights.get('authored_geometry'), 'Missing native asset rights record')
    for asset in rights['assets']:
        require(asset.get('license') == 'CC-BY-4.0' and all(asset.get(k) for k in
                ('title', 'author', 'source_url', 'license_url', 'rights_basis', 'changes')),
                'Asset attribution/rights record is incomplete or outside this package scope')
    identity = dict(source_commit=c['source_commit'], run_id=int(c['run_id']), run_attempt=attempt,
                    request_id=c['request_id'], candidate_sha256=sha(args.candidate),
                    source_zip_sha256=source_zip_sha, source_files_sha256=canonical_sha(hashes),
                    assembled_sha256=sha(args.assembled), video_sha256=video_sha,
                    scene_sha256=c['scene_sha256'], interaction_timeline_sha256=ie['sha256'])
    identity.update(identity_extension)
    return identity, c, has_audio


def pending_review(identity):
    return dict(schema=REVIEW_SCHEMA, status='PENDING_ACTUAL_FILM_REVIEW', **identity,
                review_type='ACTUAL_WHOLE_FILM', whole_film_viewed=False, reviewed_frame_range=[],
                actor_free_confirmed=False, reviewer='', reviewed_at_utc='', notes='',
                blocking_defects=[], audio_auditioned=False)


def validate_review(review, identity):
    require(review.get('schema') == REVIEW_SCHEMA and review.get('status') == 'PASS',
            'Freeze requires a completed PASS review; pending/failed is not approval')
    require(all(review.get(k) == v for k, v in identity.items()), 'Review pins a different source/run/video')
    require(review.get('review_type') == 'ACTUAL_WHOLE_FILM' and review.get('whole_film_viewed') is True
            and review.get('reviewed_frame_range') == [1, COUNT]
            and review.get('actor_free_confirmed') is True and review.get('blocking_defects') == [],
            'Require one actual whole-film review with no blocking defects')
    require(all(isinstance(review.get(k), str) and review[k].strip() for k in
                ('reviewer', 'reviewed_at_utc', 'notes')), 'Review needs reviewer, actual time and notes')
    stamp = datetime.fromisoformat(review['reviewed_at_utc'].replace('Z', '+00:00'))
    require(stamp.utcoffset() == timezone.utc.utcoffset(stamp), 'Review timestamp must specify UTC')
    # Audio audition is deliberately not a condition for an environment freeze.


def package(args, stage, identity, candidate, has_audio):
    review = read_json(args.review)
    validate_review(review, identity)
    evidence = stage/'evidence'
    evidence.mkdir()
    (stage/SCENE).rename(stage/'ENVIRONMENT_MASTER.blend')
    (stage/CANDIDATE).rename(evidence/CANDIDATE)
    shutil.copyfile(args.review, evidence/'WHOLE_FILM_REVIEW.json')
    shutil.copyfile(args.assembled, evidence/'ASSEMBLED_FILM.json')
    require(read_json(evidence/'WHOLE_FILM_REVIEW.json') == review, 'Review changed during packaging')
    require(sha(evidence/'ASSEMBLED_FILM.json') == identity['assembled_sha256'],
            'Assembled manifest changed during packaging')
    excluded = [x for x in sorted(EXCLUDE) if (stage/x).exists()]
    for name in excluded:
        (stage/name).unlink()
    (stage/'PACKAGE_README.txt').write_text(
        'Frozen actor-free Uphill environment. Scene bytes and interaction JSON are unchanged.\n'
        'ENVIRONMENT_MASTER.blend was named UPHILL_ENVIRONMENT_CANDIDATE.blend in the original receipt.\n'
        'The original pending evidence remains unchanged; MANIFEST.json records the later review.\n'
        'No movie, WAV, reference media, actor drawings or actor candidate code is included.\n'
        'Movie/preview packaging is separate. Any audio in the reviewed movie is a timing reference.\n'
        'Asset attribution: uphill/asset_manifest.json. Font rights: fonts/*license.txt.\n'
        'Lilita/Montserrat are bundled. Subtitle finishing also needs the external fonts-noto-cjk\n'
        'package used by the render workflow; its font bytes were not in the candidate source ZIP.\n'
        'The packed scene is the native handoff. Source rebuild needs its recorded dependencies/assets.\n',
        encoding='utf-8')
    files = [{'path':p.relative_to(stage).as_posix(), 'sha256':sha(p), 'bytes':p.stat().st_size}
             for p in sorted(stage.rglob('*')) if p.is_file()]
    manifest = dict(schema='uphill.environment-master/v1', status='FROZEN_AFTER_ACTUAL_FILM_REVIEW',
        identity=identity, content_sha256=canonical_sha(files), files=files, actor_free=True,
        actor_free_basis='paired source/timeline/assembly declarations plus exact whole-film review',
        reference_pixels_included=False, frames=COUNT, fps=FPS, resolution=SIZE,
        scene_file='ENVIRONMENT_MASTER.blend', original_scene_member=SCENE,
        interaction_timeline=TIMELINE, review_file='evidence/WHOLE_FILM_REVIEW.json',
        review_sha256=sha(args.review), review_status='PASS', reviewer=review['reviewer'],
        reviewed_at_utc=review['reviewed_at_utc'], render_artifacts=candidate['render_artifacts'],
        audio=dict(review_movie_has_audio=has_audio, source_mix_sha256=candidate.get('audio_sha256'),
                   included_in_native_bundle=False, auditioned=False, status='audio_not_auditioned',
                   role='optional timing reference; no audio approval required for this freeze'),
        excluded_source_members=excluded, packaging_tool_sha256=sha(__file__),
        verification_limits=['No new Blender semantic audit or render was performed.',
            'Worker PNGs were not rehashed here; their 454-entry assembly inventory and artifact ZIP digests are retained.',
            'CJK finishing font is an external dependency, not a bundled native-scene asset.'])
    write_json(stage/'MANIFEST.json', manifest)
    checks = files+[{'path':'MANIFEST.json', 'sha256':sha(stage/'MANIFEST.json')}]
    (stage/'CHECKSUMS.sha256').write_text(''.join(x['sha256']+'  '+x['path']+'\n' for x in checks))
    output = Path(args.output).resolve()
    sidecar = output.with_name(output.name+'.sha256')
    require(not output.exists() and not sidecar.exists(), 'Refusing to overwrite an existing master/hash')
    archive = stage.parent/'master.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(stage.rglob('*')):
            if p.is_file():
                info = zipfile.ZipInfo(p.relative_to(stage).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o100444 << 16
                with p.open('rb') as src, z.open(info, 'w', force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, length=1024*1024)
    digest = sha(archive)
    os.link(archive, output)  # Atomic no-clobber publication on the same filesystem.
    try:
        with sidecar.open('x') as stream:
            stream.write(digest+'  '+output.name+'\n')
    except Exception:
        output.unlink()
        raise
    output.chmod(0o444)
    sidecar.chmod(0o444)
    return dict(status=manifest['status'], file=str(output), sha256=digest,
                content_sha256=manifest['content_sha256'], audio_status='audio_not_auditioned')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'source-zip', 'video'):
        parser.add_argument('--'+name, required=True)
    parser.add_argument('--assembled', help='Defaults to the review video path with .json suffix')
    parser.add_argument('--prepare-review', help='Write a hash-pinned PENDING template, never a PASS')
    parser.add_argument('--review', help='Concrete completed whole-film review JSON')
    parser.add_argument('--output', help='New ENVIRONMENT_MASTER.zip path; never overwritten')
    args = parser.parse_args()
    args.assembled = args.assembled or str(Path(args.video).with_suffix('.json'))
    require(bool(args.prepare_review) != bool(args.review), 'Choose --prepare-review OR --review')
    require(bool(args.prepare_review) or bool(args.output), '--output is required for freezing')
    target = Path(args.prepare_review or args.output).resolve()
    require(not target.exists(), 'Output already exists')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.environment-freeze-', dir=target.parent) as folder:
        stage = Path(folder)/'payload'
        stage.mkdir()
        identity, candidate, has_audio = validate_inputs(args, stage)
        if args.prepare_review:
            with target.open('x', encoding='utf-8') as stream:
                json.dump(pending_review(identity), stream, indent=2)
                stream.write('\n')
            print(json.dumps({'status':'PENDING_ACTUAL_FILM_REVIEW', 'review_template':str(target)}))
        else:
            print(json.dumps(package(args, stage, identity, candidate, has_audio)))


if __name__ == '__main__':
    main()
