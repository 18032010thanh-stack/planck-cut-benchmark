"""Native S16 fixed-length arm and readable hand at real body geometry.

Head/torso stay fixed. Upper and lower arm groups move rigidly with exact
source-derived segment lengths. The R05 hand keeps a broad source-readable
rigid plane, actual outside-edge pressure contact and evaluated collision
checks. Visible noncontact skin is not forced onto the car. The older R04
surface-conformance path remains available for historical evidence only.
"""
from __future__ import annotations
import json,math,os
from .two_link_ik_r04 import solve_two_link
from .seated_panel_recipe_r04 import RECIPE


_SURFACES={}


def _flat(matrix):return [float(v) for row in matrix for v in row]


def _matrix(values):
    from mathutils import Matrix
    return Matrix([values[i:i+4] for i in range(0,16,4)])


def _surface(scene,name):
    import bpy
    from mathutils.bvhtree import BVHTree
    obj=scene.objects.get(name)
    if obj is None or obj.type!='MESH':raise RuntimeError('Adapted hand lost its original native panel')
    key=(scene.as_pointer(),int(scene.frame_current),obj.as_pointer(),obj.data.as_pointer())
    if key not in _SURFACES:
        deps=bpy.context.evaluated_depsgraph_get();evaluated=obj.evaluated_get(deps)
        world=evaluated.matrix_world.copy();inverse=world.inverted()
        _SURFACES[key]=(obj,BVHTree.FromObject(obj,deps),world,inverse)
    return _SURFACES[key]


def _nearest(scene,mesh_name,world_point):
    obj,bvh,world,inverse=_surface(scene,mesh_name)
    point,normal,polygon,distance=bvh.find_nearest(inverse@world_point)
    if point is None:raise RuntimeError('Native panel nearest-surface query found no triangle')
    point=world@point;normal=(inverse.transposed().to_3x3()@normal).normalized()
    return point,normal,int(polygon),(point-world_point).length


def _canvas(scene,world):
    from bpy_extras.object_utils import world_to_camera_view
    uv=world_to_camera_view(scene,scene.camera,world)
    return [float(uv.x*540.),float((1.-uv.y)*960.)]


def _normal_surface(scene,mesh_name,point,normal):
    """First actual panel hit along one fixed normal; never nearest fallback.

    A height-field map retains the rigid palm's two tangent coordinates.
    Euclidean nearest-point mapping does not, and AV309 exposed true folds
    in thin palm/cuff fill triangles at the native panel's curved boundary.
    """
    obj,bvh,world,inverse=_surface(scene,mesh_name)
    origin=point+normal*.02
    local_direction=inverse.to_3x3()@(-normal)
    local_length=local_direction.length
    if local_length<1e-12:raise RuntimeError('Panel normal projection direction is degenerate')
    surface,n,polygon,distance=bvh.ray_cast(inverse@origin,local_direction/local_length,.04*local_length)
    if surface is None:
        raise RuntimeError('Bounded fixed-normal hand projection misses the actual panel: '+json.dumps({
            'native_panel':mesh_name,'rigid_point_world_m':list(point),'normal_world':list(normal),
            'ray_start_world_m':list(origin),'ray_length_m':.04},sort_keys=True))
    surface=world@surface;n=(inverse.transposed().to_3x3()@n).normalized()
    return surface,n,int(polygon),(surface-point).length


def _conform(scene,mesh_name,point,normal,clearance,maximum_deformation):
    surface,n,polygon,distance=_normal_surface(scene,mesh_name,point,normal)
    cosine=float(n.dot(normal))
    if cosine<.3:raise RuntimeError('Hand conformance reached a differently facing native panel')
    target=surface+normal*clearance
    delta=target-point;displacement=delta.length
    tangent_displacement=(delta-normal*delta.dot(normal)).length
    if tangent_displacement>1e-6:
        raise RuntimeError('Fixed-normal hand mapping changed a tangent coordinate: '+str(tangent_displacement))
    if displacement>maximum_deformation:
        raise RuntimeError('Hand conformance exceeds its bounded local motion: '+str(displacement))
    return target,{'surface_world_m':list(surface),'surface_normal_world':list(n),
        'surface_polygon':polygon,'rigid_hand_world_m':list(point),'actual_hand_world_m':list(target),
        'surface_distance_before_conformance_m':distance,'local_conformance_m':displacement,
        'signed_normal_clearance_m':float((target-surface).dot(n)),
        'surface_normal_alignment':cosine,'projection_kind':'BOUNDED_FIRST_FIXED_NORMAL_NATIVE_RAY',
        'tangent_displacement_m':tangent_displacement,'nearest_surface_fallback_used':False}


def conformed_landmark(drawing,group_name,source_world,layer):
    """Reconstruct a true adapted landmark after save/reopen if required."""
    from mathutils import Vector
    group=drawing.groups[group_name];matrix=_matrix(list(group['surface_conform_rigid_matrix']))
    point=matrix@source_world;normal=Vector(group['surface_conform_normal_world'])
    clearance=float(group['surface_conform_clearance_m'])
    target,_=_conform(drawing.scene,group['surface_conform_native_object'],point,normal,clearance,
                      float(group['surface_conform_maximum_m']))
    return target


def _source_world(drawing,canvas,group,layer):
    from .native_candidate import _world_canvas
    return _world_canvas(drawing,canvas,group,layer)


def _rigid_group(drawing,name,delta):
    group=drawing.groups[name];group.matrix_world=delta@group.matrix_world
    group['rigid_source_art_transform']=_flat(delta)
    group['rigid_source_art_transform_kind']='NATIVE_TWO_LINK_NO_STRETCH'


def _copy_flags(source,target):
    for key in source.keys():target[key]=source[key]
    for key in ('visible_camera','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'):
        if hasattr(source,key) and hasattr(target,key):setattr(target,key,getattr(source,key))


def _prepare_hand_meshes(scene,drawing,group_name,rigid,normal,mesh_name,recipe,excluded_cloth_shapes):
    import bpy,bmesh
    group=drawing.groups[group_name];deps=bpy.context.evaluated_depsgraph_get();records=[]
    original_objects=[obj for obj in drawing.layers if obj.parent==group and obj.get('shape_label')not in excluded_cloth_shapes]
    try:
        for obj in original_objects:
            evaluated=obj.evaluated_get(deps)
            mesh=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=deps)
            world=evaluated.matrix_world.copy()
            bm=bmesh.new();bm.from_mesh(mesh)
            try:
                bmesh.ops.triangulate(bm,faces=list(bm.faces))
                for iteration in range(6):
                    edges=[edge for edge in bm.edges
                           if (world.to_3x3()@(edge.verts[1].co-edge.verts[0].co)).length>recipe['maximum_curve_edge_length_m']]
                    if not edges:break
                    bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
                    bmesh.ops.triangulate(bm,faces=list(bm.faces))
                maximum_edge=max(((world.to_3x3()@(edge.verts[1].co-edge.verts[0].co)).length
                                  for edge in bm.edges),default=0.)
                if maximum_edge>recipe['maximum_curve_edge_length_m']+1e-6:
                    raise RuntimeError('Native hand tessellation remains too coarse for curvature checks')
                bm.to_mesh(mesh)
            finally:bm.free()
            original=[world@vertex.co for vertex in mesh.vertices]
            rigid_points=[rigid@point for point in original];targets=[];witness=[]
            # Preserve authored fill/ink/cuff ordering after fitting the surface.
            # A shared constant gap would collapse all native layers and z-fight.
            layer_offset=max(0.,float(obj['drawing_layer'])-30.)*recipe['conformed_layer_spacing_m']
            if obj.get('shape_role')=='ink stroke':layer_offset+=recipe['conformed_ink_offset_m']
            clearance=recipe['normal_clearance_m']+layer_offset
            for index,point in enumerate(rigid_points):
                try:
                    target,record=_conform(scene,mesh_name,point,normal,clearance,
                                          recipe['maximum_local_hand_surface_deformation_m'])
                except RuntimeError as error:
                    raise RuntimeError('Native contact-skin projection failed for '+json.dumps({
                        'source_object':obj.name,'shape_label':obj.get('shape_label'),
                        'shape_role':obj.get('shape_role'),'drawing_layer':float(obj['drawing_layer']),
                        'evaluated_vertex_index':index},sort_keys=True)+': '+str(error)) from error
                targets.append(target);witness.append(record)
            # A local surface fit must not invert a native filled triangle.
            inverted=0;inverted_examples=[];minimum_fill_alignment=1.
            for poly in mesh.polygons:
                if len(poly.vertices)!=3:raise RuntimeError('Surface hand tessellation is not triangular')
                a,b,c=poly.vertices
                before=(rigid_points[b]-rigid_points[a]).cross(rigid_points[c]-rigid_points[a])
                after=(targets[b]-targets[a]).cross(targets[c]-targets[a])
                if before.length>1e-10 and obj.get('shape_role')!='ink stroke':
                    alignment=abs(float(before.normalized().dot(normal)))
                    minimum_fill_alignment=min(minimum_fill_alignment,alignment)
                    if alignment<.999:
                        raise RuntimeError('Rigid native palm fill is not planar in its declared target normal: '+obj.name+' '+str(alignment))
                if before.length>1e-10 and after.length>1e-10 and before.dot(after)<-1e-13:
                    inverted+=1
                    if len(inverted_examples)<8:
                        inverted_examples.append({'triangle':int(poly.index),'source_rigid_world_m':[list(rigid_points[v]) for v in (a,b,c)],
                            'target_world_m':[list(targets[v]) for v in (a,b,c)],'before_after_dot_m4':float(before.dot(after))})
            if inverted and obj.get('shape_role')!='ink stroke':
                raise RuntimeError('Surface conformance inverted native hand fill triangles: '+json.dumps({
                    'source_object':obj.name,'inverted_count':inverted,'examples':inverted_examples},sort_keys=True))
            inverse_group=group.matrix_world.inverted()
            for vertex,point in zip(mesh.vertices,targets):vertex.co=inverse_group@point
            mesh.update()
            records.append({'source':obj,'mesh':mesh,'vertex_witness':witness,
                            'world_vertices':targets,'source_world_vertices':original,
                            'inverted_ink_triangles':inverted,'layer_clearance_m':clearance,
                            'maximum_source_tessellation_edge_m':maximum_edge,
                            'minimum_source_fill_normal_alignment':minimum_fill_alignment,
                            'maximum_tangent_displacement_m':max(r['tangent_displacement_m'] for r in witness)})
        return records
    except Exception:
        for record in records:
            if record['mesh'].users==0:bpy.data.meshes.remove(record['mesh'])
        if 'mesh' in locals() and mesh.users==0 and all(record['mesh']!=mesh for record in records):
            bpy.data.meshes.remove(mesh)
        raise



