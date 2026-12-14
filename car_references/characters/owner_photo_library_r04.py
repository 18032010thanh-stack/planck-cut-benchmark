"""Source-complete S05 crouched photographer; inactive native actor candidate.

A held rear skull is reused with independent source component placements.
F95 has a separate lower-body silhouette. The thumb follows its own
observed screen-space translation instead of an inferred fixed guide.
Only the fully visible near sole is admitted as native ground support.
"""
from __future__ import annotations
from .artwork_r01 import PALETTE
from .native_candidate import transform_path,_point
from .owner_standing_phone_r04 import relative_head_transform
from .owner_photo_components_r04 import head102,torso102,legs95,legs102,thumb
from .owner_photo_tracks_r04 import row_at,placement_at,receipt_at,SOURCE_SHA256
AVAILABLE_CANONICAL_FRAMES=[95,102]


def component_transforms(frame):
    r=row_at(frame);body=placement_at(frame)
    return {'head':relative_head_transform(body,r['head_from102_placement']),
            'torso':relative_head_transform(body,r['torso_from102_placement']),
            'thumb':relative_head_transform(body,r['thumb_global_placement'])}


def drawing_at(frame):
    transforms=component_transforms(frame);rows=legs95() if frame==95 else legs102()
    for name,source in (('torso',torso102()),('head',head102()),('thumb',thumb(frame))):
        t=transforms[name]
        rows.extend(dict(r,path=transform_path(r['path'],**t),outline_width=r['outline_width']*t['scale']) for r in source)
    return rows


def get_pose_spec(shot_id,frame):
    if (shot_id!='V01_S05' or isinstance(frame,bool) or not isinstance(frame,(int,float))
            or int(frame)!=frame or not 95<=frame<=107):return None
    frame=int(frame);row=row_at(frame);can=row['lower_body_reference_frame'];transforms=component_transforms(frame)
    hp=lambda p:_point(p,transforms['head']);tp=lambda p:_point(p,transforms['thumb'])
    grip=[100.4,461.3] if frame==95 else [97.5,470.5]
    sole=[69.5,694.5] if frame==95 else [62.5,701.5]
    return {'factory':lambda:drawing_at(frame),'drawing_id':f'owner_s05_photo_crouch_lower{can}_components_f{frame}',
        'reference_frame':can,'frames':[95,95] if frame==95 else [96,107],'intended_shot_frames':[95,107],
        'source_sha256':SOURCE_SHA256,'view':'cropped_rear_threequarter_crouched_photographer','expression':'face_not_visible',
        'head_pivot':hp([38.,426.]),'body_pivot':[60.,620.],'eye_centres_canvas':{},
        'head_landmarks_canvas':{'visible_crown':hp([37.,365.]),'rear_neck':hp([45.,436.])},
        'contact_landmarks_canvas':{'phone_thumb_front':tp(grip),'near_sole':sole},
        'contact_groups':{'phone_thumb_front':'phone_fingers_near','near_sole':'near_foot'},
        'contact_layers':{'phone_thumb_front':36,'near_sole':2},
        'depth_anchor':'photo_crouch','contact_binding_status':'NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE',
        'single_visible_sole':{'landmark':'near_sole','group':'near_foot'},
        'ground_surface':'S05 context bounded parking terrace',
        'ground_source_evidence':{'near_sole':{'observed_frame':can,'current_frame_visibility':'VISIBLE_FULL_NEAR_SOLE',
            'source_canvas':sole,'source_interval':[95,95] if frame==95 else [96,107]},
            'far_sole':{'current_frame_visibility':'SHOE_MOSTLY_CROPPED_LEFT_ONLY_HEM_FRAGMENT_VISIBLE','contact_claimed':False}},
        'native_plane_contacts':[{'landmark':'phone_thumb_front','group':'phone_fingers_near',
            'mesh_name':'V01 HANDHELD PHONE screen','clearance_m':.0015}],
        'native_dependencies':['handheld_phone','phone_camera','photo_crouch','S05 context bounded parking terrace'],
        'exclude_from_phone_capture':True,
        'support_status':'ONE_SOURCE_FULLY_VISIBLE_NEAR_SOLE_OTHER_SHOE_CROPPED_NATIVE_SHOE_AND_PHONE_BINDINGS_PENDING',
        'gaze_status':'FACE_AND_EYES_OCCLUDED_REAR_HEAD_ORIENTATION_ONLY',
        'measured_placement':placement_at(frame),'placement_evidence':receipt_at(frame),'palette':dict(PALETTE),
        'component_source_transforms':{'in_lower_body_coordinates':transforms,'source_global_head':row['head_from102_placement'],
            'source_global_torso':row['torso_from102_placement'],'source_global_thumb':row['thumb_global_placement'],
            'whole_body_motion_applied_once':True},
        'source_exposure':{'lower_body':[95,95] if frame==95 else [96,107],
            'head':'rear102_held_view','face':'not_visible','thumb':'small_near_edge_pad_only'},
        'native_visual_pass':False,'native_motion_pass':False,'native_contact_binding_checked':False,
        'warning':'Source components are candidates. First-frame limb replacement, neckline/waist continuity, native phone wrap, actual visible sole support, sunlight/haze and full motion remain unreviewed. Unseen fingers and cropped far-foot support are not inferred.'}
