"""Integrated S04/S06 joint camera, shared-world context and20cm phone candidate.

This replaces the old S04/S06 camera/context/phone calls together. It must not
be stacked after the old context/phone builders. All backdrop geometry stays
fixed in world space across both shots. Original sign meshes/UVs/materials and
vertical axes are retained; depths and grade remain bounded inferences.

No reference images, image textures, local Blender renders or character art.
The sole metric owner is physical_phone.build_physical_phone_case. Native
image/motion/contact QA is still required. Other shots remain unchanged.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_S04_S06_JOINT_PHONE_BUNDLE_R01'
STATUS = 'INTEGRATED_CANDIDATE_PENDING_NATIVE_MOTION_CONTEXT_PHONE_AND_CONTACT_QA'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
_CONTEXT_BUILDING = False
# Source frames74/75 retain the F73 bronze-case exposure while the old
#72-to82 interpolation descends toward the next hand/phone exposure.
# These two6DoF poses fit the visible source case edges at the fixed20cm
# metric. Neither the hand nor any camera/environment geometry is fitted.
_S04_SOURCE_CASE_RIGID_R11 = {74: {'position_world_m': [0.37538264770526947, -2.577585790796825, 1.1117924778157036], 'rotation_world': [[0.9045820656071599, -0.4207867152927775, -0.06833613110938311], [0.3780899682195365, 0.8659585210205333, -0.32735884867172976], [0.19692450968234923, 0.2702857378868622, 0.9424257834871246]], 'source_case_corner_targets_canvas': [[302.5, 500.5], [282.5, 496.5], [270.5, 538.5], [290.5, 542.5]], 'max_corner_error_canvas_px': 0.22854421056531293}, 75: {'position_world_m': [0.3862240393920733, -2.5893725087647987, 1.1121532110143102], 'rotation_world': [[0.9045319178052129, -0.4209662772434775, -0.06789258498091717], [0.37833100923337987, 0.8657578075560273, -0.3276111507690682], [0.1966917820450964, 0.27064887230422463, 0.9423701665462334]], 'source_case_corner_targets_canvas': [[301.0, 497.5], [281.0, 493.5], [269.0, 535.5], [289.0, 539.5]], 'max_corner_error_canvas_px': 0.22709843970584337}}

S04_HEAD_PIXEL_KEYS = [(72, (514., 796.)), (82, (540., 834.)), (92, (552., 772.))]

_DATA = {'camera_keys': [(72,
                  [-2.5365237404765995,
                   0.667985004632826,
                   1.005075903484046,
                   -0.8191472369293723,
                   0.048572362579360526,
                   36.2284635969584,
                   0.023328849098053318]),
                 (82,
                  [-2.4528421243235576,
                   0.558077757571624,
                   1.031289372798817,
                   -0.8317227493373317,
                   0.02224129996492297,
                   36.43851585839887,
                   0.01314007110279023]),
                 (92,
                  [-2.390474169183931,
                   0.47492664902986165,
                   1.0686722661425474,
                   -0.8443073959972365,
                   -0.007293628362049839,
                   36.658111667659654,
                   0.006200049191784748])],
 'S06_camera': {'location': [0.2774829490436095, -4.643504846034504, 0.7442106905044185],
                'target': [1.3120579035638404, -5.709765448889132, 0.9509544698051444],
                'lens_mm': 37.41593417889242,
                'shift_y': 0.035571819112756024,
                'sensor_fit': 'VERTICAL',
                'sensor_height_mm': 36},
 'phone_keys': {4: [(72,
                     [0.4292686212325734, -2.6282132034480394, 1.1144706199130432],
                     [[0.7901509760430726, -0.46298151332280135, -0.4016336058891333],
                      [0.5209938492933798, 0.8525145913252087, 0.04224074544890016],
                      [0.3228418251352296, -0.2426252045829953, 0.9148257572042958]]),
                    (82,
                     [0.417978357128025, -2.7695504781567495, 0.8787364657963623],
                     [[0.6836828266858812, -0.7127960667095673, 0.15652335218162614],
                      [0.724792018830545, 0.6381769134471138, -0.25962811208083336],
                      [0.08517230732078299, 0.2909501579763882, 0.952939496316093]]),
                    (92,
                     [0.2717844905428234, -2.576214848893033, 0.9282552568269856],
                     [[0.9850530960359859, -0.15310693404787412, -0.07892189009633954],
                      [0.140586551265778, 0.9793594173460671, -0.14522586979862298],
                      [0.09952798396990438, 0.1319598363216314, 0.9862458020214102]])],
                6: [(108,
                     [1.013076565483547, -5.23922561346563, 0.8110054534526175],
                     [[0.8699131117002156, -0.49319207659361164, -0.003571229106243006],
                      [0.49167804826131567, 0.8666277987206817, 0.08490556720550618],
                      [-0.03877982658537145, -0.07561636112526524, 0.9963826027085088]]),
                    (114,
                     [1.0134921835540167, -5.239619668341875, 0.8082412017015443],
                     [[0.869647862920331, -0.49366836811714015, -0.0020339219898588],
                      [0.49208620954143106, 0.866515992208847, 0.08367315952839445],
                      [-0.03954436618846973, -0.07376704933015275, 0.9964911768479814]]),
                    (120,
                     [1.0139135343560042, -5.240018369042854, 0.8054762701550905],
                     [[0.8693723261239702, -0.49415737282408695, -0.0004994530944883481],
                      [0.49251099690278183, 0.8663925258802967, 0.08244336861499225],
                      [-0.04030727601345986, -0.07191996928778437, 0.9965956258774262]]),
                    (124,
                     [1.014628512146303, -5.240693186906279, 0.80086636021279],
                     [[0.8688901765698908, -0.4950006597539297, 0.002051317507932103],
                      [0.49325591969207594, 0.866160762161743, 0.08039982450299812],
                      [-0.04157473690919043, -0.06884679320464276, 0.996760583247737]])]},
 'sign_transforms': {'PARK': [[0.6934492811995264, -0.34165556429453803, 0.0, -3.030262934897319],
                              [0.34165556429453803, 0.6934492811995264, 0.0, -17.75870858298076],
                              [0.0, 0.0, 0.7730462018596037, 4.514002903222699],
                              [0.0, 0.0, 0.0, 1.0]],
                     'MILK': [[1.6026875811098922, 0.2996321379019853, 0.0, -2.4179471149320655],
                              [-0.2996321379019853, 1.6026875811098922, 0.0, 12.106477092878997],
                              [0.0, 0.0, 1.630456040716091, 1.5852744649645025],
                              [0.0, 0.0, 0.0, 1.0]],
                     'Dairy': [[1.4231193379845144, 0.2660607686462881, 0.0, 2.3253993110364632],
                               [-0.2660607686462881, 1.4231193379845144, 0.0, 3.799859491215373],
                               [0.0, 0.0, 1.4477765652054657, 3.7965154028459644],
                               [0.0, 0.0, 0.0, 1.0]]},
 'S06_actor_guides': {'camera_fit_floor_axis_m': [1.138716177, -5.590784402, 0],
                      'same_depth_candidate_guides_world_m': {'head_top': [1.137296045362151,
                                                                           -5.592162332142694,
                                                                           1.245],
                                                              'eyes_mid': [1.162774699302526,
                                                                           -5.613612765813494,
                                                                           1.0068727405224087],
                                                              'chin': [1.180322343470139,
                                                                       -5.631697836950282,
                                                                       0.8257898941787251],
                                                              'shoulder_left': [1.3727926853529329,
                                                                                -5.460766419143332,
                                                                                0.7442031172546478],
                                                              'shoulder_right': [1.020005791690525,
                                                                                 -5.803069682987997,
                                                                                 0.7442031172546478],
                                                              'hip_center': [1.2309160330931874,
                                                                             -5.667491982202862,
                                                                             0.38800718873245693]},
                      'source_pixel_guide_status': 'Approximate observed contour/expression guide; head size '
                                                   'and unseen joints are stylized inference, not a full '
                                                   'anatomical rig.',
                      'floor_neighborhood_fixed_between_shots': True},
 'old_S04_camera': {'location': [-2.371, 0.177, 1.209],
                    'target': [-0.459, -1.492, 1.039],
                    'lens_mm': 37.0,
                    'shift_y': 0},
 'old_S06_camera': {'location': [-1.231578947, -2.219298246, 1.05],
                    'target': [-0.1, -3.2, 1.12847611],
                    'lens_mm': 43.0,
                    'shift_x': 0.0,
                    'shift_y': 0.0,
                    'sensor_height_mm': 36.0,
                    'focus_distance_m': 1.5,
                    'aperture_fstop_candidate': 3.0,
                    'pitch_degrees': 3.0},
 'numeric_proposal_sha256': 'f7d28e8ae5226782056fe0a76c3d3061f2d82068f3b0550e5beb0c6f478999c4',
 'numeric_sign_recipe_sha256': '22264ade94fa0fe3c41b55e35119bd7137522e8699621bead552ccc17b656071'}


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _unit(a):
    size = math.sqrt(_dot(a, a))
    if size <= 1e-12:
        raise ValueError('Degenerate camera vector')
    return tuple(x/size for x in a)


def _basis(spec):
    origin = tuple(spec['location'])
    forward = _unit(tuple(b-a for a, b in zip(origin, spec['target'])))
    right = _unit((forward[1], -forward[0], 0.))
    up = (-right[2]*forward[1]+right[1]*forward[2],
          -right[0]*forward[2]+right[2]*forward[0],
          -right[1]*forward[0]+right[0]*forward[1])
    horizontal = _unit((forward[0], forward[1], 0.))
    return origin, right, up, forward, horizontal


def _linear(keys, frame, index=1):
    a, b = keys[-2:]
    for first, second in zip(keys, keys[1:]):
        if frame <= second[0]:
            a, b = first, second
            break
    t = (float(frame)-a[0])/(b[0]-a[0])
    return tuple(x+(y-x)*t for x, y in zip(a[index], b[index]))


def camera_pose(frame, shot):
    """Pure camera data for the parent's actual camera-construction call."""
    shot = int(shot)
    if shot not in (4, 6):
        return None
    start, end = (70, 94) if shot == 4 else (108, 124)
    if int(frame) != frame or not start <= frame <= end:
        raise ValueError('Joint lookout camera requires an absolute frame in its shot')
    if shot == 4:
        x, y, z, azimuth, pitch, lens, shift = _linear(_DATA['camera_keys'], frame)
        forward = (math.cos(pitch)*math.cos(azimuth), math.cos(pitch)*math.sin(azimuth), math.sin(pitch))
        result = {'location': (x, y, z), 'target': tuple(a+3*b for a, b in zip((x, y, z), forward)),
                  'lens_mm': lens, 'shift_y': shift, 'focus_distance_m': None,
                  'aperture_fstop': None}
    else:
        result = dict(_DATA['S06_camera'])
        # Phone depth changes from about1.30m to.94m at the shared20cm metric.
        # Keep the phone sharp and preserve the former far-field CoC scale:
        # 37.416^2/(3.6*.95) ~= 43^2/(3*1.5). Native DOF is still a candidate.
        result.update(focus_distance_m=.95, aperture_fstop=3.6)
    result.update(sensor_fit='VERTICAL', sensor_height_mm=36., shift_x=0., roll=0.,
                  frame_zero_based=int(frame), shot=shot, status=STATUS)
    return result


