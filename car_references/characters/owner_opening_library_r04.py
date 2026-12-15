"""Inactive S01 source component library, retaining the F6 head/torso.

The original unrendered grip was offset from exact F6 source. Only the
visible grip, cuff and sleeve are re-authored here. The camera-facing palm
and the wrapped fingertip fragments are parts of one observed hand, not
evidence for a second invented arm. Head/neck/hood keep their own uniform
source track; source-observed wrist/arm changes use separate curve keys.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
import re

from .artwork_r01 import shape, stroke
from .native_candidate import transform_path, _point
from .owner_opening_tracks_r04 import head_placement_at, receipt_at, wrapped_fingers_at

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
AVAILABLE_CANONICAL_FRAMES = [0, 6, 9, 14]
S01_PALETTE = {
    "ink": "090402", "skin": "D9AF9F", "skin_lit": "D9AF9F",
    "skin_shade": "DCA390", "hair": "3F241B", "hair_shade": "311D16",
    "red": "D93325", "red_shade": "C90A02", "red_deep": "B70700",
    "white": "FBFBF8",
}
_REMOVED_GROUPS = {"far_steering_arm", "far_steering_hand", "near_steering_arm", "near_steering_hand"}
_NUMBER = r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?"

# Independently authored source curves, in each key's actual 540x960 source
# coordinates. Matching commands permit small between-key contour morphs.
# No affine width scaling is used to create the later, rounder palm view.
_SLEEVE = {
    0: "M 213.5 481.5 C 235 489 258.5 502 277.5 508.5 C 295 506.5 315 495 332 489 L 356 490 L 347 516 L 294 527 C 257 529 228 518 204.5 505.5 L 207.5 497.5 Z",
    6: "M 199.5 478.5 C 220 486 247 501 266 507 C 284 510 309 500 326 499 L 352 501 L 342 524 L 291 535 C 246 536 211 518 187.5 505.5 L 191.5 496.5 Z",
    9: "M 196.5 479.5 C 220 487 251 502 270 510 C 289 514 308 508 327 507 L 353 509 L 341 536 L 285 542 C 242 540 211 522 182.5 507.5 L 187.5 498.5 Z",
    14: "M 188.5 483.5 C 212 490 247 509 270 514 C 289 517 311 516 329 516 L 351 520 L 340 548 L 285 555 C 242 552 209 530 177 514 L 182 503.5 Z",
}
_SLEEVE_SHADE = {
    0: "M 209 500 C 231 511 255 520 280 520 L 313 517 L 351 506 L 347 516 L 294 525 C 258 527 229 516 205 505 Z",
    6: "M 193 500 C 213 512 239 524 266 525 L 302 523 L 346 515 L 342 524 L 291 533 C 246 534 211 516 189 505 Z",
    9: "M 188 502 C 211 514 239 530 267 531 L 301 530 L 345 527 L 341 536 L 285 540 C 242 538 211 520 184 507 Z",
    14: "M 182 509 C 207 523 238 541 266 544 L 302 544 L 345 539 L 340 548 L 285 553 C 242 550 210 528 178 514 Z",
}
_CUFF = {
    0: "M 210 480.3 L 215.3 482.1 L 207 507.4 L 201.5 504.7 Z",
    6: "M 195.5 477.3 L 201.3 479.3 L 190 507.3 L 184.3 504.7 Z",
    9: "M 192.3 477.6 L 198.5 480.1 L 185 509.4 L 179.2 506.6 Z",
    14: "M 183.7 481.2 L 190.4 483.7 L 179.5 516.1 L 172.8 513.4 Z",
}
_PALM = {
    0: "M 191.3 477 C 195 477.5 202.5 481.3 208.8 484.9 C 208 488 206 492.4 203.5 496 C 199 495 195.1 491.5 193.4 488.5 C 192.5 486.8 193.1 484.8 194.5 483.8 C 193.8 481.9 192.8 480.2 192 478.9 C 191.6 478 191.3 477.3 191.3 477 Z",
    6: "M 173.4 474.6 C 179 475.4 186.8 479.5 194.5 483.7 C 193.4 488.2 191.9 493.6 189.7 497.1 C 184.4 497.2 179 494.1 176.8 491.1 C 175.3 488.7 175.8 486.5 177.3 485 C 176.4 482.8 175.4 480.9 174.7 478.8 C 174.1 477.4 173.6 475.3 173.4 474.6 Z",
    9: "M 163 477.2 C 169.6 474.9 179.1 479.7 189.6 484.3 C 189.5 488.3 187.4 494.7 184.8 498.5 C 179.9 500 172.7 497.4 169.5 494.4 C 167.4 492.4 167.5 489.5 169 487.9 C 167.4 485.3 166.2 482.8 165.1 480.5 C 164.3 479.2 163.6 478 163 477.2 Z",
    14: "M 150.5 483.5 C 156 480.4 163.6 482.3 170 484.5 C 175.7 485.6 180 488 183 490.4 C 181.4 496 180.1 502.4 177.2 507 C 171.3 508.5 164.5 507.3 162.7 503 C 161.5 499.8 158.7 499.3 156.1 497.1 C 154 493.5 152.6 488.3 150.5 483.5 Z",
}
_THUMB = {
    0: "M 194.4 483.1 C 196 481.3 198.6 483.9 200 485.1",
    6: "M 177.4 484.9 C 179.8 482.8 181.2 484.8 183.7 485.5",
    9: "M 169 487.9 C 171.4 485.2 173.1 486 176.3 487.3",
    14: "M 159 498.6 C 163 494.8 165.2 494.6 168.2 495.9",
}
_UPPER_FINGER_FOLD = {
    9: "M 162.8 478.8 C 164 480.1 164.8 481.6 165.4 483.2",
    14: "M 154.1 490.5 C 155.2 488.8 155.6 488.5 156.2 488.4",
}
_PALM_CONTACT = {0: [195.2, 485.], 6: [178.5, 486.8], 9: [170.5, 490.], 14: [157.8, 494.]}
# Pressure-pad markers within the unchanged source palm contour, witnessed
# against the evaluated licensed steering rim. These do not move the art.
# F10–14 use the separately declared wrist registration below. The exact-ray
# and native plane-clearance guards remain unchanged.
_NATIVE_PALM_PAD_CANVAS = {
    5: [180.4833333333, 487.0], 6: [176.9, 487.5],
    7: [173.8333333333, 488.8666666667],
    8: [170.9666666667, 490.4333333333], 9: [168.5, 491.8],
}
_ARM_JOINTS = {
    0: {"wrist": [205., 490.], "elbow": [278., 517.], "shoulder": [349., 500.]},
    6: {"wrist": [192., 489.], "elbow": [270., 521.], "shoulder": [345., 509.]},
    9: {"wrist": [187., 490.], "elbow": [270., 526.], "shoulder": [346., 518.]},
    14: {"wrist": [178., 497.], "elbow": [270., 536.], "shoulder": [344., 530.]},
}
# Bounded native registration of the unchanged late palm contour. This is
# a unit-scale wrist rotation, not a recovered 3D skeleton or source match
# claim. The wrist, sleeve, cuff, head and earlier F0–9 art stay fixed. Each
# pressure pad lies inside the original palm, away from the wrist, and the
# rotated pad must still hit the actual evaluated steering rim.
_LATE_WRIST_REGISTRATION = {
    10: {"rotation_degrees": -10.5, "source_pressure_pad_canvas": [163.9, 483.7]},
    11: {"rotation_degrees": -10.5, "source_pressure_pad_canvas": [162.0, 486.8]},
    12: {"rotation_degrees": -10.5, "source_pressure_pad_canvas": [159.9, 489.5]},
    13: {"rotation_degrees": -10.5, "source_pressure_pad_canvas": [158.2, 492.7]},
    14: {"rotation_degrees": -9.0, "source_pressure_pad_canvas": [156.1, 494.9]},
}


def _interval(keys, frame):
    ordered = sorted(keys)
    if frame in keys:
        return frame, frame, 0.
    for lo, hi in zip(ordered, ordered[1:]):
        if lo <= frame <= hi:
            return lo, hi, (frame-lo)/(hi-lo)
    raise ValueError("Source component evaluated outside its observed keys")


def _point_at(keys, frame):
    lo, hi, t = _interval(keys, frame)
    return [(1.-t)*keys[lo][i]+t*keys[hi][i] for i in (0, 1)]


def _late_wrist_registration(frame):
    configuration = _LATE_WRIST_REGISTRATION.get(frame)
    if configuration is None:
        return None
    wrist = _point_at({key: joints["wrist"] for key, joints in _ARM_JOINTS.items()}, frame)
    transform = {"scale": 1., "rotation_degrees": configuration["rotation_degrees"],
                 "translation_canvas": [0., 0.], "pivot_canvas": wrist}
    source_pad = list(configuration["source_pressure_pad_canvas"])
    return {"schema": "CAR_S01_LATE_WRIST_REGISTRATION_R09", "frame": frame,
            "kind": "UNIT_SCALE_SOURCE_PALM_ROTATION_ABOUT_FIXED_SOURCE_WRIST",
            "transform": transform, "source_pressure_pad_canvas": source_pad,
            "registered_pressure_pad_canvas": _point(source_pad, transform),
            "affected_group": "steering_grip_palm", "source_contour_controls_reauthored": False,
            "source_palm_scale": 1., "wrist_sleeve_cuff_or_head_moved": False,
            "source_3d_anatomy_recovered": False, "native_contact_binding_checked": False,
            "whole_hand_clearance_pass": False, "native_visual_pass": False, "native_motion_pass": False}


def _path_at(keys, frame):
    lo, hi, t = _interval(keys, frame)
    if lo == hi:
        return keys[lo]
    a = re.findall(r"[MLCZ]|"+_NUMBER, keys[lo])
    b = re.findall(r"[MLCZ]|"+_NUMBER, keys[hi])
    if len(a) != len(b):
        raise RuntimeError("Source contour command correspondence changed")
    out = []
    for left, right in zip(a, b):
        if left in "MLCZ":
            if left != right:
                raise RuntimeError("Source contour operator correspondence changed")
            out.append(left)
        else:
            out.append(format((1.-t)*float(left)+t*float(right), ".10g"))
    return " ".join(out)


@lru_cache(maxsize=1)
def _retained_foundation():
    from .owner_pose_library_r03 import s01_profile_body, s01_profile_face, s01_expression_at
    body = s01_profile_body()
    faces = {frame: s01_profile_face(frame) for frame in range(15)}
    expressions = {frame: s01_expression_at(frame) for frame in range(15)}
    bundle = {"body": body, "faces": faces, "expressions": expressions}
    digest = hashlib.sha256(json.dumps(bundle, sort_keys=True).encode()).hexdigest()
    from .owner_opening_tracks_r04 import FOUNDATION_DATA_SHA256
    if digest != FOUNDATION_DATA_SHA256:
        raise RuntimeError("Retained S01 head/torso/expression foundation changed without source re-audit")
    return body, faces, expressions


def drawing_at(frame):
    if not _valid_frame(frame):
        raise ValueError("S01 source drawing requires integer frame0–14")
    frame = int(frame)
    body, faces, expressions = _retained_foundation()
    placement = head_placement_at(frame)
    retained = [dict(row) for row in body if row["group"] not in _REMOVED_GROUPS]
    retained += [dict(row) for row in faces[frame]]
    for row in retained:
        row["path"] = transform_path(row["path"], **placement)
        row["outline_width"] *= placement["scale"]
    rows = [
        shape("S01 measured sleeve source contour", _path_at(_SLEEVE, frame), "red", 5, "steering_arm", 3.2),
        shape("S01 measured sleeve lower cloth plane", _path_at(_SLEEVE_SHADE, frame), "red_shade", 6, "steering_arm"),
        shape("S01 measured black cuff opening", _path_at(_CUFF, frame), "ink", 8, "steering_arm"),
        shape("S01 source single-grip camera-facing palm", _path_at(_PALM, frame), "skin", 9, "steering_grip_palm", 1.8),
        stroke("S01 source single-grip thumb fold", _path_at(_THUMB, frame), 9.2, "steering_grip_palm", .85),
    ]
    if frame >= 9:
        rows.append(stroke("S01 late source upper finger fold", _path_at(_UPPER_FINGER_FOLD, frame),
                           9.25, "steering_grip_palm", .75))
    for index, (x, y, width, height) in enumerate(wrapped_fingers_at(frame)):
        left, right, top, bottom = x-width/2, x+width/2, y-height/2, y+height/2
        path = (f"M {left:.6f} {top:.6f} C {x:.6f} {top-.25:.6f} {right:.6f} {top+.3:.6f} {right:.6f} {y:.6f} "
                f"L {right:.6f} {bottom:.6f} C {x:.6f} {bottom+.3:.6f} {left:.6f} {bottom-.1:.6f} {left:.6f} {y:.6f} Z")
        rows.append(shape("S01 same-grip wrapped fingertip "+str(index+1), path, "skin", 2,
                          "steering_grip_wrapped_fingers", .5))
    registration = _late_wrist_registration(frame)
    if registration is not None:
        for row in rows:
            if row["group"] == registration["affected_group"]:
                row["path"] = transform_path(row["path"], **registration["transform"])
    return rows+retained


def _valid_frame(frame):
    return (not isinstance(frame, bool) and isinstance(frame, (int, float))
            and math.isfinite(frame) and int(frame) == frame and 0 <= frame <= 14)


def get_pose_spec(shot_id, frame):
    if shot_id not in ("S01", "V01_S01") or not _valid_frame(frame):
        return None
    frame = int(frame)
    _, _, expressions = _retained_foundation()
    placement = head_placement_at(frame)
    head_pivot = _point([340., 485.], placement)
    body_pivot = _point([340., 518.], placement)
    contacts = {"single_grip_palm_rim_border": list(_NATIVE_PALM_PAD_CANVAS.get(
        frame, _point_at(_PALM_CONTACT, frame)))}
    registration = _late_wrist_registration(frame)
    evidence = receipt_at(frame)
    if registration is not None:
        contacts["single_grip_palm_rim_border"] = registration["registered_pressure_pad_canvas"]
        evidence["native_wrist_registration"] = registration
    groups = {"single_grip_palm_rim_border": "steering_grip_palm"}
    layers = {"single_grip_palm_rim_border": 9}
    if wrapped_fingers_at(frame):
        x, y, width, _ = wrapped_fingers_at(frame)[0]
        contacts["same_grip_wrapped_rim_border"] = [x+.2*width, y]
        groups["same_grip_wrapped_rim_border"] = "steering_grip_wrapped_fingers"
        layers["same_grip_wrapped_rim_border"] = 2
    joint_keys = {name: {key: values[name] for key, values in _ARM_JOINTS.items()}
                  for name in ("wrist", "elbow", "shoulder")}
    identity = {"scale": 1., "rotation_degrees": 0., "translation_canvas": [0., 0.], "pivot_canvas": head_pivot}
    return {
        "factory": lambda: drawing_at(frame), "drawing_id": "owner_s01_source_components_F"+str(frame),
        "reference_frame": 6, "frames": [0, 14], "view": "source_left_profile_driver_aperture",
        "palette": dict(S01_PALETTE),
        "palette_status": "RETAINED_F6_PROFILE_TARGETS_PENDING_NATIVE_SOURCE_COMPARISON",
        "expression": "/".join(expressions[frame].values()),
        "head_pivot": head_pivot, "body_pivot": body_pivot,
        "eye_centres_canvas": {"visible_near": _point([323., 446.], placement)},
        "head_landmarks_canvas": {name: _point(point, placement) for name, point in
                                  {"crown_inferred_under_roof": [356., 389.], "chin": [312., 498.], "neck": [343., 502.]}.items()},
        "contact_landmarks_canvas": contacts, "contact_groups": groups, "contact_layers": layers,
        "contact_binding_status": "EXPLICIT_NATIVE_PLANE_CONTACTS",
        "native_plane_contacts": [{"landmark": name, "group": groups[name], "clearance_m": .0015,
                                   "surface": {"owner_root": "V01_E46_ROOT", "source_part_contains": "/steering-wheel-rim_"}}
                                  for name in contacts],
        "source_arm_landmarks_canvas": {name: _point_at(keys, frame) for name, keys in joint_keys.items()},
        "source_visible_hand_count": 1, "wrapped_finger_fragment_count": len(wrapped_fingers_at(frame)),
        "source_head_component_placement": placement, "measured_placement": identity,
        "source_component_curves_already_in_frame_canvas": True,
        "placement_evidence": evidence, "source_sha256": SOURCE_SHA256,
        "depth_anchor": "driver_seat", "native_parent_anchor": "V01_E46_ROOT",
        "native_dependencies": ["driver_seat", "steering_wheel", "driver_window", "roof", "dashboard", "door_sill"],
        "support_status": "ONE_VISIBLE_SEATED_STEERING_ARM_SINGLE_GRIP_PALM_AND_WRAPPED_FINGERS_NATIVE_RIM_AND_WRIST_VALIDATION_PENDING",
        "gaze_status": "SOURCE_PROFILE_ROAD_GAZE_EXACT_BLINK1_2_NO_SEPARATE_IRIS_TARGET_CLAIM",
        "native_arm_segment_lengths_checked": False, "native_contact_binding_checked": False,
        "contact_pass": False, "native_visual_pass": False, "native_motion_pass": False,
        "production_activation": False,
        "warning": "Retained F6 head/torso/face with independent source component tracks. Source curve morph is a projected drawing method, not recovered 3D skeletal motion. Rim descriptors are candidates and must hit the real evaluated rim; then check whole-hand penetration, cuff continuity and arm lengths. The wrapped fingertip fragments are the same grip and become source-occluded from F9; no hidden second arm is added.",
    }
