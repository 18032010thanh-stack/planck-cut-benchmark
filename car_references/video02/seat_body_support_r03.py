"""Keep the existing layered trousers ahead of their actual bucket cushion.

This is explicit2.5D support, with source contours and the native seat unchanged.
The old three torso rays do not sample a bucket seat's projecting thigh bolster.
"""
def apply(scene,drawing,seat,depth):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    camera=scene.camera;deps=bpy.context.evaluated_depsgraph_get()
    inverse=camera.matrix_world.inverted();origin=camera.matrix_world.translation
    corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(v.x/-v.z for v in corners),max(v.x/-v.z for v in corners)
    ymin,ymax=min(v.y/-v.z for v in corners),max(v.y/-v.z for v in corners)
    def bvh(objects):
        vertices=[];faces=[]
        for obj in objects:
            ev=obj.evaluated_get(deps);mesh=ev.to_mesh()
            if mesh is None:continue
            start=len(vertices);vertices.extend(ev.matrix_world@v.co for v in mesh.vertices)
            faces.extend(tuple(start+i for i in p.vertices)for p in mesh.polygons)
            ev.to_mesh_clear()
        return BVHTree.FromPolygons(vertices,faces,all_triangles=False),vertices
    legs=[o for o in drawing.layers if o.get('v02_actor_part')=='legs']
    seat_objects=[o for o in seat.children_recursive if o.type=='MESH'and not o.hide_render]
    leg_tree,vertices=bvh(legs);seat_tree,_=bvh(seat_objects)
    support=[];checked=0;old_occluded=0
    for y in range(730,960,3):
        for x in range(200,430,3):
            direction=(camera.matrix_world.to_3x3()@Vector((xmin+(xmax-xmin)*x/540,ymax-(ymax-ymin)*y/960,-1))).normalized()
            p,_,_,distance=leg_tree.ray_cast(origin,direction)
            if p is None:continue
            checked+=1
            q,_,face,seat_distance=seat_tree.ray_cast(origin,direction)
            if q is None:continue
            if seat_distance<distance:old_occluded+=1
            support.append({'canvas':[x,y],'camera_depth_m':-(inverse@q).z,'seat_polygon':int(face)})
    if not support:raise ValueError('Actual native seat has no support under the source trousers')
    nearest=min(support,key=lambda x:x['camera_depth_m'])
    target=min(depth,nearest['camera_depth_m']-.015)
    if target<.07:raise ValueError('Actual seat is intersecting the source trouser camera rays')
    group=drawing.groups['legs'];ratio=target/depth
    group.location.x*=ratio;group.location.y*=ratio;group.location.z=depth-target
    group.scale=(ratio,ratio,ratio)
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    moved_tree,_=bvh(legs);bad=0
    for row in support:
        x,y=row['canvas'];direction=(camera.matrix_world.to_3x3()@Vector((xmin+(xmax-xmin)*x/540,ymax-(ymax-ymin)*y/960,-1))).normalized()
        p,_,_,d=moved_tree.ray_cast(origin,direction);q,_,_,sd=seat_tree.ray_cast(origin,direction)
        if p is not None and q is not None and sd<d-.00005:bad+=1
    if bad:raise ValueError('Native seat still obscures the authored trousers: '+str(bad))
    return {'schema':'V02_NATIVE_SEAT_TROUSER_SUPPORT_R03','source_projection_preserved':True,
        'original_body_depth_m':depth,'trouser_layer_depth_m':target,'native_seat_support':nearest,
        'source_silhouette_grid_points_checked':checked,'actual_seat_overlap_witness_count':len(support),
        'seat_before_trousers_before':old_occluded,'seat_before_trousers_after':bad,
        'seat_geometry_or_visibility_changed':False,'source_path_changed':False,
        'full3d_anatomy_claimed':False,'actual_image_pass':False}
