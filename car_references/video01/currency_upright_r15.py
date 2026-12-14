"""A complete native paper pose for the source's upright late-burst note.

The old ID3 became a tall edge-on spike in the actual T render. Five observed
late poses now constrain one complete banknote, with metric long arc and an
isometric end fold. Only this existing slot changes, after the older scoped
producer stages. Earlier383-392, the other37 notes, scans, UVs, optical camera,
SOLD and global opacity remain untouched by this helper.

This is an authored monocular correspondence. Hidden end corners and original
particle identity remain uncertain. Numerical corner fitting is not image,
occlusion or continuous-motion acceptance. No local Blender/image generation.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import struct

DATA_PATH=Path(__file__).with_name('data')/'currency_upright_r15.json'
DATA_SHA256='fbbdbcdd555c142949318b67bfb4d9f27e6faf658b80c911ab763cc49899598f'
raw=DATA_PATH.read_bytes()
if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:
    raise RuntimeError('Source upright-paper data changed after the declared fit')
DATA=json.loads(raw)
LONG_ARC_M=.155956
SELECTED_ID=3

def _packed(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def _sample(frame):
    keys=DATA['keys']
    a=b=keys[-1];t=0.
    if frame<=keys[0]['frame']:a=b=keys[0]
    else:
        for left,right in zip(keys,keys[1:]):
            if frame<=right['frame']:
                a,b=left,right;t=(frame-a['frame'])/(b['frame']-a['frame']);break
    row={k:a[k]+(b[k]-a[k])*t for k in ('u','v','width','curl')}
    row['rotation']=tuple(x+(y-x)*t for x,y in zip(a['rotation'],b['rotation']))
    return row

def override_tracks(poses,frame):
    if not poses or not 393<=frame<=400:return poses
    if isinstance(frame,bool) or int(frame)!=frame:
        raise ValueError('Upright currency requires an absolute integer source frame')
    if sorted(p['id']for p in poses)!=list(range(38)):
        raise RuntimeError('Upright stage requires the retained38 identities')
    original=next(p for p in poses if p['id']==SELECTED_ID)
    if hashlib.sha256(_packed(original)).hexdigest()!=DATA['incoming_selected_pose_sha256'][str(frame)]:
        raise RuntimeError('Upright stage received an unexpected or already changed selected pose')
    protected=_packed([p for p in poses if p['id']!=SELECTED_ID])
    current=dict(original);current.update(_sample(original['pose_frame']))
    current.update(paper_profile='end_fold',curl_phase=0.,twist=0.,
                   distance=LONG_ARC_M/(.84375*current['width']),
                   upright_native_long_arc_m=LONG_ARC_M,
                   upright_r15_data_sha256=DATA_SHA256,
                   upright_absolute_frame=frame)
    for key in ('id','name','parent_track','opacity','pose_frame','status'):
        if current[key]!=original[key]:
            raise RuntimeError('Upright stage changed identity, cadence or opacity')
    current['upright_r15']={
        'schema':DATA['schema'],'data_sha256':DATA_SHA256,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'selected_id':SELECTED_ID,'changed_absolute_frames':[393,400],
        'held_pose_frame':original['pose_frame'],'metric_long_arc_m':LONG_ARC_M,
        'geometry':'Complete existing24-section isometric end-fold sheet; no vertex fitting or UV warp',
        'other37_producer_poses_unchanged':True,
        'other37_pose_sha256':hashlib.sha256(protected).hexdigest(),
        'earlier_producer_receipt_scope':'Each earlier stage only; this later stage intentionally changes ID3',
        'source_particle_identity_recovered':False,
        'inference':DATA['inference'],'visual_pass':False,'motion_pass':False,
        'status':DATA['status']}
    result=[current if p['id']==SELECTED_ID else p for p in poses]
    if _packed([p for p in result if p['id']!=SELECTED_ID])!=protected:
        raise RuntimeError('Upright stage modified a protected other note')
    return result

def native_metric_placement(pose,gate):
    if (pose.get('id')!=SELECTED_ID or pose.get('upright_r15_data_sha256')!=DATA_SHA256
            or pose.get('upright_native_long_arc_m')!=LONG_ARC_M
            or not 393<=pose.get('upright_absolute_frame',0)<=400):
        raise RuntimeError('Unrecognized native upright metric placement')
    if (len(gate)!=4 or not all(math.isfinite(x)for x in gate)
            or gate[1]<=gate[0] or gate[3]<=gate[2] or pose['width']<=0):
        raise RuntimeError('Invalid native upright camera gate')
    left,right,bottom,top=gate
    distance=LONG_ARC_M/((right-left)*pose['width'])
    values=((left+pose['u']*(right-left))*distance,
            (top-pose['v']*(top-bottom))*distance,-distance)
    location=tuple(struct.unpack('<f',struct.pack('<f',v))[0]for v in values)
    if not all(math.isfinite(v)for v in location)or -location[2]<=.05:
        raise RuntimeError('Upright paper is not finite in front of its actual camera')
    return LONG_ARC_M,location
