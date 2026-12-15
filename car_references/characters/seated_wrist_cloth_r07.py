"""Bounded terminal-cloth depth finish; no camera, hand or car change."""
def _refine_triangles(vertices,faces):
    """Split shared long edges conformingly; never retriangulate a new long diagonal."""
    def edge(a,b):return (min(a,b),max(a,b))
    for iteration in range(16):
        edges={edge(f[i],f[(i+1)%3]) for f in faces for i in range(3)
               if (vertices[f[i]]-vertices[f[(i+1)%3]]).length>.003}
        if not edges:return vertices,faces
        mids={}
        for a,b in sorted(edges):
            mids[(a,b)]=len(vertices);vertices.append((vertices[a]+vertices[b])*.5)
        refined=[]
        for face in faces:
            a,b,c=face;ms=[mids.get(edge(a,b)),mids.get(edge(b,c)),mids.get(edge(c,a))]
            count=sum(v is not None for v in ms)
            if count==0:refined.append(face)
            elif count==3:
                ab,bc,ca=ms;refined.extend([(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)])
            elif count==1:
                i=next(i for i,m in enumerate(ms) if m is not None)
                x,y,z=face[i],face[(i+1)%3],face[(i+2)%3];m=ms[i]
                refined.extend([(x,m,z),(m,y,z)])
            else:
                i=next(i for i,m in enumerate(ms) if m is None)
                # Unsplit edge is x-y; z is the shared vertex of the split pair.
                x,y,z=face[i],face[(i+1)%3],face[(i+2)%3]
                yz=ms[(i+1)%3];zx=ms[(i+2)%3]
                refined.append((zx,yz,z))
                if (vertices[x]-vertices[yz]).length_squared <= (vertices[y]-vertices[zx]).length_squared:
                    refined.extend([(x,y,yz),(x,yz,zx)])
                else:refined.extend([(x,y,zx),(y,yz,zx)])
        faces=refined
        if len(vertices)>75000:raise RuntimeError('Wrist cloth bounded refinement exceeded vertex budget')
    raise RuntimeError('Wrist cloth bounded refinement did not converge')

