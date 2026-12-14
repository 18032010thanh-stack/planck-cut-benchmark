"""S17 joint facade, shutter, actor and parked-car camera calibration.

Actual previous facade-only fit pushed both parked cars outside the image.
This revision fits actual car landmarks together with facade and a held2D
actor. Both licensed car roots, all architecture and prop geometry remain
unchanged. One lens107.01076mm and a smooth camera path replace the previous
oblique80mm path. The physical shutter follows three measured opening knots.
The fixed actor plane is retargeted once, never translated by outputframe.

Measured reprojection RMS13.60px/max29.79px is a fit residual, not a visual
similarity score. Native446/461/475 must verify the whole reveal, material,
foot support and actual car visibility before the remaining27positions.
"""
import hashlib
import math
import struct

VERSION = 's17-joint-reveal-camera-02-candidate'
CAMERA_NAME = 'V2 camera S17'
SOURCE_SCENE_SHA256 = 'a96895321417144ba9b676d05733ec62006cbe9db1e4ef36f00c0226ba6dd3cb'
ORIGINAL_KEY_SHA256 = 'b4f35281de4aa3ffce72f52d8191de9284bda47db02d7ec745d96dbc4fd621a9'
KNOT_FRAMES = (446.,461.,475.)
FITTED = (((-3.370513982711032, -25.322591225277456, 0.8365169103804384), (0.08501301430936702, -0.0025582368628332213, -0.011960673217210137)), ((-3.1859159643194976, -24.21202487694877, 0.8374584260804931), (0.07530547195462815, -0.0027609555676869437, -0.0063056957038772725)), ((-2.9626364356509014, -23.18497019516471, 0.8488582336419425), (0.06321173890203036, -0.004287985072237656, 0.005607135725819677)))
TARGET_LENS = 107.01076069577493
SHUTTER_HEIGHTS = (0.3323385504519392, 0.7974860224438549, 1.4312423368153482)


def _require(value, message):
    if not value:
        raise ValueError(message)


def _digest(camera, handles=False):
    digest = hashlib.sha256()
    for curve in sorted(camera.animation_data.action.fcurves,
                        key=lambda c:(c.data_path,c.array_index)):
        digest.update(curve.data_path.encode()+b'\0')
        digest.update(struct.pack('<II',curve.array_index,len(curve.keyframe_points)))
        for point in curve.keyframe_points:
            digest.update(struct.pack('<2f',*point.co))
            digest.update(point.interpolation.encode()+b'\0')
            if handles:
                digest.update(struct.pack('<4f',*point.handle_left,*point.handle_right))
                digest.update(point.handle_left_type.encode()+b'\0'+point.handle_right_type.encode()+b'\0')
    return digest.hexdigest()


