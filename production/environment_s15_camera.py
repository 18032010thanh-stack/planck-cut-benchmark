"""S15-only held physical camera correction using existing foreground facade.

Call prepare_s15_camera(scene, scene_id) after general environment preparation
and BEFORE stage.build: native 2D actors retain their authored pixel targets,
while meshink recomputes their real sidewalk supports through this camera.
The19 existing linear keys/channel are replaced in place; no key time, asset,
door/hinge pose, material, light, floor, or actor drawing is changed.

The actual previous occluder was the2.30m personnel door. The measured source
foreground is better supported by the existing taller facade pilaster view.
The candidate camera stays outside the closed shutter and intersects no mesh.
All9 measured street anchors have <=13.454px residual; foreground edge<=1px,
floor corner<=1px per axis. These are geometry measurements, not a visual pass.
Native F414/F423/F432 canaries must precede the full19-frame sequence.
"""
import hashlib
import json

VERSION = 's15-held-facade-camera-01-candidate'
CAMERA_NAME = 'V2 camera S15'
SOURCE_TRACK_SHA256 = 'a9e6e37be50cb10c4596b6072ca16813fb1711ec81268ec4edc2c60246337b04'
FRAMES = tuple(range(414,433))
POSITION = (-0.21264511979402984, -0.35000000000000486, 3.6300190909419)
ROTATION_EULER = (0.9323628801809275, 0.0, -2.203714080004728)
LENS_MM = 13.992986791208036



def _require(value, message):
    if not value:
        raise ValueError(message)


def camera_track(camera):
    rows = []
    for owner, item in (('object',camera),('data',camera.data)):
        animation = item.animation_data
        _require(animation is not None and animation.action is not None,
                 'S15 source camera must retain its existing authored action')
        _require(not animation.drivers and animation.action.users == 1,
                 'S15 camera action must be unshared and have no drivers')
        for curve in animation.action.fcurves:
            rows.append([owner,curve.data_path,curve.array_index,
                         [[float(p.co.x),float(p.co.y),p.interpolation]
                          for p in curve.keyframe_points]])
    rows.sort(key=lambda row:row[:3])
    return rows


def camera_track_sha256(camera):
    return hashlib.sha256(json.dumps(camera_track(camera),separators=(',',':')).encode()).hexdigest()


def prepare_s15_camera(scene, scene_id):
    if scene_id != 'S15':
        return None
    camera = scene.camera
    _require(camera is not None and camera.name == CAMERA_NAME, 'Unexpected S15 active camera')
    if scene.get('master_s15_camera_revision') == VERSION:
        _require(camera_track_sha256(camera) == scene['master_s15_camera_track_sha256'],
                 'Prepared S15 camera keys changed unexpectedly')
        return dict(version=VERSION, already_prepared=True)
    _require(camera_track_sha256(camera) == SOURCE_TRACK_SHA256,
             'Unexpected immutable S15 camera key source')
    _require(camera.parent is None and not camera.constraints
             and camera.rotation_mode == 'XYZ'
             and all(abs(v-1.)<1e-7 for v in camera.scale),
             'S15 camera requires its original unparented unit-scale frame')
    _require(camera.data.type == 'PERSP' and camera.data.sensor_fit == 'VERTICAL'
             and abs(camera.data.sensor_height-36.)<1e-6
             and abs(camera.data.sensor_width-36.)<1e-6
             and abs(camera.data.shift_x)<1e-7 and abs(camera.data.shift_y)<1e-7,
             'S15 intrinsic changes would invalidate native2D pixel/support projection')
    before = dict(matrix=[list(row)for row in camera.matrix_world],lens=camera.data.lens,
                  track_sha256=SOURCE_TRACK_SHA256)
    values = {('object','location',i):POSITION[i] for i in range(3)}
    values.update({('object','rotation_euler',i):ROTATION_EULER[i] for i in range(3)})
    values[('data','lens',0)] = LENS_MM
    prepared = []
    for owner, item in (('object',camera),('data',camera.data)):
        for curve in item.animation_data.action.fcurves:
            key = (owner,curve.data_path,curve.array_index)
            _require(key in values and tuple(int(p.co.x)for p in curve.keyframe_points)==FRAMES
                     and all(p.interpolation=='LINEAR' for p in curve.keyframe_points),
                     'S15 camera source must contain exactly19 held linear samples')
            prepared.append((curve,values[key]))
    _require(len(prepared)==7, 'Incomplete S15 camera channel mapping')
    # Validation completes before mutation. Preserve every original key time,
    # handle X coordinate, action, extrapolation mode, and all non-camera data.
    for curve, value in prepared:
        for point in curve.keyframe_points:
            point.co.y = value
            point.handle_left.y = value
            point.handle_right.y = value
        curve.update()
    camera.location = POSITION
    camera.rotation_euler = ROTATION_EULER
    camera.data.lens = LENS_MM
    frame, subframe = scene.frame_current, scene.frame_subframe
    scene.frame_set(frame,subframe=subframe)
    scene['master_s15_camera_revision'] = VERSION
    scene['master_s15_camera_track_sha256'] = camera_track_sha256(camera)
    scene['master_s15_camera_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION,prehook=before,
                posthook=dict(matrix=[list(row)for row in camera.matrix_world],lens=camera.data.lens,
                              track_sha256=scene['master_s15_camera_track_sha256']),
                frames=[414,432],held=True,first_derivative_per_frame=0.,
                original_key_count_per_channel=19,key_times_preserved=True,
                stage_order='environment -> S15 camera -> complete native2D stage build -> receipts/render',
                actor_pixel_targets='UNCHANGED; world sidewalk supports recomputed under held camera',
                assets_door_hinge_geometry_materials_lights='UNCHANGED',
                maximum_measured_street_residual_pixels=13.454,
                required_native_canaries=[414,423,432],
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
