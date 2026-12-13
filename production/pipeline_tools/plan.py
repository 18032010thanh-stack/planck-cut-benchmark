#!/usr/bin/env python3
"""Freeze a manifest and emit deterministic independent frame batches; never render."""
import argparse
import hashlib
import json
import os
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_plan(manifest, project_root):
    cfg = json.loads(manifest.read_text())
    assert cfg.get('schema') == 'planck-fruit-pipeline/1'
    assert cfg.get('authorized') is True, 'Current task has not authorized this manifest'
    assert cfg['stage'] in ('canary', 'motion', 'production')
    assert cfg['fps'] == 60 and cfg['size'] == [1080, 1920], 'Native quality contract'
    assert 1 <= cfg['limits']['max_parallel'] <= 20
    assert cfg['runtime']['version'] == '4.3.2'
    assert len(cfg['runtime']['sha256']) == 64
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
        for film, item in cfg['films'].items():
            batches.append({'id': 'canary-' + film, 'kind': 'stills', 'tasks': [
                {'film': film, 'frames': sorted(item['risk_frames'])}]})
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
    video_key = hashlib.sha256(json.dumps({'pixel_key': pixel_key, 'encode': cfg['encode']}, sort_keys=True).encode()).hexdigest()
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
            print('parallel=' + str(2 if plan['config']['stage'] == 'canary' else plan['config']['limits']['max_parallel']), file=f)
            print('stage=' + plan['config']['stage'], file=f)
    print(json.dumps({'stage': plan['config']['stage'], 'batches': len(plan['batches']), 'pixel_key': plan['pixel_key']}))


if __name__ == '__main__':
    main()