def _verify_evaluated_hand(scene,objects,surface,samples,recipe):
    """Read generated evaluated meshes, not analytic landmark formulas.

    Every actual contact-skin vertex and triangle centre is checked against the evaluated
    licensed surface. Seven true pad rays independently hit both the actual hand
    triangles and actual body triangles. Proximity and ray backing are kept
    as separate witnesses; they are not visual/anatomical acceptance.
    """
    import bpy
    from mathutils.bvhtree import BVHTree
    from .contact_planes_r02 import _canvas_ray
    from .production_r03 import _surface_hit
    deps=bpy.context.evaluated_depsgraph_get()
    vertices=[];faces=[];face_sources=[];mesh_rows=[]
    for obj in objects:
        evaluated=obj.evaluated_get(deps);data=evaluated.to_mesh()
        try:
            data.calc_loop_triangles();world=evaluated.matrix_world.copy()
            points=[world@v.co for v in data.vertices];base=len(vertices)
            if not points:raise RuntimeError('Generated hand mesh is empty')
            gaps=[];distances=[];centre_gaps=[];centre_distances=[]
            for point in points:
                hit,normal,polygon,distance=_nearest(scene,surface,point)
                gaps.append(float((point-hit).dot(normal)));distances.append(distance)
            for tri in data.loop_triangles:
                ids=tuple(int(v) for v in tri.vertices)
                centre=sum((points[v] for v in ids),points[ids[0]]*0.)/3.
                hit,normal,polygon,distance=_nearest(scene,surface,centre)
                centre_gaps.append(float((centre-hit).dot(normal)));centre_distances.append(distance)
                faces.append(tuple(base+v for v in ids))
                face_sources.append({'object':obj.name,'triangle':len(centre_gaps)-1,
                                     'source_curve':obj.get('retained_native_curve_source')})
            values=gaps+centre_gaps
            if min(values)<recipe['minimum_evaluated_hand_normal_clearance_m']:
                raise RuntimeError('Actual evaluated hand penetrates or loses its positive surface clearance: '+obj.name+' '+str(min(values)))
            if max(values)>recipe['maximum_evaluated_hand_normal_clearance_m']:
                raise RuntimeError('Actual evaluated hand floats above the licensed panel: '+obj.name+' '+str(max(values)))
            vertices.extend(points)
            mesh_rows.append({'object':obj.name,'evaluated_vertex_count':len(points),
                'evaluated_triangle_count':len(centre_gaps),'all_vertices_and_triangle_centres_checked':True,
                'vertex_normal_clearance_range_m':[min(gaps),max(gaps)],
                'triangle_centre_normal_clearance_range_m':[min(centre_gaps),max(centre_gaps)],
                'maximum_nearest_surface_distance_m':max(distances+centre_distances)})
        finally:evaluated.to_mesh_clear()
    hand_bvh=BVHTree.FromPolygons(vertices,faces,all_triangles=True)
    origin=scene.camera.matrix_world.translation.copy();rays={}
    for name,sample in samples.items():
        canvas=sample['actual_canvas'];direction=_canvas_ray(scene,canvas).normalized()
        point,normal,index,distance=hand_bvh.ray_cast(origin,direction)
        if point is None:
            raise RuntimeError('Required pad has no evaluated native hand at its claimed canvas: '+name)
        body=_surface_hit(scene,sample['surface_descriptor'],canvas)
        gap=float((point-body['point']).dot(body['normal']))
        body_distance=(body['point']-origin).length
        if (body_distance<=distance or
                not recipe['minimum_required_normal_clearance_m']<=gap<=recipe['maximum_required_normal_clearance_m']):
            raise RuntimeError('Actual hand/body ray clearance is invalid: '+name+' '+str(gap))
        rays[name]={'canvas':canvas,'source_canvas':sample['source_canvas'],
            'source_deviation_canvas':sample['source_deviation_canvas'],
            'actual_hand_world_m':list(point),'actual_hand_triangle':int(index),
            'actual_hand_source':face_sources[int(index)],
            'actual_hand_camera_distance_m':float(distance),
            'actual_native_panel_world_m':list(body['point']),'actual_native_panel_triangle':body['polygon'],
            'actual_native_panel_normal_world':list(body['normal']),
            'actual_panel_camera_distance_m':float(body_distance),'signed_normal_clearance_m':gap,
            'actual_evaluated_hand_and_panel_both_hit':True}
    return {'schema':'CAR_S16_EVALUATED_HAND_GEOMETRY_WITNESS_R04',
        'mesh_count':len(mesh_rows),'vertex_count':len(vertices),'triangle_count':len(faces),
        'meshes':mesh_rows,'required_camera_rays':rays,'required_camera_ray_count':len(rays),
        'all_required_camera_rays_hit_evaluated_hand_and_panel':len(rays)==len(samples),
        'vertex_and_triangle_centre_proximity_checked':True,
        'all_mesh_vertices_claimed_camera_backed':False,
        'continuous_analytic_surface_clearance_proved':False,
        'native_visual_or_motion_pass':False}


def _verify_rigid_arm(drawing,configuration,placement,source_joints,adapted_wrist):
    from .native_candidate import _point
    layers=configuration['source_joint_layers']
    def point(key,group,layer):
        return _source_world(drawing,_point(configuration[key],placement),group,layer)
    upper=configuration['upper_arm_group'];lower=configuration['forearm_group']
    shoulder=point('shoulder_canvas',upper,layers['shoulder'])
    elbow_upper=point('elbow_canvas',upper,layers['elbow'])
    elbow_lower=point('elbow_canvas',lower,layers['forearm_elbow'])
    wrist=point('wrist_canvas',lower,layers['wrist'])
    lengths=[(elbow_upper-shoulder).length,(wrist-elbow_lower).length]
    source_lengths=[(source_joints['elbow']-source_joints['shoulder']).length,
                    (source_joints['forearm_wrist']-source_joints['forearm_elbow']).length]
    errors=[abs(a-b) for a,b in zip(lengths,source_lengths)]
    shoulder_motion=(shoulder-source_joints['shoulder']).length
    elbow_gap=(elbow_upper-elbow_lower).length;wrist_gap=(wrist-adapted_wrist).length
    if max(errors+[shoulder_motion,elbow_gap,wrist_gap])>2e-5:
        raise RuntimeError('Native source arm transforms violated a rigid segment or joint endpoint')
    return {'source_segment_lengths_m':source_lengths,'actual_segment_lengths_m':lengths,
        'maximum_length_error_m':max(errors),'shoulder_world_m':list(shoulder),
        'elbow_upper_world_m':list(elbow_upper),'elbow_forearm_world_m':list(elbow_lower),
        'wrist_world_m':list(wrist),'fixed_shoulder_displacement_m':shoulder_motion,
        'elbow_seam_endpoint_gap_m':elbow_gap,'wrist_to_surface_hand_endpoint_gap_m':wrist_gap,
        'source_joint_layers':dict(layers),'stretch_applied':False,
        'source_metric_anatomy_recovered':False,
        'visual_sleeve_seam_or_anatomy_acceptance':False}


