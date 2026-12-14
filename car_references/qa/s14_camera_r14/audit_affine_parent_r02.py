"""Reproduce the S14 affine/TRS incompatibility with pure linear algebra.

This is a representation check, not a Blender execution or visual pass. Native
group/mesh/support guards and actual save/reopen remain the acceptance gate.
"""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import neon_registered_context_r14 as N


def orthogonality_error(linear):
    columns = linear / np.linalg.norm(linear, axis=0)
    return float(np.abs(columns.T @ columns - np.eye(3)).max())


def main():
    data = N.profile()
    baseline = ROOT / 'car_references/video01/neon_architecture.py'
    assert hashlib.sha256(baseline.read_bytes()).hexdigest() == N.BASE_SHA256
    deltas = {key: np.array(value['matrix_world_delta'], dtype=float)
              for key, value in data['groups'].items()}
    assert len(deltas) == 28
    # Each controller itself is representable as native positive TRS. The
    # problematic shear arises only when collapsing it with an inclined child.
    controller_errors = {key: orthogonality_error(value[:3, :3])
                         for key, value in deltas.items()}
    assert max(controller_errors.values()) < 1.e-12
    assert all(np.linalg.det(value[:3, :3]) > 0. for value in deltas.values())

    # Literal endpoints from _shop(index=1)'s existing return-arch formula.
    # This is source geometry, not an invented random counterexample.
    front, depth, road_x, height = 45., 18., -6.8, 8.6
    half = depth*.21
    yc, top = front+depth*.50, height-.5
    shoulder = top-half*.65
    start = np.array([road_x+.39, yc-half, shoulder])
    end = np.array([road_x+.39, yc, top])
    axis = (end-start) / np.linalg.norm(end-start)
    x = np.cross([0., 0., 1.], axis)
    x /= np.linalg.norm(x)
    y = np.cross(axis, x)
    original = np.eye(4)
    original[:3, :3] = np.column_stack((x, y, axis))
    original[:3, 3] = (start+end)/2.
    delta = deltas['shop_1']
    desired_world = delta @ original
    original_error = orthogonality_error(original[:3, :3])
    collapsed_error = orthogonality_error(desired_world[:3, :3])
    assert original_error < 1.e-12
    assert collapsed_error > .29

    # Independently authored endpoints and a radial ring are transformed in
    # two stages. Every local sample must agree with the specified world
    # affine map, including existing children beneath an asset root.
    length = float(np.linalg.norm(end-start))
    samples = np.array([[.055*math.cos(angle), .055*math.sin(angle), z, 1.]
                        for z in (-length/2., 0., length/2.)
                        for angle in np.linspace(0., 2.*math.pi, 9)[:-1]]).T
    expected = delta @ (original @ samples)
    parent_composition = desired_world @ samples
    point_error = float(np.abs(parent_composition-expected).max())
    assert point_error < 1.e-12
    endpoint_error = float(np.abs(
        desired_world @ np.array([[0., 0., -length/2., 1.],
                                  [0., 0., length/2., 1.]]).T -
        delta @ np.column_stack((np.r_[start, 1.], np.r_[end, 1.]))).max())
    assert endpoint_error < 1.e-12
    nested_child = np.eye(4)
    c, s = math.cos(.35), math.sin(.35)
    nested_child[:3, :3] = np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])
    nested_child[:3, 3] = [.3, -.2, .1]
    nested_error = max(float(np.abs((value @ original) @ nested_child @ samples -
                                   value @ (original @ (nested_child @ samples))).max())
                       for value in deltas.values())
    assert nested_error < 1.e-12
    result = {
        'schema': 'V01_R14_S14_AFFINE_PARENT_REPAIR_R02',
        'status': 'PURE_REPRESENTATION_PROOF_PASS_NATIVE_PENDING',
        'failed_source_commit': '9b180e0eb43f6a19fad0b95e2003c001e3f1fbcd',
        'reviewed_failure_run_id': 49279564901,
        'reviewed_failure_job_id': 151618538839,
        'failure_message': 'RuntimeError: S14 group transform parity failed',
        'helper_sha256': hashlib.sha256(Path(N.__file__).read_bytes()).hexdigest(),
        'data_sha256': N.DATA_SHA256,
        'baseline_builder_sha256': N.BASE_SHA256,
        'fixture': 'shop_1 / S14 street return arch segment 1',
        'baseline_endpoints_m': [start.tolist(), end.tolist()],
        'original_rotation_orthogonality_error': original_error,
        'collapsed_product_normalized_column_dot_max': collapsed_error,
        'collapsed_product_is_representable_by_one_TRS_object': False,
        'all_28_controller_TRS_orthogonality_max': max(controller_errors.values()),
        'parent_composition_world_point_max_error_m': point_error,
        'parent_composition_endpoint_max_error_m': endpoint_error,
        'nested_child_world_point_max_error_m': nested_error,
        'native_matrix_error_limit_unchanged': 2.e-4,
        'expected_new_objects': {'data_free_group_parents': 28,
                                 'meshes': 0, 'materials': 0, 'images': 0, 'lights': 0},
        'native_execution': 'NOT_EXECUTED_LOCAL_BLENDER_FORBIDDEN',
        'native_gate': '270/273/276 actual matrix, mesh, UV, lamp and contact guards; packed save/reopen; same-frame image review',
        'camera_fit_repeated': False,
        'visual_pass': False,
        'motion_pass': False,
    }
    path = Path(__file__).with_name('AFFINE_PARENT_REPAIR_R02.json')
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
