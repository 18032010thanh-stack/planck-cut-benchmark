"""F497/F498 reuse of F496's native outside-car source body layer.

Only the observed cap, face, torso and near arm are projected to the existing
F496 side plane. Original real rim pressure bindings remain intact. This is
explicit 2.5D source staging, not a new skeleton or a hidden-contact inference.
"""
import copy,os
SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
POLICY='S22_F497_F498_F496_OUTSIDE_BODY_LAYERS_R17'
RETAINED_GROUPS=frozenset({'far_steering_arm','near_steering_hand'})

def bind_geometry(scene,drawing,spec):
    import bpy
    from mathutils import Vector
    from .grounded_actor_plane_r03 import _project_groups
    from .window_lean_art_r08 import _car_bvh
    from .driving_contact_art_r10 import _mesh_proof
    frame=spec.get('placement_evidence',{}).get('frame')
    if (frame not in (497,498) or spec.get('source_sha256')!=SOURCE_SHA256
        or spec.get('reference_frame')!=frame or spec.get('post_binding_source_layers')!=POLICY
        or spec.get('contact_binding_status')!='EXPLICIT_NATIVE_PLANE_CONTACTS'):
        raise ValueError('Departure outside layers require exact F497/F498 observed source')
    vehicle=scene.objects.get('V01_E46_ROOT')
    if vehicle is None:raise RuntimeError('Departure outside layers need the existing licensed E46')
    retained={ob.name:ob.matrix_world.copy()for ob in drawing.layers if ob.get('character_part')in RETAINED_GROUPS}
    protected={ob.name:ob.matrix_world.copy()for ob in scene.objects if ob!=drawing.root and ob not in drawing.root.children_recursive}
    for ob in drawing.layers:
        if ob.type=='CURVE' and ob.data.render_resolution_u:ob.data.resolution_u=ob.data.render_resolution_u
    body=copy.copy(drawing);body.groups={k:v for k,v in drawing.groups.items()if k not in RETAINED_GROUPS}
    body.layers=[ob for ob in drawing.layers if ob.get('character_part')in body.groups]
    if not {'head','face','near_steering_arm','body'}<=set(body.groups):raise ValueError('Required observed outside body groups are missing')
    normal=(vehicle.matrix_world.to_3x3()@Vector((1.,0.,0.))).normalized()
    point=vehicle.matrix_world@Vector((.86,.05,.86))
    if normal.dot((scene.camera.matrix_world.translation-point).normalized())<.35:raise RuntimeError('Source camera is not outside the actual driver side')
    conversions=_project_groups(body,point,normal);bpy.context.view_layer.update()
    for name,matrix in {**retained,**protected}.items():
        if scene.objects[name].matrix_world!=matrix:raise RuntimeError('Outside body adaptation moved a protected native or hand transform: '+name)
    car,owners,_,objects=_car_bvh(scene,vehicle)
    records,_=_mesh_proof(scene,body,car,owners)
    failures=[r for r in records if r['car_intersections'] or r['car_camera_occlusions']]
    if failures:raise RuntimeError('Source-visible outside body remains intersected/hidden: '+repr(failures))
    for row in conversions:
        row['method']='F496_REUSED_SOURCE_BODY_OUTSIDE_CAR_ART_PLANE_NO_SUPPORT_CLAIM'
        row['pressure_contact_claimed']=False
    for ob in body.layers:ob['contact_plane_projection']=POLICY
    return {'schema':'S22_F497_F498_REUSED_F496_SOURCE_BODY_LAYER_R17','frame':frame,
            'source_sha256':SOURCE_SHA256,'actual_native_car_meshes':len(objects),
            'actual_outside_actor_meshes_checked':len(records),'mesh_checks':records,
            'body_projection':conversions,'car_intersections':0,'body_car_camera_occlusions':0,
            'retained_contact_groups':sorted(RETAINED_GROUPS),'retained_rim_hand_transforms_exact':True,
            'all_protected_native_transforms_exact':True,'body_side_plane_car_local_m':[.86,.05,.86],
            'accepted_F496_body_plane_reused':True,'source_body_head_near_arm_paths_unchanged':True,
            'whole_hand_collision_or_metric_anatomy_pass':False,'native_visual_pass':False,'native_motion_pass':False}

def bind(scene,drawing,spec):
    if os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('Departure body layer production requires genuine GitHub Blender')
    return bind_geometry(scene,drawing,spec)
