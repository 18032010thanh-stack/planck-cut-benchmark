"""S17 physical camera fit, tied to fixed facade vertices and a standing actor.

The old front-on camera travelled only0.140m while the screen-keyed actor moved
0.889m along the sidewalk. The source instead holds the actor and moves an
oblique camera. Three measured architecture/actor views constrain this candidate.
The80mm lens, sidewalk, architecture and physical shutter animation are preserved.
Native446/461/475 review is required; small projection residuals are not a pass.
"""
import hashlib
import math
import struct

VERSION = 's17-fixed-support-camera-01-candidate'
CAMERA_NAME = 'V2 camera S17'
SOURCE_SCENE_SHA256 = 'a96895321417144ba9b676d05733ec62006cbe9db1e4ef36f00c0226ba6dd3cb'
ORIGINAL_KEY_SHA256 = 'b4f35281de4aa3ffce72f52d8191de9284bda47db02d7ec745d96dbc4fd621a9'
KNOT_FRAMES = (446.,461.,475.)
FITTED = (
    ((-11.185640959832778,-10.512030356842786,.8047303283065074),
     (.7634146498362974,-.012405212292184484,.00115989975421936)),
    ((-10.80461779755904,-9.937670375987034,.7906059878611346),
     (.7640346505154765,-.010826980363992572,.0003424983528545922)),
    ((-10.481147217856298,-9.039534208630243,.755511215600184),
     (.7866632723751739,-.010994927713354587,.004083447835257122)),
)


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
    _require(camera.data.type=='PERSP' and abs(camera.data.lens-80.)<.00001 and
             abs(camera.data.sensor_height-36.)<.00001 and camera.data.sensor_fit=='VERTICAL' and
             abs(camera.data.shift_x)+abs(camera.data.shift_y)<.00001,
             'Unexpected S17 lens calibration')
    revision = scene.get('master_s17_camera_revision')
    _require(revision in (None,VERSION),'A different S17 camera correction is already applied')
    if revision==VERSION:
        _require(_digest(camera,handles=True)==scene['master_s17_camera_key_sha256'],
                 'Prepared S17 camera curve or handles were changed')
        return dict(version=VERSION,already_prepared=True)
    _require(_digest(camera)==ORIGINAL_KEY_SHA256,'Unexpected original S17 camera animation')
    curves = {(c.data_path,c.array_index):c for c in camera.animation_data.action.fcurves}
    _require(set(curves)=={(path,i) for path in ('location','rotation_euler') for i in range(3)},
             'Unexpected S17 camera channels')
    for curve in curves.values():
        _require([int(p.co.x) for p in curve.keyframe_points]==list(range(446,476)),
                 'S17 camera key timing changed')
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
    camera.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    scene['master_s17_camera_revision'] = VERSION
    scene['master_s17_camera_key_sha256'] = _digest(camera,handles=True)
    scene['master_s17_camera_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_446_461_475'
    return dict(version=VERSION,camera=CAMERA_NAME,frames=[446,475],knots=list(KNOT_FRAMES),
                lens_mm=80.,source_scene_sha256=SOURCE_SCENE_SHA256,
                original_camera_key_sha256=ORIGINAL_KEY_SHA256,
                curve='three physical poses; monotone cubic Hermite location/Euler channels',
                preserved=['all architecture and props','sidewalk support','physical shutter animation','80mm lens'],
                source_measurements='540x960 reference446/461/475; architecture uncertainty2–7px, actor2–4px',
                known_projection_residuals_px={'main_jamb_max':4.682,'door_bottom_max':8.983,
                    'ambiguous_back_jamb_max':11.64,'visible_actor_max':4.013},
                visual_gate='CANDIDATE_REQUIRES_NATIVE_446_461_475')
