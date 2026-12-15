"""Source-bound roadside caller and a reusable seated exterior driver.

S02 uses the frozen 38 caller exposures unchanged. The driver's recognizable
head is reused with newly authored steering arms, placed at the real driver's
seat. Actual car glass, roof, body and dashboard supply every vehicle occlusion.
"""
from __future__ import annotations
import hashlib
import json
import math


def _camera_space(scene):
    from mathutils import Vector
    camera = scene.camera
    corners = camera.data.view_frame(scene=scene)
    xmin, xmax = min(v.x / -v.z for v in corners), max(v.x / -v.z for v in corners)
    ymin, ymax = min(v.y / -v.z for v in corners), max(v.y / -v.z for v in corners)
    def local(canvas, depth):
        return Vector(((xmin + (xmax-xmin)*canvas[0]/540)*depth,
                       (ymax - (ymax-ymin)*canvas[1]/960)*depth, -depth))
    return camera, (xmin, xmax, ymin, ymax), local


def _rows(scene, drawing, rows, spec):
    for row in rows:
        pivot = spec.get('head_pivot', [322,532]) if row['group'] in ('head','face') else spec.get('body_pivot',[320,700])
        before = len(drawing.layers)
        drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],pivot,
                      outline=row['outline_width'],stroke=row['stroke'])
        for obj in drawing.layers[before:]:
            obj.location.z = row['layer']*.00001 + (.000002 if obj['shape_role']=='ink stroke' else 0)
            obj['v02_native_actor_candidate'] = True
            obj['v02_actor_part'] = row['group']
            if hasattr(obj,'visible_transmission'): obj.visible_transmission=True


def build_roadside_caller(scene, context):
    import bpy
    from mathutils import Matrix, Vector
    import native_curve_geometry_r01 as native
    from car_references.video02.art.v02_passenger_approach_entry_r01 import get_pose_spec
    frame = context['frame']
    spec = get_pose_spec('V02_S02',frame)
    if spec is None or not spec['paths_and_markers_already_include_placement']:
        raise ValueError('Missing unchanged S02 observed caller exposure')
    camera, (xmin,xmax,ymin,ymax), local = _camera_space(scene)
    origin = camera.matrix_world.translation.copy()
    support_canvas = [spec['body_pivot'][0],1180]
    direction = camera.matrix_world.to_3x3() @ local(support_canvas,1)
    if direction.z >= -.01: raise ValueError('Caller support ray does not meet native ground')
    support = origin + direction*((.02-origin.z)/direction.z)
    depth = -(camera.matrix_world.inverted() @ support).z
    if not .8 < depth < 7: raise ValueError('Caller support depth is outside the native roadside')
    native.PALETTE = dict(spec['palette'])
    drawing = native.Drawing(scene,'V02 observed roadside caller',depth,frame)
    drawing.unit = (ymax-ymin)*depth/960
    drawing.root.matrix_world = camera.matrix_world @ Matrix.Translation(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth))
    rows = spec['factory'](); _rows(scene,drawing,rows,spec)
    phone = bpy.data.objects.get('V02 approach licensed phone')
    if phone is None: raise ValueError('S02 requires the separate licensed phone')
    meshes = [o for o in phone.children_recursive if o.type=='MESH']
    if len(meshes)!=2 or any(o.get('v02_asset_id')!='smartphone' for o in meshes):
        raise ValueError('Caller phone is not the two actual licensed native meshes')
    registration = spec.get('phone_prop_registration')
    if registration:
        quad = registration['observed_visible_case_quad_canvas']
        center = [sum(p[a] for p in quad)/4 for a in (0,1)]
        height = ((quad[3][0]-quad[0][0])**2+(quad[3][1]-quad[0][1])**2)**.5
        tilt = math.atan2(quad[3][0]-quad[0][0],quad[3][1]-quad[0][1])
    else:
        # The lowered right arm/phone is outside this observed crop. Keep a
        # real offscreen held phone, without a render visibility toggle.
        center = [max(610,spec['head_pivot'][0]+90),760]
        height,tilt = 42.,math.radians(10)
    phone_depth = depth-.012
    scale = height*(ymax-ymin)*phone_depth/960/.15
    phone.matrix_world = (camera.matrix_world @ Matrix.Translation(local(center,phone_depth))
        @ Matrix.Rotation(tilt,4,'Z') @ Matrix.Rotation(math.radians(48),4,'Y')
        @ Matrix.Rotation(math.radians(-90),4,'X') @ Matrix.Scale(scale,4)
        @ Matrix.Translation(Vector((0,-.00125,-.075))))
    bpy.context.view_layer.update()
    hits=[]
    if registration:
        graph = bpy.context.evaluated_depsgraph_get()
        for name in ['phone_index_edge','phone_middle_edge']:
            canvas=spec['contact_landmarks_canvas'][name]
            ray=(camera.matrix_world.to_3x3()@local(canvas,1)).normalized(); found=[]
            for obj in meshes:
                evaluated=obj.evaluated_get(graph); inv=evaluated.matrix_world.inverted()
                valid,p,n,face=evaluated.ray_cast(inv@origin,(inv.to_3x3()@ray).normalized())
                if valid:
                    point=evaluated.matrix_world@p
                    found.append({'landmark':name,'canvas':canvas,'object':obj.name,'polygon':int(face),
                                  'point_world_m':list(point),'camera_depth_m':-(camera.matrix_world.inverted()@point).z,
                                  'ray_distance_m':(point-origin).length})
            if not found: raise ValueError('Observed S02 finger misses actual native phone: '+name)
            hits.append(min(found,key=lambda row:row['ray_distance_m']))
        target=min(row['camera_depth_m'] for row in hits)-.0015
        for group_name in ['phone_hand','phone_arm']:
            group=drawing.groups.get(group_name)
            if group:
                ratio=target/depth;group.location.x*=ratio;group.location.y*=ratio
                group.location.z=depth-target;group.scale=(ratio,ratio,ratio)
    return {'role':'passenger_red_hoodie','schema':'CAR_V02_ROADSIDE_CALLER_NATIVE_R01','frame':frame,
            'source_sha256':spec['source_sha256'],'drawing_id':spec['drawing_id'],
            'artwork_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
            'native_curve_objects':len(drawing.layers),'native_body_depth_m':depth,
            'offscreen_support_world_m':list(support),'support_inferred_not_visible_foot_qa':True,
            'native_phone_surface_hits':hits,'phone_is_offscreen_held_inference':registration is None,
            'actual_phone_yaw_degrees':48.,'phone_hidden_width_is_inferred':True,'phone_arbitrarily_hidden':False,'source_projection_preserved':True,'source_art_paths_changed':False,
            'source_exposure':spec['source_exposure_hold'],'native_visual_pass':False,
            'native_motion_pass':False,'whole_hand_collision_pass':False,'final_pass':False}