def apply_camera(camera, frame, shot):
    """Optional alternative to consuming camera_pose in the scene builder."""
    spec = camera_pose(frame, shot)
    if spec is None:
        return {'applied': False, 'shot': int(shot)}
    from mathutils import Vector
    camera.location = spec['location']
    camera.rotation_mode = 'QUATERNION'
    camera.rotation_quaternion = (Vector(spec['target'])-camera.location).to_track_quat('-Z', 'Y')
    camera.data.lens = spec['lens_mm']
    camera.data.sensor_fit = 'VERTICAL'; camera.data.sensor_height = 36.
    camera.data.shift_x = 0.; camera.data.shift_y = spec['shift_y']
    camera.data.dof.use_dof = spec['focus_distance_m'] is not None
    if camera.data.dof.use_dof:
        camera.data.dof.focus_object = None
        camera.data.dof.focus_distance = spec['focus_distance_m']
        camera.data.dof.aperture_fstop = spec['aperture_fstop']
    return {'applied': True, **spec}


def phone_pose(frame, shot):
    """Rigid absolute-frame pose only; this function never applies scale."""
    from mathutils import Matrix
    shot = int(shot)
    if camera_pose(frame, shot) is None:
        raise ValueError('Phone bundle is scoped to S04 and S06')
    source_refinement = _S04_SOURCE_CASE_RIGID_R11.get(int(frame)) if shot == 4 else None
    if source_refinement is not None:
        position = tuple(source_refinement['position_world_m'])
        rotation = Matrix(source_refinement['rotation_world'])
    else:
        keys = _DATA['phone_keys'][shot]
        position = _linear(keys, frame)
        a, b = keys[-2:]
        for first, second in zip(keys, keys[1:]):
            if frame <= second[0]:
                a, b = first, second
                break
        t = max(0., min(1., (float(frame)-a[0])/(b[0]-a[0])))
        rotation = Matrix(a[2]).to_quaternion().slerp(Matrix(b[2]).to_quaternion(), t).to_matrix()
    result = {'position': position, 'rotation': rotation, 'metric_owner': 'physical_phone.build_physical_phone_case',
              'physical_height_m': .20, 'parented_to_camera': False, 'status': STATUS}
    if source_refinement is not None:
        result['source_case_rigid_refinement_r11'] = {
            'schema': 'V01_S04_F74_F75_SOURCE_CASE_RIGID_HOLD_R11',
            'source_video_sha256': REFERENCE_SHA256, 'source_frame_zero_based': int(frame),
            'source_case_corner_targets_canvas': source_refinement['source_case_corner_targets_canvas'],
            'native_corner_order': ['TOP_RIGHT', 'TOP_LEFT', 'BOTTOM_LEFT', 'BOTTOM_RIGHT'],
            'bottom_left_corner_is_partly_occluded_and_inferred': True,
            'manual_source_corner_uncertainty_canvas_px': .75,
            'max_virtual_case_corner_error_canvas_px': source_refinement['max_corner_error_canvas_px'],
            'source_hand_artwork_unchanged': True, 'camera_and_metric_unchanged': True,
            'scope': [74, 75], 'visual_or_motion_or_actor_contact_pass': False}
    return result


