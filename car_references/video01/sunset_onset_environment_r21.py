"""Fixed S08 world for the first two ordinary transition components.

Author the unchanged static cohort at144, then restore the actual142/143
camera before rendering. Its complete shutter frustum must stay in the same
sky plateau. The historical diagnostic remains untouched and unpromoted.
"""
from __future__ import annotations

import json
import math

from . import sunset_early_transition_r19 as legacy
from . import sunset_onset_motion_r21 as motion

SCHEMA = 'V01_S08_ONSET_STATIC_ENVIRONMENT_R21'
DECLARATION = 'sunset_onset_environment_r21_json'
AUTHORING_FRAME = 144


def cover_proof(frame):
    if type(frame) is not int or frame not in (142,143):
        raise ValueError('S08 onset cohort is restricted to142/143')
    modules = legacy._modules()
    field = modules['sunset_joint_field_r14'];support,_ = field.load_profile()
    anchor = motion.camera_offsets(144.)[3:]
    endpoint = [motion.camera_offsets(frame+offset)[3:] for offset in (-.175,.175)]
    bound = sum(max(abs(v[i]-anchor[i]) for v in endpoint) for i in range(3))
    allowance = support['analytic_and_float32_allowance_rad']
    if (144 not in support['support_key_frames']
            or bound+allowance >= math.radians(field.PLATEAU_PADDING_DEGREES)):
        raise RuntimeError('S08 onset shutter leaves the unchanged sky plateau')
    return {'actual_frame':frame,'shutter_frames':[frame-.175,float(frame),frame+.175],
            'static_construction_frame':144,'world_support_frame':144,
            'rotation_distance_upper_bound_rad':bound,'float_allowance_rad':allowance,
            'retained_plateau_radians':math.radians(field.PLATEAU_PADDING_DEGREES),
            'all_pixel_directions_and_continuous_shutter_covered':True,
            'bound_basis':'Monotone retained endpoint interval or linear one-frame endpoint extension',
            'retained_camera_profile_sha256':motion.retained.DATA_SHA256,
            'retained_field_profile_sha256':field.DATA_SHA256}


def _declared(scene,frame):
    if type(frame) is not int or frame not in (142,143):
        raise ValueError('Unexpected S08 production onset frame')
    declaration=json.loads(scene.get('phone_road_transition_r21_json','{}'))
    if (declaration.get('frame_zero_based') != frame
            or declaration.get('ordinary_activation') is not True
            or declaration.get('visual_pass') is not False
            or scene.get('pose_diagnostic_only') or scene.get('shot_id')!='V01_S08'
            or scene.frame_current != frame or abs(scene.frame_subframe)>1.e-9):
        raise RuntimeError('S08 onset lacks its same-frame production-candidate declaration')


def _camera_check(scene,frame):
    actual=scene.camera;location,forward,right,up=motion.camera_basis(frame)
    if (actual.data.type!='PERSP' or abs(actual.data.lens-motion.LENS_MM)>2.e-6
            or actual.data.sensor_fit!='VERTICAL' or abs(actual.data.sensor_height-36.)>2.e-6
            or max(abs(actual.data.shift_x),abs(actual.data.shift_y))>2.e-6
            or abs(scene.render.resolution_x*scene.render.pixel_aspect_x/
                   (scene.render.resolution_y*scene.render.pixel_aspect_y)-9./16.)>1.e-8):
        raise RuntimeError('S08 onset changed its retained optical gate')
    expected=[[right[i],up[i],-forward[i],location[i]] for i in range(3)]+[[0.,0.,0.,1.]]
    error=max(abs(float(actual.matrix_world[i][j])-expected[i][j]) for i in range(4) for j in range(4))
    if error>2.e-6:
        raise RuntimeError('S08 onset camera is not the requested actual frame')
    return {'frame':frame,'world_matrix':[list(row) for row in actual.matrix_world],
            'maximum_matrix_error':error,'lens':actual.data.lens,'sensor_height':actual.data.sensor_height}


