"""Explicit F143 static-world construction for the isolated UV onset test.

The retained S08 trajectory already declares F142.825..185.175. Its static
world/material builders declare F144..185. This wrapper authors their same
fixed cohort at144, restores the actual143 camera before any render, and
proves the full143 shutter image remains inside the retained sky plateau.
No production range, pin, trajectory, source image, or previous FAIL changes.
"""
from __future__ import annotations
import hashlib
import importlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_S08_F143_DIAGNOSTIC_STATIC_COHORT_R19'
DECLARATION = 'sunset_early_transition_r19_json'
ACTUAL_FRAME = 143
AUTHORING_FRAME = 144
PINS = {
    'sunset_sky':'d55d00a86ebc9874aa1b3c58c3650657ab1ae0a857ce327bf70328ce69883805',
    'sunset_physical_sky_alignment':'d32453da7c4fac73b2b618b79990c3dc7e9fad3f812f99f4219c92927e472e6d',
    'clean_reflection_environment_refinement':'e23e5116a8a623af89ca5f09907337b1bd238fe64f305d0e57438ae2ab249840',
    'sunset_joint_field_r14':'02ee668c0394f347a8bcea1f7bd0deae511ac30f3a76f559c1152c74824b9807',
    'sunset_road_albedo_r13':'4b4b1a4e3878ece8a81204e91396ebf31bb64e2b9a37743a3e207c2214f02f62',
    'sunset_road_warm_material_r14':'25fa443b697e5f5ab100087e56cab2c75f5736247f4da286b0f5c58cd5353c6f',
    'sunset_left_bank_r13':'12cd431650d008a3e982de4d07d32bb5b66a22dd1e04a7a77a57c2950c3ca7d9',
    'sunset_reflected_fill_r15':'d867daebf15583ca7ef717b8a0423aa18c432582282835b0d8b10cd3c6e45d2e',
    'sunset_paint_layer_r15':'b075f59d1c3ca2a129d6574b0dbb9d41687cdc363d361629ee398b322bcce7ce',
    'sunset_joint_camera_r14':'937913732ee4d736807bfd03552541adfb182690d615b2511c6ef9344595f227',
}

def _sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def _modules():
    result = {}
    for name,expected in PINS.items():
        module = importlib.import_module('.'+name,__package__)
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() != expected:
            raise RuntimeError('Early S08 static cohort pin changed: '+name)
        result[name] = module
    return result

def cover_proof():
    """Analytic whole-frustum cover; PCHIP stays within each key interval."""
    modules = _modules(); camera = modules['sunset_joint_camera_r14']
    field = modules['sunset_joint_field_r14']; data = camera.load_profile()
    support,_ = field.load_profile()
    if 144 not in support['support_key_frames']:
        raise RuntimeError('Early S08 needs the retained actual F144 frustum')
    keys = data['camera_offset_keys']; lo,hi = 142.825,143.175
    if keys[0][0] != lo or not hi < keys[1][0] <= 144:
        raise RuntimeError('Early S08 shutter no longer lies inside the first monotone interval')
    def angles(frame):
        return [camera.CONTEXT._sample([(f,v[i]) for f,v in keys],frame) for i in (3,4,5)]
    anchor = angles(144); endpoints = [angles(lo),angles(hi)]
    bound = sum(max(abs(values[i]-anchor[i]) for values in endpoints) for i in range(3))
    allowance = support['analytic_and_float32_allowance_rad']
    if bound+allowance >= math.radians(field.PLATEAU_PADDING_DEGREES):
        raise RuntimeError('Actual F143 shutter frustum leaves the unchanged sky plateau')
    return {'actual_frame':143,'shutter_frames':[lo,143.,hi],
            'static_construction_frame':144,'world_support_frame':144,
            'rotation_distance_upper_bound_rad':bound,'float_allowance_rad':allowance,
            'retained_plateau_radians':math.radians(field.PLATEAU_PADDING_DEGREES),
            'all_pixel_directions_and_continuous_shutter_covered':True,
            'bound_basis':'Sum of heading/pitch/roll distances; shape-preserving interval; same lens/sensor/shift',
            'retained_camera_profile_sha256':camera.DATA_SHA256,
            'retained_field_profile_sha256':field.DATA_SHA256}

