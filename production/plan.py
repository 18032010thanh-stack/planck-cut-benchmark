"""Validate one explicitly authorized, immutable production request."""
from pathlib import Path
import hashlib
import json
import os
import re


def main():
    request = json.loads(Path('production/request.json').read_text())
    assert request['authorized'] is True
    assert request['project'] == 'dream-house'
    assert re.fullmatch(r'[a-z0-9-]{6,80}', request['id'])
    assert request['stage'] in ('canary', 'production')
    assert type(request['parallel']) is int and 1 <= request['parallel'] <= 20
    manifest = json.loads(Path('MANIFEST.json').read_text())
    jobs = request['jobs']
    assert isinstance(jobs, list) and jobs and len(jobs) <= 256
    seen = set()
    ids = set()
    for job in jobs:
        assert isinstance(job, dict), 'each job must be an object'
        assert re.fullmatch(r'[a-z0-9-]+', job['id']) and job['id'] not in ids
        ids.add(job['id'])
        assert job['scene'] in manifest
        mode = job.get('mode', 'integrated')
        assert mode in ('integrated', 'foreground', 'background', 'matte')
        if mode == 'matte':
            assert job['scene'] == 'S23', 'Semantic matte is scoped to the reviewed high-five effect'
        assert type(job.get('save_scene', False)) is bool
        assert type(job.get('export_actor_library', False)) is bool
        if job.get('export_actor_library'):
            assert mode in ('integrated', 'foreground'), 'Actor libraries require the actual authored native actor shot'
        frames = job['frames']
        assert isinstance(frames, list) and frames and all(type(f) is int for f in frames)
        assert frames == sorted(set(frames))
        runner = job.get('runner', 'ubuntu-22.04')
        assert runner in ('ubuntu-22.04', 'ubuntu-slim'), 'Only standard free public runners are allowed'
        if runner == 'ubuntu-slim':
            assert mode == 'foreground' and len(frames) <= 20 and not job.get('save_scene', False), \
                'Single-CPU pilot is limited to a bounded native actor-only pass'
        lo, hi = manifest[job['scene']]['frames']
        if job['scene'] == 'S08':
            lo = 141  # Required overlapping actor layer for the editorial dissolve.
        assert all(type(f) is int and lo <= f <= hi for f in frames)
        for frame in frames:
            key = job['scene'], frame, mode
            assert key not in seen, ('duplicate request', key)
            seen.add(key)
    if request['stage'] == 'production':
        evidence = request.get('canary_evidence', {})
        assert evidence.get('reviewed') is True and evidence.get('run_id')
        assert evidence.get('review_file') and Path(evidence['review_file']).is_file()
    source_commit = os.environ['GITHUB_SHA']
    assert re.fullmatch(r'[0-9a-f]{40}', source_commit), 'an immutable source commit is required'
    snapshot = dict(request, source_commit=source_commit,
                    request_sha256=hashlib.sha256(Path('production/request.json').read_bytes()).hexdigest(),
                    visual_gate='NOT_REVIEWED')
    Path('production-lock.json').write_text(json.dumps(snapshot, indent=2))
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        print('matrix=' + json.dumps({'include': jobs}, separators=(',', ':')), file=out)
        print('parallel=' + str(request['parallel']), file=out)
        print('request_id=' + request['id'], file=out)
    print(json.dumps({'request': request['id'], 'jobs': len(jobs), 'positions': len(seen)}))


if __name__ == '__main__':
    main()
