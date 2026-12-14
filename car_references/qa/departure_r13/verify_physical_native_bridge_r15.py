"""Pure contract/field/patch proof for the inactive F515 bridge; no Blender."""
from pathlib import Path
import argparse
import ast
import copy
import hashlib
import json
import math
import re
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from car_references.video01 import departure_physical_native_r15 as N
from car_references.video01 import departure_physical_native_history_r15 as H
from car_references.video01 import departure_physical_native_smoke_r15 as V
from car_references.video01 import departure_physical_clock_r15 as C
from car_references.video01 import departure_physical_smoke_r15 as S


def rejects(call):
    try:
        call()
    except (ValueError, RuntimeError):
        return True
    raise AssertionError('Invalid diagnostic contract was accepted')


def load_functions(path, names, extra):
    tree = ast.parse(path.read_text(), filename=str(path))
    tree.body = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names]
    scope = dict(extra)
    exec(compile(tree, str(path), 'exec'), scope)
    return scope


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--integration-snapshot-directory', required=True)
    args = parser.parse_args()
    snapshot = Path(args.integration_snapshot_directory).resolve()
    sources = N.source_contract()
    checks = {'all_12_frozen_dependency_hashes_unchanged': len(N.FROZEN) == 12}
    correct = {N.BUILD_KEY: N.prebuild_contract(515), 'shot_id': 'V01_S23', 'frame': 515}
    N.validate_prebuild(correct, 515)
    negatives = []
    for value in (500, 512, 525, 533, True, float('nan')):
        negatives.append({'kind': 'native_frame_scope', 'value': str(value),
                          'rejected': rejects(lambda v=value: N.prebuild_contract(v))})
    for key in ('s23_joint_diagnostic_build', 's23_static_diagnostic_build', 'departure_contact_history', 'departure_smoke_refinement'):
        changed = copy.deepcopy(correct)
        changed[key] = {}
        negatives.append({'kind': 'mixed_prebuild_or_history', 'value': key,
                          'rejected': rejects(lambda d=changed: N.validate_prebuild(d, 515))})
    changed = copy.deepcopy(correct)
    changed[N.BUILD_KEY]['common_physical_clock_sha256'] = '0'*64
    negatives.append({'kind': 'clock_provenance', 'rejected': rejects(lambda: N.validate_prebuild(changed, 515))})
    checks['native_scope_and_mixed_contracts_fail_closed'] = all(row['rejected'] for row in negatives)

    history = S.history_state(515)
    field = S.field_state_from_history(history)
    density, proof = S.bake_density(field)
    pure_before = copy.deepcopy(proof)
    metadata = V.converter_metadata(field, proof)
    checks['converter_extension_does_not_mutate_pure_bake_receipt'] = proof == pure_before
    checks['actual_F515_field_matches_frozen_numeric_bake'] = proof['field_xyz_sha256'] == 'fbd1c4ec1465b366814a07843e60d70ca1664a0a9b59bb07410aed1afc5de3c9'
    checks['actual_array_bytes_match_metadata'] = hashlib.sha256(density.tobytes()).hexdigest() == metadata['field_xyz_sha256']
    checks['converter_recipe_and_SI_grid_contract_complete'] = all(k in metadata for k in
        ('recipe', 'frame_zero_based', 'field_xyz_sha256', 'history_sha256', 'shape_xyz', 'grid_origin_world_m', 'voxel_size_m'))
    checks['actual_camera_outside_fresh_field'] = float(S.density_at_points([C.camera_state(515)['location']], field)[0]) == 0.
    for key, value in (('physical_time_seconds', 15/24), ('history_sha256', '0'*64), ('density_gain', 3.3)):
        changed = copy.deepcopy(proof)
        changed[key] = value
        negatives.append({'kind': 'mixed_converter_metadata', 'value': key,
                          'rejected': rejects(lambda d=changed: V.converter_metadata(field, d))})
    changed = copy.deepcopy(history)
    changed['events'][0]['age_physical_seconds'] /= 2.5
    negatives.append({'kind': 'screen_time_smoke_age', 'rejected': rejects(lambda: S.validate_history(changed))})
    checks['field_history_time_and_density_tamper_rejected'] = all(row['rejected'] for row in negatives)

    geometry = H.geometry_plan(515)
    tau = C.physical_time(515)
    maximum_midpoint_error = maximum_age_error = 0.
    points = []
    for row in geometry['tracks'].values():
        for i, sample in enumerate(row['samples']):
            a, b = row['vertices'][2*i:2*i+2]
            middle = [(x+y)/2 for x, y in zip(a, b)]
            middle[2] -= H.OLD.SURFACE_OFFSET_M
            maximum_midpoint_error = max(maximum_midpoint_error, math.dist(middle, sample['world_m']))
            maximum_age_error = max(maximum_age_error, abs(sample['age_physical_seconds']-(tau-sample['birth_physical_seconds'])))
            assert all(abs(row['physical_age_seconds'][j]+row['physical_birth_seconds'][j]-tau) < 1e-12 for j in (2*i, 2*i+1))
        points.extend(row['vertices'])
    bounds = [[min(p[i] for p in points), max(p[i] for p in points)] for i in range(3)]
    checks['deposit_ribbons_bind_shifted_contact_and_physical_time'] = max(maximum_age_error, maximum_midpoint_error) < 1e-12
    checks['post500_only_deposits_no_invented_hidden_marks'] = geometry['pre500_deposits_authored'] is False
    wheel_error = max(abs(C.wheel_distance(tau, name)-C.FIT.wheel_distance_from500(515, name)) for name in C.FIT.WIDE.candidate_pivots())
    checks['physical_wheel_integral_keeps_spatial_distance'] = wheel_error < 1e-7
    traffic_error = 0.
    for kind in ('van', 'yaris'):
        first, last = C.traffic_state(kind, 500), C.traffic_state(kind, 515)
        traffic_error = max(traffic_error, abs(math.dist(first['location_m'], last['location_m'])-last['speed_m_per_s']*tau))
    checks['both_traffic_wheel_distances_use_same_physical_time'] = traffic_error < 1e-11

    patch_proof = json.loads((HERE/'PHYSICAL_NATIVE_R15_INTEGRATION_PATCH_PROOF.json').read_text())
    for row in patch_proof['files']:
        for state in ('before', 'after'):
            path = snapshot/state/row['path']
            assert hashlib.sha256(path.read_bytes()).hexdigest() == row[state+'_sha256']
            ast.parse(path.read_text(), filename=str(path))
    after = snapshot/'after'
    plan_scope = load_functions(after/'car_references/infra/plan.py', {'integer', 'validate_request'},
                                {'re': re, 'math': math, 'STAGES': {'env_canary', 'env_motion', 'env_full'}})
    base = {'request_id': 'physical-r15-pure-proof', 'stage': 'env_canary', 'frames': [515],
            's23_physical_clock_diagnostic_frames': [515], 'width': 720, 'height': 1280,
            'samples': 32, 'max_parallel': 1, 'save_blend': True, 'chunk_size': 1}
    plan_scope['validate_request'](base)
    plan_negatives = []
    changes = [('stage', 'env_motion'), ('stage', 'env_full'), ('save_blend', False),
               ('s23_physical_clock_diagnostic_frames', [500]),
               ('s23_physical_clock_diagnostic_frames', [515.0]),
               ('s23_physical_clock_diagnostic_frames', []),
               ('s23_joint_diagnostic_frames', [515]), ('s23_pose_diagnostic_frames', [515]),
               ('component_probe_frames', [515]), ('audit_mode', True),
               ('native_shot_overrides', {'515': 23})]
    for key, value in changes:
        candidate = copy.deepcopy(base)
        candidate[key] = value
        plan_negatives.append({'key': key, 'value': value,
                              'rejected': rejects(lambda d=candidate: plan_scope['validate_request'](d))})
    checks['patched_plan_scope_negative_cases_reject'] = all(r['rejected'] for r in plan_negatives)
    with tempfile.TemporaryDirectory() as td:
        plan = {'request': base, 'git_sha': 'synthetic_contract_only', 'jobs': []}
        plan['plan_id'] = hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        path = Path(td)/'plan.json'
        path.write_text(json.dumps(plan))
        video = load_functions(after/'car_references/infra/assemble_video.py', {'load_plan'},
                               {'Path': Path, 'hashlib': hashlib, 'json': json, 'FRAME_COUNT': 623})
        motion = load_functions(after/'car_references/infra/assemble_motion.py', {'inputs'},
                                {'Path': Path, 'hashlib': hashlib, 'json': json})
        checks['whole_video_assembler_rejects_physical_diagnostic'] = rejects(lambda: video['load_plan'](path))
        checks['motion_assembler_rejects_physical_diagnostic'] = rejects(lambda: motion['inputs'](path, [], Path(td), 515, 515))
    checks['five_patched_shared_files_parse_without_importing_Blender'] = True
    checks['all_checks_pass'] = all(checks.values())
    if not checks['all_checks_pass']:
        raise AssertionError(checks)
    result = {'schema': 'R15_PHYSICAL_NATIVE_BRIDGE_PURE_PROOF_01', 'checks': checks,
              'sources': sources, 'frame_zero_based': 515, 'physical_time_seconds': tau,
              'field': proof, 'geometry_plan_sha256': geometry['geometry_plan_sha256'],
              'ribbon_vertex_bounds_m': bounds, 'road_box_prior_x_bounds_m': [-17.15, 1.15],
              'road_box_prior_minimum_edge_margin_m': min(bounds[0][0]+17.15, 1.15-bounds[0][1]),
              'road_box_is_only_numeric_preflight_not_native_BVH': True,
              'maximum_contact_midpoint_error_m': maximum_midpoint_error,
              'maximum_physical_age_error_s': maximum_age_error,
              'maximum_wheel_distance_difference_m': wheel_error,
              'maximum_traffic_distance_difference_m': traffic_error,
              'negative_cases': negatives, 'patched_plan_negative_cases': plan_negatives,
              'integration_patch_sha256': patch_proof['patch_sha256'],
              'native_Blender_or_OpenVDB_executed': False,
              'actual_native_contact_VDB_and_reopen_pending': True,
              'existing_world_registration': 'UNREGISTERED', 'S22_continuity_proven': False,
              'traffic_historical_world_support_pass': False,
              'ordinary_and_final_assembly_allowed': False, 'motion_pass': False, 'visual_pass': False}
    path = HERE/'PHYSICAL_NATIVE_R15_PURE_PROOF.json'
    path.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({'proof': str(path), 'checks': len(checks), 'all_checks_pass': checks['all_checks_pass'],
                      'field_sha256': proof['field_xyz_sha256'], 'road_edge_margin_m': result['road_box_prior_minimum_edge_margin_m']}))


if __name__ == '__main__':
    main()
