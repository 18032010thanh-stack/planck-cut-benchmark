"""Source-aligned S12 finger witnesses and tiny wrist registration offsets.

The actual licensed tire, its held rolling states, camera and all support
semantics stay unchanged. Hands move rigidly only where the observed source
contour has a small native gap; matching sleeve-opening controls follow.
Frame241 retains its separately reviewed source/native fingertip recipe.
"""
from __future__ import annotations
import math
import re
from .native_candidate import transform_path

SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
_CONTACT_PADS = {234: {'wheel_far_grip': [421.0, 369.25], 'wheel_near_grip': [486.0, 369.5]}, 235: {'wheel_far_grip': [409.0, 365.5], 'wheel_near_grip': [454.0, 370.25]}, 236: {'wheel_far_grip': [392.25, 365.5], 'wheel_near_grip': [426.0, 372.25]}, 237: {'wheel_far_grip': [392.25, 365.5], 'wheel_near_grip': [426.0, 372.25]}, 238: {'wheel_far_grip': [357.25, 365.25], 'wheel_near_grip': [390.25, 372.0]}, 239: {'wheel_far_grip': [334.0, 367.0], 'wheel_near_grip': [378.25, 383.25]}, 240: {'wheel_far_grip': [334.0, 367.0], 'wheel_near_grip': [378.25, 383.25]}, 242: {'wheel_far_grip': [309.75, 369.25], 'wheel_near_grip': [365.75, 399.5]}, 243: {'wheel_far_grip': [309.75, 369.25], 'wheel_near_grip': [365.75, 399.5]}, 244: {'wheel_far_grip': [327.0, 375.0], 'wheel_near_grip': [366.5, 400.25]}, 245: {'wheel_far_grip': [327.0, 375.0], 'wheel_near_grip': [366.5, 400.25]}, 246: {'wheel_far_grip': [327.0, 375.0], 'wheel_near_grip': [366.5, 400.25]}}
_HAND_TRANSLATIONS = {234: {'wheel_hand_far': [0.0, 1.25]}, 235: {'wheel_hand_far': [0.0, 2.5]}, 236: {'wheel_hand_near': [0.0, 1.25]}, 237: {'wheel_hand_near': [0.0, 1.25]}, 238: {'wheel_hand_near': [-0.25, 1.0]}, 244: {'wheel_hand_near': [-1.5, 1.25]}, 245: {'wheel_hand_near': [-1.5, 1.25]}, 246: {'wheel_hand_near': [-1.5, 1.25]}}
_CUFF_CONTROL_OFFSETS = {234: {'wheel_arm_far': {(460.0, 358.0): [0.0, 1.25], (458.0, 349.0): [0.0, 1.25]}}, 235: {'wheel_arm_far': {(448.0, 353.0): [0.0, 2.5], (446.0, 344.0): [0.0, 2.5]}}, 236: {'wheel_arm_near': {(458.0, 393.0): [0.0, 1.25], (452.0, 390.0): [0.0, 1.25], (456.0, 357.0): [0.0, 1.25], (460.0, 384.0): [0.0, 1.25], (462.0, 361.0): [0.0, 1.25]}}, 238: {'wheel_arm_near': {(425.0, 391.0): [-0.25, 1.0], (423.0, 358.0): [-0.25, 1.0], (431.0, 381.0): [-0.25, 1.0], (430.0, 361.0): [-0.25, 1.0]}}, 244: {'wheel_arm_near': {(411.0, 380.0): [-1.5, 1.25], (391.0, 360.0): [-1.5, 1.25], (411.0, 374.0): [-1.5, 1.25], (398.0, 359.0): [-1.5, 1.25]}}, 237: {'wheel_arm_near': {(458.0, 393.0): [0.0, 1.25], (452.0, 390.0): [0.0, 1.25], (456.0, 357.0): [0.0, 1.25], (460.0, 384.0): [0.0, 1.25], (462.0, 361.0): [0.0, 1.25]}}, 245: {'wheel_arm_near': {(411.0, 380.0): [-1.5, 1.25], (391.0, 360.0): [-1.5, 1.25], (411.0, 374.0): [-1.5, 1.25], (398.0, 359.0): [-1.5, 1.25]}}, 246: {'wheel_arm_near': {(411.0, 380.0): [-1.5, 1.25], (391.0, 360.0): [-1.5, 1.25], (411.0, 374.0): [-1.5, 1.25], (398.0, 359.0): [-1.5, 1.25]}}}


def contact_pads(frame):
    if isinstance(frame, bool) or int(frame) != frame or int(frame) not in _CONTACT_PADS:
        raise ValueError('Wheel R12 contact evidence excludes241 and is scoped to234--246')
    return {name: list(point) for name, point in _CONTACT_PADS[int(frame)].items()}


def _cuff_controls(path, offsets):
    tokens = re.findall(r'[MLCQZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?', path)
    result = []
    changed = set()
    i = 0
    while i < len(tokens):
        command = tokens[i]
        i += 1
        count = {'M':2, 'L':2, 'C':6, 'Q':4, 'Z':0}[command]
        values = list(map(float, tokens[i:i+count]))
        i += count
        result.append(command)
        for j in range(0, count, 2):
            point = (values[j], values[j+1])
            dx, dy = offsets.get(point, (0., 0.))
            if point in offsets:
                changed.add(point)
            result.extend(('%.9f'%(point[0]+dx), '%.9f'%(point[1]+dy)))
    return ' '.join(result), changed


def articulate(rows, frame):
    frame = int(frame)
    if frame not in _HAND_TRANSLATIONS:
        return rows
    hand_moves = _HAND_TRANSLATIONS[frame]
    cuff_moves = _CUFF_CONTROL_OFFSETS[frame]
    cuff_seen = {group: set() for group in cuff_moves}
    hand_seen = set()
    result = []
    for source in rows:
        row = dict(source)
        group = row['group']
        if group in hand_moves:
            row['path'] = transform_path(row['path'], scale=1., rotation_degrees=0.,
                translation_canvas=hand_moves[group], pivot_canvas=[0., 0.])
            hand_seen.add(group)
        elif group in cuff_moves:
            row['path'], seen = _cuff_controls(row['path'], cuff_moves[group])
            cuff_seen[group].update(seen)
        result.append(row)
    if hand_seen != set(hand_moves) or any(cuff_seen[g] != set(v) for g, v in cuff_moves.items()):
        raise RuntimeError('Wheel R12 source hand or sleeve opening differs from the observed recipe')
    return result


def evidence(frame):
    frame = int(frame)
    pads = contact_pads(frame)
    moves = _HAND_TRANSLATIONS.get(frame, {})
    return {'schema': 'CAR_S12_SOURCE_NATIVE_TIRE_CONTACT_REGISTRATION_R12',
            'frame': frame, 'source_video_sha256': SOURCE_SHA256,
            'source_skin_pressure_pads_canvas': pads,
            'rigid_hand_translation_canvas': {g:list(v) for g,v in moves.items()},
            'maximum_hand_translation_canvas_px': max((math.hypot(*v) for v in moves.values()), default=0.),
            'matching_sleeve_opening_controls_follow_hand': bool(moves),
            'source_head_body_feet_and_hand_contour_shape_preserved': True,
            'original_tire_camera_and_contact_clearance_unchanged': True,
            'frozen241_recipe_untouched': True,
            'full3d_anatomy_or_native_visual_or_motion_pass': False}
