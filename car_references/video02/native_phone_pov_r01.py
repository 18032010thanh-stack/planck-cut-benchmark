"""Native licensed-phone POV and reusable authored hand families.

The phone is rigid. Contact witnesses are measured against the imported mesh;
they are not image acceptance or a reconstructed hidden anatomical hand.
"""
import json
import math

def build_phone_pov(scene,context):
    import bpy
    import numpy as np
    from mathutils import Matrix,Vector
    from car_references.video02.art.v02_phone_pov_r01 import exposure_at,hand_rows,body_rows,PALETTE,SOURCE_SHA256,uv_point
    import native_curve_geometry_r01 as native
    from native_phone_game_r01 import build_phone_game
    e=exposure_at(context['shot']['id'],context['frame'])
    camera=scene.camera;phone=bpy.data.objects.get('V02 driver licensed phone')
    if phone is None:raise ValueError('POV requires the exact licensed native smartphone')
    bpy.context.view_layer.update()
    native_before={o.name:o.matrix_world.copy() for o in scene.objects if o!=phone and o not in phone.children_recursive}
    camera_before=camera.matrix_world.copy();origin=camera.matrix_world.translation.copy();ci=camera.matrix_world.inverted()
    corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(v.x/-v.z for v in corners),max(v.x/-v.z for v in corners)
    ymin,ymax=min(v.y/-v.z for v in corners),max(v.y/-v.z for v in corners)
    def local(p,depth):return Vector(((xmin+(xmax-xmin)*p[0]/540)*depth,(ymax-(ymax-ymin)*p[1]/960)*depth,-depth))
    def project(p):
        v=ci@p
        if v.z>=-.01:raise ValueError('Phone POV content crosses the camera')
        return [(v.x/-v.z-xmin)/(xmax-xmin)*540,(ymax-v.y/-v.z)/(ymax-ymin)*960]
    meshes=[o for o in phone.children_recursive if o.type=='MESH' and not o.hide_render]
    if not meshes or any(o.get('v02_asset_id')!='smartphone' for o in meshes):raise ValueError('Phone asset identity is not pinned smartphone')
    original=phone.matrix_world.copy()
    points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector([min(p[k] for p in points) for k in range(3)]);hi=Vector([max(p[k] for p in points) for k in range(3)])
    center=(lo+hi)/2;width=hi.x-lo.x;height=hi.z-lo.z
    if not .065<width<.085 or not .13<height<.17:raise ValueError('Native phone dimensions differ from actual licensed canonical asset')
    plane=[(-width/2,height/2),(width/2,height/2),(width/2,-height/2),(-width/2,-height/2)]
    rows=[]
    for (x,z),(px,py) in zip(plane,e['phone_quad']):
        u=xmin+(xmax-xmin)*px/540;v=-(ymax-(ymax-ymin)*py/960)
        rows += [[-x,-z,-1,0,0,0,u*x,u*z,u],[0,0,0,-x,-z,-1,v*x,v*z,v]]
    _,_,vh=np.linalg.svd(np.asarray(rows,dtype=float));h=vh[-1].reshape(3,3)
    if h[2,2]<0:h=-h
    scale=2/(np.linalg.norm(h[:,0])+np.linalg.norm(h[:,1]));x=h[:,0]*scale;z=h[:,1]*scale;t=h[:,2]*scale
    y=np.cross(z,x);r=np.column_stack((x,y,z));u,_,vh=np.linalg.svd(r);r=u@vh
    if np.linalg.det(r)<0:r[:,1]*=-1
    cv=np.diag([1,-1,-1]);r=cv@r;t=cv@t
    m=Matrix.Identity(4)
    for i in range(3):
        for j in range(3):m[i][j]=float(r[i,j])
        m[i][3]=float(t[i])
    if -t[2]<.07:raise ValueError('Rigid POV phone is behind the near plane')
    canonical_pose=camera.matrix_world@m@Matrix.Translation(-center)
    phone.matrix_world=canonical_pose@original
    bpy.context.view_layer.update()
    # A canonical UI child follows the preserved imported normalization. The
    # licensed hierarchy and geometry stay intact; all screen details are native.
    ui=bpy.data.objects.new('V02 native phone UI coordinates',None);scene.collection.objects.link(ui)
    ui.parent=phone;ui.matrix_parent_inverse=Matrix.Identity(4);ui.matrix_basis=original.inverted()
    ui['licensed_phone_asset_sha256']=meshes[0]['v02_asset_sha256']
    # The phone was imported at the origin, with canonical ground Z0. The exact
    # asset front is measured here rather than assuming its unnormalised Y offset.
    ui['screen_front_y_m']=float(lo.y-.00040)
    game=build_phone_game(scene,context,ui,e)
    from canary_geometry import material
    graphite=material('V02 POV actual phone graphite',(.012,.014,.018),metallic=.3,roughness=.3)
    for obj in meshes:
        if obj.name.split('.')[0]=='body':obj.data.materials.clear();obj.data.materials.append(graphite)
    projected=[project(canonical_pose@Vector((center.x+x,lo.y,center.z+z))) for x,z in plane]
    errors=[math.dist(a,b) for a,b in zip(projected,e['phone_quad'])]
    native.PALETTE=dict(PALETTE)
    depth=-t[2]
    drawings=[]
    def drawing_rows(name,rows,depth):
        drawing=native.Drawing(scene,name,depth,e['frame']);drawings.append(drawing)
        drawing.root['probe_only']=False;drawing.root['v02_actor_role']='driver_anime'
        drawing.unit=(ymax-ymin)*depth/960
        drawing.root.matrix_world=camera.matrix_world@Matrix.Translation(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth))
        for row in rows:
            start=len(drawing.layers)
            drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],(270,620),outline=row['outline_width'],stroke=row['stroke'])
            for obj in drawing.layers[start:]:
                obj.location.z=row['layer']*.00001+(.000002 if obj.get('shape_role')=='ink stroke' else 0)
                obj['v02_actor_role']='driver_anime';obj['v02_actor_part']=row['group']
                if hasattr(obj,'visible_transmission'):obj.visible_transmission=True
        return drawing
    body=drawing_rows('V02 POV driver observed legs and lap',body_rows(e),context['layout']['native_phone_pov'].get('body_depth_m',.38))
    hands=drawing_rows('V02 POV driver observed hand family',hand_rows(e,projected),depth)
    bpy.context.view_layer.update()
    # Reproject each native Bézier control into its explicitly declared contact
    # plane. This retains the drawing's camera projection while giving the
    # touching fingers a real phone-relative plane and the supporting palm a
    # separate rear plane. The UI and hand have a measured physical separation.
    plane_records=[]
    def bind(group_name,y_value):
        group=hands.groups.get(group_name)
        if group is None:return
        plane_world=canonical_pose@Vector((center.x,y_value,center.z))
        ax=(canonical_pose.to_3x3()@Vector((1,0,0))).normalized()
        ay=(canonical_pose.to_3x3()@Vector((0,0,1))).normalized();normal=ax.cross(ay).normalized()
        matrix=Matrix.Identity(4)
        for i in range(3):matrix[i][0]=ax[i];matrix[i][1]=ay[i];matrix[i][2]=normal[i];matrix[i][3]=plane_world[i]
        inverse=matrix.inverted();saved=[]
        for obj in hands.layers:
            if obj.parent!=group:continue
            values=[]
            for spline in obj.data.splines:
                for p in spline.bezier_points:values.append(tuple(obj.matrix_world@q for q in (p.co,p.handle_left,p.handle_right)))
            saved.append((obj,values))
        group.matrix_world=matrix
        for obj,values in saved:
            obj.matrix_basis=Matrix.Identity(4);at=0
            for spline in obj.data.splines:
                for p in spline.bezier_points:
                    converted=[]
                    for q in values[at]:
                        direction=q-origin;denom=normal.dot(direction)
                        if abs(denom)<1e-8:raise ValueError('Hand projection tangent to phone contact plane')
                        point=origin+direction*(normal.dot(plane_world-origin)/denom)
                        converted.append(inverse@point)
                    p.co=converted[0];p.handle_left=converted[1];p.handle_right=converted[2];at+=1
            # Flatten ink thickness so its native outline does not inflate the
            # contact plane through the screen surface.
            if obj.get('shape_role')=='ink stroke':obj.scale.z=.003
            obj.location.z=obj.get('drawing_layer',0)*.000006
        plane_records.append({'group':group_name,'canonical_phone_y_m':y_value,'plane_origin_world_m':list(plane_world),'plane_normal_world':list(normal)})
    bind('support_back',hi.y+.0015);bind('right_back',hi.y+.0015)
    bind('touch_front',lo.y-.0015);bind('right_front',lo.y-.0015)
    bpy.context.view_layer.update()
    # Record honest actual licensed surface ray witnesses at visible touch
    # candidates. This does not substitute for visual/anatomical contact QA.
    witnesses=[];deps=bpy.context.evaluated_depsgraph_get()
    candidates=[e['tap_uv'],[.04,.83],[.98,.63],[.98,.72]]
    for uv in candidates:
        pixel=uv_point(projected,*uv);direction=(camera.matrix_world.to_3x3()@local(pixel,1)).normalized()
        hits=[]
        for obj in meshes:
            ev=obj.evaluated_get(deps);inverse=ev.matrix_world.inverted()
            ok,p,n,face=ev.ray_cast(inverse@origin,(inverse.to_3x3()@direction).normalized())
            if ok:
                world=ev.matrix_world@p
                hits.append({'object':obj.name,'polygon':int(face),'phone_uv':uv,'canvas':pixel,'point_world_m':list(world),'distance_m':(world-origin).length})
        if hits:witnesses.append(min(hits,key=lambda h:h['distance_m']))
    if not witnesses:raise ValueError('Phone POV has no actual licensed-mesh touch witness')
    text_receipt=None
    if e['dialogue_en'] or e['game_logo']:
        from native_cabin_text_r01 import build_cabin_text
        before=set(scene.objects);text_receipt=build_cabin_text(scene,context,e)
        if e['game_logo'] and e.get('logo_entrance_scale',1)!=1:
            # The one observed squash entrance is native object motion, not a
            # blurred logo bitmap. Scale around the source logo centre only.
            pivot=camera.matrix_world@local((420,350),.055);sc=e['logo_entrance_scale']
            transform=Matrix.Translation(pivot)@Matrix.Scale(sc,4)@Matrix.Translation(-pivot)
            for obj in set(scene.objects)-before:
                if obj.parent is None and ('game' in obj.name.lower() or 'independent' in obj.name.lower()):obj.matrix_world=transform@obj.matrix_world
    # Attach newly created content to the actual vehicle's shutter carrier only
    # after all source-view construction, preserving the centre-time projection.
    carrier=bpy.data.objects.get('V02 native hero vehicle motion')
    if carrier:
        for obj in [phone,*[d.root for d in drawings]]:
            world=obj.matrix_world.copy();obj.parent=carrier;obj.matrix_world=world
    bpy.context.view_layer.update()
    changed=[name for name,matrix in native_before.items() if scene.objects[name].matrix_world!=matrix]
    if changed or camera.matrix_world!=camera_before:raise RuntimeError('Phone POV moved the existing native vehicle/camera: '+repr(changed[:8]))
    actor={'schema':'CAR_V02_COMPOSITE_ACTORS_R01','frame':e['frame'],'shot':e['shot'],
           'actors':[{'role':'driver_anime','source_sha256':SOURCE_SHA256,'drawing_id':e['family'],
                      'native_curve_objects':sum(len(d.layers) for d in drawings),'view':'OBSERVED_PHONE_POV_HANDS_LEGS_ONLY'}],
           'constructed_roles':['driver_anime'],'native_visual_pass':False,'native_motion_pass':False,
           'source_images_in_scene':False,'whole_shot_acceptance':False}
    action={'schema':'V02_NATIVE_PHONE_POV_R01','frame':e['frame'],'shot':e['shot'],'exposure':e,
            'rigid_phone_pose':{'actual_asset_width_m':width,'actual_asset_height_m':height,
                'actual_projected_quad_canvas':projected,'target_quad_canvas':e['phone_quad'],
                'corner_errors_canvas_px':errors,'nonuniform_asset_deformation':False,'source_registration_pass':False},
            'native_hand_planes':plane_records,'actual_phone_surface_witnesses':witnesses,
            'whole_hand_contact_pass':False,'game':game,'bilingual_and_logo':text_receipt,
            'environment_camera_and_native_vehicle_transforms_unchanged':True,
            'native_visual_pass':False,'native_motion_pass':False,'final_video_pass':False}
    scene['v02_native_actor_receipt_json']=json.dumps(actor,sort_keys=True)
    scene['v02_native_action_receipt_json']=json.dumps(action,sort_keys=True)
    return action

