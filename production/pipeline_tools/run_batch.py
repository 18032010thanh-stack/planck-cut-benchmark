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


def import_first_frame(root, receipt, film, first, frames_dir):
    """Continue one motion job after its verified immediate PNG publication."""
    prior_path = root / 'batch_receipt.json'
    prior = json.loads(prior_path.read_text())
    assert prior['status'] == 'TECHNICAL_PASS', 'First-frame render did not pass'
    for key in ('pixel_key', 'video_key', 'source_key', 'quality', 'manifest_sha256',
                'commit', 'run_id', 'run_attempt', 'runtime_identity'):
        assert prior.get(key) == receipt.get(key), f'First-frame identity differs: {key}'
    assert prior['batch']['id'] == receipt['batch']['id'], 'First frame belongs to another batch'
    matches = [t for t in prior['tasks'] if t['film'] == film]
    assert len(matches) == 1
    task = matches[0]
    assert task['status'] == 'TECHNICAL_PASS' and task['expected_frames'] == [first]
    assert len(task['frames']) == 1 and task['frames'][0]['frame'] == first
    paths = frame_files(root / film / 'frames')
    assert set(paths) == {first}, 'Immediate preview coverage differs'
    png = paths[first]
    assert sha(png) == task['frames'][0]['sha256'] and png_size(png) == receipt['output_size']
    native_path = root / film / task['native_scene_receipt']['path']
    assert sha(native_path) == task['native_scene_receipt']['sha256']
    native = json.loads(native_path.read_text())
    assert native['film'] == film and [f['frame'] for f in native['frames']] == [first]
    assert native['native_geometry'] is True and native['reference_raster_playback'] is False
    shutil.copy2(png, frames_dir / png.name)
    return native, {'source_receipt': str(prior_path), 'source_receipt_sha256': sha(prior_path),
                    'frame': first, 'png_sha256': sha(png),
                    'native_receipt_sha256': sha(native_path), 'rerendered': False}


