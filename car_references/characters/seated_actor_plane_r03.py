"""Bind S16's observed seated cloth outline to actual native pavement.

Only the visible bottom outline constrains the vertical art plane. It is
not a recovered pelvis or a hidden foot. The separate declared panel-palm
contact remains mandatory in the production dispatcher.
"""
from __future__ import annotations

import os


def prepare(scene,spec,placement):
    from .native_candidate import _point
    from .production_r03 import _surface_hit,_depth
    from .single_sole_actor_plane_r03 import _plane
    support=spec['seated_support_outline'];name=support['landmark']
    if name not in spec['contact_landmarks_canvas'] or support['group']!=spec['contact_groups'][name]:
        raise ValueError('Seated outline binding differs from its source landmark')
    canvas=_point(spec['contact_landmarks_canvas'][name],placement)
    hit=_surface_hit(scene,spec['ground_surface'],canvas)
    if hit['normal'].z<.98:
        raise RuntimeError('Seated cloth outline ray did not meet upward native ground')
    point,normal=_plane(scene,hit['point']);depth=_depth(scene,point)
    if depth<=0:
        raise RuntimeError('Seated outline plane is behind the native camera')
    return {'kind':'NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS','planes':[],
        'depth_m':depth,'seated_outline_ground_hit':hit,'vertical_plane_point':point,
        'vertical_plane_normal':normal}


def bind(scene,drawing,spec,binding):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Seated outline binding executes only in GitHub Blender')
    from bpy_extras.object_utils import world_to_camera_view
    from .production_r03 import _surface_hit
    from .grounded_actor_plane_r03 import _project_groups,_lowest_world_point
    from .single_sole_actor_plane_r03 import _plane
    point,normal=binding['vertical_plane_point'],binding['vertical_plane_normal']
    support=spec['seated_support_outline'];history=[]
    for iteration in range(3):
        records=_project_groups(drawing,point,normal)
        low=_lowest_world_point(scene,drawing,support['group'])
        uv=world_to_camera_view(scene,scene.camera,low);canvas=[uv.x*540.,(1.-uv.y)*960.]
        hit=_surface_hit(scene,spec['ground_surface'],canvas)
        if hit['normal'].z<.98:
            raise RuntimeError('Evaluated seated cloth outline is not above upward native ground')
        gap=float(low.z-hit['point'].z)
        history.append({'iteration':iteration,'visible_body_outline':support['landmark'],
            'group':support['group'],'lowest_native_world_m':list(low),
            'actual_ground_world_m':list(hit['point']),'surface':hit['mesh'].name,
            'triangle':hit['polygon'],'vertical_gap_m':gap,'lowest_geometry_image_canvas':canvas,
            'max_control_projection_error_canvas':max(r['max_control_projection_error_canvas'] for r in records)})
        if abs(gap)<=.003:break
        point,normal=_plane(scene,hit['point'])
    if abs(history[-1]['vertical_gap_m'])>.003:
        raise RuntimeError('Visible seated outline still floats or penetrates by over3mm')
    for obj in drawing.layers:
        obj['contact_plane_projection']='NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS'
    return {'schema':'CAR_SEATED_VISIBLE_OUTLINE_ART_R03','binding_history':history,
        'vertical_plane_point_world_m':list(point),'vertical_plane_normal_world':list(normal),
        'visible_body_outline_support_candidate':True,'source_outline_evidence':spec['ground_source_evidence'],
        'anatomical_pelvis_position_claimed':False,'hidden_foot_contact_claimed':False,
        'environment_and_camera_changed':False,'source_metric_skeleton_recovered':False,
        'anatomy_contact_shadow_visual_pass':False,'motion_pass':False}
