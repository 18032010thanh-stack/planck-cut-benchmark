"""Source-complete S04 components, still pending native actor/contact QA.

Five observed body/grip states, one retained front skull, four eye/brow
states and four mouth exposures. Independent measured head similarity is
composed relative to the whole-body placement, so camera motion is not
applied twice. There is no image texture, synthetic pupil or XY squash.
"""
from __future__ import annotations

import math
from .artwork_r01 import shape,stroke,PALETTE
from .native_candidate import transform_path,_point
from .owner_phone_poses_r03 import standing_phone_body73,standing_phone_head73
from .owner_standing_phone_components_r04 import body78,body84,body92,body93
from .owner_standing_phone_tracks_r04 import row_at,placement_at,receipt_at

SOURCE_SHA256="f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
# Actual source skin pixels that also strike the unchanged native prop.
# Original outer-finger landmarks miss at these exact source exposures.
# This changes pressure witnesses only; it does not move or redraw the hand.
_SUPPORTED_CONTACT_PADS_R11 = {70: [270.25, 529.5], 72: [273.25, 533.0], 73: [276.75, 534.5], 74: [274.75, 533.5], 75: [274.75, 533.5], 76: [296.5, 541.0]}

AVAILABLE_CANONICAL_FRAMES=[73,78,84,92,93]
_BODIES={73:standing_phone_body73,78:body78,84:body84,92:body92,93:body93}
_GRIPS={73:([270.,531.],[251.,532.],18),78:([298.,541.],[277.,546.],18),
        84:([291.,552.],[274.,555.],18),92:([273.,523.],[256.,527.],22),
        93:([270.,522.],[255.,526.],22)}
PALETTE_S04=dict(PALETTE,red="D7372B",red_shade="C70F0D",red_lit="DB3B2C",
                 skin="D6AE9E",skin_shade="D9A89A",hair="42251D",hair_shade="2A160F",
                 grey_lit="85827E",mouth_deep="44271F",tongue="84392F")


def expression_at(frame):
    if isinstance(frame,bool) or int(frame)!=frame or not 70<=frame<=94:
        raise ValueError("S04 face evidence is scoped to integer source frames70--94")
    frame=int(frame)
    eyes=("early_weighted" if frame<=80 else "downward_narrow" if frame<=88
          else "late_angled_weighted" if frame<=92 else "final_weighted")
    if frame in (70,71) or 77<=frame<=82 or frame in (89,90):
        mouth="wide_white_grin"
    elif frame in (85,86):
        mouth="small_speech_open"
    elif frame in (91,92):
        mouth="closed"
    else:
        mouth="narrow_toothy_grin"
    return {"eyes":eyes,"mouth":mouth}


def eyes(key):
    s=shape
    if key=="early_weighted":
        paths=[
            ("left brow","M 215 442 C 219 437 228 436 235 436 L 236 438 C 226 438 221 440 216 444 Z",27),
            ("right brow","M 241 434 C 249 430 258 431 264 433 L 264 435 C 255 433 249 434 242 437 Z",27),
            ("left weighted eye","M 217 446 L 239 443 L 239 445 L 237 446 L 236 451 L 238 452 C 230 452 224 454 220 452 L 218 451 Z",28),
            ("right weighted eye","M 243 441 L 263 437 L 263 439 L 260 441 L 259 445 L 263 445 L 263 446 C 255 446 248 450 244 447 Z",28),
        ]
    elif key=="downward_narrow":
        paths=[
            ("left lowered brow","M 218 441 L 236 439 L 237 441 L 219 443 Z",27),
            ("right lowered brow","M 246 439 L 263 433 L 265 435 L 247 441 Z",27),
            ("left narrowed eye","M 220 447 C 225 449 233 448 238 445 L 237 450 C 233 454 225 454 222 451 Z",28),
            ("right narrowed eye","M 247 444 C 253 445 259 441 264 438 L 263 443 C 259 448 254 450 249 447 Z",28),
        ]
    elif key=="late_angled_weighted":
        paths=[
            ("left angled brow","M 219 442 L 234 436 C 237 435 239 436 238 438 L 220 445 Z",27),
            ("right angled brow","M 248 437 L 261 432 L 267 433 L 267 435 L 249 440 Z",27),
            ("left weighted eye","M 219 445 L 239 442 L 239 444 L 236 445 L 236 450 C 230 453 223 453 221 450 Z",28),
            ("right weighted eye","M 248 440 L 266 436 L 266 439 L 263 440 L 263 444 C 257 447 250 448 248 445 Z",28),
        ]
    elif key=="final_weighted":
        paths=[
            ("left straighter brow","M 218 443 L 234 437 C 236 436 238 437 237 439 L 219 446 Z",27),
            ("right straighter brow","M 246 438 L 262 432 L 266 433 L 266 435 L 247 441 Z",27),
            ("left weighted eye","M 220 446 L 240 442 L 240 445 L 237 446 L 237 452 C 231 455 224 454 222 452 Z",28),
            ("right weighted eye","M 247 441 L 267 437 L 267 439 L 264 441 L 264 445 C 258 448 250 449 248 446 Z",28),
        ]
    else:
        raise ValueError("Unobserved S04 eye/brow state")
    return [s("S04 "+key+" "+name,path,"ink",layer,"face") for name,path,layer in paths]


