"""Explicit static S23 optics canaries. Never a production motion callback.

The driver must require stage=env_canary and an explicit requested-frame list.
Its diagnostic-only builder flag must exclude moving smoke/deposit history
BEFORE construction. Apply this helper after that build, BEFORE metadata,
title and snapshot packing. The ordinary production history guard stays active.
Only the five published snapshots are supported. Their connecting PCHIP was
rejected; S23 smoke/deposits are not built and are excluded from assessment. The
unchanged world is intentionally visible so the camera hypothesis can be
judged, while fixed-world context registration remains a separate proposal.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from . import departure_metric_camera as optics

VERSION='V01_R12_S23_STATIC_POSE_OPTICS_DIAGNOSTIC_02'
ALLOWED_FRAMES=(500,508,515,522,530)
PREBUILD_SCHEMA='V01_S23_STATIC_DIAGNOSTIC_PREBUILD_EXCLUSION_01'
EXCLUDED_BUILDERS=('legacy_s23_puff_streams','refine_departure_smoke',
                   'build_departure_tire_deposits')
SOURCE_SHA256='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
POSE_PATH=Path(__file__).resolve().parents[1]/'qa/V01_R12_S23_OPTICS_CANARY_POSES.json'


def _subtree(root):
    result=[root]
    for obj in result:result.extend(list(obj.children))
    return result


def _geometry_digest(objects):
    import numpy as np
    digest=hashlib.sha256()
    for obj in sorted((o for o in objects if o.type=='MESH'),key=lambda o:o.name):
        mesh=obj.data;vertices=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        loops=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.vertices.foreach_get('co',vertices);mesh.loops.foreach_get('vertex_index',loops)
        digest.update(obj.name.encode());digest.update(vertices.tobytes());digest.update(loops.tobytes())
        for layer in mesh.uv_layers:
            uv=np.empty(len(layer.data)*2,dtype=np.float32);layer.data.foreach_get('uv',uv)
            digest.update(layer.name.encode());digest.update(uv.tobytes())
        for slot in obj.material_slots:
            digest.update((slot.material.name if slot.material else '').encode())
    return digest.hexdigest()


def _fx_objects(scene):
    return [o for o in scene.objects if (
        bool(o.get('departure_smoke_vdb')) or
        (o.name.startswith('Deterministic rear tire smoke') and 'birth_phase' in o and 'age_phase' in o) or
        o.name.startswith('S23 R12 persistent rear deposit ') or
        o.name.startswith('Departure tire trace '))]


def _validate_prebuild_contract(contract,frame):
    """Pure validation; no bypass of the production road-contact guard."""
    if (not isinstance(contract,dict) or
        contract.get('schema')!=PREBUILD_SCHEMA or
        contract.get('enabled') is not True or
        type(contract.get('frame_zero_based')) is not int or
        contract.get('frame_zero_based')!=frame or frame not in ALLOWED_FRAMES or
        contract.get('excluded_builders')!=list(EXCLUDED_BUILDERS) or
        contract.get('production_history_guard_unchanged') is not True or
        contract.get('production_motion_callback_supplied') is not False):
        raise RuntimeError('Static S23 optics requires explicit prebuild history exclusion')


def _native_witness(scene,camera,vehicle,frame):
    """Read actual native matrices, tire vertices, floor polygons and normals."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update();root=vehicle['root'];inverse=root.matrix_world.inverted()
    if max(abs(float(v)-1.)for v in root.scale)>1.e-7:
        raise RuntimeError('Optics diagnostic must not scale the canonical E46')
    expected_basis=optics.camera_basis(frame)
    native_basis=[camera.matrix_world.to_3x3()@Vector(v)for v in ((1,0,0),(0,1,0),(0,0,-1))]
    error=max((native_basis[i]-Vector(expected_basis[i])).length for i in range(3))
    if error>2.e-6 or (camera.matrix_world.translation-Vector(optics.LOCATION)).length>2.e-6:
        raise RuntimeError('Native camera basis/location does not match fixed42 model')
    if (camera.data.type!='PERSP' or camera.data.sensor_fit!='VERTICAL' or
        abs(camera.data.lens-42.)>1.e-6 or abs(camera.data.sensor_height-36.)>1.e-6 or
        abs(camera.data.shift_x)+abs(camera.data.shift_y)>1.e-7):
        raise RuntimeError('Native S23 optics gate differs from diagnostic model')
    floor=bpy.data.objects.get('Sale road continuous surface')
    if floor is None or floor.type!='MESH':raise RuntimeError('Native sale-road support missing')
    bvh=BVHTree.FromPolygons([floor.matrix_world@v.co for v in floor.data.vertices],
        [tuple(p.vertices)for p in floor.data.polygons],all_triangles=False)
    wheels={};max_projection_error=0.
    for name,assembly in vehicle['wheels'].items():
        spin,steer=assembly['spin'],assembly['steer'];pivot=steer.matrix_world.translation
        slots={i for i,m in enumerate(spin.data.materials)
               if m and m.get('v01_source_material',m.name)=='tire-low'}
        ids={v for p in spin.data.polygons if p.material_index in slots for v in p.vertices}
        if not ids:raise RuntimeError('Canonical original tire-low surface missing')
        points=[spin.matrix_world@spin.data.vertices[i].co for i in ids]
        low=min(points,key=lambda v:v.z)
        hit,normal,index,_=bvh.ray_cast(Vector((pivot.x,pivot.y,.2)),Vector((0,0,-1)),.4)
        if hit is None or abs(hit.z)>2.e-5 or normal.z<.9999:
            raise RuntimeError('Diagnostic wheel is not supported by the original road')
        if abs(low.z-hit.z)>.003:
            raise RuntimeError('Diagnostic original tire is floating or penetrating road')
        q=world_to_camera_view(scene,camera,pivot);native=(q.x*1080,(1-q.y)*1920)
        pure=optics.project_world(frame,pivot)[:2]
        delta=math.dist(native,pure);max_projection_error=max(max_projection_error,delta)
        wheels[name]={'actual_pivot_world_m':list(pivot),'actual_pivot_car_m':list(inverse@pivot),
            'actual_lowest_tire_vertex_world_m':list(low),'native_floor_hit_world_m':list(hit),
            'floor_polygon_index':int(index),'floor_normal_world':list(normal),
            'actual_native_pivot_px1080':list(native),'pure_projection_error_px':delta,
            'spin_radians':float(spin.rotation_euler.x),'steer_radians':float(steer.rotation_euler.z),
            'wheel_speed_or_slip_approved':False}
    if max_projection_error>.02:raise RuntimeError('Pure/native camera projection mismatch')
    return {'schema':'S23_NATIVE_STATIC_OPTICS_AND_TIRE_SUPPORT_WITNESS',
        'native_camera_basis_error':error,'native_vs_pure_projection_max_error_px':max_projection_error,
        'actual_car_scale':list(root.scale),'actual_car_matrix_world':[list(r)for r in root.matrix_world],
        'floor_object':floor.name,'wheels':wheels,'quality_pass':False,
        'status':'NATIVE_CONSTRUCTION_ONLY_NOT_IMAGE_OR_MOTION_ACCEPTANCE'}