def build_phone(frame, shot):
    """Replace the old builder once; call portrait refinement once afterward."""
    from .physical_phone import build_physical_phone_case
    pose = phone_pose(frame, shot)
    phone = build_physical_phone_case(frame, int(shot), pose['position'], pose['rotation'])
    if max(abs(float(x)-4/3) for x in phone['root'].scale) > 1e-7:
        raise RuntimeError('Shared phone metric was not applied exactly once')
    if 'source_case_rigid_refinement_r11' in pose:
        phone['diagnostics']['source_case_rigid_refinement_r11'] = pose['source_case_rigid_refinement_r11']
    phone['diagnostics']['S04_S06_bundle'] = {
        'schema': SCHEMA, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'numeric_proposal_sha256': _DATA['numeric_proposal_sha256'],
        'native_case_projection_max_error_S06_px': .463,
        'S04_sampled_body_ray_blocks_70_to_94': 0,
        'S04_minimum_phone_sphere_clearance_m': 0.37511438,
        'status': STATUS, 'quality_pass': False}
    phone['root']['handheld_phone_diagnostics_json'] = json.dumps(phone['diagnostics'], sort_keys=True)
    return phone


def actor_guides(frame, shot):
    """Structural guides only. Hidden feet/limb lengths are not author data."""
    if int(shot) == 6:
        from .physical_phone_pose_data import S05_SOLE_KEYS
        latest_frame, latest_sole = S05_SOLE_KEYS[-1]
        old_axis = _DATA['S06_actor_guides']['camera_fit_floor_axis_m']
        delta = math.sqrt(sum((a-b)**2 for a, b in zip(latest_sole, old_axis)))
        return {'photo_crouch': {'world_m': list(latest_sole),
                                'source_sole_frame': latest_frame,
                                'camera_fit_floor_axis_m': old_axis,
                                'camera_fit_axis_to_updated_sole_distance_m': delta,
                                'role': 'Latest observedS05 sole used as inferred hiddenS06 support. Camera/head axis stays fitted; it is not an identical measured foot axis.'},
                **{'owner_s06_'+name: {'world_m': point, 'role': 'Observed contour at inferred crouched depth; no final anatomy'}
                   for name, point in _DATA['S06_actor_guides']['same_depth_candidate_guides_world_m'].items()}}
    if int(shot) == 4:
        spec = camera_pose(frame, shot)
        origin, right, up, forward, _ = _basis(spec)
        position = _linear(_DATA['phone_keys'][4], frame)
        depth = _dot(tuple(a-b for a, b in zip(position, origin)), forward)
        fy = 1920*spec['lens_mm']/36.; cy = 960+1920*spec['shift_y']
        pixel = _linear(S04_HEAD_PIXEL_KEYS, frame)
        point = tuple(origin[i]+depth*(forward[i]+right[i]*(pixel[0]-540)/fy-up[i]*(pixel[1]-cy)/fy) for i in range(3))
        return {'owner_s04_head_top': {'world_m': point, 'approx_source_pixel': pixel,
                   'role': 'Observed72/82/92 bent-head contour keys at phone-depth inference; about6px uncertainty. Feet hidden, no forced standing height'}}
    return {}


