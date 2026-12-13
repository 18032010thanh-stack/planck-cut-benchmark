#!/usr/bin/env python3
"""Freeze a manifest and emit deterministic independent frame batches; never render."""
import argparse
import copy
import hashlib
import json
import os
import re
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_quality(q):
    assert q['engine'] in ('BLENDER_EEVEE_NEXT', 'CYCLES')
    assert isinstance(q['samples'], int) and 1 <= q['samples'] <= 4096
    assert q['resolution_percentage'] == 100, 'Do not silently reduce native resolution'


def make_plan(manifest, project_root):
    cfg = json.loads(manifest.read_text())
    assert cfg.get('schema') == 'planck-fruit-pipeline/1'
    assert cfg.get('authorized') is True, 'Current task has not authorized this manifest'
    assert cfg['stage'] in ('canary', 'motion', 'production')
    assert cfg['fps'] == 60 and cfg['size'] == [1080, 1920], 'Native quality contract'
    assert 1 <= cfg['limits']['max_parallel'] <= 20
    assert cfg['runtime']['version'] == '4.3.2'
    assert len(cfg['runtime']['sha256']) == 64
    check_quality(cfg['quality'])
    assert (project_root / 'production/render.py').is_file(), 'Missing actual Blender scene entry'
    for film, item in cfg['films'].items():
        assert film in ('strawberry', 'watermelon')
        assert isinstance(item['total_frames'], int) and item['total_frames'] > 0
        risk = item['risk_frames']
        assert len(risk) >= 10 and len(set(risk)) == len(risk)
        assert min(risk) >= 0 and max(risk) < item['total_frames']
    if cfg['stage'] == 'production':
        assert cfg.get('frame_independent') is True, 'Sharding requires independent scene state'
        gate = cfg.get('motion_gate', {})
        assert gate.get('accepted') is True and gate.get('evidence'), 'Production needs actual motion/visual evidence'
    deps = {}
    ignored = {'__pycache__', 'outputs', 'artifacts'}
    for path in sorted((project_root / 'production').rglob('*')):
        if not path.is_file() or any(x in ignored for x in path.parts):
            continue
        if path == manifest or path.suffix in ('.pyc', '.log'):
            continue
        if path.name == 'Montserrat-Variable.ttf':
            continue
        deps[str(path.relative_to(project_root))] = digest(path)
    identity = {'schema': cfg['schema'], 'fps': cfg['fps'], 'size': cfg['size'],
                'runtime': cfg['runtime'], 'quality': cfg['quality'],
                'dependencies': deps, 'frame_independent': cfg.get('frame_independent'),
                'source_frames': {film: item['total_frames'] for film, item in cfg['films'].items()},
                'frame_numbering': 'zero-based; t=frame/fps'}
    pixel_key = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    batches = []
    if cfg['stage'] == 'canary':
        per_job = cfg.get('canary_batch_frames', 10)
        assert 1 <= per_job <= 10
        for film, item in cfg['films'].items():
            frames = sorted(item['risk_frames'])
            priority = cfg.get('canary_priority_frames', {}).get(film, [])
            assert len(priority) == len(set(priority)) and set(priority).issubset(frames)
            frames = priority + [frame for frame in frames if frame not in priority]
            for i in range(0, len(frames), per_job):
                batches.append({'id': f'canary-main-{film}-{i // per_job:02d}', 'kind': 'stills',
                                'profile_id': 'main', 'quality': cfg['quality'],
                                'tasks': [{'film': film, 'frames': frames[i:i + per_job]}]})
        for profile in cfg.get('benchmark_profiles', []):
            assert re.fullmatch('[a-z0-9_-]{1,30}', profile['id']) and profile['id'] != 'main'
            q = {key: profile[key] for key in ('engine', 'samples', 'resolution_percentage')}
            check_quality(q)
            for film, frames in cfg['benchmark_frames'].items():
                frames = sorted(frames)
                assert frames and len(frames) == len(set(frames))
                assert 0 <= min(frames) <= max(frames) < cfg['films'][film]['total_frames']
                for i in range(0, len(frames), per_job):
                    batches.append({'id': f"bench-{profile['id']}-{film}-{i // per_job:02d}",
                                    'kind': 'stills', 'profile_id': profile['id'], 'quality': q,
                                    'tasks': [{'film': film, 'frames': frames[i:i + per_job]}]})
        assert len(batches) <= 20, 'Risk/benchmark pass must stay within the authorized 20-job bound'
        # Make the first macro references and engine comparisons visible early even
        # when account-wide runner availability is lower than this job limit.
        leading = [b for b in batches if b['profile_id'] == 'main' and b['id'].endswith('-00')]
        benchmark = [b for b in batches if b['profile_id'] != 'main']
        remaining = [b for b in batches if b not in leading and b not in benchmark]
        batches = leading + benchmark + remaining
    else:
        chunk = cfg['limits']['chunk_frames']
        assert isinstance(chunk, int) and 1 <= chunk <= 900
        for film, item in cfg['films'].items():
            ranges = cfg.get('ranges', {}).get(film)
            if ranges is None:
                assert cfg['stage'] == 'production', 'Motion stage requires explicit short ranges'
                ranges = [[0, item['total_frames'] - 1]]
            used = set()
            for start, end in ranges:
                assert 0 <= start <= end < item['total_frames']
                frames = set(range(start, end + 1))
                assert not used.intersection(frames), 'Overlapping requested ranges'
                used.update(frames)
                for first in range(start, end + 1, chunk):
                    last = min(end, first + chunk - 1)
                    batches.append({'id': f'{film}-{first:06d}-{last:06d}', 'kind': 'range',
                                    'tasks': [{'film': film, 'start': first, 'end': last}]})
    assert 1 <= len(batches) <= 256, 'Split batches into explicit waves if necessary'
    assert len({b['id'] for b in batches}) == len(batches), 'Duplicate batch/profile identifier'
    video_key = hashlib.sha256(json.dumps({'pixel_key': pixel_key, 'encode': cfg['encode']}, sort_keys=True).encode()).hexdigest()
    for batch in batches:
        batch.setdefault('profile_id', 'main')
        batch.setdefault('quality', cfg['quality'])
        batch_identity = copy.deepcopy(identity)
        batch_identity['quality'] = batch['quality']
        if batch['quality']['engine'] != cfg['quality']['engine']:
            batch_identity['runtime']['backend'] = 'Cycles-CPU' if batch['quality']['engine'] == 'CYCLES' else 'EEVEE_NEXT-Mesa-llvmpipe'
        batch['pixel_key'] = hashlib.sha256(json.dumps(batch_identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        batch['video_key'] = hashlib.sha256(json.dumps({'pixel_key': batch['pixel_key'], 'encode': cfg['encode']}, sort_keys=True).encode()).hexdigest()
    return {'schema': 'planck-fruit-plan/1', 'config': cfg, 'identity': identity, 'video_key': video_key,
            'pixel_key': pixel_key, 'manifest_sha256': digest(manifest), 'batches': batches,
            'commit': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
            'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT')}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--manifest', type=Path, default=Path('production/pipeline.json'))
    p.add_argument('--out', type=Path, default=Path('render-plan.json'))
    p.add_argument('--github-output', action='store_true')
    a = p.parse_args()
    plan = make_plan(a.manifest.resolve(), Path.cwd())
    a.out.write_text(json.dumps(plan, indent=2) + '\n')
    if a.github_output:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            print('matrix=' + json.dumps({'include': [{'batch_id': x['id']} for x in plan['batches']]}, separators=(',', ':')), file=f)
            print('parallel=' + str(min(len(plan['batches']), plan['config']['limits']['max_parallel'])), file=f)
            print('stage=' + plan['config']['stage'], file=f)
    print(json.dumps({'stage': plan['config']['stage'], 'batches': len(plan['batches']), 'pixel_key': plan['pixel_key']}))


if __name__ == '__main__':
    main()