def _elbow_cloth_bridge(scene,drawing,configuration,placement):
    """Close the cloth contour at the actual rigid sleeve endpoints.

    A coincident IK elbow is not a shared sleeve outline. BD309 exposed a
    notch because the inner contour points rotate around that elbow from
    different planes. Small native fill wedges and two matching ink joins
    connect those contours; they do not stretch either bone or sleeve.
    """
    import bpy
    from mathutils import Matrix,Vector
    from .native_candidate import _point
    upper=configuration['upper_arm_group'];lower=configuration['forearm_group']
    def point(canvas,group,layer):
        return _source_world(drawing,_point(canvas,placement),group,layer)
    def source(label,role):
        return next(obj for obj in drawing.layers
                    if obj.get('shape_label')==label and obj.get('shape_role')==role)
    red=source('S16 independently rigid upper sleeve','flat authored fill')
    shade=source('S16 upper sleeve underside','flat authored fill')
    ink=source('S16 upper sleeve exposed edges subpath 1','ink stroke')
    root_inverse=drawing.root.matrix_world.inverted();created=[]
    def mesh(label,points,faces,material_source,offset):
        data=bpy.data.meshes.new(label)
        points=[p+(scene.camera.matrix_world.translation-p).normalized()*offset for p in points]
        data.from_pydata([root_inverse@p for p in points],[],faces);data.update()
        obj=bpy.data.objects.new(label,data);scene.collection.objects.link(obj)
        obj.parent=drawing.root;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
        _copy_flags(material_source,obj)
        obj.data.materials.append(material_source.data.materials[0])
        obj['shape_label']=label;obj['source_semantic_label']=label
        obj['native_continuous_elbow_cloth']=True
        obj['source_path']='ACTUAL_TRANSFORMED_SLEEVE_BOUNDARY_JOIN'
        drawing.layers.append(obj);created.append(obj.name)
        return obj
    ui=point((224.,574.),upper,8.4);li=point((224.,574.),lower,8.6)
    uo=point((241.,610.),upper,8.4);lo=point((241.,610.),lower,8.6)
    elbow=point(configuration['elbow_canvas'],upper,configuration['source_joint_layers']['elbow'])
    mesh('S16 continuous elbow cloth inner wedge',[ui,li,elbow],[(0,1,2)],red,.00004)
    mesh('S16 continuous elbow cloth outer wedge',[uo,lo,elbow],[(0,1,2)],red,.00004)
    si=point((239.,600.),upper,9.4);ti=point((239.,600.),lower,9.6)
    so=point((241.,608.),upper,9.4);to=point((240.,608.),lower,9.6)
    mesh('S16 continuous elbow underside',[si,ti,to,so],[(0,1,2),(0,2,3)],shade,.00005)
    radius=float(ink.data.bevel_depth)
    camera_forward=scene.camera.matrix_world.to_3x3()@Vector((0.,0.,-1.))
    for label,a,b in [('inner',ui,li),('outer',uo,lo)]:
        if (b-a).length<1e-7:continue
        perpendicular=(b-a).cross(camera_forward).normalized()*radius
        mesh('S16 continuous elbow '+label+' ink',
             [a+perpendicular,a-perpendicular,b-perpendicular,b+perpendicular],
             [(0,1,2),(0,2,3)],ink,.00012)
    return {'kind':'NATIVE_CLOTH_WEDGES_AND_CONTINUOUS_CONTOUR_JOINS',
        'native_objects':created,'upper_lower_inner_contour_span_m':float((ui-li).length),
        'upper_lower_outer_contour_span_m':float((uo-lo).length),
        'rigid_bone_or_sleeve_stretch_applied':False,'visual_acceptance':False}


def _readable_hand_geometry(scene,drawing,hand):
    """Capture actual evaluated curve geometry, including visible ink/cuff."""
    import bpy
    deps=bpy.context.evaluated_depsgraph_get();records=[]
    for obj in drawing.layers:
        if obj.parent!=drawing.groups[hand] or obj.hide_render:continue
        evaluated=obj.evaluated_get(deps);data=evaluated.to_mesh()
        try:
            data.calc_loop_triangles();world=evaluated.matrix_world.copy()
            points=[world@v.co for v in data.vertices]
            triangles=[tuple(int(v) for v in t.vertices) for t in data.loop_triangles]
            centres=[sum((points[v] for v in t),points[t[0]]*0.)/3. for t in triangles]
            records.append({'object':obj,'vertices':points,'triangles':triangles,'centres':centres})
        finally:evaluated.to_mesh_clear()
    if not records:raise RuntimeError('Readable S16 hand has no evaluated native geometry')
    return records


def _method_contact_placement_r06(policy,frame,diagnostic):
    """One explicitly scoped research pose; ordinary production stays R05."""
    option=policy.get('method_contact_placement_r06')
    if option is None or not diagnostic:return None
    if option.get('diagnostic_frames')!=[309]:
        raise ValueError('R06 heel/finger placement is admitted only for the F309 method still')
    return option if frame==309 else None


def _method_heel_support_r07(policy,frame,diagnostic):
    """Use one contact behavior over the observed S16 hold; production stays R05.

    Frame variation comes only from the measured source placement and native
    camera. There is no F309-only switch or invented hand gesture to blend.
    """
    option=policy.get('method_heel_support_r07')
    if option is None or not diagnostic:return None
    from .owner_seated_tracks_r03 import DATA_SHA256
    if (option.get('diagnostic_frame_range')!=[293,332]
            or option.get('source_track_sha256')!=DATA_SHA256):
        raise ValueError('R07 held contact requires the exact observed S16 source interval')
    if isinstance(frame,bool) or not isinstance(frame,(int,float)) or int(frame)!=frame:
        raise ValueError('R07 held contact requires an integer source frame')
    return option if 293<=frame<=332 else None


def _readability_r07(scene,drawing,hand,placement,records,rigid,option):
    from .native_candidate import _point
    skin=next(r for r in records if r['object'].get('shape_label')=='S16 open panel palm rounded fingers'
              and r['object'].get('shape_role')=='flat authored fill')
    def area(points):
        uv=[_canvas(scene,p) for p in points];total=0.
        for a,b,c in skin['triangles']:
            p,q,r=uv[a],uv[b],uv[c]
            total+=abs((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))*.5
        return total
    reference=area(skin['vertices']);actual=area([rigid@p for p in skin['vertices']])
    source={k:_source_world(drawing,_point(v,placement),hand,30.)
            for k,v in option['readability_landmarks_canvas'].items()}
    def widths(points):
        uv={k:_canvas(scene,v) for k,v in points.items()}
        x=uv['middle'][0]-uv['heel_axis'][0];y=uv['middle'][1]-uv['heel_axis'][1]
        length=math.hypot(x,y)
        if length<1e-6:raise RuntimeError('R07 palm longitudinal axis collapsed')
        axis=(-y/length,x/length)
        return {name:sum((uv[b][i]-uv[a][i])*axis[i] for i in (0,1))
                for name,a,b in [('palm','thumb','little'),('index_middle','index','middle')]}
    before=widths(source);after=widths({k:rigid@p for k,p in source.items()})
    fractions={k:after[k]/before[k] for k in before}
    if actual/reference<option['minimum_projected_area_fraction'] or any(
            v<option['minimum_transverse_width_fraction'] for v in fractions.values()):
        raise RuntimeError('R07 hand loses its required projected palm area or signed transverse finger spacing')
    return {'source_front_area_canvas_px2':reference,'actual_front_area_canvas_px2':actual,
            'projected_area_fraction':actual/reference,'signed_transverse_width_fractions':fractions,
            'source_transverse_widths_canvas':before,'actual_transverse_widths_canvas':after,
            'front_contour_and_finger_paths_changed':False,'native_visual_acceptance':False}


def _inside_front_margin_r07(scene,point,front_vertices,front_triangles):
    """Signed screen margin against the retained front skin's native tessellation."""
    p=_canvas(scene,point);uv=[_canvas(scene,v) for v in front_vertices];inside=False;edges={}
    for a,b,c in front_triangles:
        v0=(uv[b][0]-uv[a][0],uv[b][1]-uv[a][1]);v1=(uv[c][0]-uv[a][0],uv[c][1]-uv[a][1])
        v2=(p[0]-uv[a][0],p[1]-uv[a][1]);det=v0[0]*v1[1]-v0[1]*v1[0]
        if abs(det)>1e-12:
            u=(v2[0]*v1[1]-v2[1]*v1[0])/det;v=(v0[0]*v2[1]-v0[1]*v2[0])/det
            inside|=u>=-1e-8 and v>=-1e-8 and u+v<=1.+1e-8
        for x,y in ((a,b),(b,c),(c,a)):
            key=tuple(sorted((x,y)));edges[key]=edges.get(key,0)+1
    distances=[]
    for (a,b),count in edges.items():
        if count!=1:continue
        e=(uv[b][0]-uv[a][0],uv[b][1]-uv[a][1]);den=e[0]**2+e[1]**2
        if den<1e-16:continue
        t=min(1.,max(0.,((p[0]-uv[a][0])*e[0]+(p[1]-uv[a][1])*e[1])/den))
        distances.append(math.hypot(p[0]-uv[a][0]-t*e[0],p[1]-uv[a][1]-t*e[1]))
    distance=min(distances)
    return distance if inside else -distance


