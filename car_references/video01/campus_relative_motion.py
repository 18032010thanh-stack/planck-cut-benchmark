"""S15 source-supported small camera motion; preserve the exact F285 anchor.

The source's fixed tower/roof features move35--42px left across279--290,
while near headlamp rings move only7--9px. Native R07 held every camera
and car transform fixed. This helper adds only a small direct camera drift.

The attempted absolute camera/car refit did not resolve the source/native
windshield perspective consistently with the fixed campus world. It is
explicitly rejected. This helper never translates/tilts the car, changes
paint, moves scenery, alters the ground, or declares that static gap solved.
"""
from __future__ import annotations
import math

REVISION='V01_S15_RELATIVE_CAMERA_MOTION_R01'
STATUS='CANDIDATE_PENDING_NATIVE_279_285_290_AND_CONTINUOUS_279_290'
ANCHOR_FRAME=285.
ANCHOR_LOCATION=(1.6206,-5.1583,1.238)
ANCHOR_TARGET=(-.1804,-.3868,3.0857)
ANCHOR_ROLL=.1994
LENS=18.
SHIFT_Y=-.1909
# Translation metres/frame; azimuth,pitch,local-optical-roll radians/frame.
VELOCITY=(-.005256685821588114,-.00662542950974098,-.0022792348644195197,
          -.003289678385403027,.0015197021695604557,.00018391640282787314)
_DELTA=tuple(b-a for a,b in zip(ANCHOR_LOCATION,ANCHOR_TARGET))
_DISTANCE=math.sqrt(sum(v*v for v in _DELTA))
_AZIMUTH=math.atan2(_DELTA[1],_DELTA[0])
_PITCH=math.asin(_DELTA[2]/_DISTANCE)


def camera_pose(frame):
    """Return a camera-only override; it has no bpy/world/object side effect."""
    frame=float(frame)
    if not 279.<=frame<=290.:raise ValueError('S15 relative camera is scoped to279--290')
    elapsed=frame-ANCHOR_FRAME
    location=tuple(ANCHOR_LOCATION[k]+elapsed*VELOCITY[k]for k in range(3))
    az=_AZIMUTH+elapsed*VELOCITY[3];pitch=_PITCH+elapsed*VELOCITY[4]
    forward=(math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch))
    target=tuple(location[k]+_DISTANCE*forward[k]for k in range(3))
    # Exact literal values preserve the existing source code's F285 pose,
    # not merely an equivalent target along the same ray.
    if frame==ANCHOR_FRAME:location,target=ANCHOR_LOCATION,ANCHOR_TARGET
    return {'location':location,'target':target,'lens':LENS,
            'roll':ANCHOR_ROLL+elapsed*VELOCITY[5],'shift_x':0.,'shift_y':SHIFT_Y,'focus':None,
            'diagnostics':{'revision':REVISION,'status':STATUS,'absolute_frame':frame,
                'anchor_frame':285,'anchor_camera_exactly_preserved':True,
                'source_frame_range':[279,290],'velocity_per_frame':VELOCITY,
                'method':'One absolute-frame camera velocity; fixed campus/car remain unchanged.',
                'observed_background_drift_px':{'right_tower':[-35,16],'center_roof_right':[-42,13]},
                'observed_near_headlamp_drift_px':{'inner':[-9,5],'outer':[-7,5]},
                'numeric_relative_motion_residual_max_px':9.8,
                'static_windshield_model_camera_mismatch_resolved':False,
                'car_pose_geometry_steering_and_paint_changed':False,
                'campus_geometry_ground_and_actor_locators_changed':False,
                'lighting_or_fades_changed':False,'quality_pass':False}}
