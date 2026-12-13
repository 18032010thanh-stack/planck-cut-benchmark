"""Bake measured optical motion onto the actual reconstructed metric scene.

The image tracks supply rotations and translation directions, not original
camera metadata. Metric baseline uses ray depths of this scene at the retained
anchor frame. This keeps near/far parallax instead of simulating camera motion
with a uniform postproduction zoom. Every result still requires clip review.
"""
import json, math, statistics
from pathlib import Path
import bpy
from mathutils import Vector, Matrix, Quaternion

DATA=json.loads(Path(__file__).with_name('camera_motion_measurements.json').read_text())
VIEW_TO_CAMERA=Matrix.Diagonal((1.,-1.,-1.))

def world_basis(spec):
    q=(Vector(spec['target'])-Vector(spec['position'])).to_track_quat('-Z','Y')
    matrix=q.to_matrix()
    if spec.get('roll'):matrix=matrix@Matrix.Rotation(-spec['roll'],3,'Z')
    return matrix@VIEW_TO_CAMERA

def prepare_motion(scene, shot, anchor_spec):
    row=DATA['shots'].get(shot)
    if not row:return None
    c0=Vector(anchor_spec['position']);basis=world_basis(anchor_spec)
    focal=anchor_spec['lens']*1920/36
    depths=[];samples=[];deps=bpy.context.evaluated_depsgraph_get()
    for x,y in row['sample_xy']:
        direction=basis@Vector(((x-540)/focal,(y-960)/focal,1.))
        hit,point,normal,index,obj,matrix=scene.ray_cast(deps,c0,direction.normalized(),distance=80)
        if hit:
            depth=(basis.transposed()@(point-c0)).z
            if 1<depth<40:depths.append(depth);samples.append({'xy':[x,y],'depth_m':depth,'hit':obj.name})
    if len(depths)<5:raise RuntimeError('Insufficient actual geometry depth samples for camera '+shot)
    metric_depth=statistics.median(depths)
    identity={'frame':row['anchor_frame'],'position':c0,'orientation':(basis@VIEW_TO_CAMERA).to_quaternion()}
    keys=[identity]
    for pose in row['poses']:
        rotation=Matrix(pose['rotation_world_to_view']).to_quaternion()
        # These optical estimates were solved at the then-current lens. Small
        # lens revisions use angular correction; the source/hypothesis lenses
        # are saved in the scene receipt so this is never called exact recovery.
        factor=row['measured_lens_hypothesis_mm']/anchor_spec['lens']
        rotation=Quaternion(rotation.axis,rotation.angle*factor).to_matrix()
        baseline=metric_depth/pose['median_triangulated_depth']
        position=c0+basis@(Vector(pose['direction_anchor_view'])*baseline)
        orientation=(basis@rotation.transposed()@VIEW_TO_CAMERA).to_quaternion()
        keys.append({'frame':pose['frame'],'position':position,'orientation':orientation})
    keys.sort(key=lambda k:k['frame'])
    if shot=='S07':
        # The clean early estimate is stable; the blended endpoint is not.
        # Its measured facade-base shift is 26.4px versus41.5px before anchor.
        before=keys[0];ratio=26.415/41.502
        delta=before['orientation']@identity['orientation'].conjugated()
        inverse=Quaternion(delta.axis,-delta.angle*ratio)
        keys.append({'frame':154,'position':c0-(before['position']-c0)*ratio,
                     'orientation':inverse@identity['orientation']})
        # S08's transition uses own warehouse plates155–161. Continue the
        # last observed native S07 motion for those seven frames instead of
        # freezing the backdrop at154. Frames1–154 keep exactly their keys.
        keys.sort(key=lambda k:k['frame'])
        a,b=keys[-2],keys[-1];fraction=7/(b['frame']-a['frame'])
        delta=b['orientation']@a['orientation'].conjugated()
        continuation=Quaternion(delta.axis,delta.angle*fraction)@b['orientation']
        keys.append({'frame':161,'position':b['position']+(b['position']-a['position'])*fraction,
                     'orientation':continuation})
    scene['camera_motion_evidence']=json.dumps({'shot':shot,'anchor_frame':row['anchor_frame'],
        'depth_method':'median actual-scene ray depth at measured reference feature locations',
        'median_depth_m':metric_depth,'valid_geometry_samples':len(depths),
        'lens_at_measurement_mm':row['measured_lens_hypothesis_mm'],
        'lens_at_reconstruction_mm':anchor_spec['lens'],'sample_details':samples,
        'status':'INFERRED_METRIC_PATH_REQUIRES_ACTUAL_MOTION_QA'},sort_keys=True)
    return keys

def at_frame(keys, frame, base):
    if frame<=keys[0]['frame']:a=b=keys[0];t=0.
    elif frame>=keys[-1]['frame']:a=b=keys[-1];t=0.
    else:
        for a,b in zip(keys,keys[1:]):
            if a['frame']<=frame<=b['frame']:
                t=(frame-a['frame'])/(b['frame']-a['frame']);break
    result=dict(base)
    result['position']=tuple(a['position'].lerp(b['position'],t))
    result['orientation_quaternion']=a['orientation'].slerp(b['orientation'],t)
    return result
