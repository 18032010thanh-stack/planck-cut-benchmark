"""Bind a flat authored standing figure to two actual native sole contacts.

Two source-visible sole rays meet the existing walk. They define a vertical
art plane, preserving the authored screen silhouette while giving its feet
real world support. This is a 2.5D drawing, not a recovered metric skeleton.
Only the actor moves. No environment mesh, camera or surface is synthesized.
"""
from __future__ import annotations
import math
import os


def prepare(scene,spec,placement):
    from mathutils import Vector
    from .native_candidate import _point
    from .production_r03 import _surface_hit,_depth
    landmarks=spec.get('ground_sole_landmarks',{})
    if len(landmarks)!=2 or not spec.get('ground_surface'):
        raise ValueError('Grounded standing art requires two observed soles and one actual surface')
    hits={name:_surface_hit(scene,spec['ground_surface'],_point(canvas,placement))
          for name,canvas in landmarks.items()}
    for hit in hits.values():
        if hit['normal'].z<.98:
            raise RuntimeError('An authored sole did not hit the upward native walk surface')
    points=[h['point'] for h in hits.values()]
    if abs(points[0].z-points[1].z)>.003:
        raise RuntimeError('This standing drawing requires one locally level ground surface')
    point,normal=_vertical_plane(scene,points)
    return {'kind':'NATIVE_GROUNDED_VERTICAL_ART_PLANE','planes':[],
            'depth_m':_depth(scene,point),'ground_hits':hits,
            'ground_plane_point':point,'ground_plane_normal':normal}


def _vertical_plane(scene,points):
    from mathutils import Vector
    delta=points[1]-points[0];delta.z=0.
    if delta.length<.03:
        raise RuntimeError('Two grounded sole observations are coincident or degenerate')
    normal=delta.cross(Vector((0.,0.,1.))).normalized()
    point=(points[0]+points[1])/2.
    if normal.dot(scene.camera.matrix_world.translation-point)<0:normal.negate()
    view=(scene.camera.matrix_world.translation-point).normalized()
    if abs(normal.dot(view))<.2:
        raise RuntimeError('Grounded art plane would be nearly edge-on')
    return point,normal


def _project_groups(drawing,point,normal):
    import bpy
    from .contact_planes_r02 import bind_group_to_contact_plane
    from .native_candidate import LAYER_DEPTH_M
    # Retain each group's original global layer order. The contact primitive
    # uses a per-group base layer, so add that base once at the shared plane.
    # Nested face groups must first retain their world matrices independently.
    groups=list(drawing.groups.values());group_set=set(groups)
    for group in groups:
        if group.parent in group_set:
            world=group.matrix_world.copy();group.parent=drawing.root;group.matrix_world=world
    bpy.context.view_layer.update()
    records=[]
    for name,group in drawing.groups.items():
        objects=[o for o in drawing.layers if o.parent==group]
        if not objects:continue
        for obj in objects:
            if obj.get('shape_role')=='ink stroke':
                if 'ground_art_original_bevel_depth' not in obj:
                    obj['ground_art_original_bevel_depth']=float(obj.data.bevel_depth)
                obj.data.bevel_depth=obj['ground_art_original_bevel_depth']
        base=min(float(o['drawing_layer']) for o in objects)
        record=bind_group_to_contact_plane(drawing,name,point,normal,
                                          clearance_m=2.e-6+base*LAYER_DEPTH_M)
        record['method']='NATIVE_VERTICAL_ART_PLANE_FROM_TWO_ACTUAL_GROUND_CONTACTS'
        record['phone_contact_claimed']=False
        for obj in objects:obj['contact_plane_projection']=record['method']
        records.append(record)
    return records


def _lowest_world_point(scene,drawing,group_name):
    import bpy
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    group=drawing.groups[group_name];points=[]
    for obj in drawing.layers:
        if obj.parent!=group:continue
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:points.extend(evaluated.matrix_world@v.co for v in mesh.vertices)
        finally:evaluated.to_mesh_clear()
    if not points:raise RuntimeError('A visible source shoe has no native evaluated geometry')
    return min(points,key=lambda p:p.z)


def bind(scene,drawing,spec,binding):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Grounded art construction executes in GitHub Blender only')
    from bpy_extras.object_utils import world_to_camera_view
    from .production_r03 import _surface_hit
    point=binding['ground_plane_point'];normal=binding['ground_plane_normal']
    history=[];groups=spec['contact_groups'];names=list(spec['ground_sole_landmarks'])
    # Native stroke extrusion is part of the support witness. Up to three
    # bounded plane solves include its true lowest vertices instead of
    # pretending an interior fill landmark is the bottom of a black outline.
    for iteration in range(3):
        conversion=_project_groups(drawing,point,normal)
        soles=[];new_hits=[]
        for name in names:
            low=_lowest_world_point(scene,drawing,groups[name])
            uv=world_to_camera_view(scene,scene.camera,low)
            canvas=[uv.x*540.,(1.-uv.y)*960.]
            hit=_surface_hit(scene,spec['ground_surface'],canvas)
            gap=float(low.z-hit['point'].z)
            if hit['normal'].z<.98:raise RuntimeError('Lowest shoe no longer lies above the native walk top')
            soles.append({'name':name,'group':groups[name],'lowest_native_world_m':list(low),
                          'actual_ground_world_m':list(hit['point']),'surface':hit['mesh'].name,
                          'triangle':hit['polygon'],'vertical_gap_m':gap,
                          'lowest_geometry_image_canvas':canvas})
            new_hits.append(hit['point'])
        history.append({'iteration':iteration,'soles':soles,
                        'max_control_projection_error_canvas':max(r['max_control_projection_error_canvas']for r in conversion)})
        if max(abs(r['vertical_gap_m'])for r in soles)<=.003:break
        point,normal=_vertical_plane(scene,new_hits)
    if max(abs(r['vertical_gap_m'])for r in history[-1]['soles'])>.003:
        raise RuntimeError('Visible native shoes still float or penetrate by over3mm after bounded ground binding')
    return {'schema':'CAR_GROUNDED_VERTICAL_ART_R03','support_surface':spec['ground_surface'],
            'binding_history':history,'vertical_plane_point_world_m':list(point),
            'vertical_plane_normal_world':list(normal),'two_native_sole_contacts_candidate':True,
            'environment_and_camera_moved':False,'source_metric_skeleton_recovered':False,
            'anatomy_and_contact_shadow_visual_pass':False,'motion_pass':False}
