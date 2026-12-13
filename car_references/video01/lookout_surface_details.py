"""Observed near-ground paint and concrete joints in the actual S01/S03 cuts.

These are measured line endpoints projected onto a physical ground plane,
then held in world space for the whole shot. No reference pixels are sampled
by Blender, no camera-facing image surface is used, and no car/ground/contact
geometry is altered. Paint width and slab spacing are metre-scale inferences.
"""
import hashlib
import json
import math
from pathlib import Path

from .location_lookout_context import ANCHOR_CAMERAS, anchor_basis


LINE_OBSERVATIONS = {
    1: {'frame':0,'paint_pixels':[(149,1620),(188,1715)],
        'joint_pixels':[(0,1745),(1080,1870)],'paint_width_m':.095},
    3: {'frame':52,'paint_pixels':[(130,1910),(1080,1690)],
        'joint_pixels':[(507,1580),(800,1919)],'paint_width_m':.095},
}
GROUND_TOP = 0.


def intersect_ground(shot,pixel,z=GROUND_TOP):
    origin,right,up,forward,_=anchor_basis(shot)
    fit=ANCHOR_CAMERAS[shot]
    gate_h=fit['sensor_height']/fit['lens'];gate_w=gate_h*1080/1920
    x,y=pixel
    ray=tuple(forward[i]+right[i]*(x/1080-.5)*gate_w+
              up[i]*(.5-y/1920+fit['shift_y'])*gate_h for i in range(3))
    t=(z-origin[2])/ray[2]
    if t<=0:raise ValueError('Observed floor ray is behind the native camera')
    return tuple(origin[i]+t*ray[i] for i in range(3))



def terrace_strip(shot,centre,direction,width,requested_length):
    """Clip the full strip width to the actual finite parking terrace."""
    origin,_,_,_,forward=anchor_basis(shot)
    normal=(-direction[1],direction[0]);depth=sum((centre[i]-origin[i])*forward[i] for i in range(2))
    along=sum(direction[i]*forward[i] for i in range(2))
    half_cross=abs(sum(normal[i]*forward[i] for i in range(2)))*width/2
    near,far=-80.+half_cross+.02,{1:9.,3:6.}[shot]-half_cross-.02
    start,end=-requested_length/2,requested_length/2
    if abs(along)<1e-10:
        if not near<=depth<=far:return None
    else:
        a,b=sorted(((near-depth)/along,(far-depth)/along))
        start=max(start,a);end=min(end,b)
    if end-start<=.001:return None
    shift=(start+end)/2
    adjusted=(centre[0]+direction[0]*shift,centre[1]+direction[1]*shift,centre[2])
    return {'centre':adjusted,'length':end-start,'parameter_range':[start,end],
            'terrace_depth_limits_m':[-80.,{1:9.,3:6.}[shot]],'width_m':width}


def build_lookout_surface_details(shot):
    import bpy
    from . import common as C
    if shot not in LINE_OBSERVATIONS:return {'applied':False,'shot':shot}
    obs=LINE_OBSERVATIONS[shot]
    yellow=C.mat('Lookout observed worn parking stripe',(.62,.34,.040),.91)
    gray=C.mat('Lookout concrete joint pale weathered lip',(.36,.30,.22),.94)
    core=C.mat('Lookout concrete joint narrow seam',(.072,.055,.034),.98)
    hidden=[]
    for ob in bpy.context.scene.objects:
        if ob.name.startswith('Yellow parking'):
            ob.hide_render=True;hidden.append(ob.name)
    lines={}
    for key,width,material in [('paint',obs['paint_width_m'],yellow),('joint',.006,gray)]:
        a,b=[intersect_ground(shot,p) for p in obs[key+'_pixels']]
        d=(b[0]-a[0],b[1]-a[1]);length=math.hypot(*d)
        direction=(d[0]/length,d[1]/length);normal=(-direction[1],direction[0])
        # Finite visible slab/paint extent; no unseen parking lot is built.
        centre=((a[0]+b[0])/2,(a[1]+b[1])/2,GROUND_TOP+.0013)
        extent=8.0 if key=='paint' else 13.0
        offsets=[0.] if key=='paint' else [-2.8,0.,2.8]
        objects=[]
        for offset in offsets:
            pos=(centre[0]+normal[0]*offset,centre[1]+normal[1]*offset,centre[2])
            clip=terrace_strip(shot,pos,direction,width,extent)
            if clip is None:continue
            pos=clip['centre'];actual_extent=clip['length']
            name=f'S{shot:02d} observed '+key+' line'
            ob=C.box(name,pos,(actual_extent,width,.001),material,rotation=math.atan2(direction[1],direction[0]))
            ob['source_frame']=obs['frame'];ob['world_space_fixed']=True
            ob['ground_contact_z']=GROUND_TOP;objects.append({'object_id':ob.name,**clip})
            if key=='joint':
                C.box(name+' central slit',(pos[0],pos[1],pos[2]+.0006),
                      (actual_extent,.0018,.0005),core,rotation=ob.rotation_euler.z)
        lines[key]={'observed_reference_pixels':obs[key+'_pixels'],
                    'world_endpoints':[list(a),list(b)],'width_m':width,
                    'requested_line_extent_m':extent,'objects':objects,'clipped_to_actual_terrace':True}
    proof={'schema':'LOOKOUT_NEAR_SURFACE_NATIVE_R06C','applied':True,'shot':shot,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'status':'CANDIDATE_PENDING_GITHUB_F0_F52_F69',
        'source_frames':[obs['frame']],'old_generic_paint_hidden':hidden,
        'camera_parented':False,'reference_texture_used':False,
        'ground_contact_or_car_changed':False,'lines':lines,
        'inference':'Paint width, finite extent and neighbouring2.8m parallel joints; the measured central line is observed.'}
    return proof
