"""Guarded native pose diagnostic adapter for R15, never production motion.

Called after the normal environment builder has explicitly excluded the three
S23 smoke/history builders, before render. Current city geometry is measured
and preserved, but is unregistered to the new camera. No hidden floor is made.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,json,math,struct
from . import departure_contour_candidate_r15 as FIT
from . import widebody_rear_derivative_r13 as WIDE

VERSION='V01_S23_R15_JOINT_NATIVE_POSE_DIAGNOSTIC_01'
BUILD_SCHEMA='V01_S23_R15_JOINT_DIAGNOSTIC_PREBUILD_EXCLUSION_01'
ALLOWED_FRAMES=(500,512,515,525)
EXCLUDED=('legacy_s23_puff_streams','refine_departure_smoke','build_departure_tire_deposits')
ROAD_NAME='Sale road continuous surface'
SCENE_KEY='s23_joint_native_candidate_json'
VAN_SOURCE_SHA='543d6fbabe256106fbb85f0775cf27217b20f44dda4814866d8c7f9bc339b6dc'
VAN_DECODED_SHA='09d740d18601d1d18666cbfc9e45e0ee8b16beb8992e3a0f1cb6cb289d558176'
VAN_NAMES={'front_left':'wheel_FL','front_right':'wheel_FR','rear_left':'wheel_RL','rear_right':'wheel_RR'}
VAN_TANGENT_RADIUS_M=.3209599822759628


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def _subtree(root):
    result=[root]
    for ob in result:result.extend(ob.children)
    return result

def _matrix(ob):return [float(v)for row in ob.matrix_world for v in row]

def _mesh_digest(ob):
    import numpy as np
    if ob.type!='MESH':return None
    m=ob.data;h=hashlib.sha256();v=np.empty(len(m.vertices)*3,dtype='<f4');m.vertices.foreach_get('co',v);h.update(v.tobytes())
    for owner,field,n,dtype in((m.loops,'vertex_index',len(m.loops),'<u4'),(m.polygons,'loop_start',len(m.polygons),'<u4'),
        (m.polygons,'loop_total',len(m.polygons),'<u4'),(m.polygons,'material_index',len(m.polygons),'<u4')):
        a=np.empty(n,dtype=dtype);owner.foreach_get(field,a);h.update(a.tobytes())
    for layer in m.uv_layers:
        a=np.empty(len(layer.data)*2,dtype='<f4');layer.data.foreach_get('uv',a);h.update(layer.name.encode());h.update(a.tobytes())
    h.update(json.dumps([slot.material.name if slot.material else None for slot in ob.material_slots]).encode())
    return h.hexdigest()

def _capture(objects):
    return {ob.name:{'type':ob.type,'parent':ob.parent.name if ob.parent else None,
        'matrix_world':_matrix(ob),'mesh_sha256':_mesh_digest(ob)}for ob in sorted(objects,key=lambda o:o.name)}

def _vehicle(scene,result):
    import bpy
    from mathutils import Vector
    roots=[o for o in scene.objects if o.get('asset_source_sha256')==WIDE.SOURCE_SHA256 and o.get('vehicle_state')=='clean']
    if len(roots)!=1:raise RuntimeError('R15 requires one actual locked clean E46 root')
    root=roots[0];diag=json.loads(root.get('vehicle_diagnostics_json','{}'))
    if diag.get('source_sha256')!=WIDE.SOURCE_SHA256 or result.get('vehicle_diagnostics',{}).get('source_sha256')!=WIDE.SOURCE_SHA256:
        raise RuntimeError('R15 actual vehicle/receipt asset provenance mismatch')
    owned=set(_subtree(root));wheels={}
    if set(diag.get('wheels',{}))!=set(WIDE.SOURCE_PIVOTS):raise RuntimeError('R15 wheel diagnostic set changed')
    bpy.context.view_layer.update();inverse=root.matrix_world.inverted()
    for name,row in diag['wheels'].items():
        spin=bpy.data.objects.get(row['native_spin_name']);steer=bpy.data.objects.get(row['native_steer_name'])
        if spin not in owned or steer not in owned or spin.type!='MESH' or spin.parent is not steer:
            raise RuntimeError('R15 exact native wheel assembly missing: '+name)
        radius=float(spin.get('radiusMeters',0.))
        if not .319<=radius<=.323:raise RuntimeError('R15 tire radius changed')
        if (inverse@steer.matrix_world.translation-Vector(WIDE.SOURCE_PIVOTS[name])).length>1e-5:
            raise RuntimeError('R15 requires incoming original native hub, not an already widened/retimed wheel')
        wheels[name]={'spin':spin,'steer':steer,'radius':radius}
    anchors={o['object_id']:o for o in owned if o.name.startswith('V01_ANCHOR_') and o.get('object_id')}
    required={'rear_wheel_left','rear_wheel_right','front_wheel_left','front_wheel_right'}
    if not required.issubset(anchors):raise RuntimeError('R15 exact native wheel anchors missing')
    return {'root':root,'objects':[o for o in owned if o is not root],'wheels':wheels,'anchors':anchors,
        'source_sha256':WIDE.SOURCE_SHA256,'diagnostics':diag,'detached_wheel':None,'sill_support':None}

def _support(scene,groups):
    """Measure the real unchanged road; misses remain explicit in diagnostics."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    road=scene.objects.get(ROAD_NAME)
    if road is None or road.type!='MESH':raise RuntimeError('Existing native city road mesh is missing')
    bpy.context.view_layer.update()
    tree=BVHTree.FromPolygons([road.matrix_world@v.co for v in road.data.vertices],
        [tuple(p.vertices)for p in road.data.polygons],all_triangles=False)
    rows={}
    for kind,wheels in groups.items():
        rows[kind]={}
        for name,pivot in wheels.items():
            hub=pivot.matrix_world.translation;hit,normal,index,_=tree.ray_cast(Vector((hub.x,hub.y,.75)),Vector((0,0,-1)),1.5)
            meshes=[o for o in _subtree(pivot)if o.type=='MESH']
            if not meshes:raise RuntimeError('Diagnostic wheel lost its real source meshes')
            low=min(float((o.matrix_world@v.co).z)for o in meshes for v in o.data.vertices)
            ok=hit is not None and abs(hit.z)<2e-5 and normal.z>.9999 and abs(low-hit.z)<.007
            rows[kind][name]={'pivot':pivot.name,'hub_world_m':list(hub),'lowest_native_vertex_z_m':low,
                'road_object':road.name,'road_polygon':int(index)if index is not None else None,
                'floor_hit_world':list(hit)if hit is not None else None,'floor_normal':list(normal)if normal is not None else None,
                'native_support_pass':bool(ok),'support_gap_m':low-hit.z if hit is not None else None,
                'status':'MEASURED_CURRENT_WORLD_UNREGISTERED'if ok else'CURRENT_WORLD_SUPPORT_MISS_NOT_CONCEALED'}
    return {'road_object':road.name,'road_mesh_sha256':_mesh_digest(road),'road_matrix_world':_matrix(road),
        'world_registration':'UNREGISTERED_TO_R15_CAMERA_AND_TRAFFIC','world_geometry_changed':False,
        'all_native_tires_supported':all(r['native_support_pass']for g in rows.values()for r in g.values()),
        'wheel_records':rows,'diagnostic_support_miss_is_not_production_guard_approval':True}

