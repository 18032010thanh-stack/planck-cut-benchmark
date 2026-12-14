"""Embedded transport guard for a one-file Noble replay workflow.

The generator embeds these bytes inside the only new workflow file. This file
is NOT added to a replay checkout and does not replace production verification.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request

WORKFLOW = '.github/workflows/car-noble-replay.yml'
NATIVE_STEP = 'Render explicit frame chunk and verify saved scene'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(data)
    return digest.hexdigest()


def run(arguments, root):
    return subprocess.check_output(arguments, cwd=root, timeout=60)


def verify_lineage(root, expected_base, event_sha, workflow_sha):
    require(re.fullmatch(r'[0-9a-f]{40}', expected_base), 'Original source must be a full commit SHA')
    head = run(['git', 'rev-parse', 'HEAD'], root).decode().strip()
    require(head == event_sha == workflow_sha, 'Checkout/event/workflow SHA mismatch')
    parents = run(['git', 'show', '-s', '--format=%P', 'HEAD'], root).decode().strip().split()
    require(parents == [expected_base], 'Replay must have exactly the declared original parent')
    expected_change = b'A\t' + WORKFLOW.encode() + b'\n'
    delta = run(['git', 'diff-tree', '--no-commit-id', '--no-renames', '--name-status', '-r', expected_base, head], root)
    require(delta == expected_change, 'Replay must ADD only the new transport workflow')
    original = run(['git', 'ls-tree', '-rz', '--full-tree', expected_base], root)
    replay = run(['git', 'ls-tree', '-rz', '--full-tree', head], root)
    rows = replay.split(b'\0')
    kept = [row for row in rows if row and row.split(b'\t', 1)[1] != WORKFLOW.encode()]
    require(b'\0'.join(kept) + b'\0' == original, 'An original tracked blob/path/mode changed')
    require(run(['git', 'status', '--porcelain', '--untracked-files=no'], root) == b'', 'Tracked checkout is dirty')
    require(sha(root / WORKFLOW) == hashlib.sha256(run(['git', 'show', head + ':' + WORKFLOW], root)).hexdigest(),
            'Workflow bytes differ from the actual source commit')
    return {'original_source_sha': expected_base, 'replay_source_sha': head,
            'event_sha': event_sha, 'workflow_sha': workflow_sha,
            'only_added_path': WORKFLOW, 'workflow_file_sha256': sha(root / WORKFLOW),
            'all_original_tracked_paths_modes_and_blobs_identical': True,
            'original_tracked_tree_manifest_sha256': hashlib.sha256(original).hexdigest(),
            'original_request_sha256': sha(root / 'car_references/render_request.json')}


def api(path):
    token = os.environ['GH_TOKEN']
    request = urllib.request.Request('https://api.github.com/' + path,
        headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'CarReferencesNobleReplay'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def original_state(expected_base):
    repository = os.environ['GITHUB_REPOSITORY']
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository), 'Invalid repository identity')
    run_id = os.environ['CAR_ORIGINAL_RUN_ID']
    attempt = int(os.environ['CAR_ORIGINAL_RUN_ATTEMPT'])
    require(run_id.isdigit() and attempt > 0, 'Invalid original run/attempt')
    prefix = f'repos/{repository}/actions/runs/{run_id}'
    original = api(prefix)
    require(original['head_sha'] == expected_base and original['run_attempt'] == attempt,
            'Original run source or attempt changed; re-review dedupe scope')
    require(original['path'] == '.github/workflows/car-references.yml', 'Unexpected original workflow')
    jobs = []
    for page in range(1, 20):
        payload = api(prefix + f'/attempts/{attempt}/jobs?per_page=100&page={page}')
        jobs.extend(payload['jobs'])
        if len(jobs) >= payload['total_count']:
            break
    else:
        raise RuntimeError('Original jobs pagination did not finish')
    return original, jobs


def classify_job(job_id, original, jobs):
    if original['status'] == 'completed' and original['conclusion'] == 'success':
        return 'SKIP_ORIGINAL_RUN_SUCCEEDED_NATIVE_REVIEW_REQUIRED'
    matched = [job for job in jobs if job_id in re.findall(r'\bv01-\d{3}-\d{6}-\d{6}\b', job['name'])]
    require(len(matched) <= 1, 'Ambiguous original matrix job identity: ' + job_id)
    if not matched:
        return 'ELIGIBLE_ORIGINAL_RENDER_JOB_NOT_CREATED'
    job = matched[0]
    native = [step for step in job.get('steps', []) if step['name'] == NATIVE_STEP]
    require(len(native) <= 1, 'Ambiguous original native render step')
    if native and native[0].get('conclusion') == 'success':
        return 'SKIP_ORIGINAL_NATIVE_STEP_SUCCEEDED_REVIEW_ARTIFACTS'
    if native and (native[0].get('status') == 'in_progress' or
                   (native[0].get('started_at') and native[0].get('conclusion') != 'skipped')):
        return 'HOLD_ORIGINAL_NATIVE_EXECUTED_OR_ACTIVE_PARTIAL_REVIEW_REQUIRED'
    if job['status'] == 'in_progress':
        return 'HOLD_ORIGINAL_JOB_ACTIVE_BEFORE_NATIVE_RENDER'
    require(job['status'] in ('queued', 'waiting', 'pending', 'requested', 'completed'),
            'Unknown original job state')
    return 'ELIGIBLE_ORIGINAL_NATIVE_STEP_NOT_EXECUTED'


def output(values):
    with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
        for key, value in values.items():
            stream.write(key + '=' + str(value) + '\n')


def runtime_evidence(root, plan, job_id):
    release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    require(release['VERSION_CODENAME'].strip('"') == 'noble' and sys.version_info[:2] == (3, 12), 'Noble/CPython3.12 required')
    require(Path(sys.executable).resolve() == Path('/usr/bin/python3').resolve(), 'System Python required')
    for library in ('libEGL.so.1', 'libOpenGL.so.0'):
        ctypes.CDLL(library)
    blender = Path(shutil.which('blender') or '/missing')
    version = run([str(blender), '--version'], root).decode()
    require(version.startswith('Blender 4.3.2\n') and '32f5fdce0a0a' in version, 'Pinned Blender build differs')
    linked = run(['ldd', str(blender)], root).decode()
    require('not found' not in linked, 'Blender shared library missing')
    selected = [job for job in plan['jobs'] if job['id'] == job_id]
    require(len(selected) == 1, 'Selected job missing from original plan')
    vdb = None
    if any(500 <= frame <= 533 for frame in selected[0]['frames']):
        import numpy
        import pyopenvdb
        module = Path(pyopenvdb.__file__).resolve()
        require(module.is_relative_to(Path('/usr/lib/python3/dist-packages')) and 'cpython-312' in module.name,
                'OpenVDB extension ABI differs')
        require(hasattr(pyopenvdb.FloatGrid, 'copyFromArray') and hasattr(pyopenvdb.FloatGrid, 'copyToArray'), 'OpenVDB array API missing')
        linked_vdb = run(['ldd', str(module)], root).decode()
        require('not found' not in linked_vdb, 'OpenVDB shared library missing')
        vdb = {'module': str(module), 'sha256': sha(module), 'numpy_version': numpy.__version__, 'ldd': linked_vdb}
    return {'blender_version': version, 'blender_binary_sha256': sha(blender), 'blender_ldd': linked,
            'system_python': sys.version, 'openvdb': vdb, 'kernel': os.uname().release,
            'container_image': os.environ['CAR_CONTAINER_IMAGE'],
            'packages': run(['dpkg-query', '-W', '-f=${Package}\t${Version}\t${Architecture}\n'], root).decode()}


def main():
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Replay transport may only execute on GitHub')
    root = Path.cwd()
    phase = sys.argv[1]
    require(phase in ('lineage', 'select', 'before_setup', 'before_blender', 'runtime', 'after'), 'Unknown replay phase')
    role = os.environ.get('CAR_JOB_ID', 'plan')
    evidence = {'schema': 'CAR_NOBLE_REPLAY_TRANSPORT_V1', 'phase': phase, 'job_id': role,
                'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
                'original_run_id': os.environ['CAR_ORIGINAL_RUN_ID'],
                'original_run_attempt': os.environ['CAR_ORIGINAL_RUN_ATTEMPT'],
                'visual_pass': False, 'motion_pass': False}
    destination = root / 'car_output/receipts' / ('noble_replay_' + role + '_' + phase + '.json')
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        evidence.update(verify_lineage(root, os.environ['CAR_REPLAY_BASE_SHA'], os.environ['GITHUB_SHA'],
                                       os.environ['CAR_EVENT_WORKFLOW_SHA']))
        if phase == 'lineage':
            evidence['status'] = 'ORIGINAL_TRACKED_TREE_EXACT_ONLY_WORKFLOW_ADDED'
        else:
            sys.path.insert(0, str(root))
            from car_references.infra.render_job import verify_plan
            plan = json.loads((root / 'car_render_plan.json').read_text())
            verify_plan(plan)
            original_paths = set(run(['git', 'ls-tree', '-rz', '--name-only', os.environ['CAR_REPLAY_BASE_SHA']], root).decode().split('\0'))
            require(set(plan['source_hashes']).issubset(original_paths),
                    'Plan includes an untracked or newly introduced production source')
            require(plan['request_path'] == 'car_references/render_request.json'
                    and plan['request_sha256'] == evidence['original_request_sha256'], 'Original request identity changed')
            evidence.update(plan_id=plan['plan_id'], plan_file_sha256=sha(root / 'car_render_plan.json'))
            if phase in ('select', 'before_setup', 'before_blender'):
                original, jobs = original_state(os.environ['CAR_REPLAY_BASE_SHA'])
                evidence['original_run_status'] = original['status']
                wanted = json.loads(os.environ['CAR_REPLAY_JOB_IDS_JSON'])
                require(isinstance(wanted, list) and wanted and len(wanted) == len(set(wanted)), 'Explicit unique job allowlist required')
                known = {job['id']: job for job in plan['jobs']}
                require(all(isinstance(key, str) and key in known for key in wanted), 'Unknown requested original chunk')
                scope = wanted if phase == 'select' else [role]
                require(all(key in wanted for key in scope), 'Render job is outside explicit replay allowlist')
                decisions = {key: classify_job(key, original, jobs) for key in scope}
                evidence['dedupe_decisions'] = decisions
                eligible = [known[key] for key in scope if decisions[key].startswith('ELIGIBLE_')]
                if phase == 'select':
                    matrix = [{'id': job['id'], 'timeout_minutes': job['timeout_minutes']} for job in eligible]
                    # This sentinel is unreachable under the job-level has_jobs guard.
                    output({'has_jobs': str(bool(matrix)).lower(), 'matrix': json.dumps({'include': matrix or [{'id': 'NO_RENDER', 'timeout_minutes': 10}]}, separators=(',', ':'))})
                    evidence['status'] = 'SCOPED_UNEXECUTED_ORIGINAL_CHUNKS_ONLY'
                else:
                    output({'eligible': str(bool(eligible)).lower()})
                    evidence['status'] = decisions[role]
                    require(not evidence['status'].startswith('HOLD_'), evidence['status'])
            elif phase == 'runtime':
                evidence.update(runtime_evidence(root, plan, role))
                evidence['status'] = 'NOBLE_RUNTIME_RECORDED_NATIVE_RENDER_PENDING'
            else:
                receipt_path = root / 'car_output/receipts/job_receipt.json'
                receipt = json.loads(receipt_path.read_text())
                runtime_path = root / 'car_output/receipts' / ('noble_replay_' + role + '_runtime.json')
                runtime = json.loads(runtime_path.read_text())
                require(runtime['status'] == 'NOBLE_RUNTIME_RECORDED_NATIVE_RENDER_PENDING'
                        and runtime['replay_source_sha'] == plan['git_sha'] and runtime['plan_id'] == plan['plan_id']
                        and runtime['run_id'] == os.environ['GITHUB_RUN_ID']
                        and runtime['run_attempt'] == os.environ['GITHUB_RUN_ATTEMPT'], 'Runtime receipt identity mismatch')
                require(receipt['status'] == 'TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED'
                        and receipt['git_sha'] == plan['git_sha'] and receipt['plan_id'] == plan['plan_id']
                        and receipt['id'] == role and receipt['run_id'] == os.environ['GITHUB_RUN_ID']
                        and receipt['run_attempt'] == os.environ['GITHUB_RUN_ATTEMPT']
                        and receipt['missing_frames'] == [] and receipt['blender_exit_code'] == 0,
                        'Native replay did not technically pass')
                evidence.update(status='NATIVE_REPLAY_TECHNICAL_PASS_NOT_VISUAL_OR_MOTION_PASS',
                                runtime_receipt_sha256=sha(runtime_path), job_receipt_sha256=sha(receipt_path),
                                frame_records_sha256=sha(root / 'car_output/receipts/frame_records.json'))
    except Exception as error:
        evidence.update(status='FAILED_CLOSED_NO_NATIVE_SUCCESS_CLAIM', error=repr(error))
        destination.write_text(json.dumps(evidence, indent=2, sort_keys=True) + '\n')
        raise
    destination.write_text(json.dumps(evidence, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'phase': phase, 'status': evidence['status'], 'sha256': sha(destination)}))


if __name__ == '__main__':
    main()
