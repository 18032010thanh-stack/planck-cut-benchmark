"""Prepare a source-bound full599 repair draft from five immutable leaf plans.

This helper never edits live render/scope/gate files, authorizes reuse, calls
GitHub, or invokes Blender. The input spec must name the final frozen source,
complete native diff, explicit impact ranges, and hash-bound native evidence.
Every inherited frame keeps its original leaf run; an assembled599 plan is
never treated as if it freshly rendered its reused pictures.
"""
import argparse
import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra'))
from fetch_prior import required_jobs
from foundation_v3 import dependency_paths, dependencies_for_foundation
from reuse_policy import quality, ranges_frames, validate_prior_plan


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ranges(frames):
    result = []
    for frame in sorted(set(frames)):
        if result and frame == result[-1][1] + 1:
            result[-1][1] = frame
        else:
            result.append([frame, frame])
    return result


def identity(deps, request):
    value = {'files': deps, 'quality': quality(request, 'V2')}
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def confined(root, relative):
    path = Path(relative)
    assert not path.is_absolute() and '..' not in path.parts
    return (root / path).resolve()


def read_plan(path):
    path = Path(path).resolve()
    plan = json.loads(path.read_text())
    assert int(plan['run_id']) > 0 and re.fullmatch('[a-f0-9]{40}', plan['git_sha'])
    assert plan['request']['variants'] == ['V2']
    assert identity(plan['variant_dependency_hashes']['V2'], plan['request']) == plan['variant_source_ids']['V2']
    return plan


def leaf_origins(baseline_path, leaf_paths):
    """Validate and flatten only the already approved baseline599 provenance."""
    baseline = read_plan(baseline_path)
    plans = {int(p['run_id']): (Path(path).resolve(), p)
             for path in leaf_paths for p in [read_plan(path)]}
    base_run = int(baseline['run_id'])
    assert len(plans) == len(leaf_paths) == 5, 'Supply exactly five distinct leaf plans'
    assert base_run in plans and sha(plans[base_run][0]) == sha(baseline_path)
    assert baseline['active_scope_decision']['mode'] == 'V2_FULL_CANDIDATE_PRODUCTION'
    approvals = {a['prior_run_id']: a for a in baseline['approved_reuse']}
    assert set(plans) == {base_run} | set(approvals), 'Unexpected or missing leaf origin'
    allocated = {}
    seen = set()
    for run, (path, prior) in plans.items():
        assert quality(prior['request'], 'V2') == quality(baseline['request'], 'V2')
        actual_new = {f for j in prior['jobs'] if j['variant'] == 'V2' for f in j['frames']}
        if run == base_run:
            frames = set(baseline['request']['render_frames']['V2'])
            inherited = None
        else:
            inherited = approvals[run]
            assert inherited['approved'] is True and inherited['approved_by'] == 'root'
            assert sha(path) == inherited['proof']['prior_plan_sha256']
            validate_prior_plan(inherited, prior, baseline)
            frames = set(inherited['frames'])
            assert frames == ranges_frames(inherited['frame_ranges'], 599)
        assert frames <= actual_new, 'An assembly cannot impersonate a freshly rendered leaf'
        assert not seen.intersection(frames), 'Leaf allocations overlap'
        seen.update(frames)
        allocated[run] = {'path': path, 'plan': prior, 'frames': frames, 'inherited': inherited}
    assert seen == set(range(1, 600)), 'Flattened origins must cover all599 exactly once'
    assert sum(bool(row['inherited'] and row['inherited'].get('include_auxiliary'))
               for row in allocated.values()) == 1, 'One explicit native29-image auxiliary origin is required'
    return baseline, allocated


