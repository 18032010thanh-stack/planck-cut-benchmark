"""S08 bounded source head registration after the real steering contact.

The fixed source contours and expression remain authored curves. A 5%
uniform head registration and a small continuous vertical correction keep
the essential expression in the native aperture. Only roof-hidden upper
hair is cropped. The camera, car, hand, cuff and body are never moved here.
Incoming transition occlusion is recorded for composite review, not called
a full-face PASS. This helper never grants image or motion acceptance.
"""
from __future__ import annotations

SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
HEAD_SCALE = .95
ROOF_CLEARANCE_M = .002
MAX_ADDITIONAL_CROP_M = .04
CAP_LABELS = {'S08 cropped crown behind roof', 'S08 cropped crown side tone'}
# Positive Y is down in the source canvas. These are bounded native aperture
# registrations, not new facial acting or recovered author animation keys.
POSE_KEYS = ((142, 0.), (144, 0.), (147, -6.), (149, -6.),
             (150, -4.), (152, -2.), (166, -2.), (170, 0.),
             (178, 0.), (181, 2.), (185, 6.))
INCOMING_ALPHA = {142:0.,143:0.,144:.10,145:.24,146:.43,147:.64,148:.80,149:.90,150:.96,151:.99}


def vertical_offset(frame):
    for (a, x), (b, y) in zip(POSE_KEYS, POSE_KEYS[1:]):
        if a <= frame <= b:
            t = (frame-a)/(b-a)
            return x+(y-x)*t
    raise ValueError('S08 pose outside bounded142--185 source action')


def _clip(points, up, ceiling):
    output = []
    for a, b in zip(points, points[1:]+points[:1]):
        da, db = up.dot(a)-ceiling, up.dot(b)-ceiling
        if da <= 1e-9:
            output.append(a.copy())
        if (da < 0.) != (db < 0.) and abs(da-db) > 1e-12:
            output.append(a+(b-a)*(da/(da-db)))
    clean = []
    for point in output:
        if not clean or (point-clean[-1]).length > 1e-8:
            clean.append(point)
    if len(clean)>1 and (clean[0]-clean[-1]).length < 1e-8:
        clean.pop()
    return clean


