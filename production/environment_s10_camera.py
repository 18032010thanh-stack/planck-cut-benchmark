"""S10-only physical camera motion correction after F224; native QA pending.

Three static rear-wall features show reference travel of about(36,21)px from
F224 to248, versus the old native(75,40)px. Two orientation channels are fitted
to those architectural displacements at236/248. The original translation,
Euler-Y/roll channel,22mm lens and all assets remain untouched. F200--224 camera
states are exactly retained. Car/wheel coordinates never enter this fit.

Two cubic Hermite spans224->236->248 define Euler X/Z. Incoming derivatives
match the existing223->224 segment; interior/end slopes use the monotone
three-knot construction below. The original per-frame keys encode the same
analytic cubics through explicit free Bezier handles, so subframes are smooth
too. No arbitrary image warp, render/save call or scene replacement is used.
"""
import hashlib
import math
import struct

VERSION = 's10-camera-architecture-motion-01-candidate'
CAMERA_NAME = 'V2 camera S10'
ORIGINAL_KEY_SHA256 = '575f87353f40d0cb89c32b084a1451831c998dafccf6eed664c0efe92f54124a'
KNOT_FRAMES = (224.,236.,248.)
FITTED_DEGREES = {
    0: (86.48933061247135,88.06256970011546),
    2: (-.7174211454013867,.937982670508508),
}


def _require(value, message):
    if not value:
        raise ValueError(message)


def _digest(camera, handles=False):
    digest = hashlib.sha256()
    curves = camera.animation_data.action.fcurves
    for curve in sorted(curves,key=lambda c:(c.data_path,c.array_index)):
        digest.update(curve.data_path.encode()+b'\0')
        digest.update(struct.pack('<II',curve.array_index,len(curve.keyframe_points)))
        for point in curve.keyframe_points:
            digest.update(struct.pack('<2f',*point.co))
            digest.update(point.interpolation.encode()+b'\0')
            if handles:
                digest.update(struct.pack('<4f',*point.handle_left,*point.handle_right))
                digest.update(point.handle_left_type.encode()+b'\0'+point.handle_right_type.encode()+b'\0')
    return digest.hexdigest()


def _curve_spec(curve, fitted):
    by_frame = {int(p.co.x):p for p in curve.keyframe_points}
    y = (float(by_frame[224].co.y),*(math.radians(v) for v in fitted))
    incoming = float(by_frame[224].co.y-by_frame[223].co.y)
    d0,d1 = (y[1]-y[0])/12.,(y[2]-y[1])/12.
    middle = 0. if d0*d1<=0. else 2.*d0*d1/(d0+d1)
    end = (3.*d1-d0)/2.
    if end*d1<=0.:
        end = 0.
    elif abs(end)>3.*abs(d1):
        end = 3.*d1
    return y,(incoming,middle,end)


def _hermite(frame, values, slopes):
    index = 0 if frame<=236. else 1
    start,end = KNOT_FRAMES[index:index+2]
    h = end-start
    t = (frame-start)/h
    a,b = values[index:index+2]
    ma,mb = slopes[index:index+2]
    value = (2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*h*ma+(-2*t**3+3*t*t)*b+(t**3-t*t)*h*mb
    derivative = ((6*t*t-6*t)*a+(-6*t*t+6*t)*b)/h+(3*t*t-4*t+1)*ma+(3*t*t-2*t)*mb
    return value,derivative


def prepare_s10_camera(scene, scene_id):
    if scene_id!='S10':
        return None
    camera = scene.camera
    _require(camera.name==CAMERA_NAME and camera.parent is None and not camera.constraints and
             camera.rotation_mode=='XYZ','Unexpected S10 camera identity or transform owner')
    _require(camera.animation_data and camera.animation_data.action and not camera.animation_data.drivers,
             'S10 requires its original camera action')
    _require(camera.data.type=='PERSP' and abs(camera.data.lens-22.)<.00001 and
             abs(camera.data.sensor_height-36.)<.00001,'Unexpected S10 lens calibration')
    revision = scene.get('master_s10_camera_revision')
    _require(revision in (None,VERSION),'A different S10 camera correction is already applied')
    if revision==VERSION:
        _require(_digest(camera,handles=True)==scene['master_s10_camera_key_sha256'],
                 'Prepared S10 camera curve or handles were changed')
        return dict(version=VERSION,already_prepared=True)
    _require(_digest(camera)==ORIGINAL_KEY_SHA256,'Unexpected original S10 camera animation')
    curves = {(c.data_path,c.array_index):c for c in camera.animation_data.action.fcurves}
    _require(set(curves)=={(path,i) for path in ('location','rotation_euler') for i in range(3)},
             'Unexpected S10 camera channels')
    specs = {}
    for axis,fitted in FITTED_DEGREES.items():
        curve = curves['rotation_euler',axis]
        _require([int(p.co.x) for p in curve.keyframe_points]==list(range(200,249)),
                 'S10 camera key timing changed')
        specs[axis] = _curve_spec(curve,fitted)
    # All preconditions precede mutation. Each one-frame Bezier segment is an
    # exact restriction of the same two three-knot cubic curves, up to float32.
    for axis,(values,slopes) in specs.items():
        curve = curves['rotation_euler',axis]
        for point in curve.keyframe_points:
            frame = int(point.co.x)
            if frame<224:
                continue
            value,derivative = _hermite(frame,values,slopes)
            point.handle_left_type = 'FREE'
            point.handle_right_type = 'FREE'
            if frame>224:
                point.co.y = value
                point.handle_left = (frame-1./3.,value-derivative/3.)
            point.handle_right = (frame+1./3.,value+derivative/3.)
            point.interpolation = 'BEZIER'
        curve.update()
    camera.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    scene['master_s10_camera_revision'] = VERSION
    scene['master_s10_camera_key_sha256'] = _digest(camera,handles=True)
    scene['master_s10_camera_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION,camera=CAMERA_NAME,changed_frames=[225,248],
                knots=list(KNOT_FRAMES),channels=['rotation_euler.x','rotation_euler.z'],
                curve='two cubic Hermite spans encoded as exact per-frame Bezier restrictions',
                fitted_degrees={str(k):list(v) for k,v in FITTED_DEGREES.items()},
                knot_values_radians={str(k):list(v[0]) for k,v in specs.items()},
                knot_slopes_radians_per_frame={str(k):list(v[1]) for k,v in specs.items()},
                preserved=['F200-224 camera states','all camera translations','Euler Y channel','22mm lens','all asset transforms and geometry'],
                coordinate_rmse_px={'236':.8444642,'248':1.0958829},
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
