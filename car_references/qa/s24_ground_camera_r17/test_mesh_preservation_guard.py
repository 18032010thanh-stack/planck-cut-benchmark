"""Pure negative checks for the failed-AI derived transform guard; no Blender."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import s24_metric_camera_r17 as helper


def identity():
    return [[float(i == j) for j in range(4)] for i in range(4)]


def sample():
    return {'mesh': {
        'geometry_uv_normals_slots_sha256': 'unchanged-original-geometry',
        'materials': [{'name': 'original', 'signature': 'unchanged-shader'}],
        'authored_transform': {'parent': 'root', 'parent_type': 'OBJECT',
            'parent_bone': '', 'constraint_count': 0, 'matrix_basis': identity(),
            'matrix_parent_inverse': identity()},
        'derived_transform': {'matrix_local': identity(), 'matrix_world': identity(),
            'parent_world': identity()}}}


def check(before, after):
    with redirect_stdout(StringIO()):
        return helper._require_mesh_states(before, after, 'pure_negative_check')


def main():
    checks = []
    original = sample()
    assert check(original, deepcopy(original))['immutable_fields_exact']
    checks.append('exact_identity_pass')
    moved = deepcopy(original)
    moved['mesh']['derived_transform']['parent_world'][1][3] = 9.0
    moved['mesh']['derived_transform']['matrix_world'][1][3] = 9.0
    moved['mesh']['derived_transform']['matrix_local'][1][3] = 2.0**-21
    proof = check(original, moved)
    assert proof['native_transform_equations_pass']
    assert len(proof['mesh_checks']['mesh']['matrix_local_changed_entries']) == 1
    checks.append('bounded_derived_only_delta_with_unchanged_authored_and_world_equations_pass')
    negatives = {}
    changed = deepcopy(moved); changed['mesh']['geometry_uv_normals_slots_sha256'] = 'changed'
    negatives['geometry_uv_normals_slots_changed'] = changed
    changed = deepcopy(moved); changed['mesh']['materials'][0]['signature'] = 'changed'
    negatives['shader_changed'] = changed
    changed = deepcopy(moved); changed['mesh']['authored_transform']['matrix_basis'][0][0] = 1.0000001
    negatives['authored_basis_changed_below_derived_tolerance'] = changed
    changed = deepcopy(moved); changed['mesh']['authored_transform']['matrix_parent_inverse'][0][3] = 1e-9
    negatives['parent_inverse_changed_below_derived_tolerance'] = changed
    changed = deepcopy(moved); changed['mesh']['authored_transform']['parent'] = 'other'
    negatives['parent_identity_changed'] = changed
    changed = deepcopy(moved); changed['mesh']['authored_transform']['parent_type'] = 'BONE'
    negatives['bone_parenting'] = changed
    changed = deepcopy(moved); changed['mesh']['authored_transform']['constraint_count'] = 1
    negatives['constraint_added'] = changed
    changed = deepcopy(moved); changed['mesh']['derived_transform']['matrix_world'][0][3] = 3e-6
    negatives['actual_world_does_not_follow_authored_parent_transform'] = changed
    changed = deepcopy(moved); changed['mesh']['derived_transform']['matrix_local'][0][3] = 3e-6
    negatives['local_derived_difference_exceeds_bound'] = changed
    changed = deepcopy(moved); changed['mesh']['derived_transform']['matrix_world'][0][3] = float('nan')
    negatives['non_finite_world'] = changed
    changed = deepcopy(moved); changed['mesh']['derived_transform']['matrix_local'][0][3] = float('inf')
    negatives['non_finite_local'] = changed
    negatives['missing_mesh'] = {}
    changed = deepcopy(moved); changed['extra'] = deepcopy(changed['mesh'])
    negatives['additional_mesh'] = changed
    for label, changed in negatives.items():
        try:
            check(original, changed)
        except RuntimeError:
            checks.append(label+'_reject')
        else:
            raise AssertionError('Invalid native evidence admitted: '+label)
    mismatched = deepcopy(original)
    mismatched['mesh']['derived_transform']['matrix_local'][0][3] = 4e-6
    try:
        check(mismatched, deepcopy(mismatched))
    except RuntimeError:
        checks.append('even_identical_derived_values_reject_if_authored_equation_fails')
    else:
        raise AssertionError('Exact equality concealed an invalid transform equation')
    helper.verify_provenance()
    report = {'schema': 'R17_MESH_GUARD_PURE_PREFLIGHT_R01',
        'helper_sha256': hashlib.sha256(Path(helper.__file__).read_bytes()).hexdigest(),
        'test_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'checks': checks, 'all_passed': True, 'count': len(checks),
        'camera_and_wheel_geometry_and_declared_solve_pins_unchanged': True,
        'local_Blender_executed': False,
        'native_AI_failure_exact_differing_field_known': False,
        'native_roundoff_cause_proven': False,
        'next_actual_gate': 'Native classification must prove every field and bound before beauty; otherwise fail with detailed diff.',
        'context_holdout_status': 'FAIL_BACKGROUND_CONTEXT_STILL_SHIFTS_DO_NOT_PROMOTE'}
    out = Path(__file__).with_name('MESH_GUARD_PURE_PREFLIGHT.json')
    out.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
