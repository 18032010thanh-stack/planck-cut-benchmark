"""Source-complete S12 wheel work, pending actual native binding and motion.

Runtime contains only curves and exact source states. Frame234 source fade
is left to the established environment/transition pipeline. No invisible
feet are invented in the first two frames. Both wheel bindings are required
independently of the one visible sole policy used from F236 onward.
"""
from __future__ import annotations
from .native_candidate import transform_path
from .owner_repair_r03 import wheel241,S12_PALETTE
from . import owner_wheel_components_r04 as c
from .owner_wheel_tracks_r04 import row_at,placement_at,receipt_at,SOURCE_SHA256
AVAILABLE_CANONICAL_FRAMES=[234,235,236,238,239,241,242,244]
_ARM_GROUPS={'wheel_arm_far','wheel_hand_far','wheel_arm_near','wheel_hand_near'}
_HEADS={235:c.head235,236:c.head236,241:lambda:c._pick({'head','face','neck'}),244:c.head244}
_HEAD_LANDMARKS={235:([478,258],{'visible_near':[458,228]},{'crown':[460,106],'chin':[459,264],'neck':[523,220]}),
    236:([397,317],{'visible_near':[381,293]},{'crown_title_occluded':[371,151],'chin':[380,323],'neck':[438,277]}),
    241:([358,239],{'visible_near':[312,221]},{'crown':[330,104],'chin':[344,260],'neck':[376,237]}),
    244:([338,226],{'visible_near':[319,196]},{'crown':[325,78],'chin':[359,236],'neck':[385,208]})}

def drawing_at(frame):
    r=row_at(frame);body=r['body_state'];head=r['head_state']
    if body==241:
        rows=wheel241()
        # BM241 proved that the old palm markers miss the unchanged tyre.
        # Retain the source silhouette apart from this one-pixel far-tip
        # adjustment (540-canvas); the near fingertip already overlaps it.
        # No prop/camera change or contact-tolerance relaxation is involved.
        far=next(v for v in rows if v['name']=='S12 far fingers above tire')
        before='300 366 L 306 367'
        if far['path'].count(before)!=1:
            raise RuntimeError('F241 observed far-finger endpoint changed')
        far['path']=far['path'].replace(before,'300 367 L 306 367')
        return rows
    if body==235:
        rows=c.initial_body235();arms=c.initial_arms235()
        if frame==234:
            t={'scale':1.,'rotation_degrees':0.,'translation_canvas':[12.,5.],'pivot_canvas':[0.,0.]}
            arms=[dict(v,name=v['name']+' source234 offset',path=transform_path(v['path'],**t))for v in arms]
        rows+=arms
    elif body in (236,238,239):
        rows=c.early_legs236()+c.deep_body236()+c.deep_arms(body)
    elif body==242:
        rows=[dict(v)for v in wheel241()if v['group']not in _ARM_GROUPS|{'head','face','neck'}]+c.late_arms242()
    elif body==244:
        rows=c._pick({'near_shoe','near_leg'})+c.raised_body244()+c.raised_arms244()
    else:raise RuntimeError('Missing exact S12 body state')
    from .wheel_contact_art_r12 import articulate
    return articulate(rows+_HEADS[head](), frame)

