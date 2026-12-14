"""Two-frame incoming S08 admission, explicitly inferred beneath source fade.

The retained visible source head/grip family is unchanged. F142/143 use
exactly the existing early144 placement, itself a first-visible147 hold
inference. No unobserved face, limb motion or alpha is invented here.
"""
from __future__ import annotations
from .owner_cabin_source_tracks_r03 import placement_at as existing_placement,receipt_at as existing_receipt


def _frame(frame):
    if isinstance(frame,bool) or not isinstance(frame,(int,float)) or int(frame)!=frame or int(frame) not in (142,143):
        raise ValueError('S08 fade-entry extension owns only source frames142 and143')
    return int(frame)


def placement_at(frame):
    _frame(frame)
    return existing_placement('V01_S08',144)


def receipt_at(frame):
    frame=_frame(frame);record=existing_receipt('V01_S08',144)
    record.update(schema='CAR_S08_EARLY_FADE_HOLD_INFERENCE_R04',frame=frame,
        kind='EXISTING_FIRST_VISIBLE_HOLD_EXTENDED_UNDER_SOURCE_DISSOLVE',
        retained_placement_frame=144,underlying_first_visible_registration_frame=147,
        source_frame_head_directly_measurable=False,new_pose_drawing_authored=False,
        source_fade_onset_observed_frame=142,alpha_owner='EXISTING_NATIVE_DRIVER',
        actual_native_scene_frame=frame,native_contact_binding_checked=False)
    return record
