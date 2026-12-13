#!/usr/bin/env python3
"""Render a locked batch on GitHub, retain failure evidence, validate then encode."""
import argparse
import copy
import hashlib
import json
import math
import os
import re
import resource
import shutil
import signal
import struct
import subprocess
import sys
import time
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n')
    tmp.replace(path)


def png_size(path):
    with path.open('rb') as f:
        head = f.read(24)
    if len(head) != 24 or head[:8] != b'\x89PNG\r\n\x1a\n' or head[12:16] != b'IHDR':
        raise ValueError(f'Invalid PNG header: {path}')
    return list(struct.unpack('>II', head[16:24]))


def frame_files(directory):
    found = {}
    for path in directory.rglob('*.png'):
        m = re.search(r'(\d+)\.png$', path.name, re.I)
        if m:
            number = int(m.group(1))
            if number in found:
                raise RuntimeError(f'Duplicate frame number {number}: {path} and {found[number]}')
            found[number] = path
    return found


def encode(paths, task_dir, config, expected):
    staging = task_dir / 'encode-input'
    staging.mkdir()
    for n, frame in enumerate(expected):
        (staging / f'frame_{n:06d}.png').symlink_to(paths[frame].resolve())
    out = task_dir / f'{task_dir.name}_{expected[0]:06d}_{expected[-1]:06d}.mp4'
    enc = config['encode']
    assert enc['codec'] == 'libx264' and enc['pixel_format'] == 'yuv420p'
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(config['fps']),
           '-start_number', '0', '-i', str(staging / 'frame_%06d.png'), '-frames:v', str(len(expected)),
           '-an', '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
           '-c:v', enc['codec'], '-crf', str(enc['crf']), '-preset', enc['preset'], '-g', '120',
           '-keyint_min', '120', '-sc_threshold', '0', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-colorspace', 'bt709', '-color_range', 'tv', '-video_track_timescale', '15360',
           '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True, timeout=1200)
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
        'stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt,duration', '-of', 'json', str(out)]))
    video = info['streams'][0]
    assert int(video['nb_read_frames']) == len(expected), video
    assert [video['width'], video['height']] == config['size'], video
    a, b = map(int, video['avg_frame_rate'].split('/'))
    assert a / b == config['fps'], video
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(out), '-map', '0:v:0', '-f', 'null', '-'],
                   check=True, timeout=600)
    shutil.rmtree(staging)
    return {'path': str(out.name), 'sha256': sha(out), 'bytes': out.stat().st_size,
            'probe': info, 'decode': 'PASS', 'encode_argv': cmd}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', type=Path, default=Path('render-plan.json'))
    ap.add_argument('--batch', required=True)
    ap.add_argument('--out', type=Path, default=Path('batch-output'))
    subset = ap.add_mutually_exclusive_group()
    subset.add_argument('--only-first', action='store_true')
    subset.add_argument('--skip-first', action='store_true')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(a.plan.read_text())
    cfg = copy.deepcopy(plan['config'])
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Actual visuals may render on GitHub only'
    assert cfg['authorized'] is True
    batch = next(x for x in plan['batches'] if x['id'] == a.batch)
    cfg['quality'] = batch.get('quality', cfg['quality'])
    for name, expected in plan['identity']['dependencies'].items():
        assert sha(Path(name)) == expected, f'Changed dependency after freeze: {name}'
    receipt = {'schema': 'planck-fruit-batch/1', 'batch': batch,
               'pixel_key': batch.get('pixel_key', plan['pixel_key']),
               'video_key': batch.get('video_key', plan['video_key']),
               'profile_id': batch.get('profile_id', 'main'), 'quality': cfg['quality'],
               'manifest_sha256': plan['manifest_sha256'], 'commit': os.environ.get('GITHUB_SHA'),
               'run_id': os.environ.get('GITHUB_RUN_ID'), 'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
               'status': 'STARTED', 'visual_status': 'NOT_REVIEWED', 'tasks': []}
    receipt['runtime_evidence'] = {p.name: p.read_text() for p in Path('pipeline-evidence').glob('*.txt')}
    runtime_pixels = {k: v for k, v in receipt['runtime_evidence'].items()
                      if k in ('blender-version.txt', 'runtime-sha256.txt', 'mesa-version.txt')}
    receipt['runtime_identity'] = hashlib.sha256(json.dumps(runtime_pixels, sort_keys=True).encode()).hexdigest()
    receipt_path = a.out / 'batch_receipt.json'
    write(receipt_path, receipt)
    started = time.monotonic()
    all_good = True
    for task in batch['tasks']:
        film = task['film']
        expected = task.get('frames') or list(range(task['start'], task['end'] + 1))
        if a.only_first or a.skip_first:
            assert batch['kind'] == 'stills', 'First-frame publishing is for canary stills only'
            expected = expected[:1] if a.only_first else expected[1:]
        if not expected:
            receipt['skipped_reason'] = 'No remaining frames after immediate first-frame upload'
            continue
        task_dir = a.out / film
        frames_dir = task_dir / 'frames'
        frames_dir.mkdir(parents=True, exist_ok=True)
        log_path = task_dir / 'blender.log'
        record = {'film': film, 'expected_frames': expected, 'status': 'STARTED', 'frames': []}
        receipt['tasks'].append(record)
        cpu_threads = str(os.cpu_count() or 4)
        args = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24', 'blender', '-b', '-noaudio',
                '--threads', cpu_threads, '--python-exit-code', '2', '--python', 'production/render.py', '--',
                '--film', film, '--output', str(frames_dir),
                '--engine', 'eevee' if cfg['quality']['engine'] == 'BLENDER_EEVEE_NEXT' else 'cycles',
                '--samples', str(cfg['quality']['samples']),
                '--resolution-percentage', str(cfg['quality']['resolution_percentage'])]
        if 'frames' in task:
            args.extend(['--frames', ','.join(map(str, expected))])
        else:
            args.extend(['--start', str(task['start']), '--end', str(task['end'])])
        record['render_argv'] = args
        env = dict(os.environ, LIBGL_ALWAYS_SOFTWARE='1', GALLIUM_DRIVER='llvmpipe',
                   LP_NUM_THREADS=cpu_threads, OMP_NUM_THREADS=cpu_threads, PYTHONUNBUFFERED='1',
                   PLANCK_PIPELINE=str(Path('production/pipeline.json').resolve()))
        samples = []
        task_start = time.monotonic()
        cpu_before = resource.getrusage(resource.RUSAGE_CHILDREN)
        previous_save = task_start
        process = None
        try:
            with log_path.open('w') as logfile:
                process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                           text=True, bufsize=1, env=env, start_new_session=True)
                def timeout_handler(signum, frame):
                    raise TimeoutError(f"Batch exceeded {cfg['limits']['chunk_timeout_seconds']} seconds")
                old_handler = signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(cfg['limits']['chunk_timeout_seconds'])
                try:
                    for line in process.stdout:
                        logfile.write(line)
                        if 'Saved:' in line:
                            now = time.monotonic()
                            samples.append(now - previous_save)
                            previous_save = now
                            print(line.rstrip(), flush=True)
                        elif any(x in line for x in ['Error', 'Traceback', 'PLANCK', 'Blender ', 'RENDER_']):
                            print(line.rstrip(), flush=True)
                    returncode = process.wait()
                finally:
                    signal.alarm(0)
                    signal.signal(signal.SIGALRM, old_handler)
                record['returncode'] = returncode
            paths = frame_files(frames_dir)
            record['missing_frames'] = sorted(set(expected) - set(paths))
            record['extra_frames'] = sorted(set(paths) - set(expected))
            for number in sorted(paths):
                path = paths[number]
                dimensions = png_size(path)
                assert dimensions == cfg['size'], (number, dimensions)
                record['frames'].append({'frame': number, 'sha256': sha(path), 'bytes': path.stat().st_size})
            assert returncode == 0, f'Blender returned {returncode}'
            assert not record['missing_frames'] and not record['extra_frames'], 'Incomplete or unexpected coverage'
            if batch['kind'] == 'range':
                record['video'] = encode(paths, task_dir, cfg, expected)
                # Retain the first, middle, last, and any explicitly selected risk frames as PNG evidence.
                keep = {expected[0], expected[len(expected) // 2], expected[-1]}
                keep.update(set(cfg['films'][film]['risk_frames']).intersection(expected))
                preview = task_dir / 'preview'
                preview.mkdir()
                for number in sorted(keep):
                    shutil.copy2(paths[number], preview / f'frame_{number:06d}.png')
                record['retained_png_frames'] = sorted(keep)
                # Only after exact frame count, geometry size and full encoded decode all passed.
                shutil.rmtree(frames_dir)
            record['status'] = 'TECHNICAL_PASS'
        except Exception as exc:
            if process is not None and process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
            record['status'] = 'FAILED'
            record['error'] = str(exc)
            all_good = False
            print(f'::error::{film}: {exc}', flush=True)
        finally:
            record['wall_seconds'] = round(time.monotonic() - task_start, 3)
            cpu_after = resource.getrusage(resource.RUSAGE_CHILDREN)
            cpu_seconds = ((cpu_after.ru_utime - cpu_before.ru_utime) +
                           (cpu_after.ru_stime - cpu_before.ru_stime))
            record['child_cpu_seconds'] = round(cpu_seconds, 3)
            record['mean_busy_cpu_cores'] = round(cpu_seconds / max(.001, record['wall_seconds']), 3)
            record['cpu_threads_requested'] = int(cpu_threads)
            record['saved_frame_intervals_seconds'] = [round(x, 3) for x in samples]
            if samples:
                record['startup_plus_first_frame_seconds'] = round(samples[0], 3)
                remaining = sorted(samples[1:])
                if remaining:
                    record['following_frame_p75_seconds'] = round(remaining[math.ceil(.75 * len(remaining)) - 1], 3)
            write(receipt_path, receipt)
    receipt['wall_seconds'] = round(time.monotonic() - started, 3)
    receipt['status'] = ('TECHNICAL_PASS' if receipt['tasks'] else 'NO_FRAMES_REQUESTED') if all_good else 'FAILED'
    write(receipt_path, receipt)
    sys.exit(0 if all_good else 1)


if __name__ == '__main__':
    main()
