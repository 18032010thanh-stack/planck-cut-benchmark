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
# XY is a rigid grounded fit with camera/frustum constants above. Spin comes
# from the visible BBS cap orientation; the source does not show no-slip spin.
# Row: frame, X, Y, spin, far-hand/near-hand angle from tire top toward -Y.
WHEEL_KEYS=(
    (234,-1.087781386,-1.999664972,-.593264551,-.16,.27),
    (235,-1.072327900,-1.916579359,-.724063934,-.08,.31),
    (236,-1.058133996,-1.832005238,-.818222826,.02,.36),
    (238,-1.045691648,-1.744703196,-1.003843841,.00,.48),
    (239,-1.030256709,-1.661408817,-1.150175739,.07,.48),
    (241,-1.015000000,-1.579630603,-1.293343835,.30,.68),
)


def repair_wheel_state(frame):
    """Deterministic absolute-frame state, including source pose holds."""
    if not 234<=frame<=246:
        raise ValueError('S12 wheel motion exists only at F234-F246')
    row=max((row for row in WHEEL_KEYS if row[0]<=frame),key=lambda row:row[0])
    return {'key_frame':row[0],'location':(row[1],row[2],TIRE_RADIUS),
            'wheel_spin':row[3],'yaw':0.,'grip_angles':row[4:6],
            'camera_lens_mm':S12_LENS_MM,'camera_shift_y':S12_SHIFT_Y,
            'status':'CANDIDATE_PENDING_NATIVE_GITHUB_MOTION_AND_FULL_SCENE_QA'}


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
                              wheel_spin=state['wheel_spin'],yaw=0.)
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
        radial=Vector((0,-math.sin(angle),math.cos(angle)))
        origin=centre+Vector((axial,0,0))+radial*(TIRE_RADIUS+.08)
        point,normal,index,distance=tree.ray_cast(origin,-radial,.20)
        if point is None:raise RuntimeError('S12 proposed hand ray missed source tire')
        return point,{'tire_polygon_index':faces[index].index,'normal_car_local':list(normal),
                      'ray_origin_car_local':list(origin),'ray_distance_m':distance,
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
            'Rigid wheel spin axis; remains upright'),
    }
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
        'motion':'Held increments; final wheel hold while owner straightens; no completed mounting',
        'source_surface_preserved':True,'wheel_geometry_modified':False,
        'source_tire_vertices':len(ids),'wheel_location_car_local':list(wheel.location),
        'spin_radians':state['wheel_spin'],'source_cap_angle_uncertainty_degrees':5,
        'ground_min_z_world':ground.z+root.matrix_world.translation.z,
        'floor_correction_m':ground_car_z-floor_before,
        'far_hand':far_record,'near_hand':near_record,'top':top_record,
        'hands':'Actual tire surface positions; final 2D hand shape/timing explicitly deferred',
        'camera_candidate':{'lens_mm':S12_LENS_MM,'shift_y':S12_SHIFT_Y,
            'position_rotation_unchanged':True,'full_car_and_garage_review_required':True},
        'collision_check':'Pure NumPy source triangle tests: zero paint-body/tire intersections at all held states',
        'rejected_fit':'35mm shift .005406801 low pixel residual caused body/tire intersections; not used',
        'status':'PENDING_GITHUB_F234_F236_F242_AND_F234_F246_CONTINUOUS_CLIP',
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
