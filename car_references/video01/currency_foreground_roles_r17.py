"""Three bounded metric paper roles, replacing late unsupported wing supports.

Only17/31/37 at393..400 change after R16. A constant developable sheet and
two full rectangles retain scans, studio, camera and exposure. Occluded ends
remain explicit inference. This is a native-review candidate, not acceptance
of the whole layout, source particle identities or a collision-free world.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import struct

DATA_PATH=Path(__file__).with_name('data')/'currency_foreground_roles_r17.json'
DATA_SHA256='cbf74815d4057c03d594113adddd7bb5e9272b4273bb6cff099312a909f6cae6'
_raw=DATA_PATH.read_bytes()
if hashlib.sha256(_raw).hexdigest()!=DATA_SHA256:
    raise RuntimeError('Foreground numeric evidence changed after freeze')
DATA=json.loads(_raw)
CHANGED_IDS=(17,31,37)
ROLE_BY_ID={17:'A',31:'B',37:'C'}
HOLDS={394:393,397:396,400:399}
LONG_ARC_M=.155956
SHORT_ARC_M=.066294
ASPECT_RATIO=6.14/2.61
PROFILE='foreground_developable_r17'
SECTIONS_LONG=24
SECTIONS_SHORT=8
if (DATA['changed_ids']!=list(CHANGED_IDS) or DATA['active_absolute_frames']!=[393,400]
        or DATA['configured_count']!=38 or DATA['long_arc_m']!=LONG_ARC_M
        or DATA['short_arc_m']!=SHORT_ARC_M or DATA['aspect_ratio']!=ASPECT_RATIO):
    raise RuntimeError('Foreground scope or physical dimensions changed')


def _packed(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def _frame(value):
    if isinstance(value,bool) or not math.isfinite(value) or int(value)!=value:
        raise ValueError('Foreground frame must be a finite absolute integer')
    return int(value)


def _key(note_id,frame):
    if note_id not in CHANGED_IDS:
        raise RuntimeError('Unknown foreground slot')
    rows=[r for r in DATA['keys'] if r['role']==ROLE_BY_ID[note_id]
          and r['frame']==HOLDS.get(frame,frame)]
    if len(rows)!=1:
        raise RuntimeError('Foreground exposure lacks one declared pose')
    return rows[0]


def _profile(note_id):
    return {'paper_profile':PROFILE if note_id==17 else 'flat',
            'curl':0.,'curl_phase':0.,'twist':0.}


def override_tracks(poses,frame):
    frame=_frame(frame)
    if not 393<=frame<=400:
        return poses
    if (not isinstance(poses,list) or [p.get('id') for p in poses]!=list(range(38))
            or hashlib.sha256(_packed(poses)).hexdigest()!=DATA['incoming_all38_pose_sha256'][str(frame)]):
        raise RuntimeError('Foreground requires the exact unrefined R16 producer roster/poses')
    protected=_packed([p for p in poses if p['id'] not in CHANGED_IDS]);result=[]
    for original in poses:
        note_id=original['id']
        if note_id not in CHANGED_IDS:
            result.append(original)
            continue
        row=_key(note_id,frame);current=dict(original)
        current.update({k:row[k] for k in ('u','v','width','rotation','distance')})
        current.update(_profile(note_id))
        current.update(foreground_roles_native_long_arc_m=LONG_ARC_M,
                       foreground_roles_r17_data_sha256=DATA_SHA256,
                       foreground_roles_r17_absolute_frame=frame)
        if (any(current.get(k)!=v for k,v in DATA['incoming_identities'][str(note_id)].items())
                or current['pose_frame']!=HOLDS.get(frame,frame)):
            raise RuntimeError('Foreground changed original identity or held-pose clock')
        current['foreground_roles_r17']={
            'schema':DATA['schema'],'data_sha256':DATA_SHA256,
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'changed_ids':list(CHANGED_IDS),'selected_id':note_id,'role':ROLE_BY_ID[note_id],
            'changed_absolute_frames':[393,400],'held_pose_frame':current['pose_frame'],
            'constant_physical_long_arc_m':LONG_ARC_M,'constant_physical_short_arc_m':SHORT_ARC_M,
            'constant_full_UV':True,'camera_studio_material_unchanged':True,
            'other35_pose_sha256':hashlib.sha256(protected).hexdigest(),
            'other35_producer_poses_exact':True,'accepted_ids3_4_11_13_32_unchanged':True,
            'earlier_producer_receipt_scope':'Earlier stages only; R17 changes17/31/37 afterwards',
            'source_particle_identity_recovered':False,'source_raster_in_production':False,
            'pose_method':row['method'],'limitations':DATA['limitations'],
            'whole_mesh_collision_pass':False,'native_visual_pass':False,
            'native_motion_pass':False,'whole_layout_pass':False,'full_video_QA_rounds':0}
        result.append(current)
    if _packed([p for p in result if p['id'] not in CHANGED_IDS])!=protected:
        raise RuntimeError('Foreground changed a protected paper')
    return result


def unit_paper(curl=0.,phase=0.,twist=0.):
    """Fixed cylinder isometry: arc coordinate and axis rotate material X/Y.

    Cylinder arc length preserves the analytic rectangular surface metric.
    This fixed tessellation is never fitted vertex by vertex or per frame.
    """
    if (curl,phase,twist)!=(0.,0.,0.):
        raise RuntimeError('Foreground paper cannot gain extra curl/phase/twist')
    k=DATA['curve']['curvature_dimensionless'];theta=DATA['curve']['axis_theta_rad']
    c,s=math.cos(theta),math.sin(theta);vertices=[];faces=[];uv=[]
    for j in range(SECTIONS_LONG+1):
        for i in range(SECTIONS_SHORT+1):
            u=j/SECTIONS_LONG;v=i/SECTIONS_SHORT;x=u-.5;y=(v-.5)/ASPECT_RATIO
            b=x*c+y*s;a=-x*s+y*c;bb=math.sin(k*b)/k;z=(1-math.cos(k*b))/k
            vertices.append((bb*c-a*s,bb*s+a*c,z));uv.append((u,v))
    stride=SECTIONS_SHORT+1
    for j in range(SECTIONS_LONG):
        for i in range(SECTIONS_SHORT):
            a=j*stride+i;faces.append((a,a+stride,a+stride+1,a+1))
    return vertices,faces,uv


def unit_metric_derivatives(x,y):
    k=DATA['curve']['curvature_dimensionless'];theta=DATA['curve']['axis_theta_rad']
    c,s=math.cos(theta),math.sin(theta);b=x*c+y*s;t=math.cos(k*b);z=math.sin(k*b)
    return ((t*c*c+s*s,c*s*(t-1),z*c),(c*s*(t-1),t*s*s+c*c,z*s))


def native_metric_placement(pose,gate):
    """Retained native optical gate, with explicit RNA float32 translation."""
    frame=_frame(pose.get('foreground_roles_r17_absolute_frame',0));note_id=pose.get('id')
    if (not 393<=frame<=400 or note_id not in CHANGED_IDS
            or pose.get('foreground_roles_r17_data_sha256')!=DATA_SHA256
            or pose.get('foreground_roles_native_long_arc_m')!=LONG_ARC_M):
        raise RuntimeError('Unknown foreground metric declaration')
    row=_key(note_id,frame)
    if any(_packed(pose.get(k))!=_packed(row[k]) for k in ('u','v','width','rotation','distance')):
        raise RuntimeError('Foreground rigid pose changed after evaluation')
    if (any(pose.get(k)!=v for k,v in _profile(note_id).items())
            or pose.get('pose_frame')!=HOLDS.get(frame,frame)
            or pose.get('opacity')!=((1.+(.30-1.)) if frame==400 else 1.)):
        raise RuntimeError('Foreground intrinsic geometry or exposure changed')
    allowed=((-0.421875,0.421875,-0.75,0.75),
             (-0.42187498742714563,0.42187498742714563,-0.7499999776482589,0.7499999776482589))
    if tuple(gate) not in allowed:
        raise RuntimeError('Foreground requires the retained actual24mm optical gate')
    left,right,bottom,top=gate;distance=LONG_ARC_M/((right-left)*pose['width'])
    xyz=((left+pose['u']*(right-left))*distance,
         (top-pose['v']*(top-bottom))*distance,-distance)
    location=tuple(struct.unpack('<f',struct.pack('<f',v))[0] for v in xyz)
    if not all(math.isfinite(v) for v in location) or -location[2]<=.05:
        raise RuntimeError('Foreground is nonfinite or inside the near guard')
    return LONG_ARC_M,location
