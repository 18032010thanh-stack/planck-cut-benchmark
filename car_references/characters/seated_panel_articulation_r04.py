"""GitHub-native S16 arm IK and bounded palm conformance to real body geometry.

Head/torso stay fixed. Upper and lower arm groups move rigidly with exact
source-derived segment lengths. The palm is first rotated rigidly onto a
fixed licensed panel patch; a bounded fixed-normal projection then follows
its actual curvature without moving tangent coordinates. This avoids screen-preserving deep hand stretching.
Every required pad is measured independently against the evaluated body.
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