def _heel_volume_r07(scene,drawing,hand,panel,placement,option):
    """Add one closed native underside while retaining the exact front surface.

    The roof retains the authored skin contour and plane. No fingertip or ink
    point moves. A 1.5 mm heel disk meets the real panel; its underside tapers
    to a 0.2 mm sheet away from that disk. This is actual continuous geometry,
    not a floating pressure helper or a relabelled visible-skin landmark.
    """
    import bpy,bmesh
    from mathutils import Matrix,Vector
    from mathutils.bvhtree import BVHTree
    from .native_candidate import _point
    records=_readable_hand_geometry(scene,drawing,hand)
    skin=next(r for r in records if r['object'].get('shape_label')=='S16 open panel palm rounded fingers'
              and r['object'].get('shape_role')=='flat authored fill')
    original=skin['object'];front=list(skin['vertices']);triangles=list(skin['triangles'])
    origin=scene.camera.matrix_world.translation
    roof_bvh=BVHTree.FromPolygons(front,triangles,all_triangles=True)
    target=_source_world(drawing,_point(option['heel_canvas'],placement),hand,30.)
    centre,_,_,_=roof_bvh.ray_cast(origin,(target-origin).normalized())
    if centre is None:raise RuntimeError('R07 declared heel misses the actual retained front skin')
    surface,normal,polygon,distance=_nearest(scene,panel.name,centre)
    if (centre-surface).dot(normal)<=0:raise RuntimeError('R07 heel roof is inside the car')
    # Constrained local triangulation preserves every authored boundary vertex.
    # Concentric rings resolve only the 7 mm deforming underside; repeatedly
    # splitting long skinny source triangles would recreate long diagonals.
    from mathutils.geometry import delaunay_2d_cdt
    counts={}
    for f in triangles:
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)));counts[key]=counts.get(key,0)+1
    boundary=[e for e,count in counts.items() if count==1];neighbors={}
    for a,b in boundary:neighbors.setdefault(a,[]).append(b);neighbors.setdefault(b,[]).append(a)
    if any(len(v)!=2 for v in neighbors.values()):raise RuntimeError('R07 source skin boundary is not one simple contour')
    loop=[min(neighbors)];previous=None;current=loop[0]
    while True:
        choices=[v for v in neighbors[current] if v!=previous];following=choices[0]
        if following==loop[0]:break
        if following in loop:raise RuntimeError('R07 source contour closes on the wrong vertex')
        loop.append(following);previous,current=current,following
    if len(loop)!=len(boundary):raise RuntimeError('R07 source skin has multiple boundary loops')
    face=max(triangles,key=lambda f:(front[f[1]]-front[f[0]]).cross(front[f[2]]-front[f[0]]).length)
    plane_normal=(front[face[1]]-front[face[0]]).cross(front[face[2]]-front[face[0]]).normalized()
    axis=(front[face[1]]-front[face[0]]).normalized();up=plane_normal.cross(axis).normalized()
    coords=[Vector(((p-centre).dot(axis),(p-centre).dot(up))) for p in front]
    edges=list(boundary);coords.append(Vector((0.,0.)))
    radial_steps=math.ceil(option['taper_radius_m']/(option['maximum_heel_mesh_edge_m']*.4))
    angular_steps=math.ceil(2.*math.pi*option['taper_radius_m']/(option['maximum_heel_mesh_edge_m']*.65))
    for step in range(1,radial_steps+1):
        radius=option['taper_radius_m']*step/radial_steps;start=len(coords)
        for i in range(angular_steps):
            angle=2.*math.pi*i/angular_steps;coords.append(Vector((radius*math.cos(angle),radius*math.sin(angle))))
        edges.extend((start+i,start+(i+1)%angular_steps) for i in range(angular_steps))
    result=delaunay_2d_cdt(coords,edges,[loop],1,1e-9,True)
    roof=[]
    for p,original_indices in zip(result[0],result[3]):
        existing=next((i for i in original_indices if i<len(front)),None)
        roof.append(front[existing].copy() if existing is not None else centre+axis*p.x+up*p.y)
    faces=[tuple(f) for f in result[2]]
    if any(len(f)!=3 for f in faces):raise RuntimeError('R07 constrained skin mesh is not triangular')
    for f in faces:
        if any((roof[i]-centre).length<option['taper_radius_m']-1e-6 for i in f):
            if max((roof[a]-roof[b]).length for a,b in zip(f,f[1:]+f[:1]))>option['maximum_heel_mesh_edge_m']*1.001:
                raise RuntimeError('R07 deforming heel mesh exceeds its finite edge-length bound')
    # Face orientations are explicit; the final mesh must be a closed manifold.
    faces=[f if (roof[f[1]]-roof[f[0]]).cross(roof[f[2]]-roof[f[0]]).dot(origin-roof[f[0]])>0
           else tuple(reversed(f)) for f in faces]
    lower=[];thicknesses=[];contact_indices=[];margins=[];radius_by_vertex=[]
    for index,p in enumerate(roof):
        radius=(p-centre).length;radius_by_vertex.append(radius)
        t=min(1.,max(0.,(option['taper_radius_m']-radius)/(option['taper_radius_m']-option['contact_radius_m'])))
        weight=t*t*(3.-2.*t)
        base=p+(p-origin).normalized()*option['baseline_thickness_m']
        if weight:
            q,n,face,d=_nearest(scene,panel.name,p)
            if abs((p-q).dot(n)-d)>1e-5:raise RuntimeError('R07 heel taper left the interior panel patch')
            bottom=base.lerp(q+n*option['heel_clearance_m'],weight)
            margins.append(_inside_front_margin_r07(scene,bottom,front,triangles))
        else:bottom=base
        lower.append(bottom);thicknesses.append((bottom-p).length)
        if radius<=option['contact_radius_m']:contact_indices.append(index)
    if max(thicknesses)>option['maximum_heel_thickness_m']:
        raise RuntimeError('R07 continuous heel exceeds its explicit thickness bound')
    if not margins or min(margins)<option['minimum_heel_inside_front_margin_canvas']:
        raise RuntimeError('R07 underside changes the retained visible palm contour')
    if len(contact_indices)<3:raise RuntimeError('R07 heel has no finite tessellated contact patch')
    counts={};directed={}
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)));counts[key]=counts.get(key,0)+1;directed[key]=(a,b)
    size=len(roof);volume_faces=list(faces)+[tuple(size+i for i in reversed(f)) for f in faces]
    for edge,count in counts.items():
        if count==1:
            a,b=directed[edge];volume_faces.extend([(b,a,a+size),(b,a+size,b+size)])
    mesh=bpy.data.meshes.new('S16 R07 continuous source-front skin with heel underside')
    inverse=drawing.groups[hand].matrix_world.inverted()
    mesh.from_pydata([inverse@p for p in roof+lower],[],volume_faces);mesh.update()
    check=bmesh.new();check.from_mesh(mesh)
    try:
        if any(not e.is_manifold for e in check.edges):raise RuntimeError('R07 native heel volume is not closed manifold geometry')
    finally:check.free()
    obj=bpy.data.objects.new('S16 R07 continuous native palm heel',mesh);scene.collection.objects.link(obj)
    obj.parent=drawing.groups[hand];obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
    _copy_flags(original,obj)
    for material in original.data.materials:obj.data.materials.append(material)
    obj['native_continuous_heel_volume_r07']=True;obj['retained_native_curve_source']=original.name
    obj['source_front_vertex_count']=size;obj['source_front_triangle_count']=len(faces)
    obj['original_front_contour_unchanged']=True;original.hide_render=True;original.hide_set(True)
    drawing.layers.append(obj);bpy.context.view_layer.update()
    actual=[obj.matrix_world@v.co for v in obj.data.vertices]
    contact_set=set(contact_indices);contact_faces=[f for f in faces if all(i in contact_set for i in f)]
    contact_area=sum((actual[size+f[1]]-actual[size+f[0]]).cross(actual[size+f[2]]-actual[size+f[0]]).length*.5 for f in contact_faces)
    if contact_area<option['minimum_contact_patch_area_m2']:
        raise RuntimeError('R07 heel contact area collapses to a point or edge')
    actual_bvh=BVHTree.FromPolygons(actual,volume_faces,all_triangles=True)
    hit,_,triangle,ray_distance=actual_bvh.ray_cast(surface+normal*.00001,normal,.02)
    if hit is None:raise RuntimeError('R07 real panel normal does not hit the native heel underside')
    q,n,face,gap=_nearest(scene,panel.name,hit)
    if not .0002<=gap<=.0015:raise RuntimeError('R07 actual heel underside is not in bounded native contact')
    receipt={'kind':'CLOSED_NATIVE_SKIN_VOLUME_WITH_UNCHANGED_SOURCE_FRONT','object':obj.name,
        'retained_editable_front_curve':original.name,'source_heel_canvas':_point(option['heel_canvas'],placement),
        'front_vertices':size,'closed_volume_triangles':len(volume_faces),'closed_manifold':True,
        'contact_radius_m':option['contact_radius_m'],'taper_radius_m':option['taper_radius_m'],
        'maximum_added_thickness_m':max(thicknesses),'minimum_heel_inside_front_margin_canvas':min(margins),
        'finite_contact_patch_area_m2':contact_area,'actual_underside_contact_world_m':list(hit),
        'actual_underside_contact_triangle':int(triangle),'native_panel_surface_world_m':list(q),
        'native_panel_polygon':int(face),'actual_underside_clearance_m':gap,
        'actual_front_heel_world_m':list(centre),'actual_front_heel_canvas':_canvas(scene,centre),
        'underside_camera_canvas':_canvas(scene,hit),'pressure_verified_by_panel_normal_ray':True,
        'underside_is_not_the_camera_visible_roof':True,'front_paths_or_fingertips_redrawn':False,
        'contact_visual_pass':False}
    camera_samples=front+[sum((front[i] for i in f),Vector())/3. for f in triangles]+[centre,hit]
    return receipt,camera_samples


