"""Bounded S08 late grip registration to one actual native rim pad.

The observed hand/finger contour is translated rigidly in the source canvas.
Only its tiny red cuff articulates between the unchanged body and wrist.
This is layered drawing support, not a full3D anatomy or motion acceptance.
"""
from __future__ import annotations
from .native_candidate import transform_path

SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
SOURCE_CUFF_PATH = 'M 340 454 L 347 456 L 350 460 L 347 463 L 341 461 Z'
SOURCE_PRESSURE_PAD = (335., 458.)
NATIVE_RIM_PAD_CAR_LOCAL_M = [0.445010781288147, -0.4319940209388733, 1.0327914953231812]
_SOURCE_HAND_PLACEMENT = {173: {'canonical_translation': [-0.8408371210098267, 1.507896900177002], 'actual_canvas_translation': [-0.84344482421875, 1.596832275390625], 'source_hand_translation_canvas_px': 1.8058993741704468}, 174: {'canonical_translation': [-1.1392128467559814, 2.51930832862854], 'actual_canvas_translation': [-1.12054443359375, 2.684478759765625], 'source_hand_translation_canvas_px': 2.908959612504707}, 175: {'canonical_translation': [-1.4958292245864868, 3.543951988220215], 'actual_canvas_translation': [-1.46636962890625, 3.799285888671875], 'source_hand_translation_canvas_px': 4.072445594232163}, 176: {'canonical_translation': [-2.094205856323242, 4.439939498901367], 'actual_canvas_translation': [-2.065673828125, 4.777496337890625], 'source_hand_translation_canvas_px': 5.204947533320147}, 177: {'canonical_translation': [-2.650320053100586, 4.8477911949157715], 'actual_canvas_translation': [-2.646575927734375, 5.238037109375], 'source_hand_translation_canvas_px': 5.868679298893136}, 178: {'canonical_translation': [-3.064995288848877, 4.703948974609375], 'actual_canvas_translation': [-3.1026611328125, 5.130706787109375], 'source_hand_translation_canvas_px': 5.995886743805578}, 179: {'canonical_translation': [-3.3370468616485596, 4.472805976867676], 'actual_canvas_translation': [-3.41290283203125, 4.914703369140625], 'source_hand_translation_canvas_px': 5.983495104771395}, 180: {'canonical_translation': [-3.470097064971924, 4.277104377746582], 'actual_canvas_translation': [-3.58428955078125, 4.745849609375], 'source_hand_translation_canvas_px': 5.947286791834254}, 181: {'canonical_translation': [-3.5743844509124756, 4.434039115905762], 'actual_canvas_translation': [-3.69122314453125, 4.931182861328125], 'source_hand_translation_canvas_px': 6.159682890049555}, 182: {'canonical_translation': [-3.8269548416137695, 5.035635471343994], 'actual_canvas_translation': [-3.9501953125, 5.64208984375], 'source_hand_translation_canvas_px': 6.88746837186388}, 183: {'canonical_translation': [-4.395672798156738, 6.3027520179748535], 'actual_canvas_translation': [-4.510955810546875, 7.10601806640625], 'source_hand_translation_canvas_px': 8.41690046785144}, 184: {'canonical_translation': [-4.913827896118164, 7.818109035491943], 'actual_canvas_translation': [-5.007843017578125, 8.81500244140625], 'source_hand_translation_canvas_px': 10.138183299788833}, 185: {'canonical_translation': [-5.934125900268555, 9.463541984558105], 'actual_canvas_translation': [-5.985321044921875, 10.810546875], 'source_hand_translation_canvas_px': 12.35685987959661}}


def placement(frame):
    if isinstance(frame, bool) or int(frame) != frame or frame not in _SOURCE_HAND_PLACEMENT:
        raise ValueError('Late S08 grip support is scoped to integer source frames173--185')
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
        raise RuntimeError('Late S08 source hand/cuff structure differs from its observed family')
    return result


def evidence(frame):
    pose = placement(frame)
    return {'schema': 'CAR_S08_LATE_NATIVE_RIM_SOURCE_HAND_REGISTRATION_R11',
            'source_video_sha256': SOURCE_SHA256, **pose,
            'native_surface': 'V01_E46_ROOT / steering-wheel-rim',
            'fixed_pressure_point_car_local_m': list(NATIVE_RIM_PAD_CAR_LOCAL_M),
            'source_head_body_and_hand_contour_shape_preserved': True,
            'only_small_red_cuff_articulated': True,
            'transparent_windshield_retained': True,
            'observed_source_frames': [173, 185],
            'sampled_native_hand_contour_points': 38,
            'sampled_opaque_car_contour_occlusions': 0,
            'full3d_anatomy_or_full_mesh_collision_pass': False,
            'native_visual_or_motion_pass': False}