def apply_static_environment(scene,camera,location_data,vehicle,frame):
    _declared(scene,frame);proof=cover_proof(frame);modules=legacy._modules()
    if scene.get(DECLARATION) or camera!=scene.camera or camera.parent or camera.constraints or camera.animation_data:
        raise RuntimeError('S08 onset cohort must run once before shutter keys')
    import bpy
    from mathutils import Matrix
    bpy.context.view_layer.update();_camera_check(scene,frame)
    authored=legacy._camera_values(camera)
    protected={o.name:[list(r) for r in o.matrix_world] for o in vehicle['objects']}
    location,forward,right,up=motion.camera_basis(AUTHORING_FRAME)
    constructed={}
    try:
        camera.matrix_world=Matrix([[right[i],up[i],-forward[i],location[i]] for i in range(3)]+[[0.,0.,0.,1.]])
        bpy.context.view_layer.update();_camera_check(scene,AUTHORING_FRAME)
        constructed['sunset_sky_refinement']=modules['sunset_sky'].refine_sunset_sky(camera)
        for key,module,function in (
                ('sunset_physical_sky_alignment','sunset_physical_sky_alignment','refine_sunset_physical_sky'),
                ('clean_reflection_environment','clean_reflection_environment_refinement','refine_clean_reflection_environment'),
                ('sunset_joint_field_r14','sunset_joint_field_r14','refine_sunset_joint_field'),
                ('sunset_road_albedo_r13','sunset_road_albedo_r13','refine_sunset_road_albedo'),
                ('sunset_road_warm_material_r14','sunset_road_warm_material_r14','apply_warm_road_material')):
            constructed[key]=getattr(modules[module],function)(AUTHORING_FRAME)
            if constructed[key].get('applied') is not True:
                raise RuntimeError('S08 onset fixed cohort was not built: '+key)
        constructed['sunset_left_bank_r13']=modules['sunset_left_bank_r13'].refine_sunset_left_bank(location_data,AUTHORING_FRAME)
        constructed['sunset_reflected_fill_r15']=modules['sunset_reflected_fill_r15'].apply_sunset_reflected_fill(AUTHORING_FRAME)
    finally:
        for key in ('rotation_mode','location','rotation_euler','rotation_quaternion','rotation_axis_angle','scale'):
            setattr(camera,key,authored[key])
        bpy.context.view_layer.update()
    if legacy._camera_values(camera)!=authored or scene.frame_current!=frame or scene.frame_subframe!=0.:
        raise RuntimeError('S08 onset did not restore its actual camera/frame')
    if protected!={o.name:[list(r) for r in o.matrix_world] for o in vehicle['objects']}:
        raise RuntimeError('Static S08 authoring changed actual vehicle transforms')
    result={'schema':SCHEMA,'actual_reference_frame':frame,'static_construction_frame':144,
            'cover_proof':proof,'camera_after_restore':_camera_check(scene,frame),
            'construction_receipts':constructed,'source_pins':legacy.PINS,
            'world_graph_sha256':legacy._world_hash(scene),'paint_cohort_applied':False,
            'same_actual_camera_vehicle_shutter_motion':True,'temporary_camera_never_rendered':True,
            'source_pixels_used':False,'ordinary_activation':True,'visual_pass':False,'motion_pass':False}
    scene[DECLARATION]=json.dumps(result,sort_keys=True)
    return result


def apply_paint_layer(scene,vehicle,frame):
    _declared(scene,frame);modules=legacy._modules();result=json.loads(scene.get(DECLARATION,'{}'))
    if result.get('schema')!=SCHEMA or result.get('paint_cohort_applied') is not False:
        raise RuntimeError('S08 onset paint requires its fresh same-frame static cohort')
    paint=modules['sunset_paint_layer_r15'].refine_sunset_paint_layer(vehicle,AUTHORING_FRAME)
    result['paint_cohort_applied']=True;result['paint_construction_receipt']=paint
    scene[DECLARATION]=json.dumps(result,sort_keys=True)
    return {'actual_reference_frame':frame,'static_construction_frame':144,'receipt':paint}


def verify_scene(scene,frame):
    _declared(scene,frame);legacy._modules();result=json.loads(scene.get(DECLARATION,'{}'))
    if (result.get('schema')!=SCHEMA or result.get('source_pins')!=legacy.PINS
            or result.get('paint_cohort_applied') is not True
            or result.get('cover_proof')!=cover_proof(frame)
            or result.get('world_graph_sha256')!=legacy._world_hash(scene)):
        raise RuntimeError('S08 onset fixed world/material witness changed')
    import bpy
    bpy.context.view_layer.update();actual=_camera_check(scene,frame)
    if (not scene.render.use_motion_blur or scene.render.motion_blur_position!='CENTER'
            or abs(scene.render.motion_blur_shutter-.35)>2.e-6):
        raise RuntimeError('S08 onset lost its actual retained shutter')
    action=scene.camera.animation_data.action if scene.camera.animation_data else None
    times=sorted({round(float(p.co.x),6) for curve in action.fcurves for p in curve.keyframe_points}) if action else []
    if len(times)!=3 or max(abs(a-b) for a,b in zip(times,[frame-.175,float(frame),frame+.175]))>2.e-5:
        raise RuntimeError('S08 onset shutter keys do not use the actual frame')
    return {'schema':SCHEMA,'actual_reference_frame':frame,'construction_frame':144,
            'actual_camera':actual,'world_graph_sha256':result['world_graph_sha256'],
            'declaration_sha256':legacy._sha(result),'camera_shutter_key_frames':times,
            'cover_proof':result['cover_proof'],'ordinary_activation':True,
            'native_visual_pass':False,'motion_pass':False}