def finish_wrist(scene,drawing,configuration,placement,*,production_admission=None):
    import bpy,math
    from .seated_panel_articulation_r04 import _matrix,_canvas,_source_world,_flat,_copy_flags
    from mathutils import Matrix,Vector
    from mathutils.bvhtree import BVHTree
    from car_references.characters.native_candidate import _point
    if not 293<=scene.frame_current<=332:
        raise RuntimeError('R07 wrist cloth finish is restricted to the reviewed S16 interval')
    if drawing.root.get('pose_diagnostic_only') is True:
        if production_admission is not None:
            raise RuntimeError('Method wrist geometry cannot consume production admission')
    else:
        from .s16_r07_production_admission_r08 import validate_drawing
        verified=validate_drawing(drawing,scene.frame_current,
                                  configuration['readable_rigid_hand']['method_heel_support_r07'])
        if production_admission is None or production_admission!=verified:
            raise RuntimeError('Production wrist geometry needs its explicit reviewed admission')
    lower=configuration['forearm_group'];hand=configuration['hand_group']
    group=drawing.groups[lower]
    inverse_rigid=_matrix(list(group['rigid_source_art_transform'])).inverted()
    # The source pose scales uniformly during the held shot. Measure the
    # terminal cloth window in canonical source units, not raw F309 pixels,
    # so the same seam does not creep over the palm as the camera approaches.
    source_w=Vector(_point(configuration['wrist_canvas'],placement))
    source_e=Vector(_point(configuration['elbow_canvas'],placement))
    source_scale=float(placement['scale'])
    if not math.isfinite(source_scale) or source_scale<=0:
        raise ValueError('Wrist cloth requires the measured positive source scale')
    axis=(source_e-source_w).normalized()
    def longitudinal(world):
        source=Vector(_canvas(scene,inverse_rigid@world))
        return (source-source_w).dot(axis)/source_scale
    def point(canvas):return _source_world(drawing,_point(canvas,placement),hand,30.)
    p0,p1,p2=point((259.,529.)),point((280.,538.)),point((265.,522.))
    normal=(p1-p0).cross(p2-p0).normalized()
    origin=scene.camera.matrix_world.translation.copy()
    if normal.dot(origin-p0)<0:normal=-normal
    target_plane=p0-normal*.001
    source_objects=[o for o in drawing.layers if o.parent==group and not o.hide_render]
    matrices={o.name:_flat(o.matrix_world) for o in scene.objects}
    deps=bpy.context.evaluated_depsgraph_get();records=[];changed_world=[];changed_faces=[]
    for original in source_objects:
        ev=original.evaluated_get(deps);mesh=ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            old=[ev.matrix_world@v.co for v in mesh.vertices]
            faces=[tuple(t.vertices) for t in mesh.loop_triangles]
        finally:ev.to_mesh_clear()
        old,faces=_refine_triangles(old,faces)
        new=[];changed=[];errors=[];distances=[]
        for i,v in enumerate(old):
            t=max(0.,min(1.,(8.-longitudinal(v))/6.))
            weight=t*t*(3.-2.*t)
            ray=v-origin;den=normal.dot(ray)
            if abs(den)<1e-9:raise RuntimeError('Wrist cloth target plane is edge-on')
            parameter=normal.dot(target_plane-origin)/den
            if parameter<=0:raise RuntimeError('Wrist cloth target lies behind camera')
            q=(origin+ray*(1.+weight*(parameter-1.)) if weight>0 and parameter>1 else v.copy())
            distance=(q-v).length
            if distance>.05:raise RuntimeError('Terminal cloth depth finish exceeds its 50 mm bound')
            errors.append(math.dist(_canvas(scene,v),_canvas(scene,q)));distances.append(distance)
            if distance>1e-8:changed.append(i)
            new.append(q)
        if max(errors,default=0.)>.001:raise RuntimeError('Wrist cloth changed its projected contour')
        if not changed:continue
        inv=group.matrix_world.inverted()
        data=bpy.data.meshes.new(original.name+' R07 wrist cloth mesh')
        data.from_pydata([inv@q for q in new],[],faces)
        for material in original.data.materials:data.materials.append(material)
        data.update();data.calc_loop_triangles()
        obj=bpy.data.objects.new(original.name+' R07 wrist cloth',data);scene.collection.objects.link(obj)
        obj.parent=group;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
        _copy_flags(original,obj)
        obj['native_wrist_cloth_finish_r07']=True
        obj['retained_editable_source_object']=original.name
        obj['camera_projection_preserved']=True
        original.hide_render=True;original.hide_set(True)
        drawing.layers.append(obj)
        base=len(changed_world);changed_world.extend(new);modified=set(changed)
        changed_faces.extend(tuple(base+i for i in tri.vertices) for tri in data.loop_triangles
                             if any(i in modified for i in tri.vertices))
        records.append({'source':original.name,'replacement':obj.name,'shape_label':original.get('shape_label'),
            'vertices':len(new),'changed_vertices':len(changed),'maximum_displacement_m':max(distances),
            'max_projection_error_canvas':max(errors),'source_render_geometry_replaced_not_deleted':True})
    bpy.context.view_layer.update()
    if not records:raise RuntimeError('R07 wrist cloth finish changed no terminal sleeve geometry')
    if any(_flat(scene.objects[name].matrix_world)!=value for name,value in matrices.items()):
        raise RuntimeError('Wrist cloth finish moved an existing native transform')
    cloth=BVHTree.FromPolygons(changed_world,changed_faces,all_triangles=True)
    owner=scene.objects['V01_E46_ROOT'];checked=[]
    for obj in owner.children_recursive:
        if obj.hide_render or obj.type!='MESH':continue
        ev=obj.evaluated_get(deps);mesh=ev.to_mesh()
        try:
            mesh.calc_loop_triangles();vertices=[ev.matrix_world@v.co for v in mesh.vertices]
            faces=[tuple(t.vertices)for t in mesh.loop_triangles]
            car_tree=BVHTree.FromPolygons(vertices,faces,all_triangles=True) if faces else None
            overlaps=cloth.overlap(car_tree) if car_tree else []
            if overlaps:
                raise RuntimeError('Finished terminal sleeve intersects licensed car: '+obj.name)
            checked.append(obj.name)
        finally:ev.to_mesh_clear()
    return {'schema':'S16_TERMINAL_SLEEVE_NATIVE_DEPTH_FINISH_R07',
        'cloth_finish_only':True,'source_frame_range':[293,332],'frame':int(scene.frame_current),'records':records,
        'execution_scope':'PRODUCTION_ADMITTED' if production_admission else 'DIAGNOSTIC_METHOD',
        'production_admission_id':production_admission['admission_id'] if production_admission else None,
        'hand_plane_normal_world':list(normal),'target_behind_hand_plane_m':.001,
        'full_weight_longitudinal_canvas':2.,'zero_weight_longitudinal_canvas':8.,
        'longitudinal_space':'CANONICAL_SOURCE_CANVAS_UNITS_AFTER_MEASURED_SIMILARITY',
        'all_native_transform_matrices_unchanged':True,'hand_curves_or_fingers_changed':False,
        'licensed_car_meshes_checked':len(checked),'cloth_car_intersections':0,
        'no_visibility_guard_modified':True,'native_render_and_sleeve_visual_pass':False}