def _whole_scene_hand_r07(scene,drawing,hand,owner,records,camera_samples):
    """Check all licensed car meshes and visible native geometry, not one door."""
    import bpy
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get();origin=scene.camera.matrix_world.translation
    vertices=[];faces=[]
    for row in records:
        base=len(vertices);vertices.extend(row['vertices']);faces.extend(tuple(base+i for i in t) for t in row['triangles'])
    hand_bvh=BVHTree.FromPolygons(vertices,faces,all_triangles=True)
    scene_vertices=[];scene_faces=[];face_owners=[];checked=[];cars=[]
    def under(obj,root):
        while obj:
            if obj==root:return True
            obj=obj.parent
        return False
    for obj in scene.objects:
        if obj.hide_render or not getattr(obj,'visible_camera',True) or under(obj,drawing.groups[hand]):continue
        if obj.type not in ('MESH','CURVE','FONT','SURFACE','META'):continue
        if any(m.show_render!=m.show_viewport for m in obj.modifiers):
            raise RuntimeError('R07 visibility proof cannot use mismatched render/viewport modifiers: '+obj.name)
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        if mesh is None:continue
        try:
            mesh.calc_loop_triangles();v=[evaluated.matrix_world@p.co for p in mesh.vertices]
            t=[tuple(f.vertices) for f in mesh.loop_triangles]
            if not t:continue
            checked.append(obj.name)
            if under(obj,owner):
                cars.append(obj.name)
                if hand_bvh.overlap(BVHTree.FromPolygons(v,t,all_triangles=True)):
                    raise RuntimeError('R07 actual hand intersects licensed car object: '+obj.name)
            base=len(scene_vertices);scene_vertices.extend(v)
            scene_faces.extend(tuple(base+i for i in f) for f in t);face_owners.extend([obj.name]*len(t))
        finally:evaluated.to_mesh_clear()
    if not cars:raise RuntimeError('R07 whole-car check found no licensed vehicle geometry')
    others=BVHTree.FromPolygons(scene_vertices,scene_faces,all_triangles=True)
    inverse_hand=_matrix(list(drawing.groups[hand]['rigid_source_art_transform'])).inverted()
    cuff=next(r for r in records if r['object'].get('shape_label')=='S16 narrow cuff at panel palm'
              and r['object'].get('shape_role')=='flat authored fill')
    source_cuff=BVHTree.FromPolygons([inverse_hand@v for v in cuff['vertices']],cuff['triangles'],all_triangles=True)
    covered_wrist=[]
    for p in camera_samples:
        direction=p-origin;distance=direction.length;direction.normalize()
        hit,_,face,depth=others.ray_cast(origin,direction,distance+.01)
        if hit is not None and depth<distance-.00005:
            other=scene.objects[face_owners[face]];source=inverse_hand@p
            direction_source=source-origin;source_distance=direction_source.length;direction_source.normalize()
            cuff_hit,_,_,cuff_distance=source_cuff.ray_cast(origin,direction_source)
            # Only source skin already covered by the exact original native
            # cuff may be covered by its own forearm at the new rigid seam.
            # A car, finger, exposed palm or any new cuff overlap still fails.
            if (other.parent==drawing.groups['raised_forearm'] and cuff_hit is not None
                    and cuff_distance<=source_distance+.0001):
                covered_wrist.append({'occluder':other.name,'source_canvas':_canvas(scene,source),
                    'actual_canvas':_canvas(scene,p),'already_covered_by_original_native_cuff':True})
            else:
                raise RuntimeError('R07 native hand occlusion: '+json.dumps({'object':other.name,
                    'label':other.get('shape_label'),'actual_hand_canvas':_canvas(scene,p),
                    'source_hand_canvas':_canvas(scene,source),'depth_gap_m':distance-depth}))
    return {'all_render_visible_geometry_objects_checked':len(checked),'licensed_car_objects_checked':len(cars),
        'licensed_car_objects':cars,'native_hand_all_car_triangle_intersections':0,
        'camera_samples_checked':len(camera_samples),'unexplained_or_car_occlusions':0,
        'source_cuff_region_covered_by_own_forearm':covered_wrist,
        'actual_rearticulated_sleeve_and_cloth_included':True,
        'geometry_ordering_only_native_material_and_contact_appearance_review_pending':True}