def series_children(batch, only_first=False, skip_first=False):
    """Run sample comparisons on the same hosted machine with separate receipts."""
    assert batch['kind'] == 'stills' and len(batch['tasks']) == 1
    assert len(batch['tasks'][0]['frames']) == 1, 'A paired benchmark has one exact source frame'
    profiles = batch['profile_series']
    profiles = profiles[:1] if only_first else profiles[1:] if skip_first else profiles
    children = []
    for profile in profiles:
        child = copy.deepcopy(batch)
        child.pop('profile_series')
        child.update(profile)
        child['id'] = batch['id'] + '-' + profile['profile_id']
        child['parent_batch_id'] = batch['id']
        children.append(child)
    return children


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
    ap.add_argument('--resume-from', type=Path,
                    help='Verified first-frame output from this same native motion job')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(a.plan.read_text())
    cfg = copy.deepcopy(plan['config'])
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Actual visuals may render on GitHub only'
    assert cfg['authorized'] is True
    batch = next(x for x in plan['batches'] if x['id'] == a.batch)
    if batch.get('profile_series'):
        # The first requested profile publishes immediately through the normal
        # workflow step; the remaining profiles reuse this exact machine.
        statuses = []
        for child in series_children(batch, a.only_first, a.skip_first):
            child_plan = copy.deepcopy(plan)
            child_plan['batches'] = [child]
            plan_path = a.out / ('paired-plan-' + child['profile_id'] + '.json')
            write(plan_path, child_plan)
            argv = [sys.executable, str(Path(__file__).resolve()), '--plan', str(plan_path),
                    '--batch', child['id'], '--out', str(a.out / child['profile_id'])]
            statuses.append(subprocess.run(argv, check=False).returncode)
        sys.exit(0 if all(x == 0 for x in statuses) else 1)
    cfg['quality'] = batch.get('quality', cfg['quality'])
    diagnostic = batch.get('diagnostic_only', False)
    output_size = [x * cfg['quality']['resolution_percentage'] // 100 for x in cfg['size']]
    for name, expected in plan['identity']['dependencies'].items():
        assert sha(Path(name)) == expected, f'Changed dependency after freeze: {name}'
    receipt = {'schema': 'planck-fruit-batch/1', 'batch': batch,
               'pixel_key': batch.get('pixel_key', plan['pixel_key']),
               'video_key': batch.get('video_key', plan['video_key']),
               'profile_id': batch.get('profile_id', 'main'), 'quality': cfg['quality'],
               'source_key': plan.get('source_key'), 'diagnostic_only': diagnostic,
               'source_size': cfg['size'], 'output_size': output_size,
               'manifest_sha256': plan['manifest_sha256'], 'commit': os.environ.get('GITHUB_SHA'),
               'run_id': os.environ.get('GITHUB_RUN_ID'), 'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
               'status': 'STARTED',
               'visual_status': 'DIAGNOSTIC_ONLY_NOT_PRODUCTION_QUALITY' if diagnostic else 'NOT_REVIEWED', 'tasks': []}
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
        render_expected = list(expected)
        imported_native = None
        resume_motion = a.skip_first and batch['kind'] == 'range'
        if batch['kind'] == 'stills' and (a.only_first or a.skip_first):
            expected = expected[:1] if a.only_first else expected[1:]
            render_expected = list(expected)
        elif a.only_first:
            assert batch.get('early_preview') and not diagnostic and cfg['stage'] != 'production'
            expected = expected[:1]
            render_expected = list(expected)
        elif resume_motion:
            assert batch.get('early_preview') and not diagnostic and cfg['stage'] != 'production'
            assert a.resume_from and len(expected) > 1, 'Motion continuation requires its first-frame evidence'
            render_expected = expected[1:]
        if not expected:
            receipt['skipped_reason'] = 'No remaining frames after immediate first-frame upload'
            continue
        task_dir = a.out / film
        frames_dir = task_dir / 'frames'
        frames_dir.mkdir(parents=True, exist_ok=True)
        log_path = task_dir / 'blender.log'
        record = {'film': film, 'expected_frames': expected, 'status': 'STARTED', 'frames': []}
        receipt['tasks'].append(record)
        if resume_motion:
            imported_native, record['first_frame_import'] = import_first_frame(
                a.resume_from, receipt, film, expected[0], frames_dir)
            record['rendered_current_invocation'] = render_expected
        cpu_threads = str(os.cpu_count() or 4)
        args = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24', 'blender', '-b', '-noaudio',
                '--threads', cpu_threads, '--python-exit-code', '2', '--python', 'production/render.py', '--',
                '--film', film, '--output', str(frames_dir),
                '--engine', 'eevee' if cfg['quality']['engine'] == 'BLENDER_EEVEE_NEXT' else 'cycles',
                '--samples', str(cfg['quality']['samples']),
                '--resolution-percentage', str(cfg['quality']['resolution_percentage'])]
        if 'frames' in task:
            args.extend(['--frames', ','.join(map(str, render_expected))])
        else:
            args.extend(['--start', str(render_expected[0]), '--end', str(render_expected[-1])])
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
                assert dimensions == output_size, (number, dimensions)
                record['frames'].append({'frame': number, 'sha256': sha(path), 'bytes': path.stat().st_size})
            assert returncode == 0, f'Blender returned {returncode}'
            assert not record['missing_frames'] and not record['extra_frames'], 'Incomplete or unexpected coverage'
            native_source = frames_dir / 'native_render_receipt.json'
            native = json.loads(native_source.read_text())
            assert native['film'] == film and [f['frame'] for f in native['frames']] == render_expected
            assert native['native_geometry'] is True and native['reference_raster_playback'] is False
            assert native['samples'] == cfg['quality']['samples'] and native['blender'] == cfg['runtime']['version']
            assert native['engine'] == ('eevee' if cfg['quality']['engine'] == 'BLENDER_EEVEE_NEXT' else 'cycles')
            native_copy = task_dir / 'native_render_receipt.json'
            if imported_native is not None:
                for key in ('film', 'engine', 'samples', 'blender', 'native_geometry', 'reference_raster_playback'):
                    assert imported_native[key] == native[key], f'Imported native identity differs: {key}'
                native['frames'] = imported_native['frames'] + native['frames']
                native['total_seconds'] = sum(f['seconds'] for f in native['frames'])
                native['continuation'] = {'first_frame_source': record['first_frame_import'],
                                          'remaining_native_sha256': sha(native_source)}
                assert [f['frame'] for f in native['frames']] == expected
                write(native_copy, native)
            else:
                shutil.copy2(native_source, native_copy)
            record['native_scene_receipt'] = {'path': native_copy.name, 'sha256': sha(native_copy)}
            if batch['kind'] == 'range' and not a.only_first:
                output_cfg = copy.deepcopy(cfg)
                output_cfg['size'] = output_size
                record['video'] = encode(paths, task_dir, output_cfg, expected)
                if cfg['stage'] == 'production':
                    # Global evidence only: avoid hundreds of redundant chunk
                    # previews consuming the shared artifact-storage allowance.
                    approved = cfg['approved_risk_frames'][film]
                    keep = {0, cfg['films'][film]['total_frames'] - 1}
                else:
                    approved = cfg['films'][film]['risk_frames']
                    keep = {expected[0], expected[-1]}
                keep.update(approved)
                keep.intersection_update(expected)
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
            record['peak_child_rss_kib'] = int(cpu_after.ru_maxrss)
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