def mouth(key):
    s=shape
    rows=[stroke("S04 small nose underside","M 237 460 C 242 462 247 460 250 458",29,"face",.65)]
    if key=="closed":
        rows.extend([
            stroke("S04 closed mouth","M 240 464 C 245 465 253 462 258 459",30,"face",1.0),
            stroke("S04 closed lower lip","M 245 467 L 252 465.5",30.1,"face",.55),
        ])
    elif key=="wide_white_grin":
        rows.extend([
            s("S04 wide grin opening","M 227 460 C 237 463 248 459 258 454 C 262 452 265 453 263 458 C 260 464 249 468 240 469 C 232 470 228 466 227 460 Z","ink",30,"face"),
            s("S04 broad white tooth band","M 230 461 C 240 463 250 459 260 456 C 258 462 249 466 240 467 C 234 467 231 464 230 461 Z","white",31,"face"),
        ])
    elif key=="narrow_toothy_grin":
        rows.extend([
            s("S04 narrow grin opening","M 228 461 C 238 463 249 459 259 455 C 263 453 265 455 262 460 C 259 465 249 468 240 468 C 233 468 229 465 228 461 Z","ink",30,"face"),
            s("S04 narrow lower mouth cavity","M 232 463 C 241 466 252 462 259 459 C 256 464 249 467 240 467 C 236 467 234 465 232 463 Z","mouth_deep",30.5,"face"),
            s("S04 narrow upper teeth","M 231 462 C 240 464 251 460 260 457 C 258 461 250 464 243 465 C 237 465 233 464 231 462 Z","white",31,"face"),
        ])
    elif key=="small_speech_open":
        rows.extend([
            s("S04 speech mouth opening","M 230 462 C 238 464 248 461 257 458 C 261 456 263 458 261 462 C 258 467 251 470 244 470 C 236 470 231 467 230 462 Z","ink",30,"face"),
            s("S04 lower speech cavity","M 233 465 C 241 468 251 464 258 462 C 255 466 249 469 243 468 C 238 468 235 467 233 465 Z","mouth_deep",30.4,"face"),
            s("S04 lower tongue glimpse","M 241 466 C 244 464 248 464 250 466 L 250 468 C 246 469 243 468 241 467 Z","tongue",30.6,"face"),
            s("S04 speech upper tooth band","M 233 463 C 241 464 250 461 259 459 L 256 463 C 247 466 240 466 233 464 Z","white",31,"face"),
        ])
    else:
        raise ValueError("Unobserved S04 mouth exposure")
    return rows


def relative_head_transform(body,head):
    """Return B^-1 A as a single uniform similarity (zero pivot)."""
    def offset(v):
        a=math.radians(v["rotation_degrees"]);c,s=math.cos(a),math.sin(a)
        px,py=v["pivot_canvas"];dx,dy=v["translation_canvas"];z=v["scale"]
        return px+dx-z*(c*px-s*py),py+dy-z*(s*px+c*py)
    bx,by=offset(body);hx,hy=offset(head);a=math.radians(body["rotation_degrees"])
    c,s=math.cos(a),math.sin(a);z=body["scale"]
    return {"scale":head["scale"]/z,
            "rotation_degrees":head["rotation_degrees"]-body["rotation_degrees"],
            "translation_canvas":[(c*(hx-bx)+s*(hy-by))/z,(-s*(hx-bx)+c*(hy-by))/z],
            "pivot_canvas":[0.,0.]}