def apply_s23_pose_diagnostic(scene,result,frame):
    """Mutate only explicit diagnostic scene and refresh all dependent metadata.

    Requires the root driver's explicit request-list/stage guard. The helper
    independently refuses another shot, another stage, unsupported snapshots
    or repeated application. It never supplies an emitter-history callback.
    """
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .vehicle import refresh_vehicle_diagnostics
    from .interaction_registry import build_interaction_registry
    from .approach_car_refinement import _mesh_proof
    frame=int(frame)
    if (frame not in ALLOWED_FRAMES or result.get('shot_id')!='V01_S23' or
        scene.get('shot_id')!='V01_S23' or scene.get('car_reference_stage')!='env_canary'):
        raise RuntimeError('S23 static optics diagnostic requires explicit env_canary scope')
    if result.get('pose_diagnostic_only') or (scene.camera and scene.camera.get('s23_pose_diagnostic_only')):
        raise RuntimeError('S23 pose diagnostic already applied')
    if int(result.get('frame',-1))!=frame or int(scene.get('reference_frame',-1))!=frame:
        raise RuntimeError('Diagnostic frame identity differs from native scene')
    prebuild=result.get('s23_static_diagnostic_build')
    _validate_prebuild_contract(prebuild,frame)
    if _fx_objects(scene):
        raise RuntimeError('Static S23 prebuild exclusion left moving smoke or tire history in the scene')
    payload=json.loads(POSE_PATH.read_text());snapshot=next(r for r in payload['snapshots']if r['frame']==frame)
    roots=[o for o in scene.objects if o.get('asset_source_sha256')==SOURCE_SHA256 and o.get('shot_id')=='V01_S23']
    if len(roots)!=1:raise RuntimeError('Expected exactly one actual canonical E46 parent root')
    root=roots[0];camera=scene.camera
    if camera is None:raise RuntimeError('Actual scene camera missing')
    diagnostics=result.get('vehicle_diagnostics')
    if not diagnostics or diagnostics.get('source_sha256')!=SOURCE_SHA256:
        raise RuntimeError('Actual vehicle diagnostics source guard missing')
    wheels={}
    for name,row in diagnostics['wheels'].items():
        spin=bpy.data.objects.get(row['native_spin_name']);steer=bpy.data.objects.get(row['native_steer_name'])
        if spin is None or steer is None:raise RuntimeError('Native diagnostic wheel assembly missing')
        wheels[name]={'spin':spin,'steer':steer,'radius':float(spin.get('radiusMeters',.320332))}
    if set(wheels)!={'front_left','front_right','rear_left','rear_right'}:raise RuntimeError('Expected four native wheels')
    vehicle={'root':root,'wheels':wheels,'diagnostics':diagnostics,'detached_wheel':None}
    car_objects=_subtree(root);geometry_before=_geometry_digest(car_objects);fx=_fx_objects(scene)
    bpy.context.view_layer.update();allowed=set(car_objects+_subtree(camera)+fx)
    preserved=[(o,tuple(v for row in o.matrix_world for v in row),o.hide_render,o.data.as_pointer()if o.data else None)
               for o in scene.objects if o not in allowed]
    legacy={key:deepcopy(result.get(key))for key in ('vehicle_transform','camera','departure_motion_fit')}
    before_fx=[{'object_id':o.name,'hide_render_before':bool(o.hide_render)}for o in fx]
    root.location=snapshot['location_m'];root.rotation_euler.z=snapshot['yaw_radians']
    for name,assembly in wheels.items():
        assembly['spin'].rotation_euler.x=snapshot['static_wheel_phase_radians']
        assembly['steer'].rotation_euler.z=snapshot['steer_radians']if name.startswith('front')else 0.
    pose=optics.camera_pose(frame);camera.location=pose['location'];camera.rotation_mode='QUATERNION'
    camera.rotation_quaternion=(Vector(pose['target'])-Vector(pose['location'])).to_track_quat('-Z','Y')
    camera.data.lens=pose['lens'];camera.data.sensor_fit='VERTICAL';camera.data.sensor_height=36.
    camera.data.shift_x=camera.data.shift_y=0.
    scene.render.use_motion_blur=False
    for obj in fx:obj.hide_render=True;obj['excluded_from_s23_optics_diagnostic']=True
    bpy.context.view_layer.update()
    if _geometry_digest(car_objects)!=geometry_before:raise RuntimeError('Diagnostic changed canonical mesh/UV/material assignment')
    for obj,matrix,hidden,data in preserved:
        if (tuple(v for row in obj.matrix_world for v in row),obj.hide_render,obj.data.as_pointer()if obj.data else None)!=(matrix,hidden,data):
            raise RuntimeError('Diagnostic changed another world object: '+obj.name)
    result['vehicle_diagnostics']=refresh_vehicle_diagnostics(vehicle)
    result['vehicle_transform']={'location':list(root.location),'yaw_radians':float(root.rotation_euler.z),
        'wheel_spin_radians':snapshot['static_wheel_phase_radians'],'steer_radians':snapshot['steer_radians'],
        'axes':'front=-Y,left=+X,up=+Z','pose_diagnostic_only':True,'motion_approved':False}
    result['camera']={'location':list(camera.location),'rotation_euler':list(camera.matrix_world.to_euler('XYZ')),
        'rotation_mode':camera.rotation_mode,'rotation_quaternion':list(camera.rotation_quaternion),
        'lens_mm':camera.data.lens,'sensor_fit':camera.data.sensor_fit,'sensor_height_mm':camera.data.sensor_height,
        'shift_x':camera.data.shift_x,'shift_y':camera.data.shift_y,'local_optical_axis_roll_radians':0.,
        'calibration':'STATIC_OPTICS_DIAGNOSTIC_UNAPPROVED'}
    for row in result.get('interactions',[]):
        obj=bpy.data.objects.get(row['object_id'])
        if obj is None:raise RuntimeError('Interaction source object missing during diagnostic refresh')
        row.update(matrix_world=[list(r)for r in obj.matrix_world],matrix_local=[list(r)for r in obj.matrix_local],
                   world_position=list(obj.matrix_world.translation),parent_object_id=obj.parent.name if obj.parent else None,
                   pose_diagnostic_only=True,status='CURRENT_NATIVE_COORDINATES_DIAGNOSTIC_NOT_CONTACT_APPROVAL')
    result['interaction_registry']=build_interaction_registry(result,scene)
    scene['interaction_manifest']=json.dumps(result.get('interactions',[]),sort_keys=True)
    scene['interaction_registry_manifest']=json.dumps(result['interaction_registry'],sort_keys=True)
    # Preserve generated native-image schema/resource bookkeeping. Refresh
    # current compact projections instead of replacing its whole receipt.
    compact=result.get('approaching_compact_car')
    if compact and compact.get('root_object'):
        compact_root=bpy.data.objects.get(compact['root_object'])
        if compact_root is None:raise RuntimeError('Native compact root disappeared')
        compact['native_proof']=_mesh_proof(_subtree(compact_root),camera,scene)
        compact['projection_refreshed_for_optics_diagnostic']=True
        compact['status']='CONTEXT_UNREGISTERED_OPTICS_DIAGNOSTIC_NOT_VISUAL_APPROVAL'
        compact_root['approach_car_diagnostics_json']=json.dumps(compact,sort_keys=True)
    facade=result.get('city_facade_refinement')
    if facade:
        anchors={'facade_far_bottom':facade['facade']['layout']['front_a'],
                 'facade_near_bottom':facade['facade']['layout']['front_b']}
        for row in facade.get('palms',[]):
            label=row['root'][4:]if row['root'].startswith('S23 ')else row['root']
            for index,point in enumerate(row['curve_world_m']):anchors[label+' axis %02d'%index]=point
        facade['projected_anchors_px1080_and_camera_depth_m']={}
        for name,point in anchors.items():
            q=world_to_camera_view(scene,camera,Vector(point))
            facade['projected_anchors_px1080_and_camera_depth_m'][name]=[q.x*1080,(1-q.y)*1920,q.z]
        facade['camera_and_main_vehicle_unchanged']=False
        facade['projection_refreshed_for_optics_diagnostic']=True
        facade['status']='FIXED_WORLD_PRESERVED_CONTEXT_REGISTRATION_PENDING'
        if facade.get('source_office_root') and facade['source_office_root'] in bpy.data.objects:
            bpy.data.objects[facade['source_office_root']]['S23_exterior_refinement_json']=json.dumps(facade,sort_keys=True)
    excluded_receipts={}
    for key in ('departure_smoke_native_streams','departure_smoke_refinement','departure_contact_history'):
        if key in result:
            excluded_receipts[key]=result[key]
            result[key]={'status':'EXCLUDED_FROM_STATIC_OPTICS_ASSESSMENT','render_enabled':False,
                'reason':'Built from prior trajectory; it is not history for the diagnostic car pose.',
                'construction_snapshot_record':'s23_pose_diagnostic.excluded_legacy_construction_receipts.'+key}
    result['departure_motion_fit']={'status':'STATIC_SNAPSHOTS_ONLY_NO_MOTION_APPROVAL',
        'rejected_method':'Independent-pose PCHIP had178.4m/s2 acceleration; no new callback was integrated.'}
    witness=_native_witness(scene,camera,vehicle,frame)
    receipt={'schema':VERSION,'frame':frame,'pose_diagnostic_only':True,'motion_approved':False,
        'prebuild_history_exclusion':deepcopy(prebuild),
        'camera_model':pose['diagnostics'],'snapshot':snapshot,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'camera_module_sha256':hashlib.sha256(Path(optics.__file__).read_bytes()).hexdigest(),
        'snapshot_data_sha256':hashlib.sha256(POSE_PATH.read_bytes()).hexdigest(),
        'legacy_camera_and_pose_before_diagnostic':legacy,'native_witness':witness,
        'canonical_mesh_uv_material_digest':geometry_before,'geometry_and_material_assignments_preserved':True,
        'unchanged_world_object_count':len(preserved),'fixed_world_geometry_preserved':True,
        'fx_excluded_from_assessment':True,'excluded_objects':before_fx,
        'excluded_legacy_construction_receipts':excluded_receipts,
        'context_registration_applied':False,'context_registration_status':'SEPARATE_RIGID_WORLD_PROPOSAL_PENDING',
        'full_production_assembly_allowed':False,'quality_pass':False,
        'status':'STATIC_OPTICS_DIAGNOSTIC_ONLY_NATIVE_IMAGE_REVIEW_REQUIRED'}
    result['pose_diagnostic_only']=True;result['s23_pose_diagnostic']=receipt
    result['environment_status']='STATIC_OPTICS_DIAGNOSTIC_NOT_PRODUCTION';result['quality_pass']=False
    # Tag frame-owned objects, not a new Scene ID-property: common.clear_scene
    # retains Scene custom properties between frames. Existing owned scene
    # environment_status/quality_gate fields below already have reset coverage.
    camera['s23_pose_diagnostic_only']=True
    root['s23_pose_diagnostic_json']=json.dumps(receipt,sort_keys=True)
    scene['environment_status']='STATIC_OPTICS_DIAGNOSTIC_NOT_PRODUCTION'
    scene['quality_gate']='STATIC_OPTICS_DIAGNOSTIC_NO_MOTION_FX_OR_ENVIRONMENT_ACCEPTANCE'
    return receipt
