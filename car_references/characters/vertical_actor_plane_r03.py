"""Source-held airborne art on one vertical native plane.

The source provides a suspended pose and a ground shadow. A bounded ground
ray beneath that pose supplies an explicitly inferred depth; it is not a
foot contact. The native road, camera and day key are retained. All curve
controls keep their authored projection, and each shoe's actual evaluated
lowest vertex must remain above the actual road. The resulting shadow is
cast by the actor itself and remains a visual-review item.
"""
from __future__ import annotations

import math
import os


def prepare(scene,spec,placement):
    from mathutils import Vector
    from .native_candidate import _point
    from .production_r03 import _anchor,_surface_hit,_depth
    policy=spec['vertical_native_art_plane']
    if spec['contact_binding_status']!='NO_VISIBLE_SURFACE_CONTACT':
        raise ValueError('Airborne plane cannot substitute for a declared surface contact')
    if not policy.get('airborne_groups') or not policy.get('ground_depth_ray_canvas'):
        raise ValueError('Airborne source art needs visible shoe groups and an explicit depth ray')
    anchor=_anchor(scene,policy['anchor'])
    canvas=_point(policy['ground_depth_ray_canvas'],placement)
    hit=_surface_hit(scene,policy['ground_surface'],canvas)
    if hit['normal'].z<.98:
        raise RuntimeError('Airborne depth ray requires the upward existing road surface')
    point=hit['point']
    normal=scene.camera.matrix_world.translation-point
    normal.z=0.
    if normal.length<.1:
        raise RuntimeError('Airborne vertical art plane has degenerate horizontal sightline')
    normal.normalize()
    if abs(normal.dot((scene.camera.matrix_world.translation-point).normalized()))<.2:
        raise RuntimeError('Airborne art plane is too oblique to the native camera')
    depth=_depth(scene,point)
    if not math.isfinite(depth) or depth<=0:
        raise RuntimeError('Airborne plane is behind the native camera')
    return {'kind':'NATIVE_AIRBORNE_VERTICAL_ART_PLANE','planes':[],
            'depth_m':depth,'vertical_plane_point':point,'vertical_plane_normal':normal,
            'depth_anchor':anchor.name,'retained_anchor_world_m':list(anchor.matrix_world.translation),
            'ground_depth_ray_canvas':canvas,'ground_depth_hit':hit,
            'depth_basis':'INFERRED_GROUND_RAY_UNDER_SOURCE_AIRBORNE_POSE_AND_SHADOW_NOT_FOOT_CONTACT'}


def bind(scene,drawing,spec,binding):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native airborne art executes only in GitHub Blender')
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from .production_r03 import _surface_hit
    from .grounded_actor_plane_r03 import _project_groups,_lowest_world_point
    policy=spec['vertical_native_art_plane']
    records=_project_groups(drawing,binding['vertical_plane_point'],binding['vertical_plane_normal'])
    for record in records:
        record['method']='NATIVE_VERTICAL_AIRBORNE_ART_PLANE_FROM_EXPLICIT_INFERRED_GROUND_DEPTH'
        record['support_contact_claimed']=False
    for obj in drawing.layers:
        obj['contact_plane_projection']='NATIVE_VERTICAL_AIRBORNE_ART_PLANE'
        obj['ground_support_contact_claimed']=False
    minimum=float(policy['minimum_visible_ground_clearance_m'])
    if not math.isfinite(minimum) or minimum<=0:
        raise ValueError('Airborne minimum clearance must be strictly positive')
    clearances=[]
    for name in policy['airborne_groups']:
        if name not in drawing.groups:
            raise RuntimeError('Airborne pose omitted a declared shoe group: '+name)
        low=_lowest_world_point(scene,drawing,name)
        uv=world_to_camera_view(scene,scene.camera,low)
        canvas=[uv.x*540.,(1.-uv.y)*960.]
        ground=_surface_hit(scene,policy['ground_surface'],canvas)
        gap=float(low.z-ground['point'].z)
        if ground['normal'].z<.98 or gap<minimum:
            raise RuntimeError('Airborne shoe does not retain its positive native road clearance: '+name)
        clearances.append({'group':name,'lowest_native_world_m':list(low),
            'ground_world_m':list(ground['point']),'ground_surface':ground['mesh'].name,
            'ground_triangle':ground['polygon'],'vertical_clearance_m':gap,
            'source_projection_canvas':canvas,'support_contact':False})
    shadow_objects=[obj.name for obj in drawing.layers if obj.visible_shadow]
    if len(shadow_objects)!=len(drawing.layers):
        raise RuntimeError('Airborne drawing must retain its own native shadow visibility')
    return {'schema':'CAR_AIRBORNE_VERTICAL_ART_R03','depth_basis':binding['depth_basis'],
        'ground_depth_ray_canvas':binding['ground_depth_ray_canvas'],
        'ground_depth_triangle':binding['ground_depth_hit']['polygon'],
        'ground_depth_world_m':list(binding['ground_depth_hit']['point']),
        'unchanged_landing_guide':binding['depth_anchor'],
        'unchanged_landing_guide_world_m':binding['retained_anchor_world_m'],
        'vertical_plane_point_world_m':list(binding['vertical_plane_point']),
        'vertical_plane_normal_world':list(binding['vertical_plane_normal']),
        'group_projection_records':records,'shoe_clearances':clearances,
        'actor_casts_native_shadow':True,'shadow_objects':len(shadow_objects),
        'no_synthetic_shadow_or_ground_support':True,'environment_and_camera_changed':False,
        'source_metric_skeleton_recovered':False,'airborne_height_inferred':True,
        'anatomy_gaze_self_contact_shadow_visual_pass':False,'native_motion_pass':False}