def _apply_van(scene,frame):
    import bpy
    from mathutils import Quaternion,Vector
    from . import common as C
    from .location_city import VAN_Y_KEYS,sample_street_motion
    root=scene.objects.get('Sale reference passing white van')
    if (root is None or root.type!='EMPTY' or root.get('asset_id')!='kei-van'
        or 'native_dimensions' not in root):
        raise RuntimeError('R15 requires the exact licensed native white van root, not its wheel empties')
    owned=_subtree(root);entry=C._entry('kei-van');path=C.REPO/Path(entry['path']).parent/'decoded/kei-van.glb'
    if entry['sha256']!=VAN_SOURCE_SHA or _sha(path)!=VAN_DECODED_SHA:
        raise RuntimeError('R15 van source identity changed')
    state=FIT.traffic_state('van',frame);scale=state['asset_scale']
    if max(abs(float(a)-b)for a,b in zip(root.scale,scale))>1e-6:raise RuntimeError('R15 may not resize the van')
    old_y=sample_street_motion(VAN_Y_KEYS,frame)[0]
    if abs(root.location.y-old_y)>1e-4 or abs(root.rotation_euler.z)>1e-6:
        raise RuntimeError('R15 van must follow the expected unchanged builder before override')
    before={'matrix_world':_matrix(root),'reference_motion':root.get('reference_motion'),
        'cross_cut_path_continuous':root.get('cross_cut_path_continuous')}
    data=path.read_bytes();size=struct.unpack_from('<I',data,12)[0];gltf=json.loads(data[20:20+size]);nodes={n.get('name'):n for n in gltf['nodes']}
    base={};wheels={};old_angle=(VAN_Y_KEYS[0][1][0]-old_y)/.285
    for name,native in VAN_NAMES.items():
        found=[o for o in owned if o.name.split('.')[0]==native]
        if len(found)!=1:raise RuntimeError('R15 van native wheel alias changed')
        ob=found[0];node=nodes[native]
        if 'matrix'in node:raise RuntimeError('R15 van source wheel quaternion convention changed')
        x,y,z,w=node.get('rotation',(0.,0.,0.,1.));q=Quaternion((w,x,-z,y));q.normalize()
        incoming=ob.matrix_basis.to_quaternion();expected=(q,q@Quaternion((1,0,0),old_angle))
        angular_error=min(2*math.acos(min(1.,abs(incoming.normalized().dot(p.normalized()))))for p in expected)
        if angular_error>1e-4:
            raise RuntimeError('R15 van wheel base is not source orientation or the exact legacy spin')
        base[name]=(ob,q);wheels[name]=ob
    meshes_before={o.name:_mesh_digest(o)for o in owned if o.type=='MESH'}
    root.location=state['location_m'];root.rotation_mode='XYZ';root.rotation_euler.z=state['yaw_radians']
    bpy.context.view_layer.update();inverse=root.matrix_world.inverted();records={};distance=state['speed_m_per_s']*(frame-500)/24
    for name,(ob,q)in base.items():
        ob.rotation_mode='QUATERNION';ob.rotation_quaternion=q;bpy.context.view_layer.update()
        axis=(inverse.to_3x3()@ob.matrix_world.to_3x3()@Vector((1,0,0))).normalized()
        if abs(axis.x)<.99:raise RuntimeError('R15 source van wheel axle is no longer transverse')
        sign=1. if axis.x>0 else-1.;angle=sign*distance/VAN_TANGENT_RADIUS_M
        ob.rotation_quaternion=q@Quaternion((1,0,0),angle)
        records[name]={'object':ob.name,'source_base_quaternion':list(q),'local_axle_sign':sign,
            'signed_travel_from500_m':distance,'applied_spin_rad':angle,'phase_origin_frame':500,
            'source_fore_aft_tangent_radius_m':VAN_TANGENT_RADIUS_M,'native_source_orientation_recovered':True}
    if any(_mesh_digest(bpy.data.objects[n])!=digest for n,digest in meshes_before.items()):raise RuntimeError('R15 van motion changed geometry/UV/material slots')
    root['cross_cut_path_continuous']=False;root['trajectory_status']='R15_STATIC_DIAGNOSTIC500_533_PRE500_OPEN'
    root['reference_motion']='R15 constant world velocity, same frame clock as hero; pre500 staging unverified'
    return root,owned,wheels,{'source_sha256':VAN_SOURCE_SHA,'decoded_sha256':VAN_DECODED_SHA,
        'pre_override':before,'state':state,'wheels':records,'mesh_geometry_preserved':True,'scale_preserved':True}

