"""First independent native V02 caller integration, explicitly unaccepted.

The source is manually authored editable paths. A real licensed phone asset
is registered under the observed hand, never painted into a character plane.
Cloud and GitHub execution are both allowed by the current project brief.
"""
import hashlib
import json
import math
from pathlib import Path


def build_opening_caller(scene, context):
    import bpy
    from mathutils import Vector, Matrix
    from bpy_extras.object_utils import world_to_camera_view
    from car_references.video02.art.v02_passenger_opening_r02 import get_pose_spec
    import native_curve_geometry_r01 as native
    frame = context['frame']
    spec = get_pose_spec(context['shot']['id'], frame)
    if spec is None:
        raise ValueError('This native caller revision has only its actually authored S01 interval')
    if (scene.view_settings.view_transform, scene.view_settings.look,
            scene.view_settings.exposure, scene.view_settings.gamma) != ('Standard', 'None', 0., 1.):
        raise ValueError('V02 native art palette requires its explicit Standard canary view')
    bpy.context.view_layer.update()
    camera = scene.camera
    corners = camera.data.view_frame(scene=scene)
    xmin,xmax=min(p.x/-p.z for p in corners),max(p.x/-p.z for p in corners)
    ymin,ymax=min(p.y/-p.z for p in corners),max(p.y/-p.z for p in corners)
    def local(canvas, depth):
        return Vector(((xmin+(xmax-xmin)*canvas[0]/540)*depth,
                       (ymin+(ymax-ymin)*(1-canvas[1]/960))*depth,-depth))
    # The feet are below the crop. This is only a support-depth inference;
    # no visible shoe pose or recovered hidden anatomy is manufactured.
    direction = camera.matrix_world.to_3x3() @ local((350,1140),1.)
    origin = camera.matrix_world.translation
    if direction.z >= -.01:
        raise ValueError('Offscreen support ray does not meet the native ground')
    support = origin + direction*((.02-origin.z)/direction.z)
    depth = -(camera.matrix_world.inverted()@support).z
    if not .8 < depth < 6:
        raise ValueError('Inferred caller support depth is outside this observed composition')
    native.PALETTE = dict(spec['palette'])
    drawing = native.Drawing(scene,'V02 opening caller',depth,frame)
    drawing.unit=(ymax-ymin)*depth/960
    drawing.root.matrix_world=camera.matrix_world@Matrix.Translation(
        Vector(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth)))
    drawing.root['source_video_sha256']=spec['source_sha256']
    drawing.root['independent_v02_authored_drawing']=True
    drawing.root['native_visual_pass']=False
    rows=spec['factory']()
    for row in rows:
        pivot=spec['head_pivot'] if row['group'] in ('head','face') else spec['body_pivot']
        before=len(drawing.layers)
        drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],pivot,
                      outline=row['outline_width'],stroke=row['stroke'])
        for obj in drawing.layers[before:]:
            ink=obj['shape_role']=='ink stroke'
            obj.location.z=row['layer']*.00001+(.000002 if ink else 0)
            obj['v02_actor_part']=row['group']
            obj['v02_native_actor_candidate']=True
            if hasattr(obj,'visible_transmission'):obj.visible_transmission=True
    phone=bpy.data.objects.get('V02 opening licensed phone')
    if phone is None:
        raise ValueError('The actual licensed opening phone asset is missing')
    meshes=[obj for obj in phone.children_recursive if obj.type=='MESH']
    if len(meshes)!=2 or any(o.get('v02_asset_id')!='smartphone' for o in meshes):
        raise ValueError('Phone does not contain the two pinned licensed meshes')
    # Its hidden width extends under the wrapping palm. The observed narrow
    # side beside the ear is not mistaken for the full hidden phone width.
    phone_depth=depth-.012
    registration=spec['phone_prop_registration']
    similarity=registration.get('source_similarity_from_F0',{})
    phone_center=registration.get('native_center_canvas_from_F0_426_464_5',(426.,464.5))
    scale=55.*(ymax-ymin)*phone_depth/960/.15*similarity.get('native_uniform_scale_multiplier',1.)
    roll=6.5+similarity.get('native_camera_Z_rotation_delta_degrees',0.)
    phone.matrix_world=(camera.matrix_world@Matrix.Translation(local(phone_center,phone_depth))
        @Matrix.Rotation(math.radians(roll),4,'Z')@Matrix.Rotation(math.radians(53),4,'Y')
        @Matrix.Rotation(math.radians(-90),4,'X')@Matrix.Scale(scale,4)
        @Matrix.Translation(Vector((0,-.00125,-.075))))
    bpy.context.view_layer.update()
    phone_hits=[]
    for label in ('phone_index_edge','phone_middle_edge'):
        canvas=spec['contact_landmarks_canvas'][label]
        ray=(camera.matrix_world.to_3x3()@local(canvas,1.)).normalized()
        hits=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            inv=evaluated.matrix_world.inverted()
            hit,p,n,face=evaluated.ray_cast(inv@origin,(inv.to_3x3()@ray).normalized())
            if hit:
                point=evaluated.matrix_world@p
                hits.append(((point-origin).length,point,obj.name,int(face)))
        if not hits:
            raise ValueError('Observed finger marker does not meet the actual phone case: '+label)
        distance,point,name,face=min(hits,key=lambda h:h[0])
        phone_hits.append({'landmark':label,'canvas':canvas,'object':name,'polygon':face,
                           'surface_world_m':list(point),'camera_depth_m':-(camera.matrix_world.inverted()@point).z})
    # Preserve the exact authored projection while placing the palm 1.5mm
    # before its real case surface. Layered 2D depth is reported separately
    # from continuous volumetric wrist anatomy, which this art does not claim.
    hand_depth=min(row['camera_depth_m'] for row in phone_hits)-.0015
    group=drawing.groups['phone_hand']
    pivot=Vector(group['drawing_pivot'])
    ratio=hand_depth/depth
    group.location.x*=ratio;group.location.y*=ratio;group.location.z=depth-hand_depth
    group.scale=(ratio,ratio,ratio)
    bpy.context.view_layer.update()
    projected=[]
    for item in phone_hits:
        p=Vector(item['surface_world_m']);uv=world_to_camera_view(scene,camera,p)
        projected.append({'landmark':item['landmark'],'native_projected_canvas':[uv.x*540,(1-uv.y)*960]})
    receipt={'schema':'CAR_V02_OPENING_NATIVE_ACTOR_CANARY_R01','frame':frame,
             'source_sha256':spec['source_sha256'],'drawing_id':spec['drawing_id'],
             'artwork_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
             'semantic_curves':len(rows),'native_curve_objects':len(drawing.layers),
             'native_body_depth_m':depth,'offscreen_support_world_m':list(support),
             'support_inferred_not_visible_foot_qa':True,
             'native_phone_surface_hits':phone_hits,'native_contact_projections':projected,
             'phone_hand_depth_m':hand_depth,'layered_wrist_depth_gap_m':depth-hand_depth,
             'source_phone_similarity':similarity,'phone_center_canvas':phone_center,
             'source_exposure_hold':spec.get('source_exposure_hold'),
             'source_paths_or_visible_joint_projection_changed':False,
             'full3d_anatomy_claimed':False,'whole_hand_collision_pass':False,
             'native_visual_pass':False,'native_motion_pass':False,'final_pass':False,
             'color_view':'STANDARD_NATIVE_CANARY_APPEARANCE_REVIEW_PENDING',
             'scene_source_images_or_traces':False}
    scene['v02_native_actor_receipt_json']=json.dumps(receipt,sort_keys=True)
    return receipt
