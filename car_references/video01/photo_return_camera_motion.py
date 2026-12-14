"""S17/S18 fixed-pose optical zoom, anchored exactly to inherited F343.

Static clouds, palm, buildings, car and ground support one common zoom.
The source does not resolve optical versus editorial zoom; native focal
length is the chosen physical reconstruction. No image warp or world motion
is introduced. A separate pure rigid-phone retarget keeps the20cm geometry
and all attached UI together under the corrected optics.

The reviewed currency projection requires its independent41mm optical layer.
Do not silently regenerate that layer with the new background lens.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np

SCHEMA = 'V01_R12_PHOTO_RETURN_FIXED_WORLD_OPTICAL_ZOOM'
STATUS = 'CANDIDATE_REQUIRES_NATIVE_ZOOM_PHONE_GRAPHIC_LAYER_CANARIES'
FRAME_RANGE = (335., 392.)
ANCHOR_FRAME = 343.
ZOOM_HOLD_FRAME = 384.
BASE_LENS_MM = 41.
SENSOR_HEIGHT_MM = 36.
RELATIVE_SCALE_PER_FRAME = -.007804427586226347
PRINCIPAL_POINT = (540., 960.)
BASE_LOCATION = (3.0196215881744797, -8.796077703631536, 1.3498045417487359)
BASE_TARGET = (.2686608297816391, -1.3268729184718868, .547810287947067)
BASE_ROLL = .00204720982869594
LISTING_LENS_MM = 61.5
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
NATIVE_PHONE_SHA256 = '54a0c37ebd4d6a80d125425afdaa3baf26a4d0c7d8843507ca6b1e241a67f8fe'
PHONE_FRONT_REFERENCE_POINT = (0., -.00386*4/3, 0.)


def _frame(frame):
    if isinstance(frame, bool):
        raise ValueError('Return camera frame must be numeric')
    frame = float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError('Return optical camera is scoped to F335--392')
    return frame


def relative_scale(frame):
    frame = _frame(frame)
    return 1.+RELATIVE_SCALE_PER_FRAME*(min(frame, ZOOM_HOLD_FRAME)-ANCHOR_FRAME)


def camera_pose(frame):
    frame = _frame(frame)
    scale = relative_scale(frame)
    return {'location': BASE_LOCATION, 'target': BASE_TARGET,
            'lens': BASE_LENS_MM*scale, 'roll': BASE_ROLL,
            'shift_x': 0., 'shift_y': 0., 'focus': None,
            'steer': .25, 'capture_lens': LISTING_LENS_MM,
            'sensor_fit': 'VERTICAL', 'sensor_height': SENSOR_HEIGHT_MM,
            'frame_zero_based': frame, 'relative_scale': scale,
            'anchor_frame': ANCHOR_FRAME, 'zoom_hold_frame': ZOOM_HOLD_FRAME,
            'schema': SCHEMA, 'status': STATUS}


def _unit(values):
    values = np.asarray(values, dtype=np.float64)
    return values/np.linalg.norm(values)


def camera_basis(frame=ANCHOR_FRAME):
    pose = camera_pose(frame)
    forward = _unit(np.asarray(BASE_TARGET)-BASE_LOCATION)
    right = _unit(np.cross(forward, (0., 0., 1.)))
    up = np.cross(right, forward)
    cosine, sine = math.cos(BASE_ROLL), math.sin(BASE_ROLL)
    r, u = right*cosine+up*sine, up*cosine-right*sine
    return {'origin': np.asarray(BASE_LOCATION), 'right': r, 'up': u, 'forward': forward,
            'focal_pixels': 1920.*pose['lens']/SENSOR_HEIGHT_MM,
            'principal_pixels': PRINCIPAL_POINT, 'image_size': (1080, 1920)}


def project_native(points, frame=ANCHOR_FRAME):
    points = np.asarray(points, dtype=np.float64)
    single = points.ndim == 1
    points = np.atleast_2d(points)
    basis = camera_basis(frame)
    d = points-basis['origin']; z = d@basis['forward']
    if (z <= 0.).any():
        raise ValueError('Return point lies behind the physical camera')
    q = basis['focal_pixels']
    result = np.column_stack((540.+q*(d@basis['right'])/z,
                              960.-q*(d@basis['up'])/z))
    return tuple(result[0]) if single else result


def pixel_ray(pixel, frame=ANCHOR_FRAME, normalize=False):
    b = camera_basis(frame); x, y = pixel; q = b['focal_pixels']
    direction = b['forward']+b['right']*((x-540.)/q)+b['up']*((960.-y)/q)
    if normalize:
        direction = _unit(direction)
    return tuple(b['origin']), tuple(direction)


def camera_contract(frame):
    pose = camera_pose(frame)
    return {'schema': SCHEMA, 'status': STATUS, 'pose': pose,
            'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'source_reference_sha256': REFERENCE_SHA256,
            'source_fit': {'training_observations': 27, 'heldout_observations': 51,
                'fixed_principal_training_component_RMS_px1080': .5058155089050904,
                'fixed_principal_heldout_component_RMS_px1080': .42976036149574914,
                'heldout_max_point_px1080': 1.2178380035808507,
                'rejected_free_principal_heldout_RMS_px1080': .4765248188945398},
            'world_pose_is_static': True, 'F343_anchor_preserved': True,
            'sensor_shift_added': False, 'object_or_material_changes': False,
            'source_pixel_warp': False, 'visual_pass': False, 'motion_pass': False,
            'coupled_requirements': ['Retarget the entire rigid20cm phone before native construction',
                'Keep the retained listing61.5mm camera independent',
                'Preserve currency/SOLD in their reviewed41mm graphic optical layer'],
            'source_visibility': ('Two background tracks establish the F384 hold throughF386; '
                'F387 is occluded by notes/flash and F388--392 has an opaque white field'),
            'supersedes': 'Inherited photo_return_refinement camera/dolly/hold fields only'}


def _rotation_vector(vector):
    vector = np.asarray(vector, dtype=np.float64)
    theta = np.linalg.norm(vector)
    x, y, z = vector
    skew = np.array(((0., -z, y), (z, 0., -x), (-y, x, 0.)))
    if theta < 1e-8:
        return np.eye(3)+skew+.5*(skew@skew)
    return np.eye(3)+(math.sin(theta)/theta)*skew+((1.-math.cos(theta))/(theta*theta))*(skew@skew)


def _euler_xyz(matrix):
    y = math.asin(float(np.clip(-matrix[2, 0], -1., 1.)))
    return (math.atan2(matrix[2, 1], matrix[2, 2]), y,
            math.atan2(matrix[1, 0], matrix[0, 0]))


def retarget_phone_pose(frame, inherited_pose):
    """Fit a rigid root to inherited case/UI projections under new optics.

    This function creates no object and changes no vertex, UV, metric, UI
    layout, parent or capture camera. Pass the result as the pose input to
    the existing physical phone builder, before native contact readback.
    The inherited pose is explicit to avoid a hidden recursive phone hook.
    """
    frame = _frame(frame)
    from .photo_return_refinement import basis as inherited_camera_basis
    if frame < 354.:
        raise ValueError('Rigid photo phone retarget is scoped to F354--392')
    original_origin, right, up, forward = map(np.asarray, inherited_camera_basis(frame))
    old_basis = np.column_stack((right, up, forward))
    b = camera_basis(frame); new_basis = np.column_stack((b['right'], b['up'], b['forward']))
    old_rotation = np.asarray(inherited_pose['rotation'], dtype=np.float64)
    old_position = np.asarray(inherited_pose['position'], dtype=np.float64)
    if (old_rotation.shape != (3, 3) or abs(np.linalg.det(old_rotation)-1.) > 1e-8
            or np.max(np.abs(old_rotation.T@old_rotation-np.eye(3))) > 1e-8):
        raise ValueError('Inherited photo phone must be a unit rigid transform')
    if abs(float(inherited_pose['physical_height_m'])-.20) > 1e-8:
        raise ValueError('Phone retarget requires the existing20cm metric')
    points = np.asarray(RIGID_RETARGET_POINTS, dtype=np.float64)
    old_local_rotation = old_basis.T@old_rotation
    old_translation = old_basis.T@(old_position-original_origin)
    old_camera_points = points@old_local_rotation.T+old_translation
    if (old_camera_points[:, 2] <= .025).any():
        raise ValueError('Inherited phone intersects the main near plane')
    original_focal = 1920.*BASE_LENS_MM/SENSOR_HEIGHT_MM
    targets = np.column_stack((540.+original_focal*old_camera_points[:, 0]/old_camera_points[:, 2],
                               960.-original_focal*old_camera_points[:, 1]/old_camera_points[:, 2]))
    visible = ((targets[:, 0] > -10.) & (targets[:, 0] < 1090.)
               & (targets[:, 1] > -10.) & (targets[:, 1] < 1930.))
    if visible.sum() < 8:
        visible[:] = True  # Offscreen waist pose is retained as a hidden rigid body.
    selected, target = points[visible], targets[visible]
    initial_rotation = new_basis@old_local_rotation
    offset = old_local_rotation@np.asarray(PHONE_FRONT_REFERENCE_POINT)
    initial_translation = old_translation.copy()
    initial_translation[2] = relative_scale(frame)*(old_translation[2]+offset[2])-offset[2]
    parameters = np.concatenate((np.zeros(3), initial_translation))

    def evaluate(values):
        rotation = _rotation_vector(values[:3])@initial_rotation
        camera_points = selected@(new_basis.T@rotation).T+values[3:]
        if camera_points[:, 2].min() <= .05:
            return None
        q = b['focal_pixels']
        pixels = np.column_stack((540.+q*camera_points[:, 0]/camera_points[:, 2],
                                  960.-q*camera_points[:, 1]/camera_points[:, 2]))
        return (pixels-target).ravel()

    iterations = 0
    for iterations in range(32):
        residual = evaluate(parameters)
        if residual is None:
            raise RuntimeError('Rigid phone retarget crossed the near plane')
        columns = []
        for axis in range(6):
            delta = np.zeros(6); delta[axis] = 1e-6
            a, c = evaluate(parameters+delta), evaluate(parameters-delta)
            if a is None or c is None:
                raise RuntimeError('Rigid phone differential crossed the near plane')
            columns.append((a-c)/(2e-6))
        jacobian = np.column_stack(columns)
        step = np.linalg.lstsq(jacobian, -residual, rcond=1e-12)[0]
        current_cost = float(residual@residual)
        accepted = None
        for amount in (1., .5, .25, .125, .0625, .03125):
            trial = parameters+amount*step
            if np.linalg.norm(trial[:3]) > .35:
                continue
            value = evaluate(trial)
            if value is not None and float(value@value) <= current_cost:
                accepted = trial
                break
        if accepted is None:
            break
        change = np.max(np.abs(accepted-parameters))
        parameters = accepted
        if change < 1e-11:
            break
    residual = evaluate(parameters)
    if residual is None or not np.isfinite(parameters).all():
        raise RuntimeError('Rigid phone retarget did not produce a finite solution')
    rotation = _rotation_vector(parameters[:3])@initial_rotation
    position = b['origin']+new_basis@parameters[3:]
    if abs(np.linalg.det(rotation)-1.) > 1e-9 or np.max(np.abs(rotation.T@rotation-np.eye(3))) > 1e-9:
        raise RuntimeError('Rigid retarget changed the physical phone metric')
    component_rms = float(np.sqrt(np.mean(residual*residual)))
    # Source uses drawn holds and a partial waist silhouette; native image QA
    # remains required even when these projection-preservation bounds hold.
    if component_rms > 3.:
        raise RuntimeError('Rigid phone optical retarget exceeds the bounded projection residual')
    canonical = np.column_stack((b['right'], b['forward'], b['up']))
    result = dict(inherited_pose)
    result.update({'position': tuple(position), 'rotation': tuple(map(tuple, rotation)),
                   'camera_basis_position_m': tuple(parameters[3:]),
                   'local_euler_xyz_radians': _euler_xyz(canonical.T@rotation),
                   'pose_basis': 'Rigid20cm optical retarget of inherited case/UI projection, resolved to fixed F343 world',
                   'optical_retarget': {'schema': SCHEMA, 'lens_mm': camera_pose(frame)['lens'],
                       'relative_scale': relative_scale(frame), 'native_geometry_sha256': NATIVE_PHONE_SHA256,
                       'reference_point_count': len(points), 'visible_fit_point_count': int(visible.sum()),
                       'solver': 'NumPy rigid6DOF reprojection with finite differences and bounded line search',
                       'iterations': iterations+1, 'landmark_component_RMS_px1080': component_rms,
                       'landmark_max_px1080': float(np.linalg.norm(residual.reshape(-1,2), axis=1).max()),
                       'case_and_UI_geometry_unchanged': True, 'metric_changed': False,
                       'retained_listing_camera_unchanged': True, 'parented_to_camera': False,
                       'native_contact_readback_required': True,
                       'status': STATUS, 'visual_pass': False, 'motion_pass': False}})
    return result


def apply_camera_motion(camera, frame):
    """Optional native hook after context, before phone construction.

    Use this hook OR build the camera directly from camera_pose; never both.
    No geometry is moved here. The exact F343 native camera is left untouched.
    """
    import bpy
    from mathutils import Quaternion, Vector
    from .photo_return_refinement import camera_pose as inherited_camera_pose
    frame = _frame(frame); scene = bpy.context.scene
    if scene.camera != camera or camera.type != 'CAMERA' or camera.data.type != 'PERSP':
        raise RuntimeError('Return optical motion requires the active perspective camera')
    if any(ob.name.startswith('V01 HANDHELD PHONE') for ob in scene.objects):
        raise RuntimeError('Apply return camera optics before physical phone construction')
    original = inherited_camera_pose(frame)
    if (max(abs(a-b) for a,b in zip(camera.location,original['location'])) > 2e-5
            or abs(camera.data.lens-41.) > 1e-6 or abs(camera.data.shift_x)+abs(camera.data.shift_y) > 1e-7
            or camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > 1e-6):
        raise RuntimeError('Return motion expects the inherited camera before one scoped correction')
    protected = (camera.data.type, camera.data.sensor_fit, camera.data.sensor_height,
                 camera.data.clip_start, camera.data.clip_end, camera.data.dof.use_dof,
                 camera.data.dof.focus_distance, camera.data.dof.aperture_fstop)
    old_matrix = tuple(float(v) for row in camera.matrix_world for v in row)
    pose = camera_pose(frame)
    if frame != ANCHOR_FRAME:
        camera.location = pose['location']
        camera.rotation_mode = 'XYZ'
        orientation = (Vector(pose['target'])-camera.location).to_track_quat('-Z','Y')
        camera.rotation_euler = (orientation @ Quaternion((0.,0.,1.),pose['roll'])).to_euler()
        camera.data.lens = pose['lens']
    bpy.context.view_layer.update()
    after = (camera.data.type, camera.data.sensor_fit, camera.data.sensor_height,
             camera.data.clip_start, camera.data.clip_end, camera.data.dof.use_dof,
             camera.data.dof.focus_distance, camera.data.dof.aperture_fstop)
    if after != protected or abs(camera.data.lens-pose['lens']) > 3e-6:
        raise RuntimeError('Return native optics changed a protected camera field')
    if frame == ANCHOR_FRAME and old_matrix != tuple(float(v) for row in camera.matrix_world for v in row):
        raise RuntimeError('Return F343 native anchor changed')
    result = camera_contract(frame)
    result.update({'applied':True,'native_lens_mm':float(camera.data.lens),
                   'native_matrix_world':[float(v) for row in camera.matrix_world for v in row],
                   'native_sensor_clip_DOF_preserved':True})
    return result


# Immutable physical landmarks from the hash-locked20cm Tevy case and its
# existing UI plane; no reference pixels are included in this production data.
RIGID_RETARGET_POINTS = ((-0.04839320239906176, -5.748066767514992e-06, 0.07746513965475449),
 (-0.04839320239906176, -5.748066767514992e-06, 0.028531759616502818),
 (-0.04766075814253311, -0.004107435903327962, -0.08599810729602728),
 (-0.047489854482676425, -0.004107435903327962, -0.08819544006561322),
 (-0.04697714350310637, -0.0040952284990524845, -0.09033173581382178),
 (-0.04613483260809842, -0.004107435903327962, -0.09235816492355106),
 (-0.04498733660620353, -0.004107435903327962, -0.09422589777769913),
 (-0.04357127771024814, -0.0040952284990524845, -0.09589831216343954),
 (-0.04189886332450772, -0.0040952284990524845, -0.0973265784636704),
 (-0.040018923066084185, -0.004107435903327962, -0.0984740744655653),
 (-0.037992493956354914, -0.0040952284990524845, -0.09931638536057324),
 (-0.03585619820814635, -0.0040952284990524845, -0.09982909634014331),
 (-0.03367107284283587, -0.004107435903327962, -0.09999999999999999),
 (0.03367107284283587, -0.004107435903327962, -0.09999999999999999),
 (0.03585619820814635, -0.0040952284990524845, -0.09982909634014331),
 (0.037992493956354914, -0.0040952284990524845, -0.09931638536057324),
 (0.040018923066084185, -0.004107435903327962, -0.0984740744655653),
 (0.04189886332450772, -0.0040952284990524845, -0.0973265784636704),
 (0.04357127771024814, -0.0040952284990524845, -0.09589831216343954),
 (0.04498733660620353, -0.004107435903327962, -0.09422589777769913),
 (0.04613483260809842, -0.004107435903327962, -0.09235816492355106),
 (0.04697714350310637, -0.0040952284990524845, -0.09033173581382178),
 (0.047489854482676425, -0.004107435903327962, -0.08819544006561322),
 (0.04766075814253311, -0.004107435903327962, -0.08599810729602728),
 (0.04839320239906176, -5.748066767514992e-06, 0.03433027664735464),
 (0.04839320239906176, -5.748066767514992e-06, 0.05633107100283402),
 (0.04766075814253311, -0.004107435903327962, 0.08599811524331326),
 (0.047489854482676425, -0.004107435903327962, 0.08819544801289919),
 (0.04697714350310637, -0.0040952284990524845, 0.09033174376110777),
 (0.04613483260809842, -0.004107435903327962, 0.09235817287083704),
 (0.04498733660620353, -0.004107435903327962, 0.0942259057249851),
 (0.04357127771024814, -0.0040952284990524845, 0.09589832011072554),
 (0.04189886332450772, -0.0040952284990524845, 0.09732658641095639),
 (0.040018923066084185, -0.004107435903327962, 0.09847408241285129),
 (0.037992493956354914, -0.0040952284990524845, 0.09931639330785921),
 (0.03585619820814635, -0.0040952284990524845, 0.09982910428742928),
 (0.03367107284283587, -0.004107435903327962, 0.10000000794728597),
 (-0.03367107284283587, -0.004107435903327962, 0.10000000794728597),
 (-0.03585619820814635, -0.0040952284990524845, 0.09982910428742928),
 (-0.037992493956354914, -0.0040952284990524845, 0.09931639330785921),
 (-0.040018923066084185, -0.004107435903327962, 0.09847408241285129),
 (-0.04189886332450772, -0.0040952284990524845, 0.09732658641095639),
 (-0.04357127771024814, -0.0040952284990524845, 0.09589832011072554),
 (-0.04498733660620353, -0.004107435903327962, 0.0942259057249851),
 (-0.04613483260809842, -0.004107435903327962, 0.09235817287083704),
 (-0.04697714350310637, -0.0040952284990524845, 0.09033174376110777),
 (-0.047489854482676425, -0.004107435903327962, 0.08819544801289919),
 (-0.016807219161676646, -0.005146666666666667, 0.0962852897473997),
 (0.01434409221556886, -0.005146666666666667, 0.0962852897473997),
 (0.0, -0.005146666666666667, 0.0),
 (-0.038540692215568856, -0.005146666666666667, 0.07696879643387816),
 (0.03796113293413173, -0.005146666666666667, 0.07771173848439822),
 (0.007534270658682634, -0.005146666666666667, 0.0736998514115899),
 (-0.025645498203592812, -0.005146666666666667, 0.03982169390787518),
 (0.025645498203592812, -0.005146666666666667, 0.03982169390787518),
 (0.025645498203592812, -0.005146666666666667, -0.011441307578008913),
 (-0.025645498203592812, -0.005146666666666667, -0.011441307578008913),
 (-0.00014488982035928142, -0.005146666666666667, -0.032243684992570576),
 (0.0011591185628742513, -0.005146666666666667, -0.05839524517087667),
 (-0.010866736526946107, -0.005146666666666667, -0.08662704309063893),
 (0.012315634730538922, -0.005146666666666667, -0.08662704309063893))