def _declared(scene,frame):
    if type(frame) is not int or frame != ACTUAL_FRAME:
        raise ValueError('Static-cohort extension is only the explicit F143 diagnostic')
    declaration = json.loads(scene.get('s07_uv_onset_diagnostic_json','{}'))
    if (declaration.get('frame_zero_based') != frame or declaration.get('diagnostic_only') is not True
            or declaration.get('ordinary_activation') is not False
            or scene.get('pose_diagnostic_only') is not True or scene.get('shot_id') != 'V01_S08'
            or scene.frame_current != frame or abs(scene.frame_subframe)>1.e-9):
        raise RuntimeError('Early S08 lacks its actual same-frame isolated diagnostic declaration')

def _camera_values(camera):
    return {'location':list(camera.location),'rotation_mode':camera.rotation_mode,
            'rotation_euler':list(camera.rotation_euler),'rotation_quaternion':list(camera.rotation_quaternion),
            'rotation_axis_angle':list(camera.rotation_axis_angle),'scale':list(camera.scale),
            'lens':camera.data.lens,'sensor_fit':camera.data.sensor_fit,
            'sensor_height':camera.data.sensor_height,'shift':[camera.data.shift_x,camera.data.shift_y]}

def _camera_check(scene,frame):
    from . import sunset_joint_camera_r14 as camera
    actual = scene.camera; location,forward,right,up = camera.camera_basis(frame)
    if (actual.data.type != 'PERSP' or abs(actual.data.lens-camera.LENS_MM)>2.e-6
            or actual.data.sensor_fit != 'VERTICAL' or abs(actual.data.sensor_height-36.)>2.e-6
            or max(abs(actual.data.shift_x),abs(actual.data.shift_y))>2.e-6
            or abs(scene.render.resolution_x*scene.render.pixel_aspect_x /
                   (scene.render.resolution_y*scene.render.pixel_aspect_y)-9./16.)>1.e-8):
        raise RuntimeError('Early S08 actual camera gate differs from retained native camera')
    expected = [[right[i],up[i],-forward[i],location[i]] for i in range(3)]+[[0.,0.,0.,1.]]
    error=max(abs(float(actual.matrix_world[i][j])-expected[i][j]) for i in range(4) for j in range(4))
    if error>2.e-6:
        raise RuntimeError('Early S08 actual camera is not the retained requested frame')
    return {'frame':frame,'world_matrix':[list(row) for row in actual.matrix_world],
            'maximum_matrix_error':error,'lens':actual.data.lens,'sensor_height':actual.data.sensor_height}

def _world_hash(scene):
    from .clean_reflection_environment_refinement import _graph_record
    from .sunset_physical_sky_alignment import _node_record
    def stable_node(node):
        record=_node_record(node)
        if 'image' in record:
            image=node.image
            # RNA pointers change on an actual reopen; image identity and
            # shader role stay exact. Packed bytes have the driver resource proof.
            record['image']={'name':image.name,'filepath':image.filepath,'source':image.source,
                             'size':list(image.size),'colorspace':image.colorspace_settings.name}
        return record
    return _sha(_graph_record(scene.world.node_tree,stable_node))

