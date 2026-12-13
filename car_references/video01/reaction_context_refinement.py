"""S24 reference context corrections, strictly F534--622.

The first isolated candidate corrects background camera motion only. Four
independent structural patches shrink about the native principal point;
23 accepted matches give a0.347px component RMS for a fixed-camera zoom.
The inherited fixed43mm lens plus forward dolly changes their sizes in the
opposite direction. The exact existing F606 pose/lens is the anchor.

No camera call moves the world, actor support, smoke, debris or light. The
source's independently drawn actor grows while these background landmarks
shrink; the actor silhouette is not used to solve the 3D camera. Its later
A/A+B contact/acting integration remains a separate unresolved requirement.
Geometry/material refinements are intentionally not applied by camera_pose.
"""
from __future__ import annotations
import math

CAMERA_REVISION='V01_S24_R12_FIXED_POSE_REFERENCE_ZOOM_R01'
CAMERA_STATUS='CANDIDATE_PENDING_GITHUB_534_546_558_606_AND_CONTINUOUS_QA'
FRAME_RANGE=(534,622)
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
ANCHOR_FRAME=606
ANCHOR_CAMERA_LOCATION=(2.1,-3.55,1.59)
ANCHOR_CAMERA_TARGET=(2.1,-.3,1.49)
ANCHOR_LENS_MM=43.
SOURCE_IMAGE_ZOOM_RATE=-0.150090290948564
NATIVE_IMAGE_SIZE=(1080,1920)
SELLER_STAND_WORLD=(2.1,-.3,.14)
HEDGE_SUPPORT_WORLD=(3.53,4.8,.89)
CRASH_ORIGIN_WORLD=(2.1,3.2,.14)


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1./math.sqrt(_dot(a,a)))

def _frame(frame):
    frame=float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:
        raise ValueError('S24 camera correction is scoped to reference F534--622')
    return frame


def image_zoom(frame):
    """Measured scalar about principal(540,960), relative to source F534."""
    return 1.+SOURCE_IMAGE_ZOOM_RATE*(_frame(frame)-FRAME_RANGE[0])/(FRAME_RANGE[1]-FRAME_RANGE[0])


def camera_pose(frame):
    """One static physical pose, variable focal length; exact F606 anchor.

    Absolute fractional reference frames are supported. No easing or
    per-frame offset fit is added: source structural motion is linear within
    the measured uncertainty. Vertical36mm sensor, no shift or roll.
    """
    frame=_frame(frame)
    return {'location':ANCHOR_CAMERA_LOCATION,'target':ANCHOR_CAMERA_TARGET,
            'lens':ANCHOR_LENS_MM*image_zoom(frame)/image_zoom(ANCHOR_FRAME),
            'roll':0.,'shift_x':0.,'shift_y':0.,'focus':None,
            'sensor_fit':'VERTICAL','sensor_height':36.,
            'frame_zero_based':frame,'revision':CAMERA_REVISION,'status':CAMERA_STATUS}


def legacy_camera_pose(frame):
    """Audit-only copy of inherited S24 camera; never applied by this module."""
    frame=_frame(frame);u=(frame-534.)/88.
    return {'location':(2.1,-4.+.55*u,1.59),'target':ANCHOR_CAMERA_TARGET,
            'lens':43.,'roll':0.,'shift_x':0.,'shift_y':0.,'focus':None,
            'sensor_fit':'VERTICAL','sensor_height':36.}


def camera_basis(frame=606,legacy=False):
    pose=legacy_camera_pose(frame) if legacy else camera_pose(frame)
    forward=_unit(_sub(pose['target'],pose['location']))
    right=_unit(_cross(forward,(0.,0.,1.)));up=_cross(right,forward)
    return {'origin':pose['location'],'forward':forward,'right':right,'up':up,
            'focal_pixels':1920.*pose['lens']/36.,'image_size':NATIVE_IMAGE_SIZE}


def pixel_ray(pixel,frame=606,normalize=False,legacy=False):
    """World ray through native top-left pixel; forward depth1m by default."""
    b=camera_basis(frame,legacy=legacy);fl=b['focal_pixels']
    ray=_add(b['forward'],_add(_mul(b['right'],(float(pixel[0])-540.)/fl),
                                  _mul(b['up'],(960.-float(pixel[1]))/fl)))
    return _unit(ray) if normalize else ray


def project_native(point,frame=606,legacy=False):
    b=camera_basis(frame,legacy=legacy);d=_sub(point,b['origin']);z=_dot(d,b['forward'])
    if z<=0:raise ValueError('S24 projection point is behind the camera')
    return (540.+b['focal_pixels']*_dot(d,b['right'])/z,
            960.-b['focal_pixels']*_dot(d,b['up'])/z,z)


def camera_contract(frame):
    """Pure receipt for integration; coordinates remain support candidates."""
    return {'schema':CAMERA_REVISION,'frame_zero_based':_frame(frame),
            'status':CAMERA_STATUS,'quality_pass':False,'pose':camera_pose(frame),
            'anchor_frame':ANCHOR_FRAME,'source_image_zoom':image_zoom(frame),
            'world_camera_translation_static':True,'world_camera_rotation_static':True,
            'geometry_lighting_materials_and_effect_states_not_modified':True,
            'support_projections':{name:{'world_m':point,'pixel_and_depth':project_native(point,frame),
                                          'world_support_not_modified':True,'physical_contact_pass':False}
               for name,point in [('seller_stand',SELLER_STAND_WORLD),
                                  ('crash_origin',CRASH_ORIGIN_WORLD),
                                  ('red_panel_hedge_support',HEDGE_SUPPORT_WORLD)]},
            'limits':['Source far-tower/mast tracks retain distinct residuals; do not warp the world to zero every pixel.',
                      '23 near structural matches are camera evidence, not rendered scene or motion acceptance.',
                      'Actor artwork enlarges independently; later A/A+B staging must resolve foot/contact consistency.',
                      'Preimpact haze, postimpact dust/debris and ground occlusion need native review under this camera.']}