def build_wide_driver(scene,context):
    import bpy
    from mathutils import Matrix,Vector
    from bpy_extras.object_utils import world_to_camera_view
    import native_curve_geometry_r01 as native
    from native_vehicle_action_r01 import parent_preserving_world
    from car_references.video02.art.v02_driver_phone_cup_r01 import driver_phone_cup_f126,PALETTE,SOURCE_SHA256
    from car_references.video02.art.artwork_r01 import shape,stroke
    frame=context['frame'];camera=scene.camera
    root=bpy.data.objects.get('V02 native hero vehicle motion');seat=bpy.data.objects.get('V02 driver Recaro seat')
    rim=bpy.data.objects.get('V02 steering rim')
    if root is None or seat is None or rim is None:raise ValueError('Wide driver requires actual moving car, licensed seat and native steering rim')
    native.PALETTE=dict(PALETTE);unit=.00105
    head_center=root.matrix_world@Vector((.43,-.035,1.115))
    depth=-(camera.matrix_world.inverted()@head_center).z
    if depth <= .05:raise ValueError('Driver head crossed the camera')
    drawing=native.Drawing(scene,'V02 exterior steering driver',depth,frame);drawing.unit=unit
    rotation=camera.matrix_world.to_quaternion().to_matrix().to_4x4()
    translation=head_center-rotation.to_3x3()@Vector(((322-270)*unit,(480-410)*unit,0))
    drawing.root.matrix_world=Matrix.Translation(translation)@rotation
    rows=[dict(row) for row in driver_phone_cup_f126() if row['group'] in ('head','face')]
    rows += [shape('Wide driver seated shirt','M 291 519 L 357 513 L 393 541 Q 409 563 410 599 L 405 712 L 253 712 L 248 586 Q 248 548 276 532 Z','shirt',5,'body',1.2),
             shape('Wide driver shirt shadow','M 259 564 L 280 553 L 274 663 L 291 712 L 253 712 L 248 586 Z','shirt_shade',6,'body'),
             shape('Wide driver visible neck','M 302 510 L 356 503 L 357 528 L 332 548 L 311 539 Z','skin',10,'neck',.8),
             shape('Wide driver collar','M 294 523 L 315 540 L 331 548 L 355 523 L 367 526 L 335 561 L 309 552 L 286 532 Z','shirt_trim',12,'body',.6)]
    inverse=drawing.root.matrix_world.inverted();contacts=[]
    for side,shoulder in [(-1,[264.,568.]),(1,[393.,567.])]:
        target=root.matrix_world@Vector((.37+side*.186,.47,.91))
        candidates=[( (rim.matrix_world@v.co-target).length_squared, i, rim.matrix_world@v.co) for i,v in enumerate(rim.data.vertices)]
        _,vertex,point=min(candidates,key=lambda row:row[0])
        canvas3=inverse@point;end=[270+canvas3.x/unit,480-canvas3.y/unit]
        elbow=[(shoulder[0]+end[0])*.5+side*18,(shoulder[1]+end[1])*.5+20]
        path=f'M {shoulder[0]-11} {shoulder[1]-7} Q {elbow[0]-12} {elbow[1]+10} {end[0]-9} {end[1]+5} L {end[0]+9} {end[1]-5} Q {elbow[0]+12} {elbow[1]-9} {shoulder[0]+12} {shoulder[1]+3} Z'
        rows.append(shape(f'Wide driver authored steering arm {side}',path,'skin',14,'steering_arm_'+str(side),.9))
        # A separate native hand sits at a witnessed real rim vertex. The
        # arm's planar continuation is disclosed and may be cabin-occluded.
        hand=native.Drawing(scene,f'V02 exterior actual rim hand {side}',depth,frame);hand.unit=unit
        toward_camera=(camera.matrix_world.translation-point).normalized()
        hand.root.matrix_world=Matrix.Translation(point+toward_camera*.0015)@rotation
        hrow=shape(f'Wide driver gripping fingers {side}','M 257 480 Q 258 466 267 465 L 278 468 Q 286 475 282 486 L 273 494 Q 261 494 257 486 Z','skin',34,'hand',.8)
        _rows(scene,hand,[hrow],{'body_pivot':[270,480]})
        parent_preserving_world(hand.root,root)
        contacts.append({'landmark':'steering_grip_'+str(side),'actual_object':rim.name,'actual_vertex':vertex,
                         'actual_surface_world_m':list(point),'native_hand_curves':len(hand.layers),
                         'wrist_is_layered_2d_continuation':True})
    _rows(scene,drawing,rows,{'head_pivot':[322,532],'body_pivot':[320,700]})
    parent_preserving_world(drawing.root,root)
    uv=world_to_camera_view(scene,camera,head_center)
    return {'role':'driver_anime','schema':'CAR_V02_EXTERIOR_STEERING_DRIVER_R01','frame':frame,
            'source_sha256':SOURCE_SHA256,'drawing_id':'V02_DRIVER_WIDE_STEERING_NATIVE_R01',
            'artwork_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
            'native_curve_objects':len(drawing.layers)+sum(x['native_hand_curves'] for x in contacts),
            'recognizable_head_master':'v02_driver_phone_cup_r01.py:F126 head/face only',
            'new_authored_action':'seated steering shirt, two forearms and actual rim-gripping hands',
            'head_center_world_m':list(head_center),'projected_head_center_uv':list(uv),
            'native_steering_surface_witnesses':contacts,'physical_driver_seat':seat.name,
            'native_glass_roof_body_occlusion_preserved':True,'full_hidden_anatomy_claimed':False,
            'native_visual_pass':False,'native_motion_pass':False,'whole_hand_collision_pass':False,'final_pass':False}


def build_exterior_actors(scene,context):
    import bpy
    if context['shot']['id'] not in ['V02_S02','V02_S03']:
        raise ValueError('Initial exterior actor family is restricted to observed S02/S03')
    if (scene.view_settings.view_transform,scene.view_settings.look)!=( 'Standard','None'):
        raise ValueError('Exterior authored actor palette requires Standard native view')
    bpy.context.view_layer.update();actors=[]
    if context['shot']['id']=='V02_S02':actors.append(build_roadside_caller(scene,context))
    actors.append(build_wide_driver(scene,context))
    receipt={'schema':'CAR_V02_COMPOSITE_ACTORS_R01','frame':context['frame'],
             'source_sha256':context['request']['source_sha256'],'required_roles':context['shot']['roles'],
             'constructed_roles':[row['role'] for row in actors],'actors':actors,
             'constructed_does_not_assert_visible_in_crop':True,'source_images_in_scene':False,
             'native_visual_pass':False,'native_motion_pass':False,'final_pass':False}
    scene['v02_native_actor_receipt_json']=json.dumps(receipt,sort_keys=True)
    return receipt
