"""Phone POV hand keys and exact source thumb exposures.

The far palm remains behind the actual phone. The visible thumb uses a
separate native screen-plane binding; a raised/withdrawn thumb is a depth
reference, not a claim of touch. No head, hidden body or extra fingers are
invented. The existing driver owns outgoing S07 alpha and S18 bill/white
occlusion. Per-frame placement follows the existing measured rigid phone
model. Independent source marker holdouts were inspected before opening
the held intervals; native hand visibility/contact still require proof.
"""
from __future__ import annotations

from .artwork_r01 import shape

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
SCREEN_NAME = "V01 HANDHELD PHONE screen"
AVAILABLE_CANONICAL_FRAMES = [136,358,368,374]


def thumb_state(shot_id,frame):
    if shot_id=="V01_S07" and 125<=frame<=151:
        return "pressed_hold"
    if shot_id=="V01_S18" and 358<=frame<=392:
        return ("raised" if frame<=367 else "pressed" if frame<=373 else
                "withdrawn" if frame<=387 else "behind_opaque_white")
    if shot_id=="V01_S17" and 335<=frame<=357:
        return "hand_outside_frame"
    raise ValueError("POV thumb state requested outside its actual native shot")


def pressed136():
    s=shape
    return [
        s("S07 palm behind physical phone","M 446 590 L 552 704 L 571 971 L 524 970 L 430 925 C 410 912 394 903 375 902 C 349 901 320 917 294 933 L 267 923 L 249 881 L 255 849 L 431 837 Z","skin",1,"far_palm",18.0),
        s("S07 palm far side plane","M 481 657 L 551 708 L 563 947 L 528 945 L 500 923 L 497 773 Z","skin_shade",2,"far_palm"),
        s("S07 broad pressing thumb","M 320 690 L 296 754 C 347 786 414 829 486 863 C 511 874 535 882 559 884 L 565 754 L 534 701 L 520 734 C 485 746 449 737 417 728 Z","skin",36,"phone_thumb",22.0),
        s("S07 pressing thumb side plane","M 531 743 L 559 756 L 557 879 C 541 879 518 872 496 863 L 489 830 L 497 800 L 524 776 Z","skin_shade",37,"phone_thumb"),
    ]


def raised358():
    s=shape
    return [
        s("S18 raised state far palm","M 439 600 L 556 705 L 573 981 L 525 983 L 434 929 C 411 914 393 900 374 895 C 349 888 323 904 291 925 L 265 915 L 247 879 L 257 846 L 423 831 Z","skin",1,"far_palm",18.0),
        s("S18 raised thumb continuous silhouette","M 394 611 L 432 607 L 558 731 L 571 899 C 533 871 493 832 455 791 C 416 751 382 706 356 665 Z","skin",36,"phone_thumb",22.0),
        s("S18 raised thumb side plane","M 433 612 L 554 733 L 565 886 C 541 865 521 846 503 825 L 478 783 L 431 721 L 416 689 L 414 650 Z","skin_shade",37,"phone_thumb"),
    ]


def pressed368():
    s=shape
    return [
        s("S18 pressed state far palm","M 441 592 L 551 707 L 568 982 L 519 982 L 432 926 C 410 911 391 898 372 894 C 350 887 321 903 293 923 L 267 913 L 249 875 L 258 844 L 428 829 Z","skin",1,"far_palm",18.0),
        s("S18 shutter pressing thumb","M 268 695 L 245 755 C 301 797 376 837 459 877 C 488 891 523 903 559 907 L 566 752 L 530 700 L 517 737 C 484 749 447 741 411 732 Z","skin",36,"phone_thumb",22.0),
        s("S18 pressing thumb palm plane","M 526 746 L 560 763 L 558 902 C 536 899 510 890 490 880 L 483 850 L 491 818 L 520 785 Z","skin_shade",37,"phone_thumb"),
    ]


