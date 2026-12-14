"""S19 bounded fixed-car camera and existing-pendant candidate.

Call before native2D stage construction. Original parked cars, facade, floor,
materials and mesh topology remain fixed. This source is a candidate requiring
GitHub native visual QA; reprojection residuals are not a similarity score.

The two front pendant groups have measured, constant rigid translations. The
nearest pendant is placed 2m farther into its existing ceiling bay, above the
camera frustum. That unseen placement is practical inference; it has no animated
transform or visibility switch. All emitter/cable/housing parts move together.
"""
import hashlib
import json

VERSION = 's19-fixed-cars-camera-pendants-01-candidate'
CAMERA_NAME = 'V2 camera S19'
SOURCE_SCENE_SHA256 = 'ffac7272ad4eeb3c3945cf862bb64b1f2aa87c8a31b9ed5938f20a92d959feb5'
SOURCE_TRACK_SHA256 = '458fe764206abbc1f2382719619b3919a81c57593074b43e1281bd3ae0eb0bf5'
SOURCE_POSITION = (-.699999988079071, 13.800000190734863, 1.5)
SOURCE_ROTATION = (1.5099676847457886, 4.6981469381535135e-08, 2.957848072052002)
POSITION = (-1.2597542251295222, 14.79227117990336, 1.8743116488848546)
ROTATION = (1.4875120237122097, 4.6981469381535135e-08, 3.1063123111598108)
LENS_MM = 23.56453024424835
DOLLY_MULTIPLIER = 1.5349909025390074
ACTOR_ROOTS = ((-1.1940709773366016, 4.964448527400785, .004),
               (-1.7486715089951006, 5.306271747391157, .004))
PENDANT_GROUPS = (
    ('source_left', (-1.1671182430609426, -1.0250055458076983, .09503656217842377),
     ('V2 pendant housing.001', 'V2 pendant twin diffuser.002', 'V2 pendant twin diffuser.003',
      'V2 thin pendant suspension.002', 'V2 thin pendant suspension.003', 'V2 pendant illumination.001')),
    ('source_right', (-.94, -1.1265771720722277, .08949609268127391),
     ('V2 pendant housing', 'V2 pendant twin diffuser', 'V2 pendant twin diffuser.001',
      'V2 thin pendant suspension', 'V2 thin pendant suspension.001', 'V2 pendant illumination')),
    ('near_ceiling_bay', (0., 2., 0.),
     ('V2 pendant housing.002', 'V2 pendant twin diffuser.004', 'V2 pendant twin diffuser.005',
      'V2 thin pendant suspension.004', 'V2 thin pendant suspension.005', 'V2 pendant illumination.002')),
)
SOURCE_PENDANT_SHA256 = 'b0d4d3de4fa04b411a76bda15ca2a09ee829458bb12df22d6306e878808c8348'


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def camera_track(camera):
    rows = []
    for owner, obj in (('object', camera), ('data', camera.data)):
        _require(obj.animation_data and obj.animation_data.action,
                 'S19 camera must retain its original action')
        _require(not obj.animation_data.drivers and obj.animation_data.action.users == 1,
                 'S19 camera action must be unshared and undriven')
        for curve in obj.animation_data.action.fcurves:
            rows.append(dict(owner=owner, path=curve.data_path, index=curve.array_index,
                             extrapolation=curve.extrapolation,
                             keys=[dict(co=list(k.co), left=list(k.handle_left), right=list(k.handle_right),
                                        left_type=k.handle_left_type, right_type=k.handle_right_type,
                                        interpolation=k.interpolation, easing=k.easing)
                                   for k in curve.keyframe_points]))
    return sorted(rows, key=lambda r: (r['owner'], r['path'], r['index']))


def pendant_state(scene):
    rows = []
    for group, delta, names in PENDANT_GROUPS:
        for name in names:
            obj = scene.objects.get(name)
            _require(obj is not None, 'S19 pendant part missing: ' + name)
            _require(obj.parent is None and not obj.constraints and not obj.animation_data,
                     'S19 pendant part must remain a static unparented asset: ' + name)
            rows.append(dict(name=name, type=obj.type, location=list(obj.location),
                             rotation=list(obj.rotation_euler), scale=list(obj.scale),
                             hidden=bool(obj.hide_render)))
    return rows


def _prepared_sha(scene):
    return _sha(dict(camera=camera_track(scene.camera), pendants=pendant_state(scene)))


