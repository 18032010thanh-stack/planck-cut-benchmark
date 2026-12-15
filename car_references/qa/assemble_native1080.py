"""Join explicitly selected original V01 native1080 actor frames across runs.

The source-specific environment gate, immutable plan, actual native PNGs and
all runtime records are checked by the existing actor-review verifier. This
file only adds a native1080 delivery profile and arbitrary bounded shot clips.
It never imports source video, scales frames, interpolates motion or grants QA.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import zipfile
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'car_references/infra'))

from car_references.qa import assemble_actor_review as review
from car_references.infra import assemble_video as strict
from car_references.infra.assemble_github_v01 import GitHubArtifacts

SCHEMA = 'CAR_V01_NATIVE1080_FRAME_SELECTION_V1'
ADMISSION = 'EXACT_NATIVE1080_PRODUCER_SELECTION_FOR_REVIEW'
ASSEMBLY_SCHEMA = 'CAR_V01_NATIVE1080_ASSEMBLY_V1'
PROFILE = {'width': 1080, 'height': 1920, 'samples': 32}
FULL_KIND = 'FULL623_NATIVE1080_ACTOR_INTERMEDIATE'
SHOT_KIND = 'NATIVE1080_ACTOR_SHOT_REVIEW'
FULL_STATUS = 'NATIVE1080_FULL623_SILENT_INTERMEDIATE_NOT_FINAL'
SHOT_STATUS = 'NATIVE1080_SHOT_SILENT_REVIEW_NOT_FULL_FILM'
REFERENCE = review.REFERENCE
require, read, sha, canonical = review.require, review.read, review.sha, review.canonical


def selected_timeline(manifest, root=ROOT):
    bounds = manifest.get('original_frame_range')
    require(isinstance(bounds, list) and len(bounds) == 2
            and all(type(v) is int for v in bounds)
            and 0 <= bounds[0] <= bounds[1] < 623,
            'Native1080 selection needs an exact bounded original frame range')
    start, end = bounds
    require(type(manifest.get('selected_frame_count')) is int
            and manifest['selected_frame_count'] == end - start + 1,
            'Native1080 selected frame count differs from its original range')
    if manifest.get('kind') == FULL_KIND:
        require(bounds == [0, 622] and manifest['selected_frame_count'] == 623
                and not manifest.get('shot_id'),
                'Full V01 intermediate must contain exactly original frames0..622')
    else:
        require(manifest.get('kind') == SHOT_KIND, 'Unknown native1080 selection kind')
        spec = read(Path(root) / 'car_references/spec/VIDEO_01_SHOTS.json')
        require(spec.get('reference_sha256') == REFERENCE
                and spec.get('frame_count') == 623 and spec.get('fps') == 24,
                'Shot selection source specification changed')
        shots = [s for s in spec['shots'] if s.get('id') == manifest.get('shot_id')]
        require(len(shots) == 1, 'Native1080 shot identity is missing or ambiguous')
        shot = shots[0]
        require(shot['frame_start'] <= start <= end <= shot['frame_end_inclusive'],
                'A bounded shot preview cannot cross the declared source shot')
    return list(range(start, end + 1))


def validate_manifest(manifest, root=ROOT):
    require(manifest.get('schema') == SCHEMA and manifest.get('status') == ADMISSION
            and manifest.get('frame_count') == 623 and manifest.get('fps') == 24
            and manifest.get('profile') == PROFILE
            and manifest.get('reference_sha256') == REFERENCE
            and manifest.get('missing_frames') == []
            and manifest.get('final_video_pass') is False
            and manifest.get('full_video_qa_rounds') == 0,
            'Native1080 manifest has a wrong source/profile or unsupported final QA claim')
    expected = selected_timeline(manifest, root)
    require(all(type(row.get('frame')) is int for row in manifest.get('frame_sources', []))
            and all(all(type(f) is int for f in group.get('selected_frames', []))
                    for group in manifest.get('source_groups', [])),
            'Native1080 frame identities must be integers, never booleans')
    require(all(set(group.get('source_files', {})) == {'environment_gate', 'display_split'}
                for group in manifest.get('source_groups', [])),
            'Native1080 producer source copies must name exactly the gate and display module')
    return review.validate_producer_sources(manifest, expected, root)


def verify_timeline(path, expected_frames):
    require(isinstance(expected_frames, list) and expected_frames
            and all(type(v) is int for v in expected_frames)
            and expected_frames == list(range(expected_frames[0], expected_frames[-1] + 1))
            and 0 <= expected_frames[0] <= expected_frames[-1] < 623,
            'Encoded native1080 timeline must preserve a consecutive source range')
    count = len(expected_frames)
    metadata = strict.probe(path)
    stream = strict.video_stream(metadata)
    require((stream['width'], stream['height']) == (1080, 1920)
            and int(stream.get('nb_read_frames', -1)) == count
            and Fraction(stream['avg_frame_rate']) == Fraction(stream['r_frame_rate']) == 24
            and abs(float(stream['duration']) - count / 24) < 2e-6,
            'Encoded native1080 raster, frame count, duration or FPS differs')
    timestamps = json.loads(strict.command([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames',
        '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json', str(path)
    ]))['frames']
    require(len(timestamps) == count and all(
        abs(float(row['best_effort_timestamp_time']) - i / 24) < 2e-6
        for i, row in enumerate(timestamps)),
        'Encoded native1080 timestamps do not preserve the exact24fps source grid')
    strict.command(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path),
                    '-map', '0:v:0', '-f', 'null', '-'])
    return metadata


def assemble(integration_path, work, output, *, expected_integration_sha=None, prepared_artifacts=None):
    require(os.environ.get('GITHUB_ACTIONS') == 'true',
            'Native1080 artifact collection and encoding require genuine GitHub execution')
    integration_path = Path(integration_path).resolve()
    require(integration_path.is_relative_to(ROOT / 'car_references/qa'),
            'Native1080 integration must be a source-controlled QA selection')
    manifest = read(integration_path)
    integration_pin = expected_integration_sha or os.environ.get('CAR_NATIVE1080_INTEGRATION_SHA256')
    require(sha(integration_path) == integration_pin,
            'Workflow and native1080 selection bytes differ')
    require(manifest['repository'] == os.environ.get('GITHUB_REPOSITORY'),
            'Cross-repository producer substitution is forbidden')
    groups = validate_manifest(manifest)
    expected = selected_timeline(manifest)
    full = manifest['kind'] == FULL_KIND
    allowed_stages = ('final',) if full else ('actor_canary', 'actor_motion', 'final')
    work, output = Path(work).resolve(), Path(output).resolve()
    require(work != output and not work.is_relative_to(output)
            and not output.is_relative_to(work), 'Native1080 work/output must be separate')
    for directory in (work, output):
        require(not directory.exists() or not any(directory.iterdir()),
                'Native1080 assembly needs fresh owned work/output directories')
        directory.mkdir(parents=True, exist_ok=True)
    sequence = work / 'sequence'
    sequence.mkdir()
    prepared_artifacts = {} if prepared_artifacts is None else prepared_artifacts
    selected = {row['frame']: row for row in manifest['frame_sources']}
    frames, artifacts, jobs, producers = [], [], [], []
    bundle_files = {'integration.json': integration_path}
    selection_request = manifest.get('selection_request')
    if selection_request is not None:
        request_file = (ROOT / selection_request['file']).resolve()
        require(request_file.is_relative_to(ROOT / 'car_references/qa')
                and sha(request_file) == selection_request['sha256'],
                'The source-controlled selection request changed after preparation')
        bundle_files['selection_request.json'] = request_file
    for name, group in groups.items():
        api = GitHubArtifacts(manifest['repository'], group['run_id'], group['run_attempt'],
                              os.environ.get('CAR_ASSEMBLY_TOKEN'))
        available = {a['id']: a for a in api.list()}
        local = {}
        for pin in group['artifacts']:
            actual = available.get(pin['id'])
            require(actual is not None and not actual.get('expired')
                    and actual.get('workflow_run', {}).get('head_sha') == group['git_sha']
                    and all(actual.get(k) == pin[k] for k in
                            ('id', 'name', 'digest', 'size_in_bytes')),
                    'Selected native1080 GitHub artifact differs from its immutable pin')
            cached = prepared_artifacts.get(pin['id'])
            if cached is not None:
                destination = Path(cached['directory']).resolve()
                require(cached['pin'] == pin and destination.is_dir()
                        and destination.is_relative_to(work.parent / 'prepare'),
                        'Prepared artifact cache is outside this owned assembly operation or has different pins')
                artifacts.append({'source_group': name, **pin, 'expires_at': actual['expires_at'],
                                  'reused_verified_preparation_download': True})
            else:
                destination = work / name / pin['name']
                artifacts.append({'source_group': name, **api.download(actual, destination)})
            local[pin['name']] = destination
        plan_dir = next(v for k, v in local.items() if k.startswith('car-direct-plan-'))
        plan_path = plan_dir / 'car_render_plan.json'
        plan, activation, scope = review.verify_original_plan(
            plan_path, group, ROOT, profile=PROFILE, allowed_stages=allowed_stages)
        producers.append({'source_group': name, 'git_sha': plan['git_sha'],
                          'plan_id': plan['plan_id'], 'stage': plan['request']['stage'],
                          'source_catalog_sha256': canonical(plan['source_hashes']),
                          'original_activation': activation, 'original_display_scope': scope,
                          'current_source_equivalence_or_visual_acceptance_inferred': False})
        bundle_files[name + '/car_render_plan.json'] = plan_path
        for key, relative in group['source_files'].items():
            original = review.source_file(ROOT, relative)
            bundle_files[name + '/source_' + key + original.suffix] = original
        job_map = {j['id']: j for j in plan['jobs']}
        for job_id in sorted({selected[f]['job_id'] for f in group['selected_frames']}):
            require(job_id in job_map, 'Selected native1080 job is absent from its original plan')
            chosen = [f for f in group['selected_frames'] if selected[f]['job_id'] == job_id]
            suffix = str(group['run_id']) + '-' + str(group['run_attempt']) + '-' + job_id
            receipts_dir, frames_dir = local['car-receipts-' + suffix], local['car-frames-' + suffix]
            proof = review.verify_selected_job(
                plan, group, job_map[job_id], chosen, receipts_dir, frames_dir,
                scope, activation, plan_path, profile=PROFILE)
            jobs.append({'source_group': name, **{k: v for k, v in proof.items() if k != 'frames'}})
            for row in proof['frames']:
                original = selected[row['frame']]
                require(row['sha256'] == original['sha256'] and row['bytes'] == original['bytes'],
                        'Actual native1080 PNG differs from the selected timeline mapping')
                source, destination = frames_dir / row['file'], sequence / row['file']
                require(not destination.exists(), 'A native1080 frame cannot be installed twice')
                try:
                    os.link(source, destination)
                except OSError:
                    shutil.copy2(source, destination)
                frames.append(row)
            # Preserve every JSON receipt, including nested resources, split
            # states and finishing evidence. Native pass pixels were checked
            # above and remain pinned in the original GitHub receipt archive.
            for path in sorted(receipts_dir.rglob('*.json')):
                require(path.resolve().is_relative_to(receipts_dir.resolve()),
                        'A receipt escaped its original artifact directory')
                member = name + '/' + job_id + '/' + path.relative_to(receipts_dir).as_posix()
                require(member not in bundle_files, 'Duplicate original receipt bundle member')
                bundle_files[member] = path
    frames.sort(key=lambda r: r['frame'])
    require([r['frame'] for r in frames] == expected,
            'Exactly one verified native1080 image is required for each selected source frame')
    tag = 'FULL623' if full else f"{manifest['shot_id']}_F{expected[0]:06d}_F{expected[-1]:06d}"
    video = output / ('VIDEO_01_' + tag + '_NATIVE1080_SILENT.mp4')
    strict.command(['ffmpeg', '-v', 'error', '-y', '-framerate', '24',
                    '-start_number', str(expected[0]), '-i', str(sequence / 'frame_%06d.png'),
                    '-frames:v', str(len(expected)), '-an', '-c:v', 'libx264', '-crf', '12',
                    '-preset', 'medium', '-pix_fmt', 'yuv420p', '-vf', 'setsar=1',
                    '-movflags', '+faststart', str(video)])
    timeline = verify_timeline(video, expected)
    require(strict.audio_stream(timeline) is None, 'Unexpected private audio in GitHub assembly')
    frame_manifest = output / 'NATIVE1080_FRAME_PROVENANCE.json'
    frame_manifest.write_text(json.dumps(frames, indent=2) + '\n')
    bundle_files['NATIVE1080_FRAME_PROVENANCE.json'] = frame_manifest
    receipt_index = {name: {'sha256': sha(path), 'bytes': path.stat().st_size}
                     for name, path in sorted(bundle_files.items())}
    bundle = output / 'ORIGINAL_NATIVE1080_PRODUCER_RECEIPTS.zip'
    with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, path in sorted(bundle_files.items()):
            archive.write(path, name)
        archive.writestr('RECEIPT_FILE_INDEX.json', json.dumps(receipt_index, indent=2) + '\n')
    result = {
        'schema': ASSEMBLY_SCHEMA, 'status': FULL_STATUS if full else SHOT_STATUS,
        'kind': manifest['kind'], 'profile': PROFILE, 'fps': 24,
        'selected_frame_count': len(expected), 'original_frame_range': [expected[0], expected[-1]],
        'complete623_actor_sequence': full,
        'all_selected_frames_produced_at_final_stage': all(p['stage'] == 'final' for p in producers),
        'integration_sha256': sha(integration_path), 'assembler_sha256': sha(__file__),
        'selection_request': selection_request,
        'shared_actor_verifier_sha256': sha(review.__file__), 'strict_media_verifier_sha256': sha(strict.__file__),
        'assembly_git_sha': os.environ.get('GITHUB_SHA'),
        'assembly_run_id': os.environ.get('GITHUB_RUN_ID'),
        'assembly_run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
        'repository': manifest['repository'], 'source_artifacts': artifacts,
        'original_producer_sources': producers, 'original_jobs': jobs,
        'some_original_jobs_remain_failed': any(j['original_job_remains_failed'] for j in jobs),
        'all_selected_frames_are_verified_native_production': True,
        'decoded_preview_frames_used': False, 'interpolation_performed': False,
        'upscale_performed': False, 'native_frame_set_sha256': canonical(frames),
        'timeline': timeline, 'video': strict.output_summary(video, timeline),
        'video_file': video.name, 'video_sha256': sha(video), 'reference_sha256': REFERENCE,
        'frame_manifest_sha256': sha(frame_manifest),
        'immutable_receipts': {'file': bundle.name, 'sha256': sha(bundle), 'bytes': bundle.stat().st_size,
                               'index_sha256': canonical(receipt_index)},
        'native_pass_pixels_verified_at_assembly': True,
        'native_pass_pixels_retained_in': 'ORIGINAL_PINNED_GITHUB_ARTIFACTS',
        'audio_present': False, 'private_original_audio_copy_still_required': full,
        'private_reference_media_input': False, 'listening_QA_claimed': False,
        'visual_pass': False, 'motion_contact_pass': False,
        'full_video_qa_rounds': 0, 'final_video_pass': False,
        'completed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    (output / 'ASSEMBLY_RECEIPT.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--integration', type=Path, required=True)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    if args.check_only:
        manifest = read(args.integration)
        groups = validate_manifest(manifest)
        print(json.dumps({'status': 'SELECTION_STRUCTURE_CHECKED_NATIVE_AND_QA_PENDING',
                          'source_groups': len(groups), 'selected_frames': len(selected_timeline(manifest)),
                          'integration_sha256': sha(args.integration)}))
        return
    require(args.work is not None and args.output is not None, 'Work/output directories are required')
    result = assemble(args.integration, args.work, args.output)
    print(json.dumps({'status': result['status'], 'video': result['video'],
                      'immutable_receipts': result['immutable_receipts'], 'final_video_pass': False}))


if __name__ == '__main__':
    main()
