"""Vertical source drawing supported by one source-visible native sole.

This is scoped to a view where the other leg is occluded or cropped. It
does not invent a second contact, a hidden pose, or a metric skeleton.
The one observed sole ray determines depth on the existing ground, and a
vertical plane faces the camera horizontally. Actual evaluated shoe ink
is included in a bounded support solve while screen controls stay fixed.
"""
from __future__ import annotations

import os


def _plane(scene,point):
    normal=scene.camera.matrix_world.translation-point
    normal.z=0.
    if normal.length<.1:
        raise RuntimeError('One-sole art plane has a degenerate horizontal view')
    normal.normalize()
    if abs(normal.dot((scene.camera.matrix_world.translation-point).normalized()))<.2:
        raise RuntimeError('One-sole art plane is too oblique to the camera')
    return point,normal


def prepare(scene,spec,placement):
    from .native_candidate import _point
    from .production_r03 import _surface_hit,_depth
    sole=spec['single_visible_sole']
    name=sole['landmark']
    if name not in spec['contact_landmarks_canvas'] or sole['group']!=spec['contact_groups'][name]:
        raise ValueError('One-sole binding does not match its authored source landmark')
    canvas=_point(spec['contact_landmarks_canvas'][name],placement)
    hit=_surface_hit(scene,spec['ground_surface'],canvas)
    if hit['normal'].z<.98:
        raise RuntimeError('One-sole ray did not meet the actual upward ground surface')
    point,normal=_plane(scene,hit['point'])
    depth=_depth(scene,point)
    if depth<=0:
        raise RuntimeError('One-sole native plane is behind the camera')
    return {'kind':'NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE','planes':[],
        'depth_m':depth,'single_sole_ground_hit':hit,'vertical_plane_point':point,
        'vertical_plane_normal':normal}


def bind(scene,drawing,spec,binding):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('One-sole art binding executes only in GitHub Blender')
    from bpy_extras.object_utils import world_to_camera_view
    from .production_r03 import _surface_hit
    from .grounded_actor_plane_r03 import _project_groups,_lowest_world_point
    point,normal=binding['vertical_plane_point'],binding['vertical_plane_normal']
    sole=spec['single_visible_sole'];history=[]
    for iteration in range(3):
        records=_project_groups(drawing,point,normal)
        low=_lowest_world_point(scene,drawing,sole['group'])
        uv=world_to_camera_view(scene,scene.camera,low);canvas=[uv.x*540.,(1.-uv.y)*960.]
        hit=_surface_hit(scene,spec['ground_surface'],canvas)
        if hit['normal'].z<.98:
            raise RuntimeError('Evaluated one-sole ink is not above the upward ground')
        gap=float(low.z-hit['point'].z)
        history.append({'iteration':iteration,'sole':sole['landmark'],'group':sole['group'],
            'lowest_native_world_m':list(low),'actual_ground_world_m':list(hit['point']),
            'surface':hit['mesh'].name,'triangle':hit['polygon'],'vertical_gap_m':gap,
            'lowest_geometry_image_canvas':canvas,
            'max_control_projection_error_canvas':max(r['max_control_projection_error_canvas'] for r in records)})
        if abs(gap)<=.003:break
        point,normal=_plane(scene,hit['point'])
    if abs(history[-1]['vertical_gap_m'])>.003:
        raise RuntimeError('Source-visible sole still floats or penetrates by over3mm')
    for obj in drawing.layers:
        obj['contact_plane_projection']='NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE'
    return {'schema':'CAR_SINGLE_VISIBLE_SOLE_ART_R03','binding_history':history,
        'vertical_plane_point_world_m':list(point),'vertical_plane_normal_world':list(normal),
        'one_visible_sole_candidate':True,'hidden_foot_contact_claimed':False,
        'source_sole_evidence':spec['ground_source_evidence'],
        'environment_and_camera_changed':False,'source_metric_skeleton_recovered':False,
        'anatomy_contact_shadow_visual_pass':False,'motion_pass':False}
