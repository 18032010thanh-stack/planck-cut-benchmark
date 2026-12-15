"""Bounded S08 transition grip registration to one actual native rim pad.

The observed hand/finger contour is translated rigidly in the source canvas.
Only its tiny red cuff articulates between the unchanged body and wrist.
This is layered drawing support, not a full3D anatomy or motion acceptance.
"""
from __future__ import annotations
from .native_candidate import transform_path

SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
SOURCE_CUFF_PATH = 'M 340 454 L 347 456 L 350 460 L 347 463 L 341 461 Z'
SOURCE_PRESSURE_PAD = (337., 456.)
NATIVE_RIM_PAD_CAR_LOCAL_M = [0.445010781288147, -0.4319940209388733, 1.0327914953231812]
_SOURCE_HAND_PLACEMENT = {148: {'canonical_translation': [4.036942958831787, -10.136415481567383], 'actual_canvas_translation': [3.97882080078125, -9.50262451171875], 'source_hand_translation_canvas_px': 10.301984662443907}, 149: {'canonical_translation': [5.880753993988037, -8.036731719970703], 'actual_canvas_translation': [5.392425537109375, -7.2005615234375], 'source_hand_translation_canvas_px': 8.995906852738607}}


def placement(frame):
    if isinstance(frame, bool) or int(frame) != frame or frame not in _SOURCE_HAND_PLACEMENT:
        raise ValueError('Early S08 grip support is scoped to integer source frames148/149')
    row = _SOURCE_HAND_PLACEMENT[int(frame)]
    dx, dy = row['canonical_translation']
    return {'frame': int(frame), 'canonical_translation': [dx, dy],
            'pressure_marker_canvas': [SOURCE_PRESSURE_PAD[0]+dx, SOURCE_PRESSURE_PAD[1]+dy],
            'actual_canvas_translation': list(row['actual_canvas_translation']),
            'source_hand_translation_canvas_px': row['source_hand_translation_canvas_px']}


def articulate(source_rows, frame):
    pose = placement(frame)
    dx, dy = pose['canonical_translation']
    result = []
    cuff_count = hand_count = 0
    for source in source_rows:
        row = dict(source)
        if row['group'] == 'wheel_hand':
            row['path'] = transform_path(row['path'], scale=1., rotation_degrees=0.,
                translation_canvas=[dx, dy], pivot_canvas=[0., 0.])
            hand_count += 1
        elif row['group'] == 'wheel_arm':
            if row['path'] != SOURCE_CUFF_PATH or row['stroke'] or row['color'] != 'red':
                raise RuntimeError('The observed S08 source cuff changed')
            # Keep the torso attachment fixed and move the wrist opening with
            # the rigid hand. Intermediate cloth corners bend halfway; there
            # is no independent finger scale, redraw, or concealed hand gap.
            points = [(340.+dx, 454.+dy), (347.+dx*.5, 456.+dy*.5),
                      (350., 460.), (347.+dx*.5, 463.+dy*.5),
                      (341.+dx, 461.+dy)]
            row['path'] = ' '.join(('M' if i == 0 else 'L')+' %.9f %.9f'%point
                                   for i, point in enumerate(points))+' Z'
            cuff_count += 1
        result.append(row)
    if cuff_count != 1 or hand_count != 2:
        raise RuntimeError('Early S08 source hand/cuff structure differs from its observed family')
    return result


def evidence(frame):
    pose = placement(frame)
    return {'schema': 'CAR_S08_TRANSITION_NATIVE_RIM_SOURCE_HAND_REGISTRATION_R11',
            'source_video_sha256': SOURCE_SHA256, **pose,
            'native_surface': 'V01_E46_ROOT / steering-wheel-rim',
            'fixed_pressure_point_car_local_m': list(NATIVE_RIM_PAD_CAR_LOCAL_M),
            'source_head_body_and_hand_contour_shape_preserved': True,
            'only_small_red_cuff_articulated': True,
            'transparent_windshield_retained': True,
            'observed_source_frames': [148, 149],
            'sampled_native_hand_contour_points': 38,
            'sampled_opaque_car_contour_occlusions': 0,
            'full3d_anatomy_or_full_mesh_collision_pass': False,
            'native_visual_or_motion_pass': False}
