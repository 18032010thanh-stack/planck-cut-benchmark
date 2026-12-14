#!/usr/bin/env python3
"""Exercise real temporary Git trees and negative dedupe cases; no render/network."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('transport', HERE / 'noble_replay_transport.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def check_rejected(function):
    try:
        function()
    except (RuntimeError, subprocess.CalledProcessError):
        return True
    raise AssertionError('Invalid replay was accepted')


def main():
    checks = {}
    with tempfile.TemporaryDirectory(prefix='car-replay-guard-fixture-') as directory:
        root = Path(directory)

        def git(*args):
            return subprocess.check_output(['git', '-c', 'user.name=Replay fixture',
                '-c', 'user.email=replay-fixture@example.invalid', *args], cwd=root, stderr=subprocess.DEVNULL).decode().strip()

        def write(path, value):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(value)

        git('init', '-q')
        write('car_references/render_request.json', '{"frames":[500]}\n')
        write('car_references/infra/render_job.py', '# original source fixture\n')
        write('.github/workflows/car-references.yml', 'name: old fixture\n')
        git('add', '.')
        git('commit', '-qm', 'Synthetic original fixture')
        base = git('rev-parse', 'HEAD')

        def candidate(extra=None):
            git('checkout', '--detach', '-f', base)
            git('clean', '-fdq')
            write(module.WORKFLOW, 'name: synthetic replay fixture\n')
            if extra:
                extra()
            git('add', '-A')
            git('commit', '-qm', 'Synthetic replay fixture')
            return git('rev-parse', 'HEAD')

        head = candidate()
        proof = module.verify_lineage(root, base, head, head)
        checks['only_workflow_added_passes_real_git_tree'] = proof['all_original_tracked_paths_modes_and_blobs_identical']
        checks['event_sha_mismatch_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, '1'*40, head))
        checks['workflow_sha_mismatch_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, '1'*40))
        checks['wrong_original_parent_rejected'] = check_rejected(lambda: module.verify_lineage(root, '1'*40, head, head))
        write('car_references/infra/render_job.py', '# unauthorized working-tree change\n')
        checks['dirty_source_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        head = candidate(lambda: write('car_references/infra/render_job.py', '# changed source\n'))
        checks['changed_original_source_blob_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        head = candidate(lambda: write('car_references/infra/new_helper.py', '# extra source\n'))
        checks['additional_helper_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        head = candidate(lambda: (root / 'car_references/infra/render_job.py').unlink())
        checks['deleted_original_source_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        head = candidate(lambda: (root / 'car_references/infra/render_job.py').chmod(0o755))
        checks['original_file_mode_change_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        head = candidate(lambda: write('car_references/render_request.json', '{"frames":[515]}\n'))
        checks['original_request_change_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        head = candidate(lambda: write('.github/workflows/car-references.yml', 'name: replaced old workflow\n'))
        checks['existing_workflow_change_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, head, head))
        valid = candidate()
        other = git('rev-parse', 'HEAD')
        tree = git('rev-parse', 'HEAD^{tree}')
        merge = git('commit-tree', tree, '-p', base, '-p', other, '-m', 'Synthetic forbidden merge')
        git('checkout', '--detach', '-f', merge)
        checks['two_parent_commit_rejected'] = check_rejected(lambda: module.verify_lineage(root, base, merge, merge))

    key = 'v01-000-000500-000500'
    active_run = {'status': 'in_progress', 'conclusion': None}

    def row(status, step=None):
        return {'name': 'render (' + key + ', 35)', 'status': status, 'steps': [] if step is None else [step]}

    native = {'name': module.NATIVE_STEP, 'status': 'completed', 'conclusion': 'success', 'started_at': 'fixture'}
    checks['uncreated_native_chunk_eligible'] = module.classify_job(key, active_run, []).startswith('ELIGIBLE_')
    checks['queued_native_chunk_eligible'] = module.classify_job(key, active_run, [row('queued')]).startswith('ELIGIBLE_')
    checks['active_setup_held'] = module.classify_job(key, active_run, [row('in_progress')]).startswith('HOLD_')
    checks['successful_native_step_skipped'] = module.classify_job(key, active_run, [row('completed', native)]).startswith('SKIP_')
    checks['failed_native_with_partial_output_held'] = module.classify_job(key, active_run, [row('completed', {**native, 'conclusion': 'failure'})]).startswith('HOLD_')
    checks['active_native_step_held'] = module.classify_job(key, active_run, [row('in_progress', {**native, 'status': 'in_progress', 'conclusion': None})]).startswith('HOLD_')
    checks['failed_setup_without_native_execution_eligible'] = module.classify_job(key, active_run, [row('completed')]).startswith('ELIGIBLE_')
    checks['complete_original_run_skipped'] = module.classify_job(key, {'status': 'completed', 'conclusion': 'success'}, []).startswith('SKIP_')
    checks['ambiguous_original_chunk_identity_rejected'] = check_rejected(lambda: module.classify_job(key, active_run, [row('queued'), row('queued')]))
    builder_spec = importlib.util.spec_from_file_location('builder', HERE / 'build_noble_replay.py')
    builder = importlib.util.module_from_spec(builder_spec)
    builder_spec.loader.exec_module(builder)
    workflow = builder.build('a'*40, 123, 1, [key])
    expected_trust = ('git config --global --add safe.directory "$GITHUB_WORKSPACE"\n'
                      'test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n')
    for role in ('plan', 'render'):
        steps = workflow['jobs'][role]['steps']
        checkout_index = next(i for i, step in enumerate(steps) if step.get('uses', '').startswith('actions/checkout@'))
        trust_index = next(i for i, step in enumerate(steps) if 'safe.directory' in step.get('run', ''))
        lineage_index = next(i for i, step in enumerate(steps) if step.get('run', '').endswith(' lineage'))
        checks[role + '_exact_workspace_trust_before_git_guards'] = (trust_index == checkout_index + 1
            and trust_index < lineage_index and steps[trust_index]['run'] == expected_trust)
    assert all(checks.values()), checks
    result = {'status': 'PURE_GIT_AND_DEDUPE_CHECKS_PASS_NOT_GITHUB_EXECUTION', 'checks': checks,
              'count': len(checks), 'runtime_or_visual_pass': False,
              'production_repository_committed_or_modified_by_tests': False}
    destination = HERE / 'REPLAY_TRANSPORT_PURE_PROOF.json'
    destination.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'passed': len(checks), 'proof': str(destination)}))


if __name__ == '__main__':
    main()
