"""Shot-aware visible actor requirements for all623 V01 source frames.

This is a resolver, not a claim that all drawings exist. Missing library
states remain explicit work items. In the native F142--151 transition,
S07 owns the outgoing phone hand and S08 owns the incoming driver. Each
component is built in its actual native shot; the existing transition
driver owns alpha, so this module never adds a second fade.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

from .owner_pose_library_r03 import s01_expression_at,s04_expression_at

SOURCE_FRAME_COUNT = 623
BLACK_FRAMES = frozenset((186,187,201,218,233,247,248,262,263,277,278,291,292,333,334))
_SHEET = None


def _sheet():
    global _SHEET
    if _SHEET is None:
        _SHEET = json.loads(Path(__file__).with_name("V01_EXPOSURE_R01.json").read_text())
    return _SHEET


def _frame(frame):
    if isinstance(frame,bool) or int(frame)!=frame or not 0<=frame<SOURCE_FRAME_COUNT:
        raise ValueError("Expected a zero-based V01 source frame0--622")
    return int(frame)


def source_shot(frame):
    frame = _frame(frame)
    if frame in BLACK_FRAMES:
        return None
    for shot in _sheet()["shots"]:
        if shot["frame_start"]<=frame<=shot["frame_end_inclusive"]:
            return shot["shot_id"]
    raise RuntimeError("Source exposure sheet has a frame gap")


_FAMILIES = {
    (1,"owner"):"owner_s01_driver_profile",
    (2,"owner"):"owner_s02_cabin_fragments",
    (3,"owner"):"owner_s03_walk_and_phone",
    (4,"owner"):"owner_s04_standing_phone",
    (5,"owner"):"owner_s05_rear_photo_crouch",
    (6,"owner"):"owner_s06_worried_phone",
    (7,"owner"):"owner_s07_phone_pov_hand",
    (8,"owner"):"owner_s08_front_driver",
    (10,"owner"):"owner_s10_heart_eyes_temple_hands",
    (11,"owner"):"owner_s11_drill_kneel",
    (12,"owner"):"owner_s12_detached_wheel_bend",
    (13,"owner"):"owner_s13_cabin_turn",
    (14,"owner"):"owner_s14_driver_turn",
    (14,"companion"):"companion_s14_passenger",
    (15,"owner"):"owner_s15_airborne_graduate",
    (16,"owner"):"owner_s16_rear_seated_touch",
    (17,"owner"):"owner_s17_phone_hand_entry",
    (18,"owner"):"owner_s18_phone_pov_hand",
    (19,"buyer"):"buyer_s19_driver_gesture",
    (19,"owner"):"owner_front_cash_listener",
    (20,"buyer"):"buyer_s20_window_gesture",
    (20,"owner"):"owner_s20_rear_cash_listener",
    (21,"buyer"):"buyer_s21_close_profile",
    (21,"owner"):"owner_front_cash_listener",
    (22,"buyer"):"buyer_s22_side_gesture",
    (23,"owner"):"owner_s23_rear_departure",
    (23,"buyer"):"buyer_s23_departing_cabin_fragments",
    (24,"owner"):"owner_s24_front_deadpan",
}


def resolve_visible_roles(frame, shot_id=None):
    """Return exact source role requirements or an evidenced empty interval."""
    frame = _frame(frame)
    if frame in BLACK_FRAMES:
        return {"frame":frame,"shot_id":shot_id,"roles":[],
                "intentional_actor_absence":True,"absence_reason":"SOURCE_TITLE_ONLY_BLACK_DIP",
                "transition_alpha_owner":"EXISTING_NATIVE_DRIVER"}
    default = source_shot(frame)
    shot_id = default if shot_id is None else shot_id
    outgoing_transition = shot_id=="V01_S07" and 142<=frame<=151
    incoming_early_transition = shot_id=="V01_S08" and frame in (142,143)
    if shot_id!=default and not (outgoing_transition or incoming_early_transition):
        raise ValueError("Actor shot/frame mismatch: "+str(shot_id)+" F"+str(frame))
    shot = next(s for s in _sheet()["shots"] if s["shot_id"]==shot_id)
    number = int(shot_id.rsplit("S",1)[1])
    if number==2:
        from .owner_cabin_library_r03 import get_absence_spec
        evidence=get_absence_spec(shot_id,frame)
        if evidence is None or evidence.get('drawing_required') is not False:
            raise RuntimeError('S02 requires affirmative source-occlusion evidence')
        return {"frame":frame,"shot_id":shot_id,"roles":[],
                "intentional_actor_absence":True,"absence_reason":"SOURCE_OWNER_FULLY_OCCLUDED_BY_VEHICLE",
                "source_occlusion_evidence":evidence,"physical_driver_absence_inferred":False,
                "transition_alpha_owner":"EXISTING_NATIVE_DRIVER"}
    if number==9 or (number==10 and frame<=203) or (number==17 and frame<=357):
        return {"frame":frame,"shot_id":shot_id,"roles":[],
                "intentional_actor_absence":True,
                "absence_reason":"SOURCE_EMPTY_CAR_ESTABLISHING" if number==9 else "SOURCE_OWNER_NOT_YET_IN_FRAME" if number==10 else "SOURCE_PHONE_HAND_OUTSIDE_FRAME",
                "transition_alpha_owner":"EXISTING_NATIVE_DRIVER"}
    if number==18 and 388<=frame<=392:
        # Every exact source frame is a fully opaque white currency edit.
        # The native environment intentionally contains no phone in this
        # interval. Latent hand drawings remain available in the pose library;
        # a visible-role resolver must not demand their absent hidden prop.
        return {"frame":frame,"shot_id":shot_id,"roles":[],
                "intentional_actor_absence":True,
                "absence_reason":"SOURCE_HAND_FULLY_OCCLUDED_BY_OPAQUE_CURRENCY_WHITE_EDIT",
                "physical_actor_absence_inferred":False,
                "source_occlusion_evidence":{"source_sha256":"f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92",
                    "exact_source_frames_actually_viewed":[388,389,390,391,392],
                    "visible_content":"native currency and SOLD graphic over an opaque white field; no visible hand or phone",
                    "evidence_path":"car_references/qa/hidden_actor_and_wheel_depth_r11/SOURCE_REVIEW.json"},
                "transition_alpha_owner":"EXISTING_NATIVE_DRIVER"}
    layers = deepcopy(shot["layers"])
    if number==8:
        # The source sheet records both transition layers, but the native
        # S08 component contains only the incoming cabin. S07 builds the hand.
        layers = [layer for layer in layers if layer["part"]=="seated driver"]
    roles = []
    for layer in layers:
        actor = layer["actor"]
        role = {"actor_id":actor,"drawing_family":_FAMILIES[(number,actor)],
                "visible_part_scope":layer["part"],"view":layer["view"],
                "source_dependencies":layer["native_contact_dependencies"],
                "source_frames_inspected":shot["source_frames_inspected"],
                "expression_state":None,"source_state_precision":"SEE_EXPOSURE_EVIDENCE",
                "native_visual_pass":False,"native_motion_pass":False}
        if number==1:
            role["expression_state"] = s01_expression_at(frame)
            role["source_state_precision"] = "ALL15_SOURCE_FRAMES_OBSERVED_RETAINED_HEAD_COMPONENT_AND_FOUR_SOURCE_GRIP_SLEEVE_KEYS_NATIVE_PENDING"
        elif number==3:
            from .owner_walking_expressions_r04 import expression_at
            role['expression_state']=expression_at(frame)
            role['source_state_precision']='ALL34_SOURCE_FRAMES_OBSERVED_SEVEN_BODY_FAMILIES_FOUR_SKULL_VIEWS_AND_INDEPENDENT_EXPOSURE_NATIVE_PENDING'
        elif number==13:
            role['expression_state']={'face':'weighted_source_view_no_inferred_hidden_mouth_cycle'}
            role['source_state_precision']='ALL13_SOURCE_FRAMES_OBSERVED_FIVE_SKULL_VIEWS_WITH_NATIVE_CAR_OCCLUSION_PENDING'
        elif number==4:
            role["expression_state"] = s04_expression_at(frame)
            role["source_state_precision"] = "ALL25_SOURCE_FRAMES_OBSERVED_FIVE_BODY_STATES_AND_INDEPENDENT_HEAD_FACE_EXPOSURE_NATIVE_PENDING"
        elif number==5:
            role['expression_state']={'face':'not_visible','body':'first_lower_body95' if frame==95 else 'held_lower_body102','hand':'small_near_edge_thumb'}
            role['source_state_precision']='ALL13_SOURCE_FRAMES_OBSERVED_TWO_LOWER_BODY_STATES_INDEPENDENT_REAR_HEAD_TORSO_AND_THUMB_TRACKS_NATIVE_PENDING'
        elif number==6:
            role["expression_state"] = {"face":"worried","upper_lids":"early" if frame<116 else "late"}
            role["source_state_precision"] = "FACE_EVERY_FRAME_OBSERVED_UPPER_LID_REPLACEMENT_AT_116"
        elif number in {7,18}:
            from .owner_pov_poses_r03 import thumb_state
            role["expression_state"]={"thumb":thumb_state(shot_id,frame)}
            role["source_state_precision"]="HAND_EVERY_FRAME_OBSERVED_NATIVE_PHONE_RELATIVE_PLACEMENT"
        elif number==8:
            role["expression_state"]={"face":"weighted_road_gaze_small_smile","hand":"rim_grip_hold"}
            role["source_state_precision"]="SOURCE_HOLD_FAMILY_WITH_EARLY_PLACEMENT_INFERRED_UNDER_DISSOLVE"
        elif number==10:
            from .owner_heart_graduate_r03 import heart_mouth_state
            role["expression_state"]={"eyes":"source_heart_symbols","mouth":heart_mouth_state(frame)}
            role["source_state_precision"]="ALL16_SOURCE_FRAMES_OBSERVED_ABSENT202203_EARLY204206_BODY_AND_FAR_CALF_THEN_LATER_HOLD_WITH_MOUTH_REPLACEMENTS"
        elif number==12:
            from .owner_wheel_tracks_r04 import row_at as wheel_row
            wr=wheel_row(frame)
            role['expression_state']={'face':'weighted_profile_closed_mouth','head_state':wr['head_state'],
                'body_state':wr['body_state'],'arm_state':wr['arm_state']}
            role['source_state_precision']='ALL13_SOURCE_FRAMES_OBSERVED_FOUR_HEAD_VIEWS_AND_INDEPENDENT_BODY_ARM_HAND_KEYS_NATIVE_PENDING'
        elif number==14 and actor=="owner":
            role["expression_state"]={"eyes":"blink" if frame in (266,267) else "weighted_open","mouth":"grin"}
            role["source_state_precision"]="FACE_EVERY_FRAME_OBSERVED_EXACT_BLINK266267"
        elif number==15:
            role["expression_state"]={"face":"weighted_happy_lids_grin","body":"airborne_folded_arms_and_legs"}
            role["source_state_precision"]="EVERY_FRAME_OBSERVED_AIRBORNE_HOLD_279290"
        elif number==16:
            role["expression_state"]={"face":"rear_head_not_visible","body":"seated_hold","hand":"open_palm_on_panel"}
            role["source_state_precision"]="EVERY_FRAME_OBSERVED_REAR_SEATED_HOLD_293332_WITH_INDEPENDENT_HEAD_AND_PALM_CHECKS"
        elif number==21 and actor=="buyer":
            role["expression_state"] = {"mouth":"small_open" if frame<=459 else "wide_toothy" if frame<=464 else "closed_smile"}
            role["source_state_precision"] = "FACE_EVERY_FRAME_OBSERVED"
        elif number==22:
            role["expression_state"] = {"gesture":"low_point" if frame<=476 else "raised_point" if frame<=478 else "peace" if frame<=489 else "turn_and_lower" if frame<=495 else "return_to_wheel"}
            role["source_state_precision"] = "GESTURE_EVERY_FRAME_OBSERVED_MOUTH_SEPARATE"
        elif number==24:
            role["expression_state"] = {"face":"deadpan_heavy_lids","body":"held_stand_no_recoil"}
        roles.append(role)
    return {"frame":frame,"shot_id":shot_id,"roles":roles,
            "intentional_actor_absence":False,
            "transition_component":"OUTGOING_PHONE_HAND" if outgoing_transition else "INCOMING_CABIN" if number==8 and frame<=151 else None,
            "transition_alpha_owner":"EXISTING_NATIVE_DRIVER",
            "status":"SOURCE_ROLE_CONTRACT_NOT_NATIVE_ACCEPTANCE"}


def expected_full_timeline():
    """Coverage manifest; includes both native components during the dissolve."""
    result = []
    for frame in range(SOURCE_FRAME_COUNT):
        result.append(resolve_visible_roles(frame))
        if frame in (142,143):
            result.append(resolve_visible_roles(frame,"V01_S08"))
        elif 144<=frame<=151:
            result.append(resolve_visible_roles(frame,"V01_S07"))
    return result
