#!/usr/bin/env python3
"""Assemble only the pinned historical H run and its 16-frame recovery.

This diagnostic deliberately exposes both sources. It cannot assemble U,
static optical samples, actors, audio or a final deliverable. No Blender runs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from assemble_motion import FPS, REFERENCE_SHA256, command, inputs, sha, verify

MAIN_SHA = '32db8c57e7504fdb5ba210d3fb77ad794262f3d9'
RECOVERY_SHA = '119f2ab7067bbd1b232f15dc3ce7e9b6e4f92082'
MAIN_RUN = '49174104829'
RECOVERY_RUN = '49182728123'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--main-root', required=True, type=Path)
    parser.add_argument('--recovery-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    env_path = 'car_references/video01/environment.py'
    left = subprocess.check_output(['git', 'show', MAIN_SHA+':'+env_path], cwd=repo)
    right = subprocess.check_output(['git', 'show', RECOVERY_SHA+':'+env_path], cwd=repo)
    if left != right:
        raise ValueError('Historical recovery environment differs from the pinned baseline')
    images, records, segments = {}, {}, []
    for directory, start, end, source, run in (
        (args.main_root, 0, 63, MAIN_SHA, MAIN_RUN),
        (args.recovery_root, 64, 79, RECOVERY_SHA, RECOVERY_RUN),
        (args.main_root, 80, 622, MAIN_SHA, MAIN_RUN),
    ):
        plan, rows, jobs, pictures = inputs(directory/'plan/car_render_plan.json',
            sorted(directory.glob('receipts*/job_receipt.json')), directory/'frames', start, end)
        if (plan['git_sha'] != source or any(j['run_id'] != run or j['run_attempt'] != 1 for j in jobs)
                or (plan['request']['width'], plan['request']['height'], plan['request']['samples']) != (540, 960, 24)):
            raise ValueError('Historical segment identity/quality differs from its explicit contract')
        if set(images) & set(pictures):
            raise ValueError('Overlapping historical frame ownership')
        images.update(pictures)
        records.update(rows)
        segments.append({'frames_inclusive': [start, end], 'source_commit': source,
                         'run_id': run, 'run_attempt': 1, 'plan_id': plan['plan_id'], 'jobs': jobs})
    if set(images) != set(range(623)):
        raise ValueError('Historical diagnostic requires all 623 genuine native frames')
    if args.reference and sha(args.reference) != REFERENCE_SHA256:
        raise ValueError('Wrong private reference video')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoding = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-threads', '4',
                '-pix_fmt', 'yuv420p', '-r', str(FPS), '-frames:v', '623',
                '-map_metadata', '-1', '-map_chapters', '-1', '-movflags', '+faststart']
    with tempfile.TemporaryDirectory(prefix='historical_h_only_') as directory:
        sequence = Path(directory)
        for frame in range(623):
            (sequence/('frame_%06d.png' % frame)).symlink_to(images[frame])
        command(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0',
                 '-i', str(sequence/'frame_%06d.png'), '-map', '0:v:0', '-an', *encoding, str(args.output)])
    outputs = [verify(args.output, 623, 540, 960)]
    if args.reference:
        comparison = args.output.with_name(args.output.stem+'_COMPARISON.mp4')
        filters = ('[0:v:0]trim=start_frame=0:end_frame=623,setpts=N/(24*TB),'
                   'scale=540:960:flags=lanczos,setsar=1[ref];'
                   '[1:v:0]setpts=N/(24*TB),setsar=1[native];[ref][native]hstack=inputs=2[out]')
        command(['ffmpeg', '-v', 'error', '-y', '-i', str(args.reference), '-i', str(args.output),
                 '-filter_complex', filters, '-map', '[out]', '-an', *encoding, str(comparison)])
        outputs.append(verify(comparison, 623, 1080, 960))
    report = {'schema': 'HISTORICAL_H_PLUS_EXPLICIT_RECOVERY_DIAGNOSTIC_01',
              'status': 'HISTORICAL_ENVIRONMENT_ONLY_NOT_CURRENT_SOURCE_OR_FINAL',
              'mixed_source_declared': True, 'segments': segments,
              'absolute_frames_inclusive': [0, 622], 'frame_count': 623, 'fps': FPS,
              'audio': 'INTENTIONALLY_SILENT', 'actors_included': False,
              'same_environment_source_bytes_verified': True,
              'recovery_change': 'Physical phone unit-quaternion correction, independently audited in recovery QA',
              'reference_sha256': REFERENCE_SHA256 if args.reference else None,
              'input_png_sha256': {str(f): records[f]['sha256'] for f in range(623)},
              'outputs': outputs, 'visual_pass': False, 'motion_pass': False,
              'whole_current_video_qa_round_increment': 0}
    args.output.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'outputs': outputs}))


if __name__ == '__main__':
    main()