def build_jobs(request, shots):
    fresh = request['render_frames']['V2']
    assert [f for s in shots for f in range(s['start'], s['end'] + 1)] == list(range(1, 600))
    jobs = []
    for shot in shots:
        selected = [f for f in fresh if shot['start'] <= f <= shot['end']]
        for index in range(0, len(selected), request['chunk_frames']):
            frames = selected[index:index + request['chunk_frames']]
            jobs.append({'id': f'V2-{len(jobs):03d}', 'variant': 'V2', 'frames': frames,
                         'start': frames[0], 'end': frames[-1], 'auxiliary': False,
                         'save_scene': not jobs})
    priority = request['priority_frames']
    jobs.sort(key=lambda j: min([priority.index(f) for f in j['frames'] if f in priority],
                               default=len(priority) + int(j['id'].split('-')[-1])))
    assert {f for j in jobs for f in j['frames']} == set(fresh)
    return jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=ROOT)
    parser.add_argument('--baseline-plan', type=Path, required=True)
    parser.add_argument('--leaf-plan', type=Path, action='append', required=True)
    parser.add_argument('--repair-spec', type=Path, required=True)
    parser.add_argument('--output-dir', default='qa/r03/final_repair_draft')
    args = parser.parse_args()
    root = args.repo.resolve()
    spec = json.loads(args.repair_spec.read_text())
    assert spec.get('source_status') == 'FROZEN_NATIVE_SOURCE_READY_FOR_REUSE_REVIEW'
    assert re.fullmatch('[a-f0-9]{64}', spec.get('source_id', '')), 'Final source must be frozen explicitly'
    assert re.fullmatch('[A-Za-z0-9_.-]+', spec['request_id'])
    assert re.fullmatch('[A-Za-z0-9_.-]+', spec['candidate_id'])
    assert sha(args.baseline_plan) == spec['baseline_plan_sha256']
    baseline, leaves = leaf_origins(args.baseline_plan, args.leaf_plan)
    assert spec['baseline_source_id'] == baseline['variant_source_ids']['V2']
    assert spec['source_id'] != spec['baseline_source_id']
    affected = ranges_frames(spec['affected_frame_ranges'], 599)
    assert affected != set(range(1, 600)), 'This helper prepares bounded repairs with explicit reuse'
    assert len(spec['dependency_evidence'].strip()) >= 120
    assert len(spec['user_instruction'].strip()) >= 60
    auxiliary = spec['auxiliary_preservation']
    assert auxiliary['unchanged'] is True and auxiliary['native_context_count'] == 29
    assert len(auxiliary['dependency_evidence'].strip()) >= 120
    assert not affected.intersection(range(141, 162)), 'Changed transition pictures require explicit regeneration planning'
    evidence = spec['evidence']
    assert evidence and auxiliary['evidence']
    for item in evidence + auxiliary['evidence']:
        path = confined(root, item['path'])
        assert path.is_file() and sha(path) == item['sha256'], 'Evidence changed: ' + item['path']

    request = copy.deepcopy(baseline['request'])
    request.update({'request_id': spec['request_id'], 'authorized': False,
                    'frames': list(range(1, 600)), 'render_frames': {'V2': sorted(affected)},
                    'reuse_run_ids': [], 'approved_reuse': [],
                    'priority_frames': spec.get('priority_frames', []),
                    'notes': 'UNAPPROVED full599 repair draft. Render only the declared changed frames; preserve all other pictures at their original five leaf run/source identities. Native checks and reuse review do not grant actual image, motion, effects, audio listening or final PASS. Three complete final QA rounds remain pending.'})
    for name in ['production_partition', 'auxiliary_probe', 'foundation_scope']:
        request.pop(name, None)
    assert quality(request, 'V2') == quality(baseline['request'], 'V2')
    assert all(type(f) is int and f in affected for f in request['priority_frames'])
    paths, _, _ = dependency_paths(root)
    deps = {path: sha(root / path) for path in paths}
    assert dependencies_for_foundation(deps, request, 'V2', root) == deps
    assert identity(deps, request) == spec['source_id'], 'Frozen native source differs from spec'
    old_base = baseline['variant_dependency_hashes']['V2']
    base_diff = sorted(p for p in old_base.keys() | deps.keys() if old_base.get(p) != deps.get(p))
    assert spec['changed_dependency_files'] == base_diff, 'Declare the complete baseline-to-final native diff'
    out = confined(root, args.output_dir)
    assert out.relative_to(root).parts[:2] == ('qa', 'r03'), 'Draft outputs belong under qa/r03'
    out.mkdir(parents=True, exist_ok=True)

    def write(name, value):
        path = out / name
        encoded = json.dumps(value, indent=2) + '\n'
        if path.exists():
            assert path.read_text() == encoded, 'Refuse to overwrite a differently bound draft: ' + str(path)
        else:
            path.write_text(encoded)
        return {'path': str(path.relative_to(root)), 'sha256': sha(path)}

    snapshot = write('native_source_snapshot.json', {
        'document_type': 'LOCAL_FROZEN_NATIVE_SNAPSHOT_NOT_A_GITHUB_PLAN',
        'source_id': spec['source_id'], 'quality': quality(request, 'V2'),
        'dependency_hashes': deps, 'dependency_count': len(deps),
        'baseline_plan_sha256': sha(args.baseline_plan),
        'working_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
        'final_render_commit': None, 'changed_dependency_files': base_diff})
    provisional, reports, reused = [], [], set()
    for run, row in sorted(leaves.items()):
        chosen = row['frames'] - affected
        assert chosen, 'This draft format expects each declared leaf to retain at least one picture'
        prior, inherited = row['plan'], row['inherited']
        old = prior['variant_dependency_hashes']['V2']
        diff = sorted(p for p in old.keys() | deps.keys() if old.get(p) != deps.get(p))
        inherited_affected = ranges_frames(inherited['proof']['affected_frame_ranges'], 599, True) if inherited else set()
        whole_impact = inherited_affected | affected
        assert not chosen.intersection(whole_impact)
        include_aux = bool(inherited and inherited.get('include_auxiliary'))
        inherited_text = ('Historical leaf-to-baseline reasoning, retained in its original source context: '
                          + inherited['proof']['dependency_evidence'] + '\n\n') if inherited else ''
        rationale = f'Reuse exactly{len(chosen)} native pictures from leaf run{run}, excluding every historical and newly declared affected frame. This is an unapproved direct old-to-final dependency proof, not an actual visual PASS.'
        proof = {'schema': 1, 'variant': 'V2', 'prior_run_id': run,
                 'prior_source_id': prior['variant_source_ids']['V2'], 'current_source_id': spec['source_id'],
                 'prior_dependency_hashes': old, 'current_dependency_hashes': deps,
                 'changed_dependency_files': diff, 'quality': quality(request, 'V2'),
                 'unchanged_frame_ranges': ranges(chosen), 'affected_frame_ranges': ranges(whole_impact),
                 'change_rationale': rationale,
                 'dependency_evidence': f'The complete direct leaf-to-final diff contains{len(diff)} files; both complete hash maps are included.\n\n' + inherited_text + 'Final baseline-to-repair reasoning:\n' + spec['dependency_evidence'],
                 'auxiliary_passes_unchanged': include_aux,
                 'auxiliary_dependency_evidence': ('Historical leaf-to-baseline auxiliary proof:\n'
                    + inherited['proof']['auxiliary_dependency_evidence']
                    + '\n\nFinal baseline-to-repair auxiliary proof:\n'
                    + auxiliary['dependency_evidence']) if include_aux else 'This leaf supplies no auxiliary picture; the one declared original auxiliary run retains all29 images after the separate native context check.',
                 'review_status': 'DRAFT_ROOT_APPROVAL_REQUIRED',
                 'prior_plan_sha256': sha(row['path']), 'baseline_plan_sha256': sha(args.baseline_plan),
                 'final_native_snapshot': snapshot, 'native_evidence': evidence,
                 'auxiliary_native_evidence': auxiliary['evidence'] if include_aux else [],
                 'inherited_approval_proof_sha256': inherited['dependency_proof_sha256'] if inherited else None,
                 'prior_git_commit': prior['git_sha'],
                 'actual_artifact_verification': 'Deferred to strict collector: original API archive digest/bytes, ZIP CRC, receipt/run/source and PNG hashes/dimensions are mandatory. Missing output is never synthesized.',
                 'native_precision_limit': 'Native geometry comparisons corroborate branch/visibility scope at their stated precision; they do not establish pixel identity or actual motion PASS.'}
        proof_ref = write(f'reuse_{run}_proof.json', proof)
        entry = {'approved': False, 'approved_by': None, 'variant': 'V2',
                 'prior_run_id': run, 'prior_source_id': proof['prior_source_id'],
                 'frame_ranges': proof['unchanged_frame_ranges'], 'rationale': rationale,
                 'dependency_proof_path': proof_ref['path'], 'dependency_proof_sha256': proof_ref['sha256'],
                 'include_auxiliary': include_aux}
        request['approved_reuse'].append(entry)
        provisional.append({**entry, 'frames': sorted(chosen), 'proof': proof})
        reports.append({'run_id': run, 'source_id': proof['prior_source_id'], 'frames': len(chosen),
                        'frame_ranges': ranges(chosen), 'changed_dependency_files': diff,
                        'include_auxiliary': include_aux, 'proof': proof_ref})
        assert not reused.intersection(chosen)
        reused.update(chosen)
    assert reused | affected == set(range(1, 600)) and not reused.intersection(affected)
    request['full_candidate'] = {'id': spec['candidate_id'], 'new_frame_ranges': ranges(affected),
                                 'reused_frame_ranges': ranges(reused), 'final_qa_status': 'PENDING_THREE_ROUNDS'}
    jobs = build_jobs(request, json.loads((root / 'shared/reference_spec.json').read_text())['shots'])
    inspect_plan = {'request': request, 'jobs': jobs, 'variant_source_ids': {'V2': spec['source_id']},
                    'variant_dependency_hashes': {'V2': deps}, 'approved_reuse': provisional}
    needed = {str(run): required_jobs(inspect_plan, row['plan'], run) for run, row in leaves.items()}
    assert {f for rows in needed.values() for item in rows.values() for f in item['frames']} == reused
    auxiliary_jobs = [{'run_id': int(run), 'job_id': name} for run, rows in needed.items()
                      for name, item in rows.items() if item['auxiliary']]
    assert len(auxiliary_jobs) == 1
    scope = copy.deepcopy(json.loads((root / 'shared/production_scope.json').read_text()))
    scope.setdefault('full_candidate_authorizations', {})[spec['candidate_id']] = {
        'authorized': False, 'approved_by': None, 'source_id': spec['source_id'],
        'user_instruction': spec['user_instruction'], 'new_frame_ranges': ranges(affected),
        'reused_frame_ranges': ranges(reused), 'evidence': evidence + auxiliary['evidence'] + [snapshot],
        'approval_status': 'ROOT_REVIEW_REQUIRED_NO_GLOBAL_PASS'}
    write('request.json', request)
    write('production_scope.json', scope)
    write('plan_preview.json', {**inspect_plan, 'approved_reuse': [], 'unapproved_reuse_drafts': provisional,
                               'source_hashes': deps, 'dependency_schema': 2, 'run_id': None,
                               'run_attempt': None, 'git_sha': None, 'active_scope_decision': None,
                               'document_status': 'UNAPPROVED_LOCAL_PREVIEW_NOT_AN_IMMUTABLE_GITHUB_PLAN'})
    report = {'status': 'SOURCE_AND_FIVE_LEAF_CLOSURE_VALIDATED_ROOT_APPROVAL_PENDING',
              'source_id': spec['source_id'], 'dependency_count': len(deps), 'expected_frames': 599,
              'new_frames': len(affected), 'reused_frames': len(reused), 'jobs': len(jobs),
              'new_frame_ranges': ranges(affected), 'leaf_origins': reports,
              'required_prior_jobs': needed, 'auxiliary_prior_jobs': auxiliary_jobs,
              'new_auxiliary_jobs': 0, 'repair_spec_sha256': sha(args.repair_spec),
              'no_render_invoked': True, 'live_request_scope_and_gates_unchanged': True,
              'visual_motion_effects_and_final_qa': 'PENDING_THREE_ROUNDS',
              'audio_listening_qa': 'NOT_ASSIGNED_BY_THIS_HELPER'}
    write('validation.json', report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('required_prior_jobs', 'leaf_origins')}, indent=2))


if __name__ == '__main__':
    main()