def fit_geometry(scene, drawing, spec):
    import bpy
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    from .window_lean_art_r08 import _car_bvh, _geometry

    frame = spec.get('placement_evidence', {}).get('frame')
    if (isinstance(frame, bool) or not isinstance(frame, int) or not 142 <= frame <= 185
            or spec.get('source_sha256') != SOURCE_SHA256 or spec.get('reference_frame') != 162
            or not spec.get('drawing_id', '').startswith('owner_s08_road_driver_hold')
            or spec.get('native_s08_source_registration_r16') is not True):
        raise ValueError('S08 registration requires its exact source action and explicit R16 flag')
    if not {'head','face'} <= drawing.groups.keys() or drawing.groups['face'].parent != drawing.groups['head']:
        raise RuntimeError('S08 must retain its original rigid face/head parenting')
    vehicle = scene.objects.get('V01_E46_ROOT')
    header = scene.objects.get('V01_INTERIOR_FRONT_HEADER')
    lining = scene.objects.get('V01_E46_DERIVED_ROOF_LINING')
    if (vehicle is None or header is None or lining is None
            or header.get('s08_source_roof_header_r15') is not True
            or lining.get('s08_source_roof_lining_r16') is not True):
        raise RuntimeError('S08 registration requires the explicit measured-header/conformed-lining environment')
    if drawing.root.get('native_s08_source_registration_r16'):
        raise RuntimeError('S08 source head registration was applied twice')
    resolutions = {ob.name:ob.data.resolution_u for ob in drawing.layers if ob.type=='CURVE'}
    for ob in drawing.layers:
        if ob.type=='CURVE' and ob.data.render_resolution_u:
            ob.data.resolution_u=ob.data.render_resolution_u
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    origin=scene.camera.matrix_world.translation.copy()
    camera_before=scene.camera.matrix_world.copy()
    # The production library parents the actor to the native vehicle so its
    # shutter motion follows the cabin. Only this deliberately changed head
    # subtree is excluded; the vehicle root, all actual car objects, actor
    # root and every body/contact group remain protected by the same guard.
    changed_head_subtree={drawing.groups['head'],*drawing.groups['head'].children_recursive}
    if drawing.groups['face'] not in changed_head_subtree:
        raise RuntimeError('S08 face is outside its verified rigid head subtree')
    native_before={ob.name:ob.matrix_world.copy() for ob in [vehicle,*vehicle.children_recursive]
                   if ob not in changed_head_subtree}
    unaffected={key:ob.matrix_world.copy() for key,ob in drawing.groups.items() if key not in {'head','face'}}
    original_head=drawing.groups['head'].matrix_world.copy()
    # Derive a stable centre from the actual render-resolution facial marks.
    feature_points=[p for ob in drawing.layers if not ob.hide_render and ob.get('character_part')=='face'
                    for p in _geometry(ob,deps)[2]]
    if not feature_points:
        raise RuntimeError('S08 has no evaluated essential expression geometry')
    inverse_camera=scene.camera.matrix_world.inverted()
    camera_points=[inverse_camera@p for p in feature_points]
    centre_camera=Vector(tuple((min(p[k] for p in camera_points)+max(p[k] for p in camera_points))/2. for k in range(3)))
    centre=scene.camera.matrix_world@centre_camera
    dy=vertical_offset(frame)
    screen_up=scene.camera.matrix_world.to_3x3()@Vector((0.,1.,0.))
    delta=screen_up*(-dy*drawing.unit)
    drawing.groups['head'].matrix_world=(Matrix.Translation(centre+delta)@Matrix.Scale(HEAD_SCALE,4)
                                        @Matrix.Translation(-centre)@original_head)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    car,owners,polygon_ids,native_objects=_car_bvh(scene,vehicle)
    up=(vehicle.matrix_world.to_3x3()@Vector((0.,0.,1.))).normalized()
    inverse_vehicle=vehicle.matrix_world.inverted()
    glass={}
    for ob in vehicle.children_recursive:
        if ob.type!='MESH':continue
        for material in ob.evaluated_get(deps).data.materials:
            if material:
                glass[material.name]=bool(material.get('optical_model')=='Symmetric exact dielectric Fresnel plus unrefracted transmission through source thin sheet'
                    and material.use_nodes and any(n.type=='BSDF_TRANSPARENT' for n in material.node_tree.nodes))
    def trace(point):
        direction=(point-origin).normalized();distance=(point-origin).length;start=origin.copy()
        for _ in range(12):
            hit,normal,index,near=car.ray_cast(start,direction,(point-start).length+.00001)
            if hit is None or (hit-origin).length>=distance-.00005:return None
            obj=scene.objects[owners[index]].evaluated_get(deps)
            mi=obj.data.polygons[polygon_ids[index]].material_index
            material=obj.data.materials[mi] if mi<len(obj.data.materials) else None
            if material is None or not glass.get(material.name,False):return owners[index]
            start=hit+direction*.00005
        raise RuntimeError('S08 exceeded bounded genuine native glass traversal')
    body_vertices,body_faces=[],[]
    for ob in drawing.layers:
        if ob.hide_render or ob.get('character_part') not in {'body','neck','wheel_arm','wheel_hand'}:continue
        vertices,triangles,samples=_geometry(ob,deps);offset=len(body_vertices)
        body_vertices.extend(vertices);body_faces.extend(tuple(offset+i for i in t) for t in triangles)
    own=BVHTree.FromPolygons(body_vertices,body_faces,all_triangles=True)
    features=[];total=0;total_blocked=0
    for ob in drawing.layers:
        if ob.hide_render or ob.get('character_part')!='face':continue
        samples=_geometry(ob,deps)[2];blocked={}
        for point in samples:
            obstruction=trace(point)
            if obstruction:blocked[obstruction]=blocked.get(obstruction,0)+1
            else:
                ray=point-origin
                if own.ray_cast(origin,ray.normalized(),ray.length-.00005)[0] is not None:
                    blocked['own_body']=blocked.get('own_body',0)+1
        total+=len(samples);total_blocked+=sum(blocked.values())
        features.append({'label':ob['shape_label'],'samples':len(samples),'occluded_samples':blocked})
    if frame>=149 and total_blocked:
        raise RuntimeError('S08 essential expression remains occluded after actual native hand contact: '+repr(features))

    caps=[ob for ob in drawing.layers if not ob.hide_render and ob.get('shape_label') in CAP_LABELS]
    if len(caps)!=3:
        raise RuntimeError('S08 lost the exact two crown fills and original outline')
    fixed={ob.name:[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right)) for sp in ob.data.splines for p in sp.bezier_points]
           for ob in drawing.layers if ob not in caps}
    cap_data=[];roof_heights=[];roof_owners=set();protrusion=-float('inf')
    for ob in caps:
        if len(ob.data.splines)!=1 or ob.data.splines[0].type!='BEZIER' or not ob.data.splines[0].use_cyclic_u:
            raise RuntimeError('S08 crown is not its original connected native polygon')
        spline=ob.data.splines[0]
        for p,q in zip(spline.bezier_points,list(spline.bezier_points[1:])+[spline.bezier_points[0]]):
            edge=q.co-p.co
            if edge.length>1e-8 and (edge.cross(p.handle_right-p.co).length>1e-9 or edge.cross(q.handle_left-p.co).length>1e-9):
                raise RuntimeError('S08 crown is no longer the original straight authored contour')
        points=[ob.matrix_world@p.co for p in spline.bezier_points]
        for point in points:
            roof,normal,index,distance=car.ray_cast(point+up,-up,1.6)
            if roof is None or not 1.25<(inverse_vehicle@roof).z<1.45 or normal.dot(up)<.5:
                raise RuntimeError('S08 crown footprint has no verified licensed roof')
            roof_heights.append(up.dot(roof));roof_owners.add(owners[index])
            protrusion=max(protrusion,(point-roof).dot(up))
        cap_data.append((ob,points))
    ink=max((ob.data.bevel_depth*max(ob.matrix_world.to_scale()) for ob in caps),default=0.)
    crops=[];witnesses=[];ceiling=None
    if protrusion+ink>0.:
        start=min(roof_heights)-ROOF_CLEARANCE_M-ink
        allowed=roof_owners|{'V01_E46_DERIVED_ROOF_LINING','V01_INTERIOR_FRONT_HEADER'}
        chosen=None
        for step in range(41):
            plane=start-step*.001;trial=[];proof=[];valid=True
            for ob,points in cap_data:
                polygon=_clip(points,up,plane)
                if len(polygon)<3:valid=False;break
                for a,b in zip(polygon,polygon[1:]+polygon[:1]):
                    if abs(up.dot(a)-plane)<.000002 and abs(up.dot(b)-plane)<.000002:
                        for i in range(17):
                            point=a.lerp(b,i/16.);owner=trace(point)
                            if owner not in allowed:valid=False;break
                            proof.append(owner)
                    if not valid:break
                if not valid:break
                trial.append((ob,polygon))
            if valid and proof:chosen=(plane,trial,proof);break
        if chosen is None:
            raise RuntimeError('S08 roof-hidden crown has no physical cut whose new boundary is occluded by the existing native roof')
        ceiling,crops,witnesses=chosen
    crop_records=[]
    for ob,polygon in crops:
        inverse=ob.matrix_world.inverted();old_count=len(ob.data.splines[0].bezier_points)
        ob.data.splines.clear();spline=ob.data.splines.new('BEZIER');spline.bezier_points.add(len(polygon)-1);spline.use_cyclic_u=True
        for p,world in zip(spline.bezier_points,polygon):
            p.co=inverse@world;p.handle_left_type='VECTOR';p.handle_right_type='VECTOR'
        crop_records.append({'label':ob['shape_label'],'role':ob['shape_role'],'original_vertices':old_count,'final_vertices':len(polygon)})
        ob['native_roof_hidden_crown_r16']=frame
    bpy.context.view_layer.update()
    for ob in drawing.layers:
        if ob.name in fixed and fixed[ob.name]!=[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right)) for sp in ob.data.splines for p in sp.bezier_points]:
            raise RuntimeError('S08 changed an authored face/body/hand contour')
    for key,matrix in unaffected.items():
        if max(abs(matrix[i][j]-drawing.groups[key].matrix_world[i][j]) for i in range(4) for j in range(4))>1e-8:
            raise RuntimeError('S08 moved the original body, cuff, neck or native hand contact')
    if scene.camera.matrix_world!=camera_before or any(scene.objects[n].matrix_world!=m for n,m in native_before.items()):
        raise RuntimeError('S08 source registration moved the native car or camera')
    for ob in drawing.layers:
        if ob.name in resolutions:ob.data.resolution_u=resolutions[ob.name]
    drawing.root['native_s08_source_registration_r16']=True
    return {'schema':'S08_SOURCE_EXPRESSION_APERTURE_REGISTRATION_R16','frame':frame,'source_sha256':SOURCE_SHA256,
        'source_face_body_hand_paths_palette_and_expression_unchanged':True,'source_head_projection_changed':True,
        'head_uniform_scale':HEAD_SCALE,'vertical_canvas_correction_px':dy,'pivot_world_m':list(centre),
        'native_camera_vehicle_body_neck_cuff_and_hand_contact_unchanged':True,
        'unchanged_transform_guard_scope':'Vehicle root and all descendants except the verified intentionally transformed head subtree',
        'unchanged_transform_guard_object_count':len(native_before),
        'registered_head_subtree_object_count':len(changed_head_subtree),
        'evaluated_after_real_native_hand_contact':True,'essential_face_samples':total,'essential_face_occluded_samples':total_blocked,
        'essential_features':features,'incoming_component_alpha':INCOMING_ALPHA.get(frame,1.),
        'face_geometry_scope':'INCOMING_COMPOSITE_REVIEW_REQUIRED' if frame<=148 else 'ESSENTIAL_FACE_GEOMETRY_CLEAR',
        'crop_only_under_original_native_roof':crop_records,'original_crown_protrusion_m':protrusion,
        'roof_crop_ceiling_world_m':ceiling,'roof_clearance_target_m':ROOF_CLEARANCE_M,
        'new_crown_boundary_native_roof_witnesses':len(witnesses),'new_crown_boundary_occluders':sorted(set(witnesses)),
        'intentional_hidden_upper_crown_not_required_visible':True,'no_new_occluder_or_image_mask':True,
        'native_visual_pass':False,'native_motion_pass':False,'whole_shot_acceptance':False}