def _fixed_anchor():
    spec = camera_pose(82, 4)
    return {'frame': 82, 'location': spec['location'], 'target': spec['target'],
            'lens': spec['lens_mm'], 'sensor_height': 36., 'shift_y': spec['shift_y']}


def _new_ground_level(shot, distance):
    """Native sloped ground, keeping foreground contact atZ0 and old far bases.

    The old flat/decreasing grade was an inference from the old camera. At the
    fixedF82 anchor, preserve its far base projections while changing camera,
    then blend the near terrace into that full-3D grade over7.2..17m. This is a
    bounded topographic candidate, not an inferred exact author elevation.
    """
    edge = 24. if shot == 2 else 7.2
    old_level = -.01-.065*max(0., distance-edge)
    if shot != 4:
        return old_level
    if distance <= 7.2:
        return 0.
    old = _DATA['old_S04_camera']; new = camera_pose(82, 4)
    oc, _, ou, of, oh = _basis(old)
    delta = (distance*oh[0], distance*oh[1], old_level-oc[2])
    old_y = 960-1920*old['lens_mm']/36.*_dot(delta, ou)/_dot(delta, of)
    nc, _, _, nf, _ = _basis(new)
    sine = nf[2]; cosine = math.sqrt(1-sine*sine)
    eta = (960+1920*new['shift_y']-old_y)/(1920*new['lens_mm']/36.)
    denominator = cosine-eta*sine
    if denominator <= .1:
        raise RuntimeError('Shared ground projection became singular')
    new_level = nc[2]+distance*(sine+eta*cosine)/denominator
    weight = max(0., min(1., (distance-7.2)/(17.-7.2)))
    return (old_level+.01)*(1-weight)+new_level*weight


