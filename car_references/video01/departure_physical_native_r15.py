"""Inactive, F515-only native bridge for common physical time and fresh smoke.

This is a new diagnostic contract. It neither calls the old pose-only public
adapter nor weakens the original stock wheel/history guard. The actual old
world stays unregistered; all present tires and every smoke/deposit contact
must nevertheless be supported by its real mesh before a VDB is produced.
"""
from copy import deepcopy
from pathlib import Path
import hashlib
import json

from . import departure_contour_candidate_r15 as FIT
from . import departure_physical_clock_r15 as CLOCK
from . import departure_physical_smoke_r15 as SMOKE
from . import departure_physical_native_history_r15 as HISTORY
from . import departure_physical_native_smoke_r15 as VDB
from . import departure_joint_native_r15 as BIND
from . import departure_wheel_motion_r13 as PHASE
from . import widebody_rear_derivative_r13 as WIDE
from . import rear_damper_partition_r02 as DAMPER

VERSION = 'V01_S23_R15_PHYSICAL_CLOCK_NATIVE_DIAGNOSTIC_01'
BUILD_SCHEMA = 'V01_S23_R15_PHYSICAL_CLOCK_DIAGNOSTIC_PREBUILD_01'
BUILD_KEY = 's23_physical_clock_diagnostic_build'
SCENE_KEY = 's23_physical_clock_native_json'
RESULT_KEY = 's23_physical_clock_native'
ALLOWED_FRAMES = (515,)
EXCLUDED = ('legacy_s23_puff_streams', 'refine_departure_smoke', 'build_departure_tire_deposits')
FROZEN = {
    'departure_contour_candidate_r15.py': '2d02ed7d42268cdb074ee8bd1d70935246c23823e6585ac2fda66d70c5325470',
    'departure_physical_clock_r15.py': '7f813dd4b62f9dd963dbf025236917c989f543ebb8c4cd39d760a834f7af2ad4',
    'departure_physical_smoke_r15.py': 'c205fe1dfdb3376682e56ec7a190cbbdc3caaa029fee07e48a9f720480c85adf',
    'departure_joint_native_r15.py': '9ef0d2393e8f744754b7c02a1af6469a2cfb059c11d60505f092221c4f585a65',
    'departure_wheel_motion_r13.py': '8d7d6a33de8edbe6d8c4a12129cd2d15808ea295708d73de0a254290cd9e32be',
    'departure_contact_history.py': HISTORY.OLD_SOURCE_SHA256,
    'departure_smoke_vdb.py': SMOKE.FIELD_SHA256,
    'departure_smoke_eddies.py': SMOKE.RECIPE_SHA256,
    'departure_smoke_vdb_convert.py': VDB.CONVERTER_SHA256,
    'departure_smoke_refinement.py': VDB.SETTINGS_SHA256,
    'widebody_rear_derivative_r13.py': '20bac1984e2f403c3d0389680e52007a6bcc1ca15ff31e82a8722f9fbc639182',
    'rear_damper_partition_r02.py': '5d1f88ad7cc8c60fd037f9985ed75c0dadf8a24ef1d99c5e0d2b1a31e43f489f',
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_contract():
    folder = Path(__file__).parent
    for name, expected in FROZEN.items():
        if _sha(folder/name) != expected:
            raise RuntimeError('Physical native bridge frozen dependency changed: '+name)
    source = dict(FROZEN)
    for module in (HISTORY, VDB):
        source[Path(module.__file__).name] = _sha(module.__file__)
    source[Path(__file__).name] = _sha(__file__)
    FIT.candidate_data()
    return {'files': source, 'candidate_payload_sha256': FIT.CANDIDATE_SHA256,
            'clock_contract_sha256': CLOCK.CLOCK_SHA256, 'contact_contract_sha256': CLOCK.CONTACT_SHA256,
            'pivot_contract_sha256': FIT.PIVOT_CONTRACT_SHA256}


def prebuild_contract(frame):
    if isinstance(frame, bool) or float(frame) not in ALLOWED_FRAMES:
        raise ValueError('Physical native diagnostic scope is F515 only; world registration is open')
    return {'schema': BUILD_SCHEMA, 'enabled': True, 'frame_zero_based': int(frame),
            'excluded_builders': list(EXCLUDED), 'production_history_guard_unchanged': True,
            'production_motion_callback_supplied': False,
            'common_physical_clock_sha256': CLOCK.CLOCK_SHA256,
            'candidate_payload_sha256': FIT.CANDIDATE_SHA256,
            'inferred_latent_S23_history': True, 'native_diagnostic_only': True,
            'ordinary_and_final_assembly_allowed': False}


def validate_prebuild(result, frame):
    expected = prebuild_contract(frame)
    if result.get(BUILD_KEY) != expected or result.get('shot_id') != 'V01_S23' or result.get('frame') != frame:
        raise RuntimeError('Physical bridge requires its exact explicit prebuild contract')
    forbidden = ('s23_joint_diagnostic_build', 's23_static_diagnostic_build',
                 's23_joint_native_candidate', 'departure_smoke_refinement',
                 'departure_contact_history', 'departure_smoke_native_streams')
    if any(k in result for k in forbidden):
        raise RuntimeError('Physical native candidate cannot mix old pose/history contracts')
    return expected


def _physical_traffic(scene, camera, frame, old_yaris):
    """Reuse exact licensed bindings, then evaluate spin and state in real tau."""
    import bpy
    from mathutils import Quaternion
    from . import approach_yaris_refinement as Y
    van, van_objects, van_wheels, van_receipt = BIND._apply_van(scene, frame)
    yaris, yaris_objects, yaris_wheels, yaris_receipt = BIND._apply_yaris(scene, frame, old_yaris, camera)
    tau = CLOCK.physical_time(frame)
    vs, ys = CLOCK.traffic_state('van', frame), CLOCK.traffic_state('yaris', frame)
    van_receipt['spatial_binding_state_screen_clock'] = deepcopy(van_receipt['state'])
    van_receipt['state'] = vs
    van.location, van.rotation_euler.z = vs['location_m'], vs['yaw_radians']
    for name, row in van_receipt['wheels'].items():
        distance = vs['speed_m_per_s']*tau
        angle = row['local_axle_sign']*distance/BIND.VAN_TANGENT_RADIUS_M
        wheel = van_wheels[name]
        wheel.rotation_mode = 'QUATERNION'
        wheel.rotation_quaternion = Quaternion(row['source_base_quaternion'])@Quaternion((1, 0, 0), angle)
        row.update(signed_travel_from500_m=distance, applied_spin_rad=angle,
                   physical_time_seconds=tau, clock_contract_sha256=CLOCK.CLOCK_SHA256)
    van['reference_motion'] = 'R15 common physical clock; latent S23 history inferred, S22 continuity unproven'
    van['trajectory_status'] = VERSION
    van_receipt['clock_contract_sha256'] = CLOCK.CLOCK_SHA256
    yaris_receipt['spatial_binding_state_screen_clock'] = deepcopy(yaris_receipt['state'])
    yaris_receipt['state'] = ys
    yaris.location, yaris.rotation_euler.z = ys['location_m'], ys['yaw_radians']
    rows = []
    for row in yaris_receipt.pop('R15_wheel_motion'):
        row = deepcopy(row)
        distance = ys['speed_m_per_s']*tau
        angle = distance/(Y.WHEELS[row['id']]['radius']*ys['asset_scale'])
        pivot = yaris_wheels[row['id']]
        pivot.rotation_mode = 'QUATERNION'
        pivot.rotation_quaternion = Quaternion((1, 0, 0), angle)
        row.update(signed_travel_from500_m=distance, spin_rad=angle,
                   physical_time_seconds=tau, clock_contract_sha256=CLOCK.CLOCK_SHA256)
        rows.append(row)
    yaris_receipt['physical_clock_wheels'] = rows
    yaris_receipt['clock_contract_sha256'] = CLOCK.CLOCK_SHA256
    yaris['approach_car_diagnostics_json'] = json.dumps(yaris_receipt, sort_keys=True)
    bpy.context.view_layer.update()
    return (van, van_objects, van_wheels, van_receipt), (yaris, yaris_objects, yaris_wheels, yaris_receipt)


def _deposits_witness(scene, deposit_receipt):
    import struct
    proof = {}
    for row in deposit_receipt['deposits'].values():
        obj = scene.objects.get(row['object'])
        if obj is None or obj.type != 'MESH':
            raise RuntimeError('Physical deposit native mesh disappeared')
        attributes = {}
        for label in ('physical_birth_seconds', 'physical_age_seconds'):
            attr = obj.data.attributes.get(label)
            if attr is None or attr.domain != 'POINT' or attr.data_type != 'FLOAT' or len(attr.data) != len(obj.data.vertices):
                raise RuntimeError('Physical deposit lost its native physical time attributes')
            raw = b''.join(struct.pack('<f', item.value) for item in attr.data)
            attributes[label] = hashlib.sha256(raw).hexdigest()
        proof[obj.name] = {'clock_contract_sha256': obj.get('clock_contract_sha256'),
                           'physical_time_seconds': obj.get('physical_time_seconds'), 'attributes': attributes}
        if obj.get('clock_contract_sha256') != CLOCK.CLOCK_SHA256:
            raise RuntimeError('Physical deposit object has a mixed clock')
    return proof


def apply_s23_physical_clock_candidate(scene, result, frame):
    import bpy
    from mathutils import Vector
    from .vehicle import refresh_vehicle_diagnostics
    from .approach_car_refinement import _mesh_proof
    from .interaction_registry import build_interaction_registry
    decl = validate_prebuild(result, frame)
    sources = source_contract()
    frame = int(frame)
    if scene.get(SCENE_KEY) or scene.get(BIND.SCENE_KEY):
        raise RuntimeError('Physical native adapter already applied or old pose adapter present')
    if any(o.type == 'VOLUME' or 'birth_phase' in o
           or o.name.startswith(('Departure tire trace ', HISTORY.OLD.PREFIX, HISTORY.PREFIX)) for o in scene.objects):
        raise RuntimeError('Physical prebuild exclusion did not prevent legacy smoke/deposits')
    vehicle = BIND._vehicle(scene, result)
    root, camera = vehicle['root'], scene.camera
    if camera is None or camera.type != 'CAMERA':
        raise RuntimeError('Physical native candidate needs the actual render camera')
    prospective = set(BIND._subtree(root)) | set(BIND._subtree(camera))
    for obj in scene.objects:
        if obj.type == 'EMPTY' and obj.get('asset_id') in ('kei-van', 'approaching-yaris-2020'):
            prospective.update(BIND._subtree(obj))
    world_before = BIND._capture([o for o in scene.objects if o not in prospective])
    prior = {k: deepcopy(result.get(k)) for k in ('camera', 'vehicle_transform', 'vehicle_diagnostics',
             'departure_motion_fit', 'departure_individual_wheel_motion', 'approaching_compact_car')}
    state, optics = CLOCK.vehicle_state(frame), CLOCK.camera_state(frame)
    root.location = state['location']
    root.rotation_mode = 'XYZ'
    root.rotation_euler.z = state['yaw']
    bpy.context.view_layer.update()
    derivative = WIDE.apply_joint_candidate(vehicle, FIT.derivative_joint_contract())
    wheel_motion = CLOCK.wheel_motion_state(frame)
    origin = PHASE.wheel_motion_state(500)['wheels']
    for name, assembly in vehicle['wheels'].items():
        row = wheel_motion['wheels'][name]
        radius = float(assembly['radius'])
        angle = (origin[name]['distance_m']+row['distance_from500_m'])/radius
        assembly['spin'].rotation_mode = 'XYZ'
        assembly['spin'].rotation_euler.x = angle
        assembly['steer'].rotation_mode = 'XYZ'
        assembly['steer'].rotation_euler.z = row['steer_rad']
        row.update(applied_spin_rad=angle, applied_radius_m=radius,
                   phase_origin_spin_rad=origin[name]['distance_m']/radius,
                   phase_origin_source='Retained R13 F500 angular origin; no S22 motion claim')
    camera.location = optics['location']
    camera.rotation_mode = 'QUATERNION'
    camera.rotation_quaternion = (Vector(optics['target'])-Vector(optics['location'])).to_track_quat('-Z', 'Y')
    camera.data.lens, camera.data.sensor_fit = optics['lens'], 'VERTICAL'
    camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y = 36., 0., 0.
    van, yaris = _physical_traffic(scene, camera, frame, result.get('approaching_compact_car', {}))
    bpy.context.view_layer.update()
    groups = {'ego': {n: a['steer'] for n, a in vehicle['wheels'].items()}, 'van': van[2], 'yaris': yaris[2]}
    current_support = BIND._support(scene, groups)
    if current_support['all_native_tires_supported'] is not True:
        failed = [(kind, name) for kind, rows in current_support['wheel_records'].items()
                  for name, row in rows.items() if not row['native_support_pass']]
        raise RuntimeError('Physical candidate requires actual road under every present tire: '+repr(failed))
    history = SMOKE.history_state(frame, include_inferred_preroll=True)
    geometry = HISTORY.geometry_plan(frame)
    history_support = HISTORY.validate_native_history(scene, vehicle, frame, history, geometry)
    deposits = HISTORY.build_native_deposits(scene, frame, geometry, history_support)
    smoke = VDB.build_native_smoke(scene, camera, frame, history, history_support)
    refresh_vehicle_diagnostics(vehicle)
    if world_before != BIND._capture([scene.objects[n] for n in world_before]):
        raise RuntimeError('Physical bridge altered unowned city/world geometry or transform')
    for row in result.get('interactions', []):
        obj = scene.objects.get(row['object_id'])
        if obj is None:
            raise RuntimeError('Physical bridge lost a registered interaction object')
        row['matrix_world'] = [list(v) for v in obj.matrix_world]
        row['matrix_local'] = [list(v) for v in obj.matrix_local]
        row['world_position'] = list(obj.matrix_world.translation)
        row['status'] = 'PHYSICAL_CLOCK_DIAGNOSTIC_WORLD_AND_CHARACTERS_UNREGISTERED'
    result['pre_R15_physical_clock_diagnostic'] = prior
    result['departure_motion_fit'] = {'vehicle': state, 'camera': optics, 'physical_clock': CLOCK.CLOCK_SPEC,
                                     'motion_pass': False, 'visual_pass': False}
    result['departure_individual_wheel_motion'] = wheel_motion
    result['vehicle_diagnostics'] = vehicle['diagnostics']
    result['approaching_compact_car'] = yaris[3]
    result['vehicle_transform'] = {'location': list(root.location), 'yaw_radians': state['yaw'],
                                   'axes': 'front=-Y,left=+X,up=+Z', 'pose_diagnostic_only': True}
    result['camera'] = {'location': list(camera.location), 'rotation_euler': list(camera.rotation_euler),
                        'rotation_mode': camera.rotation_mode, 'rotation_quaternion': list(camera.rotation_quaternion),
                        'lens_mm': camera.data.lens, 'sensor_fit': camera.data.sensor_fit,
                        'sensor_height_mm': camera.data.sensor_height, 'shift_x': 0., 'shift_y': 0.,
                        'local_optical_axis_roll_radians': 0., 'calibration': VERSION}
    result['pose_diagnostic_only'], result['quality_pass'] = True, False
    result['status'] = 'PHYSICAL_CLOCK_DIAGNOSTIC_NOT_ENVIRONMENT_ACCEPTANCE'
    result['pending_quality_items'] = list(result.get('pending_quality_items', []))+[
        'R15_common_editorial_clock_is_inferred_not_recovered', 'R15_world_geometry_unregistered',
        'R15_front_shape_and_508_roof_holdouts_failed', 'R15_S22_continuity_unproven',
        'R15_fresh_physical_smoke_native_motion_and_visual_pending']
    result['interaction_registry'] = build_interaction_registry(result, scene)
    result['interaction_registry']['pose_diagnostic_only'] = True
    scene['interaction_manifest'] = json.dumps(result['interactions'])
    scene['interaction_registry_manifest'] = json.dumps(result['interaction_registry'])
    owned = set(BIND._subtree(root)) | set(BIND._subtree(camera)) | set(van[1]) | set(yaris[1]) | set(deposits['objects'])
    owned.add(scene.objects[smoke['native_volume_object']])
    receipt = {'schema': VERSION, 'frame_zero_based': frame, 'pose_diagnostic_only': True,
               'sources': sources, 'prebuild_exclusion': decl, 'clock': CLOCK.CLOCK_SPEC,
               'hero_root': root.name, 'hero_state': state, 'camera_state': optics,
               'hero_native_mesh_proof': _mesh_proof(vehicle['objects'], camera, scene),
               'hero_individual_wheels': wheel_motion, 'derivative': derivative,
               'van': van[3], 'yaris': yaris[3], 'current_native_support': current_support,
               'native_history_support': history_support, 'deposits': deposits['diagnostics'], 'smoke': smoke,
               'native_witness': BIND._capture(owned), 'preserved_world_witness': world_before,
               'native_wheel_bindings': {n: {'spin': a['spin'].name, 'steer': a['steer'].name, 'radius': a['radius']}
                                         for n, a in vehicle['wheels'].items()},
               'current_support_bindings': {k: {n: o.name for n, o in rows.items()} for k, rows in groups.items()},
               'deposit_time_attributes': _deposits_witness(scene, deposits['diagnostics']),
               'camera_render_settings': smoke['camera_render_settings_after'],
               'world_registration': 'UNREGISTERED; actual support measured without adding geometry',
               'traffic_historical_world_support_pass': False, 'S22_continuity_proven': False,
               'allowed_native_frames': list(ALLOWED_FRAMES), 'physical_no_slip_pass': False,
               'motion_pass': False, 'visual_pass': False, 'ordinary_and_final_assembly_allowed': False}
    result[RESULT_KEY] = receipt
    scene[SCENE_KEY] = json.dumps(receipt, sort_keys=True)
    scene['pose_diagnostic_only'] = True
    return receipt


def verify_s23_physical_clock_candidate(scene, frame):
    """Read-only verification on the actual saved/reopened scene and resources."""
    from . import departure_smoke_refinement as SETTINGS
    if not scene.get(SCENE_KEY):
        raise RuntimeError('Physical native witness missing after reopen')
    receipt = json.loads(scene[SCENE_KEY])
    if (receipt.get('schema') != VERSION or receipt.get('frame_zero_based') != frame
            or receipt.get('sources') != source_contract()
            or receipt.get('prebuild_exclusion') != prebuild_contract(frame)
            or receipt.get('pose_diagnostic_only') is not True
            or receipt.get('ordinary_and_final_assembly_allowed') is not False):
        raise RuntimeError('Physical native save/reopen provenance changed')
    maximum = 0.
    for key in ('native_witness', 'preserved_world_witness'):
        for name, witness in receipt[key].items():
            obj = scene.objects.get(name)
            if (obj is None or obj.type != witness['type']
                    or (obj.parent.name if obj.parent else None) != witness['parent']):
                raise RuntimeError('Physical native object/parent missing after reopen: '+name)
            error = max(abs(a-b) for a, b in zip(BIND._matrix(obj), witness['matrix_world']))
            maximum = max(maximum, error)
            if error > 2e-5 or BIND._mesh_digest(obj) != witness['mesh_sha256']:
                raise RuntimeError('Physical native object changed after reopen: '+name)
    root = scene.objects.get(receipt['hero_root'])
    if root is None or root.get('asset_source_sha256') != WIDE.SOURCE_SHA256:
        raise RuntimeError('Physical native hero identity changed after reopen')
    vehicle = {'root': root, 'source_sha256': WIDE.SOURCE_SHA256, 'wheels': {}}
    for name, row in receipt['native_wheel_bindings'].items():
        spin, steer = scene.objects.get(row['spin']), scene.objects.get(row['steer'])
        if spin is None or steer is None or spin.parent is not steer:
            raise RuntimeError('Physical native wheel binding changed after reopen')
        vehicle['wheels'][name] = {'spin': spin, 'steer': steer, 'radius': row['radius']}
    history = SMOKE.history_state(frame, include_inferred_preroll=True)
    actual_history = HISTORY.validate_native_history(scene, vehicle, frame, history, HISTORY.geometry_plan(frame))
    if CLOCK._digest(actual_history) != CLOCK._digest(receipt['native_history_support']):
        raise RuntimeError('Physical real-road/tread history changed after reopen')
    groups = {k: {n: scene.objects.get(obj) for n, obj in rows.items()}
              for k, rows in receipt['current_support_bindings'].items()}
    if any(obj is None for rows in groups.values() for obj in rows.values()):
        raise RuntimeError('Physical current tire support binding disappeared')
    support = BIND._support(scene, groups)
    if not support['all_native_tires_supported'] or CLOCK._digest(support) != CLOCK._digest(receipt['current_native_support']):
        raise RuntimeError('Physical present tire/road support changed after reopen')
    if _deposits_witness(scene, receipt['deposits']) != receipt['deposit_time_attributes']:
        raise RuntimeError('Physical deposit birth/age attributes changed after reopen')
    if SETTINGS._settings(scene, scene.camera) != receipt['camera_render_settings']:
        raise RuntimeError('Physical camera/render settings changed after reopen')
    volume = VDB.validate_packed_volume(scene)
    if (volume['vdb_sha256'] != receipt['smoke']['conversion']['vdb_sha256']
            or volume['artifact_relative_vdb_path'] != receipt['smoke']['artifact_relative_vdb_path']
            or volume['source_field_xyz_sha256'] != receipt['smoke']['pure_field_proof']['field_xyz_sha256']
            or volume['history_sha256'] != history['history_sha256']):
        raise RuntimeError('Physical native volume differs from the fresh field converter result')
    damper = WIDE.verify_native_damper_partition(root)
    return {'schema': VERSION, 'frame_zero_based': frame, 'save_reopen_native_witness_pass': True,
            'matrix_max_error': maximum, 'native_object_count': len(receipt['native_witness']),
            'clock_contract_sha256': CLOCK.CLOCK_SHA256, 'fresh_volume': volume, 'damper_partition': damper,
            'native_history_support_pass': True, 'current_native_tire_support_pass': True,
            'pose_diagnostic_only': True, 'world_registration': 'UNREGISTERED',
            'motion_pass': False, 'visual_pass': False, 'ordinary_and_final_assembly_allowed': False}
