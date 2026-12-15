"""Native layered cabin actors, real licensed props, and measured surface witnesses.

This is a candidate builder. Construction, actual ray observations, visibility,
acting and film acceptance are separate facts. A surface-overlap witness never
claims a full hand collision solution or recovered unseen three-dimensional body.
"""
from pathlib import Path
import hashlib
import json
import math


def build_cabin_acting(scene, context):
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    from car_references.video02.art.v02_cabin_acting_r01 import get_actors, SOURCE_SHA256
    import native_curve_geometry_r01 as native

    roadside=None
    if context['layout'].get('native_cabin_roadside'):
        from native_cabin_roadside_r01 import build_cabin_roadside
        roadside=build_cabin_roadside(scene,context)
    frame=context['frame'];cfg=context['layout']['native_cabin_acting']
    actors=get_actors(context['shot']['id'],frame)
    camera=scene.camera
    if cfg.get('camera_roll_degrees'):
        camera.matrix_world=camera.matrix_world@Matrix.Rotation(math.radians(cfg['camera_roll_degrees']),4,'Z')
    bpy.context.view_layer.update()
    corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(v.x/-v.z for v in corners),max(v.x/-v.z for v in corners)
    ymin,ymax=min(v.y/-v.z for v in corners),max(v.y/-v.z for v in corners)
    origin=camera.matrix_world.translation.copy()
    ci=camera.matrix_world.inverted()

    def local(p,depth):
        return Vector(((xmin+(xmax-xmin)*p[0]/540)*depth,
                       (ymax-(ymax-ymin)*p[1]/960)*depth,-depth))

    def project(world):
        p=ci@world
        if p.z>=-.001: return None
        return [(p.x/-p.z-xmin)/(xmax-xmin)*540,(ymax-p.y/-p.z)/(ymax-ymin)*960]

    def meshes(root):
        return [o for o in ([root]+list(root.children_recursive)) if o.type=='MESH' and not o.hide_render]

    def ray(p, objects):
        direction=(camera.matrix_world.to_3x3()@local(p,1)).normalized()
        result=[];deps=bpy.context.evaluated_depsgraph_get()
        for obj in objects:
            if obj.hide_render:continue
            ev=obj.evaluated_get(deps);inverse=ev.matrix_world.inverted()
            ok,point,normal,face=ev.ray_cast(inverse@origin,(inverse.to_3x3()@direction).normalized())
            if ok:
                world=ev.matrix_world@point;depth=-(ci@world).z
                if depth<=.03:continue
                projected=project(world)
                result.append({'object':obj.name,'polygon':int(face),'canvas':list(map(float,p)),
                               'point_world_m':list(world),'camera_depth_m':depth,
                               'ray_distance_m':(world-origin).length,
                               'actual_reprojection_error_canvas_px':math.dist(projected,p)})
        return sorted(result,key=lambda x:x['ray_distance_m'])

    # Exact actual seat instances are retained. The importer suffixes duplicate
    # material names; change only the verified seat fabric slots after both imports.
    seat_updates=[]
    for name in ('V02 driver Recaro seat','V02 passenger Recaro seat'):
        root=bpy.data.objects.get(name)
        if root is None:raise ValueError('Required actual licensed seat missing: '+name)
        for obj in meshes(root):
            for slot in obj.material_slots:
                m=slot.material
                if not m or m.name.split('.')[0] not in ('fabric','fabric_side'):continue
                shader=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
                if shader and not shader.inputs['Base Color'].is_linked:
                    shader.inputs['Base Color'].default_value=cfg['seat_color_override']
                    shader.inputs['Roughness'].default_value=.45
                    seat_updates.append({'object':obj.name,'material':m.name})

    # A native rear bench provides an explicit construction support. Its hidden
    # dimensions are an inference, distinct from the unchanged licensed front seats.
    from canary_geometry import cube,material,cylinder,torus
    rear=bpy.data.objects.new('V02 authored rear bench',None);scene.collection.objects.link(rear)
    upholstery=material('V02 rear bench charcoal cloth',(.025,.026,.03),roughness=.85)
    for name,loc,dimensions in [('cushion',(0,-1.10,.43),(1.28,.55,.16)),('back',(0,-1.37,.73),(1.28,.15,.54))]:
        obj=cube('V02 rear bench '+name,loc,dimensions,upholstery,.055);obj.parent=rear
        obj['v02_native_cabin_inference']=True
    vehicle=bpy.data.objects.get('V02 native hero vehicle motion')
    if vehicle:
        rear.parent=vehicle
    bpy.context.view_layer.update()

    def fit_phone(root, spec):
        """Rigid calibrated planar pose from four target corners, with residuals."""
        width,height=.074,.15
        points=[(-width/2,height/2),(width/2,height/2),(width/2,-height/2),(-width/2,-height/2)]
        rows=[]
        for (x,z),(px,py) in zip(points,spec['quad']):
            u=xmin+(xmax-xmin)*px/540;v=-(ymax-(ymax-ymin)*py/960)
            rows += [[-x,-z,-1,0,0,0,u*x,u*z,u],[0,0,0,-x,-z,-1,v*x,v*z,v]]
        _,_,vh=np.linalg.svd(np.asarray(rows,dtype=float));h=vh[-1].reshape(3,3)
        if h[2,2]<0:h=-h
        scale=2/(np.linalg.norm(h[:,0])+np.linalg.norm(h[:,1]))
        x=h[:,0]*scale;z=h[:,1]*scale;t=h[:,2]*scale
        y=np.cross(z,x);r=np.column_stack((x,y,z));u,_,vh=np.linalg.svd(r);r=u@vh
        if np.linalg.det(r)<0:r[:,1]*=-1
        cv_to_blender=np.diag([1,-1,-1]);r=cv_to_blender@r;t=cv_to_blender@t
        if not spec.get('screen_visible',False):r=r@np.diag([-1,-1,1])
        m=Matrix.Identity(4)
        for i in range(3):
            for j in range(3):m[i][j]=float(r[i,j])
            m[i][3]=float(t[i])
        if -t[2]<.07:raise ValueError('Authored phone pose crosses camera')
        center=Vector((0,.0063954205,.075))
        root.matrix_world=camera.matrix_world@m@Matrix.Translation(-center)
        bpy.context.view_layer.update()
        order=points if spec.get('screen_visible') else list(reversed([points[1],points[0],points[3],points[2]]))
        projected=[project(root.matrix_world@Vector((x,.0063954205,z+.075))) for x,z in points]
        return {'object':root.name,'kind':'RIGID_LICENSED_PHONE_CALIBRATED_PLANAR_POSE',
                'target_quad_canvas':spec['quad'],'actual_projected_asset_quad_canvas':projected,
                'camera_local_matrix':[list(r) for r in m],
                'uniform_asset_scale':1.,'nonuniform_deformation':False,'screen_visible_intent':spec.get('screen_visible',False),
                'source_registration_pass':False}

    def fit_cup(root,spec):
        base=json.loads((Path(context['root'])/'car_references/video02/F126_PROP_POSES_R01.json').read_text())['cup']
        physical_scale=float(base['uniform_scale']);height=.1174*physical_scale
        depth=height*960/(ymax-ymin)/spec['height_px']
        rotation=Matrix.Rotation(math.radians(spec['roll_deg']),4,'Z')@Matrix.Rotation(math.radians(-90+spec['tilt_deg']),4,'X')
        m=Matrix.Translation(local(spec['center'],depth))@rotation
        root.matrix_world=camera.matrix_world@m@Matrix.Scale(physical_scale,4)@Matrix.Translation(-Vector(base['asset_center']))
        return {'object':root.name,'kind':'RIGID_LICENSED_CUP_EXPLICIT_SIZE_AND_TILT_INFERENCE',
                'target_canvas_center':spec['center'],'target_visible_height_px':spec['height_px'],
                'camera_depth_m':depth,'uniform_asset_scale':physical_scale,'nonuniform_deformation':False,
                'source_registration_pass':False}

    prop_records=[];prop_owners={}
    for actor in actors:
        for kind,spec in actor['props'].items():
            name='V02 driver licensed '+kind
            if name in prop_owners:raise ValueError('A cabin prop has conflicting actor poses')
            prop_owners[name]=actor['role'];root=bpy.data.objects.get(name)
            if root is None:raise ValueError('Licensed prop instance missing: '+name)
            prop_records.append(fit_phone(root,spec) if kind=='phone' else fit_cup(root,spec))
            # Keep the original imported prop and add small native source details.
            if kind=='phone':
                black=material('V02 cabin phone graphite',(.015,.017,.02),metallic=.5,roughness=.3)
                cream=material('V02 cabin phone game cream',(.86,.82,.66),roughness=.4)
                for obj in meshes(root):
                    if obj.name.split('.')[0]=='body':obj.data.materials.clear();obj.data.materials.append(black)
                screen=cube('V02 cabin native game screen',(0,-.0008,.075),(.063,.001,.134),cream,.004);screen.parent=root
                for i,(x,z,color) in enumerate([(-.012,.087,(.85,.03,.02)),(.012,.087,(.1,.7,.03)),(0,.064,(.02,.28,.85))]):
                    obj=torus('V02 cabin native game ring '+str(i),(x,-.002,.0+z),.009,.002,material('V02 cabin ring '+str(i),color),axis=(0,1,0));obj.parent=root
                for i,(x,z) in enumerate([(.026,.133),(.026,.111),(.006,.122)]):
                    obj=cylinder('V02 cabin phone lens '+str(i),(x,.0125,z),.008,.003,black,(0,1,0),40);obj.parent=root
            else:
                for obj in meshes(root):
                    for mat in obj.data.materials:
                        shader=mat.node_tree.nodes.get('Principled BSDF') if mat and mat.use_nodes else None
                        if shader and mat.name.startswith('Material.003') and not shader.inputs['Base Color'].is_linked:
                            shader.inputs['Base Color'].default_value=(.5,.23,.45,1)
    bpy.context.view_layer.update()

    def move_group(drawing,name,target):
        group=drawing.groups.get(name)
        if group is None:return
        ratio=target/drawing.depth
        group.location.x*=ratio;group.location.y*=ratio;group.location.z=drawing.depth-target
        group.scale=(ratio,ratio,ratio)

    def fill_bvh(objects):
        deps=bpy.context.evaluated_depsgraph_get();verts=[];faces=[]
        for obj in objects:
            if obj.get('shape_role')!='flat authored fill':continue
            ev=obj.evaluated_get(deps);mesh=ev.to_mesh()
            if mesh:
                offset=len(verts);verts += [ev.matrix_world@v.co for v in mesh.vertices]
                faces += [tuple(offset+i for i in p.vertices) for p in mesh.polygons]
            ev.to_mesh_clear()
        return BVHTree.FromPolygons(verts,faces,all_triangles=False) if faces else None

    records=[];actor_roots=[]
    for actor in actors:
        seat=bpy.data.objects.get(actor['seat_object'])
        if seat is None:raise ValueError('Explicit cabin support object missing')
        seat_meshes=meshes(seat)
        supports=[]
        for probe in actor['support_probes']:
            found=ray(probe,seat_meshes)
            if found:supports.append(found[0])
        # Body depth is a declared reconstruction plane from actual support or
        # the support object's actual mesh centre, never an image-plane proxy car.
        points=[o.matrix_world@Vector(c) for o in seat_meshes for c in o.bound_box]
        positive=[-(ci@p).z for p in points if -(ci@p).z>.07]
        if not positive:raise ValueError('Actual support lies entirely behind the camera')
        depth=min(h['camera_depth_m'] for h in supports)-.02 if supports else sum(positive)/len(positive)-.02
        depth=max(.08,depth)
        native.PALETTE=dict(actor['palette'])
        drawing=native.Drawing(scene,'V02 cabin '+actor['role'],depth,frame)
        actor_roots.append(drawing.root)
        drawing.unit=(ymax-ymin)*depth/960
        drawing.root.matrix_world=camera.matrix_world@Matrix.Translation(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth))
        drawing.root['probe_only']=False;drawing.root['native_visual_acceptance']=False
        rows=actor['rows']
        for row in rows:
            start=len(drawing.layers)
            drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],(270,620),outline=row['outline_width'],stroke=row['stroke'])
            for obj in drawing.layers[start:]:
                obj.location.z=row['layer']*.00001+(.000002 if obj.get('shape_role')=='ink stroke' else 0)
                obj['v02_actor_part']=row['group'];obj['v02_actor_role']=actor['role']
                if hasattr(obj,'visible_transmission'):obj.visible_transmission=True
        bpy.context.view_layer.update()
        gradient=None
        if actor['role']=='driver_anime':
            from native_cabin_gradient_r01 import apply as apply_cabin_gradient
            gradient=apply_cabin_gradient(scene,drawing,actor)
        contacts=[];unresolved=[]
        for group,contact in actor['contacts'].items():
            target_root=bpy.data.objects.get(contact['object'])
            if target_root is None:raise ValueError('Named hand contact target missing')
            actual_hand=[o for o in drawing.layers if o.get('v02_actor_part')==group]
            bvh=fill_bvh(actual_hand)
            sample=list(contact['search_canvas'])
            projected=[project(o.matrix_world@Vector(c)) for o in actual_hand for c in o.bound_box]
            projected=[p for p in projected if p]
            if projected:
                x0,x1=min(p[0] for p in projected),max(p[0] for p in projected)
                y0,y1=min(p[1] for p in projected),max(p[1] for p in projected)
                sample += [[x0+(x1-x0)*i/8,y0+(y1-y0)*j/8] for i in range(1,8) for j in range(1,8)]
            candidate=None
            for probe in sample:
                direction=(camera.matrix_world.to_3x3()@local(probe,1)).normalized()
                hand_hit=bvh.ray_cast(origin,direction) if bvh else (None,None,None,None)
                if hand_hit[0] is None:continue
                prop_hits=ray(probe,meshes(target_root))
                if not prop_hits:continue
                candidate=prop_hits[0];candidate['actual_authored_hand_polygon']=int(hand_hit[2]);break
            if candidate is None:
                corners_canvas=[project(o.matrix_world@Vector(c)) for o in meshes(target_root) for c in o.bound_box]
                corners_canvas=[p for p in corners_canvas if p]
                unresolved.append({'group':group,'target':contact['object'],
                    'authored_hand_canvas_bounds':[x0,y0,x1,y1] if projected else None,
                    'actual_target_canvas_bounds':[min(p[0] for p in corners_canvas),min(p[1] for p in corners_canvas),max(p[0] for p in corners_canvas),max(p[1] for p in corners_canvas)] if corners_canvas else None,
                    'reason':'No actual hand-fill/native-target ray overlap found; image registration review required'})
                continue
            target_depth=candidate['camera_depth_m']-.0015
            if target_depth<=.04:raise ValueError('Contact target crosses camera')
            move_group(drawing,group,target_depth)
            bpy.context.view_layer.update()
            actual_bvh=fill_bvh(actual_hand);direction=(camera.matrix_world.to_3x3()@local(candidate['canvas'],1)).normalized()
            actual=actual_bvh.ray_cast(origin,direction)
            if actual[0] is None:raise ValueError('Projective contact adjustment changed its exact canvas witness')
            contacts.append({'group':group,'target':contact['object'],'actual_target_surface':candidate,
                             'actual_hand_surface_world_m':list(actual[0]),
                             'actual_witness_gap_m':(Vector(candidate['point_world_m'])-actual[0]).length,
                             'witness_canvas_inside_frame':0<=candidate['canvas'][0]<540 and 0<=candidate['canvas'][1]<960,
                             'contact_kind':'ACTUAL_NATIVE_RAY_OVERLAP_WITH_LAYERED_HAND_DEPTH',
                             'whole_hand_collision_pass':False})
        # Inside-cabin heads may sit in front of a close headliner as a declared
        # layered illustration, as in S05. Exterior occupants remain behind glass.
        head_witness=[]
        if cfg['camera_family']=='inside_cabin':
            heads=[o for o in drawing.layers if o.get('v02_actor_part') in ('head','face')]
            cabin=[o for o in scene.objects if o.type=='MESH' and o.get('v02_asset_id')=='mark_ii_jzx100' and not o.hide_render]
            for obj in heads[::max(1,len(heads)//8)]:
                pc=project(obj.matrix_world@Vector(obj.bound_box[0]))
                if pc:
                    result=ray(pc,cabin)
                    if result:head_witness.append(result[0])
            target=min([depth-.008]+[r['camera_depth_m']-.006 for r in head_witness])
            if target>.07:
                move_group(drawing,'head',target);move_group(drawing,'face',target)
        records.append({'role':actor['role'],'frame':frame,'source_sha256':SOURCE_SHA256,
                        'drawing_id':actor['drawing_id'],'source_exposure':actor['exposure'],
                        'artwork_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
                        'native_curve_objects':len(drawing.layers),'semantic_curves':len(rows),'native_hair_gradient':gradient,
                        'visible_extent':actor['visible_extent'],'support_mode':actor['support_mode'],
                        'support_object':seat.name,'native_body_depth_m':depth,'actual_seat_support_rays':supports,
                        'seat_contact_demonstrated':bool(supports),'actual_cabin_occlusion_rays':head_witness,
                        'actual_native_contact_witnesses':contacts,'unresolved_contact_candidates':unresolved,
                        'physical_support_is_layered_inference':True,'full_hidden_anatomy_claimed':False,
                        'source_images_in_scene':False,'native_visual_pass':False,'native_contact_pass':False,
                        'native_motion_pass':False,'final_pass':False})
    from native_cabin_text_r01 import build_cabin_text
    text_record=build_cabin_text(scene,context,actors[0]['exposure'])
    if vehicle:
        for obj in actor_roots+[bpy.data.objects[n] for n in prop_owners]:
            matrix=obj.matrix_world.copy();obj.parent=vehicle;obj.matrix_world=matrix
    transition=None
    if actors[0]['exposure'].get('transition')=='outgoing_whip':
        from mathutils import Quaternion
        # Typography follows the camera, while car and occupants keep their real
        # vehicle transforms. Camera shutter blur is native Cycles motion blur.
        for obj in scene.objects:
            if obj.get('v02_native_typography'):
                matrix=obj.matrix_world.copy();obj.parent=camera;obj.matrix_world=matrix
        camera.rotation_mode='QUATERNION';base=camera.rotation_quaternion.copy()
        def angle(at):return 0. if at<=585 else {586:4.,587:23.,588:52.}.get(at,81.)
        for at in (frame-1,frame,frame+1):
            camera.rotation_quaternion=base@Quaternion((0,1,0),math.radians(angle(at)))
            camera.keyframe_insert(data_path='rotation_quaternion',frame=at)
        if camera.animation_data and camera.animation_data.action:
            for fc in camera.animation_data.action.fcurves:
                for key in fc.keyframe_points:key.interpolation='LINEAR'
        if hasattr(scene.render,'use_motion_blur'):scene.render.use_motion_blur=True
        if hasattr(scene.render,'motion_blur_shutter'):scene.render.motion_blur_shutter=.8
        scene.frame_set(frame);bpy.context.view_layer.update()
        transition={'kind':'NATIVE_CAMERA_HORIZONTAL_WHIP','source_frames':[586,588],
                    'actual_camera_yaw_degrees':angle(frame),'camera_keys':[frame-1,frame,frame+1],
                    'native_shutter':.8,'header_parented_to_camera':True,
                    'contact_witnesses_measured_in_base_vehicle_view_before_camera_whip':True,
                    'native_visual_or_motion_pass':False}
    required=context['shot']['roles']
    result={'schema':'CAR_V02_COMPOSITE_ACTORS_R01','frame':frame,'source_sha256':SOURCE_SHA256,
            'authorship_revision':'V02_CABIN_ACTING_R01','required_roles':required,
            'constructed_roles':[r['role'] for r in records],'actors':records,
            'native_prop_registrations':prop_records,'actual_recaro_material_updates':seat_updates,
            'native_cabin_text':text_record,'native_transition':transition,'native_roadside':roadside,'source_images_in_scene':False,
            'native_visual_pass':False,'native_contact_pass':False,'native_motion_pass':False,'final_pass':False}
    scene['v02_native_actor_receipt_json']=json.dumps(result,sort_keys=True)
    return result
