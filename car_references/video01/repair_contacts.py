"""S11/S12 real tool contact and held wheel motion; GitHub build only.

Measurements come from the actual F218-F248 source window inspected with the
Video Tool at 12fps, then 24fps over the short wheel action. Native F234,
F236 and F242 establish the same upright, grounded wheel size. No source
pixels, replacement tire, final character drawing or camera-facing prop is
used. The camera constants below are a bounded candidate, not a visual pass.
"""
import json
import math

S12_LENS_MM=34.026869
S12_SHIFT_Y=.002399380
S12_CAMERA_LOCATION=(-3.249,-1.05,.60)
S12_CAMERA_TARGET=(-.70,-1.640,.310)
TIRE_RADIUS=.320332

# Actual source holds are retained. A smoothstep through F246 was wrong:
# the wheel enters fast, advances in held increments, then remains in place
# while the owner straightens. The final hold starts at the 10.041667s sample.
# XY is the existing rigid grounded fit with the camera/frustum constants
# above. The recorded BBS cap phases are observations, not a rolling law:
# their 0.70008-rad turn covered only 0.22426 m while the tire moved 0.42635 m.
# R12 keeps the initial phase and derives subsequent turn from ground-path
# length; the upright wheel's horizontal axle is perpendicular to travel.
# This 8.1-10.6-degree heading is a physical inference, not a measured source
# pose. It cancels the old fixed-yaw axial drift while preserving the source
# held cadence, path, grip angles and final hold. Native motion QA is pending.
# Row: frame, X, Y, observed cap phase, far/near hand angle from top toward -Y.
WHEEL_KEYS=(
    (234,-1.087781386,-1.999664972,-.593264551,-.16,.27),
    (235,-1.072327900,-1.916579359,-.724063934,-.08,.31),
    (236,-1.058133996,-1.832005238,-.818222826,.02,.36),
    (238,-1.045691648,-1.744703196,-1.003843841,.00,.48),
    (239,-1.030256709,-1.661408817,-1.150175739,.07,.48),
    (241,-1.015000000,-1.579630603,-1.293343835,.30,.68),
)


def repair_wheel_state(frame):
    """Deterministic held state with spin tied to travelled ground distance.

    Positive Y travel requires negative X-axis spin. Do not interpolate
    through held frames or reset the phase at a key: either would change the
    source cadence. At each moving key the yaw follows the incoming path
    tangent; the entry pose uses the first outgoing tangent. Reorientation
    about the upright axis adds no velocity at an ideal point contact.
    The ideal circular-tire receipt is not native/faceted-mesh motion QA.
    """
    if not 234<=frame<=246:
        raise ValueError('S12 wheel motion exists only at F234-F246')
    key_index=max(i for i,row in enumerate(WHEEL_KEYS) if row[0]<=frame)
    row=WHEEL_KEYS[key_index]
    distance=sum(math.hypot(b[1]-a[1],b[2]-a[2])
                 for a,b in zip(WHEEL_KEYS[:key_index],WHEEL_KEYS[1:key_index+1]))
    spin=WHEEL_KEYS[0][3]-distance/TIRE_RADIUS
    a,b=(WHEEL_KEYS[key_index-1],row) if key_index else WHEEL_KEYS[:2]
    dx,dy=b[1]-a[1],b[2]-a[2]
    yaw=-math.atan2(dx,dy)
    increment=math.hypot(dx,dy) if key_index else 0.
    rolling_direction=(-math.sin(yaw),math.cos(yaw),0.)
    no_slip_residual=(math.hypot(dx-increment*rolling_direction[0],
                                dy-increment*rolling_direction[1]) if key_index else 0.)
    return {'key_frame':row[0],'location':(row[1],row[2],TIRE_RADIUS),
            'wheel_spin':spin,'yaw':yaw,'grip_angles':row[4:6],
            'observed_cap_spin_radians':row[3],
            'rolling':{'ground_path_distance_m':distance,'radius_m':TIRE_RADIUS,
                'phase_origin_radians':WHEEL_KEYS[0][3],
                'scalar_arc_residual_m':TIRE_RADIUS*abs(spin-WHEEL_KEYS[0][3])-distance,
                'incoming_increment_m':increment,
                'rolling_direction_car_local':rolling_direction,
                'ideal_contact_planar_residual_m':no_slip_residual,
                'heading_basis':'Incoming XY path tangent; entry uses first outgoing tangent',
                'native_contact_slip_verified':False,
                'status':'PATH_TANGENT_AND_ARC_LENGTH_RECONCILED_NATIVE_QA_PENDING'},
            'camera_lens_mm':S12_LENS_MM,'camera_shift_y':S12_SHIFT_Y,
            'status':'CANDIDATE_PENDING_NATIVE_GITHUB_MOTION_AND_FULL_SCENE_QA'}


