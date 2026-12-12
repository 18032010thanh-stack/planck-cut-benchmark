#!/usr/bin/env python3
"""Collect measured GitHub production costs without inventing billing telemetry.

Local use: python project/shared/tools/collect_costs.py --qa-root qa --out qa/cost_ledger.json
API snapshots live at qa/github_api/run_<id>_jobs.json and carry role/stage metadata.
Command wall time is a component of runner-job time: the two are never added.
Repeated receipts in frame and delivery artifacts are deduplicated by their
run_id, run_attempt, variant-job id, and source_id. Synthetic fixtures are excluded.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def read_json(path, errors):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        errors.append({'path': str(path), 'error': str(exc)})
        return None


def timestamp(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def receipt_dicts(value):
    if isinstance(value, dict):
        if all(k in value for k in ('run_id', 'source_id', 'wall_seconds', 'variant', 'frames')) and ('id' in value or 'job_id' in value):
            yield value
        else:
            for child in value.values():
                yield from receipt_dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from receipt_dicts(child)


def numeric_summary(rows, field, method='sum'):
    numbers = [row[field] for row in rows if isinstance(row.get(field), (int, float))]
    result = (max(numbers) if method == 'max' else sum(numbers)) if numbers else None
    return {'value': result, 'covered_records': len(numbers), 'total_records': len(rows)}


def classify_runner_job(name, role):
    """Allocate measured job wall time once, including per-variant cache warmup."""
    is_asset_prep = name.startswith('prepare_assets (')
    variant = next((v for v in ('V1', 'V2')
                    if ', ' + v + ')' in name or '(' + v + '-' in name
                    or (is_asset_prep and '(' + v + ')' in name)), None)
    category = ('common_' + role if role in ('canary', 'renderer_benchmark', 'baseline_stop')
                else variant if variant else 'common_plan_assembly')
    component = ('asset_preparation' if is_asset_prep else
                 'cancellation_control' if name.startswith('stop-') else
                 'depth_auxiliary' if name.startswith('depth (') else
                 'depth_plan' if name == 'depth_plan' else
                 'depth_assembly' if name == 'depth_collect' else
                 'render' if name.startswith('render (') else
                 'plan' if name == 'plan' else
                 'assembly' if name.startswith('assemble') else 'workflow_other')
    return variant, category, component


def load_ledger(qa_root, additional_receipts=()):
    errors = []
    api_runs = {}
    for path in sorted((qa_root / 'github_api').glob('run_*_jobs.json')):
        value = read_json(path, errors)
        if value and 'run_id' in value and 'jobs' in value:
            api_runs[str(value['run_id'])] = value
    plans = {}
    for path in list(qa_root.rglob('render_plan.json')) + list(qa_root.rglob('depth_plan.json')):
        value = read_json(path, errors)
        if value and value.get('run_id'):
            plans[str(value['run_id'])] = value
    known_runs = set(api_runs) | set(plans)
    duplicates = defaultdict(list)
    rejected = []
    for path in sorted(qa_root.rglob('*receipt*.json')):
        if 'synthetic' in str(path).lower():
            continue
        value = read_json(path, errors)
        if value is None:
            continue
        for row in receipt_dicts(value):
            run_id = str(row['run_id'])
            if run_id not in known_runs or not run_id.isdigit():
                rejected.append({'path': str(path), 'reason': 'No known GitHub run/API plan evidence', 'run_id': run_id})
                continue
            key = (run_id, str(row.get('run_attempt', 'unknown')), str(row.get('id', row.get('job_id'))), str(row['source_id']))
            duplicates[key].append((path, row))
    records = []
    conflicts = []
    signature_fields = ('run_id', 'run_attempt', 'id', 'job_id', 'source_id', 'git_sha', 'variant', 'stage',
                        'wall_seconds', 'asset_preparation_seconds', 'child_cpu_user_seconds',
                        'child_cpu_system_seconds', 'peak_child_rss_kib', 'width', 'height', 'samples',
                        'fps', 'expected_frames', 'frames')
    for key, copies in sorted(duplicates.items()):
        # Individual job artifacts provide sibling frame-timing files; prefer them over aggregate deliveries.
        copies.sort(key=lambda item: ('delivery' in str(item[0]).lower(), item[0].parent.name != key[2], str(item[0])))
        path, row = copies[0]
        signatures = {json.dumps({k: r.get(k) for k in signature_fields}, sort_keys=True) for _, r in copies}
        if len(signatures) > 1:
            conflicts.append({'key': list(key), 'paths': [str(p) for p, _ in copies]})
        plan = plans.get(key[0], {})
        api = api_runs.get(key[0], {})
        role = api.get('role', 'variant_production')
        stage = row.get('stage') or plan.get('request', {}).get('stage') or api.get('stage', 'unknown')
        category = 'common_' + role if role in ('canary', 'renderer_benchmark') else row['variant']
        times = []
        timing_file = None
        component = row.get('component', 'beauty_render')
        for name in ('render_metrics.json', 'V2_RENDER_TIMINGS.json', 'DEPTH_RENDER_METRICS.json'):
            candidate = path.parent / name
            if candidate.exists():
                values = read_json(candidate, errors)
                if name == 'DEPTH_RENDER_METRICS.json' and isinstance(values, dict):
                    values = [{'frame': x['frame'], 'seconds': x['render_seconds']}
                              for x in values.get('frames', []) if 'render_seconds' in x]
                if isinstance(values, list):
                    times = [x for x in values if isinstance(x, dict) and isinstance(x.get('seconds'), (int, float))]
                    timing_file = str(candidate)
                    break
        frames = [x['frame'] for x in row['frames'] if isinstance(x, dict) and 'frame' in x]
        failed_prep_timer = (row.get('status') == 'FAILED' and row.get('asset_preparation_seconds') == 0
                             and any(name in str(row.get('error', '')) for name in ('prepare_assets.py', 'make_face_texture.py')))
        record = {'deduplication_key': list(key), 'run_id': key[0], 'run_attempt': key[1],
                  'variant_job_id': key[2], 'source_id': key[3], 'git_sha': row.get('git_sha'),
                  'variant': row['variant'], 'allocation_category': category, 'stage': stage,
                  'component': component,
                  'request_id': row.get('request_id'), 'status': row.get('status'),
                  'receipt_primary': str(path), 'receipt_copies': [str(p) for p, _ in copies],
                  'duplicate_copy_count_excluded': len(copies) - 1,
                  'measurement_conflict': len(signatures) > 1,
                  'started_utc': row.get('started_utc'), 'ended_utc': row.get('ended_utc'),
                  'dimensions': [row.get('width'), row.get('height')], 'samples': row.get('samples'), 'fps': row.get('fps'),
                  'cpu_count': row.get('cpu_count'), 'frame_count': len(frames),
                  'beauty_frame_count': 0 if component == 'depth_auxiliary' else len(frames),
                  'depth_auxiliary_frame_count': len(frames) if component == 'depth_auxiliary' else 0,
                  'first_frame': min(frames) if frames else None, 'last_frame': max(frames) if frames else None,
                  'command_wall_seconds': row.get('wall_seconds'),
                  'asset_preparation_seconds': None if failed_prep_timer else row.get('asset_preparation_seconds'),
                  'reported_asset_preparation_seconds_raw': row.get('asset_preparation_seconds'),
                  'asset_prep_timing_status': 'Unavailable: legacy driver failed before timer capture; raw0 is initialization, not measured zero' if failed_prep_timer else 'Reported by command receipt',
                  'child_cpu_user_seconds': row.get('child_cpu_user_seconds'),
                  'child_cpu_system_seconds': row.get('child_cpu_system_seconds'),
                  'peak_child_rss_kib': row.get('peak_child_rss_kib'),
                  'frame_render_seconds': sum(x['seconds'] for x in times) if times else None,
                  'frame_render_timing_count': len(times), 'frame_render_timing_file': timing_file,
                  'auxiliary_requested': row.get('auxiliary_requested'),
                  'auxiliary_file_count': len(row.get('auxiliary_files', [])),
                  'scene_file_count': len(row.get('scene_files', []))}
        records.append(record)

    api_jobs = []
    execution_index = {}
    inherited_api_aliases = []
    workflows = []
    for run_id, metadata in sorted(api_runs.items()):
        role = metadata.get('role', 'variant_production')
        plan = plans.get(run_id, {})
        stage = plan.get('request', {}).get('stage') or metadata.get('stage', 'unknown')
        # Keep earlier attempt costs even when GitHub's latest-attempt view drops
        # successful jobs from attempt1 after a targeted retry.
        jobs = metadata.get('all_observed_jobs', metadata['jobs'])
        completed = []
        for job in jobs:
            name = job['name']
            variant, category, component = classify_runner_job(name, role)
            start, end = timestamp(job.get('started_at')), timestamp(job.get('completed_at'))
            created = timestamp(job.get('created_at'))
            queue_seconds = ((start - created).total_seconds() if created and start and job.get('status') != 'queued' else None)
            reported_span = (end - start).total_seconds() if job.get('status') == 'completed' and start and end else None
            runner_allocated = bool(job.get('runner_id') or job.get('runner_name') or job.get('steps'))
            # A cancelled queued job can have started_at equal to its enqueue
            # time while runner_id=0 and steps=[]. That span is queue waiting,
            # not runner consumption. Preserve it, but never charge it.
            elapsed = reported_span if runner_allocated else None
            if job.get('status') == 'completed' and start and end:
                completed.append(job)
            # GitHub failed-only reruns expose inherited successful jobs with new
            # API IDs/run_attempt but unchanged execution times, runner and steps.
            # Those aliases are not a second execution or a second charge.
            execution_key = None
            if elapsed is not None:
                execution_key = (run_id, name, job.get('started_at'), job.get('completed_at'),
                                 job.get('runner_id'), job.get('head_sha'), job.get('conclusion'),
                                 hashlib.sha256(json.dumps(job.get('steps', []), sort_keys=True).encode()).hexdigest())
                if execution_key in execution_index:
                    original = execution_index[execution_key]
                    alias = {'run_id': run_id, 'api_job_id': job['id'], 'run_attempt': job.get('run_attempt'),
                             'canonical_api_job_id': original['api_job_id'], 'name': name,
                             'reported_elapsed_seconds': elapsed,
                             'reason': 'Inherited completed execution has identical name, start/end, runner, commit, conclusion and step timing/content; no new execution.'}
                    inherited_api_aliases.append(alias)
                    original['inherited_api_job_aliases'].append(alias)
                    continue
            record = {'run_id': run_id, 'api_job_id': job['id'], 'run_attempt': job.get('run_attempt', metadata.get('run_attempt')),
                             'name': name, 'variant': variant, 'allocation_category': category,
                             'component': component, 'stage': stage,
                             'status': job['status'], 'conclusion': job.get('conclusion'),
                             'created_utc_api': job.get('created_at'), 'queue_seconds_api': queue_seconds,
                             'started_utc_api': job.get('started_at'), 'completed_utc_api': job.get('completed_at'),
                             'runner_job_elapsed_seconds': elapsed,
                             'reported_job_timestamp_span_seconds': reported_span,
                             'runner_allocated': runner_allocated,
                             'excluded_from_runner_cost_reason': None if runner_allocated else 'No runner ID/name and no steps; cancelled/queued timestamp span is not allocated runner time',
                             'inherited_api_job_aliases': [],
                             'status_history': metadata.get('job_status_history', {}).get(str(job['id']), []),
                             'note': 'Allocated runner-job elapsed time includes setup, command execution and artifact transfer. Incomplete or never-allocated jobs have no measured runner duration; raw timestamp spans are separate.'}
            api_jobs.append(record)
            if execution_key is not None:
                execution_index[execution_key] = record
        all_complete = bool(jobs) and len(completed) == len(jobs)
        complete_span = ((max(timestamp(j['completed_at']) for j in completed) -
                          min(timestamp(j['started_at']) for j in completed)).total_seconds()) if all_complete else None
        workflows.append({'run_id': run_id, 'role': role, 'stage': stage, 'run_url': 'https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/' + run_id,
                          'git_sha': plan.get('git_sha', metadata.get('git_sha')), 'last_observed_utc': metadata.get('observed_utc'),
                          'jobs_complete': len(completed), 'jobs_observed': len(jobs), 'all_observed_jobs_complete': all_complete,
                          'wall_from_first_job_start_to_last_completion_seconds': complete_span,
                          'wall_scope': 'Per-run elapsed span, including gaps between jobs. Does not include research/authoring or initial workflow queue. A run with unobserved future jobs may still grow.'})

    groups = defaultdict(list)
    for row in records:
        groups[(row['allocation_category'], row['stage'], tuple(row['dimensions']), row['samples'])].append(row)
    command_totals = []
    for key, rows in sorted(groups.items(), key=lambda x: str(x[0])):
        clean = [r for r in rows if not r['measurement_conflict']]
        command_totals.append({'allocation_category': key[0], 'stage': key[1], 'dimensions': list(key[2]), 'samples': key[3],
                               'unique_receipts': len(clean), 'conflicted_receipts_excluded': len(rows) - len(clean),
                               'metrics': {field: numeric_summary(clean, field, 'max' if field == 'peak_child_rss_kib' else 'sum') for field in
                                           ('command_wall_seconds', 'asset_preparation_seconds', 'child_cpu_user_seconds',
                                            'child_cpu_system_seconds', 'peak_child_rss_kib', 'frame_render_seconds', 'frame_count',
                                            'beauty_frame_count', 'depth_auxiliary_frame_count')},
                               'aggregation_note': 'Command times are summed compute activity, not elapsed project wall time. Asset prep and frame render time are components of command wall. Peak RSS is maximum, not summed.'})
    runner_groups = defaultdict(list)
    for row in api_jobs:
        runner_groups[(row['allocation_category'], row['stage'])].append(row)
    runner_totals = [{'allocation_category': key[0], 'stage': key[1],
                      'runner_job_elapsed_seconds': numeric_summary(rows, 'runner_job_elapsed_seconds'),
                      'note': 'Sum of completed runner-job elapsed seconds. Do not add command totals to this value.'}
                     for key, rows in sorted(runner_groups.items())]
    runner_component_groups = defaultdict(list)
    for row in api_jobs:
        runner_component_groups[(row['allocation_category'], row['stage'], row['component'])].append(row)
    runner_component_totals = [
        {'allocation_category': key[0], 'stage': key[1], 'component': key[2],
         'runner_job_elapsed_seconds': numeric_summary(rows, 'runner_job_elapsed_seconds'),
         'note': 'Breakdown of runner_totals; do not add this value to aggregate runner totals or command receipts.'}
        for key, rows in sorted(runner_component_groups.items())]
    experiments = {}
    experiment_paths = (list(qa_root.rglob('renderer_benchmark.json')) +
                        list(qa_root.rglob('renderer_benchmark_observation.json')) + list(additional_receipts))
    default_canary = qa_root.parent / 'infra/canary_download/canary_output/receipt.json'
    if default_canary.exists():
        experiment_paths.append(default_canary)
    for path in experiment_paths:
        value = read_json(path, errors)
        if not isinstance(value, dict):
            continue
        run_id = str(value.get('run_id', ''))
        if not run_id and (path.parent / 'receipt.json').exists():
            wrapper = read_json(path.parent / 'receipt.json', errors)
            run_id = str(wrapper.get('run_id', '')) if isinstance(wrapper, dict) else ''
        role = api_runs.get(run_id, {}).get('role')
        if role not in ('canary', 'renderer_benchmark'):
            continue
        operations = value.get('renders', value.get('results', []))
        if not isinstance(operations, list):
            continue
        key = (run_id, role, value.get('builder_sha256', value.get('git_sha', 'unrecorded')))
        item = {'run_id': run_id, 'role': role, 'allocation_category': 'common_' + role,
                'source_receipt': str(path), 'source_receipt_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'builder_sha256': value.get('builder_sha256'), 'git_sha': value.get('git_sha'),
                'complete': value.get('complete'), 'comparison_limit': value.get('comparison_limit'),
                'blender': value.get('blender'), 'cpu_count': value.get('cpu_count'),
                'scene_construction_seconds': value.get('build_seconds', value.get('setup_seconds')),
                'render_operations': operations,
                'sum_observed_render_seconds': sum(r['seconds'] for r in operations if isinstance(r.get('seconds'), (int, float))),
                'geometry_and_material_edits_between_engines': value.get('geometry_and_material_edits_between_engines'),
                'accounting_note': 'Informational breakdown of an already counted common runner/command. Never add these seconds to runner-job cost.'}
        if key not in experiments or len(operations) > len(experiments[key]['render_operations']):
            experiments[key] = item
    cancelled_observations = []
    for path in qa_root.rglob('NATIVE_CANCELLED_CHECKPOINT_COVERAGE.json'):
        value = read_json(path, errors)
        if not isinstance(value, dict) or str(value.get('run_id')) not in api_runs:
            continue
        for variant, observed in value.get('variants', {}).items():
            cancelled_observations.append({'run_id': str(value['run_id']), 'variant': variant,
                'source_id': observed['source_id'], 'evidence_path': str(path),
                'readable_native_frames': observed['readable_frame_count'],
                'original_receipt_validated_frames': observed['receipt_validated_frame_count'],
                'additional_readable_pngs_without_completed_receipts': observed['additional_readable_png_count'],
                'reported_completed_frame_seconds_including_cancelled_jobs': observed['reported_frame_seconds'],
                'reported_frame_timing_count': observed['reported_frame_timing_count'],
                'visual_approval': False,
                'accounting_note': 'Observed per-frame render timings are a partial breakdown of already-counted runner jobs, not additional cost. Cancelled in-progress frames, setup and upload are not included. Missing command CPU/RSS receipts remain unavailable.'})
    return {'schema': 1, 'generated_utc': datetime.now(timezone.utc).isoformat(), 'status': 'MEASURED_PARTIAL_LEDGER_NOT_FINAL_COST_CLAIM',
            'definitions': {'receipt_deduplication': ['run_id', 'run_attempt', 'variant_job_id', 'source_id'],
                            'common_costs': 'Canary, renderer comparison experiments, workflow planning and assembly are accounted separately from V1/V2 production commands.',
                            'asset_preparation_jobs': 'prepare_assets (V1)/(V2) cache warmup jobs are charged to the corresponding variant with component asset_preparation. API job wall time is counted once; component totals are a breakdown, not extra cost.',
                            'github_failed_retry_aliases': 'GitHub may reissue inherited successful jobs under new API IDs and attempt numbers. Completed entries with identical run, name, start/end, runner, commit, conclusion and steps describe one execution; aliases are retained but excluded from cost totals.',
                            'independent_variants': 'All method-specific failed/probe/preview/final work remains charged to its method; no selective removal of inconvenient runs.',
                            'parallelism': 'Summed runner/command times are resource consumption. Per-workflow elapsed spans are separate. Project elapsed wall time is unavailable without a task-start/end telemetry record.'},
            'unavailable_telemetry': {'token_count': None, 'credit_consumption': None, 'billed_github_minutes': None,
                                      'monetary_charge': None, 'asset_search_authoring_seconds': None,
                                      'code_authoring_seconds': None, 'total_project_elapsed_wall_seconds': None,
                                      'reason': 'No corresponding metered source was provided. No values inferred from output length or job durations.'},
            'command_receipts': records, 'command_totals': command_totals,
            'common_experiment_breakdowns': list(experiments.values()),
            'cancelled_output_observations': cancelled_observations,
            'github_runner_jobs': api_jobs, 'runner_totals': runner_totals,
            'github_inherited_api_aliases_excluded': inherited_api_aliases,
            'runner_component_totals': runner_component_totals, 'workflow_elapsed': workflows,
            'duplicate_receipt_copies_excluded': sum(len(x) - 1 for x in duplicates.values()),
            'conflicting_receipts': conflicts, 'rejected_unproven_receipts': rejected, 'read_errors': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qa-root', type=Path, default=Path('qa'))
    parser.add_argument('--out', type=Path, default=Path('qa/cost_ledger.json'))
    parser.add_argument('--additional-receipt', action='append', type=Path, default=[])
    args = parser.parse_args()
    report = load_ledger(args.qa_root, args.additional_receipt)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({'output': str(args.out), 'unique_command_receipts': len(report['command_receipts']),
                      'duplicate_copies_excluded': report['duplicate_receipt_copies_excluded'],
                      'api_jobs': len(report['github_runner_jobs']), 'conflicts': len(report['conflicting_receipts']),
                      'read_errors': len(report['read_errors'])}, indent=2))


if __name__ == '__main__':
    main()
