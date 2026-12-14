"""One editable, native scene with deterministic 454-position object/camera keys.

Coordinates are metres. One owner (evaluate) controls camera, vehicle root and
control transforms. No actor geometry is present in this environment master.
"""
import math
from pathlib import Path
import bpy
from mathutils import Vector
from uphill.native import setup_scene, camera, look_at, material, empty
from uphill.city import build_city, road_z
from uphill.cabin import build_cabin
from uphill.vehicles import build_vehicles


SHOTS=[
    (1,26,'cabin_two_shot_moving'),(27,56,'gear_closeup'),
    (57,65,'backseat_to_dashboard'),(66,72,'driver_front_stop'),
    (73,83,'exterior_rear_right_high_advance'),(84,99,'exterior_left_side_slope_hold'),
    (100,123,'passenger_tilted_close'),(124,143,'exterior_low_curb_front'),
    (144,166,'driver_front_held'),(167,193,'driver_pov'),
    (194,213,'front_three_quarter_queue'),(214,231,'pickup_window_high'),
    (232,245,'queue_high_overhead'),(246,265,'magenta_coupe_anime_cabin'),
    (266,287,'rear_queue_pickup_speaker_deck'),(288,319,'driver_front_close_radialblur'),
    (320,335,'passenger_close_radialblur'),(336,360,'front_windshield_static'),
    (361,370,'driver_low_angle'),(371,379,'wheel_footwell_and_gear'),
    (380,393,'rear_quarter'),(394,397,'launch_impact'),
    (398,418,'smoke_airborne_departure'),(419,454,'pickup_window_reaction')]


def shot_for(frame):
    for i,(a,b,name) in enumerate(SHOTS,1):
        if a <= frame <= b:return i,a,b,name
    raise ValueError(frame)


def _smoke():
    mat=bpy.data.materials.new('Launch.Soot volume');mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    volume=nt.nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value=(.025,.024,.022,1)
    volume.inputs['Anisotropy'].default_value=.12
    tc=nt.nodes.new('ShaderNodeTexCoord')
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=12.
    noise.inputs['Detail'].default_value=4.
    nt.links.new(tc.outputs['Generated'],noise.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.30;ramp.color_ramp.elements[0].color=(0,0,0,1)
    ramp.color_ramp.elements[1].position=.65;ramp.color_ramp.elements[1].color=(6.,6.,6.,1)
    nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],volume.inputs['Density'])
    nt.links.new(volume.outputs['Volume'],out.inputs['Volume'])
    puffs=[]
    for i in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.)
        o=bpy.context.object;o.name='Launch.Soot.%02d'%i
        o.data.materials.append(mat);o.hide_render=True
        puffs.append(o)
    return puffs


def build(asset_dir, samples=32):
    s=setup_scene(samples)
    city=build_city()
    cars=build_vehicles(asset_dir)
    cabin=build_cabin(cars['hero'])
    cam=camera('Uphill.Camera',(0,-4,2),(0,0,.8),35)
    cam.data.sensor_fit='HORIZONTAL'
    ctx={'scene':s,'city':city,'cars':cars,'cabin':cabin,'camera':cam,'smoke':_smoke()}
    s.frame_start=1;s.frame_end=454
    s['reference_sha256']='83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8'
    s['reference_frame_origin']='F0001=t0; t=(frame-1)/24'
    s['actor_free']=True
    return ctx


def _set_car(root, y, x=-1.7, airborne=0., tilt=None):
    root.location=(x,y,road_z(y)+airborne)
    root.rotation_euler=(tilt if tilt is not None else (-math.atan(.16) if y>=-18 else 0.),0,0)


def _camera_local(cam, parent, position, target, lens, roll=0.):
    bpy.context.view_layer.update()
    cam.location=parent.matrix_world@Vector(position)
    target=parent.matrix_world@Vector(target)
    cam.data.lens=lens
    look_at(cam,target,roll)


def _camera_world(cam, position, target, lens, roll=0.):
    cam.location=position;cam.data.lens=lens
    look_at(cam,target,roll)


def _key_transform(o,frame):
    o.keyframe_insert('location',frame=frame)
    o.keyframe_insert('rotation_euler',frame=frame)


def hero_y(frame):
    if frame<=56:return 14.-.22*(frame-1)
    if frame<=83:return 1.9*(1-(frame-56)/27.)**2
    if frame<=390:return 0.
    if frame<=397:return -.6*(frame-390)**2
    return -29.4-(frame-397)*2.4


def early_queue_setback(frame):
    """Inferred spacing: source U05/F84 shows no pickup in the foreground.

    One extra metre clears U05 with its unchanged camera. The unmeasured
    approach eases to the established queue positions by F124; hero is untouched.
    """
    t=max(0.,min(1.,(frame-84.)/40.))
    return 1.-t*t*(3.-2.*t)