def _transform_existing_signs():
    import bpy
    from mathutils import Matrix, Vector
    bpy.context.view_layer.update()
    checks = {'PARK HERE backing': (31.592, -20.037, 6.8),
              'Dairy board dark frame': (18.47072695039457, -27.83074426725962, 7.529538478853446)}
    for name, location in checks.items():
        obj = bpy.data.objects.get(name)
        if obj is None or (obj.matrix_world.translation-Vector(location)).length > 1e-4:
            raise RuntimeError('Joint bundle requires the original untransformed native '+name)
    prefixes = {'PARK': ('PARK HERE ', 'Observed PARK '),
                'MILK': ('MILK ',),
                'Dairy': ('Dairy ', 'Drinks ')}
    result = {}
    for group, starts in prefixes.items():
        objects = [obj for obj in bpy.context.scene.objects if obj.name.startswith(starts)]
        if not objects:
            raise RuntimeError('Missing native sign family '+group)
        matrix = Matrix(_DATA['sign_transforms'][group])
        scale = matrix.to_scale()
        if max(scale)-min(scale) > 1e-6 or abs(matrix[2][0])+abs(matrix[2][1]) > 1e-10:
            raise RuntimeError('Sign adjustment must preserve uniform metric and vertical axes')
        before = {obj.name: [list(row) for row in obj.matrix_world] for obj in objects}
        for obj in objects:
            if obj.parent is not None:
                raise RuntimeError('Unexpected sign parenting would double-transform native geometry')
            obj.matrix_world = matrix@obj.matrix_world
            obj['joint_lookout_bundle_group'] = group
        result[group] = {'objects': sorted(before), 'matrix_left_multiply': _DATA['sign_transforms'][group],
                         'source_object_matrices_sha256': hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
                         'geometry_material_uv_preserved': True, 'uniform_scale': float(scale[0])}
    return result


def _extend_native_supports(context, common):
    import bpy
    from mathutils import Vector
    removed = []
    for obj in bpy.context.scene.objects:
        if obj.name.startswith(('S04 context PARK lower sign support', 'S04 context Dairy lower sign support')):
            obj.hide_render = True; removed.append(obj.name)
    bpy.context.view_layer.update()
    origin, _, _, _, forward = context.anchor_basis(4)
    rows = []
    for name, width in [('PARK HERE timber pole', .37), ('Dairy tall timber sign pole', .40)]:
        pole = bpy.data.objects.get(name)
        if pole is None or not pole.data.materials:
            raise RuntimeError('Native sign support/material missing')
        corners = [pole.matrix_world@Vector(c) for c in pole.bound_box]
        bottom = min(p.z for p in corners)
        x, y = pole.matrix_world.translation[:2]
        distance = (x-origin[0])*forward[0]+(y-origin[1])*forward[1]
        ground = _new_ground_level(4, distance)
        if bottom > ground+.01:
            common.box('Joint lookout '+name+' ground extension', (x, y, (ground+bottom)/2),
                       (width, width, bottom-ground+.015), pole.data.materials[0])
        rows.append({'native_pole': name, 'base_xy': [x, y], 'old_bottom_z': bottom,
                     'native_ground_z': ground, 'solid_extension_to_ground': bottom > ground+.01})
    return {'hidden_obsolete_extensions': removed, 'native_supports': rows}


def _shared_road_profile(distance):
    """Fixed cross-street level, then the retained distant planted hillside.

    R08's camera-compensated grade made the actual asphalt rise0.86m across
    7.4m and project as a broad gray wall. Road level is independently inferred
    from the unobscured source curb bands in both cuts; it does not inherit a
    background-image projection correction. Original far bases resume at35m.
    """
    keys = ((7.2, 0.), (13.5, 0.), (26., 0.), (26.2, .16),
            (28.2, .16), (32., .80), (35., _new_ground_level(4, 35.)))
    if distance <= keys[0][0]:
        return 0.
    for (a, za), (b, zb) in zip(keys, keys[1:]):
        if distance <= b:
            return za+(zb-za)*(distance-a)/(b-a)
    return _new_ground_level(4, distance)


