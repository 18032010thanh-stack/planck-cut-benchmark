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


def check_quality(q, diagnostic=False):
    assert q['engine'] in ('BLENDER_EEVEE_NEXT', 'CYCLES')
    assert isinstance(q['samples'], int) and 1 <= q['samples'] <= 4096
    if diagnostic:
        assert q == {'engine': 'BLENDER_EEVEE_NEXT', 'samples': 8, 'resolution_percentage': 50}, 'Explicit diagnostic quality contract'
    else:
        assert q['resolution_percentage'] == 100, 'Do not silently reduce native resolution'


def make_plan(manifest, project_root):
    cfg = json.loads(manifest.read_text())
    assert cfg.get('schema') == 'planck-fruit-pipeline/1'
    assert cfg.get('authorized') is True, 'Current task has not authorized this manifest'
    assert cfg['stage'] in ('canary', 'motion', 'production', 'diagnostic', 'candidate')
    assert cfg['fps'] == 60 and cfg['size'] == [1080, 1920], 'Native quality contract'
    assert 1 <= cfg['limits']['max_parallel'] <= 20
    assert cfg['runtime']['version'] == '4.3.2'
    assert len(cfg['runtime']['sha256']) == 64
    check_quality(cfg['quality'], diagnostic=cfg['stage'] == 'diagnostic')
    expected_backend = 'Cycles-CPU' if cfg['quality']['engine'] == 'CYCLES' else 'EEVEE_NEXT-Mesa-llvmpipe'
    assert cfg['runtime']['backend'] == expected_backend, 'Main engine/backend identity differs'
    assert (project_root / 'production/render.py').is_file(), 'Missing actual Blender scene entry'
    for film, item in cfg['films'].items():
        assert film in ('strawberry', 'watermelon')
        assert isinstance(item['total_frames'], int) and item['total_frames'] > 0
        risk = item['risk_frames']
        assert len(risk) >= 10 and len(set(risk)) == len(risk)
        assert min(risk) >= 0 and max(risk) < item['total_frames']
    if cfg['stage'] == 'candidate':
        scope = cfg.get('candidate_scope', {})
        assert scope.get('all_frames') is True and scope.get('visual_approval') is False
        assert cfg.get('frame_independent') is True
        assert cfg['quality'] == {'engine':'CYCLES','samples':16,'resolution_percentage':100}
        assert {f:v['total_frames'] for f,v in cfg['films'].items()} == {'strawberry':3246,'watermelon':3224}
        assert cfg.get('motion_gate',{}).get('accepted') is False
        assert set(cfg.get('ranges',{})) == set(cfg['films'])
        for film,item in cfg['films'].items():
            cursor=0
            for start,end in cfg['ranges'][film]:
                assert start==cursor and start<=end<item['total_frames']
                assert end-start+1<=cfg['limits']['chunk_frames']
                assert end==item['total_frames']-1 or ((end-start+1)%3==0)
                cursor=end+1
            assert cursor==item['total_frames'], 'Full candidate cannot omit a frame'
    if cfg['stage'] == 'production':
        assert cfg.get('frame_independent') is True, 'Sharding requires independent scene state'
        gate = cfg.get('motion_gate', {})
        assert gate.get('accepted') is True and gate.get('evidence'), 'Production needs actual motion/visual evidence'
        for film, item in cfg['films'].items():
            approved = cfg.get('approved_risk_frames', {}).get(film)
            assert isinstance(approved, list), 'Declare approved global PNG evidence before production'
            assert len(approved) == len(set(approved))
            assert all(isinstance(f, int) and 0 <= f < item['total_frames'] for f in approved)
    deps = {}
    ignored = {'__pycache__', 'outputs', 'artifacts'}
    for path in sorted((project_root / 'production').rglob('*')):
        if not path.is_file() or any(x in ignored for x in path.parts):
            continue
        if path == manifest or path.suffix in ('.pyc', '.log'):
            continue
        if path.name == 'Montserrat-Variable.ttf':
            continue
        if path.suffix == '.py':
            # Fail fast on syntax before consuming the matrix runner slots.
            compile(path.read_bytes(), str(path), 'exec')
        deps[str(path.relative_to(project_root))] = digest(path)
    identity = {'schema': cfg['schema'], 'fps': cfg['fps'], 'size': cfg['size'],
                'runtime': cfg['runtime'], 'quality': cfg['quality'],
                'dependencies': deps, 'frame_independent': cfg.get('frame_independent'),
                'source_frames': {film: item['total_frames'] for film, item in cfg['films'].items()},
                'frame_numbering': 'zero-based; t=frame/fps'}
    pixel_key = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    source_identity = copy.deepcopy(identity)
    source_identity.pop('quality')
    source_identity['runtime'].pop('backend')
    source_key = hashlib.sha256(json.dumps(source_identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if cfg['stage'] == 'production':
        assert cfg['motion_gate'].get('pixel_key') == pixel_key, 'Motion review belongs to different source or quality'
        if cfg.get('diagnostic_gate'):
            gate = cfg['diagnostic_gate']
            assert gate.get('accepted') is True and gate.get('evidence') and gate.get('source_key') == source_key
        if cfg.get('quality_gate'):
            gate = cfg['quality_gate']
            assert gate.get('accepted') is True and gate.get('evidence') and gate.get('pixel_key') == pixel_key
    batches = []
    if cfg['stage'] == 'canary':
        per_job = cfg.get('canary_batch_frames', 10)
        assert 1 <= per_job <= 10
        motion_batches = []
        motion_covered = {film: set() for film in cfg['films']}
        for film, ranges in cfg.get('motion_ranges', {}).items():
            assert film in cfg['films']
            for start, end in ranges:
                assert 0 <= start < end < cfg['films'][film]['total_frames'] and end - start + 1 <= 180
                frames = set(range(start, end + 1))
                assert not motion_covered[film].intersection(frames), 'Overlapping native motion clips'
                motion_covered[film].update(frames)
                shard = cfg.get('qa_motion_chunk_frames', end-start+1)
                assert isinstance(shard,int) and 2 <= shard <= 180
                assert shard >= end-start+1 or cfg.get('frame_independent') is True
                # Preserve every native frame and keep >=2 frames per motion job.
                chunks=[]
                for first in range(start,end+1,shard):
                    last=min(end,first+shard-1)
                    if first==last and chunks:
                        chunks[-1]=(chunks[-1][0],last)
                    else:chunks.append((first,last))
                for first,last in chunks:
                    motion_batches.append({'id': f'motion-{film}-{first:06d}-{last:06d}', 'kind': 'range',
                                           'motion_gate_candidate': True, 'profile_id': 'main',
                                           'quality': cfg['quality'],
                                           'tasks': [{'film': film, 'start': first, 'end': last}]})
        paired = cfg.get('paired_benchmarks', False)
        profiles = [{'profile_id': 'main', 'quality': cfg['quality']}]
        for profile in cfg.get('benchmark_profiles', []):
            assert re.fullmatch('[a-z0-9_-]{1,30}', profile['id']) and profile['id'] != 'main'
            q = {key: profile[key] for key in ('engine', 'samples', 'resolution_percentage')}
            check_quality(q)
            profiles.append({'profile_id': profile['id'], 'quality': q})
        assert len({p['profile_id'] for p in profiles}) == len(profiles), 'Duplicate profile ID'
        assert len({json.dumps(p['quality'], sort_keys=True) for p in profiles}) == len(profiles), 'Duplicate quality profile'
        benchmarks = cfg.get('benchmark_frames', {})
        for film, frames in benchmarks.items():
            assert film in cfg['films'] and frames and len(frames) == len(set(frames))
            assert 0 <= min(frames) <= max(frames) < cfg['films'][film]['total_frames']
        if paired:
            assert benchmarks and len(profiles) >= 2
        profile_frames = cfg.get('benchmark_profile_frames', {})
        for profile_id, films in profile_frames.items():
            assert profile_id in {p['profile_id'] for p in profiles[1:]}
            for film, frames in films.items():
                assert film in benchmarks and len(frames) == len(set(frames))
                assert set(frames).issubset(benchmarks[film])
        selected_stills = cfg.get('canary_frames', {})
        assert set(selected_stills).issubset(cfg['films']), 'Unknown film in focused still selection'
        for film, item in cfg['films'].items():
            selected = selected_stills.get(film, item['risk_frames'])
            assert selected and len(selected) == len(set(selected)), 'Empty or duplicated focused still selection'
            assert set(selected).issubset(item['risk_frames']), 'Focused stills must belong to the risk catalogue'
            frames = sorted(selected)
            priority = cfg.get('canary_priority_frames', {}).get(film, [])
            assert len(priority) == len(set(priority)) and set(priority).issubset(frames)
            if paired:
                # The main profile is already rendered in the paired job.
                frames = [f for f in frames if f not in benchmarks.get(film, [])]
                priority = [f for f in priority if f in frames]
            # Selected-quality motion clips already contain these exact risk
            # frames and retain their PNGs; avoid rendering them twice.
            frames = [f for f in frames if f not in motion_covered[film]]
            priority = [f for f in priority if f in frames]
            frames = priority + [frame for frame in frames if frame not in priority]
            groups=[frames[i:i+per_job] for i in range(0,len(frames),per_job)]
            if cfg.get('qa_balance_stills') and groups:
                measured=cfg.get('qa_measured_frame_seconds',{}).get(film,{})
                def cost(f):return measured.get(str(f),max(measured.values(),default=120.))
                groups=[[] for _ in groups]
                for f in sorted(frames,key=lambda f:(-cost(f),f)):
                    i=min((i for i,g in enumerate(groups) if len(g)<per_job),
                          key=lambda i:(sum(cost(k) for k in groups[i]),i))
                    groups[i].append(f)
                assert sorted(f for g in groups for f in g)==sorted(frames)
            for i,group in enumerate(groups):
                batches.append({'id': f'canary-main-{film}-{i:02d}', 'kind': 'stills',
                                'profile_id': 'main', 'quality': cfg['quality'],
                                'tasks': [{'film': film, 'frames': group}]})
        if paired:
            for film, frames in benchmarks.items():
                for frame in sorted(frames):
                    selected = [p for p in profiles if p['profile_id'] not in profile_frames or
                                frame in profile_frames[p['profile_id']].get(film, [])]
                    assert any(p['profile_id'] == 'main' for p in selected)
                    batches.append({'id': f'paired-{film}-{frame:06d}', 'kind': 'stills',
                                    'profile_id': 'paired', 'quality': cfg['quality'],
                                    'profile_series': sorted(copy.deepcopy(selected), key=lambda p: p['quality']['samples']),
                                    'tasks': [{'film': film, 'frames': [frame]}]})
        else:
            for profile in profiles[1:]:
                for film, frames in benchmarks.items():
                    frames = sorted(frames)
                    for i in range(0, len(frames), per_job):
                        batches.append({'id': f"bench-{profile['profile_id']}-{film}-{i // per_job:02d}",
                                        'kind': 'stills', **profile,
                                        'tasks': [{'film': film, 'frames': frames[i:i + per_job]}]})
        # Make the first macro references and engine comparisons visible early even
        # when account-wide runner availability is lower than this job limit.
        leading = [b for b in batches if b['profile_id'] == 'main' and b['id'].endswith('-00')]
        benchmark = [b for b in batches if b['profile_id'] != 'main']
        remaining = [b for b in batches if b not in leading and b not in benchmark]
        if paired:
            preferred = [b for b in benchmark if b['tasks'][0]['frames'][0] in
                         cfg.get('canary_priority_frames', {}).get(b['tasks'][0]['film'], [])]
            batches = preferred + [b for b in benchmark if b not in preferred] + leading + remaining
        else:
            batches = leading + benchmark + remaining
        # Publish the first actual frame from each critical motion window as
        # soon as it exists, before the longer contiguous clip is finished.
        batches = batches[:len(leading)] + motion_batches + batches[len(leading):]
        diagnostic_quality = {'engine': 'BLENDER_EEVEE_NEXT', 'samples': 8, 'resolution_percentage': 50}
        for film, ranges in cfg.get('diagnostic_ranges', {}).items():
            assert film in cfg['films']
            used = set()
            for start, end in ranges:
                assert 0 <= start <= end < cfg['films'][film]['total_frames'] and end - start + 1 <= 180
                assert not used.intersection(range(start, end + 1)), 'Overlapping diagnostic clips'
                used.update(range(start, end + 1))
                batches.append({'id': f'diagnostic-{film}-{start:06d}-{end:06d}', 'kind': 'range',
                                'diagnostic_only': True, 'profile_id': 'diagnostic', 'quality': diagnostic_quality,
                                'tasks': [{'film': film, 'start': start, 'end': end}]})
        qa_job_budget = cfg['limits'].get('max_qa_jobs', 20)
        assert isinstance(qa_job_budget, int) and 1 <= qa_job_budget <= 256
        assert len(batches) <= qa_job_budget, 'Risk/benchmark/diagnostic pass exceeds the declared QA job budget'
    else:
        chunk = cfg['limits']['chunk_frames']
        assert isinstance(chunk, int) and 1 <= chunk <= 900
        for film, item in cfg['films'].items():
            ranges = cfg.get('ranges', {}).get(film)
            if ranges is None:
                assert cfg['stage'] == 'production', 'Motion/diagnostic stage requires explicit short ranges'
                ranges = [[0, item['total_frames'] - 1]]
            used = set()
            for start, end in ranges:
                assert 0 <= start <= end < item['total_frames']
                frames = set(range(start, end + 1))
                assert not used.intersection(frames), 'Overlapping requested ranges'
                used.update(frames)
                for first in range(start, end + 1, chunk):
                    last = min(end, first + chunk - 1)
                    prefix = 'diagnostic-' if cfg['stage'] == 'diagnostic' else ('candidate-' if cfg['stage']=='candidate' else '')
                    batches.append({'id': f'{prefix}{film}-{first:06d}-{last:06d}', 'kind': 'range',
                                    'diagnostic_only': cfg['stage'] == 'diagnostic',
                                    'tasks': [{'film': film, 'start': first, 'end': last}]})
    costs=cfg.get('qa_measured_frame_seconds',{})
    if costs and cfg['stage']=='canary':
        assert set(costs).issubset(cfg['films'])
        for film,rows in costs.items():
            assert all(str(int(k))==k and 0<=int(k)<cfg['films'][film]['total_frames'] and isinstance(v,(int,float)) and 0<v<7200 for k,v in rows.items())
        def estimate(batch):
            total=0.
            for task in batch['tasks']:
                measured=costs.get(task['film'],{})
                frames=task.get('frames') or range(task['start'],task['end']+1)
                total+=sum(measured.get(str(f),max(measured.values(),default=120.)) for f in frames)
            return total
        # Longest-processing-time first minimizes tail wait when fewer than20
        # account slots are available. No change to source frames or quality.
        for batch in batches:batch['estimated_native_seconds']=round(estimate(batch),2)
        batches.sort(key=lambda x:-x['estimated_native_seconds'])
    if cfg['stage']=='candidate':
        for row in batches:
            t=row['tasks'][0]
            cost=cfg['candidate_estimated_seconds'][t['film']][f"{t['start']}:{t['end']}"]
            assert 0<cost<=3900
            row['estimated_native_seconds']=cost
        assert len(batches)==cfg['candidate_scope']['expected_jobs']
        assert sum(t['end']-t['start']+1 for row in batches for t in row['tasks'])==6470
        batches.sort(key=lambda x:(-x['estimated_native_seconds'],x['id']))
    assert 1 <= len(batches) <= 256, 'Split batches into explicit waves if necessary'
    assert len({b['id'] for b in batches}) == len(batches), 'Duplicate batch/profile identifier'
    video_key = hashlib.sha256(json.dumps({'pixel_key': pixel_key, 'encode': cfg['encode']}, sort_keys=True).encode()).hexdigest()
    def assign_identity(profile):
        batch_identity = copy.deepcopy(identity)
        batch_identity['quality'] = profile['quality']
        if profile['quality']['engine'] != cfg['quality']['engine']:
            batch_identity['runtime']['backend'] = 'Cycles-CPU' if profile['quality']['engine'] == 'CYCLES' else 'EEVEE_NEXT-Mesa-llvmpipe'
        profile['pixel_key'] = hashlib.sha256(json.dumps(batch_identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        profile['video_key'] = hashlib.sha256(json.dumps({'pixel_key': profile['pixel_key'], 'encode': cfg['encode']}, sort_keys=True).encode()).hexdigest()
    for batch in batches:
        batch.setdefault('profile_id', 'main')
        batch.setdefault('quality', cfg['quality'])
        batch.setdefault('diagnostic_only', False)
        batch['early_preview'] = (batch['kind'] == 'stills' or
                                  (batch['kind'] == 'range' and not batch['diagnostic_only'] and
                                   (batch.get('motion_gate_candidate') or cfg['stage'] == 'motion')))
        check_quality(batch['quality'], diagnostic=batch['diagnostic_only'])
        batch['output_size'] = [x * batch['quality']['resolution_percentage'] // 100 for x in cfg['size']]
        assign_identity(batch)
        for profile in batch.get('profile_series', []):
            assign_identity(profile)
    return {'schema': 'planck-fruit-plan/1', 'config': cfg, 'identity': identity, 'video_key': video_key,
            'pixel_key': pixel_key, 'source_key': source_key, 'source_identity': source_identity,
            'diagnostic_only': cfg['stage'] == 'diagnostic',
            'manifest_sha256': digest(manifest), 'batches': batches,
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
            print('matrix=' + json.dumps({'include': [{'batch_id': x['id'], 'batch_kind': x['kind'],
                                                      'early_preview': x['early_preview']} for x in plan['batches']]}, separators=(',', ':')), file=f)
            print('parallel=' + str(min(len(plan['batches']), plan['config']['limits']['max_parallel'])), file=f)
            print('stage=' + plan['config']['stage'], file=f)
    print(json.dumps({'stage': plan['config']['stage'], 'batches': len(plan['batches']), 'pixel_key': plan['pixel_key']}))


if __name__ == '__main__':
    main()
