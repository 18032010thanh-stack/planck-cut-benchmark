"""INACTIVE grounded traffic research for the single fixed R13 city street.

S23 van motion follows the planted branch. Yaris motion follows a constant-
acceleration rear-axle path, so its body heading and four wheel velocities
come from one curve. Existing asset dimensions, materials and UVs stay fixed.
Every vehicle uses the same source frame/24 clock, with no time ellipsis or
pose reset at the observed499-to500 camera cut. The van has constant8.5m/s
speed and a smooth fixed street turn. Source-image residuals, especially S22
under the frozen camera, remain explicit; this is not a visual/motion pass.
Do not activate: its S23 position anchor loses the observed van in S22.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

from . import city_street_junction_r13 as STREET

VERSION='V01_CITY_R13_COMMON_CLOCK_TRAFFIC_CANDIDATE_02'
VAN_SOURCE_SHA='543d6fbabe256106fbb85f0775cf27217b20f44dda4814866d8c7f9bc339b6dc'
VAN_DECODED_SHA='09d740d18601d1d18666cbfc9e45e0ee8b16beb8992e3a0f1cb6cb289d558176'
VAN_SCALE=(1.04,1.18,.98)
VAN_REAR_Y=1.595949954986572
# The S23 contact centroid supplies only a position anchor, never velocity.
# Fixed8.5m/s is a moderate physical inference, deliberately not fitted to the
# large S22 pixel displacement under the still-unapproved frozen camera.
VAN_BRANCH_NORMAL=-14.85153296778387
VAN_ROOT_STATION_AT_500=20.599039693349724
VAN_SPEED_M_S=8.5
VAN_LATERAL_OFFSET=VAN_BRANCH_NORMAL-STREET.CENTRE_BRANCH_NORMAL
VAN_TURN_LENGTH=(STREET.TURN_RADIUS-VAN_LATERAL_OFFSET)*STREET.TURN_ANGLE
VAN_WHEELS={
    'front_left':(.6759981519038594,-1.2950499606132506,.26655998528003694),
    'front_right':(-.6760017985050761,-1.2950499606132506,.26655998528003694),
    'rear_left':(.6759981519038594,1.595949954986572,.26655998528003694),
    'rear_right':(-.6760017985050761,1.595949954986572,.26655998528003694)}
VAN_WHEEL_NAMES={'front_left':'wheel_FL','front_right':'wheel_FR','rear_left':'wheel_RL','rear_right':'wheel_RR'}
# Existing van scale is anisotropic. This is the actual fore-aft tangent
# radius after scale, not its different .26656m vertical support radius.
VAN_TANGENT_ROLL_RADIUS=.3209599822759628
YARIS_SOURCE_SHA='b32117a9b048e80186cf9ebc55f90d0be2ba92dd7ccc96037ab5da91f88c550f'
YARIS_SCALE=1.1766843932616924
YARIS_REAR_Y=1.3927332223516578*YARIS_SCALE
YARIS_REAR_PARAMETERS=(.985314603658191,-37.77450433310888,-1.2219868974139978,
                      12.925215274571904,-1.3153425141073518,5.698790747737535)
YARIS_WHEELS={
    'rear_left':(.770015474815226,1.3927332223516578,.30394973271815606,.30394973271815606),
    'front_left':(.7702087041430832,-1.173400558913626,.3040463473820843,.3032734300706586),
    'rear_right':(-.7699739608685129,1.3927332223516578,.30394973271815606,.30394973271815606),
    'front_right':(-.7701671901963701,-1.173400558913626,.3040463473820843,.3032734300706586)}


def _frame(frame,low):
    if isinstance(frame,bool):raise ValueError('Traffic frame must be a finite number')
    frame=float(frame)
    if not math.isfinite(frame) or not low<=frame<=533.:
        raise ValueError('Traffic frame outside its observed lifetime')
    return frame


def _van_heading(distance):
    u=max(0.,min(1.,distance/VAN_TURN_LENGTH))
    angle=STREET.TURN_ANGLE*(3*u*u-2*u*u*u)
    curvature=STREET.TURN_ANGLE*(6*u-6*u*u)/VAN_TURN_LENGTH
    return angle,curvature


def _van_turn_displacement(distance):
    """Integrate a C2 street turn in physical arc length, not a fitted bridge."""
    distance=max(0.,min(VAN_TURN_LENGTH,float(distance)))
    half=distance/2
    values=[_van_heading(half*(1+x))[0] for x in _GX]
    return (half*sum(w*math.sin(a) for w,a in zip(_GW,values)),
            -half*sum(w*math.cos(a) for w,a in zip(_GW,values)))


@lru_cache(maxsize=1)
def _van_route_geometry():
    delta=_van_turn_displacement(VAN_TURN_LENGTH)
    n,t=STREET.BRANCH_NORMAL,STREET.BRANCH_TANGENT
    y=STREET.TURN_START_Y
    x=(VAN_BRANCH_NORMAL-n[1]*y-sum(a*b for a,b in zip(n,delta)))/n[0]
    start=(x,y);end=tuple(start[i]+delta[i] for i in (0,1))
    s500=VAN_TURN_LENGTH+VAN_ROOT_STATION_AT_500-VAN_REAR_Y-sum(a*b for a,b in zip(t,end))
    return start,end,s500


def physical_clock_time(kind,frame):
    """Same clock origin and slope for traffic and the unchanged hero."""
    frame=_frame(frame,475. if kind=='van' else 500.)
    return (frame-475.)/24


def rear_axle_physical(kind,seconds):
    seconds=float(seconds)
    if kind=='van':
        start,end,s500=_van_route_geometry()
        distance=s500+VAN_SPEED_M_S*(seconds-25/24)
        angle,curvature=_van_heading(distance)
        forward=(math.sin(angle),-math.cos(angle));normal=(math.cos(angle),math.sin(angle))
        if distance<0.:
            point=(start[0],start[1]-distance)
        elif distance>VAN_TURN_LENGTH:
            point=tuple(end[i]+(distance-VAN_TURN_LENGTH)*forward[i] for i in (0,1))
        else:
            delta=_van_turn_displacement(distance)
            point=tuple(start[i]+delta[i] for i in (0,1))
        return point,tuple(v*VAN_SPEED_M_S for v in forward),tuple(v*VAN_SPEED_M_S**2*curvature for v in normal)
    if kind!='yaris':raise ValueError('Unknown city traffic asset')
    x,y,vx,vy,ax,ay=YARIS_REAR_PARAMETERS;dt=seconds-25/24
    return ((x+vx*dt+.5*ax*dt*dt,y+vy*dt+.5*ay*dt*dt),(vx+ax*dt,vy+ay*dt),(ax,ay))


def rear_axle_state(kind,frame):
    return rear_axle_physical(kind,physical_clock_time(kind,frame))


def _rigid_state_physical(kind,seconds):
    rear,velocity,accel=rear_axle_physical(kind,seconds);speed=math.hypot(*velocity)
    if speed<1e-8:raise RuntimeError('Traffic cannot have undefined tangent heading')
    yaw=math.atan2(velocity[0],-velocity[1]);rate=(velocity[0]*accel[1]-velocity[1]*accel[0])/speed**2
    forward=(math.sin(yaw),-math.cos(yaw));length=VAN_REAR_Y if kind=='van' else YARIS_REAR_Y
    root=tuple(rear[i]+forward[i]*length for i in (0,1))+(0.,)
    return rear,velocity,accel,root,yaw,rate


def _wheel_motion_physical(kind,name,seconds):
    rear,velocity,accel,root,yaw,rate=_rigid_state_physical(kind,seconds)
    if kind=='van':x,y,z=VAN_WHEELS[name];length=VAN_REAR_Y;radius=VAN_TANGENT_ROLL_RADIUS
    else:
        x,y,z,r=YARIS_WHEELS[name];x*=YARIS_SCALE;y*=YARIS_SCALE;z*=YARIS_SCALE
        length=YARIS_REAR_Y;radius=r*YARIS_SCALE
    c,s=math.cos(yaw),math.sin(yaw);dx=c*x-s*(y-length);dy=s*x+c*(y-length)
    v=(velocity[0]-rate*dy,velocity[1]+rate*dx)
    forward=(s,-c);axle=(c,s)
    longitudinal=sum(a*b for a,b in zip(v,forward));lateral=sum(a*b for a,b in zip(v,axle))
    steer=math.atan2(lateral,longitudinal) if name.startswith('front') else 0.
    if name.startswith('rear') and abs(lateral)>1e-8:
        raise RuntimeError('Rear-axle trajectory acquired unmodelled lateral wheel slip')
    return {'centre_world_m':(rear[0]+dx,rear[1]+dy,z),'velocity_world_m_s':v,
            'signed_rolling_speed_m_s':math.copysign(math.hypot(*v),longitudinal),
            'steer_about_car_z_radians':steer,'roll_radius_m':radius,
            'rear_axle_side_slip_m_s':lateral if name.startswith('rear') else None}


def wheel_motion(kind,name,frame):
    return _wheel_motion_physical(kind,name,physical_clock_time(kind,frame))


_GX=(-.9602898564975363,-.7966664774136267,-.5255324099163290,-.1834346424956498,
      .1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363)
_GW=(.1012285362903763,.2223810344533745,.3137066458778873,.3626837833783620,
      .3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763)


def _wheel_integral(kind,name,a,b):
    centre=(a+b)/2;half=(b-a)/2
    return half*sum(w*_wheel_motion_physical(kind,name,centre+half*x)['signed_rolling_speed_m_s'] for x,w in zip(_GX,_GW))


@lru_cache(maxsize=8)
def _wheel_prefix(kind,name):
    rows=[0.];end=physical_clock_time(kind,533.)
    for i in range(int(end*192)+1):
        rows.append(rows[-1]+_wheel_integral(kind,name,i/192,(i+1)/192))
    return tuple(rows)


def traffic_state(kind,frame):
    low=475. if kind=='van' else 500.;frame=_frame(frame,low)
    seconds=physical_clock_time(kind,frame)
    rear,v,a,root,yaw,rate=_rigid_state_physical(kind,seconds);wheels={}
    for name in VAN_WHEELS if kind=='van' else YARIS_WHEELS:
        motion=wheel_motion(kind,name,frame);index=int(seconds*192+1e-10)
        distance=_wheel_prefix(kind,name)[index]+_wheel_integral(kind,name,index/192,seconds)
        wheels[name]={**motion,'travel_m':distance,
            'roll_about_car_positive_x_radians':distance/motion['roll_radius_m']}
    return {'schema':VERSION,'status':'INACTIVE_S22_CONTENT_MISMATCH_REQUIRES_JOINT_RECONCILIATION',
        'asset':kind,'frame':frame,'location_m':root,'yaw_radians':yaw,
        'rear_axle_world_m':rear,'rear_axle_velocity_m_s':v,'rear_axle_acceleration_m_s2':a,
        'speed_m_s':math.hypot(*v),'yaw_rate_rad_s':rate,'ground_z_m':0.,'wheels':wheels,
        'yaw_from_own_rear_axle_path_tangent':True,'wheel_phase_from_actual_hub_path':True,
        'physical_path_clock_seconds':seconds,
        'observed_camera_cut':[499,500],'inferred_elapsed_at_cut_seconds':0.,
        'source_fps_audio_or_video_duration_changed':False,
        'source_clock_is_continuous_across_cut':True,
        'clock_origin_frame':475,'clock_rate_seconds_per_frame':1/24,
        'global_hero_worldtime_reconciliation':'COMMON_SOURCE_CLOCK_HERO_PATH_UNCHANGED',
        'uniform_scale':YARIS_SCALE if kind=='yaris' else None,
        'existing_root_scale':VAN_SCALE if kind=='van' else (YARIS_SCALE,)*3,
        'ordinary_driving_pass':False,'motion_pass':False,'visual_pass':False,
        'van_motion_policy':'CONSTANT_8_5_M_S_FIXED_STREET_TURN_NO_HIDDEN_BRIDGE' if kind=='van' else None,
        'source_S22_image_correspondence_open':kind=='van',
        'van_unchanged_anisotropic_tire_shape_requires_review':kind=='van',
        'camera_metric_roof_and_width_residual_open':True}


def van_state(frame):return traffic_state('van',frame)
def yaris_state(frame):return traffic_state('yaris',frame)


def _subtree(root):
    result=[root]
    for obj in result:result.extend(obj.children)
    return result


def _native_support(root,wheel_objects):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    road=bpy.data.objects.get(STREET.ROAD_NAME)
    if road is None or road.get('city_street_junction_revision')!=STREET.VERSION:
        raise RuntimeError('New city traffic requires its actual fixed street support mesh')
    bpy.context.view_layer.update()
    tree=BVHTree.FromPolygons([road.matrix_world@v.co for v in road.data.vertices],
                              [tuple(p.vertices) for p in road.data.polygons],all_triangles=False)
    records={}
    for name,pivot in wheel_objects.items():
        centre=pivot.matrix_world.translation
        hit,normal,index,_=tree.ray_cast(Vector((centre.x,centre.y,.25)),Vector((0,0,-1)),.50)
        if hit is None or abs(hit.z)>2e-5 or normal.z<.9999:
            raise RuntimeError('Traffic tire hub misses the actual Z0 road polygon')
        parts=[o for o in _subtree(pivot) if o.type=='MESH']
        if not parts:raise RuntimeError('Traffic wheel lost native source mesh')
        lowest=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
        if not -.007<=lowest<=.007:
            raise RuntimeError('Traffic wheel not grounded after native steering/rolling')
        records[name]={'pivot':pivot.name,'road_polygon':int(index),'floor_hit_world':list(hit),
                       'lowest_native_wheel_vertex_z_m':lowest,'road_object':road.name}
    return records


def apply_van_motion(root,objects,frame):
    """Call instead of the old Y-only spin loop immediately after van import."""
    import bpy
    from mathutils import Vector,Quaternion
    from . import common as C
    entry=C._entry('kei-van');decoded=C.REPO/Path(entry['path']).parent/'decoded/kei-van.glb'
    if entry['sha256']!=VAN_SOURCE_SHA or hashlib.sha256(decoded.read_bytes()).hexdigest()!=VAN_DECODED_SHA:
        raise RuntimeError('Fixed street van source changed')
    if root.get('asset_id')!='kei-van' or max(abs(a-b) for a,b in zip(root.scale,VAN_SCALE))>1e-6:
        raise RuntimeError('Do not resize the van to conceal the camera metric discrepancy')
    if root.get('city_traffic_motion_r13'):raise RuntimeError('Van motion already applied')
    state=van_state(frame);root.location=state['location_m'];root.rotation_euler.z=state['yaw_radians']
    bpy.context.view_layer.update();wheels={};records={}
    inverse=root.matrix_world.inverted()
    for name,source in VAN_WHEEL_NAMES.items():
        found=[o for o in objects if o.name.split('.')[0]==source]
        if len(found)!=1:raise RuntimeError('Van source wheel pivot identity changed')
        wheel=found[0];world=wheel.matrix_world.copy();base=wheel.matrix_basis.to_quaternion()
        # Preserve the source right-wheel reversed transverse axle.
        axis=(inverse.to_3x3()@world.to_3x3()@Vector((1,0,0))).normalized()
        if abs(axis.x)<.99:raise RuntimeError('Van original wheel axle no longer transverse')
        sign=1. if axis.x>0 else -1.
        turn_axis=wheel.parent.matrix_world.to_3x3().inverted()@(root.matrix_world.to_3x3()@Vector((0,0,1)))
        motion=state['wheels'][name];turn=Quaternion(turn_axis.normalized(),motion['steer_about_car_z_radians'])
        wheel.rotation_mode='QUATERNION'
        wheel.rotation_quaternion=turn@base@Quaternion((1,0,0),sign*motion['roll_about_car_positive_x_radians'])
        wheels[name]=wheel;records[name]={'object':wheel.name,'local_axle_sign':sign,**motion}
    support=_native_support(root,wheels)
    receipt={'schema':VERSION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_sha256':VAN_SOURCE_SHA,'decoded_sha256':VAN_DECODED_SHA,'state':state,
        'original_dimensions_and_root_scale_preserved':True,'wheels':records,'native_road_support':support,
        'quality_pass':False,'motion_pass':False}
    root['city_traffic_motion_r13']=VERSION
    root['city_traffic_motion_r13_json']=json.dumps(receipt,sort_keys=True)
    return receipt


def apply_yaris_motion(camera,frame,creation_receipt):
    """Explicit post-build motion override retaining every native asset guard.

    Returns a new current-frame receipt. Its pre-override pose/projection is
    retained separately; the final state and native mesh witness are rebuilt.
    No historical native receipt file is edited or relabelled.
    """
    import bpy
    from mathutils import Quaternion
    from .approach_car_refinement import _mesh_proof
    root=bpy.data.objects.get(creation_receipt.get('root_object',''))
    if (root is None or root.get('asset_id')!='approaching-yaris-2020'
        or root.get('source_glb_sha256')!=YARIS_SOURCE_SHA
        or creation_receipt.get('source_glb_sha256')!=YARIS_SOURCE_SHA
        or max(abs(float(v)-YARIS_SCALE) for v in root.scale)>1e-6
        or float(creation_receipt.get('state',{}).get('frame',-1))!=float(frame)):
        raise RuntimeError('Yaris source/scale/frame differs from the guarded native builder')
    if root.get('city_traffic_motion_r13'):raise RuntimeError('Yaris motion override already applied')
    owned=set(_subtree(root));bpy.context.view_layer.update()
    before={o.name:tuple(v for r in o.matrix_world for v in r) for o in bpy.context.scene.objects if o not in owned}
    mesh_digest=lambda:hashlib.sha256(b''.join(o.name.encode()+bytes(str([(tuple(v.co)) for v in o.data.vertices]),'utf8')
                     for o in sorted(owned,key=lambda o:o.name) if o.type=='MESH')).hexdigest()
    source_geometry=mesh_digest();state=yaris_state(frame);wheels={}
    receipt=deepcopy(creation_receipt)
    receipt['pre_motion_override']={'state':receipt['state'],'native_proof':receipt['native_proof']}
    for row in receipt['wheel_partitions']:
        pivot=bpy.data.objects.get(row['pivot']);mesh=bpy.data.objects.get(row['mesh_object'])
        if pivot is None or mesh is None or pivot not in owned or mesh not in owned:
            raise RuntimeError('Yaris exact original wheel partition is missing')
        name=row['id'];motion=state['wheels'][name]
        pivot.rotation_mode='QUATERNION'
        pivot.rotation_quaternion=Quaternion((0,0,1),motion['steer_about_car_z_radians'])@Quaternion((1,0,0),motion['roll_about_car_positive_x_radians'])
        row.update(motion);wheels[name]=pivot
    root.location=state['location_m'];root.rotation_euler.z=state['yaw_radians']
    support=_native_support(root,wheels)
    if mesh_digest()!=source_geometry:raise RuntimeError('Yaris motion altered source mesh vertices')
    for name,matrix in before.items():
        if tuple(v for r in bpy.data.objects[name].matrix_world for v in r)!=matrix:
            raise RuntimeError('Yaris motion changed an unrelated scene object')
    receipt['state']=state;receipt['native_proof']=_mesh_proof(list(owned),camera,bpy.context.scene)
    receipt['city_traffic_motion_r13']={'schema':VERSION,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'original_geometry_sha256':source_geometry,'native_road_support':support,
        'source_geometry_materials_and_scale_preserved':True,'unrelated_object_transforms_preserved':True,
        'replaces_only_old_motion_and_final_projection':True,'quality_pass':False,'motion_pass':False}
    root['city_traffic_motion_r13']=VERSION
    root['approach_car_diagnostics_json']=json.dumps(receipt,sort_keys=True)
    return receipt
