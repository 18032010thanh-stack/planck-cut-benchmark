"""Source-heldS05R02 native driver, licensed props and actual surface witnesses."""
import hashlib
import json
from pathlib import Path


def build_driver_s05(scene,context):
    import bpy
    from mathutils import Matrix,Vector
    from car_references.video02.art.v02_driver_phone_cup_r02 import get_pose_spec
    from car_references.video02.art.v02_driver_gradient_r02 import apply as apply_gradient
    import native_curve_geometry_r01 as native
    spec=get_pose_spec(context['shot']['id'],context['frame'])
    if spec is None or not 102<=context['frame']<=125:raise ValueError('This native S05R02 helper accepts only newly authored102–125')
    bpy.context.view_layer.update()
    camera=scene.camera
    corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(v.x/-v.z for v in corners),max(v.x/-v.z for v in corners)
    ymin,ymax=min(v.y/-v.z for v in corners),max(v.y/-v.z for v in corners)
    def local(canvas,depth):
        return Vector(((xmin+(xmax-xmin)*canvas[0]/540)*depth,
                       (ymax-(ymax-ymin)*canvas[1]/960)*depth,-depth))
    origin=camera.matrix_world.translation
    # Source-observed adjustable steering-column placement; the entire native
    # wheel/spokes/hub move rigidly together, with no contour deformation.
    wheel_offset=camera.matrix_world.to_3x3()@Vector((.04,-.035,0))
    for wheel_obj in scene.objects:
        if wheel_obj.name.startswith('V02 steering'):
            wheel_obj.location+=wheel_offset
    bpy.context.view_layer.update()
    def ray_hits(canvas,meshes):
        direction=(camera.matrix_world.to_3x3()@local(canvas,1)).normalized()
        hits=[]
        for obj in meshes:
            if obj.hide_render:continue
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            inverse=evaluated.matrix_world.inverted()
            hit,p,n,face=evaluated.ray_cast(inverse@origin,(inverse.to_3x3()@direction).normalized())
            if hit:
                point=evaluated.matrix_world@p
                local_point=camera.matrix_world.inverted()@point
                check=Vector(((local_point.x/-local_point.z-xmin)/(xmax-xmin)*540,
                              (ymax-local_point.y/-local_point.z)/(ymax-ymin)*960))
                residual=(check-Vector(canvas)).length
                if residual>.05:raise ValueError('Native prop/cabin ray does not project back to its declared source point')
                hits.append({'object':obj.name,'polygon':int(face),'point_world_m':list(point),
                             'camera_depth_m':-(camera.matrix_world.inverted()@point).z,
                             'ray_distance_m':(point-origin).length,'canvas':list(canvas),'actual_reprojection_error_canvas_px':residual})
        return sorted(hits,key=lambda x:x['ray_distance_m'])
    bpy.context.view_layer.update()
    seat=bpy.data.objects.get('V02 driver Recaro seat')
    if seat is None:raise ValueError('Existing licensed driver bucket seat is missing')
    seat_meshes=[o for o in seat.children_recursive if o.type=='MESH']
    seat_hits=[]
    for marker in [(400,700),(380,800),(480,600)]:
        hits=ray_hits(marker,seat_meshes)
        if hits:seat_hits.append(hits[0])
    if not seat_hits:raise ValueError('Observed driver body region does not overlap the actual bucket seat')
    depth=min(h['camera_depth_m']for h in seat_hits)-.025
    poses=json.loads((Path(context['root'])/'car_references/video02/S05_PROP_POSES_R02.json').read_text())['profiles'][str(context['frame'])]
    if poses['frame']!=context['frame']:raise ValueError('Driver prop pose is bound to another source exposure')
    for name in ('phone','cup'):
        pose=poses[name]
        if max(abs(float(x)-float(y))for a,b in zip(pose['view_frame'],corners)for x,y in zip(a,b))>1e-6:
            raise ValueError('Prop fit camera frustum changed; fit cannot be silently reused')
        root=bpy.data.objects.get(pose['name'])
        if root is None:raise ValueError('Explicit licensed prop root is missing: '+pose['name'])
        root.matrix_world=(camera.matrix_world@Matrix(pose['camera_local_matrix'])
            @Matrix.Scale(pose['uniform_scale'],4)@Matrix.Translation(-Vector(pose['asset_center'])))
        root['source_rigid_registration_json']=json.dumps(pose,sort_keys=True)
    cup=bpy.data.objects['V02 driver licensed cup']
    body=next(o for o in cup.children_recursive if o.type=='MESH' and not o.hide_render)
    material=bpy.data.materials.new('V02 native cup cream to lavender');material.use_nodes=True
    nodes,links=material.node_tree.nodes,material.node_tree.links
    coord=nodes.new('ShaderNodeTexCoord');separate=nodes.new('ShaderNodeSeparateXYZ')
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.16,.065,.20,1)
    ramp.color_ramp.elements[1].color=(.68,.40,.29,1)
    links.new(coord.outputs['Generated'],separate.inputs[0]);links.new(separate.outputs['Z'],ramp.inputs[0])
    shader=nodes['Principled BSDF'];shader.inputs['Roughness'].default_value=.42
    links.new(ramp.outputs['Color'],shader.inputs['Base Color'])
    body.data.materials.clear();body.data.materials.append(material)
    ink=bpy.data.materials.new('V02 cup authored purple ink');ink.use_nodes=True
    ink.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.075,.012,.10,1)
    ink.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.6
    text=bpy.data.curves.new('V02 editable cup author text','FONT');text.body='@lugan3d'
    text.align_x='CENTER';text.size=.012;text.resolution_u=8;text.materials.append(ink)
    text.font=bpy.data.fonts.load(str(Path(context['root'])/'car_references/video02/fonts/Montserrat_700Bold.ttf'))
    label=bpy.data.objects.new(text.name,text);scene.collection.objects.link(label);label.parent=cup
    label.location=(0,-.042,.039);label.rotation_euler=(1.57079632679,0,0)
    label['authored_text_no_source_pixels']=True
    from driver_props_details_r02 import apply as prop_details
    details=prop_details(scene,bpy.data.objects['V02 driver licensed phone'],cup)
    bpy.context.view_layer.update()
    phone_meshes=[o for o in bpy.data.objects['V02 driver licensed phone'].children_recursive if o.type=='MESH']
    cup_meshes=[o for o in cup.children_recursive if o.type=='MESH']
    contact=[]
    for name,marker in spec['contact_landmarks_canvas'].items():
        meshes=phone_meshes if name.startswith('phone') else cup_meshes
        hits=ray_hits(marker,meshes)
        if not hits:raise ValueError('Actual driver prop misses its source-skin pressure witness: '+name)
        contact.append({'landmark':name,**hits[0]})
    native.PALETTE=dict(spec['palette'])
    drawing=native.Drawing(scene,'V02 independent anime driver',depth,context['frame'])
    drawing.unit=(ymax-ymin)*depth/960
    drawing.root.matrix_world=camera.matrix_world@Matrix.Translation(
        Vector(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth)))
    rows=spec['factory']()
    for row in rows:
        pivot=spec['head_pivot']if row['group']in('head','face')else spec['body_pivot']
        before=len(drawing.layers)
        drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],pivot,
                      outline=row['outline_width'],stroke=row['stroke'])
        for obj in drawing.layers[before:]:
            obj.location.z=row['layer']*.00001+(.000002 if obj['shape_role']=='ink stroke' else 0)
            obj['v02_actor_part']=row['group']
            if hasattr(obj,'visible_transmission'):obj.visible_transmission=True
    gradient=apply_gradient(scene,drawing,spec)
    from seat_body_support_r03 import apply as apply_seat_support
    seat_support=apply_seat_support(scene,drawing,seat,depth)
    # The source is a layered illustration. Its head is in front of the
    # interior headliner/pillar, while body support stays on the seat plane.
    # This is explicit 2.5D layering; no hidden 3D neck anatomy is asserted.
    cabin=[o for o in scene.objects if o.type=='MESH' and o.get('v02_asset_id')=='mark_ii_jzx100' and not o.hide_render]
    head_witnesses=[]
    for point in [(305,270),(260,320),(340,380),(260,450),(380,470),(340,520)]:
        found=ray_hits(point,cabin)
        if found and found[0]['camera_depth_m']<depth:head_witnesses.append(found[0])
    head_layer_depth=min([depth]+[h['camera_depth_m']-.006 for h in head_witnesses])
    if head_layer_depth<.07:raise ValueError('Camera intersects the observed head region; repair the cabin camera')
    for part in ('head','face'):
        group=drawing.groups[part];ratio=head_layer_depth/depth
        group.location.x*=ratio;group.location.y*=ratio;group.location.z=depth-head_layer_depth
        group.scale=(ratio,ratio,ratio)
    moved={}
    for name in ('phone_hand','cup_hand'):
        selected=[h for h in contact if spec['contact_groups'][h['landmark']]==name]
        target=min(h['camera_depth_m']for h in selected)-.0015
        group=drawing.groups[name];ratio=target/depth
        group.location.x*=ratio;group.location.y*=ratio;group.location.z=depth-target
        group.scale=(ratio,ratio,ratio)
        moved[name]={'native_depth_m':target,'source_projection_preserved':True,
                     'layered_depth_offset_m':depth-target}
    bpy.context.view_layer.update()
    receipt={'schema':'CAR_V02_S05_NATIVE_DRIVER_AND_LICENSED_PROPS_R02','frame':context['frame'],
        'source_sha256':spec['source_sha256'],'drawing_id':spec['drawing_id'],'source_exposure':spec['exposure'],
        'artwork_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
        'native_curve_objects':len(drawing.layers),'semantic_curves':len(rows),
        'native_body_depth_m':depth,'actual_seat_ray_supports':seat_hits,
        'physical_support_is_layered_drawing_inference':True,
        'native_surface_contacts':contact,'native_hand_groups':moved,
        'native_seat_support_receipt':seat_support,'native_gradient_receipt':gradient,'native_prop_registration':poses,'native_prop_details':details,
        'source_paths_or_visible_joint_projection_changed':False,
        'head_layer_depth_m':head_layer_depth,'actual_cabin_depth_witnesses':head_witnesses,
        'head_projection_preserved':True,'steering_rigid_camera_translation_m':[.04,-.035,0],
        'full3d_anatomy_claimed':False,'whole_hand_collision_pass':False,
        'native_visual_pass':False,'native_motion_pass':False,'final_pass':False,
        'source_images_in_scene':False}
    scene['v02_native_actor_receipt_json']=json.dumps(receipt,sort_keys=True)
    return receipt
