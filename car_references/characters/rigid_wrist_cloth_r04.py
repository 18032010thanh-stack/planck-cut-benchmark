"""Native rigid wrist cloth, deliberately separate from surface-contact skin.

AX309 failed on a subdivided black cuff edge outside the palm. Cloth can
stand away from a panel and is not a contact pad. The cuff follows the
hand's proper rigid wrist rotation and the same IK endpoint, with zero
shape deformation. Native mesh collision, sampled visibility and source
deviation remain explicit fail-closed checks; there is no contact pass.
"""
from __future__ import annotations
import os,math

def bind_rigid_wrist_cloth(scene,drawing,configuration,delta,panel_mesh,source_wrist,target_wrist):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native wrist cloth binding executes only in GitHub Blender')
    import bpy
    from mathutils.bvhtree import BVHTree
    from .seated_panel_articulation_r04 import _surface,_nearest,_canvas,_flat
    from .contact_planes_r02 import _canvas_ray
    labels=configuration['noncontact_rigid_wrist_cloth_shapes']
    group=drawing.groups[configuration['hand_group']]
    objects=[o for o in drawing.layers if o.parent==group and o.get('shape_label')in labels]
    if len(objects)!=len(labels) or {o.get('shape_label')for o in objects}!=set(labels):
        raise RuntimeError('Explicit noncontact wrist cloth set is missing or ambiguous')
    rotation=delta.to_3x3();det=float(rotation.determinant())
    orth=max(abs(float(rotation.col[i].dot(rotation.col[j]))-(1. if i==j else 0.))for i in range(3)for j in range(3))
    if abs(det-1.)>2e-6 or orth>2e-6:
        raise RuntimeError('Rigid wrist cloth would scale, shear or reflect')
    panel,bvh,panel_world,panel_inverse=_surface(scene,panel_mesh)
    snapshots={};deps=bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        if obj.get('shape_role')!='flat authored fill' or float(obj.get('drawing_layer',-1))!=32.:
            raise RuntimeError('Noncontact cuff declaration no longer names its retained layer32 fill')
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles();world=evaluated.matrix_world.copy()
            snapshots[obj]={'world':obj.matrix_world.copy(),'points':[world@v.co for v in mesh.vertices],
                'triangles':[tuple(t.vertices)for t in mesh.loop_triangles],
                'source_path':str(obj.get('source_path',''))}
        finally:evaluated.to_mesh_clear()
    for obj in objects:
        obj.matrix_world=delta@snapshots[obj]['world']
        obj['native_noncontact_rigid_wrist_cloth']=True
        obj['native_surface_contact_claimed']=False
        obj['wrist_cloth_rigid_delta']=_flat(delta)
        obj['wrist_cloth_policy']='PROPER_RIGID_WRIST_ORIENTATION_NO_PANEL_CONFORMANCE'
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    origin=scene.camera.matrix_world.translation.copy();records=[]
    for obj in objects:
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles();world=evaluated.matrix_world.copy()
            points=[world@v.co for v in mesh.vertices];faces=[tuple(t.vertices)for t in mesh.loop_triangles]
            old=snapshots[obj]
            if len(points)!=len(old['points'])or faces!=old['triangles']or obj.get('source_path')!=old['source_path']:
                raise RuntimeError('Rigid wrist cloth changed source fill topology or path')
            error=max(((p-delta@q).length for p,q in zip(points,old['points'])),default=0.)
            if error>2e-5:raise RuntimeError('Evaluated wrist cloth differs from its proper rigid transform')
            actual_virtual_wrist=(world@old['world'].inverted())@source_wrist
            wrist_error=(actual_virtual_wrist-target_wrist).length
            if wrist_error>2e-5:raise RuntimeError('Evaluated rigid cuff lost the shared virtual wrist endpoint')
            edges={tuple(sorted((face[i],face[(i+1)%3])))for face in faces for i in range(3)}
            length_error=max((abs((points[a]-points[b]).length-(old['points'][a]-old['points'][b]).length)for a,b in edges),default=0.)
            if length_error>2e-5:raise RuntimeError('Native wrist cloth edge stretched')
            cuff_bvh=BVHTree.FromPolygons([panel_inverse@p for p in points],faces,all_triangles=True)
            collisions=bvh.overlap(cuff_bvh)
            if collisions:
                raise RuntimeError('Rigid noncontact cuff intersects the actual licensed panel: '+str(collisions[:12]))
            centres=[sum((points[v]for v in face),points[face[0]]*0.)/3. for face in faces]
            old_centres=[sum((old['points'][v]for v in face),old['points'][face[0]]*0.)/3. for face in faces]
            checks=[];nearest_gaps=[];max_deviation=0.
            for index,(point,source_point)in enumerate(zip(points+centres,old['points']+old_centres)):
                canvas=_canvas(scene,point);source_canvas=_canvas(scene,source_point)
                max_deviation=max(max_deviation,math.dist(canvas,source_canvas))
                near,n,polygon,dist=_nearest(scene,panel_mesh,point);nearest_gaps.append(float((point-near).dot(n)))
                direction=_canvas_ray(scene,canvas).normalized();local_direction=panel_inverse.to_3x3()@direction
                surface,sn,tri,distance=bvh.ray_cast(panel_inverse@origin,local_direction.normalized())
                row={'evaluated_sample_index':index,'sample_kind':'vertex'if index<len(points)else'triangle_centre',
                    'actual_world_m':list(point),'actual_canvas':canvas,'source_canvas':source_canvas,
                    'nearest_signed_gap_m':nearest_gaps[-1],'nearest_distance_m':dist,
                    'panel_camera_ray_hit':surface is not None,'surface_contact_claimed':False}
                if surface is not None:
                    surface=panel_world@surface;sn=(panel_inverse.transposed().to_3x3()@sn).normalized()
                    front_margin=(surface-origin).length-(point-origin).length
                    if front_margin<=0.:
                        raise RuntimeError('Source-visible rigid cuff is behind the actual panel: '+str(index)+' '+str(front_margin))
                    row.update(panel_world_m=list(surface),panel_triangle=int(tri),
                        camera_depth_front_margin_m=float(front_margin),signed_panel_normal_gap_m=float((point-surface).dot(sn)))
                checks.append(row)
            if max_deviation>configuration['maximum_noncontact_wrist_cloth_displacement_canvas']:
                raise RuntimeError('Rigid wrist cuff exceeds its declared source-deviation bound')
            records.append({'object':obj.name,'shape_label':obj.get('shape_label'),'drawing_layer':float(obj['drawing_layer']),
                'source_curve_retained_native':True,'evaluated_vertex_count':len(points),'evaluated_triangle_count':len(faces),
                'proper_rotation_determinant':det,'orthonormal_error':orth,'maximum_rigid_vertex_error_m':error,
                'maximum_edge_length_error_m':length_error,'actual_virtual_wrist_world_m':list(actual_virtual_wrist),
                'shared_virtual_wrist_endpoint_error_m':wrist_error,'native_mesh_panel_collision_pairs':[],
                'nearest_signed_gap_range_m':[min(nearest_gaps),max(nearest_gaps)],
                'maximum_source_deviation_canvas':max_deviation,'camera_visibility_samples':checks,
                'sampled_camera_visibility_checked':True,'all_actual_mesh_triangle_collisions_checked':True,
                'continuous_camera_visibility_proved':False,'surface_proximity_upper_bound_required':False,
                'surface_contact_claimed':False,'native_visual_pass':False})
        finally:evaluated.to_mesh_clear()
    return {'schema':'CAR_S16_NONCONTACT_RIGID_WRIST_CLOTH_R04','policy':'PROPER_RIGID_WRIST_ORIENTATION_NO_PANEL_CONFORMANCE',
        'objects':records,'rigid_delta':_flat(delta),'shape_deformation_or_stretch_applied':False,
        'same_virtual_wrist_endpoint_as_forearm_and_hand':True,'camera_or_panel_changed':False,
        'surface_contact_claimed':False,'native_visual_or_motion_pass':False}