def _apply_yaris(scene,frame,original,camera):
    import bpy
    from mathutils import Quaternion
    from . import approach_yaris_refinement as Y
    from .approach_car_refinement import _mesh_proof
    root=scene.objects.get(original.get('root_object',''))
    if (root is None or root.get('asset_id')!=Y.ASSET_ID or root.get('source_glb_sha256')!=Y.SOURCE_GLB_SHA256
        or original.get('source_glb_sha256')!=Y.SOURCE_GLB_SHA256 or int(original.get('state',{}).get('frame',-1))!=frame):
        raise RuntimeError('R15 Yaris exact native builder receipt/source/frame missing')
    state=FIT.traffic_state('yaris',frame);scale=state['asset_scale']
    if max(abs(float(x)-scale)for x in root.scale)>1e-6:raise RuntimeError('R15 may not resize Yaris to avoid overlap')
    owned=_subtree(root);ownedset=set(owned);before={o.name:_mesh_digest(o)for o in owned if o.type=='MESH'};wheels={};records=[]
    rows=original.get('wheel_partitions',[])
    if {r['id']for r in rows}!=set(Y.WHEELS):raise RuntimeError('R15 Yaris native wheel partitions missing')
    distance=state['speed_m_per_s']*(frame-500)/24
    for row in rows:
        pivot=scene.objects.get(row['pivot']);mesh=scene.objects.get(row['mesh_object']);name=row['id']
        if pivot not in ownedset or mesh not in ownedset or mesh.parent is not pivot:raise RuntimeError('R15 Yaris partition lost exact native ownership')
        if (len(mesh.data.vertices),len(mesh.data.polygons))!=(Y.WHEELS[name]['vertices'],Y.WHEELS[name]['faces']):raise RuntimeError('R15 Yaris wheel source topology changed')
        angle=distance/(Y.WHEELS[name]['radius']*scale);pivot.rotation_mode='QUATERNION';pivot.rotation_quaternion=Quaternion((1,0,0),angle)
        wheels[name]=pivot;records.append({'id':name,'pivot':pivot.name,'mesh_object':mesh.name,
            'signed_travel_from500_m':distance,'spin_rad':angle,'phase_origin_frame':500,'steer_rad':0.})
    root.location=state['location_m'];root.rotation_mode='XYZ';root.rotation_euler.z=state['yaw_radians'];bpy.context.view_layer.update()
    if any(_mesh_digest(scene.objects[n])!=digest for n,digest in before.items()):raise RuntimeError('R15 Yaris motion changed source geometry/UV/materials')
    receipt=deepcopy(original);receipt['pre_R15_motion_override']={'state':receipt['state'],'native_proof':receipt['native_proof']}
    receipt['state']=state;receipt['R15_wheel_motion']=records;receipt['native_proof']=_mesh_proof(owned,camera,scene)
    receipt['R15_source_geometry_and_fixed_scale_preserved']=True;receipt['pose_diagnostic_only']=True
    root['approach_car_diagnostics_json']=json.dumps(receipt,sort_keys=True)
    return root,owned,wheels,receipt

