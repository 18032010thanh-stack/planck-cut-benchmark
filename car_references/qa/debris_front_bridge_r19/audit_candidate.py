"""Meaningful pure geometry, contact event and scope checks; never Blender."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import tempfile

import numpy as np

from ...video01 import front_contact_bridge_r19 as candidate
from ...infra import front_bridge_diagnostic_r19 as native
from ..debris_r13.front_aero_r03_geometry import read_geometry

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', required=True)
    args = parser.parse_args()
    geometry = read_geometry(args.asset)
    vertices = geometry['vertices'] - geometry['com']
    p = candidate.payload()
    contact = p['first_contact_frame_inferred']
    request = json.loads((HERE / 'INACTIVE_REQUEST.json').read_text())
    native.validate_request_scope(request)
    rejections = []

    def reject(label, call):
        try:
            call()
        except (TypeError, ValueError, RuntimeError):
            rejections.append(label)
            return
        raise AssertionError('Unprotected candidate scope: ' + label)

    for frame in (586, 623, True, float('nan'), float('inf')):
        reject('pure frame ' + str(frame), lambda frame=frame:
               candidate.evaluate_pose(frame, diagnostic_only=True))
    reject('ordinary pose', lambda: candidate.evaluate_pose(600, diagnostic_only=False))
    for frame in (598., 598.5, '598', True, None, 586, 623):
        reject('native frame ' + repr(frame), lambda frame=frame: native._frame(frame))
    for stage in ('env_motion', 'env_full', 'actor_canary', 'actor_motion', 'final'):
        reject('stage ' + stage, lambda stage=stage:
               native.validate_request_scope(dict(request, stage=stage)))
    for key, value in (
        ('save_blend', False), ('audit_mode', True),
        ('native_shot_overrides', {'599': 'V01_S24'}),
        ('s24_single_camera_diagnostic_frames', [598]),
        ('s24_metric_camera_diagnostic_frames', [599]),
        ('s24_front_flight_diagnostic_frames', [598]),
        ('s24_front_shell_diagnostic_frames', [599]),
        ('component_probe_frames', [599]),
        ('frames', [598, 599]),
        (native.REQUEST_KEY, []),
        (native.REQUEST_KEY, [599, 598]),
        (native.REQUEST_KEY, [598, 598]),
        (native.REQUEST_KEY, [598.]),
    ):
        reject('request ' + key + '=' + str(value), lambda key=key, value=value:
               native.validate_request_scope(dict(request, **{key: value})))
    mixed = copy.deepcopy(request)
    mixed['character_method_diagnostic_frames'] = [622]
    native.validate_request_scope(mixed)
    before_path, before_cache = candidate.PAYLOAD_PATH, candidate._CACHE
    with tempfile.TemporaryDirectory() as temp:
        changed = Path(temp) / 'changed.json'
        changed.write_bytes(before_path.read_bytes() + b'\n')
        candidate.PAYLOAD_PATH = changed; candidate._CACHE = None
        try:
            reject('payload-byte tamper', candidate.payload)
        finally:
            candidate.PAYLOAD_PATH = before_path; candidate._CACHE = before_cache

    source = candidate.old.payload()
    yaw = np.array(candidate.basis.rigid_matrix())[:3, :3]
    max_flight = max_xy = max_rotation = max_minimum = 0.
    min_clearance = float('inf')
    contacts = []
    dense = np.unique(np.r_[np.linspace(587., 622., 2801), contact,
                           contact - 1e-7, contact + 1e-7, 598., 606.])
    for f in dense:
        pose = candidate.evaluate_pose(float(f), diagnostic_only=True)
        center = np.array(pose['COM_world_m']); rotation = np.array(pose['rotation_matrix'])
        actual_min = float((vertices @ rotation.T)[:, 2].min() + center[2])
        max_minimum = max(max_minimum, abs(actual_min - pose['minimum_geometry_world_z_m']))
        min_clearance = min(min_clearance, actual_min - .14)
        inherited = candidate.old.evaluate_pose(float(f), diagnostic_only=True)
        mapped = np.array(candidate.basis.rigid_point(inherited['COM_world_m']))
        if f <= 598.:
            max_flight = max(max_flight, float(np.max(np.abs(center - mapped))))
        max_xy = max(max_xy, float(np.max(np.abs(center[:2] - mapped[:2]))))
        max_rotation = max(max_rotation, float(np.max(np.abs(
            rotation - yaw @ np.array(inherited['rotation_matrix'])))))
        for row in pose['contacts']:
            index = row['combined_geometry_vertex_index']
            point = rotation @ vertices[index] + center
            if np.max(np.abs(point - row['contact_world_m'])) > 1e-12:
                raise AssertionError('Support is not an actual exact source vertex')
            if abs(point[2] - .14) > 2e-8:
                raise AssertionError('Active true source vertex is above/below the original plane')
            contacts.append(point)
    contacts = np.array(contacts)
    assert max(max_flight, max_xy, max_rotation, max_minimum) < 1e-12
    assert min_clearance >= -1e-12
    assert len(candidate.evaluate_pose(contact - 1e-7, diagnostic_only=True)['contacts']) == 0
    assert len(candidate.evaluate_pose(contact + 1e-7, diagnostic_only=True)['contacts']) == 1
    rest = candidate.evaluate_pose(606., diagnostic_only=True)
    for f in (606.1, 614., 622.):
        held = candidate.evaluate_pose(f, diagnostic_only=True)
        assert held['piece_world_matrix'] == rest['piece_world_matrix']
        assert len(held['contacts']) == 3
    assert min(p['stable_support_barycentrics']) > 0.

    def state(f):
        pose = candidate.evaluate_pose(f, diagnostic_only=True)
        return np.array(pose['COM_world_m']), np.array(pose['rotation_matrix'])

    derivative_ladder = []
    for f in (598., contact, 606.):
        c, r = state(f)
        for h in (1e-3, 1e-4, 1e-5, 1e-6):
            lc, lr = state(f - h); rc, rr = state(f + h)
            left_v = (c - lc) * 24. / h; right_v = (rc - c) * 24. / h
            left_rd = (r - lr) * 24. / h; right_rd = (rr - r) * 24. / h
            derivative_ladder.append({'frame': f, 'epsilon_frame': h,
                'position_span_m': float(np.max(np.abs(rc - lc))),
                'left_velocity_m_s': left_v.tolist(), 'right_velocity_m_s': right_v.tolist(),
                'velocity_jump_m_s': (right_v - left_v).tolist(),
                'rotation_derivative_jump_per_s': float(np.max(np.abs(right_rd - left_rd)))})
    joins = [row for row in derivative_ladder if row['epsilon_frame'] == 1e-6]
    assert max(abs(x) for x in joins[0]['velocity_jump_m_s']) < 1e-4
    assert max(abs(x) for x in joins[2]['velocity_jump_m_s']) < 1e-7
    assert all(row['rotation_derivative_jump_per_s'] < 1e-4 for row in joins)
    assert abs(joins[1]['velocity_jump_m_s'][0]) < 1e-4
    assert abs(joins[1]['velocity_jump_m_s'][1]) < 1e-4
    assert joins[1]['velocity_jump_m_s'][2] > 0.
    report = {
        'schema': 'R19_FRONT_GEOMETRY_EVENT_AND_SCOPE_PURE_AUDIT',
        'status': 'PASS_SCOPED_PURE_CONTACT_AND_CONTINUITY_NOT_NATIVE',
        'source_reference_sha256': p['reference_sha256'],
        'candidate_payload_sha256': candidate.PAYLOAD_SHA256,
        'runtime_sha256': hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
        'native_wrapper_sha256': hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),
        'all_3331_licensed_vertices_checked': True, 'dense_sample_count': len(dense),
        'whole_mesh_vs_hull_minimum_error_m': max_minimum,
        'minimum_mesh_clearance_m': min_clearance,
        'unchanged_mapped_flight_COM_max_error_m': max_flight,
        'inherited_mapped_XY_max_error_m': max_xy,
        'inherited_mapped_rotation_max_matrix_error': max_rotation,
        'first_contact_frame_inferred': contact,
        'true_contact_bounds_world_m': np.r_[contacts.min(0), contacts.max(0)].tolist(),
        'stable_actual_source_vertex_indices': p['stable_support_combined_vertex_indices'],
        'stable_support_barycentrics': p['stable_support_barycentrics'],
        'stable_from606_through622_exact': True,
        'one_sided_join_derivative_ladder': derivative_ladder,
        'impact_vertical_velocity_jump_m_s': joins[1]['velocity_jump_m_s'][2],
        'impact_note': 'C0 pose and continuous rotation/XY derivative. Vertical velocity changes only when the true original vertex reaches the original plane. This kinematic source-keyed impact is NOT a solved contact force/friction impulse.',
        'counterfactual_rejections': rejections,
        'intentional_post_environment_actor_composition_allowed': True,
        'native_Blender_executed_locally': False, 'optimizer_runs': 0,
        'force_simulation_pass': False, 'contact_force_or_friction_solution_claimed': False,
        'native_visual_pass': False, 'native_contact_pass': False,
        'native_motion_pass': False, 'ordinary_final_use_allowed': False,
        'complete_current_video_QA_rounds': 0,
    }
    (HERE / 'PURE_AUDIT.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'status': report['status'], 'dense_samples': len(dense),
                      'rejections': len(rejections), 'contact_frame': contact,
                      'impact_vertical_velocity_jump_m_s': report['impact_vertical_velocity_jump_m_s']}))


if __name__ == '__main__':
    main()