def _adapt_readable_panel_contact(scene,drawing,spec,binding):
    """Retain a readable rigid hand; only its real outer edge presses the car.

    The seven authored visible-skin landmarks are not seven pressure pads.
    The real panel constrains collision and the outside little-finger edge,
    while the open hand keeps a source-readable 3D support plane. No vertex
    is projected independently, and no source drawing is stretched.
    """
    import bpy
    from mathutils import Matrix,Vector
    from mathutils.bvhtree import BVHTree
    from .production_r03 import _surface_mesh,_surface_hit
    from .native_candidate import _point
    configuration=spec['articulated_panel_contact'];policy=configuration['readable_rigid_hand']
    placement=spec['measured_placement'];layers=configuration['source_joint_layers']
    upper=configuration['upper_arm_group'];forearm=configuration['forearm_group'];hand=configuration['hand_group']
    canvas=lambda key:_point(configuration[key],placement)
    point=lambda key,group,layer:_source_world(drawing,canvas(key),group,layer)
    bpy.context.view_layer.update();_SURFACES.clear()
    source_s=point('shoulder_canvas',upper,layers['shoulder'])
    source_e=point('elbow_canvas',upper,layers['elbow'])
    source_fe=point('elbow_canvas',forearm,layers['forearm_elbow'])
    source_fw=point('wrist_canvas',forearm,layers['wrist'])
    source_w=source_e+(source_fw-source_fe)
    source_joints={'shoulder':source_s,'elbow':source_e,'forearm_elbow':source_fe,'forearm_wrist':source_fw}
    source_p=point('palm_pivot_canvas',hand,30.)
    source_samples={name:_source_world(drawing,_point(value,placement),hand,30.)
                    for name,value in configuration['required_surface_samples_canvas'].items()}
    source_samples['wrist']=point('wrist_canvas',hand,30.)
    panel=_surface_mesh(scene,configuration['surface'])
    owner=scene.objects.get(configuration['surface']['owner_root'])
    if owner is None or max(abs(float(v)-1.) for v in owner.matrix_world.to_scale())>1e-6:
        raise RuntimeError('Readable hand needs the unchanged metric vehicle')
    axis=(owner.matrix_world.to_3x3()@Vector((0.,0.,1.))).normalized()
    outward=(owner.matrix_world.to_3x3()@Vector((1.,0.,0.))).normalized()
    rotation=Matrix.Rotation(math.radians(policy['rotation_about_car_up_degrees']),4,axis)
    heel_support=_method_heel_support_r07(
        policy,spec['placement_evidence']['frame'],drawing.root.get('pose_diagnostic_only') is True)
    production_heel_admission=None
    if drawing.root.get('s16_r07_production_admission_json') is not None:
        from .s16_r07_production_admission_r08 import validate_drawing
        production_heel_admission=validate_drawing(drawing,spec['placement_evidence']['frame'],
                                                   policy['method_heel_support_r07'])
        heel_support=policy['method_heel_support_r07']
    contact_placement=heel_support or _method_contact_placement_r06(
        policy,spec['placement_evidence']['frame'],drawing.root.get('pose_diagnostic_only') is True)
    if contact_placement:
        from mathutils import Euler
        values=contact_placement['translation_car_local_m']+contact_placement['rotation_euler_car_xyz_degrees']
        if len(values)!=6 or any(not math.isfinite(v) for v in values):
            raise ValueError('Rigid contact placement requires six finite translation/rotation values')
        if not heel_support and set(contact_placement['pressure_pads_canvas'])!={'palm_heel','middle_pad','little_pad'}:
            raise ValueError('Rigid contact placement requires its three explicit actual skin pads')
        local_offset=Vector(contact_placement['translation_car_local_m'])
        if local_offset.length>contact_placement['maximum_translation_m']:
            raise RuntimeError('Source contact placement exceeds its explicit rigid offset bound')
        car_basis=owner.matrix_world.to_3x3().normalized()
        local_rotation=Euler(tuple(math.radians(v) for v in contact_placement['rotation_euler_car_xyz_degrees']),'XYZ').to_matrix()
        rotation=(car_basis@local_rotation@car_basis.transposed()).to_4x4()
        initial=Matrix.Translation(source_p+car_basis@local_offset)@rotation@Matrix.Translation(-source_p)
    else:
        initial=Matrix.Translation(source_p)@rotation@Matrix.Translation(-source_p)
    records=_readable_hand_geometry(scene,drawing,hand)
    pool=[initial@p for row in records for p in row['vertices']+row['centres']]
    shift=0.;fit_steps=0
    for fit_steps in range(8):
        offset=outward*shift
        closest=min((_nearest(scene,panel.name,p+offset)[:2]+(p+offset,) for p in pool),
                    key=lambda row:(row[2]-row[0]).dot(row[1]))
        surface,normal,actual=closest;gap=float((actual-surface).dot(normal))
        error=policy['target_geometry_clearance_m']-gap
        if abs(error)<2e-6:break
        alignment=float(normal.dot(outward))
        if alignment<.25:raise RuntimeError('Readable hand contact left the declared outer rear-corner patch')
        shift+=error/alignment
        if abs(shift)>policy['maximum_outward_translation_m']:
            raise RuntimeError('Readable hand collision correction exceeds the bounded placement')
    else:raise RuntimeError('Readable hand did not converge to a positive native clearance')
    if contact_placement and (car_basis@local_offset+outward*shift).length>contact_placement['maximum_translation_m']:
        raise RuntimeError('Fitted rigid contact placement exceeds its total translation bound')
    rigid=Matrix.Translation(outward*shift)@initial
    if abs(rigid.to_3x3().determinant()-1.)>1e-5:
        raise RuntimeError('Readable hand transform is not a proper rigid motion')
    readability=(_readability_r07(scene,drawing,hand,placement,records,rigid,heel_support)
                 if heel_support else None)
    adapted={name:rigid@p for name,p in source_samples.items()}
    observed={name:_canvas(scene,p) for name,p in adapted.items()}
    original={name:_canvas(scene,p) for name,p in source_samples.items()}
    spacing=math.dist(observed['index_pad'],observed['middle_pad'])
    source_spacing=math.dist(original['index_pad'],original['middle_pad'])
    if spacing/source_spacing<policy['minimum_index_middle_projected_spacing_fraction']:
        raise RuntimeError('Native hand loses the source-readable open-finger spacing')
    maximum_deviation=max(math.dist(observed[name],original[name]) for name in observed)
    solve=solve_two_link(source_s,source_e,source_w,adapted['wrist'])
    if not solve['reachable']:raise RuntimeError('Readable source hand is outside the fixed-length arm reach')
    elbow=Vector(solve['elbow']);wrist=Vector(solve['wrist'])
    elbow_deviation=math.dist(_canvas(scene,elbow),canvas('elbow_canvas'))
    wrist_deviation=math.dist(observed['wrist'],canvas('wrist_canvas'))
    if (elbow_deviation>configuration['maximum_elbow_displacement_canvas']
            or wrist_deviation>configuration['maximum_wrist_displacement_canvas']
            or maximum_deviation>configuration['maximum_required_hand_displacement_canvas']):
        raise RuntimeError('Readable native hand exceeds bounded source placement')
    if heel_support and (wrist_deviation>heel_support['maximum_wrist_displacement_canvas']
            or elbow_deviation>heel_support['maximum_elbow_displacement_canvas']
            or maximum_deviation>heel_support['maximum_required_hand_displacement_canvas']):
        raise RuntimeError('R07 heel support exceeds its stricter source pose displacement bounds')
    protected={name:_flat(group.matrix_world) for name,group in drawing.groups.items()
               if name not in (upper,forearm,hand)}
    upper_rotation=(source_e-source_s).rotation_difference(elbow-source_s).to_matrix().to_4x4()
    lower_rotation=(source_fw-source_fe).rotation_difference(wrist-elbow).to_matrix().to_4x4()
    _rigid_group(drawing,upper,Matrix.Translation(source_s)@upper_rotation@Matrix.Translation(-source_s))
    _rigid_group(drawing,forearm,Matrix.Translation(elbow)@lower_rotation@Matrix.Translation(-source_fe))
    _rigid_group(drawing,hand,rigid)
    drawing.groups[hand]['rigid_source_art_transform_kind']='SOURCE_READABLE_RIGID_OPEN_HAND'
    bpy.context.view_layer.update()
    heel_volume=None;heel_camera_samples=[]
    if heel_support:
        heel_volume,heel_camera_samples=_heel_volume_r07(scene,drawing,hand,panel,placement,heel_support)
    evaluated=_readable_hand_geometry(scene,drawing,hand)
    _,body_bvh,body_world,body_inverse=_surface(scene,panel.name)
    geometry=[];pressure_candidates=[];all_vertices=[];all_faces=[]
    for row in evaluated:
        samples=row['vertices']+row['centres'];gaps=[]
        for index,p in enumerate(samples):
            hit,normal,polygon,distance=_nearest(scene,panel.name,p)
            gap=float((p-hit).dot(normal));gaps.append(gap)
            if (row['object'].get('shape_label')=='S16 open panel palm rounded fingers'
                    and row['object'].get('shape_role')=='flat authored fill' and index<len(row['vertices'])):
                source=rigid.inverted()@p;source_canvas=_canvas(scene,source)
                x0,y0,x1,y1=policy['pressure_edge_source_canvas_bounds']
                lo=_point((x0,y0),placement);hi=_point((x1,y1),placement)
                if min(lo[0],hi[0])<=source_canvas[0]<=max(lo[0],hi[0]) and min(lo[1],hi[1])<=source_canvas[1]<=max(lo[1],hi[1]):
                    pressure_candidates.append({'hand_world_m':list(p),'surface_world_m':list(hit),
                        'surface_normal_world':list(normal),'surface_polygon':polygon,'clearance_m':gap,
                        'nearest_distance_m':distance,'source_canvas':source_canvas,'actual_canvas':_canvas(scene,p),
                        'native_hand_object':row['object'].name,'native_hand_vertex':index})
        if min(gaps)<policy['minimum_geometry_clearance_m']:
            raise RuntimeError('Actual readable hand or cuff penetrates the panel')
        if max(gaps)>policy['maximum_visible_noncontact_skin_gap_m']:
            raise RuntimeError('Actual readable hand exceeds the permitted noncontact extent')
        base=len(all_vertices);all_vertices.extend(body_inverse@p for p in row['vertices'])
        all_faces.extend(tuple(base+i for i in t) for t in row['triangles'])
        geometry.append({'object':row['object'].name,'vertex_count':len(row['vertices']),
            'triangle_count':len(row['triangles']),'vertices_and_triangle_centres_checked':True,
            'signed_clearance_range_m':[min(gaps),max(gaps)]})
    hand_bvh=BVHTree.FromPolygons(all_vertices,all_faces,all_triangles=True)
    overlap=hand_bvh.overlap(body_bvh)
    if overlap:raise RuntimeError('Actual readable hand triangles intersect the native vehicle')
    if not pressure_candidates:raise RuntimeError('Readable hand has no actual little-side pressure-edge geometry')
    pressure=min(pressure_candidates,key=lambda row:row['nearest_distance_m'])
    if not heel_support and not policy['minimum_geometry_clearance_m']<=pressure['nearest_distance_m']<=policy['maximum_pressure_edge_gap_m']:
        raise RuntimeError('Actual readable hand edge does not meet the rear corner')
    try:
        ray_hit=_surface_hit(scene,configuration['surface'],pressure['actual_canvas'])
        pressure['camera_ray_has_panel_backing']=True
        pressure['camera_ray_polygon']=ray_hit['polygon']
    except RuntimeError:
        # An actual contact at the silhouette can have an uncovered camera
        # ray across its finite positive gap. Never relabel that as a hit.
        pressure['camera_ray_has_panel_backing']=False
    pressure_pads=[]
    if contact_placement and not heel_support:
        from .contact_planes_r02 import _canvas_ray
        skin=next((r for r in evaluated if r['object'].get('shape_label')=='S16 open panel palm rounded fingers'
                   and r['object'].get('shape_role')=='flat authored fill'),None)
        if skin is None:raise RuntimeError('Declared heel and finger contacts require actual evaluated skin')
        skin_bvh=BVHTree.FromPolygons(skin['vertices'],skin['triangles'],all_triangles=True)
        camera_origin=scene.camera.matrix_world.translation
        for name,source_canvas in contact_placement['pressure_pads_canvas'].items():
            # The bound source point already includes its retained rigid
            # group transform; applying the matrix again would move it twice.
            placed_pad=_source_world(drawing,_point(source_canvas,placement),hand,30.)
            pad_canvas=_canvas(scene,placed_pad)
            ray=_canvas_ray(scene,pad_canvas).normalized()
            actual,_,hand_triangle,hand_distance=skin_bvh.ray_cast(camera_origin,ray)
            if actual is None:raise RuntimeError('Declared pressure pad misses the evaluated native skin: '+name)
            hit,normal,polygon,distance=_nearest(scene,panel.name,actual)
            gap=float((actual-hit).dot(normal))
            if (gap<policy['minimum_geometry_clearance_m']
                    or distance>policy['maximum_pressure_edge_gap_m']):
                raise RuntimeError('Declared actual heel/finger pad is not in bounded contact: '+name+' '+str(distance))
            backing=_surface_hit(scene,configuration['surface'],pad_canvas)
            if (backing['point']-camera_origin).length<=hand_distance:
                raise RuntimeError('Declared pressure skin is hidden behind the native panel: '+name)
            pressure_pads.append({'name':name,'source_canvas':_point(source_canvas,placement),
                'actual_canvas':pad_canvas,'actual_hand_world_m':list(actual),
                'native_hand_object':skin['object'].name,'actual_skin_triangle':int(hand_triangle),
                'surface_world_m':list(hit),'surface_normal_world':list(normal),
                'surface_polygon':polygon,'nearest_distance_m':distance,'signed_clearance_m':gap,
                'camera_ray_has_panel_backing':True,'camera_ray_panel_polygon':backing['polygon'],
                'contact_visual_pass':False})
    bridge=_elbow_cloth_bridge(scene,drawing,configuration,placement)
    bpy.context.view_layer.update()
    if any(_flat(drawing.groups[name].matrix_world)!=matrix for name,matrix in protected.items()):
        raise RuntimeError('Readable hand adaptation moved a protected source group')
    rigid_arm=_verify_rigid_arm(drawing,configuration,placement,source_joints,adapted['wrist'])
    wrist_cloth_finish=None
    if heel_support:
        from .seated_wrist_cloth_r07 import finish_wrist
        wrist_cloth_finish=finish_wrist(scene,drawing,configuration,placement,
                                        production_admission=production_heel_admission)
    full_scene=(_whole_scene_hand_r07(scene,drawing,hand,owner,evaluated,heel_camera_samples)
                if heel_support else None)
    receipt={'schema':('CAR_S16_CONTINUOUS_HEEL_SUPPORT_R07' if heel_support else
                       'CAR_S16_HEEL_AND_FINGER_CONTACT_PLACEMENT_R06' if contact_placement else 'CAR_S16_SOURCE_READABLE_RIGID_HAND_R05'),
        'handled_contact_groups':[hand],'source_frame':spec['placement_evidence']['frame'],
        'source_reference_frame':spec['reference_frame'],'licensed_panel':panel.name,
        'two_link_solution':solve,'actual_rigid_arm_joint_witness':rigid_arm,
        'source_screen_deviation_canvas':{'wrist':wrist_deviation,'elbow':elbow_deviation,
                                         'maximum_hand_point':maximum_deviation},
        'actual_pressure_edge_contact':pressure,'actual_pressure_edge_contact_count':1,
        'visible_skin_landmarks_counted_as_pressure_contacts':False,
        'source_visible_skin_landmarks':{name:{'source_canvas':original[name],'actual_canvas':observed[name],
            'world_m':list(adapted[name]),'surface_contact_claimed':False} for name in observed},
        'source_index_middle_spacing_canvas':source_spacing,'actual_index_middle_spacing_canvas':spacing,
        'index_middle_spacing_fraction':spacing/source_spacing,
        'proper_rigid_palm_transform':_flat(rigid),'car_outward_translation_m':shift,'fit_iterations':fit_steps+1,
        'evaluated_hand_geometry':geometry,'native_hand_body_triangle_intersections':len(overlap),
        'continuous_elbow_cloth':bridge,'upper_and_lower_arm_stretch_applied':False,
        'hand_stretch_or_vertex_surface_projection_applied':False,
        'source_head_torso_and_free_arm_transforms_unchanged':True,
        'environment_camera_and_geometry_changed':False,'source_palette_changed':False,
        'source_metric_anatomy_recovered':False,'contact_visual_pass':False,
        'native_visual_pass':False,'native_motion_pass':False}
    if contact_placement:
        receipt['declared_rigid_contact_placement']=contact_placement
        if not heel_support:receipt['actual_heel_and_finger_pressure_pads']=pressure_pads
        receipt['diagnostic_research_only']=production_heel_admission is None
        if production_heel_admission:
            receipt['explicit_production_admission']=production_heel_admission
        receipt['production_activation_implied']=False
    if heel_support:
        receipt['actual_outer_edge_proximity_not_claimed_contact']=receipt.pop('actual_pressure_edge_contact')
        receipt['actual_pressure_edge_contact_count']=0
        receipt['actual_palm_heel_contact_count']=1
        receipt['continuous_native_heel_support']=heel_volume
        receipt['projected_readability']=readability
        receipt['full_scene_geometry_witness']=full_scene
        receipt['continuous_native_wrist_cloth']=wrist_cloth_finish
        receipt['hand_stretch_or_vertex_surface_projection_applied']=True
        receipt['source_front_hand_stretch_or_projection_applied']=False
        receipt['new_native_heel_underside_conformed']=True
    drawing.root['seated_panel_articulation_json']=json.dumps(receipt,sort_keys=True)
    return receipt

