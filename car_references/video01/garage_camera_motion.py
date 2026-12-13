"""S11 fixed-world camera push, anchored exactly to the frozen F226 view.

Reference tracking uses fixed car, ceiling, lamp, window and floor witnesses.
The whole garage and car stay stationary; no actor, title or exposure change
is used as a motion target. The source holds at223/227/232 are preserved.

Only camera_pose(frame) is required by environment.py. This module does not
import Blender, touch scene objects or run an optimizer on a render worker.
The bounded fit is a candidate, not a native image/motion acceptance result.
See qa/V01_R12_S11_CAMERA_MOTION_CANDIDATE.json for raw tracks and residuals.
"""
import math


SCHEMA='V01_S11_FIXED_WORLD_CAMERA_PUSH_R12'
ANCHOR_FRAME=226
BASE_LOCATION=(-5.1,-6.1,1.52)
BASE_TARGET=(.2,-.15,.92)
LENS_MM=35.
SHIFT_Y=0.

# Actual source-frame cadence, not an eased animation of the set. Coordinates
# are source pose steps relative toF226; the container rate remains24FPS.
PHASE_KEYS=((219,-6.),(220,-5.),(221,-4.),(222,-3.),(224,-2.),
            (225,-1.),(226,0.),(228,1.),(229,2.),(230,3.),(231,4.))

# Metres and radians per source pose step. Joint fixed-lens least-squares
# against18 fixed witnesses; separate car-only/room-only fits were compared.
# This is a short forward/upward push with small heading/pitch/roll changes.
POSITION_PER_STEP=(.03345798568238704,.031137517387614996,.00536190167187662)
AZIMUTH_PER_STEP=.0005350996335851754
ELEVATION_PER_STEP=-.0008728236879807603
ROLL_PER_STEP=.0003396570786387476


def camera_pose(frame):
    """Return the absolute-frame S11 camera, preserving F226 bit-for-bit.

    Roll follows environment._camera's right-multiplied local optical-Z
    convention. F223=F222, F227=F226 and F232=F231 are deliberate holds.
    No interpolation is inserted into the reference's held camera samples.
    """
    if not 219<=frame<=232:
        raise ValueError('S11 garage camera motion exists only at F219-F232')
    key_frame,phase=max((row for row in PHASE_KEYS if row[0]<=frame),
                        key=lambda row:row[0])
    if phase==0.:
        location,target=BASE_LOCATION,BASE_TARGET
    else:
        delta=tuple(t-c for t,c in zip(BASE_TARGET,BASE_LOCATION))
        distance=math.sqrt(sum(v*v for v in delta))
        azimuth=math.atan2(delta[1],delta[0])+phase*AZIMUTH_PER_STEP
        elevation=math.asin(delta[2]/distance)+phase*ELEVATION_PER_STEP
        forward=(math.cos(elevation)*math.cos(azimuth),
                 math.cos(elevation)*math.sin(azimuth),math.sin(elevation))
        location=tuple(c+phase*v for c,v in zip(BASE_LOCATION,POSITION_PER_STEP))
        target=tuple(c+distance*v for c,v in zip(location,forward))
    return {'location':location,'target':target,'lens':LENS_MM,
            'roll':phase*ROLL_PER_STEP,'shift_y':SHIFT_Y,
            'schema':SCHEMA,'anchor_frame':ANCHOR_FRAME,
            'held_key_frame':key_frame,'source_pose_step':phase,
            'geometry_static':True,'lens_locked':True,
            'status':'CANDIDATE_PENDING_GITHUB_F219_F226_F232_AND_24FPS_CLIP'}
