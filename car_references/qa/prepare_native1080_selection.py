"""Resolve a bounded run/commit/frame selection and assemble original1080 PNGs.

The request is pinned in the workflow. Discovery may fill actual artifact/PNG
hashes only for the named original runs and selected frames. Every discovered
byte is checked by the native assembler; no workflow-success or visual pass is
inferred. Historical source copies are read as data and never executed.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'car_references/infra'))

from car_references.qa import assemble_native1080 as native
from car_references.qa import assemble_actor_review as review
from car_references.infra.assemble_github_v01 import GitHubArtifacts

SCHEMA = 'CAR_V01_NATIVE1080_SELECTION_REQUEST_V1'
require, read, sha, canonical = review.require, review.read, review.sha, review.canonical


def validate_request(request):
    require(request.get('schema') == SCHEMA
            and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', request.get('request_id', ''))
            and request.get('reference_sha256') == native.REFERENCE
            and request.get('profile') == native.PROFILE
            and request.get('frame_count') == 623 and request.get('fps') == 24,
            'The native1080 source selection request is incomplete')
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', request.get('repository', '')),
            'Invalid source repository')
    expected = native.selected_timeline(request)
    groups = review.unique(request.get('source_groups'), 'id', 'selected native1080 producers')
    selected = []
    for name, group in groups.items():
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name)
                and review.digest(group.get('git_sha'), 40)
                and all(re.fullmatch(r'[1-9][0-9]*', str(group.get(k, '')))
                        for k in ('run_id', 'run_attempt')),
                'A producer needs its exact run, attempt and commit')
        frames = group.get('selected_frames')
        require(isinstance(frames, list) and bool(frames)
                and all(type(f) is int for f in frames)
                and frames == sorted(set(frames)), 'Selected producer frames must be unique sorted integers')
        selected.extend(frames)
    require(len(selected) == len(set(selected)) and sorted(selected) == expected,
            'Producer selections must partition the requested timeline exactly once')
    return expected, groups


def artifact_pin(artifact):
    return {k: artifact[k] for k in ('id', 'name', 'digest', 'size_in_bytes')}


def source_copy(api, source_commit, original_path, expected_sha, destination):
    require(isinstance(original_path, str) and not Path(original_path).is_absolute()
            and '..' not in Path(original_path).parts and original_path.startswith('car_references/'),
            'Historical source path leaves the Car References project')
    if destination.exists():
        require(sha(destination) == expected_sha, 'An existing historical source copy has different bytes')
        return
    url = '/contents/' + urllib.parse.quote(original_path, safe='/') + '?ref=' + source_commit
    with api.request(url) as response:
        payload = json.load(response)
    require(payload.get('type') == 'file' and payload.get('encoding') == 'base64'
            and isinstance(payload.get('content'), str), 'Historical source is not an ordinary repository file')
    content = base64.b64decode(''.join(payload['content'].split()), validate=True)
    require(hashlib.sha256(content).hexdigest() == expected_sha,
            'Historical source bytes differ from the producer source catalog')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)


def prepare(request_path, work, artifact_cache=None):
    require(os.environ.get('GITHUB_ACTIONS') == 'true',
            'Native1080 producer collection requires genuine GitHub execution')
    request_path = Path(request_path).resolve()
    require(request_path.is_relative_to(ROOT / 'car_references/qa'),
            'Selection request must be a source-controlled QA file')
    request = read(request_path)
    require(sha(request_path) == os.environ.get('CAR_NATIVE1080_SELECTION_REQUEST_SHA256'),
            'Workflow and native1080 source selection request differ')
    require(request['repository'] == os.environ.get('GITHUB_REPOSITORY'),
            'Cross-repository producer substitution is forbidden')
    expected, requested_groups = validate_request(request)
    work = Path(work).resolve()
    require(not work.exists() or not any(work.iterdir()), 'Selection preparation needs a fresh work directory')
    work.mkdir(parents=True, exist_ok=True)
    manifest = {k: request[k] for k in
                ('kind', 'repository', 'frame_count', 'fps', 'profile', 'reference_sha256',
                 'original_frame_range', 'selected_frame_count')}
    if request.get('shot_id'):
        manifest['shot_id'] = request['shot_id']
    manifest.update(schema=native.SCHEMA, status=native.ADMISSION,
                    missing_frames=[], final_video_pass=False, full_video_qa_rounds=0,
                    selection_request={'file': str(request_path.relative_to(ROOT)), 'sha256': sha(request_path)},
                    source_groups=[], frame_sources=[])
    stages = ('final',) if request['kind'] == native.FULL_KIND else ('actor_canary', 'actor_motion', 'final')
    for name, chosen in requested_groups.items():
        run_id, attempt = str(chosen['run_id']), str(chosen['run_attempt'])
        api = GitHubArtifacts(request['repository'], run_id, attempt, os.environ.get('CAR_ASSEMBLY_TOKEN'))
        available = api.list()
        names = {}
        for item in available:
            names.setdefault(item['name'], []).append(item)

        def exact_artifact(label):
            matches = names.get(label, [])
            require(len(matches) == 1 and not matches[0].get('expired')
                    and matches[0].get('workflow_run', {}).get('head_sha') == chosen['git_sha'],
                    'Exact selected native artifact is missing, expired or source-mismatched: ' + label)
            return matches[0]

        prefix = 'car-direct-plan-' + run_id + '-' + attempt + '-'
        plan_names = sorted(label for label in names if label.startswith(prefix))
        require(bool(plan_names), 'No original immutable plan artifact exists for the selected run/attempt')
        plan_artifact = exact_artifact(plan_names[0])
        plan_dir = work / name / 'plan'
        api.download(plan_artifact, plan_dir)
        if artifact_cache is not None:
            artifact_cache[plan_artifact['id']] = {'pin': artifact_pin(plan_artifact), 'directory': str(plan_dir)}
        plan_path = plan_dir / 'car_render_plan.json'
        plan = read(plan_path)
        identity = dict(plan)
        plan_id = identity.pop('plan_id', None)
        require(plan_id == canonical(identity) and plan['git_sha'] == chosen['git_sha']
                and plan['request'].get('stage') in stages
                and all(plan['request'].get(k) == v for k, v in native.PROFILE.items())
                and set(chosen['selected_frames']).issubset(plan['request']['frames']),
                'Original plan does not describe this selected native1080 actor production')
        activation = plan.get('character_activation') or {}
        gate_path = activation.get('environment_gate_file')
        split_path = 'car_references/characters/display_split_r01.py'
        source_files = {}
        for role, original in [('environment_gate', gate_path), ('display_split', split_path)]:
            require(original in plan['source_hashes'], 'Original plan lacks its source-specific gate/display module')
            relative = 'car_references/qa/actor_review_sources/' + name + '_' + chosen['git_sha'][:12] + '_' + role + Path(original).suffix
            source_copy(api, chosen['git_sha'], original, plan['source_hashes'][original], ROOT / relative)
            source_files[role] = relative
        job_map = {job['id']: job for job in plan['jobs']}
        owners = {}
        for job in plan['jobs']:
            for frame in job['frames']:
                require(frame not in owners, 'Original plan contains duplicate frame ownership')
                owners[frame] = job['id']
        group = {'id': name, 'git_sha': chosen['git_sha'], 'run_id': run_id, 'run_attempt': attempt,
                 'plan_id': plan['plan_id'], 'plan_file_sha256': sha(plan_path),
                 'source_catalog_sha256': canonical(plan['source_hashes']),
                 'request_sha256': plan['request_sha256'], 'source_files': source_files,
                 'selected_frames': chosen['selected_frames'], 'partial_jobs': [],
                 'artifacts': [artifact_pin(plan_artifact)]}
        workflow_sha = None
        for job_id in sorted({owners[f] for f in chosen['selected_frames']}):
            suffix = run_id + '-' + attempt + '-' + job_id
            receipts_artifact = exact_artifact('car-receipts-' + suffix)
            frames_artifact = exact_artifact('car-frames-' + suffix)
            group['artifacts'].extend([artifact_pin(receipts_artifact), artifact_pin(frames_artifact)])
            receipt_dir = work / name / job_id
            api.download(receipts_artifact, receipt_dir)
            if artifact_cache is not None:
                artifact_cache[receipts_artifact['id']] = {'pin': artifact_pin(receipts_artifact), 'directory': str(receipt_dir)}
            receipt, runtime = read(receipt_dir / 'job_receipt.json'), read(receipt_dir / 'noble_runtime.json')
            require(runtime.get('git_sha') == chosen['git_sha']
                    and str(runtime.get('run_id')) == run_id and str(runtime.get('run_attempt')) == attempt,
                    'Original runtime run/attempt/source identity differs')
            if workflow_sha is None:
                workflow_sha = runtime['workflow_sha256']
            require(workflow_sha == runtime.get('workflow_sha256'), 'Selected jobs used different source workflows')
            selected = [f for f in chosen['selected_frames'] if owners[f] == job_id]
            if receipt.get('status') == 'FAILED_PARTIAL_OUTPUT_PRESERVED':
                group['partial_jobs'].append({'job_id': job_id, 'selected_frames': selected,
                                              'policy': review.PARTIAL_POLICY})
            records = review.unique(read(receipt_dir / 'frame_records.json'), 'frame_zero_based', 'native frame records')
            for frame in selected:
                require(frame in records, 'Selected native frame is absent from its original records')
                record = records[frame]
                manifest['frame_sources'].append({'frame': frame, 'source_group': name, 'job_id': job_id,
                    **{key: record[key] for key in ('file', 'sha256', 'bytes')}})
        group['workflow_sha256'] = workflow_sha
        review.verify_original_plan(plan_path, group, ROOT, profile=native.PROFILE, allowed_stages=stages)
        manifest['source_groups'].append(group)
    manifest['frame_sources'].sort(key=lambda row: row['frame'])
    require([r['frame'] for r in manifest['frame_sources']] == expected, 'Resolved native selection has gaps or duplicates')
    native.validate_manifest(manifest)
    destination = ROOT / 'car_references/qa/native1080_generated' / (request['request_id'] + '.json')
    require(not destination.exists(), 'Do not overwrite an existing generated native selection')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(manifest, indent=2) + '\n')
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    if args.check_only:
        frames, groups = validate_request(read(args.request))
        print(json.dumps({'status': 'BOUNDED_PRODUCER_REQUEST_CHECKED_NATIVE_BYTES_PENDING',
                          'frames': len(frames), 'source_groups': len(groups), 'request_sha256': sha(args.request)}))
        return
    require(args.work is not None and args.output is not None, 'Work/output directories are required')
    artifact_cache = {}
    integration = prepare(args.request, args.work / 'prepare', artifact_cache)
    result = native.assemble(integration, args.work / 'assemble', args.output,
                             expected_integration_sha=sha(integration), prepared_artifacts=artifact_cache)
    print(json.dumps({'status': result['status'], 'video': result['video'],
                      'immutable_receipts': result['immutable_receipts'], 'final_video_pass': False}))


if __name__ == '__main__':
    main()