def adapt_panel_contact(scene,drawing,spec,binding):
    """Return a numeric contact candidate; never awards visual/motion QA.

    Call only after seated_actor_plane_r03.bind. Skip the ordinary tangent
    rebind for handled_contact_groups, or it would discard this adaptation.
    """
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native arm/contact adaptation executes only in GitHub Blender')
    import bpy
    from mathutils import Matrix,Vector
    from .production_r03 import _surface_mesh,_surface_hit
    from .native_candidate import _point
    configuration=spec.get('articulated_panel_contact')
    if not configuration:raise ValueError('Missing explicit S16 native articulation contract')
    if configuration.get('readable_rigid_hand'):
        return _adapt_readable_panel_contact(scene,drawing,spec,binding)
    bpy.context.view_layer.update()
    # One adaptation owns one evaluated immutable panel snapshot. Avoid stale
    # cache reuse when a later same-process scene reuses native pointers.
    _SURFACES.clear()
    upper=configuration['upper_arm_group'];forearm=configuration['forearm_group'];hand=configuration['hand_group']
    if any(name not in drawing.groups for name in (upper,forearm,hand)):
        raise RuntimeError('Source sleeve was not separated into the two required rigid segments')
    placement=spec['measured_placement'];canvas=lambda key:_point(configuration[key],placement)
    layers=configuration['source_joint_layers']
    source_s=_source_world(drawing,canvas('shoulder_canvas'),upper,layers['shoulder'])
    source_e=_source_world(drawing,canvas('elbow_canvas'),upper,layers['elbow'])
    source_fe=_source_world(drawing,canvas('elbow_canvas'),forearm,layers['forearm_elbow'])
    source_fw=_source_world(drawing,canvas('wrist_canvas'),forearm,layers['wrist'])
    # Separate visual layers have slightly different perspective depths.
    # Transfer the measured forearm vector to the shared elbow for IK;
    # the actual forearm is subsequently pivoted from its own native elbow.
    source_w=source_e+(source_fw-source_fe)
    source_joints={'shoulder':source_s,'elbow':source_e,
                   'forearm_elbow':source_fe,'forearm_wrist':source_fw}
    source_p=_source_world(drawing,canvas('palm_pivot_canvas'),hand,30.)
    mesh=_surface_mesh(scene,configuration['surface'])
    owner=scene.objects.get(configuration['surface']['owner_root'])
    if owner is None:raise RuntimeError('S16 native carrier is missing')
    if max(abs(float(v)-1.) for v in owner.matrix_world.to_scale())>1e-6:
        raise RuntimeError('S16 panel recipe requires the unchanged metric licensed vehicle')
    source_basis=drawing.groups[hand].matrix_world.to_3x3().normalized()
    target_basis=owner.matrix_world.to_3x3()@Matrix(RECIPE['target_basis_car_local'])
    rotation=target_basis@source_basis.transposed()
    if abs(rotation.determinant()-1.)>1e-5:
        raise RuntimeError('Panel adaptation would scale or reflect the source palm')
    target_p=owner.matrix_world@Vector(RECIPE['target_origin_car_local_m'])
    rigid=Matrix.Translation(target_p)@rotation.to_4x4()@Matrix.Translation(-source_p)
    normal=target_basis.col[2].normalized()
    source_samples={name:_source_world(drawing,_point(point,placement),hand,30.)
                    for name,point in configuration['required_surface_samples_canvas'].items()}
    joint_targets={}
    for name,point in configuration['virtual_joint_targets_canvas'].items():
        source_samples[name]=_source_world(drawing,_point(point,placement),hand,30.)
        target,record=_conform(scene,mesh.name,rigid@source_samples[name],normal,RECIPE['normal_clearance_m'],
                              RECIPE['maximum_local_hand_surface_deformation_m'])
        record.update(name=name,source_canvas=_point(point,placement),actual_canvas=_canvas(scene,target),
                      target_world_m=list(target),surface_contact_claimed=False,
                      purpose='VIRTUAL_WRIST_IK_AND_SEAM_TARGET_NOT_A_PRESSURE_PAD')
        joint_targets[name]=record
    samples={};adapted={name:Vector(row['target_world_m'])for name,row in joint_targets.items()}
    for name in configuration['required_surface_samples_canvas']:
        world=source_samples[name]
        target,record=_conform(scene,mesh.name,rigid@world,normal,RECIPE['normal_clearance_m'],
                              RECIPE['maximum_local_hand_surface_deformation_m'])
        observed=_canvas(scene,target);source_canvas=_point(configuration['required_surface_samples_canvas'][name],placement)
        # A second camera ray independently proves the panel is behind each
        # required actual pad. Nearest-surface success alone is insufficient.
        try:
            ray_hit=_surface_hit(scene,configuration['surface'],observed)
        except RuntimeError as error:
            detail={'sample':name,'actual_canvas':observed,'source_canvas':source_canvas,
                    'actual_hand_world_m':list(target),'rigid_hand_world_m':record['rigid_hand_world_m'],
                    'nearest_surface_world_m':record['surface_world_m'],
                    'nearest_surface_polygon':record['surface_polygon'],
                    'camera_matrix_world':_flat(scene.camera.matrix_world),
                    'panel_owner_matrix_world':_flat(owner.matrix_world)}
            raise RuntimeError('Required S16 panel ray misses; nearest proximity is insufficient: '+json.dumps(detail,sort_keys=True)) from error
        ray_gap=float((target-ray_hit['point']).dot(ray_hit['normal']))
        if not RECIPE['minimum_required_normal_clearance_m']<=ray_gap<=RECIPE['maximum_required_normal_clearance_m']:
            raise RuntimeError('Required panel pad has an invalid actual-ray gap: '+name+' '+str(ray_gap))
        record.update({'name':name,'actual_canvas':observed,'source_canvas':source_canvas,
                       'source_deviation_canvas':math.dist(observed,source_canvas),
                       'independent_camera_ray_triangle':ray_hit['polygon'],
                       'independent_camera_ray_surface_world_m':list(ray_hit['point']),
                       'independent_camera_ray_normal_gap_m':ray_gap})
        record['surface_descriptor']=dict(configuration['surface'])
        samples[name]=record;adapted[name]=target
    pairs=(('wrist','palm'),('palm','thumb_pad'),('palm','index_pad'),('palm','middle_pad'),
           ('palm','ring_pad'),('palm','little_pad'),('index_pad','middle_pad'),('middle_pad','ring_pad'))
    hand_lengths=[]
    for a,b in pairs:
        old=(source_samples[a]-source_samples[b]).length;new=(adapted[a]-adapted[b]).length;ratio=new/old
        if abs(ratio-1.)>RECIPE['maximum_hand_axis_length_fraction_change']:
            raise RuntimeError('Bounded panel conformance changes a hand axis excessively: '+a+'/'+b)
        hand_lengths.append({'from':a,'to':b,'source_length_m':old,'actual_length_m':new,'ratio':ratio})
    solve=solve_two_link(source_s,source_e,source_w,adapted['wrist'])
    if not solve['reachable']:
        raise RuntimeError('S16 source-length arm cannot reach the actual panel: '+json.dumps(solve,sort_keys=True))
    elbow=Vector(solve['elbow']);wrist=Vector(solve['wrist'])
    elbow_deviation=math.dist(_canvas(scene,elbow),canvas('elbow_canvas'))
    wrist_deviation=math.dist(_canvas(scene,wrist),canvas('wrist_canvas'))
    maximum_hand_deviation=max(r['source_deviation_canvas'] for r in samples.values())
    if (elbow_deviation>configuration['maximum_elbow_displacement_canvas']
            or wrist_deviation>configuration['maximum_wrist_displacement_canvas']
            or maximum_hand_deviation>configuration['maximum_required_hand_displacement_canvas']):
        raise RuntimeError('Native panel adaptation exceeds its source screen-deviation bounds')
    records=_prepare_hand_meshes(scene,drawing,hand,rigid,normal,mesh.name,RECIPE,
                                 configuration['noncontact_rigid_wrist_cloth_shapes'])
    upper_rotation=(source_e-source_s).rotation_difference(elbow-source_s).to_matrix().to_4x4()
    lower_rotation=(source_fw-source_fe).rotation_difference(wrist-elbow).to_matrix().to_4x4()
    upper_delta=Matrix.Translation(source_s)@upper_rotation@Matrix.Translation(-source_s)
    forearm_delta=Matrix.Translation(elbow)@lower_rotation@Matrix.Translation(-source_fe)
    protected={name:_flat(group.matrix_world) for name,group in drawing.groups.items()
               if name not in (upper,forearm,hand)}
    _rigid_group(drawing,upper,upper_delta);_rigid_group(drawing,forearm,forearm_delta)
    group=drawing.groups[hand];replacements={};mesh_receipts=[]
    for record in records:
        source=record['source'];data=record['mesh']
        obj=bpy.data.objects.new(source.name+' surface fit',data);drawing.scene.collection.objects.link(obj)
        obj.parent=group;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
        _copy_flags(source,obj)
        obj['native_surface_conformed_hand']=True;obj['retained_native_curve_source']=source.name
        # BC309 proved that globally viewport-disabled provenance curves lose
        # their evaluated matrix_world after reopen, while their authored
        # basis/parent transforms remain intact. Keep dependency evaluation
        # enabled and show only wire provenance in the viewport. The curves
        # stay excluded from every rendered view by hide_render=True.
        source.hide_render=True;source.hide_viewport=False;source.display_type='WIRE'
        source['retained_authored_curve_provenance_only']=True
        source['provenance_evaluation_policy']='RENDER_HIDDEN_VIEWPORT_EVALUATED_WIRE'
        if not source.hide_render or source.hide_viewport:
            raise RuntimeError('Source provenance must be render-hidden and dependency-evaluated')
        replacements[source]=obj
        mesh_receipts.append({'source_curve':source.name,'native_surface_mesh':obj.name,
            'evaluated_vertex_count':len(data.vertices),'native_triangle_count':len(data.polygons),
            'maximum_local_surface_conformance_m':max(r['local_conformance_m'] for r in record['vertex_witness']),
            'minimum_vertex_normal_clearance_m':min(r['signed_normal_clearance_m'] for r in record['vertex_witness']),
            'maximum_vertex_normal_clearance_m':max(r['signed_normal_clearance_m'] for r in record['vertex_witness']),
            'source_curve_retained_hidden':True,
            'source_curve_hide_render':bool(source.hide_render),
            'source_curve_hide_viewport':bool(source.hide_viewport),
            'source_curve_viewport_display':source.display_type,
            'source_curve_retained_for_strict_reopen_signature':True,
            'surface_layer_clearance_m':record['layer_clearance_m'],
            'maximum_source_tessellation_edge_m':record['maximum_source_tessellation_edge_m'],
            'minimum_source_fill_normal_alignment':record['minimum_source_fill_normal_alignment'],
            'maximum_tangent_displacement_m':record['maximum_tangent_displacement_m'],
            'inverted_fill_triangles':0 if source.get('shape_role')!='ink stroke' else None})
    drawing.layers[:]=[replacements.get(obj,obj) for obj in drawing.layers]
    group['surface_conform_native_object']=mesh.name;group['surface_conform_rigid_matrix']=_flat(rigid)
    group['surface_conform_normal_world']=list(normal);group['surface_conform_clearance_m']=RECIPE['normal_clearance_m']
    group['surface_conform_maximum_m']=RECIPE['maximum_local_hand_surface_deformation_m']
    # Cuff cloth is not a panel-pressure pad. It keeps the same proper rigid
    # hand/wrist rotation, translated to the shared IK wrist endpoint. A pure
    # forearm-plane continuation was rejected for actual panel intersections.
    from .rigid_wrist_cloth_r04 import bind_rigid_wrist_cloth
    cuff_delta=Matrix.Translation(wrist)@rotation.to_4x4()@Matrix.Translation(-source_samples['wrist'])
    rigid_cuff=bind_rigid_wrist_cloth(scene,drawing,configuration,cuff_delta,mesh.name,source_samples['wrist'],wrist)
    bpy.context.view_layer.update()
    if any(_flat(drawing.groups[name].matrix_world)!=matrix for name,matrix in protected.items()):
        raise RuntimeError('Arm adaptation moved a protected head/torso/source group')
    evaluated_hand=_verify_evaluated_hand(scene,list(replacements.values()),mesh.name,samples,RECIPE)
    rigid_arm=_verify_rigid_arm(drawing,configuration,placement,source_joints,adapted['wrist'])
    receipt={'schema':'CAR_S16_BOUNDED_NATIVE_PANEL_ARTICULATION_R04',
        'handled_contact_groups':[hand],'source_reference_frame':spec['reference_frame'],
        'source_frame':spec['placement_evidence']['frame'],'licensed_panel':mesh.name,
        'recipe_asset_sha256':RECIPE['asset_sha256'],'panel_recipe_car_local_m':RECIPE['target_origin_car_local_m'],
        'panel_recipe_revision':RECIPE.get('revision','INITIAL_R04'),
        'two_link_solution':solve,'source_arm_lengths_inferred_from_grounded_art_plane':True,
        'source_metric_anatomy_recovered':False,'upper_and_lower_arm_stretch_applied':False,
        'source_screen_deviation_canvas':{'wrist':wrist_deviation,'elbow':elbow_deviation,
                                         'maximum_required_hand_point':maximum_hand_deviation},
        'required_surface_samples':samples,'all_required_samples_hit_actual_native_panel':True,
        'virtual_joint_targets_not_contact_claims':joint_targets,'required_true_contact_pad_count':len(samples),
        'noncontact_rigid_wrist_cloth_witness':rigid_cuff,
        'cuff_and_virtual_wrist_counted_as_pressure_contacts':False,
        'hand_axis_length_checks':hand_lengths,'hand_meshes':mesh_receipts,
        'evaluated_hand_geometry_witness':evaluated_hand,'actual_rigid_arm_joint_witness':rigid_arm,
        'source_palm_first_moved_rigidly':True,'deep_screen_preserving_hand_wrap_used':False,
        'surface_mapping':'CONTACT_SKIN_FIXED_NORMAL_WITH_NONCONTACT_RIGID_WRIST_CLOTH',
        'pressure_pad_normal_ray_fallback_used':False,
        'original_fill_triangle_orientation_guard_retained':True,
        'source_head_torso_and_free_arm_transforms_unchanged':True,
        'environment_camera_and_geometry_changed':False,'source_palette_changed':False,
        'actual_hand_render_and_wrist_seam_review_pending':True,
        'full_arm_collision_and_shadow_review_pending':True,
        'contact_visual_pass':False,'native_visual_pass':False,'native_motion_pass':False}
    drawing.root['seated_panel_articulation_json']=json.dumps(receipt,sort_keys=True)
    return receipt

