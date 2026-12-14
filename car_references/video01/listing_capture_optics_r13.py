"""One fixed S07 listing-capture crop, inferred from sparse native/source points.

The independent same-frame Blender camera already exists. This changes only
its focal length and principal point. The phone, native UV layout, main camera,
vehicle and world remain untouched. No source image is a runtime input.
"""
from __future__ import annotations

import math

SCHEMA = 'V01_S07_FIXED_LISTING_CAPTURE_OPTICS_R13'
LENS_RATIO = 1.071846368627365
LENS_MM = 55.73601116862298
SHIFT_X = 0.03791730794013066
SHIFT_Y = -0.057918837261176595
BASELINE_SOURCE = '3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf'


def refine_listing_capture_camera(capture, main_camera, frame):
    if isinstance(frame, bool) or not math.isfinite(float(frame)) or not 125 <= float(frame) <= 151:
        raise ValueError('S07 fixed capture optics require absolute frame125..151')
    if capture is main_camera or capture.type != 'CAMERA' or capture.parent is not None:
        raise RuntimeError('Refine only the independent S07 native listing camera')
    if capture.get('object_id') != 's07_listing_capture_camera' or capture.get('fixed_listing_optics_r13'):
        raise RuntimeError('Unexpected or already refined S07 capture owner')
    data = capture.data
    if (data == main_camera.data or data.type != 'PERSP' or data.sensor_fit != 'VERTICAL'
            or abs(float(data.sensor_height)-36.) > 1e-7
            or abs(float(data.lens)-52.) > 1e-7
            or abs(float(data.shift_x)) > 1e-9 or abs(float(data.shift_y)) > 1e-9):
        raise RuntimeError('S07 capture optics differ from the measured52mm vertical-sensor baseline')
    original_matrix = tuple(float(v) for row in capture.matrix_world for v in row)
    main_matrix = tuple(float(v) for row in main_camera.matrix_world for v in row)
    if max(abs(a-b) for a,b in zip(original_matrix, main_matrix)) > 1e-6:
        raise RuntimeError('S07 retained capture world vantage differs from the measurement basis')
    main_optics = (float(main_camera.data.lens), float(main_camera.data.shift_x), float(main_camera.data.shift_y))
    data.lens = LENS_MM
    data.shift_x = SHIFT_X
    data.shift_y = SHIFT_Y
    capture['fixed_listing_optics_r13'] = SCHEMA
    capture['role'] = 'Independent same-frame listing image with one fixed optical crop; not the tilted handheld lens'
    if (tuple(float(v) for row in capture.matrix_world for v in row) != original_matrix
            or tuple(float(v) for row in main_camera.matrix_world for v in row) != main_matrix
            or (float(main_camera.data.lens), float(main_camera.data.shift_x), float(main_camera.data.shift_y)) != main_optics):
        raise RuntimeError('Fixed capture refinement changed a protected world vantage or main optics')
    return {
        'schema': SCHEMA, 'frame_zero_based': int(frame),
        'status': 'CANDIDATE_PENDING_ACTUAL_GITHUB_NATIVE_AND_MOTION_REVIEW',
        'baseline_native_source': BASELINE_SOURCE, 'baseline_native_run': 49186658948,
        'calibration_frame': 125, 'independent_holdout_frame': 141,
        'measurement': 'Three sparse same-semantic halo/hub centres; no source pixels or dense field',
        'inferred_parameters': {'lens_ratio': LENS_RATIO, 'lens_mm': float(data.lens),
                                'shift_x': float(data.shift_x), 'shift_y': float(data.shift_y)},
        'sensor_fit': data.sensor_fit, 'sensor_height_mm': float(data.sensor_height),
        'fixed_throughout_absolute_frame_range': [125, 151],
        'capture_world_matrix_unchanged': True, 'main_camera_unchanged': True,
        'phone_shape_pose_ui_uv_unchanged': True, 'scene_photograph_only': True,
        'handheld_lens_optics_claimed': False, 'reference_pixels_used': False,
        'visual_pass': False, 'motion_pass': False,
    }
