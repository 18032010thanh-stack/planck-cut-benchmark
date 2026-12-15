"""Source-complete S03 walking library, inactive pending native actor QA.

Different body/hand/skull topology is authored as replacements. Held views
use measured uniform similarities; independent skull motion is composed
in body coordinates so placement happens once. Hidden feet are not drawn
as evidence of support. No image texture, XY squash or synthetic pupil.
"""
from __future__ import annotations
from .artwork_r01 import PALETTE
from .native_candidate import transform_path,_point
from .owner_standing_phone_r04 import relative_head_transform
from .owner_walk_photo_r03 import walk66_body
from .owner_walking_components_r04 import body40,body47,body52,body56,body60,body67,head40,head47,front_head66,head67
from .owner_walking_expressions_r04 import expression_at,face
from .owner_walking_tracks_r04 import row_at,placement_at,receipt_at,SOURCE_SHA256

# Actual source skin pixels that also strike the unchanged native prop.
# Original outer-finger landmarks miss at these exact source exposures.
# This changes pressure witnesses only; it does not move or redraw the hand.
_SUPPORTED_CONTACT_PADS_R11 = {67: [257.5, 542.5], 68: [254.75, 549.5], 69: [254.75, 549.5]}

AVAILABLE_CANONICAL_FRAMES=[40,47,52,56,60,66,67]
_BODIES={40:body40,47:body47,52:body52,56:body56,60:body60,66:walk66_body,67:body67}
_HEADS={40:head40,47:head47,66:front_head66,67:head67}
_HEAD_POINTS={
    40:{'crown':[234.,417.],'chin':[245.,490.],'neck':[237.,489.],'near_eye':[232.,463.],'far_eye':[253.,463.]},
    47:{'crown':[258.,404.],'chin':[262.,481.],'neck':[257.,482.],'near_eye':[247.,451.],'far_eye':[271.,452.]},
    66:{'crown':[277.,390.],'chin':[283.,464.],'neck':[283.,470.],'near_eye':[267.,437.],'far_eye':[291.,435.]},
    67:{'crown':[258.,404.],'chin':[264.,478.],'neck':[267.,479.],'near_eye':[248.,454.],'far_eye':[272.,449.]},
}
PALETTE_S03=dict(PALETTE,red='D83526',red_shade='C81006',red_collar='D72C20',
    skin='D9AF9F',skin_shade='DAA397',hair='40251C',hair_shade='2E1911',
    grey_lit='808077',shoe='BFBFBA',mouth_deep='44271F',tongue='84392F')


def drawing_at(frame):
    row=row_at(frame);head=relative_head_transform(placement_at(frame),row['head_placement'])
    can=row['head_reference_frame'];transformed=[]
    for source in _HEADS[can]()+face(can,frame):
        item=dict(source);item['path']=transform_path(source['path'],**head)
        item['outline_width']=source['outline_width']*head['scale'];transformed.append(item)
    return _BODIES[row['body_reference_frame']]()+transformed


