#!/usr/bin/env python3
"""Make a truthful, contiguous motion-QA clip from one immutable GitHub plan.

This is FFmpeg assembly, never Blender execution. Stills with missing
intermediate frames cannot become a motion clip. The result is a technical
candidate, not an automatic visual/motion acceptance.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import tempfile

from assemble_video import command, png_info, probe, receipt_paths, sha, video_stream
from character_activation import verify_assembly_actor_mode, verify_assembly_frame_actor

FPS = 24
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'


def inputs(plan_path, receipt_inputs, frame_directory, start, end):
    plan = json.loads(plan_path.read_text())
    identity = dict(plan)
    wanted_id = identity.pop('plan_id')
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if digest != wanted_id:
        raise ValueError('Plan bytes do not match the immutable identity')
    activation = verify_assembly_actor_mode(plan)
    if not 0 <= start <= end < 623:
        raise ValueError('Video1 clip must lie within absolute reference frames0..622')
    needed = set(range(start, end+1))
    if needed.intersection(plan['request'].get('s24_foreground_wheel_bridge_diagnostic_frames', [])):
        raise ValueError('Foreground wheel bridge diagnostics cannot establish accepted production motion')
    if needed.intersection(plan['request'].get('s24_single_camera_diagnostic_frames', [])):
        raise ValueError('Single S24 camera diagnostics cannot establish accepted production motion')
    if needed.intersection(plan['request'].get('s24_front_bridge_diagnostic_frames', [])):
        raise ValueError('S24 front contact bridge diagnostics cannot establish accepted production motion')
    if needed.intersection(plan['request'].get('s07_uv_onset_diagnostic_frames', [])):
        raise ValueError('R18 UV onset paired canaries cannot establish accepted production motion')
    if needed.intersection(plan['request'].get('character_method_diagnostic_frames', [])):
        raise ValueError('Character method research stills cannot establish production motion')
    if needed.intersection(plan['request'].get('s23_pose_diagnostic_frames', [])):
        raise ValueError('Static S23 optics snapshots cannot be assembled as motion evidence')
    if needed.intersection(plan['request'].get('s23_joint_diagnostic_frames', [])):
        raise ValueError('R15 static joint snapshots have no accepted motion or FX history')
    if needed.intersection(plan['request'].get('s23_physical_clock_diagnostic_frames', [])):
        raise ValueError('Physical-clock static diagnostics cannot be certified as accepted motion')
    if needed.intersection(plan['request'].get('s24_front_shell_diagnostic_frames', [])):
        raise ValueError('R04 still diagnostics have unaccepted physics and cannot be assembled as motion evidence')
    if needed.intersection(plan['request'].get('s24_front_flight_diagnostic_frames', [])):
        raise ValueError('R18 flight diagnostics cannot enter accepted production motion assembly')
    if plan['request'].get('s24_metric_camera_diagnostic_frames'):
        raise ValueError('R17 metric camera research has an open context gate and cannot establish production motion')
    if not needed.issubset(plan['request']['frames']):
        raise ValueError('Plan lacks intermediate frames; sampled stills are not motion evidence')
    jobs = {row['id']: row for row in plan['jobs']}
    records = {}
    sources = []
    for path in receipt_paths(receipt_inputs):
        receipt = json.loads(path.read_text())
        if receipt.get('plan_id') != wanted_id or receipt.get('git_sha') != plan['git_sha']:
            raise ValueError('Mixed source or stale receipt: '+str(path))
        if receipt.get('request_id') != plan['request']['request_id']:
            raise ValueError('Receipt request mismatch')
        job = jobs.get(receipt.get('id'))
        if job is None or receipt.get('expected_frames') != job['frames']:
            raise ValueError('Receipt job does not belong to the immutable plan')
        if not needed.intersection(job['frames']):
            continue
        if not str(receipt.get('status', '')).startswith('TECHNICAL_PASS') or receipt.get('missing_frames'):
            raise ValueError('Selected job must have completed successfully')
        if [row['frame_zero_based'] for row in receipt['frames']] != job['frames']:
            raise ValueError('Selected job frame sequence is incomplete or reordered')
        for field in ('run_id', 'run_attempt'):
            if not re.fullmatch(r'[1-9][0-9]*', str(receipt.get(field, ''))):
                raise ValueError('Selected job lacks a GitHub '+field)
        sources.append({'job_id': receipt['id'], 'run_id': str(receipt['run_id']),
                        'run_attempt': int(receipt['run_attempt']), 'receipt_sha256': sha(path)})
        for row in receipt['frames']:
            frame = row['frame_zero_based']
            if frame not in needed:
                continue
            verify_assembly_frame_actor(row, activation, frame)
            if row.get('pose_diagnostic_only') or row.get('builder_metadata', {}).get('pose_diagnostic_only'):
                raise ValueError('Diagnostic-only native snapshots cannot enter motion assembly')
            if ('s24_front_flight_native_diagnostic' in row
                    or 's24_front_flight_native_diagnostic' in row.get('builder_metadata', {})):
                raise ValueError('R18 diagnostic flight metadata cannot enter production motion assembly')
            if 's24_metric_camera_r17' in row or 's24_metric_camera_r17' in row.get('builder_metadata', {}):
                raise ValueError('R17 metric camera research metadata cannot enter motion assembly')
            if frame in records:
                raise ValueError('Multiple competing receipts for frame '+str(frame))
            if row['file'] != f'frame_{frame:06d}.png':
                raise ValueError('Noncanonical PNG filename')
            if (row['width'], row['height'], row['samples']) != tuple(plan['request'][k] for k in ('width','height','samples')):
                raise ValueError('Mixed render profile in selected frames')
            if float(row['fps']) != FPS:
                raise ValueError('Selected frame was not rendered on24FPS reference timing')
            records[frame] = row
    if set(records) != needed:
        raise ValueError('Missing verified frame receipts: '+str(sorted(needed-set(records))))
    images = {}
    for frame in sorted(needed):
        matches = list(frame_directory.rglob(f'frame_{frame:06d}.png'))
        if len(matches) != 1:
            raise ValueError('Missing or ambiguous PNG for frame '+str(frame))
        image = matches[0].resolve()
        actual = png_info(image)
        if any(actual[k] != records[frame][k] for k in ('sha256','bytes','width','height')):
            raise ValueError('PNG differs from immutable GitHub receipt at frame '+str(frame))
        images[frame] = image
    return plan, records, sources, images


def verify(path, count, width, height):
    data = probe(path)
    stream = video_stream(data)
    if (stream['width'], stream['height'], int(stream['nb_read_frames'])) != (width,height,count):
        raise ValueError('Encoded motion clip dimensions/frame count differ')
    if Fraction(stream['r_frame_rate']) != FPS or Fraction(stream['avg_frame_rate']) != FPS:
        raise ValueError('Encoded motion clip is not24FPS')
    if abs(float(stream['duration'])-count/FPS) > 2e-6:
        raise ValueError('Encoded motion clip duration differs')
    times = json.loads(command(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
                               '-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]))['frames']
    if len(times) != count or any(abs(float(row['best_effort_timestamp_time'])-i/FPS)>2e-6 for i,row in enumerate(times)):
        raise ValueError('Encoded motion clip timestamps are not on the exact frame grid')
    command(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'])
    return {'file':path.name,'sha256':sha(path),'bytes':path.stat().st_size,
            'frames':count,'fps':FPS,'dimensions':[width,height],'duration_seconds':count/FPS}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--receipts', type=Path, nargs='+', required=True)
    parser.add_argument('--frames', type=Path, required=True)
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--end', type=int, required=True, help='inclusive absolute reference frame')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    plan, records, sources, images = inputs(args.plan,args.receipts,args.frames,args.start,args.end)
    width,height = (plan['request'][k] for k in ('width','height'))
    if width%2 or height%2:
        raise ValueError('MP4 requires even image dimensions')
    if args.reference and sha(args.reference) != REFERENCE_SHA256:
        raise ValueError('Reference file identity differs from Video1')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    count = args.end-args.start+1
    encoding = ['-c:v','libx264','-preset','medium','-crf','17','-threads','4',
                '-pix_fmt','yuv420p','-r',str(FPS),'-frames:v',str(count),
                '-map_metadata','-1','-map_chapters','-1','-movflags','+faststart']
    with tempfile.TemporaryDirectory(prefix='verified_motion_') as folder:
        sequence = Path(folder)
        for i,frame in enumerate(range(args.start,args.end+1)):
            (sequence/f'frame_{i:06d}.png').symlink_to(images[frame])
        command(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number','0',
                 '-i',str(sequence/'frame_%06d.png'),'-map','0:v:0','-an',*encoding,str(args.output)])
    outputs = [verify(args.output,count,width,height)]
    if args.reference:
        comparison = args.output.with_name(args.output.stem+'_COMPARISON.mp4')
        filters = (f'[0:v:0]trim=start_frame={args.start}:end_frame={args.end+1},setpts=N/({FPS}*TB),'
                   f'scale={width}:{height}:flags=lanczos,setsar=1[ref];'
                   f'[1:v:0]setpts=N/({FPS}*TB),setsar=1[render];[ref][render]hstack=inputs=2[out]')
        command(['ffmpeg','-v','error','-y','-i',str(args.reference),'-i',str(args.output),
                 '-filter_complex',filters,'-map','[out]','-an',*encoding,str(comparison)])
        outputs.append(verify(comparison,count,width*2,height))
    report = {'status':'TECHNICAL_CLIP_PASS_NOT_MOTION_OR_VISUAL_ACCEPTANCE',
              'git_sha':plan['git_sha'],'plan_id':plan['plan_id'],'request_id':plan['request']['request_id'],
              'absolute_reference_frames_inclusive':[args.start,args.end],
              'reference_start_seconds':args.start/FPS,'fps':FPS,'audio':'INTENTIONALLY_SILENT_MOTION_QA',
              'reference_sha256':REFERENCE_SHA256 if args.reference else None,
              'job_sources':sources,'input_png_sha256':{str(f):records[f]['sha256'] for f in sorted(records)},
              'outputs':outputs,'VISUAL_PASS':False,'MOTION_PASS':False}
    args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
