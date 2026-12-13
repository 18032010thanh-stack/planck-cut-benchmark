"""S01 rigid-car/world-camera tracking candidate for absolute frames0..14.

F0 body pose, camera, lens and fixed world context are preserved. A camera
approach relative to the car is coupled to one world rear-axle path/yaw, with
native per-wheel rolling and steering. No door hinge, body deformation,
reference image texture, skyline change, local render or stateful simulation.

Pose and path dimensions are bounded reconstruction inferences. The original
source's0/3/6/9/12/14 near/far motion drove the fit; native0/7/14 and the whole
0..14 clip are still required. This module is not an environment hook.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_S01_RIGID_TRACKING_CANDIDATE_R01'
STATUS = 'CANDIDATE_PENDING_NATIVE_CAMERA_CAR_GROUND_AND_MOTION_QA'
FPS = 24.0
FRAME_RANGE = (0, 14)
SOURCE_ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
BASELINE_SOURCE_COMMIT = '5e8832ef0be79a2b26655c2430afa34e1ee4218c'
BASELINE_RUN_ID = '49155049712'
# Native44mm portrait gate and F0 look direction. Target distance has no
# optical effect, but retains the original target numerically at frame0.
LOOK_DISTANCE = math.sqrt(3.7**2 + .06**2 + .33**2)

_DATA = {'keys': [0.0, 3.0, 6.0, 9.0, 12.0, 14.0],
 'relative_camera_coefficients': [[[4.813074643993263e-07,
                                    0.0001604319898786353,
                                    -4.157086280147247e-05,
                                    2.6925765544443596e-05,
                                    8.795553846757713e-06],
                                   [-0.0001986424183368301,
                                    0.0008938577230020651,
                                    -8.137309599267497e-05,
                                    0.0003014214014244522,
                                    1.046086866626801e-05],
                                   [0.0006268685822049027,
                                    -5.68959106385954e-05,
                                    -0.00020985387119006957,
                                    3.615643185492468e-05,
                                    8.611635544834335e-05],
                                   [-0.00017725154199552424,
                                    -0.00032604215249633687,
                                    0.0001251894698173805,
                                    -5.908019236910204e-05,
                                    -4.33660519576424e-05],
                                   [-2.6573537617619047e-05,
                                    -8.804394174284288e-05,
                                    -3.0870895191390316e-05,
                                    -8.422474060015405e-05,
                                    8.455007928378968e-06]],
                                  [[-0.0001333054628315511,
                                    0.0011360591351362223,
                                    0.000524023973561411,
                                    0.00034600754512670827,
                                    -0.0001185402957390044],
                                   [0.0004626217921789392,
                                    -0.0015455140338699726,
                                    0.0007681432615394362,
                                    -0.0005582566591466479,
                                    -0.00014992290173780842],
                                   [-0.00270277084929924,
                                    0.0006395972022454523,
                                    0.0010215547435377535,
                                    0.00012622132010278866,
                                    -0.0003919915748670506],
                                   [0.00143863516093852,
                                    0.0023184407266827354,
                                    -0.0005695095769856807,
                                    0.0004915624521947532,
                                    0.00021385221738200476],
                                   [0.0005168514429260175,
                                    0.0008317555009998761,
                                    0.00034627201627268405,
                                    0.0005862799145142956,
                                    -9.1437469981871e-05]],
                                  [[-0.03533431630016404,
                                    -0.02600909285537641,
                                    0.0014397408530407718,
                                    -0.009325430404740246,
                                    -0.0004125992346411718],
                                   [-0.03612115377561456,
                                    -0.014861074317835923,
                                    0.0034614713987694812,
                                    -0.006522389464280019,
                                    -0.0008863610552127399],
                                   [-0.038708768317635346,
                                    0.0,
                                    0.005873257376203873,
                                    -0.0017335515806996985,
                                    -0.001503455011650354],
                                   [-0.037999941693898406,
                                    0.0023013936262306378,
                                    0.006336531315298515,
                                    0.0,
                                    -0.0015302628637473873],
                                   [-0.034153922362146434,
                                    0.007408899868925957,
                                    0.006299589538453704,
                                    0.001354209519202764,
                                    -0.0014180329623117037]],
                                  [[3.7, -0.12, 1.3, -3.125377858585391, -0.0889421881079344],
                                   [3.592810297235563,
                                    -0.18347108262318007,
                                    1.3079130250255353,
                                    -3.1495130862237715,
                                    -0.0910093685196465],
                                   [3.4832470867432352,
                                    -0.21782977336046183,
                                    1.3230136549838964,
                                    -3.165966186710471,
                                    -0.09473531434693576],
                                   [3.3597212958661684,
                                    -0.21360958812749484,
                                    1.344161365282216,
                                    -3.169054625911562,
                                    -0.100448461958585],
                                   [3.2538833955990407,
                                    -0.1946425788260594,
                                    1.3614254887203097,
                                    -3.166225729035775,
                                    -0.10428546399624547]]],
 'yaw_coefficients': [[-4.424713019540572e-06,
                       -1.532798119673745e-05,
                       0.00019767160673021271,
                       0.00011855520828019877,
                       -0.00030122165994333344],
                      [0.0003404576151571452,
                       0.00038644155874735406,
                       -0.0002771226696473469,
                       0.0007573929360493226,
                       0.0030752397054282857],
                      [0.022230338708681078,
                       0.024153617148096357,
                       0.026058411008268573,
                       0.029732808372100235,
                       0.037478156611961536],
                      [0.0, 0.06963566741092994, 0.1451606373916333, 0.22617889977132863, 0.3253948519356386]],
 'speed_m_per_s': 3.577035082489423,
 'rear_center_car_m': [-0.0015037953853607178, 1.2492440342903137, 0.0],
 'gauss_nodes': [-0.9324695142031519,
                 -0.6612093864662645,
                 -0.2386191860831969,
                 0.2386191860831969,
                 0.6612093864662645,
                 0.9324695142031519],
 'gauss_weights': [0.17132449237917027,
                   0.3607615730481387,
                   0.46791393457269104,
                   0.46791393457269104,
                   0.3607615730481387,
                   0.17132449237917027],
 'wheels': {'front_left': {'pivot_car_m': [0.7402719259262085, -1.4547739028930664, 0.3208164572715759],
                           'spin_axis_car_local': [1.0, 0.0, 0.0],
                           'steer_axis_car_local': [0.0, 0.0, 1.0],
                           'native_spin_name': 'front-right-spin',
                           'native_steer_name': 'front-right-steer',
                           'native_min_contact_z_m': 0.000484466552734375},
            'front_right': {'pivot_car_m': [-0.7258506417274475, -1.4835588932037354, 0.3220483660697937],
                            'spin_axis_car_local': [1.0, 0.0, 0.0],
                            'steer_axis_car_local': [0.0, 0.0, 1.0],
                            'native_spin_name': 'front-left-spin',
                            'native_steer_name': 'front-left-steer',
                            'native_min_contact_z_m': 0.0017163753509521484},
            'rear_left': {'pivot_car_m': [0.7378740310668945, 1.2492440938949585, 0.32033199071884155],
                          'spin_axis_car_local': [1.0, 0.0, 0.0],
                          'steer_axis_car_local': [0.0, 0.0, 1.0],
                          'native_spin_name': 'rear-right-spin',
                          'native_steer_name': 'rear-right-steer',
                          'native_min_contact_z_m': 0.0},
            'rear_right': {'pivot_car_m': [-0.740881621837616, 1.249243974685669, 0.32033199071884155],
                           'spin_axis_car_local': [1.0, 0.0, 0.0],
                           'steer_axis_car_local': [0.0, 0.0, 1.0],
                           'native_spin_name': 'rear-left-spin',
                           'native_steer_name': 'rear-left-steer',
                           'native_min_contact_z_m': 0.0}},
 'numeric_recipe_sha256': '361a5c6860d7c55e455de1740838bf12f56f99a7cb7d367a27b4ebf1817f0125'}


def _check_frame(frame):
    frame = float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError('Opening tracking is scoped to absolute reference frames0..14')
    return frame


def _segment(frame):
    index = len(_DATA['keys'])-2
    for i, end in enumerate(_DATA['keys'][1:]):
        if frame <= end:
            index = i
            break
    return index, frame-_DATA['keys'][index]


def _yaw(frame, derivative=False):
    index, x = _segment(frame)
    a, b, c, d = [row[index] for row in _DATA['yaw_coefficients']]
    if derivative:
        return (3*a*x+2*b)*x+c
    return ((a*x+b)*x+c)*x+d


def _relative_camera(frame):
    index, x = _segment(frame)
    return tuple(((_DATA['relative_camera_coefficients'][0][index][axis]*x
                  +_DATA['relative_camera_coefficients'][1][index][axis])*x
                  +_DATA['relative_camera_coefficients'][2][index][axis])*x
                  +_DATA['relative_camera_coefficients'][3][index][axis]
                 for axis in range(5))


def _rotate_z(vector, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return (c*vector[0]-s*vector[1], s*vector[0]+c*vector[1], vector[2])


def _integral(frame, function, width):
    """Deterministic six-point Gauss integration on fixed cubic-key intervals."""
    total = [0.]*width
    start = 0.
    for end in _DATA['keys'][1:]:
        stop = min(frame, end)
        if stop <= start:
            break
        half = (stop-start)/2
        middle = (stop+start)/2
        for node, weight in zip(_DATA['gauss_nodes'], _DATA['gauss_weights']):
            values = function(middle+half*node)
            for i, value in enumerate(values):
                total[i] += half*weight*value
        start = stop
        if stop >= frame:
            break
    return total


def _rear_position(frame):
    speed = _DATA['speed_m_per_s']
    integral = _integral(frame, lambda f: (math.sin(_yaw(f)), -math.cos(_yaw(f))), 2)
    rear = _DATA['rear_center_car_m']
    return (rear[0]+speed/FPS*integral[0], rear[1]+speed/FPS*integral[1], 0.)


def _wheel_state(name, frame):
    pivot = _DATA['wheels'][name]['pivot_car_m']
    rear = _DATA['rear_center_car_m']
    dx, dy = pivot[0]-rear[0], pivot[1]-rear[1]
    speed = _DATA['speed_m_per_s']
    yaw_rate = _yaw(frame, True)*FPS
    forward_velocity = speed-yaw_rate*dx
    lateral_velocity = -yaw_rate*dy
    if forward_velocity <= 0:
        raise RuntimeError('Opening wheel path reversed unexpectedly')
    if name.startswith('rear'):
        # The two source rear pivots share the same longitudinal axle within
        # 0.00000006m. Keep rear steering exactly zero and use exact path length.
        distance = speed*frame/FPS-dx*_yaw(frame)
        steer = 0.
    else:
        steer = math.atan2(lateral_velocity, forward_velocity)
        def rolling_distance_per_frame(f):
            rate = _yaw(f, True)*FPS
            return (math.hypot(-rate*dy, speed-rate*dx)/FPS,)
        distance = _integral(frame, rolling_distance_per_frame, 1)[0]
    return {'distance_m': distance, 'steer_rad': steer,
            'spin_axis_car_local': (1., 0., 0.), 'rolling_direction_car_local': (math.sin(steer), -math.cos(steer), 0.),
            'ground_contact_inference': 'Native tire radius and wheel centre retained; no vertical suspension or body pitch'}


def opening_motion_state(frame):
    """Use these values together in the existing S01 vehicle/camera branch."""
    frame = _check_frame(frame)
    yaw = _yaw(frame)
    rear_position = _rear_position(frame)
    offset = _rotate_z(_DATA['rear_center_car_m'], yaw)
    position = tuple(a-b for a, b in zip(rear_position, offset))
    x, y, z, azimuth, pitch = _relative_camera(frame)
    local_camera = (x, y, z)
    local_forward = (math.cos(pitch)*math.cos(azimuth), math.cos(pitch)*math.sin(azimuth), math.sin(pitch))
    rotated_camera = _rotate_z(local_camera, yaw)
    forward = _rotate_z(local_forward, yaw)
    camera_location = tuple(a+b for a, b in zip(position, rotated_camera))
    target = tuple(a+LOOK_DISTANCE*b for a, b in zip(camera_location, forward))
    speed = _DATA['speed_m_per_s']
    travel = speed*frame/FPS
    wheels = {name: _wheel_state(name, frame) for name in _DATA['wheels']}
    front_steer = sum(wheels[name]['steer_rad'] for name in wheels if name.startswith('front'))/2
    return {'frame_zero_based': frame, 'position': position, 'yaw': yaw,
            'wheel_spin': travel/.320332, 'steer': front_steer,
            'camera_location': camera_location, 'target': target,
            'lens': 44., 'roll': 0., 'shift_x': 0., 'shift_y': 0.,
            'sensor_fit': 'VERTICAL', 'sensor_height_mm': 36.,
            'rear_axle_position': rear_position, 'rear_axle_distance_m': travel,
            'inferred_speed_m_per_s': speed, 'wheel_states': wheels,
            'relative_camera_location': local_camera, 'door_hinge_animation': False,
            'world_context_changes': False, 'status': STATUS}


def apply_opening_wheel_motion(vehicle, frame):
    """After build_vehicle at the returned root pose, apply native wheel motion.

    The existing scalar wheel-spin/steer arguments may initialize the vehicle;
    this call uses actual imported radii and each axle's turning distance.
    Only native spin/steer Euler values change. No mesh, UV, material, local
    pivot or root/camera transform is modified by this function.
    """
    import bpy
    from mathutils import Vector
    from .vehicle import refresh_vehicle_diagnostics
    state = opening_motion_state(frame)
    if vehicle.get('source_sha256') != SOURCE_ASSET_SHA256:
        raise RuntimeError('Opening wheel motion requires the locked original E46')
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        raise RuntimeError('Opening tracking is scoped to the observed clean car')
    bpy.context.view_layer.update()
    if (root.matrix_world.translation-Vector(state['position'])).length > 1e-5:
        raise RuntimeError('Build the car at the coupled opening root position first')
    actual_forward = (root.matrix_world.to_3x3()@Vector((0., -1., 0.))).normalized()
    expected_forward = Vector((math.sin(state['yaw']), -math.cos(state['yaw']), 0.))
    if (actual_forward-expected_forward).length > 1e-5:
        raise RuntimeError('Build the car at the coupled opening yaw first')
    if set(vehicle['wheels']) != set(_DATA['wheels']):
        raise RuntimeError('Unexpected opening wheel assembly set')
    inverse = root.matrix_world.inverted()
    records = {}
    for name, assembly in vehicle['wheels'].items():
        spin, steer = assembly['spin'], assembly['steer']
        radius = float(assembly['radius'])
        expected = _DATA['wheels'][name]
        if not .319 <= radius <= .323:
            raise RuntimeError('Source rolling radius differs from the audited native assembly')
        pivot = inverse@steer.matrix_world.translation
        if (pivot-Vector(expected['pivot_car_m'])).length > 1e-4:
            raise RuntimeError('Original native steering pivot moved before opening motion')
        row = state['wheel_states'][name]
        spin.rotation_mode = 'XYZ'; steer.rotation_mode = 'XYZ'
        spin.rotation_euler.x = row['distance_m']/radius
        steer.rotation_euler.z = row['steer_rad']
        records[name] = {'native_spin_object': spin.name, 'native_steer_object': steer.name,
                         'rolling_radius_m': radius, 'distance_m': row['distance_m'],
                         'spin_rad': float(spin.rotation_euler.x), 'steer_rad': row['steer_rad'],
                         'source_pivot_car_m': expected['pivot_car_m'],
                         'original_native_min_contact_z_m': expected['native_min_contact_z_m'],
                         'source_spin_axis_car_local': expected['spin_axis_car_local'],
                         'source_steer_axis_car_local': expected['steer_axis_car_local']}
    refresh_vehicle_diagnostics(vehicle)
    actual_contact = {name: float(row['local_bounds'][0][2])
                      for name, row in vehicle['diagnostics']['wheels'].items()}
    result = {'schema': SCHEMA, 'frame_zero_based': frame,
              'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'numeric_recipe_sha256': _DATA['numeric_recipe_sha256'],
              'source_asset_sha256': SOURCE_ASSET_SHA256, 'source_reference_sha256': SOURCE_REFERENCE_SHA256,
              'root_pose': {'position': state['position'], 'yaw_rad': state['yaw']},
              'camera_pose': {'location': state['camera_location'], 'target': state['target'], 'lens_mm': 44.},
              'rear_axle_distance_m': state['rear_axle_distance_m'],
              'speed_m_per_s_inferred': state['inferred_speed_m_per_s'],
              'wheel_assemblies': records, 'source_mesh_uv_materials_pivots_preserved': True,
              'baseline_native_contact_clearance_range_m': [0., .0017164],
              'actual_native_wheel_min_z_car_m': actual_contact,
              'contact_limit': 'Original pivots/radii retained; rotated discretized tire clearance requires native review',
              'no_suspension_or_body_pitch': True, 'door_hinge_animation': False,
              'skyline_and_ground_geometry_unchanged': True,
              'frame_independent': True, 'source_background_max_fit_error_px': 6.58,
              'source_near_car_max_motion_fit_error_px': 11.72,
              'source_ground_tip_vertical_residual_px': 31.08,
              'status': STATUS, 'quality_pass': False}
    vehicle['diagnostics']['opening_tracking_motion'] = result
    root['vehicle_diagnostics_json'] = json.dumps(vehicle['diagnostics'], sort_keys=True)
    root['opening_tracking_motion_json'] = json.dumps(result, sort_keys=True)
    bpy.context.scene['opening_tracking_motion_json'] = json.dumps(result, sort_keys=True)
    return result