def _refine_shared_road(context, common):
    """Replace only the failed shared street, curb and near fence/post layer.

    Main cameras,20cm phone poses, signboards, distant houses/trees, terrace
    contact atZ0 and light/material settings outside this layer are untouched.
    All new geometry is fixed in the F82 world basis and reused by S06.
    """
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    old = bpy.data.objects.get('S04 context descending apron road and shoulder')
    post = bpy.data.objects.get('S04 context bare timber post')
    if old is None or old.type != 'MESH' or len(old.data.materials) != 3 or post is None:
        raise RuntimeError('Shared road refinement requires its original native factory layer')
    bpy.context.view_layer.update()
    protected = {obj.name: tuple(v for row in obj.matrix_world for v in row)
                 for obj in scene.objects
                 if obj.type == 'CAMERA' or obj.get('joint_lookout_bundle_group')}
    origin, right, _, _, forward = context.anchor_basis(4)
    origin, right, forward = map(tuple, (origin, right, forward))
    source_bounds = [list(old.matrix_world@Vector(corner)) for corner in old.bound_box]
    hide_prefixes = ('S04 context roadside curb', 'S04 context yellow curb segment',
                     'S04 context road centre dash', 'S04 context fence ')
    hidden = []
    for obj in scene.objects:
        if obj == old or obj == post or obj.name.startswith(hide_prefixes):
            obj.hide_render = True; hidden.append(obj.name)
    paving, _, shoulder = list(old.data.materials)
    asphalt = context._s04_weathered_surface(
        common, 'Joint lookout matte weathered cross street',
        (.028, .023, .017), (.065, .052, .034), .9, .95)
    shader = next(node for node in asphalt.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Specular IOR Level'].default_value = .14
    grass = context._s04_weathered_surface(
        common, 'Joint lookout low planted roadside bank',
        (.025, .037, .005), (.11, .067, .015), .28, 1.)
    vertices, faces, indices = [], [], []
    bands = ((7.2, 13.5, 0), (13.5, 26., 1), (26., 26.2, 2),
             (26.2, 28.2, 2), (28.2, 32., 3), (32., 35., 3),
             (35., 52., 2), (52., 75., 2))
    for near, far, material in bands:
        points = [context._point((origin[0], origin[1], 0.), right, forward,
                                 x, depth, _shared_road_profile(depth))
                  for x, depth in ((-110., near), (110., near), (110., far), (-110., far))]
        context._append_quad(vertices, faces, indices, points, material)
    road = context._mesh(common, 'Joint lookout level cross street and planted verge',
                         vertices, faces, indices, [paving, asphalt, shoulder, grass])
    road['lookout_context_scope'] = 'S04_S06_SHARED'
    road['world_space_fixed'] = True
    curb = bpy.data.materials.get('Lookout old pale curb')
    yellow = bpy.data.materials.get('Lookout curb faded yellow')
    if curb is None or yellow is None:
        raise RuntimeError('Observed shared curb materials missing')
    curb_rows = []
    for label, depth in (('near', 13.40), ('far', 26.10)):
        ob = context._local_box(common, 4, 'Joint lookout '+label+' roadside curb',
                                0., depth, .07, (70., .20, .18), curb, .012)
        ob['lookout_context_scope'] = 'S04_S06_SHARED'
        # Source shows worn yellow sections on the camera-facing curb faces.
        # Use native thin paint volumes, not reference textures or an overlay.
        for x in range(-21, 25, 3):
            context._local_box(common, 4, 'Joint lookout '+label+' worn curb paint',
                               x, depth-.108, .07, (1.30, .018, .14), yellow, .003)
        curb_rows.append({'object': ob.name, 'depth_m': depth, 'top_z_m': .16})
    # The old17m fence and bare pole would now be in the roadway. Put this
    # observed layer on its far verge. Retain the bare pole's F82 top ray and
    # angular shaft width; its source height/depth were never measured units.
    fence_depth = 28.25
    fence_scale = fence_depth/17.
    configured_ground = context._ground_level
    try:
        context._ground_level = lambda shot, distance: _shared_road_profile(distance) if shot == 4 else configured_ground(shot, distance)
        fence = context._picket_fence(common, 4, fence_depth,
                                      fence_scale, 9.*fence_scale, 2.10)
    finally:
        context._ground_level = configured_ground
    bounds = [post.matrix_world@Vector(corner) for corner in post.bound_box]
    old_top = Vector((post.matrix_world.translation.x, post.matrix_world.translation.y,
                      max(point.z for point in bounds)))
    anchor = Vector(origin)
    old_depth = sum((old_top[i]-anchor[i])*forward[i] for i in range(3))
    if not 16.9 < old_depth < 17.1:
        raise RuntimeError('Observed bare timber post no longer matches the audited17m layer')
    factor = fence_depth/old_depth
    top = anchor+(old_top-anchor)*factor
    base = Vector((top.x, top.y, _shared_road_profile(fence_depth)))
    replacement_post = common.rod('Joint lookout bare timber verge post', base, top,
                                  .135*factor, post.data.materials[0], vertices=8)
    replacement_post['lookout_context_scope'] = 'S04_S06_SHARED'
    bpy.context.view_layer.update()
    if any(tuple(v for row in bpy.data.objects[name].matrix_world for v in row) != matrix
           for name, matrix in protected.items()):
        raise RuntimeError('Shared street correction moved a camera or calibrated signboard')
    return {'schema': 'V01_S04_S06_SHARED_ROAD_R08_NATIVE_REPAIR_R01',
            'prior_status': 'R08_VISUAL_FAIL_BROAD_GRAY_RISING_ASPHALT',
            'old_native_surface_bounds': source_bounds, 'hidden_old_layer': sorted(hidden),
            'old_asphalt_depth_z_m': [[10.4, _new_ground_level(4, 10.4)], [17.8, _new_ground_level(4, 17.8)]],
            'new_road_depth_m': [13.5, 26.], 'new_road_surface_z_m': 0.,
            'new_ground_profile_m': [[d, _shared_road_profile(d)] for d in [0., 7.2, 13.5, 26., 26.2, 28.2, 32., 35., 52., 75.]],
            'curbs': curb_rows, 'fence_on_far_verge': fence,
            'bare_post': {'old_top_world_m': list(old_top), 'new_top_world_m': list(top),
                          'new_base_world_m': list(base), 'fixed_F82_top_ray_preserved': True,
                          'depth_scale_inferred': factor},
            'reference_visible_road_bands_px_at1080': {'F82_right': [1100, 1140], 'F114_left': [1400, 1480]},
            'road_depth_and_width_are_inferences': True,
            'protected_camera_and_native_sign_matrices_unchanged': True,
            'physical_phone_camera_contact_data_unchanged': True,
            'far_geometry_and_grade_from35m_preserved': True,
            'no_new_asset_or_reference_pixels': True,
            'status': 'CANDIDATE_PENDING_NATIVE_R09_82_114_AND_CLIP', 'quality_pass': False}


def build_shared_context(frame, shot, camera):
    """Replace build_lookout_context for4/6; original common.lookout runs first.

    The existing context factory is reused with one temporary fixed-anchor and
    grade configuration, restored in finally. No existing source file changes,
    no persistent global change, no concurrent/asynchronous scene building.
    Meshes/asset roots generated by it have fixed world transforms thereafter.
    """
    global _CONTEXT_BUILDING
    import bpy
    from mathutils import Vector
    from . import common, location_lookout_context as context
    shot = int(shot)
    if shot not in (4, 6):
        return {'applied': False, 'shot': shot}
    spec = camera_pose(frame, shot)
    if _CONTEXT_BUILDING or bpy.context.scene.get('joint_lookout_bundle_context_json'):
        raise RuntimeError('Joint context must be constructed once in a fresh scene')
    if any(obj.name.startswith('S04 context measured brown ridgeline') for obj in bpy.context.scene.objects):
        raise RuntimeError('Replace the old context call; do not stack two roadside layouts')
    expected_forward = (Vector(spec['target'])-Vector(spec['location'])).normalized()
    actual_forward = camera.rotation_quaternion@Vector((0., 0., -1.)) if camera.rotation_mode == 'QUATERNION' else camera.rotation_euler.to_quaternion()@Vector((0., 0., -1.))
    if (abs(camera.data.lens-spec['lens_mm']) > 1e-5 or abs(camera.data.shift_y-spec['shift_y']) > 1e-6
            or (camera.location-Vector(spec['location'])).length > 1e-4
            or (actual_forward-expected_forward).length > 1e-5
            or camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > 1e-5):
        raise RuntimeError('Coupled context requires its matching main camera')
    signs = _transform_existing_signs()
    old_anchor = context.ANCHOR_CAMERAS[4]
    old_ground = context._ground_level
    old_roadside = context._roadside_context
    class NativeContextView:
        """Reuse real builders while omitting two obsolete ground extensions."""
        def __getattr__(self, name):
            return getattr(common, name)

        def box(self, name, *args, **kwargs):
            if name.startswith(('S04 context PARK lower sign support', 'S04 context Dairy lower sign support')):
                return None
            return common.box(name, *args, **kwargs)

    def configured_roadside(_common, layout_shot):
        return old_roadside(NativeContextView(), layout_shot)
    _CONTEXT_BUILDING = True
    try:
        context.ANCHOR_CAMERAS[4] = _fixed_anchor()
        context._ground_level = _new_ground_level
        context._roadside_context = configured_roadside
        existing = context.build_lookout_context(shot, camera)
        terrace = bpy.data.objects.get('S04 context bounded parking terrace')
        if terrace is None:
            raise RuntimeError('Missing native shared parking terrace')
        terrace.location.z = -.08  # Native .16m-thick slab has its contact surface at Z0.
        street_refinement = _refine_shared_road(context, common)
        supports = _extend_native_supports(context, common)
    finally:
        context.ANCHOR_CAMERAS[4] = old_anchor
        context._ground_level = old_ground
        context._roadside_context = old_roadside
        _CONTEXT_BUILDING = False
    recipe = {'anchor': _fixed_anchor(), 'sign_matrices': _DATA['sign_transforms'],
              'grade_m': [[d, _shared_road_profile(d)] for d in [0., 7.2, 13.5, 26., 26.2, 28.2, 32., 35., 52., 74., 850.]],
              'street_refinement': street_refinement['schema']}
    result = {'schema': SCHEMA, 'applied': True, 'shot': shot, 'frame_zero_based': int(frame),
              'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'fixed_world_layout_sha256': hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest(),
              'fixed_world_layout': recipe, 'native_sign_adjustments': signs,
              'support_contacts': supports, 'existing_native_factory': existing,
              'shared_road_native_refinement': street_refinement,
              'shared_world_layout_shots': [4, 6], 'camera_parented_objects': False,
              'original_context_configuration_restored': context.ANCHOR_CAMERAS[4] is old_anchor and context._ground_level is old_ground and context._roadside_context is old_roadside,
              'other_shots_including_F101_unchanged': True, 'reference_texture_used': False,
              'native_projection_and_grade_quality_pending': True, 'status': STATUS, 'quality_pass': False}
    if bpy.context.scene.get('lookout_signs_native_fit_json'):
        previous = json.loads(bpy.context.scene['lookout_signs_native_fit_json'])
        current_plaques = [{'object': obj.name, 'world': list(obj.matrix_world.translation)}
                           for obj in bpy.context.scene.objects if obj.name.startswith('MILK octagonal sign border')]
        bpy.context.scene['lookout_signs_native_fit_json'] = json.dumps({
            'schema': SCHEMA+'_CURRENT_SIGNS', 'status': STATUS,
            'baseline_recipe_not_current_pose': previous,
            'current_native_adjustments': signs, 'current_plaque_centers': current_plaques,
            'old_plaque_centres_unchanged_claim_superseded': True,
            'camera_parented': False, 'reference_pixels_as_texture': False}, sort_keys=True)
    bpy.context.scene['joint_lookout_bundle_context_json'] = json.dumps(result, sort_keys=True)
    bpy.context.scene['lookout_context_diagnostics_json'] = json.dumps(result, sort_keys=True)
    return result


def preserve_camera_sky(shot):
    """After portrait refinement, preserve its camera-only sky under new lens.

    An analytic fixed world-direction transform remaps the existing procedural
    camera-ray branch. Physical sky, lighting/reflections and colors are not
    changed. S04 uses only the fixedF82 anchor, so actual camera motion still
    moves against a static world sky; this is not a per-frame camera plate.
    """
    import bpy
    from mathutils import Matrix, Vector
    shot = int(shot)
    if shot not in (4, 6):
        return {'applied': False, 'shot': shot}
    scene = bpy.context.scene
    if scene.get('joint_lookout_bundle_sky_json'):
        return json.loads(scene['joint_lookout_bundle_sky_json'])
    if not scene.get('portrait_lookout_refinement_json'):
        raise RuntimeError('Apply the existing portrait refinement once before sky coordinate preservation')
    world = scene.world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    coords = nodes.get('Portrait fixed world sky directions')
    if coords is None:
        raise RuntimeError('Missing native procedural portrait sky coordinates')
    old = _DATA['old_S04_camera'] if shot == 4 else _DATA['old_S06_camera']
    new = camera_pose(82 if shot == 4 else 114, shot)
    _, old_r, old_u, old_f, _ = _basis(old)
    _, new_r, new_u, new_f, _ = _basis(new)
    scale = new['lens_mm']/old['lens_mm']
    offset = 36*(old['shift_y']-new['shift_y'])/old['lens_mm']
    rows = [[old_f[i]*new_f[j]+scale*old_r[i]*new_r[j]+old_u[i]*(scale*new_u[j]+offset*new_f[j])
             for j in range(3)] for i in range(3)]
    outgoing = [(link.to_node, link.to_socket) for link in list(coords.outputs['Generated'].links)]
    if not outgoing:
        raise RuntimeError('Native portrait sky has no directional consumers')
    for link in list(coords.outputs['Generated'].links):
        links.remove(link)
    combine = nodes.new('ShaderNodeCombineXYZ'); combine.name = 'Joint lookout fixed sky direction components'
    for i, row in enumerate(rows):
        dot = nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        dot.name = 'Joint lookout sky basis '+str(i)
        dot.inputs[1].default_value = row
        links.new(coords.outputs['Generated'], dot.inputs[0])
        links.new(dot.outputs['Value'], combine.inputs[i])
    normal = nodes.new('ShaderNodeVectorMath'); normal.operation = 'NORMALIZE'
    normal.name = 'Joint lookout normalized fixed sky direction'
    links.new(combine.outputs['Vector'], normal.inputs[0])
    for _, socket in outgoing:
        links.new(normal.outputs['Vector'], socket)
    result = {'schema': SCHEMA, 'applied': True, 'shot': shot,
              'fixed_world_direction_matrix': rows, 'source_anchor_frame': 82 if shot == 4 else 114,
              'camera_ray_branch_only': True, 'native_palette_clouds_and_physical_world_preserved': True,
              'camera_following': False, 'reference_image_used': False, 'status': STATUS}
    scene['joint_lookout_bundle_sky_json'] = json.dumps(result, sort_keys=True)
    return result