def apply_s23_joint_candidate(scene,result,frame):
    import bpy
    from mathutils import Vector
    from . import departure_wheel_motion_r13 as OLD
    from .vehicle import refresh_vehicle_diagnostics
    from .approach_car_refinement import _mesh_proof
    from .interaction_registry import build_interaction_registry
    if isinstance(frame,bool)or float(frame)not in ALLOWED_FRAMES:raise ValueError('R15 native diagnostics are limited to500/512/515/525')
    frame=int(frame);decl=result.get('s23_joint_diagnostic_build',{})
    if (decl.get('schema')!=BUILD_SCHEMA or decl.get('enabled')is not True
        or decl.get('frame_zero_based')!=frame or tuple(decl.get('excluded_builders',()))!=EXCLUDED
        or decl.get('production_history_guard_unchanged')is not True
        or decl.get('production_motion_callback_supplied')is not False
        or decl.get('native_static_candidate_only')is not True
        or result.get('shot_id')!='V01_S23' or result.get('frame')!=frame):
        raise RuntimeError('R15 requires the explicit pose-only prebuild exclusion contract')
    if scene.get(SCENE_KEY):raise RuntimeError('R15 native joint adapter already applied')
    forbidden=('departure_smoke_refinement','departure_contact_history','departure_smoke_native_streams')
    if any(k in result for k in forbidden):raise RuntimeError('R15 may not hide/remove already-built production history')
    if any(o.type=='VOLUME' or o.name.startswith('S23 R12 persistent rear deposit ')or 'birth_phase'in o for o in scene.objects):
        raise RuntimeError('R15 prebuild smoke/deposit exclusion did not take effect')
    vehicle=_vehicle(scene,result);root=vehicle['root'];camera=scene.camera
    if camera is None or camera.type!='CAMERA':raise RuntimeError('R15 actual render camera missing')
    current_yaris=result.get('approaching_compact_car',{})
    # Exact preserved world transforms are checked after the isolated owned
    # roots/camera move. No part of the city is placed from camera coordinates.
    prospective=set(_subtree(root))|set(_subtree(camera))
    for o in scene.objects:
        if o.type=='EMPTY' and o.get('asset_id')in('kei-van','approaching-yaris-2020'):prospective.update(_subtree(o))
    world_before={o.name:_matrix(o)for o in scene.objects if o not in prospective}
    road=scene.objects.get(ROAD_NAME)
    if road is None:raise RuntimeError('R15 original road is required for explicit world measurement')
    road_hash=_mesh_digest(road)
    prior={k:deepcopy(result.get(k))for k in('camera','vehicle_transform','vehicle_diagnostics','departure_motion_fit',
        'departure_individual_wheel_motion','approaching_compact_car','interactions','interaction_registry')}
    state=FIT.vehicle_state(frame);optics=FIT.camera_pose(frame);old_z=float(root.location.z)-float(result['vehicle_transform']['location'][2])
    if abs(old_z)>.001:raise RuntimeError('R15 native floor correction unexpectedly large')
    root.location=(state['location'][0],state['location'][1],state['location'][2]+old_z)
    root.rotation_mode='XYZ';root.rotation_euler.z=state['yaw'];bpy.context.view_layer.update()
    derivative=WIDE.apply_joint_candidate(vehicle,FIT.derivative_joint_contract())
    wheel=FIT.wheel_motion_state(frame);origin=OLD.wheel_motion_state(500)['wheels']
    for name,assembly in vehicle['wheels'].items():
        row=wheel['wheels'][name];radius=float(assembly['radius']);angle=(origin[name]['distance_m']+row['distance_from500_m'])/radius
        assembly['spin'].rotation_mode='XYZ';assembly['spin'].rotation_euler.x=angle
        assembly['steer'].rotation_mode='XYZ';assembly['steer'].rotation_euler.z=row['steer_rad']
        row.update(applied_spin_rad=angle,applied_radius_m=radius,
            phase_origin_source='Retained original native R13 F500 angle, no pre500 motion claim',phase_origin_spin_rad=origin[name]['distance_m']/radius)
    camera.location=optics['location'];camera.rotation_mode='QUATERNION'
    camera.rotation_quaternion=(Vector(optics['target'])-Vector(optics['location'])).to_track_quat('-Z','Y')
    camera.data.lens=optics['lens'];camera.data.sensor_fit='VERTICAL';camera.data.sensor_height=36.;camera.data.shift_x=0.;camera.data.shift_y=0.
    van_root,van_objects,van_wheels,van_receipt=_apply_van(scene,frame)
    yaris_root,yaris_objects,yaris_wheels,yaris_receipt=_apply_yaris(scene,frame,current_yaris,camera)
    bpy.context.view_layer.update();refresh_vehicle_diagnostics(vehicle)
    if _mesh_digest(road)!=road_hash:raise RuntimeError('R15 changed the old world road mesh')
    for name,matrix in world_before.items():
        if name not in scene.objects or max(abs(a-b)for a,b in zip(_matrix(scene.objects[name]),matrix))>2e-6:
            raise RuntimeError('R15 joint adapter changed unowned world geometry transform: '+name)
    support=_support(scene,{'ego':{n:a['steer']for n,a in vehicle['wheels'].items()},'van':van_wheels,'yaris':yaris_wheels})
    for row in result.get('interactions',[]):
        obj=scene.objects.get(row['object_id'])
        if obj is None:raise RuntimeError('R15 registered interaction object disappeared')
        row['matrix_world']=[list(v)for v in obj.matrix_world];row['matrix_local']=[list(v)for v in obj.matrix_local];row['world_position']=list(obj.matrix_world.translation)
        row['status']='POSE_DIAGNOSTIC_ONLY_WORLD_AND_CHARACTERS_UNREGISTERED'
    result['pre_R15_joint_diagnostic']=prior
    result['departure_motion_fit']={'vehicle':state,'camera':optics,'status':'STATIC_DIAGNOSTIC_MOTION_REJECTED','motion_pass':False,'visual_pass':False}
    result['departure_individual_wheel_motion']=wheel;result['vehicle_diagnostics']=vehicle['diagnostics'];result['approaching_compact_car']=yaris_receipt
    result['vehicle_transform']={'location':list(root.location),'yaw_radians':state['yaw'],'axes':'front=-Y,left=+X,up=+Z','pose_diagnostic_only':True}
    result['camera']={'location':list(camera.location),'rotation_euler':list(camera.rotation_euler),'rotation_mode':camera.rotation_mode,
        'rotation_quaternion':list(camera.rotation_quaternion),'lens_mm':camera.data.lens,'sensor_fit':camera.data.sensor_fit,'sensor_height_mm':camera.data.sensor_height,
        'shift_x':camera.data.shift_x,'shift_y':camera.data.shift_y,'local_optical_axis_roll_radians':0.,'calibration':'R15_POSE_DIAGNOSTIC_ONLY'}
    result['pose_diagnostic_only']=True;result['quality_pass']=False
    result['status']='POSE_DIAGNOSTIC_ONLY_NOT_ENVIRONMENT_ACCEPTANCE'
    result['pending_quality_items']=list(result.get('pending_quality_items',[]))+['R15_motion_rejected_62_m_s2','R15_world_geometry_unregistered','R15_front_shape_and_508_roof_holdouts_failed','R15_S22_bridge_not_implemented']
    result['interaction_registry']=build_interaction_registry(result,scene)
    result['interaction_registry']['pose_diagnostic_only']=True
    scene['interaction_manifest']=json.dumps(result['interactions']);scene['interaction_registry_manifest']=json.dumps(result['interaction_registry'])
    owned=set(_subtree(root))|set(_subtree(camera))|set(van_objects)|set(yaris_objects)
    witness=_capture(owned)
    receipt={'schema':VERSION,'frame_zero_based':frame,'pose_diagnostic_only':True,'native_static_candidate_only':True,
        'motion_status':'REJECTED_PEAK62_2029787474_M_S2','motion_pass':False,'visual_pass':False,'world_registration':'UNREGISTERED',
        'candidate_payload_sha256':FIT.CANDIDATE_SHA256,'candidate_evaluator_sha256':_sha(FIT.__file__),'adapter_sha256':_sha(__file__),
        'single_solve_result_sha256':FIT.candidate_data()['single_solve_result_sha256'],
        'source_asset_sha256':WIDE.SOURCE_SHA256,'pivot_contract_sha256':FIT.PIVOT_CONTRACT_SHA256,
        'derivative':derivative,'hero_state':state,'hero_native_mesh_proof':_mesh_proof(vehicle['objects'],camera,scene),
        'hero_individual_wheels':wheel,'van':van_receipt,'yaris':yaris_receipt,'native_current_road_measurement':support,
        'world_objects_preserved_count':len(world_before),'world_geometry_remapped':False,'camera_world_points_were_not_meshes':True,
        'native_witness':witness,'allowed_frames':list(ALLOWED_FRAMES),'prebuild_exclusion':deepcopy(decl),
        'scope_limits':['Static geometry/pose diagnostic only; production and final assemblers must reject these frames.',
          'Actual old road support misses are reported; no floor is inserted and no production support/history guard is weakened.',
          'Pre500 continuity is unimplemented. OldF500 hero wheel phase is only an angular origin, not a launch-history claim.',
          'Old source/background props stay at their actual native world transforms and are unregistered to this camera.']}
    result['s23_joint_native_candidate']=receipt;scene[SCENE_KEY]=json.dumps(receipt,sort_keys=True)
    scene['pose_diagnostic_only']=True
    return receipt


