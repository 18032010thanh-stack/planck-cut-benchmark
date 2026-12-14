"""Pure-math S08 R13 calibration audit; no local Blender or render.

The source measurements are coordinates, not image resources. F156/166/181
optics/glass/road are fit observations; all body boxes and other frames are
holdouts. F166 context backprojection verifies authoring consistency only.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from car_references.video01 import location_sunset_context as OLD
from car_references.video01 import sunset_camera_r13 as NEW

spec = importlib.util.spec_from_file_location(
    's08_source_measurements', Path(__file__).with_name('audit_v01_s08_joint_numeric.py'))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

GLASS = np.array([[.5134908557, -.2289530337, 1.2755894661],
                  [-.5134907365, -.2289530337, 1.2755894661]])
TIRES = np.array([[.740274191, -1.454773903, 0.], [.737875938, 1.249244213, 0.]])
EXTRA = {
    156: [[689, 850], [457, 865], [718, 1185], [823, 1054]],
    166: [[701, 853], [461, 874], [755, 1214], [836, 1075]],
    181: [[708, 875], [445, 893], [762, 1300], [843, 1125]],
}


def project(points, state, lens, model=True):
    points = np.asarray(points)
    position, yaw, _, _, location, _, _ = state
    if model:
        c, s = math.cos(yaw), math.sin(yaw)
        points = points @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + position
    forward, right, up = A.basis(state)
    delta = points - location
    depth = delta @ forward
    focal = 1920 * lens / 36
    return np.column_stack((540 + focal * (delta @ right) / depth,
                            960 - focal * (delta @ up) / depth))


def road_projection(state, model):
    result = []
    for x in OLD.YELLOW_LINE_X:
        points = [model.road_to_world((x, y, .008)) for y in (-30, 120)]
        a, b = project(points, state, model.LENS_MM, False)
        result.append([a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
                       for y in A.ROAD_SAMPLE_Y])
    return np.asarray(result).T


def rms(value):
    return float(np.sqrt(np.mean(np.asarray(value) ** 2)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    A.ASSET = Path(args.asset)
    body = A.body_points()  # Validates the unchanged licensed GLB hash.
    rows = []
    for frame, observed in A.OBSERVED_OPTICS.items():
        row = {'frame': frame, 'time_seconds': frame / 24,
               'is_camera_fit_frame': frame in EXTRA,
               'body_bounds_are_holdout': True}
        for name, model in [('baseline', OLD), ('candidate', NEW)]:
            state = model.sunset_road_state(frame)
            optics = project(A.OPTICS, state, model.LENS_MM)
            projected_body = project(body, state, model.LENS_MM)
            bbox = np.r_[projected_body.min(0), projected_body.max(0)]
            road = road_projection(state, model)
            entry = {
                'optics_coordinate_rms_pixels': rms(optics - observed),
                'body_bbox_coordinate_rms_pixels_holdout': rms(bbox - A.OBSERVED_BODY[frame]),
                'road_coordinate_rms_pixels': rms(road - A.OBSERVED_ROAD[frame]),
                'optics_pixels': optics.tolist(), 'body_bbox_pixels': bbox.tolist(),
                'road_pixels': road.tolist(),
                'camera_location': list(state[4]), 'camera_target': list(state[5]),
                'camera_roll_degrees': math.degrees(state[6]),
            }
            if frame in EXTRA:
                extra = project(np.r_[GLASS, TIRES], state, model.LENS_MM)
                delta = extra - EXTRA[frame]
                entry.update({'windshield_coordinate_rms_pixels': rms(delta[:2]),
                              'tire_contact_coordinate_rms_pixels': rms(delta[2:]),
                              'extra_semantic_pixels': extra.tolist()})
            row[name] = entry
        rows.append(row)

    all_same = True
    finite = True
    max_basis_error = 0.
    for frame in np.arange(143.825, 185.176, .125):
        old = OLD.sunset_road_state(float(frame))
        new = NEW.sunset_road_state(float(frame))
        all_same &= old[:4] == new[:4]
        flat = np.r_[new[0], new[1:4], new[4], new[5], new[6]]
        finite &= bool(np.isfinite(flat).all())
        basis = np.array(NEW.camera_basis(float(frame))[1:])
        max_basis_error = max(max_basis_error, float(abs(basis @ basis.T - np.eye(3)).max()))
    old_constants_preserved = OLD.LENS_MM == 38 and OLD.ROAD_YAW != NEW.ROAD_YAW
    static_anchors = []
    roundtrip_max = 0.
    for name, left, right, height, base, depth, *_ in OLD.FACADE_SPECS:
        local = [NEW.pixel_at_height(pixel, base + height) for pixel in (left, right)]
        world = [NEW.road_to_world(point) for point in local]
        expected = np.array([left, right])
        actual = np.array([NEW.project_world(point) for point in world])
        roundtrip_max = max(roundtrip_max, float(abs(actual - expected).max()))
        static_anchors.append({
            'id': name, 'source_calibration_pixels_F166': [left, right],
            'height_base_depth_m_preserved': [height, base, depth],
            'fixed_front_edge_world': world,
            'fitted_width_m': math.dist(local[0], local[1]),
            'projected_edges_holdout_frames': {
                str(frame): [NEW.project_world(point, frame) for point in world]
                for frame in (156, 181)},
        })
    assert all_same, 'Candidate changed a car/no-slip state field'
    assert finite and max_basis_error < 1e-12, 'Invalid camera state/basis'
    assert old_constants_preserved, 'Candidate mutated baseline authoring globals'
    assert roundtrip_max < 1e-8, 'Context authoring and runtime camera disagree'
    report = {
        'schema': 'V01_R13_S08_SHARED_LENS_CAMERA_STATIC_CONTEXT_NUMERIC_AUDIT',
        'status': NEW.STATUS, 'reference_sha256': A.REFERENCE_SHA,
        'locked_e46_sha256': A.ASSET_SHA,
        'candidate_source_sha256': hashlib.sha256(Path(NEW.__file__).read_bytes()).hexdigest(),
        'baseline_source_sha256': hashlib.sha256(Path(OLD.__file__).read_bytes()).hexdigest(),
        'candidate': NEW.calibration_receipt(),
        'new_shared_parameters': ['constant focal length', 'static road yaw', 'static road lateral placement'],
        'fit_semantics': {
            'optics': 'Native 6 optical centres, exact source frames; sigma6/7/8px',
            'glass': 'Original front-glass vertices136/163; source upper corners sigma10px',
            'tires': 'Lower-confidence native contact anchors; sigma15px, residual not forced to zero',
            'road': 'Both visible paint traces at1350/1500/1700/1850px, sigma12px',
            'world': 'Existing source F166 roof observations, not old inferred world pins',
        },
        'numeric_validation': {
            'sample_scope_with_native_shutter': [143.825, 185.175],
            'car_first_four_fields_exactly_equal': bool(all_same),
            'all_camera_states_finite': bool(finite),
            'max_camera_orthonormal_error': max_basis_error,
            'baseline_globals_unchanged': old_constants_preserved,
            'F166_context_calibration_roundtrip_max_pixels': roundtrip_max,
            'roundtrip_is_not_independent_visual_evidence': True,
        },
        'rows': rows, 'static_context_anchors': static_anchors,
        'native_visual_pass': False, 'motion_pass': False,
        'no_local_Blender_execution': True,
        'rejected_followup': 'A separate bounded F152 optics/road fit reduced line error but worsened independent body bounds to31.13px; it is not in the candidate.',
        'limits': [
            'The21.50mm lens is a scene inference, not recovered camera metadata.',
            'F156 body bounds trade off5.14px to13.74px and require an actual native canary.',
            'F152 road holdout27.07px remains open; do not accept full144..185 motion from three still frames.',
            'Static facades/palms are authored once;156/181 parallax and verticals are independent review targets.',
            'Heights/bases/depths and detail topology are retained; inferred front widths and placement follow the single F166 calibration.',
        ],
    }
    Path(args.output).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'validation': report['numeric_validation'],
                      'rows': [{'frame': row['frame'],
                                **{name: {key: value for key, value in row[name].items()
                                          if 'rms' in key}
                                   for name in ('baseline', 'candidate')}} for row in rows]}, indent=2))


if __name__ == '__main__':
    main()
