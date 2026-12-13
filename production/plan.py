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
    assert 1 <= request['parallel'] <= 20
    manifest = json.loads(Path('MANIFEST.json').read_text())
    jobs = request['jobs']
    assert jobs and len(jobs) <= 256
    seen = set()
    ids = set()
    for job in jobs:
        assert re.fullmatch(r'[a-z0-9-]+', job['id']) and job['id'] not in ids
        ids.add(job['id'])
        assert job['scene'] in manifest
        frames = job['frames']
        assert frames and frames == sorted(set(frames))
        lo, hi = manifest[job['scene']]['frames']
        if job['scene'] == 'S08':
            lo = 141  # Required overlapping actor layer for the editorial dissolve.
        assert all(type(f) is int and lo <= f <= hi for f in frames)
        for frame in frames:
            key = job['scene'], frame
            assert key not in seen, ('duplicate request', key)
            seen.add(key)
        assert job.get('mode', 'integrated') in ('integrated', 'foreground')
    if request['stage'] == 'production':
        evidence = request.get('canary_evidence', {})
        assert evidence.get('reviewed') is True and evidence.get('run_id')
        assert evidence.get('review_file') and Path(evidence['review_file']).is_file()
    snapshot = dict(request, source_commit=os.environ['GITHUB_SHA'],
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