def get_pose_spec(shot_id,frame):
    if (shot_id!='V01_S12' or isinstance(frame,bool) or not isinstance(frame,(int,float))
            or int(frame)!=frame or not 234<=frame<=246):return None
    frame=int(frame);r=row_at(frame);head=r['head_state'];hp,eyes,landmarks=_HEAD_LANDMARKS[head]
    contacts={'wheel_far_grip':r['far_grip_canvas'],'wheel_near_grip':r['near_grip_canvas']}
    if frame==241:
        contacts={'wheel_far_grip':[300.,367.],'wheel_near_grip':[362.,396.]}
    groups={'wheel_far_grip':'wheel_hand_far','wheel_near_grip':'wheel_hand_near'}
    layers={'wheel_far_grip':5,'wheel_near_grip':18}
    spec={'factory':lambda:drawing_at(frame),'drawing_id':f"owner_s12_body{r['body_state']}_head{head}_arms{r['arm_state']}",
        'reference_frame':r['arm_state'],'frames':[frame,frame],'intended_shot_frames':[234,246],
        'source_sha256':SOURCE_SHA256,'view':'left_profile_bend_source_keyed','expression':'weighted_downward_eye_closed_work_mouth',
        'head_pivot':list(hp),'body_pivot':[535,370]if frame<241 else[510,375],
        'eye_centres_canvas':dict(eyes),'head_landmarks_canvas':dict(landmarks),
        'contact_landmarks_canvas':contacts,'contact_groups':groups,'contact_layers':layers,
        'native_plane_contacts':[{'landmark':name,'group':groups[name],'clearance_m':.0015,
            'mesh_name':'V01_REPAIR_DETACHED_WHEEL'}for name in ('wheel_far_grip','wheel_near_grip')],
        'depth_anchor':'wheel_work_bend','native_dependencies':['wheel_work_bend','wheel_grip_L','wheel_grip_R','detached_wheel_top','ground'],
        'contact_binding_status':'EXPLICIT_NATIVE_PLANE_CONTACTS','palette':dict(S12_PALETTE),
        'gaze_status':'OBSERVED_SINGLE_WEIGHTED_PROFILE_EYE_TOWARD_TIRE_NO_SYNTHETIC_IRIS',
        'support_status':'FIRST_TWO_FRAMES_FEET_OUTSIDE_CROP_NO_GROUND_SUPPORT_CLAIM',
        'measured_placement':placement_at(frame),'placement_evidence':receipt_at(frame),
        'native_visibility_flags':{'visible_shadow':True},
        'source_exposure':{'head_state':head,'body_state':r['body_state'],'arm_state':r['arm_state'],
            'source_fade_in_frame234_not_in_artwork':True},
        'native_visual_pass':False,'native_motion_pass':False,'native_contact_binding_checked':False,
        'warning':'Each source pose/exposure is a candidate. Both actual tread contacts, wrist-to-sleeve continuity, native wheel occlusion, visible-sole support and shadow require native image/motion review. First-frame fade and title occlusion are not anatomy evidence. No cropped far-foot support is invented.'}
    if frame==241:
        spec['native_contact_selection_evidence']={
            'revision':'S12_F241_ACTUAL_TYRE_FINGERTIP_CONTACT_R08',
            'source_observed_grip_markers':{'far':r['far_grip_canvas'],'near':r['near_grip_canvas']},
            'old_markers_miss_actual_native_tyre':True,
            'new_markers_are_fingertips_not_palm_centres':True,
            'far_endpoint_canvas_before_after':[[300.,366.],[300.,367.]],
            'near_hand_contour_changed':False,
            'source_track_data_changed':False,
            'native_prop_camera_and_clearance_changed':False,
            'native_render_and_contact_visual_pass':False}
    if r['near_sole_canvas'] is not None:
        contacts['near_sole']=r['near_sole_canvas'];groups['near_sole']='near_shoe';layers['near_sole']=1
        spec.update(single_visible_sole={'landmark':'near_sole','group':'near_shoe'},
            ground_surface='Garage floor',contact_binding_status='NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE',
            support_status='ONE_VISIBLE_SOLE_SEGMENT_WITH_TWO_INDEPENDENT_TREAD_HAND_BINDINGS_NATIVE_PENDING',
            ground_source_evidence={'near_sole':{'observed_frame':236 if frame<=240 else 242,
                'source_canvas':r['near_sole_canvas'],'current_frame_visibility':'PARTIAL_RIGHT_CROPPED_SHOE_SOLE_SEGMENT'if frame<=240 else'VISIBLE_NEAR_SOLE',
                'source_hold_interval':[236,240]if frame<=240 else[241,246]},
                'far_leg':{'outside_crop':True,'support_contact_claimed':False}})
    else:
        spec['ground_source_evidence']={'both_feet':{'outside_crop':True,'support_contact_claimed':False}}
    if frame in (234,235):
        # Feet are outside the actual source crop. The retained wheel axle
        # provides a drawing-depth reference, not an invented floor contact.
        # Both hands still resolve their independent actual tire surfaces.
        spec['depth_anchor']='wheel_axis'
        spec['native_dependencies']=['wheel_axis','wheel_grip_L','wheel_grip_R','detached_wheel_top']
        spec['native_depth_reference_evidence']={
            'kind':'EXISTING_NATIVE_WHEEL_CENTER_FOR_CROPPED_2D_BODY_DEPTH',
            'source_frames_actually_viewed':[234,235],
            'source_paths_or_placement_changed':False,
            'foot_or_ground_support_claimed':False,
            'both_actual_hand_surface_contacts_still_required':True,
            'native_image_and_contact_review_pending':True}
    if frame != 241:
        from .wheel_contact_art_r12 import contact_pads, evidence
        spec['contact_landmarks_canvas'].update(contact_pads(frame))
        spec['native_contact_registration_r12'] = evidence(frame)
        spec['drawing_id'] += '_source_tire_contact_r12'
    return spec
