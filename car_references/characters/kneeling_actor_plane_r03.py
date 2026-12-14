"""Native three-support construction for the observed S11 kneeling drawing.

The visible knee-region outline and trailing toe share the primary art
plane; the forward leg has a separate vertical plane through its actual
sole hit. These are editable 2.5D layers, not recovered bone lengths.
Independent tool-surface hand binding occurs afterward in production_r03.
No guide, camera, ground, drill or vehicle object is moved.
"""
from __future__ import annotations

import os


def prepare(scene,spec,placement):
    from .grounded_actor_plane_r03 import prepare as base_prepare
    from .native_candidate import _point
    from .production_r03 import _surface_hit
    binding=base_prepare(scene,spec,placement)
    secondary=spec['secondary_grounded_groups']
    if len(set(secondary['groups']))!=len(secondary['groups']) or secondary['sole_group'] not in secondary['groups']:
        raise ValueError('Kneeling forward support needs unique leg and sole groups')
    name=secondary['landmark']
    if spec['contact_groups'][name]!=secondary['sole_group']:
        raise ValueError('Kneeling forward sole differs from its authored group')
    hit=_surface_hit(scene,spec['ground_surface'],_point(spec['contact_landmarks_canvas'][name],placement))
    if hit['normal'].z<.98:
        raise RuntimeError('Kneeling forward sole did not meet the upward real floor')
    binding.update(kind='NATIVE_KNEELING_GROUND_AND_TOOL_PLANES',secondary_ground_hit=hit)
    return binding


def _project_subset(drawing,names,point,normal):
    from .contact_planes_r02 import bind_group_to_contact_plane
    from .native_candidate import LAYER_DEPTH_M
    records=[]
    for name in names:
        if name not in drawing.groups:
            raise RuntimeError('Kneeling support omitted a required forward leg group: '+name)
        group=drawing.groups[name];objects=[o for o in drawing.layers if o.parent==group]
        if not objects:raise RuntimeError('Kneeling forward support has no visible curves')
        for obj in objects:
            if obj.get('shape_role')=='ink stroke':
                if 'ground_art_original_bevel_depth' not in obj:
                    raise RuntimeError('Kneeling secondary leg requires prior primary art conversion')
                obj.data.bevel_depth=float(obj['ground_art_original_bevel_depth'])
        base=min(float(obj['drawing_layer']) for obj in objects)
        record=bind_group_to_contact_plane(drawing,name,point,normal,2.e-6+base*LAYER_DEPTH_M)
        record['method']='NATIVE_KNEELING_FORWARD_LEG_VERTICAL_PLANE_FROM_REAL_SOLE'
        record['phone_contact_claimed']=False;records.append(record)
        for obj in objects:obj['contact_plane_projection']=record['method']
    return records


def bind(scene,drawing,spec,binding):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native kneeling support executes only in GitHub Blender')
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .production_r03 import _surface_hit
    from .grounded_actor_plane_r03 import bind as base_bind,_lowest_world_point
    primary=base_bind(scene,drawing,spec,binding)
    secondary=spec['secondary_grounded_groups'];point=binding['secondary_ground_hit']['point']
    normal=Vector(primary['vertical_plane_normal_world'])
    history=[]
    for iteration in range(3):
        converted=_project_subset(drawing,secondary['groups'],point,normal)
        low=_lowest_world_point(scene,drawing,secondary['sole_group'])
        uv=world_to_camera_view(scene,scene.camera,low);canvas=[uv.x*540.,(1.-uv.y)*960.]
        hit=_surface_hit(scene,spec['ground_surface'],canvas)
        if hit['normal'].z<.98:
            raise RuntimeError('Kneeling evaluated front sole is not above the actual level floor')
        gap=float(low.z-hit['point'].z)
        history.append({'iteration':iteration,'landmark':secondary['landmark'],
            'lowest_native_world_m':list(low),'actual_floor_world_m':list(hit['point']),
            'surface':hit['mesh'].name,'triangle':hit['polygon'],'vertical_gap_m':gap,
            'max_control_projection_error_canvas':max(r['max_control_projection_error_canvas'] for r in converted)})
        if abs(gap)<=.003:break
        point=hit['point']
    if abs(history[-1]['vertical_gap_m'])>.003:
        raise RuntimeError('Kneeling forward sole still floats or penetrates by over3mm')
    return {'schema':'CAR_KNEELING_THREE_SUPPORTS_R03',
        'primary_knee_region_and_trailing_toe':primary,
        'forward_sole_binding_history':history,'forward_leg_groups':secondary['groups'],
        'source_outline_supports_are_not_joint_centres':True,
        'metric_skeleton_recovered':False,'hand_binding_deferred_to_declared_native_planes':True,
        'environment_and_camera_changed':False,'anatomy_weight_contact_shadow_visual_pass':False,
        'native_motion_pass':False}
