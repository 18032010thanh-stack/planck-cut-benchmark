"""Verify downloaded S515 artifact/receipt bindings without Blender or rendering."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.video01 import departure_contour_candidate_r15 as FIT


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence-root', type=Path, default=REPO.parent/'evidence/r13s')
    args = parser.parse_args(); base = args.evidence_root
    suffix = '49261551868-1-v01-007-000515-000515'
    receipts = base/('car-receipts-'+suffix)
    frame_path = base/('car-frames-'+suffix)/'frame_000515.png'
    plan_path = base/('car-direct-plan-'+suffix)/'car_render_plan.json'
    records = json.loads((receipts/'frame_records.json').read_text())
    if len(records) != 1:
        raise RuntimeError('Expected exactly one static S515 record')
    record = records[0]; meta = record['builder_metadata']; joint = meta['s23_joint_native_candidate']
    job = json.loads((receipts/'job_receipt.json').read_text())
    plan = json.loads(plan_path.read_text())
    binding = json.loads((receipts/'noble_runtime_binding.json').read_text())
    runtime = json.loads((receipts/'noble_runtime.json').read_text())
    checks = {}
    checks['source_run_plan_identity'] = (job['git_sha'] == plan['git_sha'] == record['source']['git_sha'] ==
        binding['git_sha'] == '93a4b46468901eb02efbdb79498ad7e7a9a92ae0' and
        job['run_id'] == binding['run_id'] == '49261551868' and
        job['plan_id'] == plan['plan_id'] == record['source']['plan_id'] == binding['plan_id'])
    checks['runtime_binds_exact_receipts'] = (binding['frame_records_sha256'] == sha(receipts/'frame_records.json') and
        binding['job_receipt_sha256'] == sha(receipts/'job_receipt.json') and
        binding['runtime_sha256'] == sha(receipts/'noble_runtime.json'))
    checks['PNG_hash_size'] = (sha(frame_path) == record['sha256'] == job['frames'][0]['sha256'] and
                               frame_path.stat().st_size == record['bytes'] == job['frames'][0]['bytes'])
    with Image.open(frame_path) as im:
        dimensions = im.size; mode = im.mode; im.verify()
    checks['PNG_decode_and_quality'] = (dimensions == (720, 1280) and mode == 'RGB' and
        record['samples'] == 32 and record['fps'] == 24 and record['engine'] == 'CYCLES' and record['device'] == 'CPU')
    artifacts = []
    for identifier in (16743175856, 16741789170, 16741634413):
        proof = json.loads((base/('VERIFIED_ARTIFACT_'+str(identifier)+'.json')).read_text())
        if not proof.get('size_sha256_crc_verified'):
            raise RuntimeError('Artifact SHA/CRC proof missing')
        archive = base/(proof['name']+'.zip')
        if sha(archive) != proof['sha'] or archive.stat().st_size != proof['size']:
            raise RuntimeError('Verified ZIP changed locally')
        artifacts.append(proof)
    checks['three_artifact_archives_bound'] = len(artifacts) == 3
    checks['frozen_R15_payload_and_evaluator'] = (joint['candidate_payload_sha256'] == FIT.CANDIDATE_SHA256 and
                                               joint['candidate_evaluator_sha256'] == sha(FIT.__file__))
    checks['actual_save_reopen_joint_witness'] = (meta['s23_joint_native_persistence']['save_reopen_native_witness_pass'] is True and
        meta['s23_joint_native_persistence']['matrix_max_error'] == 0 and
        record['scene_snapshot']['status'] == 'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF' and
        record['scene_snapshot']['sha256'] == job['scene_files'][0]['sha256'])
    damper = meta['rear_damper_partition_persistence']
    checks['actual_evaluated_damper_partitions'] = (damper['verification'] == 'ACTUAL_EVALUATED_NATIVE_MASK_PARTITIONS' and
        damper['source_data_hashes_match'] and damper['source_faces_covered_exactly_once'] and
        damper['front_normal_max_vector_error'] == 0 and damper['normal_vector_tolerance_unchanged'] == .0001 and
        set(damper['partitions']) == {'front_pair', 'rear_left', 'rear_right'} and
        all(p['position_max_error_m'] == p['normal_max_vector_error'] == p['uv_max_error'] == 0 and
            p['source_faces_covered_once'] and p['source_smooth_flags_unchanged'] for p in damper['partitions'].values()))
    resources = record['scene_snapshot']
    checks['packed_resources_reopen'] = (not resources['resources_after_reopen']['unpacked_external_resources'] and
        resources['generated_image_reopen']['status'] == 'EXACT_GENERATED_IMAGE_REOPEN_PASS')
    support = joint['native_current_road_measurement']
    wheel_rows = [dict(kind=kind, wheel=name, **row) for kind, wheels in support['wheel_records'].items() for name, row in wheels.items()]
    checks['actual_current_twelve_wheels_road_box_support'] = (len(wheel_rows) == 12 and support['all_native_tires_supported'] and
        all(row['native_support_pass'] and abs(row['support_gap_m']) < .007 for row in wheel_rows))
    camera = np.array(joint['native_witness']['Reference camera']['matrix_world']).reshape(4, 4)
    inverse = np.linalg.inv(camera); focal = meta['camera']['lens_mm']*1920/36
    def project(point):
        q = inverse@np.r_[point[:3], 1.]
        return np.array((540+focal*q[0]/-q[2], 960-focal*q[1]/-q[2]))
    rear = support['wheel_records']['ego']['rear_right']
    matrix = np.array(joint['native_witness'][rear['pivot']]['matrix_world']).reshape(4, 4)
    rear_cap = project(matrix@np.array((-.1025, 0, 0, 1.)))
    front = support['wheel_records']['ego']['front_right']
    front_ground = project((*front['hub_world_m'][:2], 0.))
    observations = json.loads((Path(__file__).parent/'CONTOUR_POSE_SCENE_SINGLE_SOLVE_R15.json').read_text())['observations']
    selected = [row for row in observations if row['frame'] == 515]
    pure_rear = next(row['predicted'] for row in selected if row['name'] == 'rear_right_cap')
    pure_front = next(row['predicted'] for row in selected if row['name'] == 'front_right_ground_region')
    checks['native_semantic_projection_matches_frozen_solve'] = max(
        abs(rear_cap-np.array(pure_rear)).max(), abs(front_ground-np.array(pure_front)).max()) < .001
    checks['static_only_no_history_or_visual_acceptance'] = (meta['pose_diagnostic_only'] and joint['world_registration'] == 'UNREGISTERED'
        and not joint['motion_pass'] and not joint['visual_pass'] and
        set(meta['s23_joint_diagnostic_build']['excluded_builders']) == {'legacy_s23_puff_streams', 'refine_departure_smoke', 'build_departure_tire_deposits'}
        and not any(key in meta for key in ('departure_smoke_refinement', 'departure_contact_history', 's23_physical_clock_native')))
    checks = {key: bool(value) for key, value in checks.items()}
    report = {'schema': 'V01_R15_S515_ACTUAL_NATIVE_REVIEW_01', 'checks': checks, 'technical_checks_pass': all(checks.values()),
        'run_url': 'https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49261551868',
        'job_id': 151556536791, 'source_commit': job['git_sha'], 'plan_id': job['plan_id'], 'artifacts': artifacts,
        'frame': {'zero_based': 515, 'seconds': 515/24, 'file_sha256': sha(frame_path), 'bytes': frame_path.stat().st_size,
                  'width': 720, 'height': 1280, 'samples': 32, 'fps': 24, 'render_seconds': record['render_seconds'],
                  'receipt_sha256': sha(receipts/'frame_records.json'), 'job_receipt_sha256': sha(receipts/'job_receipt.json')},
        'reference': {'video_sha256': meta['reference_sha256'],
            'exact_source515_png_sha256': '251ee83e501cdae1f28472a7ff3b1319f88519f28c0315619aaa4c5485f0cbee'},
        'saved_scene_receipt': {key: resources[key] for key in ('file', 'sha256', 'bytes', 'state_sha256', 'status')},
        'saved_scene_archive_not_downloaded_or_locally_opened': True,
        'actual_reopen_basis': 'Verified downloaded native driver calls open_mainfile before both persistence verifiers and before beauty; published metadata binds to those executed checks.',
        'native_driver_sha256': sha(receipts/'blender_driver.py'),
        'damper_reopen': damper, 'joint_reopen': meta['s23_joint_native_persistence'],
        'actual_current_road_only_wheel_support': wheel_rows,
        'current_support_gap_m_min_max': [min(row['support_gap_m'] for row in wheel_rows), max(row['support_gap_m'] for row in wheel_rows)],
        'current_support_does_not_test_higher_curb_or_history': True,
        'native_rear_right_cap_px1080': rear_cap.tolist(), 'source_rear_right_cap_px1080': [754, 1117],
        'rear_cap_source_bound_px': 8, 'rear_cap_residual_px': (rear_cap-[754, 1117]).tolist(),
        'native_front_right_ground_px1080': front_ground.tolist(), 'source_front_tread_region_px1080': [914, 1121, 960, 1134],
        'selected_frozen_source_residuals': selected,
        'visual_review': {
            'viewed': ['actual S515 PNG', 'same-frame source/F/S full image', 'same-frame source/F/S car crop', 'source/old F500 context'],
            'improvement': ['R15 rear track/pose and front tread framing are closer than old F515.',
                'Van and Yaris appear much nearer their observed image locations than old motion.',
                'Native damper normal failure is resolved through real Mask partitions with unchanged tolerance.'],
            'open': ['Rear cap remains about31px too far right at1080px source scale, beyond8px bound.',
                'Paint, rear glass, rear lamp pattern and visible fender shape still differ.',
                'Upper facade/window density and alignment, old palm feet/row, wall surface and pole placement remain wrong.',
                'Old near curb has a conspicuous dark stripe; road surface/shadow structure differs from source.',
                'Smoke/deposits are intentionally excluded in this static candidate and cannot be graded from this image.'],
            'F500_context_is_old_production_only_not_R15_static_evidence': True},
        'raw_mesh_bbox_caveat': 'hero_native_mesh_proof reads object.data without evaluated Mask modifiers. Its negative z bound is not an evaluated visible-body collision proof.',
        'new_ground_candidate_was_not_active': True, 'physical_clock_was_not_active': True,
        'full_body_collision_pass': False, 'motion_pass': False, 'visual_pass': False,
        'next_scope': 'One separate static ground515 canary with before-beauty and actual-reopen highest-surface witness; early503..508 curb conflict remains open.'}
    path = Path(__file__).parent/'S515_R15_ACTUAL_NATIVE_REVIEW.json'
    path.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'checks': checks, 'rear_cap_residual_px': report['rear_cap_residual_px'],
                      'current_support_gap_m_min_max': report['current_support_gap_m_min_max'], 'report_sha256': sha(path)}, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
