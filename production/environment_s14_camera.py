"""S14 measured shared push-in with fixed camera origin and orientation.

One physical lens/shift family fits independently measured architecture and
the held Host silhouette across47 source frames. F395 is the unchanged optical
basis. The actor adapter uses the same projection, so ground roots and held
ink stay fixed in world space. This is a candidate pending native367/395/413.
"""
import hashlib
import json

VERSION = 's14-fixed-origin-intrinsics-01-candidate'
CAMERA_NAME = 'V2 camera S14'
SOURCE_SCENE_SHA256 = '95239e9ccc4bf0ed43dcc687b2053d446e760615e60b7f62e34479539e480398'
BASE_LENS = 15.067209243774414
# Common least-squares fit to source-only architecture and held-Host tracks.
# Fixed title/subtitles are excluded; F367 flash is excluded from the fit.
AFFINE_RATE = (.001967124497186916, -.2399550929640214, -.9027650650248077)
BASE_LOCATION = (2.056013345718384,-1.3506325483322144,1.0034130811691284)
BASE_ROTATION = (1.6248952150344849,.04893745481967926,1.1751327514648438)


def source_affine(frame):
    """F395 reference pixel -> frame pixel; no rendering or image operation."""
    t = max(367.,min(413.,float(frame)))-395.
    return 1.+AFFINE_RATE[0]*t,AFFINE_RATE[1]*t,AFFINE_RATE[2]*t


def intrinsics(frame):
    scale,tx,ty = source_affine(frame)
    # Blender VERTICAL sensor fit expresses both shifts in image-height units.
    return BASE_LENS*scale,(270.*(1.-scale)-tx)/960.,(ty-480.*(1.-scale))/960.


def _require(value,message):
    if not value:raise ValueError(message)


def _digest(action):
    rows = []
    for curve in sorted(action.fcurves,key=lambda c:(c.data_path,c.array_index)):
        rows.append((curve.data_path,curve.array_index,curve.extrapolation,
                     [(list(p.co),p.interpolation,list(p.handle_left),list(p.handle_right),
                       p.handle_left_type,p.handle_right_type) for p in curve.keyframe_points]))
    return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()


def prepare_s14_camera(scene,scene_id):
    """Apply only the S14 camera-data channels, before the complete actor stage."""
    if scene_id!='S14':return None
    camera = scene.camera
    _require(camera.name==CAMERA_NAME and camera.parent is None and not camera.constraints and
             camera.rotation_mode=='XYZ','Unexpected S14 camera transform owner')
    _require(camera.data.type=='PERSP' and camera.data.sensor_fit=='VERTICAL' and
             abs(camera.data.sensor_height-36.)<.000001 and camera.data.users==1,
             'Unexpected S14 camera calibration or shared data owner')
    _require(camera.animation_data and camera.animation_data.action and not camera.animation_data.drivers and
             camera.data.animation_data and camera.data.animation_data.action and not camera.data.animation_data.drivers,
             'S14 requires its original camera object and lens actions')
    revision = scene.get('master_s14_camera_revision')
    _require(revision in (None,VERSION),'A different S14 camera correction is applied')
    object_action = camera.animation_data.action
    data_action = camera.data.animation_data.action
    if revision==VERSION:
        _require(_digest(object_action)==scene['master_s14_camera_object_sha256'] and
                 _digest(data_action)==scene['master_s14_camera_data_sha256'],
                 'Prepared S14 camera channels were changed')
        return dict(version=VERSION,already_prepared=True)
    curves = {(c.data_path,c.array_index):c for c in object_action.fcurves}
    _require(set(curves)=={(path,i) for path in ('location','rotation_euler') for i in range(3)},
             'Unexpected S14 camera object channels')
    for (path,index),curve in curves.items():
        value = (BASE_LOCATION if path=='location' else BASE_ROTATION)[index]
        _require([int(p.co.x) for p in curve.keyframe_points]==list(range(367,414)) and
                 all(abs(p.co.y-value)<.000001 and p.interpolation=='LINEAR' for p in curve.keyframe_points),
                 'S14 camera origin/orientation is not the original held basis')
    _require([(c.data_path,c.array_index) for c in data_action.fcurves]==[('lens',0)] and
             abs(camera.data.shift_x)+abs(camera.data.shift_y)<.000001,
             'Unexpected original S14 camera-data channels')
    lens = data_action.fcurves[0]
    _require([int(p.co.x) for p in lens.keyframe_points]==list(range(367,414)) and
             all(abs(p.co.y-BASE_LENS)<.000001 and p.interpolation=='LINEAR' for p in lens.keyframe_points),
             'Unexpected original S14 lens keys')
    original_object_sha = _digest(object_action)
    original_data_sha = _digest(data_action)
    # All checks precede edits. Keep camera object curves, geometry and props.
    for point in lens.keyframe_points:point.co.y = intrinsics(point.co.x)[0]
    lens.update()
    for name,index in [('shift_x',1),('shift_y',2)]:
        curve = data_action.fcurves.new(name)
        curve.keyframe_points.add(2)
        for point,frame in zip(curve.keyframe_points,(367.,413.)):
            point.co = (frame,intrinsics(frame)[index]);point.interpolation = 'LINEAR'
        curve.extrapolation = 'CONSTANT';curve.update()
    camera.data.update_tag()
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    _require(_digest(object_action)==original_object_sha,'S14 object transform changed')
    scene['master_s14_camera_revision'] = VERSION
    scene['master_s14_camera_object_sha256'] = original_object_sha
    scene['master_s14_camera_data_sha256'] = _digest(data_action)
    scene['master_s14_camera_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_367_395_413'
    return dict(version=VERSION,camera=CAMERA_NAME,source_scene_sha256=SOURCE_SCENE_SHA256,
                frames=[367,413],identity_frame=395,affine_rate=list(AFFINE_RATE),
                original_object_action_sha256=original_object_sha,original_lens_action_sha256=original_data_sha,
                source_fit_residual_px={'architecture_max':2.802,'held_Host_max':1.595},
                preserved=['camera origin and rotation','all geometry, props and materials','F395 projection'],
                method='one linear physical lens/shift push-in; no output-image warp',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_367_395_413')