def apply_static_environment(scene,camera,location_data,vehicle,frame):
    _declared(scene,frame); proof=cover_proof(); modules=_modules()
    if scene.get(DECLARATION) or camera != scene.camera or camera.parent or camera.constraints or camera.animation_data:
        raise RuntimeError('Early S08 cohort must run once before native shutter keys on a fresh camera')
    import bpy
    from mathutils import Matrix
    bpy.context.view_layer.update(); _camera_check(scene,frame)
    authored = _camera_values(camera)
    protected = {obj.name:[list(row) for row in obj.matrix_world] for obj in vehicle['objects']}
    location,forward,right,up=modules['sunset_joint_camera_r14'].camera_basis(AUTHORING_FRAME)
    constructed={}
    try:
        camera.matrix_world=Matrix([[right[i],up[i],-forward[i],location[i]] for i in range(3)]+[[0.,0.,0.,1.]])
        bpy.context.view_layer.update(); _camera_check(scene,AUTHORING_FRAME)
        constructed['sunset_sky_refinement']=modules['sunset_sky'].refine_sunset_sky(camera)
        for key,module,function in (
            ('sunset_physical_sky_alignment','sunset_physical_sky_alignment','refine_sunset_physical_sky'),
            ('clean_reflection_environment','clean_reflection_environment_refinement','refine_clean_reflection_environment'),
            ('sunset_joint_field_r14','sunset_joint_field_r14','refine_sunset_joint_field'),
            ('sunset_road_albedo_r13','sunset_road_albedo_r13','refine_sunset_road_albedo'),
            ('sunset_road_warm_material_r14','sunset_road_warm_material_r14','apply_warm_road_material')):
            constructed[key]=getattr(modules[module],function)(AUTHORING_FRAME)
            if constructed[key].get('applied') is not True:
                raise RuntimeError('Early S08 static helper did not apply: '+key)
        constructed['sunset_left_bank_r13']=modules['sunset_left_bank_r13'].refine_sunset_left_bank(location_data,AUTHORING_FRAME)
        constructed['sunset_reflected_fill_r15']=modules['sunset_reflected_fill_r15'].apply_sunset_reflected_fill(AUTHORING_FRAME)
    finally:
        for key in ('rotation_mode','location','rotation_euler','rotation_quaternion','rotation_axis_angle','scale'):
            setattr(camera,key,authored[key])
        bpy.context.view_layer.update()
    if _camera_values(camera)!=authored or scene.frame_current!=frame or scene.frame_subframe!=0.:
        raise RuntimeError('Early S08 construction failed to restore authored actual camera/frame')
    if protected != {obj.name:[list(row) for row in obj.matrix_world] for obj in vehicle['objects']}:
        raise RuntimeError('Early S08 static authoring changed the requested vehicle transforms')
    restored=_camera_check(scene,frame)
    result={'schema':SCHEMA,'actual_reference_frame':frame,'static_construction_frame':144,
            'cover_proof':proof,'camera_after_restore':restored,'construction_receipts':constructed,
            'source_pins':PINS,'world_graph_sha256':_world_hash(scene),'paint_cohort_applied':False,
            'same_actual_camera_vehicle_shutter_motion':True,'temporary_camera_never_rendered':True,
            'source_pixels_used':False,'ordinary_activation':False,'visual_pass':False,'motion_pass':False}
    scene[DECLARATION]=json.dumps(result,sort_keys=True)
    return result

def apply_paint_layer(scene,vehicle,frame):
    _declared(scene,frame); modules=_modules(); result=json.loads(scene.get(DECLARATION,'{}'))
    if result.get('schema')!=SCHEMA or result.get('paint_cohort_applied') is not False:
        raise RuntimeError('Early S08 paint requires the same fresh completed static cohort')
    paint=modules['sunset_paint_layer_r15'].refine_sunset_paint_layer(vehicle,AUTHORING_FRAME)
    result['paint_cohort_applied']=True; result['paint_construction_receipt']=paint
    scene[DECLARATION]=json.dumps(result,sort_keys=True)
    return {'actual_reference_frame':frame,'static_construction_frame':144,'receipt':paint}

def verify_scene(scene,frame):
    _declared(scene,frame); _modules(); result=json.loads(scene.get(DECLARATION,'{}'))
    if (result.get('schema')!=SCHEMA or result.get('source_pins')!=PINS
            or result.get('paint_cohort_applied') is not True
            or result.get('cover_proof')!=cover_proof()
            or result.get('world_graph_sha256')!=_world_hash(scene)):
        raise RuntimeError('Early S08 world/material construction witness changed')
    import bpy
    bpy.context.view_layer.update(); actual=_camera_check(scene,frame)
    if (not scene.render.use_motion_blur or scene.render.motion_blur_position!='CENTER'
            or abs(scene.render.motion_blur_shutter-.35)>2.e-6):
        raise RuntimeError('Early S08 lost the actual retained shutter')
    action=scene.camera.animation_data.action if scene.camera.animation_data else None
    times=sorted({round(float(p.co.x),6) for curve in action.fcurves for p in curve.keyframe_points}) if action else []
    if times != [142.824997,143.,143.175003]:
        # RNA stores frame coordinates in float32; preserve the existing tolerance.
        if len(times)!=3 or max(abs(a-b) for a,b in zip(times,[142.825,143.,143.175]))>2.e-5:
            raise RuntimeError('Early S08 shutter key times differ from the actual F143 trajectory')
    return {'schema':SCHEMA,'actual_reference_frame':frame,'construction_frame':144,
            'actual_camera':actual,'world_graph_sha256':result['world_graph_sha256'],
            'declaration_sha256':_sha(result),'camera_shutter_key_frames':times,
            'cover_proof':result['cover_proof'],'ordinary_activation':False,
            'native_visual_pass':False,'motion_pass':False}