def _tread_ray(centre,axial,angle,yaw):
    """A hand ray in the steered upright tread frame, independent of spin.

    The hand's observed top-to-side angle is preserved. Rotating its radial
    and axial basis with the wheel heading keeps the same physical grip on
    the original mesh without attaching the hand to a spinning material point.
    """
    c,s=math.cos(yaw),math.sin(yaw)
    radial=(s*math.sin(angle),-c*math.sin(angle),math.cos(angle))
    axis=(c,s,0.)
    origin=tuple(centre[i]+axis[i]*axial+radial[i]*(TIRE_RADIUS+.08) for i in range(3))
    return origin,tuple(-value for value in radial)


def _anchor(name,position,parent,start,end,role):
    import bpy
    obj=bpy.data.objects.new('V01_REPAIR_'+name,None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=parent;obj.location=position
    obj.empty_display_type='PLAIN_AXES';obj.empty_display_size=.018
    obj.hide_render=True
    obj['object_id']=name;obj['reference_frame_start']=start;obj['reference_frame_end']=end
    obj['coordinate_space']='V01_E46_ROOT metres, front=-Y, passenger=-X, up=+Z'
    obj['interaction_role']=role
    obj['status']='SOURCE_SURFACE_CANDIDATE_PENDING_CHARACTER_CONTACT_QA'
    return obj


def apply_s12_repair_motion(frame,vehicle,ground_world_z=0.):
    """Move only the existing detached wheel and create exact tread locators.

    Caller must set S12_LENS_MM/S12_SHIFT_Y on the existing S12 camera. This
    helper never changes any camera, vehicle panel, tire vertex or material.
    Returned anchors replace the old symmetric wheel_grip_L/R placeholders.
    """
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from .vehicle import set_detached_wheel_motion,refresh_vehicle_diagnostics

    state=repair_wheel_state(frame)
    set_detached_wheel_motion(vehicle,location=state['location'],
                              wheel_spin=state['wheel_spin'],yaw=state['yaw'])
    root=vehicle['root'];wheel=vehicle['detached_wheel'];mesh=wheel.data
    tire_slots={i for i,slot in enumerate(wheel.material_slots)
                if slot.material and slot.material.name.startswith('tire-low')}
    faces=[poly for poly in mesh.polygons if poly.material_index in tire_slots]
    if not faces:raise RuntimeError('S12 contact requires actual source tire faces')
    ids={vi for face in faces for vi in face.vertices}
    bpy.context.view_layer.update()
    relative=root.matrix_world.inverted()@wheel.matrix_world
    ground_car_z=ground_world_z-root.matrix_world.translation.z
    floor_before=min((relative@mesh.vertices[i].co).z for i in ids)
    wheel.location.z+=ground_car_z-floor_before
    bpy.context.view_layer.update()
    relative=root.matrix_world.inverted()@wheel.matrix_world
    vertices=[relative@vert.co for vert in mesh.vertices]
    tree=BVHTree.FromPolygons(vertices,[tuple(face.vertices) for face in faces],all_triangles=False)
    centre=Vector(wheel.location)

    def contact(axial,angle):
        origin,direction=_tread_ray(centre,axial,angle,state['yaw'])
        origin,direction=Vector(origin),Vector(direction)
        point,normal,index,distance=tree.ray_cast(origin,direction,.20)
        if point is None:raise RuntimeError('S12 proposed hand ray missed source tire')
        return point,{'tire_polygon_index':faces[index].index,'normal_car_local':list(normal),
                      'ray_origin_car_local':list(origin),'ray_distance_m':distance,
                      'ray_direction_car_local':list(direction),
                      'position_car_local':list(point),'surface':'original licensed tire'}

    far,far_record=contact(.045,state['grip_angles'][0])
    near,near_record=contact(-.045,state['grip_angles'][1])
    top,top_record=contact(0,0)
    vehicle['anchors']['detached_wheel_top'].location=top
    ground_index=min(ids,key=lambda i:vertices[i].z)
    ground=vertices[ground_index]
    anchors={
        'wheel_grip_L':_anchor('wheel_grip_L',far,root,234,246,
            'Observed farther hand on tread; anatomical handedness awaits character pose'),
        'wheel_grip_R':_anchor('wheel_grip_R',near,root,234,246,
            'Observed nearer hand on upper-right tread; anatomical handedness awaits character pose'),
        'wheel_ground_contact':_anchor('wheel_ground_contact',ground,root,234,246,
            'Exact lowest original tire vertex on garage floor'),
        'wheel_axis':_anchor('wheel_axis',centre,root,234,246,
            'Rigid wheel centre; horizontal spin axle is perpendicular to the path tangent'),
    }
    anchors['wheel_axis'].rotation_euler.z=state['yaw']
    anchors['wheel_axis']['spin_axis_car_local']=(math.cos(state['yaw']),math.sin(state['yaw']),0.)
    # Only the final visible shoe has a trustworthy ground observation. The
    # previous (-1.55,-2.1,0) projects outside the reference shoe at F242.
    # New point is the visible sole midpoint (972,1251), not inferred anatomy.
    if frame>=241:
        anchors['wheel_work_bend']=_anchor('wheel_work_bend',
            (-1.231837289,-2.065944007,ground_car_z),root,241,246,
            'Provisional visible shoe ground guide; pose/occluded heel unresolved')
    diagnostics={
        'source_frames':[234,235,236,237,238,239,240,241,242,244,246],
        'source_timestamps_seconds':[234/24,236/24,241/24,242/24,246/24],
        'sampling':'Video Tool research_fps_grid; native F237/F242/F245 cross-check',
        'motion':'Held increments with distance-derived spin and tangent yaw; final hold while owner straightens; no completed mounting',
        'source_surface_preserved':True,'wheel_geometry_modified':False,
        'source_tire_vertices':len(ids),'wheel_location_car_local':list(wheel.location),
        'spin_radians':state['wheel_spin'],'source_cap_angle_uncertainty_degrees':5,
        'source_cap_spin_radians':state['observed_cap_spin_radians'],
        'yaw_radians':state['yaw'],
        'heading_inference':'Physical path tangent; source cap phase is retained as observation, not a no-slip law',
        'rolling_reconciliation':state['rolling'],
        'ground_min_z_world':ground.z+root.matrix_world.translation.z,
        'floor_correction_m':ground_car_z-floor_before,
        'far_hand':far_record,'near_hand':near_record,'top':top_record,
        'hands':'Actual tire surface positions; final 2D hand shape/timing explicitly deferred',
        'camera_candidate':{'lens_mm':S12_LENS_MM,'shift_y':S12_SHIFT_Y,
            'position_rotation_unchanged':True,'full_car_and_garage_review_required':True},
        'collision_check':'Earlier zero paint-body/tire intersection tests used cap-fit phases; R12 distance-derived phases require native clearance QA',
        'rejected_fit':'35mm shift .005406801 low pixel residual caused body/tire intersections; not used',
        'status':'PENDING_GITHUB_F237_F242_F246_AND_F234_F246_CONTINUOUS_CLIP',
    }
    wheel['repair_motion_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    refresh_vehicle_diagnostics(vehicle)
    return {'anchors':anchors,'diagnostics':diagnostics,'state':state}


def attach_s11_drill_contact(drill,vehicle):
    """Replace the stale low arch locator with the actual native drill tip."""
    import bpy
    bpy.context.view_layer.update()
    tip=drill['anchors']['drill_tip']
    point=vehicle['root'].matrix_world.inverted()@tip.matrix_world.translation
    anchor=_anchor('repair_front_contact',point,vehicle['root'],219,232,
                   'Actual drill tip on source upper fender; fastener identity remains inferred')
    return {'anchors':{'repair_front_contact':anchor},
            'diagnostics':{'actual_tip_car_local':list(point),
                'retired_low_locator':[-.81,-1.47,.43],
                'observed_action':'Upper wheel-arch/fender work with wheel still fitted; not a central lug',
                'drill_pose_modified':False,'hand_driven_tool_motion':'Deferred to actual character integration'}}
