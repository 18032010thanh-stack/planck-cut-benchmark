"""Isolated private Kaggle utility launch/collection. Never imports render code.

Official CLI2.2.5 output stays captured. Only whitelisted status and numeric
evidence is retained; credentials and own-kernel listings are never printed.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
CLI_VERSION = '2.2.5'
REQUEST_SCHEMA = 'CAR_PRIVATE_KAGGLE_CV_PROBE_REQUEST_V1'
RECEIPT_SCHEMA = 'CAR_PRIVATE_KAGGLE_CV_PROBE_RECEIPT_V1'
RESULT_SCHEMA = 'CAR_PRIVATE_KAGGLE_CV_UTILITY_RESULT_V1'
TEMPLATE = Path(__file__).with_name('kaggle_cv_kernel.py')
MARKER = '"__CAR_PROBE_PAYLOAD_JSON__"'
ACTIONS = {'prepare', 'launch', 'collect'}
SAFE_OWNER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,49}')
SAFE_REF = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,49}/[a-z0-9][a-z0-9-]{0,99}/[1-9][0-9]*')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read_request(path, action=None, launch_run_id=None):
    request = json.loads(Path(path).read_text())
    if request.get('schema') != REQUEST_SCHEMA or set(request) != {'schema', 'action', 'launch_run_id', 'probe'}:
        raise ValueError('INVALID_PROBE_REQUEST_SCHEMA')
    action = action or request['action']
    if action not in ACTIONS:
        raise ValueError('INVALID_PROBE_ACTION')
    spec = request['probe']
    required = {'id', 'purpose', 'accelerator', 'kernel_timeout_seconds', 'cpu_threads', 'warmups',
                'repeats', 'absolute_error_limit', 'cases', 'is_private', 'enable_internet',
                'source_media_uploaded', 'ai_generation', 'production_speed_claim'}
    if not isinstance(spec, dict) or set(spec) != required:
        raise ValueError('INVALID_PROBE_SPEC_KEYS')
    if not isinstance(spec['id'], str) or not re.fullmatch(r'car-cv-utility-[a-z0-9-]{1,24}', spec['id']):
        raise ValueError('INVALID_PROBE_ID')
    if (spec['purpose'] != 'PRIVATE_SYNTHETIC_CV_UTILITY_MICROBENCHMARK_NOT_PRODUCTION_RENDER'
            or spec['accelerator'] != 'NvidiaTeslaT4' or spec['kernel_timeout_seconds'] != 120
            or spec['is_private'] is not True or any(spec[key] is not False for key in
                ('enable_internet', 'source_media_uploaded', 'ai_generation', 'production_speed_claim'))):
        raise ValueError('PROBE_SCOPE_OR_PRIVACY_CHANGED')
    for key, maximum in [('cpu_threads', 2), ('warmups', 2), ('repeats', 5)]:
        if type(spec[key]) is not int or not 1 <= spec[key] <= maximum:
            raise ValueError('PROBE_BUDGET_CHANGED')
    if spec['absolute_error_limit'] != .0001:
        raise ValueError('PROBE_NUMERIC_LIMIT_CHANGED')
    if not isinstance(spec['cases'], list) or not 1 <= len(spec['cases']) <= 2:
        raise ValueError('PROBE_CASE_BUDGET_CHANGED')
    for shape in spec['cases']:
        if not isinstance(shape, dict) or set(shape) != {'batch', 'height', 'width'}:
            raise ValueError('INVALID_PROBE_SHAPE')
        for key, maximum in [('batch', 4), ('height', 1280), ('width', 720)]:
            if type(shape[key]) is not int or not 1 <= shape[key] <= maximum:
                raise ValueError('PROBE_SHAPE_BUDGET_CHANGED')
        if shape['batch']*shape['height']*shape['width'] > 2000000:
            raise ValueError('PROBE_PIXEL_BUDGET_CHANGED')
    run_id = str(launch_run_id or request.get('launch_run_id') or '')
    if action == 'collect' and not re.fullmatch(r'[1-9][0-9]{0,19}', run_id):
        raise ValueError('COLLECT_REQUIRES_ACTUAL_LAUNCH_RUN_ID')
    return request, action, run_id


def command(args, timeout=45):
    # No shell; never return raw stdout/stderr in a public receipt or exception.
    response = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if response.returncode:
        body = (response.stdout+'\n'+response.stderr).lower()
        category = ('KAGGLE_QUOTA_OR_ACCELERATOR_UNAVAILABLE' if any(
            word in body for word in ('quota', 'accelerator', 'gpu limit', 'phone verification')) else
            'KAGGLE_AUTH_OR_PERMISSION' if any(word in body for word in ('401', '403', 'permission', 'credential'))
            else 'CAPTURED_COMMAND_FAILED')
        raise RuntimeError(category)
    return response.stdout


def install_cli():
    command([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check',
             'kaggle=='+CLI_VERSION], timeout=90)
    version = command([sys.executable, '-c',
        'import importlib.metadata; print(importlib.metadata.version("kaggle"))'], timeout=15).strip()
    if version != CLI_VERSION:
        raise ValueError('OFFICIAL_CLI_PIN_DIFFERS')


def resolve_owner(work):
    initialized = work/'owner-only'; initialized.mkdir()
    try:
        command(['kaggle', 'kernels', 'init', '-p', str(initialized)], timeout=30)
        owner = json.loads((initialized/'kernel-metadata.json').read_text())['id'].split('/')[0]
        if SAFE_OWNER.fullmatch(owner) and 'INSERT' not in owner:
            return owner, 'AUTHENTICATED_CLI_INITIALIZED_METADATA'
    except (ValueError, KeyError, FileNotFoundError, RuntimeError):
        pass
    # One-row read-only fallback; the complete listing remains in memory only.
    listing = command(['kaggle', 'kernels', 'list', '--mine', '--page-size', '1', '--csv'], timeout=30)
    for row in csv.DictReader(io.StringIO(listing)):
        ref = row.get('ref', '')
        if '/' in ref and SAFE_OWNER.fullmatch(ref.split('/')[0]):
            return ref.split('/')[0], 'CAPTURED_OWN_ONE_ROW_CSV'
    raise ValueError('PUBLIC_KAGGLE_USERNAME_UNRESOLVED')


def prepare_bundle(directory, owner, spec, binding):
    text = TEMPLATE.read_text()
    if text.count(MARKER) != 1:
        raise ValueError('KERNEL_TEMPLATE_MARKER_CHANGED')
    payload = {'probe': spec, **binding}
    code = text.replace(MARKER, repr(json.dumps(payload, sort_keys=True)))
    compile(code, 'submitted_kaggle_cv_kernel.py', 'exec')
    directory.mkdir()
    code_path = directory/'cv_utility_probe.py'; code_path.write_text(code)
    slug = spec['id']+'-'+binding['launch_run_id']
    metadata = {'id': owner+'/'+slug, 'title': slug.replace('-', ' '),
                'code_file': code_path.name, 'language': 'python', 'kernel_type': 'script',
                'is_private': True, 'enable_gpu': True, 'enable_tpu': False,
                'enable_internet': False, 'machine_shape': 'NvidiaTeslaT4',
                'dataset_sources': [], 'competition_sources': [], 'kernel_sources': [], 'model_sources': []}
    (directory/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2)+'\n')
    return metadata, sha(code_path), payload


def verify_remote(ref, work, submitted_sha):
    destination = work/'remote'; destination.mkdir()
    command(['kaggle', 'kernels', 'pull', ref, '-p', str(destination), '-m'])
    metadata = json.loads((destination/'kernel-metadata.json').read_text())
    if (metadata.get('is_private') is not True or metadata.get('enable_internet') is not False
            or any(metadata.get(k) not in (None, []) for k in
                   ('dataset_sources', 'competition_sources', 'kernel_sources', 'model_sources'))):
        raise ValueError('REMOTE_PRIVATE_EMPTY_SOURCE_POLICY_DIFFERS')
    code = (destination/metadata['code_file']).resolve()
    if not code.is_relative_to(destination.resolve()) or sha(code) != submitted_sha:
        raise ValueError('REMOTE_KERNEL_CODE_SHA_DIFFERS')
    return {'private_verified': True, 'internet_enabled': False, 'external_sources': [],
            'remote_code_sha256': submitted_sha, 'machine_shape_reported': metadata.get('machine_shape')}


def launch(spec, receipt, work):
    owner, origin = resolve_owner(work)
    binding = {'probe_spec_sha256': canonical(spec), 'source_commit': receipt['source_commit'],
               'launch_run_id': receipt['run_id'], 'kernel_template_sha256': sha(TEMPLATE)}
    metadata, code_sha, payload = prepare_bundle(work/'upload', owner, spec, binding)
    receipt.update(kernel_ref=metadata['id'], owner_resolution=origin, payload=payload,
                   submitted_code_sha256=code_sha, metadata_sha256=canonical(metadata))
    pushed = command(['kaggle', 'kernels', 'push', '-p', str(work/'upload'),
                      '--accelerator', 'NvidiaTeslaT4', '--timeout', '120'], timeout=60)
    # CLI2.2.5 may print a push error and still exit0. Require exact positive evidence.
    match = re.search(r'Kernel version ([1-9][0-9]*) successfully pushed\.\s+Please check progress at\s+'
                      r'(https://\S+)', pushed)
    if not match:
        receipt['status'] = 'LAUNCH_UNCONFIRMED_REVIEW_BEFORE_RETRY'
        return
    location = urlparse(match.group(2))
    if (location.scheme != 'https' or location.hostname not in {'www.kaggle.com', 'kaggle.com'}
            or location.path.strip('/').removeprefix('code/') != metadata['id']):
        receipt['status'] = 'LAUNCH_REFERENCE_UNCONFIRMED_REVIEW_BEFORE_RETRY'
        return
    ref = metadata['id']+'/'+match.group(1)
    receipt.update(kernel_version=int(match.group(1)), versioned_kernel_ref=ref,
                   submission_confirmed=True, status='SUBMITTED_POLICY_VERIFICATION_PENDING')
    receipt['remote_policy'] = verify_remote(ref, work, code_sha)
    receipt['status'] = 'SUBMITTED_PRIVATE_UTILITY_NOT_GPU_PROOF'
    # Intentionally no status loop, wait or output polling in the launch action.


def collect(spec, receipt, work, launch_receipt, expected_run_id, evidence):
    prior = json.loads(Path(launch_receipt).read_text())
    if (prior.get('schema') != RECEIPT_SCHEMA or prior.get('action') != 'launch'
            or prior.get('run_id') != expected_run_id
            or prior.get('probe_spec_sha256') != canonical(spec)
            or prior.get('submission_confirmed') is not True
            or not SAFE_REF.fullmatch(prior.get('versioned_kernel_ref', ''))):
        raise ValueError('COLLECTION_LAUNCH_IDENTITY_DIFFERS')
    ref = prior['versioned_kernel_ref']
    receipt.update(versioned_kernel_ref=ref, launch_run_id=expected_run_id,
                   launch_receipt_sha256=sha(launch_receipt),
                   submitted_code_sha256=prior['submitted_code_sha256'])
    state_text = command(['kaggle', 'kernels', 'status', ref], timeout=30)
    match = re.search(r'has status "(?:KernelWorkerStatus\.)?([A-Za-z_]+)"', state_text)
    if not match:
        raise ValueError('KAGGLE_STATUS_UNRECOGNIZED')
    state = match.group(1).upper()
    receipt['remote_status'] = state
    if state not in {'COMPLETE', 'COMPLETED'}:
        receipt['status'] = ('NOT_READY_NO_RUNNER_WAIT' if state in {'QUEUED', 'RUNNING', 'PENDING', 'NEW_SCRIPT'}
                             else 'REMOTE_KERNEL_NOT_COMPLETE')
        return
    receipt['remote_policy'] = verify_remote(ref, work, prior['submitted_code_sha256'])
    downloaded = work/'result'; downloaded.mkdir()
    command(['kaggle', 'kernels', 'output', ref, '-p', str(downloaded), '--quiet',
             '--file-pattern', r'^CV_UTILITY_RESULT[.]json$'], timeout=45)
    path = downloaded/'CV_UTILITY_RESULT.json'
    if not path.is_file() or path.stat().st_size > 100000:
        raise ValueError('UTILITY_RESULT_MISSING_OR_OVERSIZED')
    result = json.loads(path.read_text())
    if (result.get('schema') != RESULT_SCHEMA or result.get('binding') != prior['payload']
            or result.get('execution_environment') != 'KAGGLE_AUXILIARY_KERNEL'
            or result.get('synthetic_input_only') is not True
            or any(result.get(key) is not False for key in
                   ('source_media_uploaded', 'ai_generation', 'production_speed_claim', 'production_gate_changed'))):
        raise ValueError('UTILITY_RESULT_SOURCE_OR_SCOPE_DIFFERS')
    target = evidence/'CV_UTILITY_RESULT.json'; target.write_bytes(path.read_bytes())
    receipt.update(result_sha256=sha(target), utility_status=result.get('status'))
    if result.get('status') == 'UTILITY_GPU_NUMERIC_PASS_NOT_PRODUCTION_SPEED_PROOF':
        if (result.get('cuda_available') is not True or result.get('hardware', {}).get('devices_used') != [0]
                or len(result.get('cases', [])) != len(spec['cases'])):
            raise ValueError('UTILITY_GPU_EVIDENCE_INCOMPLETE')
        for shape, case in zip(spec['cases'], result['cases']):
            if case.get('shape_nchw') != [shape['batch'], 1, shape['height'], shape['width']]:
                raise ValueError('UTILITY_CASE_SHAPE_CHANGED')
            if set(case.get('numeric_comparison', {})) != {'sobel', 'bilinear_warp'}:
                raise ValueError('UTILITY_OPERATIONS_CHANGED')
            for comparison in case['numeric_comparison'].values():
                if (comparison.get('pass') is not True or comparison.get('all_finite') is not True
                        or comparison.get('absolute_error_limit') != spec['absolute_error_limit']
                        or not 0 <= comparison['maximum_absolute_error'] <= spec['absolute_error_limit']):
                    raise ValueError('UTILITY_NUMERIC_PROOF_FAILED')
            for role in ('cpu_resident', 'gpu_resident', 'gpu_transfer_inclusive'):
                timing = case.get(role, {})
                values = timing.get('samples_ms', [])
                if (len(values) != spec['repeats'] or
                        any(not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in values)
                        or not min(values) <= timing.get('median_ms', -1) <= max(values)):
                    raise ValueError('UTILITY_TIMING_EVIDENCE_INCOMPLETE')
        receipt['status'] = 'COLLECTED_GPU_UTILITY_ONLY_NOT_PRODUCTION_BENCHMARK'
    else:
        receipt['status'] = 'COLLECTED_UTILITY_LIMITATION_NO_SPEED_CLAIM'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['resolve', 'run'])
    parser.add_argument('--request', type=Path, default=Path(__file__).with_name('kaggle_cv_probe_request.json'))
    parser.add_argument('--action', default='')
    parser.add_argument('--launch-run-id', default='')
    parser.add_argument('--launch-receipt', type=Path, default=Path('kaggle_cv_launch/KAGGLE_CV_PROBE_RECEIPT.json'))
    parser.add_argument('--output', type=Path, default=Path('kaggle_cv_probe/evidence'))
    args = parser.parse_args()
    request, action, launch_run_id = read_request(args.request, args.action, args.launch_run_id)
    if args.command == 'resolve':
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
                stream.write('action='+action+'\nlaunch_run_id='+launch_run_id+'\n')
        print(json.dumps({'action': action, 'launch_run_id': launch_run_id,
                          'probe_spec_sha256': canonical(request['probe'])}))
        return
    args.output.mkdir(parents=True, exist_ok=True)
    commit = command(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], timeout=10).strip()
    receipt = {'schema': RECEIPT_SCHEMA, 'action': action, 'source_commit': commit,
               'run_id': os.environ.get('GITHUB_RUN_ID'), 'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
               'cli_version_pin': CLI_VERSION, 'request_sha256': sha(args.request),
               'controller_sha256': sha(__file__), 'kernel_template_sha256': sha(TEMPLATE),
               'probe_spec_sha256': canonical(request['probe']),
               'checked_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'source_media_uploaded': False, 'ai_generation': False, 'production_speed_claim': False,
               'production_pipeline_blocked': False, 'status': 'PREPARED_NOT_DISPATCHED'}
    try:
        if action != 'prepare':
            if (os.environ.get('GITHUB_ACTIONS') != 'true' or commit != os.environ.get('GITHUB_SHA')
                    or not re.fullmatch(r'[1-9][0-9]{0,19}', receipt['run_id'] or '')):
                raise ValueError('AUXILIARY_ACTION_REQUIRES_REAL_GITHUB_SOURCE_IDENTITY')
            install_cli()
            with tempfile.TemporaryDirectory(prefix='car-kaggle-utility-') as temporary:
                work = Path(temporary)
                if action == 'launch':
                    launch(request['probe'], receipt, work)
                else:
                    collect(request['probe'], receipt, work, args.launch_receipt, launch_run_id, args.output)
    except subprocess.TimeoutExpired:
        receipt.update(status='BOUNDED_COMMAND_TIMEOUT_REVIEW_BEFORE_RETRY')
    except Exception as error:
        # Only our constant categories are exposed; never external exception text.
        code = str(error) if re.fullmatch(r'[A-Z0-9_]{1,100}', str(error)) else 'CAPTURED_EXCEPTION'
        receipt.update(status='OPTIONAL_UTILITY_ACTION_FAILED', error_category=code,
                       exception_type=type(error).__name__)
    (args.output/'KAGGLE_CV_PROBE_RECEIPT.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'action': action, 'status': receipt['status'],
                      'production_speed_claim': False, 'production_pipeline_blocked': False}))


if __name__ == '__main__':
    main()
