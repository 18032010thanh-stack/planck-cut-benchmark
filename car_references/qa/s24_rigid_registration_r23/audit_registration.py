"""Pure regression audit. Never imports or runs Blender."""
from pathlib import Path
import copy
import hashlib
import json
import math
import random
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import s24_rigid_registration_r23 as proof
from car_references.video01.s24_camera_basis_r18 import rigid_matrix


def identity():
    return [[float(i == j) for j in range(4)] for i in range(4)]


def obj(matrix, bounds=None):
    return {'type': 'MESH', 'parent': 'original_parent', 'hide_render': False,
            'world': matrix, 'local_evaluated_geometry_sha256': '1'*64,
            'evaluated_vertex_count': 8,
            'local_bounds': bounds or [[-.2, -.2, -.2], [.2, .2, .2]]}


def base():
    w = identity(); w[2][3] = -4.
    d = [list(row) for row in rigid_matrix()]
    return {'before': {'piece': obj(w)}, 'after': {'piece': obj(proof._mul(d, w))},
            'camera_before': identity(), 'camera_after': d, 'rigid': d,
            'frustum': {'left': -.22, 'right': .22, 'bottom': -.39, 'top': .39,
                        'near': .025, 'far': 2500.}}


def negative(name, mutation):
    case = base(); mutation(case)
    try:
        result = proof.measure(**case)
        rejected = result['pass'] is False
    except (ValueError, TypeError, KeyError):
        rejected = True
    if not rejected:
        raise AssertionError('Missing negative rejection: '+name)
    return name


def main():
    tests = []
    assert proof.measure(**base())['pass']
    for i in range(3):
        for direction in (-1, 1):
            tests.append(negative('world_translation_'+str(i)+'_'+str(direction),
                lambda c, i=i, direction=direction: c['after']['piece']['world'][i].__setitem__(3, c['after']['piece']['world'][i][3]+direction*1e-5)))
            tests.append(negative('camera_translation_'+str(i)+'_'+str(direction),
                lambda c, i=i, direction=direction: c['camera_after'][i].__setitem__(3, c['camera_after'][i][3]+direction*1e-5)))
    for key, value in (('type', 'FONT'), ('parent', 'different'), ('hide_render', True),
                       ('local_evaluated_geometry_sha256', '2'*64), ('evaluated_vertex_count', 9),
                       ('local_bounds', [[-.2, -.2, -.2], [.2, .2, .3]])):
        tests.append(negative('immutable_'+key, lambda c, key=key, value=value: c['after']['piece'].__setitem__(key, value)))
    tests.append(negative('missing_family', lambda c: c['after'].clear()))
    tests.append(negative('nan_matrix', lambda c: c['before']['piece']['world'][0].__setitem__(0, float('nan'))))
    tests.append(negative('singular_camera', lambda c: c['camera_before'].__setitem__(0, [0., 0., 0., 0.])))
    tests.append(negative('nonrigid_basis', lambda c: c['rigid'][0].__setitem__(0, 1.01)))
    tests.append(negative('negative_near', lambda c: c['frustum'].__setitem__('near', -.1)))
    tests.append(negative('missing_frustum', lambda c: c['frustum'].pop('left')))
    def visible_submicron_pixel_failure(c):
        c['before']['piece']['world'][2][3] = -.03
        c['before']['piece']['local_bounds'] = [[0., 0., 0.], [0., 0., 0.]]
        c['after']['piece'] = copy.deepcopy(c['before']['piece'])
        c['after']['piece']['world'] = proof._mul(c['rigid'], c['before']['piece']['world'])
        c['after']['piece']['world'][0][3] += 1e-6
    tests.append(negative('visible_pixel_limit_still_rejects_submicron_metric_pass', visible_submicron_pixel_failure))
    def newly_visible_sliver(c):
        c['camera_before'] = c['camera_after'] = c['rigid'] = identity()
        w = identity(); w[2][3] = -.03; w[0][3] = c['frustum']['right']*.03+4e-7
        c['before']['piece'] = obj(w, [[0., 0., 0.], [0., 0., 0.]])
        c['after']['piece'] = copy.deepcopy(c['before']['piece'])
        c['after']['piece']['world'][0][3] -= 1e-6
    tests.append(negative('outside_before_but_visible_after_keeps_pixel_gate', newly_visible_sliver))
    # A face may span the image with every original vertex outside. The whole
    # box bound must remain active instead of filtering such vertices away.
    cross = base()
    cross['before']['piece']['local_bounds'] = [[-10., -10., 0.], [10., 10., 0.]]
    cross['after']['piece']['local_bounds'] = copy.deepcopy(cross['before']['piece']['local_bounds'])
    cross_result = proof.measure(**cross)['objects']['piece']
    assert cross_result['whole_box_separating_frustum_planes'] == []
    assert cross_result['potentially_visible_geometry_pixel_error_upper_bound_px1080'] is not None
    # Independently sample the mathematical pixel bound in a perturbed rigid
    # family. The proof bounds affine coordinate error over the entire box.
    case = base(); case['after']['piece']['world'][0][3] += 2e-7
    case['after']['piece']['world'][1][3] -= 3e-7
    case['after']['piece']['world'][2][3] += 1e-7
    report = proof.measure(**case); assert report['pass']
    q0 = proof._mul(proof._inverse(case['camera_before']), case['before']['piece']['world'])
    q1 = proof._mul(proof._inverse(case['camera_after']), case['after']['piece']['world'])
    bound = report['objects']['piece']['potentially_visible_geometry_pixel_error_upper_bound_px1080']
    rng = random.Random(230567); worst = 0.
    for _ in range(10000):
        p = [rng.uniform(-.2, .2) for _ in range(3)]
        a, b = proof._pixel(proof._point(q0, p), case['frustum']), proof._pixel(proof._point(q1, p), case['frustum'])
        worst = max(worst, math.dist(a, b))
    assert worst <= bound
    result = {'schema': 'S24_R23_PURE_REGISTRATION_AUDIT', 'negative_checks': tests,
              'negative_rejection_count': len(tests), 'negative_checks_pass': True,
              'crossing_face_with_all_original_vertices_offscreen_remains_bound': True,
              'independent_random_interior_samples': 10000,
              'measured_sample_pixel_max': worst, 'conservative_pixel_bound': bound,
              'local_Blender_execution': False, 'native_F567_pass': False,
              'geometry_pose_camera_visibility_modified': False}
    out = Path(__file__).with_name('PREFLIGHT.json')
    out.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