def prepare_s19_camera(scene, scene_id):
    if scene_id != 'S19':
        return None
    import bpy
    from mathutils import Vector

    camera = scene.camera
    _require(camera is not None and camera.name == CAMERA_NAME, 'Unexpected S19 active camera')
    existing = scene.get('master_s19_camera_revision')
    _require(existing in (None, VERSION), 'A different S19 camera candidate is already applied')
    if existing == VERSION:
        _require(_prepared_sha(scene) == scene['master_s19_prepared_sha256'],
                 'Prepared S19 camera or pendants changed after their binding')
        return dict(version=VERSION, applied=False, visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')

    _require(camera.parent is None and not camera.constraints and camera.rotation_mode == 'XYZ'
             and all(abs(v-1.) < 1e-7 for v in camera.scale), 'Unexpected S19 camera transform owner')
    _require(camera.data.type == 'PERSP' and camera.data.sensor_fit == 'VERTICAL'
             and abs(camera.data.sensor_height-36.) < 1e-6 and abs(camera.data.sensor_width-36.) < 1e-6
             and abs(camera.data.shift_x) < 1e-7 and abs(camera.data.shift_y) < 1e-7,
             'Unexpected S19 camera intrinsics')
    _require(_sha(camera_track(camera)) == SOURCE_TRACK_SHA256, 'Unexpected immutable S19 camera source')
    _require(_sha(pendant_state(scene)) == SOURCE_PENDANT_SHA256, 'Unexpected immutable S19 pendant layout')
    expected_cars = (('V3_GTR', (.05,9.1,0.), 2.9915926456451416),
                     ('V3_NSX', (-2.75,9.65,0.), 3.1415927410125732))
    for name, position, yaw in expected_cars:
        obj = scene.objects.get(name)
        _require(obj is not None and obj.parent is None
                 and all(abs(a-b) < 1e-5 for a,b in zip(obj.location,position))
                 and abs(obj.rotation_euler.z-yaw) < 1e-6
                 and all(abs(v-1.) < 1e-7 for v in obj.scale), 'S19 original parked car changed: '+name)

    curves = []
    for owner, obj in (('object',camera),('data',camera.data)):
        for curve in obj.animation_data.action.fcurves:
            _require([float(k.co.x) for k in curve.keyframe_points] == list(map(float,range(506,532)))
                     and all(k.interpolation == 'LINEAR' for k in curve.keyframe_points),
                     'S19 camera must retain exactly 26 original linear samples')
            _require((owner == 'object' and curve.data_path in ('location','rotation_euler')
                      and curve.array_index in (0,1,2))
                     or (owner == 'data' and curve.data_path == 'lens' and curve.array_index == 0),
                     'Unexpected S19 camera channel')
            curves.append((owner,curve))
    _require(len(curves) == 7, 'Incomplete S19 camera channel mapping')

    # One affine change of the existing physical trajectory, including handles.
    # Frame order, key timing and the original held 26-frame scene clock survive.
    for owner, curve in curves:
        i = curve.array_index
        def transform(value):
            if owner == 'data':
                return LENS_MM
            if curve.data_path == 'location':
                return POSITION[i] + DOLLY_MULTIPLIER*(value-SOURCE_POSITION[i])
            return value + ROTATION[i] - SOURCE_ROTATION[i]
        for key in curve.keyframe_points:
            co, left, right = transform(key.co.y), transform(key.handle_left.y), transform(key.handle_right.y)
            key.co.y, key.handle_left.y, key.handle_right.y = co, left, right
        curve.update()

    moved = []
    for group, delta, names in PENDANT_GROUPS:
        for name in names:
            scene.objects[name].location += Vector(delta)
        moved.append(dict(group=group, translation=list(delta), parts=list(names)))
    camera.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    scene['master_s19_camera_revision'] = VERSION
    scene['master_s19_prepared_sha256'] = _prepared_sha(scene)
    scene['master_s19_camera_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    receipt = dict(version=VERSION, applied=True, scene_source_sha256=SOURCE_SCENE_SHA256,
                   camera_source_track_sha256=SOURCE_TRACK_SHA256,
                   prepared_sha256=scene['master_s19_prepared_sha256'],
                   camera_at516=dict(position=POSITION, rotation=ROTATION, lens=LENS_MM),
                   existing_dolly_multiplier=DOLLY_MULTIPLIER, fixed_actor_root_proposal=ACTOR_ROOTS,
                   pendant_groups=moved, visual_gate='CANDIDATE_REQUIRES_NATIVE_QA',
                   preserved=['original car roots, yaw, scale and mesh data', 'shared facade and floor',
                              'all materials and light energies', 'all non-pendant assets', 'frame506–531 clock'],
                   remaining_native_gate=['Host chest partially occluded by the unchanged GTR wing endplate',
                                          'car vertical model/layout residual 13–24px',
                                          'shutter right edge about30px left of source',
                                          'room horizon about23.5px above source',
                                          'unresolved ceiling conduit and apparent far-junction correspondence'],
                   near_pendant_inference='Constant unseen ceiling-bay placement; no animated or visibility switch')
    scene['master_s19_camera_receipt_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