def finalize_phone_pov_overlays(scene,context):
    """Source F589 transition uses a real shutter camera whip with sharp title."""
    import bpy
    from mathutils import Matrix
    if context['frame']!=589:return None
    camera=scene.camera;before=camera.matrix_world.copy();original=camera.rotation_euler.copy()
    overlays=[o for o in scene.objects if o.get('v02_native_typography') and o.parent is None]
    for obj in overlays:
        world=obj.matrix_world.copy();obj.parent=camera;obj.matrix_world=world
    for at,angle in [(588.5,-7.),(589.,0.),(589.5,7.)]:
        camera.rotation_euler=original.copy();camera.rotation_euler.rotate_axis('Y',math.radians(angle))
        camera.keyframe_insert(data_path='rotation_euler',frame=at)
    if camera.animation_data and camera.animation_data.action:
        for fcurve in camera.animation_data.action.fcurves:
            for key in fcurve.keyframe_points:key.interpolation='LINEAR'
    scene.frame_set(589);bpy.context.view_layer.update();scene.render.use_motion_blur=True;scene.render.motion_blur_shutter=.8
    if max(abs(camera.matrix_world[i][j]-before[i][j]) for i in range(4) for j in range(4))>1e-6:
        raise RuntimeError('F589 shutter whip changed the centre-time source camera')
    result={'frame':589,'kind':'NATIVE_SHUTTER_CAMERA_WHIP','title_parented_to_actual_camera':True,
            'centre_time_camera_unchanged':True,'source_transition_acceptance':False}
    scene['v02_phone_whip_transition_json']=json.dumps(result,sort_keys=True);return result
