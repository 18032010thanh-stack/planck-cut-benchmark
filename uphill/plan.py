"""Validate one authorized, bounded render request; no remote dispatch loops."""
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
request = json.loads((ROOT/'uphill/request.json').read_text())
request_sha256=hashlib.sha256((ROOT/'uphill/request.json').read_bytes()).hexdigest()
assert os.environ.get('EXPECTED_REQUEST_SHA256',request_sha256)==request_sha256, 'Update the static worker matrix with the request'
assert request['schema'] == 'uphill.environment.request/v1'
assert request['authorized'] is True
assert request['stage'] in {'canary','scoped-repair','production'}
jobs = request['jobs']
assert 1 <= len(jobs) <= 64
assert 1 <= request['parallel'] <= 20
seen = set()
for job in jobs:
    assert job['id'] and job['frames']
    assert job.get('runner','ubuntu-24.04') in {'ubuntu-22.04','ubuntu-24.04'}
    for f in job['frames']:
        assert type(f) is int and 1 <= f <= 454
        assert f not in seen, f'Duplicate frame {f}'
        seen.add(f)
lock = dict(request=request, source_commit=os.environ['GITHUB_SHA'],
            request_sha256=request_sha256,
            total_requested_frames=len(seen), fps=24, resolution=[1080,1920],
            actor_pass='absent', visual_status='NOT_REVIEWED')
(ROOT/'uphill-render-lock.json').write_text(json.dumps(lock, indent=2)+'\n')
with open(os.environ['GITHUB_OUTPUT'],'a') as out:
    out.write('matrix='+json.dumps({'include':[{'id':j['id']} for j in jobs]},separators=(',',':'))+'\n')
    out.write('parallel='+str(request['parallel'])+'\n')
    out.write('request_id='+request['id']+'\n')
print(json.dumps({'id':request['id'],'jobs':len(jobs),'frames':len(seen),'stage':request['stage']}))