def get_pose_spec(shot_id,frame):
    if (shot_id!='V01_S03' or isinstance(frame,bool) or not isinstance(frame,(int,float))
            or int(frame)!=frame or not 36<=frame<=69):return None
    frame=int(frame);row=row_at(frame);can=row['body_reference_frame'];hc=row['head_reference_frame']
    body=placement_at(frame);head=relative_head_transform(body,row['head_placement']);p=lambda x:_point(x,head)
    hp=_HEAD_POINTS[hc];state=expression_at(frame)
    spec={'factory':lambda:drawing_at(frame),'drawing_id':f"owner_s03_body{can}_head{hc}_{state['eyes']}_{state['mouth']}_f{frame}",
        'reference_frame':can,'frames':row['observed_body_interval'],'intended_shot_frames':[36,69],
        'source_sha256':SOURCE_SHA256,'view':f'source_walking_body{can}_skull_view{hc}',
        'expression':state['eyes']+'/'+state['mouth'],'head_pivot':p(hp['chin']),'body_pivot':body['pivot_canvas'],
        'eye_centres_canvas':{'near':p(hp['near_eye']),'far':p(hp['far_eye'])},
        'head_landmarks_canvas':{k:p(hp[k]) for k in ('crown','chin','neck')},
        'contact_landmarks_canvas':{},'contact_groups':{},'contact_layers':{},
        'depth_anchor':'front_bumper_owner_path','contact_binding_status':'NO_VISIBLE_SURFACE_CONTACT',
        'native_dependencies':['front_bumper_owner_path','car_front_foreground'],
        'support_status':'LOWER_BODY_HIDDEN_BY_NATIVE_CAR_NO_INVENTED_VISIBLE_FOOT_CONTACT',
        'gaze_status':'SOURCE_VIEW_SPECIFIC_WEIGHTED_EYES_AND_BLINK_NO_SYNTHETIC_PUPILS_OR_EXACT_TARGET_CLAIM',
        'measured_placement':body,'placement_evidence':receipt_at(frame),'palette':dict(PALETTE_S03),
        'component_source_transforms':{'head_in_body_coordinates':head,'head_global_source_placement':row['head_placement'],
             'body_reference_frame':can,'head_reference_frame':hc,'whole_body_motion_applied_once':True},
        'source_exposure':{'body':row['observed_body_interval'],'head_reference_frame':hc,'eyes':state['eyes'],'mouth':state['mouth']},
        'native_visual_pass':False,'native_motion_pass':False,'native_contact_binding_checked':False,
        'warning':'Source component coverage only. Native proportions, neckline continuity, bonnet/leg occlusion, source gaze, phone wrap, foot support and continuous motion remain unreviewed.'}
    if 63<=frame<=66:
        spec.update(depth_policy='BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF',contact_binding_status='NATIVE_PHONE_PLANE_CANDIDATE_R02',
            contact_landmarks_canvas={'phone_finger_back':[271.,562.]},contact_groups={'phone_finger_back':'phone_fingers_near'},
            contact_layers={'phone_finger_back':36},anatomy_landmarks_canvas={'near_knee':[316.,646.],'near_ankle':[343.,699.],'visible_shoe_lowest':[346.,721.]},
            support_status='SOURCE_FORWARD_SHOE_LIFTED_SUPPORTING_FOOT_OCCLUDED_NO_GROUND_CONTACT_CLAIM')
        spec['native_dependencies']+=['handheld_phone','ground']
    elif frame>=67:
        spec.update(contact_binding_status='NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE',
            contact_landmarks_canvas={'phone_finger_back':[255.,539.],'near_sole':[354.,724.]},
            contact_groups={'phone_finger_back':'phone_fingers_near','near_sole':'near_foot'},
            contact_layers={'phone_finger_back':36,'near_sole':3},
            single_visible_sole={'landmark':'near_sole','group':'near_foot'},
            ground_surface='S03 context finite parking terrace',
            ground_source_evidence={'near_sole':{'observed_frame':67,'current_frame_visibility':'VISIBLE_SOURCE_SOLE',
                'source_canvas':[354.,724.],'source_interval':[67,69]},
                'far_sole':{'current_frame_visibility':'OCCLUDED_BY_NATIVE_CAR','contact_claimed':False}},
            native_plane_contacts=[{'landmark':'phone_finger_back','group':'phone_fingers_near','clearance_m':.0015,
                                   'mesh_name':'V01 HANDHELD PHONE body'}],
            support_status='ONE_SOURCE_VISIBLE_LOWERED_NEAR_SOLE_OTHER_FOOT_OCCLUDED_NATIVE_SUPPORT_PENDING')
        spec['native_dependencies']+=['handheld_phone','S03 context finite parking terrace']
    if frame in _SUPPORTED_CONTACT_PADS_R11:
        spec['contact_landmarks_canvas']['phone_finger_back'] = list(_SUPPORTED_CONTACT_PADS_R11[frame])
        spec['contact_pad_evidence_r11'] = {
            'kind': 'SOURCE_SKIN_INTERIOR_PRESSURE_WITNESS_ON_ACTUAL_PHONE',
            'frame': frame, 'source_sha256': SOURCE_SHA256,
            'source_artwork_and_placement_unchanged': True,
            'native_visual_or_motion_pass': False}
    return spec
