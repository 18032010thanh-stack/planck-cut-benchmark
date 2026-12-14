"""Read-only epipolar diagnostic from frozen, source-only S08 matches.

No Blender, image generation, camera solve, world solve, or production edit.
Run from any directory; prints JSON unless --output PATH is supplied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
from car_references.video01 import sunset_camera_r13 as camera


def basis(frame):
    return tuple(np.asarray(value, dtype=float)
                 for value in camera.camera_basis(frame))


FOCAL = 1920.0 * camera.LENS_MM / camera.SENSOR_HEIGHT_MM


def ray(pixel, frame):
    origin, forward, right, up = basis(frame)
    value = (forward + (pixel[0] - 540.0) / FOCAL * right
             - (pixel[1] - 960.0) / FOCAL * up)
    return origin, value / np.linalg.norm(value)


def project(point, frame):
    origin, forward, right, up = basis(frame)
    value = np.asarray(point) - origin
    depth = float(value @ forward)
    if abs(depth) < 1e-9:
        raise ValueError('Projective test point is on the camera plane')
    return np.array([540.0 + FOCAL * (value @ right) / depth,
                     960.0 - FOCAL * (value @ up) / depth])


def epipolar_line(pixel, from_frame, to_frame):
    origin, direction = ray(pixel, from_frame)
    # Every finite-depth point along this reference ray lies on this same
    # target-image line. These two depths construct the line; no depth is fit.
    a = np.r_[project(origin + 20.0 * direction, to_frame), 1.0]
    b = np.r_[project(origin + 200.0 * direction, to_frame), 1.0]
    line = np.cross(a, b)
    length = np.linalg.norm(line[:2])
    if length < 1e-9:
        raise ValueError('Degenerate camera translation for this diagnostic')
    return line / length


def summary(values):
    a = np.asarray(values, dtype=float)
    return {'count': len(a), 'min_px': float(a.min()),
            'p5_px': float(np.percentile(a, 5)),
            'median_px': float(np.median(a)),
            'p95_px': float(np.percentile(a, 95)),
            'max_px': float(a.max())}


def audit():
    data_path = HERE / 'SOURCE_STATIC_MATCHES.json'
    data = json.loads(data_path.read_text())
    camera_path = REPO / data['camera_module']
    camera_hash = hashlib.sha256(camera_path.read_bytes()).hexdigest()
    if camera_hash != data['camera_module_sha256']:
        raise ValueError('This diagnostic is bound to the examined F camera')
    result = {
        'schema': 'V01_S08_R13_READONLY_STATIC_PARALLAX_AUDIT_V1',
        'status': 'CURRENT_RELATIVE_CAMERA_INCONSISTENCY_OBSERVED',
        'camera_sha256': camera_hash,
        'source_match_data_sha256': hashlib.sha256(data_path.read_bytes()).hexdigest(),
        'camera_lens_mm': camera.LENS_MM,
        'sensor_height_mm': camera.SENSOR_HEIGHT_MM,
        'image_resolution': [1080, 1920],
        'epipolar_meaning': 'Minimum target-image Euclidean point error over any projective point depth along each observed source ray; physically admissible depths cannot lower this bound.',
        'source_images_used_for_production': False,
        'world_depths_or_facades_used_to_select_matches': False,
        'production_code_modified': False,
        'sets': [],
    }
    maximum_synthetic_error = 0.0
    maximum_inverse_ray_error = 0.0
    for item in data['sets']:
        errors, manual_errors, signed_errors, selected = [], [], [], []
        first, second = item['from_frame'], item['to_frame']
        for match in item['matches']:
            a, b = match['source_166_xy'], match['target_xy']
            line = epipolar_line(a, first, second)
            signed = float(line @ np.r_[b, 1.0])
            errors.append(abs(signed))
            signed_errors.append(signed)
            origin, direction = ray(a, first)
            for depth in (30.0, 85.0, 350.0):
                exact = project(origin + depth * direction, second)
                maximum_synthetic_error = max(maximum_synthetic_error,
                                              abs(float(line @ np.r_[exact, 1.0])))
            maximum_inverse_ray_error = max(
                maximum_inverse_ray_error,
                float(np.linalg.norm(project(origin + 80.0 * direction, first) - a)))
            if match['manually_reviewed_identity']:
                manual_errors.append(abs(signed))
                selected.append({
                    **match, 'epipolar_distance_px': abs(signed),
                    'target_error_to_nearest_epipolar_point_xy_px':
                        (signed * line[:2]).tolist(),
                })
        result['sets'].append({
            'from_frame': first, 'to_frame': second,
            'mutual_matches': item['mutual_ratio_matches'],
            'homography_selection_rms_px': item['homography_selection_rms_px'],
            'all_automatic_inliers': summary(errors),
            'manually_reviewed_subset': summary(manual_errors),
            'reviewed_pairs': selected,
            'signed_epipolar_distance_range_px':
                [min(signed_errors), max(signed_errors)],
        })
    assert maximum_synthetic_error < 1e-7
    assert maximum_inverse_ray_error < 1e-7
    result['numeric_checks'] = {
        'synthetic_points_at_three_unfitted_depths_max_line_error_px':
            maximum_synthetic_error,
        'inverse_projection_roundtrip_max_error_px': maximum_inverse_ray_error,
        'passed': True,
    }
    result['limits'] = [
        'No unique camera repair is inferred from these narrow-band facade points.',
        'At F181, depth-only or palm-only changes cannot repair the measured error.',
        'No local production render or motion acceptance was performed.',
    ]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    text = json.dumps(audit(), indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end='')
