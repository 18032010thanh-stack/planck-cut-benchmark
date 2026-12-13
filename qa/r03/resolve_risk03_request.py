"""Resolve the Risk03 draft from a real immutable Risk02 plan.

This writes only the requested draft/output path. It performs no GitHub action,
render, phase change or visual approval. Local source must still match the prior
plan exactly; otherwise a new visual revision/reuse proof is required.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra'))
from foundation_v3 import dependency_paths, dependencies_for_foundation, sha
from reuse_policy import quality
from scope_policy import validate_production_scope


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--risk02-plan', required=True)
    parser.add_argument('--draft', default=str(ROOT / 'qa/r03/risk03_request_draft.json'))
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output == (ROOT / 'infra/render_request.json').resolve():
        raise ValueError('Resolver writes drafts only; root owns the live request')
    plan_path = Path(args.risk02_plan).resolve()
    plan = json.loads(plan_path.read_text())
    request = json.loads(Path(args.draft).read_text())
    prior_request = plan['request']
    if prior_request.get('request_id') != 'v2-r03-ab-risk-02':
        raise ValueError('Supply the actual Risk02 frozen plan')
    if prior_request.get('stage') != 'probe' or prior_request.get('variants') != ['V2']:
        raise ValueError('Prior plan is not the active V2 probe')
    run_id = int(plan['run_id'])
    if run_id <= 0 or len(prior_request['frames']) != 48:
        raise ValueError('Risk02 plan lacks its real run identity or 48-frame coverage')
    if quality(request, 'V2') != quality(prior_request, 'V2'):
        raise ValueError('Quality/configuration changed after Risk02')
    expected = sorted(set(range(141, 162)) | set(range(299, 311)) | set(range(335, 346)))
    if sorted(request['frames']) != expected:
        raise ValueError('Risk03 draft differs from the reviewed 44-frame product scope')
    prior_frames = {f for job in plan['jobs'] if job['variant'] == 'V2' for f in job['frames']}
    reused = sorted(prior_frames & set(expected))
    if reused != [299, 300, 305, 308, 338, 341, 342, 343]:
        raise ValueError('Risk02 plan differs from the reviewed exact overlap')
    os.chdir(ROOT)
    paths, _, _ = dependency_paths(ROOT)
    hashes = {path: sha(ROOT / path) for path in paths}
    # This invokes the actual production dependency policy; no guard is bypassed.
    dependencies = dependencies_for_foundation(hashes, request, 'V2', ROOT)
    prior_dependencies = plan['variant_dependency_hashes']['V2']
    changed = sorted(p for p in dependencies.keys() | prior_dependencies.keys()
                     if dependencies.get(p) != prior_dependencies.get(p))
    if changed:
        raise ValueError('Scene freeze changed after Risk02: ' + ', '.join(changed))
    source_id = hashlib.sha256(json.dumps(
        {'files': dependencies, 'quality': quality(request, 'V2')}, sort_keys=True).encode()).hexdigest()
    if source_id != plan['variant_source_ids']['V2']:
        raise ValueError('The current variant source ID differs from Risk02')
    request['reuse_run_ids'] = [run_id]
    request['render_frames'] = {'V2': sorted(set(expected) - set(reused))}
    request['notes'] = (
        'Resolved from the immutable Risk02 plan and exact local source/quality freeze. '
        '36 new beauty pictures plus8 reused pictures and29 own auxiliary images. '
        'Prior artifact availability remains enforced by fetch_prior; no visual PASS is inferred.')
    decision = validate_production_scope(request)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(request, indent=2) + '\n')
    receipt = {
        'status': 'DRAFT_SOURCE_MATCHED_NOT_DISPATCHED',
        'prior_run_id': run_id, 'prior_commit': plan['git_sha'], 'source_id': source_id,
        'prior_plan_sha256': sha(plan_path), 'request_sha256': sha(output),
        'expected_frames': expected, 'reused_frames': reused,
        'new_frames': request['render_frames']['V2'], 'auxiliary_images': 29,
        'changed_dependency_files': changed, 'scope_decision': decision,
        'visual_approval': 'NONE',
        'prior_job_completion': 'Not inferred from a plan; verify run/artifacts before use',
    }
    receipt_path = output.with_suffix('.resolution.json')
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'request': str(output), 'receipt': str(receipt_path),
                      'source_id': source_id, 'prior_run_id': run_id,
                      'expected': len(expected), 'new': len(request['render_frames']['V2']),
                      'reused': len(reused), 'auxiliary': 29}))


if __name__ == '__main__':
    main()
