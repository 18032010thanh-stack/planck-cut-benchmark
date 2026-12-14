"""Read-only interaction metadata for the 24 observed Video 1 shots.

The registry binds existing native objects/anchors; it never creates, moves,
parents, renders or edits an object. Position data is exported from the built
scene/receipt, not inferred from a shot name. Missing contacts stay explicit.
The optional scene argument resolves surface IDs and the actual phone shutter
geometry. Without it, saved native receipts can be audited in ordinary Python.
No record in this module is a character/contact/visual acceptance claim.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

SCHEMA='V01_INTERACTION_REGISTRY_R12_NATIVE_COVERAGE'
REFERENCE_SHA='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
SPEC_PATH=Path(__file__).resolve().parents[1]/'spec/VIDEO_01_SHOTS.json'
STATUS='STRUCTURAL_METADATA_ONLY_NOT_CHARACTER_CONTACT_OR_VISUAL_PASS'

# Actor names describe the story, not render objects. No artwork is created.
# Fields: active actors, expected observed pose/action, required anchor/group
# IDs, native depth groups needed for the later 2D/3D integration.
SHOT_RULES={
 1:(['owner'],'Owner seated at driver position, torso inside the door/window aperture; driving introduction.',
    ['driver_seat','steering_wheel','driver_window'],['vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim']),
 2:(['owner'],'Owner remains seated while the car parks; body largely hidden by vehicle and rear glazing.',
    ['driver_seat','steering_wheel'],['vehicle_shell','vehicle_glazing','vehicle_interior']),
 3:(['owner'],'Owner moves behind and around the car nose; feet before the visible late step are inferred. Phone first observed exposed at63.',
    ['front_bumper_owner_path','owner_s03_head_guide','phone_hold'],['vehicle_shell','handheld_phone']),
 4:(['owner'],'Owner stands beyond the foreground fender and holds the phone; back of the phone faces the camera.',
    ['front_bumper_owner_path','phone_hold'],['vehicle_shell','handheld_phone']),
 5:(['owner'],'Foreground-left owner crouches facing the car; raised phone screen is visible between the hands.',
    ['photo_crouch','phone_hold','phone_camera'],['vehicle_shell','handheld_phone']),
 6:(['owner'],'Close crouched owner with downcast/worried expression, looking at held phone; current head/torso guides have inferred depth.',
    ['photo_crouch','owner_s06_head_top','owner_s06_eye_midpoint','owner_s06_left_shoulder','owner_s06_right_shoulder','phone_hold'],['handheld_phone']),
 7:(['owner_hand'],'Phone front fills view; far fingers behind body, near thumb over lower screen/shutter; no full body in picture.',
    ['phone_hold','phone_camera','phone_shutter'],['phone_front','vehicle_shell']),
 8:(['owner'],'Owner seated in the moving car; body follows vehicle root, behind windshield and pillars.',
    ['driver_seat','steering_wheel'],['vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim']),
 9:([],'No visible character is required for the wide worn-car establishing shot.',[],[]),
 10:(['owner'],'Owner bends excitedly beside damaged hood, both hands against temples. No hand-to-car contact is observed.',
     ['admire_stand','owner_s10_head_top','owner_s10_left_temple','owner_s10_right_temple'],['vehicle_shell']),
 11:(['owner'],'Owner kneels beside the fitted front passenger-side wheel and holds a drill at the upper arch/fender, not central lug bolts.',
     ['repair_kneel','owner_s11_knee_floor','owner_s11_rear_toe_floor','owner_s11_front_sole_floor','repair_front_contact','drill_tip','drill_grip','drill_trigger'],['vehicle_shell','repair_drill','vehicle_wheels']),
 12:(['owner'],'Owner bends over a separate upright wheel; hands grip nearer/farther tread, then owner straightens while wheel holds. No completed mounting.',
     ['wheel_hub','wheel_grip_L','wheel_grip_R','wheel_axis','wheel_ground_contact','wheel_work_bend'],['vehicle_shell','detached_wheel','repair_hub']),
 13:(['owner'],'Owner stays seated during the short bridge pivot/burnout; all cabin contacts follow moving vehicle.',
     ['driver_seat','steering_wheel'],['vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim']),
 14:(['owner','companion'],'Owner driver at screen right and companion passenger at screen left, both behind front windshield. Exact gestures/gaze await source pose work.',
     ['driver_seat','passenger_seat','steering_wheel','windshield_occlusion'],['vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim']),
 15:(['owner'],'Graduation outfit, folded arms and bent legs in a suspended/jumping pose. Existing ground marker is only a possible landing/shadow guide.',
     ['graduation_stand'],['vehicle_shell']),
 16:(['owner'],'Owner sits on ground with back to camera beside rear quarter; screen-right arm reaches to outer panel. Anatomical hand label is intentionally unresolved.',
     ['beach_sit','rear_panel_touch'],['vehicle_shell']),
 17:(['owner_hand'],'Empty photographic foreground through355; the rigid phone and hand enter356–357 near shot end.',
     ['phone_hold','phone_camera'],['phone_front','vehicle_shell']),
 18:(['owner_hand'],'Rigid phone held358–387 with near thumb at capture area; money starts383 in front of it; phone/hand are veiled387 and absent beneath opaque white388–392.',
     ['phone_hold','phone_shutter','phone_camera'],['phone_front','money_notes']),
 19:(['buyer','owner'],'Buyer seated in driver seat, celebrating; owner outside driver window holding the strapped cash bundle. Currency foreground clears by401.',
     ['driver_seat','steering_wheel','driver_window','buyer_elbow_sill','seller_stand','seller_cash'],['vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim','seller_cash','money_notes']),
 20:(['buyer','owner'],'Buyer leans forearm across driver sill; owner stands outside, close foreground-right, with cash in owner hand.',
     ['driver_seat','buyer_elbow_sill','seller_stand','seller_head_top','seller_cash'],['vehicle_shell','vehicle_interior','steering_rim','seller_cash']),
 21:(['buyer','owner'],'Tight interior buyer gesture; owner and held cash visible outside open driver aperture. Roof/trim/wheel impose real near/far layers.',
     ['driver_seat','steering_wheel','driver_window','seller_stand','seller_cash'],['vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim','seller_cash']),
 22:(['buyer'],'Buyer leans through driver window and raises a two-finger sign; other hand remains at steering area. Do not exchange anatomical hands without pose evidence.',
     ['driver_seat','buyer_elbow_sill','steering_wheel'],['vehicle_shell','vehicle_interior','steering_rim']),
 23:(['owner','buyer'],'Owner remains on sidewalk, back toward camera; buyer stays in departing vehicle. Smoke and traffic move independently of owner.',
     ['seller_stand','driver_seat','steering_wheel'],['vehicle_shell','vehicle_glazing','vehicle_interior']),
 24:(['owner'],'Owner front-facing on same sidewalk, reacting to impact560. Debris is separate from body; nearer left wheel has its own foreground path.',
     ['seller_reaction_stand'],['crash_debris']),
}

ALIASES={'seat_driver':'driver_seat','seat_passenger':'passenger_seat',
         'steering_center':'steering_wheel','door_window_driver':'driver_window'}
# Match crash_debris.POSES and its native visibility rule (first key onward).
# R11 retained the foreground wheel through622 and moved the hood entry to587;
# neither event may be truncated by the older metadata intervals.
DEBRIS_RANGES={'door_panel':(564,622),'plate':(568,622),
               'wheel_airborne':(574,622),'wheel_foreground':(578,622),
               'front_assembly':(587,622)}
GROUND_GUIDES={'front_bumper_owner_path','photo_crouch','repair_kneel','wheel_ground_contact',
               'wheel_work_bend','graduation_stand','beach_sit','seller_stand',
               'seller_reaction_stand','owner_s10_right_foot_bottom','admire_stand'}
ROLE={
 'driver_seat':'Hip/seat candidate; support surface and full torso/head envelope require pose validation.',
 'passenger_seat':'Passenger hip/seat candidate; visible companion only in S14.',
 'driver_eye':'Model-local driver eye guide, not recovered character gaze.',
 'steering_wheel':'Native steering centre; use separate rim targets and depth, never centre as hand contact.',
 'hand_left':'Steering rim target on car-local +X half; anatomical hand assignment is pending.',
 'hand_right':'Steering rim target on car-local -X half; anatomical hand assignment is pending.',
 'driver_window':'Open driver aperture guide; this point is not a glass plane or sill contact.',
 'buyer_elbow_sill':'Buyer forearm/sill contact candidate; S20 prefers its specific observed forearm guide.',
 'front_bumper_owner_path':'Owner floor/path guide outside car nose; earlier hidden feet are inferred.',
 'photo_crouch':'Shot-specific ground support guide. S05 physical-phone refinement uses observed near sole; S06 hidden support remains inferred. Never treat this alias as pelvis without its native role.',
 'admire_stand':'Alias of existing observed right-sole guide, not pelvis or geometric midpoint of both feet.',
 'repair_kneel':'Preserved provisional kneeling root; distinct native floor-silhouette guides, when present, are separate and are not joint centres.',
 'owner_s11_knee_floor':'Bottom outline of kneeling knee region at floor; not anatomical joint centre, pelvis or pressure centre.',
 'owner_s11_rear_toe_floor':'Visible trailing shoe-tip outline at floor; ankle, toe articulation and anatomical side remain unapproved.',
 'owner_s11_front_sole_floor':'Visible outer corner of forward shoe sole at floor; not ankle, sole centre or pressure centre.',
 'repair_front_contact':'Actual drill tip at upper fender; exact fastener identity remains inferred.',
 'drill_tip':'Physical drill chuck-tip target, in the original tool coordinate system.',
 'drill_grip':'Physical handle grip candidate; hand wrap/trigger finger require later source pose work.',
 'drill_trigger':'Trigger-finger target on native tool.',
 'drill_motor_rear':'Tool rear orientation reference, not a body contact.',
 'wheel_hub':'Native repair hub centre; detached tire remains unmounted in the observed interval.',
 'wheel_grip_L':'Observed farther tread-hand contact; L is a legacy ID, not anatomical left.',
 'wheel_grip_R':'Observed nearer tread-hand contact; R is a legacy ID, not anatomical right.',
 'wheel_axis':'Upright detached-wheel rotation centre/axis.',
 'wheel_ground_contact':'Actual lowest original-tire vertex against garage floor.',
 'wheel_work_bend':'Visible late shoe sole guide241–246; earlier supporting foot is not established.',
 'graduation_stand':'Inferred ground landing/shadow guide. Do not pin airborne graduation feet to it.',
 'beach_sit':'Ground seated-root candidate; body width and elbow reach remain unverified.',
 'rear_panel_touch':'Outer rear-quarter contact target; use the exact native surface receipt when present. Legacy coordinates and final hand contact remain unapproved.',
 'seller_stand':'Owner foot/root guide on sidewalk outside driver door; preserved across departure.',
 'seller_cash':'Owner cash grip alias; physical strapped bundle remains with owner, never buyer.',
 'seller_head_top':'S20 inferred head top at1.76m above sidewalk; not a measured universal character height.',
 'seller_hanging_hand':'S20 hanging-hand guide; final anatomy and wrist orientation pending.',
 'seller_reaction_stand':'Owner standing root on sidewalk through crash reaction; not parented to smoke/car.',
 'phone_hold':'Phone grip candidate; use explicit native surface binding when present. Legacy S07 guide and final anatomy remain unapproved.',
 'phone_camera':'Auxiliary image camera, separate from physical handheld optics. S17/S18 is a fixed-world retained listing photograph.',
 'phone_shutter':'Actual native UI shutter-surface centre when scene binding is available.',
}

DEPTH_RULES={
 'cabin':'Use native depth/transmission. Door skin, sill, roof, pillars, dash and wheel can each occlude different body layers; never apply one opaque whole-car mask.',
 'windshield':'Both seated characters remain behind actual front glazing; preserve reflections and partial transmission. The open driver aperture has no invented glass sheet.',
 'phone':'Far fingers behind phone body, near thumb in front of screen at shutter. Reconstruct hand in phone frame; preserve same-frame auxiliary capture exclusion.',
 'cash':'Fingers wrap actual strapped stack edges; correct front/reverse face follows native bundle orientation. Owner holds money throughout dialogue.',
 'wheel':'Far hand may be behind tread silhouette, near hand in front; exact tire surface points and normals are exported independently of anatomical labels.',
 'repair':'Drill grip in hand, chuck tip touches fender; near body can occlude drill shaft. Do not substitute central wheel-lug contact.',
 'crash':'Owner is a depth participant: most late debris is behind/aside body; near cropped wheel is foreground-left. Impact scattering560–569 may veil actor; later world dust must respect actor depth.',
}

def _unit(v):
    length=math.sqrt(sum(float(x)*float(x) for x in v))
    return [float(x)/length for x in v] if length>1e-12 else None

def _basis(matrix):
    return {axis:_unit([matrix[r][col] for r in range(3)])
            for col,axis in enumerate(('x','y','z'))} if matrix else None

def _transform_direction(matrix,vector):
    return _unit([sum(matrix[r][c]*vector[c] for c in range(3)) for r in range(3)])

def _axes(parent):
    if not parent:return 'World metres: +Z up; world X/Y retained from native scene.'
    if parent=='V01_E46_ROOT':return 'Vehicle metres: forward=-Y, driver side=+X, up=+Z.'
    if 'HANDHELD_PHONE' in parent:return 'Physical phone local metres: rear=+Y, screen=-Y, long axis=+Z; root scale is explicit in matrices.'
    if 'SELLER_CASH' in parent:return 'Cash local metres: obverse=+Y, reverse=-Y, long edge=Z; root scale is explicit in matrices.'
    if 'camera' in parent.lower():return 'Camera local metres: right=+X, up=+Y, optical forward=-Z.'
    return 'Parent-local metres; exact axes and scale are in exported matrices. No anatomical axis assumption.'

def _event_range(name,shot,start,end,raw):
    a=int(raw.get('frame_start',start));b=int(raw.get('frame_end_inclusive',end))
    if shot==3 and name.startswith('handheld_phone'):a=max(a,63)
    if shot==17 and name.startswith(('phone_','handheld_phone')):a,b=max(a,356),min(b,357)
    if shot==18 and name.startswith(('phone_','handheld_phone')):a,b=max(a,358),min(b,387)
    if shot==7 and name.startswith('phone_'):b=max(b,151) # same-absolute-frame outgoing blend component
    if shot==12 and name=='wheel_work_bend':a=max(a,241)
    if shot==11 and name.startswith('owner_s11_'):a,b=max(a,219),min(b,232)
    if name.startswith('crash_') and name[6:] in DEBRIS_RANGES:a,b=DEBRIS_RANGES[name[6:]]
    return [a,b]

def _role(name,obj=None):
    if obj is not None:
        for key in ('interaction_role','role'):
            if obj.get(key):return str(obj.get(key))
    if name in ROLE:return ROLE[name]
    if name.startswith('handheld_phone_grip_'):return 'Physical phone edge-grip candidate; anatomical handedness and contact pose unresolved.'
    if name.startswith('handheld_phone_'):return 'Physical handheld phone surface/orientation reference: '+name[len('handheld_phone_'):]
    if name.startswith('seller_cash_'):return 'Physical cash-stack '+name[len('seller_cash_'):]+'; grip and edge layers remain actor-dependent.'
    if name.startswith('owner_s06_'):return 'S06 observed screen-space '+name[len('owner_s06_'):]+' guide at inferred 3D pose depth.'
    if name.startswith('owner_s10_'):return 'S10 observed pose guide '+name[len('owner_s10_'):]+' on inferred vertical pose plane.'
    if name.startswith('crash_'):return 'Moving debris origin, not a hand-contact target: '+name[6:]
    return 'Reusable model guide; not an active character contact unless listed in this shot.'

def _object(scene,name):
    return scene.objects.get(name) if scene is not None and name else None

def _record(raw,receipt,scene,shot,start,end):
    name=ALIASES.get(raw['interaction_id'],raw['interaction_id'])
    obj=_object(scene,raw.get('object_id'));parent=raw.get('parent_object_id')
    matrix=deepcopy(raw.get('matrix_world'));local=deepcopy(raw.get('matrix_local'))
    if obj is not None:
        matrix=[list(row) for row in obj.matrix_world];local=[list(row) for row in obj.matrix_local]
        parent=obj.parent.name if obj.parent else None
    interval=_event_range(name,shot,start,end,raw)
    row={'interaction_id':name,'source_export_ids':[raw['interaction_id']],
         'object_id':raw.get('object_id'),'parent_object_id':parent,
         'coordinate_system':parent or 'WORLD','axis_convention':_axes(parent),
         'source_coordinate_label':raw.get('coordinate_system'),
         'frame_start':interval[0],'frame_end_inclusive':interval[1],
         'active_interval_contains_frame':interval[0]<=receipt['frame']<=interval[1],
         'world_xyz_m':[float(matrix[i][3]) for i in range(3)] if matrix else deepcopy(raw.get('world_position')),
         'parent_xyz_m':[float(local[i][3]) for i in range(3)] if local else None,
         'matrix_world':matrix,'matrix_local':local,'frame_basis_world':_basis(matrix),
         'basis_note':'Anchor basis is not a surface normal. Explicit surface_normal_world is separate.',
         'role':_role(name,obj),'surface_normal_world':None,'surface_normal_basis':'NOT_ESTABLISHED',
         'surface_tangent_world':None,'status':STATUS,
         'position_provenance':'EXPORTED_NATIVE_SCENE_COORDINATE; calibration quality remains separate.'}
    if obj is not None:
        row['anchor_properties']={key:obj.get(key) for key in
          ('status','calibration_status','basis','contact_inference','source_frame_zero_based') if obj.get(key) is not None}
        if obj.parent and obj.parent.type=='CAMERA':row['axis_convention']='Camera local metres: right=+X, up=+Y, optical forward=-Z.'
    if name=='phone_camera' and matrix:
        row['optical_axis_world']=_transform_direction(matrix,[0.,0.,-1.])
        row['camera_up_world']=_transform_direction(matrix,[0.,1.,0.])
        if shot==7 and receipt.get('handheld_phone',{}).get('S07_rigid_listing_phone'):
            capture=receipt['handheld_phone']['S07_rigid_listing_phone']['capture']
            row['capture_mode']=capture['mode']
            row['role']='Independent same-frame reconstructed scene photograph camera; not the moving phone rear-lens optical frame.'
            row['handheld_optical_axis_claimed']=False
            row['physical_optics_anchor_id']='handheld_phone_lens_center'
        if shot in (17,18):
            capture=receipt.get('handheld_phone',{}).get('S17_S18_rigid_photo_phone',{}).get('retained_photo',{})
            row['capture_mode']=capture.get('mode','RETAINED_LISTING_PHOTO')
            row['role']='Fixed-world retained listing photograph camera, regenerated from this native scene; not the moving phone rear-lens optical frame.'
            row['handheld_optical_axis_claimed']=False
            row['physical_optics_anchor_id']='handheld_phone_lens_center'
    if name in GROUND_GUIDES:
        row['surface_normal_world']=[0.,0.,1.]
        row['surface_tangent_world']=[1.,0.,0.]
        row['surface_normal_basis']='DECLARED_HORIZONTAL_SUPPORT_PLANE; guide contact itself is not automatically accepted.'
    beach=receipt.get('beach_contact_refinement',{})
    if beach.get('applied') and name in beach.get('contacts',{}):
        contact=beach['contacts'][name]
        row['surface_normal_world']=deepcopy(contact['normal_world'])
        row['surface_tangent_world']=deepcopy(contact['tangent_world'])
        row['surface_normal_basis']=contact['surface_normal_basis']
        for key in ('surface_object_id','surface_polygon_index','source_triangle_index','source_barycentric'):
            if key in contact:row[key]=deepcopy(contact[key])
        row['position_provenance']='NATIVE_S16_SOURCE_SURFACE_OR_GROUND_CANDIDATE; anatomy/contact remain unapproved'
    support=receipt.get('garage_support_guides',{}).get('contacts',{}).get(name)
    if shot==11 and support:
        row['surface_normal_world']=deepcopy(support['normal_world'])
        row['surface_tangent_world']=deepcopy(support['tangent_world'])
        row['surface_normal_basis']=support['surface_normal_basis']
        for key in ('surface_object_id','surface_polygon_index','surface_vertex_indices','surface_gap_m'):
            row[key]=deepcopy(support[key])
        row['native_contact_world_m']=deepcopy(support['world_m'])
        row['measurement_uncertainty_px1080']=support['measurement_uncertainty_px1080']
        row['joint_centre']=False
        row['centre_of_pressure']=False
        row['anatomical_side_assigned']=False
        row['position_provenance']='Native floor ray-hit at observed silhouette guide; not a solved knee/ankle or anatomical weight approval.'
    if shot==5 and name in ('handheld_phone_thumb_surface','phone_shutter') and matrix:
        row['surface_normal_world']=_transform_direction(matrix,[0.,-1.,0.])
        row['surface_tangent_world']=_transform_direction(matrix,[1.,0.,0.])
        row['surface_normal_basis']='PHYSICAL_PHONE_FRONT_PLANE_CANDIDATE; exact finger contact unapproved'
    wheel=receipt.get('repair_wheel_motion',{})
    if name in ('wheel_grip_L','wheel_grip_R','detached_wheel_top'):
        key={'wheel_grip_L':'far_hand','wheel_grip_R':'near_hand','detached_wheel_top':'top'}[name]
        contact=wheel.get(key,{})
        if contact.get('normal_car_local') is not None and matrix:
            # These anchors are unrotated in the vehicle root. Their matrix
            # basis therefore maps the audited car-local normal to world.
            row['surface_normal_world']=_transform_direction(matrix,contact['normal_car_local'])
            row['surface_normal_basis']='EXACT_NATIVE_TIRE_RAY_INTERSECTION'
            row['surface_polygon_index']=contact.get('tire_polygon_index')
            row['surface_object_id']=receipt.get('vehicle_diagnostics',{}).get('detached_wheel',{}).get('name')
    if name in ('handheld_phone_rear_center','handheld_phone_screen_center','seller_cash_front','seller_cash_back') and matrix:
        sign=-1 if name in ('handheld_phone_screen_center','seller_cash_back') else 1
        row['surface_normal_world']=_transform_direction(matrix,[0.,float(sign),0.])
        row['surface_tangent_world']=_transform_direction(matrix,[1.,0.,0.])
        row['surface_normal_basis']='NATIVE_PROP_DECLARED_FACE_AXIS; geometry supports this plane.'
    if name in ('handheld_phone_grip_left','handheld_phone_grip_right','seller_cash_grip_left','seller_cash_grip_right','seller_cash') and matrix:
        sign=-1 if name.endswith('_right') else 1
        row['surface_normal_world']=_transform_direction(matrix,[float(sign),0.,0.])
        row['surface_tangent_world']=_transform_direction(matrix,[0.,0.,1.])
        row['surface_normal_basis']='PROP_EDGE_AXIS_CANDIDATE; this does not certify the final fingertip or curved edge contact.'
    photo_contact=receipt.get('handheld_phone',{}).get('S17_S18_rigid_photo_phone',{}).get('native_contacts',{}).get(name)
    if shot in (17,18) and photo_contact:
        row['surface_normal_world']=deepcopy(photo_contact['normal_world'])
        row['surface_tangent_world']=deepcopy(photo_contact['tangent_world'])
        row['surface_normal_basis']=photo_contact['surface_normal_basis']
        row['surface_object_id']=photo_contact['surface_object_id']
        row['surface_polygon_index']=photo_contact['surface_polygon_index']
        row['contact_binding_kind']='ACTUAL_NATIVE_SURFACE_RAY_HIT'
        row['position_provenance']='Native rigid phone polygon ray hit; anatomical wrap and temporal contact remain unapproved.'
        row['native_contact_world_m']=deepcopy(photo_contact['world_m'])
        row['anchor_to_native_surface_distance_m']=math.sqrt(sum((a-b)**2 for a,b in zip(row['world_xyz_m'],photo_contact['world_m'])))
    listing_contact=receipt.get('handheld_phone',{}).get('S07_rigid_listing_phone',{}).get('native_surface_contacts',{}).get(name)
    if shot==7 and listing_contact:
        for key in ('surface_normal_world','surface_tangent_world','surface_normal_basis','contact_binding_kind'):
            row[key]=deepcopy(listing_contact[key])
        row['surface_object_id']=listing_contact['native_surface_object']
        row['surface_polygon_index']=listing_contact['native_surface_polygon_index']
        row['native_contact_world_m']=deepcopy(listing_contact['world_m'])
        row['position_provenance']='Native rigid S07 phone polygon ray hit; final drawn grasp, press and temporal contact remain unapproved.'
        row['anchor_to_native_surface_distance_m']=math.sqrt(sum((a-b)**2 for a,b in zip(row['world_xyz_m'],listing_contact['world_m'])))
    if name.startswith('crash_'):
        piece=receipt.get('crash_debris',{}).get('pieces',{}).get(name[6:],{})
        row['piece_state']=deepcopy(piece)
        row['native_visible']=bool(piece.get('visible',False))
        row['basis_note']='This empty only follows piece position; use piece_state.rotation_xyz_radians, not the empty basis, for debris orientation.'
    return row

def _native_phone_shutter(scene,receipt,shot,start,end):
    obj=_object(scene,'Phone shutter inner')
    if obj is None or obj.type!='MESH' or not obj.data.vertices:return None
    centre=sum((v.co for v in obj.data.vertices),obj.data.vertices[0].co*0)/len(obj.data.vertices)
    world=obj.matrix_world@centre;parent=obj.parent
    local=parent.matrix_world.inverted()@world if parent else world
    normal=(obj.matrix_world.to_3x3().inverted().transposed()@obj.data.polygons[0].normal).normalized()
    viewer=scene.camera or parent
    if viewer is not None and normal.dot(viewer.matrix_world.translation-world)<0:normal=-normal
    interval=_event_range('phone_shutter',shot,start,end,{})
    return {'interaction_id':'phone_shutter','source_export_ids':['phone_shutter'],
            'object_id':obj.name,'surface_polygon_index':0,
            'parent_object_id':parent.name if parent else None,
            'coordinate_system':parent.name if parent else 'WORLD',
            'axis_convention':'Camera local metres: +X right,+Y up,-Z forward.',
            'frame_start':interval[0],'frame_end_inclusive':interval[1],
            'active_interval_contains_frame':interval[0]<=receipt['frame']<=interval[1],
            'world_xyz_m':list(world),'parent_xyz_m':list(local),
            'matrix_world':[list(row) for row in obj.matrix_world],
            'matrix_local':[list(row) for row in obj.matrix_local],
            'surface_normal_world':list(normal),
            'surface_tangent_world':list((obj.matrix_world.to_3x3().col[0]).normalized()),
            'surface_normal_basis':'ACTUAL_NATIVE_UI_POLYGON_ORIENTED_TOWARD_VIEWER; source polygon winding is not changed',
            'role':ROLE['phone_shutter'],
            'position_provenance':'Centroid of the actual native shutter disk; includes phone-rise transform, size and shot-specific layout.',
            'matrix_translation_note':'Object origin differs from the disk centre: use world_xyz_m/parent_xyz_m for fingertip target.',
            'status':STATUS}

def _native_surfaces(scene):
    """Bind only actual object/material/source IDs, never draw or edit masks."""
    groups={k:[] for k in ('vehicle_shell','vehicle_glazing','vehicle_interior','steering_rim',
       'vehicle_wheels','repair_hub','detached_wheel','handheld_phone','phone_front','repair_drill','seller_cash','money_notes','crash_debris')}
    if scene is None:return groups
    vehicle=_object(scene,'V01_E46_ROOT')
    car_objects=set(vehicle.children_recursive) if vehicle else set()
    for obj in scene.objects:
        if obj.type not in ('MESH','CURVE','FONT'):continue
        source=str(obj.get('sourcePart',''))
        materials=[]
        for slot in obj.material_slots:
            mat=slot.material
            materials.append(str(mat.get('v01_source_material',mat.name)) if mat else '')
        bound={'object_id':obj.name,'source_part':source or None,'material_source_ids':materials,
               'native_hide_render':bool(obj.hide_render),'selection':'native object, use depth testing; not a flat opaque whole-object mask'}
        selected=[]
        if obj in car_objects:
            if '/door_4/' in source or 'roof lining' in obj.name.lower() or 'header' in obj.name.lower():selected.append('vehicle_shell')
            if '/glass-side-front_' in source:selected.append('vehicle_glazing')
            if '/door-interior_' in source or '/glass-side-internal-trim_' in source or '/hood-plastic-trim_' in source:selected.append('vehicle_interior')
            if '/steering-wheel-rim_' in source:selected.append('steering_rim')
            if any(m.startswith('tire-low') for m in materials):
                selected.append('detached_wheel' if 'detached' in obj.name.lower() else 'vehicle_wheels')
            if any(x in obj.name for x in ('S12','repair hub')):selected.append('repair_hub')
        if obj.name.startswith('V01 HANDHELD PHONE') or obj.name.startswith('V01 PHONE REAR'):selected.append('handheld_phone')
        if obj.name.startswith(('Phone','V01 HANDHELD PHONE','V01 PHONE REAR','V01 PHOTO PHONE UI','V01 S07 LISTING PHONE UI ')):selected.append('phone_front')
        if obj.name.startswith('V01_S11') and obj.type=='MESH':selected.append('repair_drill')
        if obj.name.startswith('V01 USD100'):selected.append('seller_cash')
        if obj.pass_index==1901:selected.append('money_notes')
        if obj.name.startswith('V01_CRASH') or obj.name.startswith('V01 authored plate'):selected.append('crash_debris')
        for key in selected:groups[key].append(deepcopy(bound))
    return groups

def _known_gaps(shot,frame,receipt=None):
    gaps=[]
    receipt=receipt or {}
    def gap(code,detail,required_before):gaps.append({'id':code,'detail':detail,'required_before':required_before})
    if shot==4:
        if receipt.get('handheld_phone',{}).get('S04_S06_bundle'):
            gap('S04_JOINT_PHONE_NATIVE_QA_PENDING','The joint20cm phone/camera/shared-world candidate replaces the known D82 hood occlusion. Numeric body rays are clear, but actual native visibility, context motion and hand envelope still require image/clip review.','ENVIRONMENT_PASS')
        else:
            gap('S04_PHONE_OCCLUDED_BY_HOOD','Actual D82 phone is hidden behind the foreground hood despite source-visible phone. Existing phone pose is not ready for a hand binding. S06 pose must remain independent.','ENVIRONMENT_PASS')
    if shot==5:
        if receipt.get('handheld_phone',{}).get('front_screen_capture_added'):
            gap('S05_PHYSICAL_CAPTURE_NATIVE_QA_PENDING','A20cm physical phone and native rear-lens auxiliary capture are declared. Require actual same-frame screen pixels, orientation and95→96 motion review before acceptance; placeholder declaration alone is not proof.','ENVIRONMENT_PASS')
        else:
            gap('S05_VISIBLE_PHONE_MISSING','Reference95/101/107 contains a small raised phone in the crouched owner hands; no S05 phone/physical grip/capture target is built. Coordinates must be fitted, not borrowed blindly from S06.','ENVIRONMENT_PASS')
    if shot==10 and frame<206:
        gap('S10_EARLY_POSE_GUIDES','Current measured owner guides are declared206–217; early202–205 pose needs adjacent-frame validation.','CHARACTER_POSE_EXPANSION')
    if shot==11:
        if receipt.get('garage_support_guides',{}).get('applied'):
            gap('S11_NATIVE_SUPPORT_ANATOMY_PENDING','Three distinct floor-silhouette candidates bind actual native floor polygons. Joint centres, shoe contact areas, pelvis, limb sides, weight and hand/drill articulation remain unapproved; require native projection and A/A+B motion QA.','CHARACTER_CONTACT_APPROVAL')
        else:
            gap('S11_KNEE_AND_SHOE_SUPPORTS','Single repair_kneel point does not separately define supporting knee, foot and floor normal/clearance. Actual drill/fender target is present.','CHARACTER_CONTACT_APPROVAL')
    if shot==12 and frame<241:
        gap('S12_EARLY_FOOT_DEPTH','wheel_work_bend exists only241–246. Earlier wheel grips are valid native tire intersections, but hidden foot/body-support placement is unresolved.','CHARACTER_CONTACT_APPROVAL')
    if shot==15:
        gap('S15_AIRBORNE_POSE','graduation_stand is an inferred landing/shadow point; actual bent legs and height must be recovered from adjacent poses, not grounded by this ID.','CHARACTER_POSE_EXPANSION')
    if shot==16:
        if receipt.get('beach_contact_refinement',{}).get('applied'):
            gap('S16_SURFACE_CONTACT_POSE_PENDING','Rear-quarter guide is bound to the exact imported source triangle and seated guide to native ground. Hand shape, anatomical assignment, elbow reach and temporal contact remain unapproved.','CHARACTER_CONTACT_APPROVAL')
        else:
            gap('S16_REAR_QUARTER_CONTACT','Legacy rear_panel_touch(.15,1.65,.75) is too central for the outer-quarter contact. Surface-constrained replacement awaits numeric/source review; do not bind final hand.','CHARACTER_CONTACT_APPROVAL')
    if shot in (1,2,8,13,14,19,20,21,22,23):
        gap('CABIN_CONTACT_ENVELOPE','The native surface candidates, when exported, are separate from actor locators. Hip/torso/head clearance, anatomical assignment, hand wrap and temporal contact remain unvalidated. Never substitute locator rotation for a surface normal.','CHARACTER_CONTACT_APPROVAL')
    if shot==7:
        if receipt.get('handheld_phone',{}).get('S07_rigid_listing_phone'):
            gap('S07_RIGID_PHONE_NATIVE_MOTION_PENDING','One20cm native handset, fixed UI and independent same-frame capture replace the legacy fixed rectangle. Actual bevel/capture edges, Photo readability and125–151 continuous motion require native review.','ENVIRONMENT_PASS')
            gap('S07_RIGID_PHONE_ANATOMICAL_WRAP','Hold, shutter and lower support bind actual case/glass polygons. Final drawn fingers, palm, thumb press, weight and occlusion remain unapproved.','CHARACTER_CONTACT_APPROVAL')
        else:
            gap('FRONT_PHONE_HAND_WRAP','Generic phone_hold remains an approximate camera-space guide. Shutter can be bound to real geometry, but near/far finger edge contacts still require physical phone pose fitting.','CHARACTER_CONTACT_APPROVAL')
    if shot in (17,18) and 356<=frame<=387:
        gap('RIGID_PHOTO_PHONE_ANATOMICAL_WRAP','Hold and shutter candidates bind actual native case/glass polygons. Near thumb articulation, far finger wrap, weight and temporal contact still require A/A+B character integration and native motion QA.','CHARACTER_CONTACT_APPROVAL')
    return gaps

def build_interaction_registry(receipt,scene=None):
    """Return JSON-safe metadata after environment._export_interactions.

    Runtime: build_interaction_registry(receipt, bpy.context.scene).
    Offline audit: build_interaction_registry(saved_builder_metadata).
    The caller may save the returned JSON in the scene; this function does not
    mutate receipt, scene, objects, transforms, materials, geometry or camera.
    """
    frame=int(receipt['frame']);shot_id=receipt['shot_id'];shot=int(shot_id.rsplit('S',1)[1])
    spec=json.loads(SPEC_PATH.read_text())
    source=next(x for x in spec['shots'] if x['id']==shot_id)
    start,end=source['frame_start'],source['frame_end_inclusive']
    actors,pose,required,depth_groups=SHOT_RULES[shot]
    if receipt.get('intentional_black_transition'):
        return {'schema':SCHEMA,'frame':frame,'shot_id':shot_id,'intentional_black_transition':True,
                'actors':[],'anchors':[],'canonical_groups':[],'issues':[],
                'status':'INTENTIONAL_TITLE_ONLY_BLACK_FRAME_NO_VISIBLE_INTERACTION'}
    records={};issues=_known_gaps(shot,frame,receipt)
    for raw in receipt.get('interactions',[]):
        row=_record(raw,receipt,scene,shot,start,end);name=row['interaction_id']
        if name in records:
            records[name]['source_export_ids'].extend(row['source_export_ids'])
        else:records[name]=row
    if shot==20 and 'buyer_s20_forearm_contact' in records:
        row=deepcopy(records['buyer_s20_forearm_contact']);row['interaction_id']='buyer_elbow_sill'
        row['role']='S20 forearm-to-sill candidate from the shot-specific observed contact guide.'
        row['supersedes_export_object_id']=records.get('buyer_elbow_sill',{}).get('object_id')
        records['buyer_elbow_sill']=row
    if shot==10 and 'owner_s10_right_foot_bottom' in records:
        row=deepcopy(records['owner_s10_right_foot_bottom']);row['interaction_id']='admire_stand'
        row['role']=ROLE['admire_stand'];records['admire_stand']=row
    shutter=(_native_phone_shutter(scene,receipt,shot,start,end)
             if shot==7 and not receipt.get('handheld_phone',{}).get('S07_rigid_listing_phone') else None)
    if shutter:
        shutter['supersedes_export_object_id']=records.get('phone_shutter',{}).get('object_id')
        records['phone_shutter']=shutter
    groups={}
    if shot in (3,4,5,6):
        grips=[name for name in ('handheld_phone_grip_left','handheld_phone_grip_right') if name in records]
        if grips:groups['phone_hold']={'interaction_id':'phone_hold','member_anchor_ids':grips,
          'role':'Two physical handheld-phone edge targets; no assumed anatomical hand mapping.',
          'frame_start':max(records[k]['frame_start'] for k in grips),
          'frame_end_inclusive':min(records[k]['frame_end_inclusive'] for k in grips),'status':STATUS}
    surfaces=_native_surfaces(scene)
    # Required group coverage is event-aware. An intentionally absent prop is
    # not missing; an empty required group cannot be labelled a live binding.
    active_depth_groups=[name for name in depth_groups if not (
        (shot==3 and name=='handheld_phone' and frame<63) or
        (shot==17 and name=='phone_front' and frame<356) or
        (shot==18 and name=='phone_front' and frame>387) or
        (shot==18 and name=='money_notes' and frame<383) or
        (shot==19 and name=='money_notes' and frame>400) or
        (shot==24 and name=='crash_debris' and frame<564))]
    coverage={name:{'native_object_count':len(surfaces[name]),
                    'render_enabled_object_count':sum(not row['native_hide_render'] for row in surfaces[name]),
                    'required_at_this_frame':name in active_depth_groups}
              for name in depth_groups}
    missing_surface_groups=[name for name in active_depth_groups
                            if coverage[name]['render_enabled_object_count']==0]
    if scene is not None and missing_surface_groups:
        issues.append({'id':'REQUIRED_NATIVE_OCCLUSION_SURFACE_MISSING',
                       'surface_groups':missing_surface_groups,
                       'detail':'No render-enabled native surface was resolved for these active groups; no mask or binding was invented.'})
    from .cabin_surface_bindings import build_cabin_surface_bindings
    cabin_surfaces=build_cabin_surface_bindings(scene,records,shot,frame)
    if shot==14:
        groups['windshield_occlusion']={'interaction_id':'windshield_occlusion',
          'surface_groups':['vehicle_glazing','vehicle_shell','vehicle_interior','steering_rim'],
          'frame_start':start,'frame_end_inclusive':end,'role':DEPTH_RULES['windshield'],
          'binding_state':('LIVE_OBJECT_BINDINGS' if not missing_surface_groups else 'INCOMPLETE_NATIVE_OBJECT_BINDINGS')
                          if scene is not None else 'REQUIRES_LIVE_SCENE_BINDINGS',
          'status':STATUS}
    # Inactive memory/prop anchors are retained as reusable data, but not
    # silently interpreted as an active person in an establishing shot.
    active_required=[];missing=[]
    for name in required:
        active=not ((shot==3 and name=='phone_hold' and frame<63)
                    or (shot==17 and name.startswith('phone_') and frame<356)
                    or (shot==18 and name.startswith('phone_') and frame>387)
                    or (shot==12 and name=='wheel_work_bend' and frame<241))
        if not active:continue
        active_required.append(name)
        if name not in records and name not in groups:missing.append(name)
    for name,row in records.items():
        row['required_by_current_shot']=name in active_required
        if row['required_by_current_shot'] and not row['active_interval_contains_frame']:
            issues.append({'id':'REQUIRED_ANCHOR_OUTSIDE_DECLARED_INTERVAL','anchor':name,
                           'detail':f'Native guide exists but declared interval is {row["frame_start"]}..{row["frame_end_inclusive"]}.'})
    if missing:issues.append({'id':'REQUIRED_INTERACTION_BINDING_MISSING','anchors':missing,
                             'detail':'No coordinate was invented to fill these bindings.'})
    if scene is None:
        issues.append({'id':'LIVE_SURFACE_BINDING_PENDING','detail':'Offline saved-receipt audit cannot resolve native surface IDs or the actual shutter polygon.'})
    elif int(scene.frame_current)!=frame:
        issues.append({'id':'SCENE_RECEIPT_FRAME_MISMATCH','scene_frame':int(scene.frame_current),'receipt_frame':frame})
    result={'schema':SCHEMA,'video_id':'VIDEO_01','reference_sha256':REFERENCE_SHA,
      'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'frame':frame,'timestamp_seconds':frame/24,'shot_id':shot_id,'shot_frame_range':[start,end],
      'evaluated_component':deepcopy(receipt.get('transition_component')),
      'units':'metres; zero-based source frames; exported matrix scale must be retained',
      'actors':[{'id':actor,'render_object_created':False,
                 'frame_start':356 if shot==17 else start,
                 'frame_end_inclusive':max(end,151) if shot==7 else min(end,387) if shot==18 else end,
                 'visible_in_picture_expected':not((shot==17 and frame<356) or (shot==18 and frame>387))} for actor in actors],
      'expected_pose_and_action':pose,'pose_status':'OBSERVED_ACTION; 3D DEPTH AND ANATOMY REMAIN CANDIDATE',
      'required_interactions':active_required,'source_spec_interaction_ids':source['interaction_ids'],
      'anchors':[records[k] for k in sorted(records)],
      'canonical_groups':[groups[k] for k in sorted(groups)],
      'cabin_native_surface_candidates':cabin_surfaces,
      'occlusion':{'required_surface_groups':active_depth_groups,
          'shot_surface_groups':depth_groups,'native_surface_coverage':coverage,
          'missing_required_surface_groups':missing_surface_groups,
          'native_bindings':{k:surfaces[k] for k in depth_groups},
          'rules':[DEPTH_RULES[k] for k in (
             ('cabin',) if shot in (1,2,8,13,19,20,21,22,23) else ()) +
             (('windshield',) if shot==14 else ()) +
             (('phone',) if shot in (3,4,5,6,7,17,18) else ()) +
             (('cash',) if shot in (19,20,21) else ()) +
             (('repair',) if shot==11 else ()) +
             (('wheel',) if shot==12 else ()) +
             (('crash',) if shot==24 else ())],
          'method':'Depth-aware native surfaces/partial transmission; masks are not computed by this registry.',
          'actor_absence_excluded_from_environment_QA':True},
      'issues':issues,'missing_required_anchor_ids':missing,
      'read_only_geometry_camera_material_contract':True,'status':STATUS}
    if shot==24:
        result['event_timeline']={'impact':560,'camera_scattering':[560,569],
          'debris_native_visibility_ranges':DEBRIS_RANGES,
          'note':'Native piece visibility is an event binding, not motion approval or proof each first key is visible through dust.'}
    if shot in (7,8):
        result['transition_interaction_note']='Outgoing S07 hand/phone must be evaluated at same absolute144–151 as incoming S08, then composited with the declared blend; no frozen hand plate.'
    if shot in (18,19):
        result['event_timeline']={'money_onset':383,'phone_bleach_onset':387,'opaque_white':[388,392],
            'cabin_reveal':[393,395],'flying_notes_clear_by':401,
            'note':'Foreground currency, title and SOLD depth follow the existing native masks; no inferred cash transfer.'}
    return result