def evaluate(ctx, frame, key=False):
    s=ctx['scene'];cars=ctx['cars'];c=ctx['camera'];controls=ctx['cabin']
    s.frame_set(frame)
    shot,a,b,name=shot_for(frame)
    u=(frame-a)/max(1,b-a)
    y=hero_y(frame)
    # Source U21/U22: slight rollback remains close through the flash at396;
    # the distant397 exposure reconnects to the existing departure path.
    if 380<=frame<=397:
        y=.20*min(1.,(frame-380)/13.) if frame<=396 else -29.4
    flight=0. if frame<397 else 6.+(frame-397)*.42
    _set_car(cars['hero'],y,airborne=flight,tilt=math.radians(-10) if frame>=397 else None)
    # There is no rollback invented during the source's held traffic beat.
    # The following queue approaches with the hero, then holds after the stop.
    # Fixed final queue positions intersected the hero during the opening drive.
    queue_offset=max(0.,y) if frame<=83 else 0.
    queue_offset+=early_queue_setback(frame)
    _set_car(cars['pickup'],5.2+queue_offset)
    _set_car(cars['skyline'],10.25+queue_offset)
    for index,root in enumerate(cars['traffic']):
        _set_car(root,15.3+5.05*index+queue_offset)
    for wheel in cars.get('hero_wheels',[]):
        base=list(wheel.get('base_rotation',[0.,0.,0.]))
        base[0]+=(14.-y)/.32
        wheel.rotation_euler=base
    steering=controls['steering'];gear=controls['gear']
    steering.rotation_euler.z=0.
    gear.rotation_euler=(0.,0.,0.)
    if 27<=frame<=56:
        beat=[(27,-.12,-.05),(33,.20,.08),(41,-.16,.12),(49,.16,-.10),(56,-.12,0)]
        for (fa,xa,ya),(fb,xb,yb) in zip(beat,beat[1:]):
            if fa<=frame<=fb:
                q=(frame-fa)/(fb-fa)
                gear.rotation_euler=(xa+(xb-xa)*q,ya+(yb-ya)*q,0)
                break
    elif frame>=371:
        gear.rotation_euler=(math.radians(-14),math.radians(-5),0)
    for pedal_name,pedal in controls['pedals'].items():
        pedal.rotation_euler.x=0.
        if 57<=frame<=83 and pedal_name=='brake':pedal.rotation_euler.x=-.25
        if 371<=frame<=397 and pedal_name=='accelerator':pedal.rotation_euler.x=-.32
        if 371<=frame<=389 and pedal_name=='clutch':pedal.rotation_euler.x=-.25*(1-(frame-371)/18.)
    c.data.dof.use_dof=False
    if name=='cabin_two_shot_moving':
        _camera_local(c,cars['hero'],(-.523,-.340,1.146),(.360900,.110369,1.019951),26.0,math.radians(-8.9))
    elif name=='gear_closeup':
        _camera_local(c,cars['hero'],(.181887,.172680,1.123814),(-.033905,-.085583,.550000),46.0,math.radians(-4.0))
    elif name=='backseat_to_dashboard':
        _camera_local(c,cars['hero'],(-.018294,.650000,1.025957),(.017748,-.349344,1.022462),28.898995,math.radians(-.734124))
    elif name in ['driver_front_stop','driver_front_held']:
        _camera_local(c,cars['hero'],(.369,-.466,1.142),(.436,.542,.985),25.6,math.radians(1.99))
    elif name=='exterior_rear_right_high_advance':
        _camera_world(c,(-3.10,4.50,1.70),(-.90,0.,0.),37)
    elif name=='exterior_left_side_slope_hold':
        _camera_world(c,(4.804334,-0.041814,0.550000),(-1.700000,-0.004321,0.667679),31.152856,math.radians(4.431979))
    elif name=='passenger_tilted_close':
        _camera_local(c,cars['hero'],(.03,-.39,1.13),(-.4,.37,.96),45,math.radians(-23))
    elif name=='exterior_low_curb_front':
        _camera_world(c,(-4.9,-4.7,road_z(-4.7)+.26),(-1.65,-.1,.72),29,math.radians(3))
    elif name=='driver_pov':
        _camera_local(c,cars['hero'],(0.401083,-0.036466,1.212855),(0.696202,-0.915429,0.838249),24.595805,math.radians(-11.811228))
    elif name=='front_three_quarter_queue':
        _camera_world(c,(.25,-5.7,2.27),(-1.35,1.9,.82),59)
    elif name=='pickup_window_high':
        _camera_local(c,cars['pickup'],(1.618858,-1.901599,1.602648),(0.420000,-0.345849,0.974200),41.164185,math.radians(-2.303165))
    elif name=='queue_high_overhead':
        _camera_world(c,(4.6,-10.14,15.503),(-1.544,10.279,-1.5),71.09,math.radians(-2.643))
    elif name=='magenta_coupe_anime_cabin':
        _camera_local(c,cars['skyline'],(.180000,-.600000,1.100000),(-.499515,.133641,1.094568),28.235493,math.radians(-6.155307))
    elif name=='rear_queue_pickup_speaker_deck':
        _camera_world(c,(-.060056,14.005515,1.076593),(-1.166213,6.8,-.651360),55.324132,math.radians(-2.851733))
    elif name=='driver_front_close_radialblur':
        _camera_local(c,cars['hero'],(.4,-.30,1.16),(.4,.29,1.09),40)
    elif name=='passenger_close_radialblur':
        _camera_local(c,cars['hero'],(.03,-.35,1.10),(-.4,.34,.99),45,math.radians(-23))
    elif name=='front_windshield_static':
        # E09 source F336: close offset windshield, hood below the crop.
        _camera_world(c,(-2.172366,-1.595227,1.450000),(-1.506520,0.,1.031668),60.030090,math.radians(-.671412))
    elif name=='driver_low_angle':
        # E09 source F361: eye ahead of wheel; right rim and clear head space.
        _camera_local(c,cars['hero'],(-.054102,-.412335,.774972),(.4,.206676,1.135027),27.194780,math.radians(3.294130))
    elif name=='wheel_footwell_and_gear':
        _camera_local(c,cars['hero'],(.030000,.157160,1.161500),(.390527,-.517787,.517708),45.0,math.radians(-3.605185))
    elif name in ['rear_quarter','launch_impact','smoke_airborne_departure']:
        shake=.012 if frame>=391 else 0
        # Low rear-quarter baseline: rear face and foreground pickup share
        # the street/crest view. One continuous camera; no vehicle tracking.
        position=(-.440146+math.sin(frame*1.9)*shake,4.621407,.236642+math.cos(frame*2.3)*shake)
        target=(-1.910475,-3.230849,.661164);lens=47.076637
        if frame>=398:
            # U23 fixed street features shrink and descend in the source.
            # Inferred focal/pitch fit; keep the eye, shake and object motion.
            keys=((397,30.,0.),(400,28.3,.6),(406,24.7,1.4),
                  (412,21.5,2.),(418,19.2,2.5))
            for (fa,la,pa),(fb,lb,pb) in zip(keys,keys[1:]):
                if fa<=frame<=fb:
                    q=(frame-fa)/(fb-fa)
                    lens=47.076637*(la+(lb-la)*q)/30.;up=pa+(pb-pa)*q
                    distance=math.hypot(target[0]-position[0],target[1]-position[1])
                    pitch=math.atan2(.661164-position[2],distance)+math.radians(up)
                    target=(-1.910475,-3.230849,position[2]+distance*math.tan(pitch))
                    break
        _camera_world(c,position,target,lens,math.sin(frame*1.4)*shake)
    elif name=='pickup_window_reaction':
        _camera_local(c,cars['pickup'],(1.094682,-0.421506,1.229766),(0.420000,-0.097327,1.296611),17.450377,math.radians(-9.696770))
    if name.endswith('radialblur'):
        c.data.dof.use_dof=True
        c.data.dof.focus_distance=.8
        c.data.dof.aperture_fstop=2.2
    for i,puff in enumerate(ctx['smoke']):
        visible=394<=frame<=454
        puff.hide_render=not visible
        elapsed=max(0.,(frame-394)/24.)
        # Source U23: low soot beside the pickup, not inside its hood/cab.
        growth=min(elapsed,.8)
        row,col=divmod(i,3)
        sy=2.65+.43*row+.12*(col-1)
        puff.location=(-.79+.075*(col-1)+.02*math.sin(i*5),sy,
                       road_z(sy)+.16+.025*row+growth*.018)
        r=.16+.10*growth+.018*col
        puff.scale=(r*.65,r*1.05,r*.82)
        if key:
            puff.keyframe_insert('hide_render',frame=frame)
            puff.keyframe_insert('location',frame=frame)
            puff.keyframe_insert('scale',frame=frame)
    if key:
        for obj in [cars['hero'],cars['pickup'],cars['skyline'],*cars['traffic'],*cars.get('hero_wheels',[]),steering,gear,*controls['pedals'].values(),c]:
            _key_transform(obj,frame)
        for prop in ['lens','dof.use_dof','dof.focus_distance','dof.aperture_fstop']:
            c.data.keyframe_insert(prop,frame=frame)
    bpy.context.view_layer.update()
    s['active_shot']=name
    return {'frame':frame,'shot':name,'shot_index':shot,'camera':list(c.location),
            'camera_rotation':list(c.rotation_euler),'lens':c.data.lens,
            'hero_location':list(cars['hero'].location),'hero_rotation':list(cars['hero'].rotation_euler),
            'gear_rotation':list(gear.rotation_euler),'steering_rotation':list(steering.rotation_euler),
            'grips':{name:list(obj.matrix_world.translation) for name,obj in
                     [('gear',controls['gear_grip']),*controls['steering_grips'].items()]}}


def bake_timeline(ctx):
    for f in range(1,455):evaluate(ctx,f,key=True)
    for action in bpy.data.actions:
        for fc in action.fcurves:
            for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    ctx['scene'].frame_set(1)
    return ctx
