"""Refresh exact, selected ordinary frame provenance; never grant acceptance.

Existing immutable plans, successful runtime bindings and actual PNG bytes
are checked locally. GitHub Blender is not invoked. This builder keeps failed
partial output visible but ineligible for the strict review assembler.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
EVIDENCE = ROOT.parent/'evidence'
sys.path.insert(0, str(ROOT/'car_references/infra'))
import assemble_environment_review as assembly
from assemble_github_v01 import verify_runtime_binding
from character_activation import verify_assembly_actor_mode

TARGET = 'ca6c264dac2ad4f7382d529b49b3cec3908c8308'
REVIEW = ROOT/'car_references/qa/stage2_20261214'
GROUPS = {
    'AF': ([(0, 141)], ['AF_S01_AND_OPENING_CUTS_REVIEW.json', 'AF_S02_COMPLETE_REVIEW.json', 'AF_S03_COMPLETE_REVIEW.json', 'AF_S04_COMPLETE_REVIEW.json', 'AF_S05_CONTINUOUS_REVIEW.json', 'AF_S06_COMPLETE_REVIEW.json', 'AF_S07_COMPLETE_REVIEW.json']),
    'AL': ([(152, 187), (247, 292)], ['AL_S08_POST_TRANSITION_COMPLETE_REVIEW.json', 'AL_S13_S15_FULL_247_292_MOTION_REVIEW.json']),
    'AM': ([(293, 334), (500, 533)], ['AM_S16_FULL_293_334_MOTION_REVIEW.json', 'AM_S23_FULL500_533_ACTUAL_REVIEW.json']),
    'AO': ([(335, 382), (423, 499)], ['AO_S17_S18_FULL335_382_ACTUAL_REVIEW.json', 'AO_S20_FULL423_455_ACTUAL_REVIEW.json', 'AO_S21_S22_FULL456_499_ACTUAL_REVIEW.json']),
    'AS': ([(401, 401), (410, 410), (422, 422)], ['AX_AS_CASH401_422_FULL_ACTUAL_REVIEW.json', 'AS_S19_NATIVE_PROOF_SCOPE.json']),
    'AU': ([(188, 246)], ['AU_S09_S12_FULL188_246_ACTUAL_REVIEW.json']),
    'AX': ([(142, 151), (402, 409), (411, 421)], ['AX_UV139_152_FULL_ACTUAL_REVIEW.json', 'AX_AS_CASH401_422_FULL_ACTUAL_REVIEW.json']),
    'AZ': ([(383, 400)], ['AZ_CURRENCY_FULL383_400_ACTUAL_REVIEW.json']),
    'BA': ([(534, 622)], []),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def pin(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}


def git_bytes(commit, path):
    return subprocess.check_output(['git', 'show', commit+':'+path], cwd=ROOT)


def intervals(values):
    result = []
    for value in sorted(values):
        if result and result[-1][1]+1 == value:
            result[-1][1] = value
        else:
            result.append([value, value])
    return result


def png_path(folder, receipt, row):
    name = f"car-frames-{receipt['run_id']}-{receipt['run_attempt']}-{receipt['id']}"
    candidates = sorted(p for p in folder.rglob(row['file']) if p.parent.name == name)
    if not candidates:
        raise ValueError('Missing selected actual native PNG: '+name+'/'+row['file'])
    for path in candidates:
        raw = path.read_bytes()
        if (hashlib.sha256(raw).hexdigest() != row['sha256'] or len(raw) != row['bytes']
                or raw[:8] != b'\x89PNG\r\n\x1a\n'
                or struct.unpack('>II', raw[16:24]) != (row['width'], row['height'])):
            raise ValueError('Selected native PNG bytes/profile changed: '+str(path))
    return str(candidates[0].relative_to(ROOT.parent))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', default=TARGET)
    args = parser.parse_args()
    paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', args.target], cwd=ROOT, text=True).splitlines()
    target = {p: hashlib.sha256(git_bytes(args.target, p)).hexdigest()
              for p in paths if assembly.dependency_path(p)}
    index = read(HERE/'ARTIFACT_INDEX.json')
    evidence = [ROOT/'car_references/qa/environment_reuse_r01'/name for name in (
        'BA_SOURCE_APPLICABILITY_REVIEW.json', 'BA_SOURCE_APPLICABILITY_EXTENSION_534.json',
        'BC_SOURCE_IMPACT_ADDENDUM.json')]
    evidence.append(HERE/'BD_SOURCE_IMPACT_SCOPE.json')
    source_reviews = [pin(p) for p in evidence]
    selected, partial, source_groups, jobs = {}, [], [], []
    timing_rows = []
    assets = set()
    for label, (ranges, reviews) in GROUPS.items():
        folder = EVIDENCE/label
        plan_path = next(iter(sorted(folder.rglob('car_render_plan.json'))))
        plan = read(plan_path); identity = dict(plan); plan_id = identity.pop('plan_id')
        if assembly.canonical_hash(identity) != plan_id:
            raise ValueError('Original plan identity failed: '+label)
        allowed = {f for a, b in ranges for f in range(a, b+1)}
        request = plan['request']; verify_assembly_actor_mode(plan, 'environment')
        if (request['stage'] not in ('env_canary', 'env_motion', 'env_full')
                or request.get('audit_mode') or request.get('native_shot_overrides')
                or any(allowed.intersection(value) for key, value in request.items()
                       if (key.endswith('_diagnostic_frames') or key == 'component_probe_frames') and value)):
            raise ValueError('Selected ordinary scope contains a diagnostic/audit/probe: '+label)
        native = assembly.dependency_catalog(plan)
        selected_jobs, direct_pins, group_frames = [], set(), []
        planned = {row['id']: row for row in plan['jobs']}
        group_artifacts = index['groups'][label]
        artifact_by_name = {a['name']: a for a in group_artifacts['artifacts']}
        for receipt_path in sorted(folder.rglob('job_receipt.json')):
            if not receipt_path.parent.name.startswith('car-receipts-'):
                continue
            receipt = read(receipt_path)
            chosen = allowed.intersection(receipt.get('expected_frames', []))
            if not chosen:
                continue
            records_path = receipt_path.with_name('frame_records.json')
            records = {row['frame_zero_based']: row for row in read(records_path)}
            if receipt['status'] != 'TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED':
                for frame in sorted(chosen.intersection(records)):
                    row = records[frame]
                    partial.append({'frame': frame, 'source_group': label,
                        'job_id': receipt['id'], 'run_id': str(receipt['run_id']),
                        'file': row['file'], 'sha256': row['sha256'], 'bytes': row['bytes'],
                        'local_png': png_path(folder, receipt, row),
                        'status': 'PRESERVED_FAILED_JOB_IMAGE_NOT_ASSEMBLY_ELIGIBLE',
                        'outer_job_status': receipt['status'],
                        'actual_individual_scene_save_reopen': row.get('scene_snapshot') is not None,
                        'native_individual_snapshot_sha256': (row.get('scene_snapshot') or {}).get('sha256'),
                        'visual_status': 'CONFIRMED_SOURCE_FRAGMENT_ONSET_P1' if 564 <= frame <= 566 else 'UNREVIEWED',
                        'job_receipt_sha256': sha(receipt_path), 'frame_records_sha256': sha(records_path)})
                continue
            if receipt['plan_id'] != plan_id or receipt['git_sha'] != plan['git_sha']:
                raise ValueError('Wrong immutable receipt producer: '+label)
            direct = read(receipt_path.with_name('direct_plan.json'))
            direct_pins.add((direct['request_sha256'], direct['workflow_sha256']))
            native_job = planned[receipt['id']]
            verified = verify_runtime_binding(receipt_path.parent, plan, plan_path,
                receipt['run_id'], receipt['run_attempt'], native_job,
                direct['request_sha256'], direct['workflow_sha256'])
            selected_jobs.append(receipt['id'])
            summary = {row['frame_zero_based']: row for row in receipt['frames']}
            for frame in sorted(chosen):
                full = records[frame]; row = summary[frame]
                entry = {'frame': frame, 'source_group': label, 'job_id': receipt['id'],
                    'run_id': str(receipt['run_id']), 'run_attempt': int(receipt['run_attempt']),
                    'git_sha': plan['git_sha'], 'plan_id': plan_id,
                    **{key: row[key] for key in ('file', 'sha256', 'bytes', 'width', 'height', 'samples', 'fps')}}
                assembly.verify_selected_record(entry, full, row, plan, native_job)
                if (entry['width'], entry['height'], entry['samples'], entry['fps']) != (720, 1280, 32, 24):
                    raise ValueError('Mixed native review profile')
                if frame in selected:
                    raise ValueError('Duplicate selected ordinary frame')
                entry.update({'local_png': png_path(folder, receipt, entry),
                    'actual_individual_scene_save_reopen': full.get('scene_snapshot') is not None,
                    'native_individual_snapshot_sha256': (full.get('scene_snapshot') or {}).get('sha256'),
                    'technical_status': 'ORIGINAL_SUCCESSFUL_RUNTIME_AND_PNG_VERIFIED',
                    'visual_status': 'SCOPED_ACTUAL_REVIEW_COMPLETE' if label != 'BA' else 'ACTUAL_SEQUENCE_REVIEW_PENDING',
                    'actual_review_group': label,
                    'individual_scene_reopen_is_not_inferred_from_resource_checks': True})
                selected[frame] = entry; group_frames.append(frame)
                timing_rows.append({'frame': frame, 'source_group': label, 'job_id': receipt['id'],
                    'run_id': str(receipt['run_id']), 'shot': full['shot'],
                    'total_seconds': full['total_seconds'], 'beauty_render_seconds': full['render_seconds'],
                    'actual_individual_scene_save_reopen': full.get('scene_snapshot') is not None,
                    'source_frame_records_sha256': sha(records_path),
                    'profile': {'width': 720, 'height': 1280, 'samples': 32},
                    'actors_present': False})
            jobs.append({'source_group': label, **verified, 'selected_frames': sorted(chosen),
                'local_receipt_directory': str(receipt_path.parent.relative_to(ROOT.parent)),
                'job_wall_seconds': receipt.get('wall_seconds')})
        if label != 'BA' and set(group_frames) != allowed:
            raise ValueError('Missing existing reviewed scope: '+label)
        if not group_frames:
            continue
        if len(direct_pins) != 1:
            raise ValueError('Ambiguous original request/workflow digest')
        request_sha, workflow_sha = next(iter(direct_pins))
        artifact_rows = []
        for job_id in sorted(set(selected_jobs)):
            for kind in ('direct-plan', 'receipts', 'frames'):
                name = f"car-{kind}-{group_artifacts['run_id']}-1-{job_id}"
                row = artifact_by_name.get(name)
                if row is None or row['expired'] or row['head_sha'] != plan['git_sha']:
                    raise ValueError('Missing, expired or wrong-source public native artifact: '+name)
                artifact_rows.append({key: row[key] for key in ('id', 'name', 'digest', 'size_in_bytes', 'expires_at')})
        source_groups.append({'id': label, 'run_id': group_artifacts['run_id'], 'run_attempt': 1,
            'git_sha': plan['git_sha'], 'plan_id': plan_id, 'plan_file_sha256': sha(plan_path),
            'request_sha256': request_sha, 'workflow_sha256': workflow_sha,
            'selected_frames': sorted(group_frames), 'artifacts': artifact_rows,
            'source_equivalence': {'status': 'SOURCE_EVIDENCE_PREPARED_NOT_ASSEMBLY_ADMISSION',
                'selected_frames': sorted(group_frames), 'target_catalog_sha256': assembly.canonical_hash(target),
                'native_catalog_sha256': assembly.canonical_hash(native),
                'module_deltas': assembly.source_delta(native, target), 'review_files': source_reviews,
                'rationale': 'Exact selected ordinary source families have immutable producer receipts and frame-scoped applicability audits. Diagnostic frames elsewhere in AS/AX plans are excluded individually. BA remaining current sequence and complete integration review are still open.'},
            'actual_review_files': [pin(REVIEW/name) for name in reviews]})
        assets.add((plan['asset_manifest_sha256'], plan['asset_cache_key']))
        print(label, len(group_frames), 'verified ordinary frames', flush=True)
    if len(assets) != 1:
        raise ValueError('Selected native asset/converter identities differ')
    asset_manifest, cache = next(iter(assets))
    missing = sorted(set(range(623))-set(selected))
    reviewed = [f for f, row in selected.items() if row['visual_status'] == 'SCOPED_ACTUAL_REVIEW_COMPLETE']
    planned_group = {f: label for label, (ranges, _) in GROUPS.items() for a, b in ranges for f in range(a, b+1)}
    candidate = {'schema': assembly.SCHEMA, 'status': 'INCOMPLETE_INTEGRATION_PREPARED_NO_ASSEMBLY_ADMISSION',
        'kind': 'ENVIRONMENT_REVIEW_ONLY', 'repository': index['repository'],
        'reference_sha256': assembly.REFERENCE_SHA256, 'target_source_commit': args.target,
        'frame_count': 623, 'fps': 24, 'profile': {'width': 720, 'height': 1280, 'samples': 32},
        'target_source_hashes': target, 'asset_binding': {'asset_manifest_sha256': asset_manifest, 'asset_cache_key': cache},
        'source_groups': source_groups, 'frame_sources': [selected[f] for f in sorted(selected)],
        'missing_frames': missing, 'final_video_pass': False, 'environment_gate_pass': False,
        'remaining_visual_issues': ['S24 fragment onset564–566 confirmedP1', 'S24 door571/576 held-out differences',
                                   'Full S24 current source/native continuous review pending', 'Retained per-shot P2 differences']}
    inventory = {'schema': 'V01_FRAME_SELECTED_ENVIRONMENT_INVENTORY_R02',
        'status': 'EXACT_PARTIAL_CURRENT_SELECTION_NO_ENVIRONMENT_GATE',
        'target_source_commit': args.target, 'reference_sha256': assembly.REFERENCE_SHA256,
        'frame_count': 623, 'profile': candidate['profile'], 'fps': 24,
        'eligible_native_count': len(selected), 'eligible_intervals': intervals(selected),
        'actually_scoped_reviewed_count': len(reviewed), 'actually_scoped_reviewed_intervals': intervals(reviewed),
        'technical_ready_but_actual_review_pending': intervals(set(selected)-set(reviewed)),
        'missing_or_replaced_intervals': intervals(missing),
        'preserved_failed_job_images_not_eligible': partial,
        'all_absolute_frame_slots': [selected.get(f, {'frame': f, 'planned_source_group': planned_group[f],
            'technical_status': 'MISSING_ELIGIBLE_SUCCESSFUL_NATIVE_RECEIPT',
            'visual_status': 'PENDING_OR_KNOWN_FRAGMENT_P1' if 564 <= f <= 573 else 'ACTUAL_SEQUENCE_REVIEW_PENDING'}) for f in range(623)],
        'native_jobs': jobs, 'source_equivalence_reviews': source_reviews,
        'actual_review_groups': {group['id']: group['actual_review_files'] for group in source_groups},
        'artifact_index': pin(HERE/'ARTIFACT_INDEX.json'),
        'actual_individual_scene_save_reopen_count': sum(row['actual_individual_scene_save_reopen'] for row in selected.values()),
        'no_reopen_fabricated_for_null_scene_snapshot': True,
        'diagnostic_pixels_admitted': False, 'historical_M188_246_excluded': True,
        'old_AO_cash401_422_excluded': True, 'retained_AS_cash401_410_422': True,
        'full623_native_sequence_assembled': False, 'full623_actual_reviewed': False,
        'environment_gate_pass': False, 'final_video_pass': False}
    for name, data in (('INACTIVE_INTEGRATION_CANDIDATE.json', candidate), ('CURRENT_INVENTORY.json', inventory),
                       ('NATIVE_720_FRAME_TIMINGS.json', {'schema': 'V01_OBSERVED_ORDINARY_720_TIMINGS_R02',
                        'not_actor_or_1080_runtime_measurements': True,
                        'total_seconds_scope': 'native build + FX/captures + beauty + scene save/reopen + local finishing; excludes runner queue/install/upload',
                        'frame_records': sorted(timing_rows, key=lambda r: r['frame'])})):
        (HERE/name).write_text(json.dumps(data, indent=2, sort_keys=True)+'\n')
    try:
        assembly.validate_manifest(candidate, check_checkout=False)
    except ValueError:
        pass
    else:
        raise AssertionError('Incomplete current inventory was accidentally admitted')
    print(json.dumps({'eligible': len(selected), 'reviewed': len(reviewed), 'missing': intervals(missing),
                      'failed_partial_preserved': len(partial), 'incomplete_manifest_rejected': True}))


if __name__ == '__main__':
    main()
