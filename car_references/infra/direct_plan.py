#!/usr/bin/env python3
"""Prepare the immutable plan inside each GitHub render job.

The direct workflow has a reviewed static job matrix. This entry point binds
that matrix to the explicit request before using the ordinary production
planner and renderer. It does not launch Blender or change render settings.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from plan import ROOT, make_jobs, sha256, validate_request

REQUEST = Path('car_references/direct_render_request.json')
WORKFLOW = Path('.github/workflows/car-references-direct.yml')


def matrix_for(request):
    entries = [{'id': job['id'], 'timeout_minutes': job['timeout_minutes']}
               for job in make_jobs(request)]
    hosts = request.get('direct_runner_hosts')
    if hosts is not None:
        if (not isinstance(hosts, list) or not hosts or len(hosts) != len(set(hosts))
                or any(host not in ('ubuntu-22.04', 'ubuntu-24.04') for host in hosts)):
            raise ValueError('Direct runner hosts must be distinct supported Ubuntu x64 labels')
        for index, entry in enumerate(entries):
            entry['runner_host'] = hosts[index % len(hosts)]
    return {'include': entries}


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Direct production planning runs on GitHub only')
    request_path = ROOT / REQUEST
    request = validate_request(json.loads(request_path.read_text()))
    if sha256(request_path) != os.environ['CAR_DIRECT_REQUEST_SHA256']:
        raise RuntimeError('Direct workflow was not generated for this request')
    declared = os.environ['CAR_DIRECT_MATRIX_JSON']
    expected = json.dumps(matrix_for(request), separators=(',', ':'))
    if declared != expected:
        raise RuntimeError('Declared direct matrix differs from the validated request')
    workflow = (ROOT / WORKFLOW).read_text()
    strategy = "      matrix: ${{ fromJSON('" + declared + "') }}"
    if workflow.count(strategy) != 1 or workflow.count(
            '      max-parallel: ' + str(request['max_parallel']) + '\n') != 1:
        raise RuntimeError('Actual workflow strategy differs from the declared matrix')
    actual = {'id': os.environ['CAR_JOB_ID'],
              'timeout_minutes': int(os.environ['CAR_MATRIX_TIMEOUT'])}
    if request.get('direct_runner_hosts'):
        actual['runner_host'] = os.environ['CAR_MATRIX_RUNNER_HOST']
    if expected.count('"id":"' + actual['id'] + '"') != 1 or actual not in matrix_for(request)['include']:
        raise RuntimeError('Current matrix job is not in the explicit request')
    # This is the same planner as the normal two-job workflow. Every matrix
    # job computes the same plan at the same immutable source commit.
    subprocess.run([sys.executable, str(ROOT / 'car_references/infra/plan.py'),
                    '--request', str(REQUEST)], cwd=ROOT, check=True)
    plan = json.loads((ROOT / 'car_render_plan.json').read_text())
    if plan['request_path'] != str(REQUEST) or plan['jobs'] != make_jobs(request):
        raise RuntimeError('Generated plan changed direct request coverage')
    receipt = {
        'schema': 'CAR_DIRECT_PLAN_V1', 'git_sha': plan['git_sha'],
        'plan_id': plan['plan_id'], 'request_sha256': sha256(request_path),
        'workflow_sha256': hashlib.sha256(workflow.encode()).hexdigest(),
        'matrix': matrix_for(request), 'selected_job': actual,
        'run_id': os.environ['GITHUB_RUN_ID'],
        'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
        'status': 'PLAN_BOUND_NATIVE_RENDER_PENDING',
    }
    output = ROOT / 'car_output/receipts/direct_plan.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'plan_id': plan['plan_id'], 'job': actual['id'],
                      'status': receipt['status']}))


if __name__ == '__main__':
    main()
