#!/usr/bin/env python3
"""Stream-copy one exact native motion window from verified GitHub chunks.

This is review media, never a final acceptance decision. Production code and
pixel identity remain untouched. No source imagery is generated locally.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def collect(plan, film, first, last, roots):
    chosen = {}
    runtime = None
    for root in roots:
        for path in root.rglob('batch_receipt.json'):
            receipt = json.loads(path.read_text())
            if receipt.get('pixel_key') != plan['pixel_key'] or receipt.get('video_key') != plan['video_key']:
                continue
            for task in receipt.get('tasks', []):
                if task.get('film') != film or task.get('status') != 'TECHNICAL_PASS' or 'video' not in task:
                    continue
                frames = task['expected_frames']
                if frames[-1] < first or frames[0] > last:
                    continue
                assert frames[0] >= first and frames[-1] <= last, 'Requested review must use whole native chunks'
                assert frames == list(range(frames[0], frames[-1] + 1)), 'Noncontiguous native chunk'
                assert [row['frame'] for row in task['frames']] == frames, 'Incomplete original image-hash receipt'
                assert all(len(row['sha256']) == 64 for row in task['frames']), 'Missing source image hash'
                identity = receipt.get('runtime_identity')
                assert identity, 'Missing runtime/driver identity'
                if runtime is None:
                    runtime = identity
                assert runtime == identity, 'Runtime/driver differs across review chunks'
                video = path.parent / film / task['video']['path']
                assert video.is_file() and sha(video) == task['video']['sha256'], 'Changed or missing native video'
                key = (frames[0], frames[-1])
                row = {'start': frames[0], 'end': frames[-1], 'frames': frames,
                       'video': str(video.resolve()), 'sha256': task['video']['sha256'],
                       'receipt': str(path.resolve()), 'commit': receipt.get('commit'),
                       'run_id': receipt.get('run_id'), 'run_attempt': receipt.get('run_attempt')}
                if key in chosen:
                    assert chosen[key]['sha256'] == row['sha256'], 'Conflicting duplicate encodes; select cache explicitly'
                else:
                    chosen[key] = row
    ordered = sorted(chosen.values(), key=lambda row: row['start'])
    assert [f for row in ordered for f in row['frames']] == list(range(first, last + 1)), 'Review coverage missing or overlapping'
    return ordered, runtime


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--film', choices=['strawberry', 'watermelon'], required=True)
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--end', type=int, required=True)
    parser.add_argument('--cache', type=Path, action='append', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    assert not plan.get('diagnostic_only') and plan['config']['size'] == [1080, 1920]
    assert plan['config']['fps'] == 60 and plan['config']['quality']['resolution_percentage'] == 100
    assert 0 <= args.start <= args.end < plan['config']['films'][args.film]['total_frames']
    chunks, runtime = collect(plan, args.film, args.start, args.end, args.cache)
    # Very short x264 chunks can use fewer B frames than their neighbours.
    # Their independent DTS offsets would leave a decode-clock gap at concat
    # boundaries even when every presentation timestamp is already exact.
    # Use the largest native reorder delay while preserving original PTS and
    # compressed payloads. This changes timestamps only, never encoded pixels.
    decode_delay = 0
    for row in chunks:
        info = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=codec_name,has_b_frames,time_base',
            '-of', 'json', row['video']]))['streams'][0]
        assert info['codec_name'] == 'h264', 'Unexpected native video codec'
        assert (Fraction(1, 60) / Fraction(info['time_base'])).denominator == 1
        decode_delay = max(decode_delay, int(info['has_b_frames']))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    concat = args.out.with_suffix('.concat.txt')
    entries = []
    for row in chunks:
        quoted = "'" + row['video'].replace("'", "'\\''") + "'"
        # Round absolute endpoints before differencing, so the concat demuxer's
        # integer-microsecond clock cannot accumulate a per-chunk rounding bias.
        start_us = round(Fraction((row['start'] - args.start) * 1000000, 60))
        end_us = round(Fraction((row['end'] + 1 - args.start) * 1000000, 60))
        duration_us = end_us - start_us
        entries += ['file ' + quoted + '\n',
                    f'duration {duration_us // 1000000}.{duration_us % 1000000:06d}\n']
    concat.write_text(''.join(entries))
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat',
               '-safe', '0', '-i', str(concat), '-map', '0:v:0', '-an', '-c:v',
               'copy', '-bsf:v',
               f'setts=pts=PTS:dts=N/(60*TB)-{decode_delay}/(60*TB):duration=1/(60*TB)',
               '-movflags', '+faststart', str(args.out)]
    subprocess.run(command, check=True, timeout=600)
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
        '-show_frames', '-show_streams', '-show_entries',
        'stream=width,height,avg_frame_rate,time_base,nb_read_frames:frame=best_effort_timestamp',
        '-of', 'json', str(args.out)]))
    video = probe['streams'][0]
    expected = args.end - args.start + 1
    assert [video['width'], video['height']] == [1080, 1920]
    assert Fraction(video['avg_frame_rate']) == 60 and int(video['nb_read_frames']) == expected
    frames = probe['frames']
    assert len(frames) == expected
    time_base = Fraction(video['time_base'])
    assert all(int(frame['best_effort_timestamp']) * time_base == Fraction(i, 60)
               for i, frame in enumerate(frames)), 'Nonexact60fps review timestamps'
    packets = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_packets',
        '-show_entries', 'packet=pts,dts,duration', '-of', 'json',
        str(args.out)]))['packets']
    assert len(packets) == expected
    assert all(int(packet['dts']) * time_base == Fraction(i - decode_delay, 60)
               and int(packet['duration']) * time_base == Fraction(1, 60)
               and int(packet['dts']) <= int(packet['pts'])
               for i, packet in enumerate(packets)), 'Invalid native decode clock'
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(args.out),
                    '-f', 'null', '-'], check=True, timeout=600)
    receipt = {'schema': 'planck-fruit-motion-review/1', 'technical_status': 'PASS',
               'visual_status': 'NOT_REVIEWED', 'final_acceptance': False,
               'film': args.film, 'source_start': args.start, 'source_end': args.end,
               'frames': expected, 'fps': 60, 'dimensions': [1080, 1920],
               'pixel_key': plan['pixel_key'], 'video_key': plan['video_key'],
               'source_key': plan['source_key'], 'runtime_identity': runtime,
               'chunks': chunks, 'assembly': 'streamcopy; no re-encode or local rendering',
               'all_pts_exact_i_over_60': True, 'strict_decode': 'PASS',
               'dts_normalization': {'method': 'packet timestamps only; preserve PTS',
                                     'decode_delay_frames': decode_delay,
                                     'all_dts_uniform_60fps': True},
               'path': str(args.out.resolve()), 'bytes': args.out.stat().st_size,
               'sha256': sha(args.out)}
    args.out.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: receipt[k] for k in ['technical_status', 'visual_status',
                     'film', 'source_start', 'source_end', 'frames', 'path', 'sha256']}))


if __name__ == '__main__':
    main()