def drawing_at(frame):
    row=row_at(frame);body=placement_at(frame);head=relative_head_transform(body,row["head_placement"])
    state=expression_at(frame)
    head_rows=standing_phone_head73()+eyes(state["eyes"])+mouth(state["mouth"])
    transformed=[]
    for source in head_rows:
        item=dict(source);item["path"]=transform_path(source["path"],**head)
        item["outline_width"]=source["outline_width"]*head["scale"]
        transformed.append(item)
    return _BODIES[row["body_reference_frame"]]()+transformed


def get_pose_spec(shot_id,frame):
    if (shot_id!="V01_S04" or isinstance(frame,bool) or not isinstance(frame,(int,float))
            or int(frame)!=frame or not 70<=frame<=94):
        return None
    frame=int(frame);row=row_at(frame);can=row["body_reference_frame"]
    body=placement_at(frame);head=relative_head_transform(body,row["head_placement"])
    state=expression_at(frame);grip,wrist,cuff_layer=_GRIPS[can]
    grip = _SUPPORTED_CONTACT_PADS_R11.get(frame, grip)
    p=lambda x:_point(x,head)
    spec = {
        "factory":lambda:drawing_at(frame),"drawing_id":f"owner_s04_body{can}_{state['eyes']}_{state['mouth']}_component_f{frame}",
        "reference_frame":can,"frames":row["observed_body_hold_interval"],"intended_shot_frames":[70,94],
        "source_sha256":SOURCE_SHA256,"view":"source_front_standing_phone_with_observed_body_lean",
        "expression":state["eyes"]+"/"+state["mouth"],"head_pivot":p([246.,477.]),"body_pivot":[270.,550.],
        "eye_centres_canvas":{"left":p([228.,449.]),"right":p([252.,444.])},
        "head_landmarks_canvas":{"crown":p([236.,395.]),"chin":p([245.,477.]),"neck":p([251.,477.])},
        "contact_landmarks_canvas":{"phone_finger_back":list(grip),"phone_wrist":list(wrist)},
        "contact_groups":{"phone_finger_back":"phone_fingers_near","phone_wrist":"phone_arm"},
        "contact_layers":{"phone_finger_back":36,"phone_wrist":cuff_layer},
        "depth_policy":"BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF",
        "contact_binding_status":"NATIVE_PHONE_PLANE_CANDIDATE_R02",
        "native_dependencies":["handheld_phone","photographer_stand","car_bonnet_foreground"],
        "support_status":"LOWER_LEGS_AND_FEET_OCCLUDED_BY_NATIVE_CAR_NO_INVENTED_SUPPORT_ACCEPTANCE",
        "gaze_status":"SOURCE_DOWNWARD_PHONE_CONTEXT_NO_SYNTHETIC_PUPILS_OR_EXACT_TARGET_PASS",
        "measured_placement":body,"placement_evidence":receipt_at(frame),"palette":dict(PALETTE_S04),
        "component_source_transforms":{"head_from_base73_in_body_coordinates":head,
            "head_global_source_placement":row["head_placement"],"body_reference_frame":can,
            "head_reference_frame":73,"whole_body_motion_applied_once":True},
        "source_exposure":{"body":row["observed_body_hold_interval"],"eyes":state["eyes"],"mouth":state["mouth"]},
        "native_visual_pass":False,"native_motion_pass":False,"native_contact_binding_checked":False,
        "warning":"Five source body states and measured component placements are authored candidates. Native forearm/wrist continuity, actual phone wrap, car occlusion, skin/cloth appearance and full motion are unreviewed. Hidden feet are not claimed.",
    }
    if frame in _SUPPORTED_CONTACT_PADS_R11:
        spec['contact_pad_evidence_r11'] = {
            'kind': 'SOURCE_SKIN_INTERIOR_PRESSURE_WITNESS_ON_ACTUAL_PHONE',
            'frame': frame, 'source_sha256': SOURCE_SHA256,
            'source_artwork_and_placement_unchanged': True,
            'native_visual_or_motion_pass': False}
    return spec
