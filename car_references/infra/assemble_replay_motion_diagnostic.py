#!/usr/bin/env python3
"""Join exact-production-source replay chunks for motion diagnosis only.

Each input keeps its original GitHub source/plan/run identity. This does not
change the ordinary final-video or one-plan assembly gates. The replay must
have added only its transport workflow, and every production plan field and
source hash must equal the original. Different transport is not asserted to
be pixel-identical; the resulting joins still need actual visual review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from assemble_motion import FPS, REFERENCE_SHA256, inputs, verify
from assemble_video import command, sha


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_plan(path):
    value = json.loads(path.read_text())
    identity = dict(value)
    claimed = identity.pop('plan_id')
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(digest == claimed, 'Plan does not match its immutable identity')
    require(re.fullmatch(r'[0-9a-f]{40}', value['git_sha']), 'A full source commit is required')
    return value


def exact_production_plans(original, replay):
    require(original['git_sha'] != replay['git_sha'], 'Replay and original must retain distinct source identities')
    excluded = {'git_sha', 'plan_id'}
    left = {key: value for key, value in original.items() if key not in excluded}
    right = {key: value for key, value in replay.items() if key not in excluded}
    require(left == right, 'Replay differs in production source, request, assets, jobs or render profile')
    require(bool(left.get('source_hashes')), 'Production source closure is empty')
    return {'production_plan_fields_equal_except': sorted(excluded),
            'identical_source_hash_count': len(left['source_hashes']),
            'original_git_sha': original['git_sha'], 'replay_git_sha': replay['git_sha'],
            'original_plan_id': original['plan_id'], 'replay_plan_id': replay['plan_id']}


def verify_replay_transport(receipt_path, original, replay):
    job = json.loads(receipt_path.read_text())
    prefix = 'noble_replay_' + job['id']
    after_path = receipt_path.parent / (prefix + '_after.json')
    runtime_path = receipt_path.parent / (prefix + '_runtime.json')
    after = json.loads(after_path.read_text())
    runtime = json.loads(runtime_path.read_text())
    require(after['schema'] == 'CAR_NOBLE_REPLAY_TRANSPORT_V1'
            and after['phase'] == 'after'
            and after['status'] == 'NATIVE_REPLAY_TECHNICAL_PASS_NOT_VISUAL_OR_MOTION_PASS',
            'Completed native replay transport proof is required')
    require(after['all_original_tracked_paths_modes_and_blobs_identical'] is True
            and after['only_added_path'] == '.github/workflows/car-noble-replay.yml',
            'Replay did not prove the one-workflow-only source lineage')
    for value in (after, runtime):
        require(value['original_source_sha'] == original['git_sha']
                and value['replay_source_sha'] == replay['git_sha']
                and value['event_sha'] == replay['git_sha']
                and value['workflow_sha'] == replay['git_sha']
                and value['plan_id'] == replay['plan_id']
                and value['original_request_sha256'] == original['request_sha256']
                and str(value['run_id']) == str(job['run_id'])
                and str(value['run_attempt']) == str(job['run_attempt'])
                and value['job_id'] == job['id'], 'Replay transport/source/run identity mismatch')
    require(after['job_receipt_sha256'] == sha(receipt_path)
            and after['runtime_receipt_sha256'] == sha(runtime_path)
            and after['frame_records_sha256'] == sha(receipt_path.parent/'frame_records.json'),
            'Replay native/runtime/frame records differ from the transport proof')
    require(runtime['status'] == 'NOBLE_RUNTIME_RECORDED_NATIVE_RENDER_PENDING'
            and runtime['blender_version'].startswith('Blender 4.3.2\n')
            and '32f5fdce0a0a' in runtime['blender_version'], 'Unexpected replay runtime')
    return {'after_receipt_sha256': sha(after_path), 'runtime_receipt_sha256': sha(runtime_path),
            'blender_binary_sha256': runtime['blender_binary_sha256'],
            'original_tree_manifest_sha256': after['original_tracked_tree_manifest_sha256'],
            'container_image': runtime['container_image']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--selection', type=Path, required=True,
                        help='JSON: original_plan, replay_plan, ordered spans with origin/start/end/receipt/frames')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    selection = json.loads(args.selection.read_text())
    plan_paths = {origin: Path(selection[origin+'_plan']) for origin in ('original', 'replay')}
    plans = {origin: read_plan(path) for origin, path in plan_paths.items()}
    equivalence = exact_production_plans(plans['original'], plans['replay'])
    spans = selection['spans']
    require(isinstance(spans, list) and spans, 'Explicit ordered frame spans are required')
    require({row['origin'] for row in spans} == {'original', 'replay'},
            'Use the ordinary assembler when all frames have one origin')
    start, end = spans[0]['start'], spans[-1]['end']
    next_frame, records, images, sources = start, {}, {}, []
    for span in spans:
        require(span['origin'] in plans and span['start'] == next_frame and span['end'] >= span['start'],
                'Selected spans have a gap, overlap, wrong order or unknown source')
        receipt = Path(span['receipt'])
        _plan, rows, job_sources, files = inputs(plan_paths[span['origin']], [receipt],
                                               Path(span['frames']), span['start'], span['end'])
        require(len(job_sources) == 1, 'Each selected span must name one explicit successful job receipt')
        identity = {'origin': span['origin'], 'git_sha': _plan['git_sha'], 'plan_id': _plan['plan_id'],
                    'range_inclusive': [span['start'], span['end']], **job_sources[0]}
        if span['origin'] == 'replay':
            identity['transport'] = verify_replay_transport(receipt, plans['original'], plans['replay'])
        sources.append(identity)
        for frame, row in rows.items():
            records[frame] = {'png_sha256': row['sha256'], 'git_sha': _plan['git_sha'],
                              'plan_id': _plan['plan_id'], 'run_id': identity['run_id'],
                              'run_attempt': identity['run_attempt'], 'job_id': identity['job_id']}
        images.update(files)
        next_frame = span['end'] + 1
    require(set(images) == set(range(start, end+1)), 'Verified coverage is not contiguous')
    if args.reference:
        require(sha(args.reference) == REFERENCE_SHA256, 'Reference is not the locked Video1 original')
    width, height = (plans['original']['request'][key] for key in ('width', 'height'))
    require(width % 2 == height % 2 == 0, 'Even MP4 dimensions are required')
    count = end-start+1
    encoding = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-threads', '4',
                '-pix_fmt', 'yuv420p', '-r', str(FPS), '-frames:v', str(count),
                '-map_metadata', '-1', '-map_chapters', '-1', '-movflags', '+faststart']
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='verified_replay_motion_') as folder:
        sequence = Path(folder)
        for index, frame in enumerate(range(start, end+1)):
            (sequence/f'frame_{index:06d}.png').symlink_to(images[frame])
        command(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0',
                 '-i', str(sequence/'frame_%06d.png'), '-map', '0:v:0', '-an', *encoding, str(args.output)])
    outputs = [verify(args.output, count, width, height)]
    if args.reference:
        comparison = args.output.with_name(args.output.stem+'_COMPARISON.mp4')
        filters = (f'[0:v:0]trim=start_frame={start}:end_frame={end+1},setpts=N/({FPS}*TB),'
                   f'scale={width}:{height}:flags=lanczos,setsar=1[ref];'
                   f'[1:v:0]setpts=N/({FPS}*TB),setsar=1[native];[ref][native]hstack=inputs=2[out]')
        command(['ffmpeg', '-v', 'error', '-y', '-i', str(args.reference), '-i', str(args.output),
                 '-filter_complex', filters, '-map', '[out]', '-an', *encoding, str(comparison)])
        outputs.append(verify(comparison, count, width*2, height))
    report = {'status': 'EXACT_PRODUCTION_SOURCE_MIXED_TRANSPORT_DIAGNOSTIC_ONLY',
              'equivalence': equivalence, 'absolute_reference_frames_inclusive': [start, end],
              'fps': FPS, 'sources': sources, 'frames': records, 'outputs': outputs,
              'audio': 'INTENTIONALLY_SILENT_MOTION_QA',
              'reference_sha256': REFERENCE_SHA256 if args.reference else None,
              'receipt_sources_or_plan_ids_relabelled': False,
              'cross_transport_pixel_equivalence_claimed': False,
              'limitations': ['Runtime transport differs and all joins require actual image/motion review.',
                              'This helper cannot certify or assemble a final video.'],
              'VISUAL_PASS': False, 'MOTION_PASS': False}
    args.output.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'frames': count, 'report': str(args.output.with_suffix('.json'))}))


if __name__ == '__main__':
    main()