def _euler(angles):
    from mathutils import Vector,Matrix
    yaw,pitch,roll = angles
    forward = Vector((math.sin(yaw)*math.cos(pitch),
                      math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    right = Vector((math.cos(yaw),-math.sin(yaw),0.))
    up = right.cross(forward)
    r = right*math.cos(roll)+up*math.sin(roll)
    u = -right*math.sin(roll)+up*math.cos(roll)
    return tuple(Matrix((r,u,-forward)).transposed().to_euler('XYZ'))


def _slopes(y):
    h0,h1 = KNOT_FRAMES[1]-KNOT_FRAMES[0],KNOT_FRAMES[2]-KNOT_FRAMES[1]
    d0,d1 = (y[1]-y[0])/h0,(y[2]-y[1])/h1
    if d0*d1<=0:
        middle = 0.
    else:
        w0,w1 = 2*h1+h0,h1+2*h0
        middle = (w0+w1)/(w0/d0+w1/d1)
    def end(here,other,ha,hb):
        d = ((2*ha+hb)*here-ha*other)/(ha+hb)
        if d*here<=0:return 0.
        if here*other<0 and abs(d)>3*abs(here):return 3*here
        return d
    return end(d0,d1,h0,h1),middle,end(d1,d0,h1,h0)


def _hermite(frame, values, slopes):
    index = 0 if frame<=461. else 1
    start,end = KNOT_FRAMES[index:index+2]
    h = end-start;t = (frame-start)/h
    a,b = values[index:index+2];ma,mb = slopes[index:index+2]
    value = (2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*h*ma+(-2*t**3+3*t*t)*b+(t**3-t*t)*h*mb
    derivative = ((6*t*t-6*t)*a+(-6*t*t+6*t)*b)/h+(3*t*t-4*t+1)*ma+(3*t*t-2*t)*mb
    return value,derivative


def prepare_s17_camera(scene, scene_id):
    """Apply once, before the complete S17 actor stage. No render or save."""
    if scene_id!='S17':return None
    camera = scene.camera
    _require(camera.name==CAMERA_NAME and camera.parent is None and
             not camera.constraints and camera.rotation_mode=='XYZ',
             'Unexpected S17 camera identity or transform owner')
    _require(camera.animation_data and camera.animation_data.action and
             not camera.animation_data.drivers,'S17 requires its original camera action')
    revision = scene.get('master_s17_camera_revision')
    _require(camera.data.type=='PERSP' and abs(camera.data.lens-(TARGET_LENS if revision==VERSION else 80.))<.0001 and
             abs(camera.data.sensor_height-36.)<.00001 and camera.data.sensor_fit=='VERTICAL' and
             abs(camera.data.shift_x)+abs(camera.data.shift_y)<.00001,
             'Unexpected S17 lens calibration')
    _require(revision in (None,VERSION),'A different S17 camera correction is already applied')
    if revision==VERSION:
        _require(_digest(camera,handles=True)==scene['master_s17_camera_key_sha256'],
                 'Prepared S17 camera curve or handles were changed')
        _require(_digest(camera.data,handles=True)==scene['master_s17_lens_key_sha256'], 'Prepared S17 lens keys changed')
        _require(_digest(scene.objects['V2 rolling shutter control'],handles=True)==scene['master_s17_shutter_key_sha256'], 'Prepared S17 shutter keys changed')
        return dict(version=VERSION,already_prepared=True)
    _require(_digest(camera)==ORIGINAL_KEY_SHA256,'Unexpected original S17 camera animation')
    curves = {(c.data_path,c.array_index):c for c in camera.animation_data.action.fcurves}
    _require(set(curves)=={(path,i) for path in ('location','rotation_euler') for i in range(3)},
             'Unexpected S17 camera channels')
    for curve in curves.values():
        _require([int(p.co.x) for p in curve.keyframe_points]==list(range(446,476)),
                 'S17 camera key timing changed')
    lens_action = camera.data.animation_data.action
    _require(lens_action and lens_action.users==1 and not camera.data.animation_data.drivers,
             'Unexpected S17 lens owner')
    _require(len(lens_action.fcurves)==1, 'Unexpected S17 camera-data animation')
    lens_curve = lens_action.fcurves[0]
    _require(lens_curve.data_path=='lens' and lens_curve.array_index==0 and
             [int(p.co.x)for p in lens_curve.keyframe_points]==list(range(446,476)) and
             all(abs(p.co.y-80.)<.00001 and p.interpolation=='LINEAR'for p in lens_curve.keyframe_points),
             'Unexpected S17 original80mm lens keys')
    control = scene.objects.get('V2 rolling shutter control')
    _require(control is not None and control.animation_data and control.animation_data.action and
             control.animation_data.action.users==1 and not control.animation_data.drivers,
             'Unexpected physical shutter owner')
    shutter_curves = {(c.data_path,c.array_index):c for c in control.animation_data.action.fcurves}
    _require(set(shutter_curves)=={('location',i)for i in range(3)}, 'Unexpected physical shutter channels')
    original_frames = [1,440,445,446,452,461,475,599]
    original_z = [0.,0.,.25,.3,.44,.7,1.1,1.1]
    for (path,axis),curve in shutter_curves.items():
        _require([int(p.co.x)for p in curve.keyframe_points]==original_frames and
                 all(p.interpolation=='LINEAR' and abs(p.co.y-(original_z[i]if axis==2 else 0.))<1e-6
                     for i,p in enumerate(curve.keyframe_points)), 'Unexpected source shutter track')
    original_car_roots = {'V3_GTR':(.05,9.1,2.991592645645),'V3_NSX':(-2.75,9.65,math.pi)}
    for name,(x,y,yaw) in original_car_roots.items():
        obj=scene.objects[name]
        _require(abs(obj.location.x-x)+abs(obj.location.y-y)+abs(obj.location.z)<1e-5 and
                 abs(obj.rotation_euler.z-yaw)<1e-6 and all(abs(v-1.)<1e-7 for v in obj.scale),
                 'S17 fitted parked car root moved: '+name)
    # Correspondences are genuine existing face corners, not new screen anchors.
    expected_bounds = {
        'V2 facade solid pier':((-4.15,-.25,0.),(-3.55,-.05,4.9)),
        'V2 facade light concrete pilaster.001':((.41,-.39,0.),(.63,-.09,6.1)),
        'V2 front sidewalk':((-8.,-17.5,-.16),(8.,0.,0.)),
    }
    from mathutils import Vector
    for name,expected in expected_bounds.items():
        obj = scene.objects.get(name)
        _require(obj is not None and obj.type=='MESH','Missing fitted S17 architecture '+name)
        points = [obj.matrix_world@Vector(p) for p in obj.bound_box]
        actual = [[fun(p[i] for p in points) for i in range(3)] for fun in (min,max)]
        _require(max(abs(a-b) for row,ref in zip(actual,expected) for a,b in zip(row,ref))<.0001,
                 'Fitted S17 architecture moved: '+name)
    rotations = [_euler(angles) for _,angles in FITTED]
    specs = {}
    for path in ('location','rotation_euler'):
        for axis in range(3):
            values = tuple((FITTED[i][0] if path=='location' else rotations[i])[axis] for i in range(3))
            specs[path,axis] = values,_slopes(values)
    # Preconditions precede all edits. Each one-frame Bezier segment is the
    # restriction of the same monotone three-knot physical motion, also at subframes.
    for channel,curve in curves.items():
        values,slopes = specs[channel]
        for point in curve.keyframe_points:
            frame = int(point.co.x);value,derivative = _hermite(frame,values,slopes)
            point.handle_left_type = point.handle_right_type = 'FREE'
            point.co.y = value
            point.handle_left = (frame-1./3.,value-derivative/3.)
            point.handle_right = (frame+1./3.,value+derivative/3.)
            point.interpolation = 'BEZIER'
        curve.update()
    for point in lens_curve.keyframe_points:
        point.co.y=TARGET_LENS;point.handle_left.y=TARGET_LENS;point.handle_right.y=TARGET_LENS
    lens_curve.update();camera.data.lens=TARGET_LENS
    # Keep the real shutter assembly. Only its existing Z-channel changes;
    # the pre-cut keys through445 remain exact, then the opening stays monotone.
    zcurve=shutter_curves['location',2];zslopes=_slopes(SHUTTER_HEIGHTS)
    points=list(zcurve.keyframe_points)
    for i,point in enumerate(points):
        frame=int(point.co.x)
        if frame<446:continue
        value,derivative = _hermite(frame,SHUTTER_HEIGHTS,zslopes) if frame<=475 else(SHUTTER_HEIGHTS[-1],0.)
        left=(frame-original_frames[i-1])/3.;right=(original_frames[i+1]-frame)/3. if i+1<len(points)else left
        point.handle_left_type=point.handle_right_type='FREE';point.co.y=value
        point.handle_left=(frame-left,value-derivative*left)
        point.handle_right=(frame+right,value+(derivative if frame<475 else 0.)*right)
        point.interpolation='BEZIER'
    zcurve.update()
    camera.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    scene['master_s17_camera_revision'] = VERSION
    scene['master_s17_camera_key_sha256'] = _digest(camera,handles=True)
    scene['master_s17_lens_key_sha256'] = _digest(camera.data,handles=True)
    scene['master_s17_shutter_key_sha256'] = _digest(control,handles=True)
    scene['master_s17_camera_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_446_461_475'
    return dict(version=VERSION,camera=CAMERA_NAME,frames=[446,475],knots=list(KNOT_FRAMES),
                lens_mm=TARGET_LENS,source_scene_sha256=SOURCE_SCENE_SHA256,
                original_camera_key_sha256=ORIGINAL_KEY_SHA256,
                curve='jointly fitted three poses; monotone cubic location/Euler and physical shutter',
                shutter_height_m=list(SHUTTER_HEIGHTS),
                preserved=['both original car roots and all prop geometry','all architecture/materials/lights',
                           'sidewalk support','fixed2Ddrawing topology and held expression'],
                source_measurements='540x960 source446/461/475 facade/actor plus461/475 car landmarks',
                known_fit_residual_px={'rms':13.6016456441,'max':29.7910055550},
                visual_gate='CANDIDATE_REQUIRES_NATIVE_446_461_475')
