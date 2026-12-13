#!/usr/bin/env python3
"""Validate exact chunk coverage, concat without re-encode, and mux provided audio."""
import argparse
from fractions import Fraction
import hashlib
import json
import subprocess
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def collect(plan, film, roots):
    chosen = {}
    runtime_identity = None
    for root in roots:
        for path in root.rglob('batch_receipt.json'):
            rec = json.loads(path.read_text())
            if rec.get('pixel_key') != plan['pixel_key'] or rec.get('video_key') != plan['video_key']:
                continue
            for task in rec.get('tasks', []):
                if task['film'] != film or task.get('status') != 'TECHNICAL_PASS' or 'video' not in task:
                    continue
                if runtime_identity is None:
                    runtime_identity = rec.get('runtime_identity')
                assert runtime_identity and runtime_identity == rec.get('runtime_identity'), 'Runtime/driver changed across chunks'
                frames = task['expected_frames']
                assert frames == list(range(frames[0], frames[-1] + 1)), 'Chunk frames not contiguous'
                assert [x['frame'] for x in task['frames']] == frames, 'Source image hashes incomplete'
                video = path.parent / film / task['video']['path']
                assert video.is_file() and sha(video) == task['video']['sha256'], f'Missing or changed chunk {video}'
                entry = {'start': frames[0], 'end': frames[-1], 'frames': frames, 'video': video,
                         'sha256': task['video']['sha256'], 'receipt': str(path),
                         'run_id': rec.get('run_id'), 'run_attempt': rec.get('run_attempt')}
                key = (frames[0], frames[-1])
                if key in chosen:
                    assert chosen[key]['sha256'] == entry['sha256'], 'Two different chunk encodes share one identity; choose explicitly'
                else:
                    chosen[key] = entry
    ordered = sorted(chosen.values(), key=lambda x: x['start'])
    flattened = [f for chunk in ordered for f in chunk['frames']]
    expected = list(range(plan['config']['films'][film]['total_frames']))
    if flattened != expected:
        missing = sorted(set(expected) - set(flattened))
        overlap = len(flattened) - len(set(flattened))
        raise ValueError(f'{film}: incomplete coverage, missing={missing[:40]}, count={len(missing)}, overlaps={overlap}')
    return ordered


def native_decode_delay(chunks):
    """Read the largest native H.264 reorder delay without decoding pixels."""
    delay = 0
    for chunk in chunks:
        stream = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=codec_name,has_b_frames,time_base',
            '-of', 'json', str(chunk['video'])]))['streams'][0]
        assert stream['codec_name'] == 'h264', 'Unexpected native video codec'
        assert (Fraction(1, 60) / Fraction(stream['time_base'])).denominator == 1
        delay = max(delay, int(stream['has_b_frames']))
    return delay


def decode_clock_filter(delay):
    # Short final/stage chunks can have fewer B frames. Preserve presentation
    # timestamps and payloads while giving all packets one uniform decode clock.
    return f'setts=pts=PTS:dts=N/(60*TB)-{delay}/(60*TB):duration=1/(60*TB)'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--film', choices=['strawberry', 'watermelon'], required=True)
    p.add_argument('--cache', type=Path, action='append', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--audio-source', type=Path)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    assert plan['config']['stage'] == 'production' and not plan.get('diagnostic_only'), 'Final assembly requires a production plan'
    assert plan['config']['quality']['resolution_percentage'] == 100, 'Diagnostic images cannot become final output'
    chunks = collect(plan, a.film, a.cache)
    decode_delay = native_decode_delay(chunks)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    concat = a.out.with_suffix('.concat.txt')
    def quote(path):
        return "'" + str(path.resolve()).replace("'", "'\\''") + "'"
    # The concat demuxer schedules files in integer microseconds. Repeating a
    # rounded chunk duration accumulates drift, even when each MP4 has exact
    # 60fps timestamps. Round absolute frame endpoints, then take differences.
    fps = Fraction(str(plan['config']['fps']))
    entries = []
    for chunk in chunks:
        start_us = round(Fraction(chunk['start'] * 1000000) / fps)
        end_us = round(Fraction((chunk['end'] + 1) * 1000000) / fps)
        duration_us = end_us - start_us
        entries.append('file ' + quote(chunk['video']) + '\n')
        entries.append(f'duration {duration_us // 1000000}.{duration_us % 1000000:06d}\n')
    concat.write_text(''.join(entries))
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat)]
    if a.audio_source:
        cmd += ['-i', str(a.audio_source), '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'copy']
    else:
        cmd += ['-map', '0:v:0', '-an']
    cfg = plan['config']
    expected = cfg['films'][a.film]['total_frames']
    # The input chunks already have exact checked video coverage. Preserve the
    # entire supplied audio track, including its short original tail after video.
    cmd += ['-c:v', 'copy', '-bsf:v', decode_clock_filter(decode_delay),
            '-movflags', '+faststart', str(a.out)]
    subprocess.run(cmd, check=True, timeout=600)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames', '-show_streams',
                                               '-show_format', '-of', 'json', str(a.out)]))
    video = next(x for x in probe['streams'] if x['codec_type'] == 'video')
    assert int(video['nb_read_frames']) == expected, 'Final frame count mismatch'
    assert [video['width'], video['height']] == cfg['size']
    n, d = map(int, video['avg_frame_rate'].split('/'))
    assert n / d == cfg['fps']
    packets = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_packets',
        '-show_entries', 'packet=pts,dts,duration', '-of', 'json',
        str(a.out)]))['packets']
    base = Fraction(video['time_base'])
    assert len(packets) == expected
    assert sorted(Fraction(int(row['pts'])) * base for row in packets) == [
        Fraction(i, 60) for i in range(expected)], 'Final video PTS changed'
    assert all(Fraction(int(row['dts'])) * base == Fraction(i - decode_delay, 60)
               and Fraction(int(row['duration'])) * base == Fraction(1, 60)
               and int(row['dts']) <= int(row['pts'])
               for i, row in enumerate(packets)), 'Final decode clock invalid'
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(a.out), '-f', 'null', '-'], check=True, timeout=600)
    result = {'schema': 'planck-fruit-delivery/1', 'film': a.film, 'technical_status': 'PASS',
              'visual_status': 'NOT_REVIEWED', 'pixel_key': plan['pixel_key'], 'video_key': plan['video_key'],
              'frames': expected, 'fps': cfg['fps'], 'video_duration_seconds': expected / cfg['fps'],
              'chunks': [{k: str(v) if isinstance(v, Path) else v for k, v in x.items() if k != 'frames'} for x in chunks],
              'audio_source_sha256': sha(a.audio_source) if a.audio_source else None,
              'audio_policy': 'Copy the complete supplied track without truncating its original tail' if a.audio_source else 'No audio supplied',
              'all_pts_exact_i_over_60': True,
              'dts_normalization': {'method': 'packet timestamps only; preserve PTS',
                                    'decode_delay_frames': decode_delay,
                                    'all_dts_uniform_60fps': True},
              'file_sha256': sha(a.out), 'bytes': a.out.stat().st_size, 'probe': probe, 'mux_argv': cmd}
    a.out.with_suffix('.receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'film': a.film, 'frames': expected, 'technical_status': 'PASS',
                      'visual_status': 'NOT_REVIEWED', 'file': str(a.out)}))


if __name__ == '__main__':
    main()