def withdrawn374():
    s=shape
    return [
        s("S18 withdrawn state far palm","M 439 583 L 550 688 L 568 970 L 524 973 L 433 918 C 409 903 390 887 371 883 C 348 877 321 893 292 914 L 266 904 L 249 868 L 257 837 L 424 821 Z","skin",1,"far_palm",18.0),
        s("S18 withdrawn upright thumb","M 449 555 L 475 532 L 553 520 L 573 839 C 554 833 534 811 518 781 C 493 734 471 679 462 623 Z","skin",36,"phone_thumb",22.0),
        s("S18 withdrawn thumb side plane","M 513 527 L 552 522 L 570 831 C 552 824 538 807 526 787 L 523 710 L 517 637 Z","skin_shade",37,"phone_thumb"),
    ]


_KEYS = {
    136:("V01_S07",pressed136,"pressed_hold",[310,742],.0015),
    358:("V01_S18",raised358,"raised",[418,700],.004),
    368:("V01_S18",pressed368,"pressed",[272,723],.0015),
    374:("V01_S18",withdrawn374,"withdrawn",[418,700],.004),
}


def get_pose_spec(shot_id,frame):
    if shot_id=="V01_S07" and 125<=frame<=151:
        canonical=136
    elif shot_id=="V01_S18" and 358<=frame<=392:
        canonical=358 if frame<=367 else 368 if frame<=373 else 374
    else:
        return None
    from .phone_relative_r03 import reproject_canvas,reproject_rows,receipt_at
    key=_KEYS[canonical]
    _,factory,state,probe,clearance=key
    interval=[125,151] if shot_id=="V01_S07" else [358,392]
    pivot=reproject_canvas([470,880],shot_id,canonical,frame)
    probe=reproject_canvas(probe,shot_id,canonical,frame)
    evidence=receipt_at(shot_id,canonical,frame)
    evidence["source_marker_holdouts_reviewed"]=[125,129,136,141,143] if shot_id=="V01_S07" else [358,360,364,366,368,370,372,374,378,382]
    evidence["source_marker_review_result"]="VISIBLE_NAMED_LANDMARKS_FOLLOW_SOURCE_HELD_HAND_NO_NATIVE_PASS"
    contact_name="shutter_thumb_pad" if state.startswith("pressed") else "thumb_depth_plane_probe"
    return {
        "factory":lambda:reproject_rows(factory(),shot_id,canonical,frame,[470,880]),
        "drawing_id":"owner_"+shot_id.lower()+"_"+state+"_key"+str(canonical),
        "reference_frame":canonical,"frames":interval,
        "intended_shot_frames":interval,
        "view":"phone_pov_hand_only","expression":"no_visible_face_"+state,
        "exclude_from_phone_capture":True,
        "head_pivot":pivot,"body_pivot":pivot,
        "eye_centres_canvas":{},"head_landmarks_canvas":{},
        "contact_landmarks_canvas":{contact_name:probe},
        "contact_groups":{contact_name:"phone_thumb"},"contact_layers":{contact_name:36},
        "depth_anchor":"handheld_phone_rear_center",
        "contact_binding_status":"EXPLICIT_NATIVE_PLANE_CONTACTS",
        "native_plane_contacts":[{"landmark":contact_name,"group":"phone_thumb",
                                  "mesh_name":SCREEN_NAME,"clearance_m":clearance}],
        "measured_placement":{"scale":1.0,"rotation_degrees":0.0,"translation_canvas":[0.0,0.0],"pivot_canvas":pivot},
        "placement_evidence":evidence,
        "source_sha256":SOURCE_SHA256,"native_dependencies":["handheld_phone","handheld_phone_screen_center","phone_shutter"],
        "support_status":"POV_WRIST_AND_HIDDEN_GRIP_INFERRED_VISIBLE_PALM_AND_THUMB_ONLY",
        "gaze_status":"NO_VISIBLE_EYES_OR_HEAD",
        "source_contact_intent":"shutter_pad_overlap" if state.startswith("pressed") else "hover_or_withdrawn_thumb_depth_reference_only",
        "intentional_source_occlusion":"EXISTING_OPAQUE_WHITE_FIELD" if shot_id=="V01_S18" and frame>=388 else None,
        "native_visual_pass":False,"native_motion_pass":False,"contact_pass":False,
        "warning":"Source-held keys follow the native phone plane. Thumb normal clearance is a candidate; native UI overlap, palm-case occlusion and wrist reach need actual proof. Raised/withdrawn depth probe is not a surface-contact claim. Outgoing optical distortion after141 is an explicit phone-model inference, not a newly measured source pose.",
    }