def verify_s23_joint_candidate(scene,frame):
    """Read-only save/reopen witness check; no mutation or geometry creation."""
    if not scene.get(SCENE_KEY):raise RuntimeError('R15 native witness missing on reopen')
    receipt=json.loads(scene[SCENE_KEY])
    if (receipt.get('schema')!=VERSION or receipt.get('frame_zero_based')!=int(frame)
        or receipt.get('candidate_payload_sha256')!=FIT.CANDIDATE_SHA256
        or receipt.get('candidate_evaluator_sha256')!=_sha(FIT.__file__)
        or receipt.get('adapter_sha256')!=_sha(__file__)
        or receipt.get('pose_diagnostic_only')is not True):
        raise RuntimeError('R15 save/reopen provenance changed')
    maximum=0.
    for name,witness in receipt['native_witness'].items():
        ob=scene.objects.get(name)
        if ob is None or ob.type!=witness['type'] or (ob.parent.name if ob.parent else None)!=witness['parent']:
            raise RuntimeError('R15 native object/parent missing after reopen: '+name)
        err=max(abs(a-b)for a,b in zip(_matrix(ob),witness['matrix_world']));maximum=max(maximum,err)
        if err>2e-5 or _mesh_digest(ob)!=witness['mesh_sha256']:
            raise RuntimeError('R15 native object transform/geometry changed after reopen: '+name)
    road=scene.objects.get(ROAD_NAME);r=receipt['native_current_road_measurement']
    if road is None or _mesh_digest(road)!=r['road_mesh_sha256'] or max(abs(a-b)for a,b in zip(_matrix(road),r['road_matrix_world']))>2e-5:
        raise RuntimeError('R15 preserved current-world road changed after reopen')
    return {'schema':VERSION,'frame_zero_based':int(frame),'save_reopen_native_witness_pass':True,
        'native_object_count':len(receipt['native_witness']),'matrix_max_error':maximum,
        'pose_diagnostic_only':True,'world_registration':'UNREGISTERED','motion_pass':False,'visual_pass':False}
