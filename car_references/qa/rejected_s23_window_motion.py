"""REJECTED S23 draft retained only for provenance; do not integrate.

Exact source review found a +100px plate reading at F504 and ambiguous late
rear-window corners. The keys below are historical, not a usable candidate.
V01_R12_S23_VERIFIED_LANDMARK_DATASET.json records the original data and errata.

Absolute reference interval F500–533. Fixed camera, original E46 dimensions
and road Z0 remain unchanged. The rear-bodykit mismatch is not repaired by
this trajectory. Burnout/drift is retained; this is not a no-slip simulation.
All frame builders, tire deposits and smoke births must use this same callback.
"""
from pathlib import Path
import hashlib
import math

FPS=24
START_FRAME=500
END_FRAME=533
INTEGRATION_BLOCKED_REASON=(
    'Source pins invalidated: F504 plate X reading and late glass/seat boundary '
    'identities. Await a fit to the verified dataset and independent holdouts.'
)
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
E46_SHA256='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
POSE_KEYS=(
    (500,(0.,-.72,0.)),
    (504,(.07119431462116504,-1.755216761434382,-.16753064650768654)),
    (508,(-.6911509915798111,-3.5738409652347256,-.7610114727176361)),
    (512,(-2.021853533465562,-6.2296511897737705,-1.0057007637510709)),
    (515,(-3.9323787292574353,-8.877142653842837,-1.161091672453558)),
    (518,(-6.704422187593227,-11.61054516827793,-1.057080591464315)),
    (522,(-9.780753041438386,-16.673581184897635,-.26835884310077446)),
    (526,(-10.415761803730629,-22.45283206696359,.3050617045543235)),
    (530,(-9.978576548118905,-29.92154425262113,.5615858350739854)),
    (533,(-7.397367776542147,-31.994749306987984,.9836740957040805)),
)


def _sample(frame):
    """Same shape-preserving Hermite rule as location_city, made pure here."""
    keys=POSE_KEYS
    if frame<=keys[0][0]:return tuple(keys[0][1])
    if frame>=keys[-1][0]:return tuple(keys[-1][1])
    i=next(i for i in range(len(keys)-1)if keys[i][0]<=frame<=keys[i+1][0])
    a,b=keys[i],keys[i+1];duration=b[0]-a[0];t=(frame-a[0])/duration
    def slope(index,dimension):
        if index==0:return (keys[1][1][dimension]-keys[0][1][dimension])/(keys[1][0]-keys[0][0])
        if index==len(keys)-1:return (keys[-1][1][dimension]-keys[-2][1][dimension])/(keys[-1][0]-keys[-2][0])
        before=keys[index][0]-keys[index-1][0];after=keys[index+1][0]-keys[index][0]
        left=(keys[index][1][dimension]-keys[index-1][1][dimension])/before
        right=(keys[index+1][1][dimension]-keys[index][1][dimension])/after
        if left*right<=0:return 0.
        w1=2*after+before;w2=after+2*before
        return (w1+w2)/(w1/left+w2/right)
    return tuple((2*t**3-3*t*t+1)*a[1][d]+(t**3-2*t*t+t)*duration*slope(i,d)
                 +(-2*t**3+3*t*t)*b[1][d]+(t**3-t*t)*duration*slope(i+1,d)
                 for d in range(3))


def _legacy_travel_mapping(frame):
    """Retain existing phase convention; spin mapping is an explicit open gate.

    This is root XY key-polyline distance, not per-wheel rolling distance or
    measured burnout RPM. Keeping the convention isolates the rigid-pose
    candidate. Diagnostics report its speed steps/slip rather than silently
    forcing the driven rear tires to roll without slip.
    """
    total=.72
    for a,b in zip(POSE_KEYS,POSE_KEYS[1:]):
        if frame<=a[0]:break
        fraction=min(1.,(frame-a[0])/(b[0]-a[0]))
        total+=math.hypot(b[1][0]-a[1][0],b[1][1]-a[1][1])*fraction
    return total


def departure_pose(progress):
    """Compatible ``(position, yaw, travel)`` callback for absolute histories."""
    if INTEGRATION_BLOCKED_REASON:
        raise RuntimeError(INTEGRATION_BLOCKED_REASON)
    frame=START_FRAME+(END_FRAME-START_FRAME)*max(0.,min(1.,float(progress)))
    x,y,yaw=_sample(frame)
    return (x,y,0.),yaw,_legacy_travel_mapping(frame)


def pose_at_frame(frame):
    return departure_pose((float(frame)-START_FRAME)/(END_FRAME-START_FRAME))


def _contact_velocity(frame,local):
    a=max(START_FRAME,frame-.001);b=min(END_FRAME,frame+.001)
    def point(f):
        position,yaw,_=pose_at_frame(f);x,y,z=local;c=math.cos(yaw);s=math.sin(yaw)
        return (position[0]+c*x-s*y,position[1]+s*x+c*y,position[2]+z)
    p,q=point(a),point(b)
    return tuple((q[i]-p[i])*FPS/(b-a)for i in range(3))


def motion_contract(frame):
    """JSON-safe diagnostic record; does not mutate a Blender object."""
    frame=float(frame)
    if not START_FRAME<=frame<=END_FRAME:raise ValueError('S23 rigid motion scope is F500–533')
    position,yaw,travel=pose_at_frame(frame)
    velocity=_contact_velocity(frame,(0.,0.,0.));rear={}
    for name,x,y in (('rear_left',.7307307720184326,1.2492441237),
                     ('rear_right',-.7343448102474213,1.2492439747)):
        v=_contact_velocity(frame,(x,y,0.));longitudinal=v[0]*math.sin(yaw)-v[1]*math.cos(yaw)
        lateral=v[0]*math.cos(yaw)+v[1]*math.sin(yaw)
        rear[name]={'ground_velocity_m_per_s':v,'longitudinal_m_per_s':longitudinal,
                    'lateral_m_per_s':lateral,'slip_angle_degrees':math.degrees(math.atan2(lateral,longitudinal))}
    return {'schema':'V01_R12_S23_NAMED_FEATURE_RIGID_PATH_CANDIDATE','frame_zero_based':frame,
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'reference_sha256':REFERENCE_SHA256,'source_asset_sha256':E46_SHA256,
            'position_m':position,'yaw_rad':yaw,'travel_phase_m':travel,'root_velocity_m_per_s':velocity,
            'rear_contacts':rear,'fixed_camera_and_mesh_preserved':True,'start_position_yaw_and_spin_phase_preserved':True,
            'wheel_spin_mapping':'Existing shared spin=travel/.3208; root-key-polyline distance, not wheel-specific RPM',
            'remaining_gates':['Native same-frame and all34-frame motion comparison','Rear/window/bodykit shape residuals',
                               'S22-to-S23 velocity join','Burnout spin/steer vs per-wheel contact velocity'],
            'quality_pass':False,'status':'CANDIDATE_PENDING_GITHUB_NATIVE_AND_MOTION_QA'}
