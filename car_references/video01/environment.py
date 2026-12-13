"""Frame-independent environment reconstruction of Selling Your First Car.

Every frame is reference-zero-based.  Character drawings are deliberately
absent during this environment stage; hidden interaction empties survive in
saved scenes.  Cameras and geometric staging are candidates until GitHub
image/motion QA, not claims of recovered author camera values.
"""
from pathlib import Path
import json
import math
import random

import bpy
from mathutils import Quaternion, Vector

from . import common
from .vehicle import build_vehicle, set_detached_wheel_motion
from .currency import build_banknote_material, NOTE_ASPECT_RATIO
from .crash_debris import build_crash_debris

FPS = 24
FRAME_COUNT = 623
TITLE = 'SELLING YOUR FIRST CAR:'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PHONE_ROAD_BLEND_WEIGHTS = {143:.10,144:.25,145:.44,146:.63,147:.80,148:.93}
WHITE_CABIN_OPACITY = {393:.55,394:.20,395:.035}
TITLE_OCCLUDER_PASS_INDEX = 1901
BLACK_FRAMES = {186,187,201,218,233,247,248,262,263,277,278,291,292,333,334}
SHOT_ROWS = [
    (1,0,14,'lookout','clean'), (2,15,35,'lookout','clean'),
    (3,36,69,'lookout','clean'), (4,70,94,'lookout','clean'),
    (5,95,107,'lookout','clean'), (6,108,124,'lookout',None),
    (7,125,143,'lookout','clean'), (8,144,185,'sunset_road','clean'),
    (9,188,200,'mall_lot','dirty'), (10,202,217,'mall_lot','dirty'),
    (11,219,232,'garage','dirty'), (12,234,246,'garage','bare_metal'),
    (13,249,261,'night_bridge','clean'), (14,264,276,'neon_street','clean'),
    (15,279,290,'campus','clean'), (16,293,332,'beach','clean'),
    (17,335,357,'lookout','clean'), (18,358,392,'lookout','clean'),
    (19,393,422,'city_sale','clean'), (20,423,455,'city_sale','clean'),
    (21,456,474,'city_sale','clean'), (22,475,499,'city_sale','clean'),
    (23,500,533,'city_sale','clean'), (24,534,622,'city_sale',None),
]


def _clamp(value, lo=0., hi=1.):
    return min(hi, max(lo, value))


def _ease(value):
    value = _clamp(value)
    return value * value * (3 - 2 * value)


def _lerp(a, b, value):
    return a + (b-a) * value


def _add(a, b):
    return tuple(x+y for x,y in zip(a,b))


def _point_with_car(point, position, yaw):
    x,y,z = point
    return (position[0]+x*math.cos(yaw)-y*math.sin(yaw),
            position[1]+x*math.sin(yaw)+y*math.cos(yaw),position[2]+z)


def _camera(location, target, lens, roll=0., focus=None, shift_y=0.):
    obj = common.camera(location,target,lens=lens,roll=0.,focus=focus)
    # Right multiplication rotates the camera's local optical Z axis.  An
    # Euler-axis helper is ambiguous at the strongly pitched campus view;
    # the projection fit uses this exact local-axis quaternion convention.
    if roll:
        obj.rotation_euler=(obj.rotation_euler.to_quaternion() @
                            Quaternion((0.,0.,1.),roll)).to_euler()
    # An explicit portrait gate makes the millimetre estimates meaningful.
    # Common overlay helpers derive their positions from this exact gate.
    obj.data.sensor_fit = 'VERTICAL'
    obj.data.sensor_height = 36.
    obj.data.shift_x = 0.
    obj.data.shift_y = shift_y
    obj['optical_axis_roll_radians']=roll
    obj['calibration_status'] = 'INITIAL_HYPOTHESIS_PENDING_REFERENCE_QA'
    return obj


def _departure_pose(progress):
    """One analytic path shared by the car, wheel traces and smoke births."""
    travel=.72+35*progress*progress
    return (-7.5*_ease(progress),-travel,0),-1.22*math.sin(progress*math.pi),travel


def _departure_rear_emitter(progress):
    position,yaw,_=_departure_pose(progress)
    return _point_with_car((0,1.35,.07),position,yaw)


def _shot(frame):
    for row in SHOT_ROWS:
        if row[1] <= frame <= row[2]:
            return row
    if frame in BLACK_FRAMES:
        previous = [r for r in SHOT_ROWS if r[2] < frame]
        return previous[-1] if previous else SHOT_ROWS[0]
    raise ValueError(f'Unassigned reference frame {frame}')


def _fade_for(frame, row):
    number,start,end,_,_ = row
    fade = 1.
    if number in {9,10,11,12,13,14,15,16,17}:
        fade = min(fade,_clamp((frame-start+1)/3.0))
    if number in {8,9,10,11,12,13,14,15,16}:
        fade = min(fade,_clamp((end-frame+1)/2.5))
    return fade


def _interaction(name, location, shot, start, end, parent=None, role=None):
    ob = common.locator('V01_INTERACTION_'+name,location,parent=parent)
    ob['interaction_id'] = name
    ob['shot_id'] = shot
    ob['reference_start'] = int(start)
    ob['reference_end_inclusive'] = int(end)
    ob['coordinate_system'] = 'vehicle_local' if parent else 'world'
    ob['role'] = role or name
    ob['calibration_status'] = 'PROPOSED_PENDING_RENDERED_CONTACT_QA'
    return ob


def _export_interactions(vehicle, extras, shot_id, start, end):
    bpy.context.view_layer.update()
    items = []
    anchors = dict(vehicle.get('anchors',{})) if vehicle else {}
    anchors.update(extras)
    for name,obj in sorted(anchors.items()):
        if not hasattr(obj,'matrix_world'):
            continue
        items.append({
            'interaction_id':name,'shot_id':shot_id,
            'frame_start':start,'frame_end_inclusive':end,
            'object_id':obj.name,'parent_object_id':obj.parent.name if obj.parent else None,
            'coordinate_system':'vehicle_local' if obj.parent else 'world',
            'matrix_world':[list(row) for row in obj.matrix_world],
            'matrix_local':[list(row) for row in obj.matrix_local],
            'world_position':list(obj.matrix_world.translation),
            'status':'PROPOSED_PENDING_RENDERED_CONTACT_QA',
        })
    return items


def _title_independent_fade(cam, fade):
    """Retain title through dark dips; final sharp overlay is separately flagged.

    The common compositor's exposure applies to the whole beauty layer.  An
    inverse emission correction preserves the yellow plate during its fades.
    Text is black and remains black.  The exact SDR yellow still requires QA.
    """
    title = common.add_title(cam,TITLE)
    material = bpy.data.materials.get('Reference title yellow')
    if material and material.use_nodes and fade < 1:
        node=material.node_tree.nodes.get('Principled BSDF')
        if node:
            node.inputs['Emission Strength'].default_value=1./max(.001,fade)
    return title


def _phone(cam, progress, sold=False, rise=1.):
    info=common.add_phone(cam,progress=progress,sold=sold)
    if rise < 1:
        _,height=common._view_dimensions(cam,.55)
        for ob in bpy.data.objects:
            if ob.parent == cam and ob.name.startswith('Phone'):
                ob.location.y -= (1-_ease(rise))*height
    return info


def _camera_plane(cam,name,distance,color,emission=1,opacity=1):
    """One camera-only emissive quad, not a two-sided translucent box.

    A single face is necessary: two box surfaces would apply opacity twice.
    The transition field must neither light the car nor appear in its glass.
    """
    material=bpy.data.materials.new(name+' material');material.use_nodes=True
    nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial')
    transparent=nodes.new('ShaderNodeBsdfTransparent')
    surface=nodes.new('ShaderNodeEmission')
    surface.inputs['Color'].default_value=(*color[:3],1)
    surface.inputs['Strength'].default_value=emission
    mix=nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=_clamp(opacity)
    links.new(transparent.outputs[0],mix.inputs[1])
    links.new(surface.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],output.inputs['Surface'])
    width,height=common._view_dimensions(cam,distance)
    half_w,half_h=width*.525,height*.525
    mesh=bpy.data.meshes.new(name+' quad')
    mesh.from_pydata([(-half_w,-half_h,0),(half_w,-half_h,0),
                      (half_w,half_h,0),(-half_w,half_h,0)],[],[(0,1,2,3)])
    mesh.update();mesh.materials.append(material)
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
    ob.parent=cam;ob.location=(0,0,-distance)
    ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_glossy=False
    ob.visible_transmission=False;ob.visible_volume_scatter=False
    ob['transition_opacity']=_clamp(opacity)
    ob['reference_composite_role']='behind_currency_camera_only_field'
    return ob


def _banknote_material():
    return build_banknote_material()


def _money_burst(cam, frame):
    if not 383 <= frame <= 402:
        return []
    age=(frame-383)/19.
    material=_banknote_material()
    result=[]
    for i in range(38):
        # Per-note random streams keep each trajectory continuous when other
        # notes become visible.  A shared stream with conditional skips made
        # existing notes jump to different random positions at later frames.
        rng=random.Random(382553+i*104729)
        delay=rng.uniform(0,.24) if i>=5 else 0.
        p=_clamp((age-delay)/max(.01,1-delay))
        if age < delay:
            continue
        angle=rng.uniform(0,math.tau)
        radial=(.04+.7*p)*rng.uniform(.35,1.1)
        distance=_lerp(.49,.13,p)
        width,height=common._view_dimensions(cam,distance)
        u=.5+math.cos(angle)*radial*.67
        v=.48+math.sin(angle)*radial*1.05+.18*p*p
        scale=(.035+.17*p)*rng.uniform(.7,1.35)
        note_w=scale*width;note_h=note_w/NOTE_ASPECT_RATIO
        vertices=[];faces=[]
        for j in range(5):
            x=(j/4-.5)*note_w
            bend=math.sin(j/4*math.pi)*note_w*.13*math.sin(i+age*4)
            vertices.extend([(x,-note_h/2,bend),(x,note_h/2,bend)])
        for j in range(4):
            a=j*2;faces.append((a,a+2,a+3,a+1))
        mesh=bpy.data.meshes.new('Money bill curled mesh');mesh.from_pydata(vertices,[],faces);mesh.update()
        uv=mesh.uv_layers.new(name='Note UV')
        for polygon in mesh.polygons:
            for loop_index in polygon.loop_indices:
                vertex=mesh.vertices[mesh.loops[loop_index].vertex_index].co
                uv.data[loop_index].uv=(vertex.x/note_w+.5,vertex.y/note_h+.5)
        mesh.materials.append(material)
        ob=bpy.data.objects.new('Money burst bill',mesh);bpy.context.scene.collection.objects.link(ob)
        ob.parent=cam;ob.location=((u-.5)*width,(.5-v)*height,-distance)
        ob.rotation_euler=(rng.uniform(-.5,.5)*p,rng.uniform(-.5,.5)*p,rng.uniform(-math.pi,math.pi)+p*(i%5-2))
        ob.visible_shadow=False
        ob['deterministic_seed']=382553
        ob['note_id']=i
        ob['reference_composite_role']='foreground_above_title'
        ob.pass_index=TITLE_OCCLUDER_PASS_INDEX
        result.append(ob)
    return result


def _fallback_vehicle_anchor(vehicle,name,local,shot_id,start,end,extras):
    if vehicle and name not in vehicle.get('anchors',{}):
        extras[name]=_interaction(name,local,shot_id,start,end,vehicle['root'])


def build_scene(frame, width=1080, height=1920, samples=64, shot_override=None):
    frame=int(frame)
    if not 0 <= frame < FRAME_COUNT:
        raise ValueError(f'Video 1 requires reference frame 0..622, got {frame}')
    if shot_override is not None:
        if type(shot_override) is not int or shot_override not in {7,8}:
            raise ValueError('Only shot_override=7 or 8 is supported for the phone/road transition')
        if frame not in PHONE_ROAD_BLEND_WEIGHTS:
            raise ValueError('Shot override is only defined at absolute reference frames143..148')
        row=next(row for row in SHOT_ROWS if row[0]==shot_override)
    else:
        row=_shot(frame)
    shot,start,end,environment,state=row
    shot_id=f'V01_S{shot:02d}'
    raw_progress=(frame-start)/max(1,end-start)
    # Alternate transition components continue their native motion at the
    # requested absolute frame.  In particular, outgoing S07 is not F143 held
    # still, and incoming S08 can be evaluated one frame before its cut.
    u=raw_progress if shot_override is not None else _clamp(raw_progress)
    scene=common.clear_scene(width,height,samples)
    scene.frame_set(frame)
    scene['reference_sha256']=REFERENCE_SHA256
    scene['reference_frame']=frame
    scene['reference_frame_basis']='zero_based'
    scene['shot_id']=shot_id
    scene['reference_timestamp_seconds']=frame/FPS
    scene['characters_included']=False
    scene['environment_status']='CANDIDATE_PENDING_QA'
    receipt={'video_id':'VIDEO_01','frame':frame,'timestamp_seconds':frame/FPS,
             'shot_id':shot_id,'shot_frame_range':[start,end],'environment':environment,
             'car_state':state,'reference_sha256':REFERENCE_SHA256,
             'status':'ENVIRONMENT_CANDIDATE','quality_pass':False,
             'characters_included':False,'frame_independent':True,
             'pending_quality_items':['camera_and_asset_reference_comparison',
                                      'interaction_contact_qa','complete_environment_motion_qa']}
    if shot_override is not None:
        receipt['transition_component']={
            'shot_override':shot_override,'absolute_reference_frame':frame,
            'evaluation_progress':raw_progress,'native_shot_range':[start,end],
            'transition_evaluation_range':[143,148],
            'motion_basis':'CONTINUOUS_ABSOLUTE_FRAME_EVALUATION_NOT_HELD_STILL',
        }
        scene['transition_component_shot_override']=shot_override
    elif frame in PHONE_ROAD_BLEND_WEIGHTS:
        receipt['transition_recipe']={
            'type':'crossfade','range':[143,148],
            'from_shot':'V01_S07','to_shot':'V01_S08',
            'from_shot_override':7,'to_shot_override':8,
            'alpha':PHONE_ROAD_BLEND_WEIGHTS[frame],
            'weights_by_frame':{str(k):v for k,v in PHONE_ROAD_BLEND_WEIGHTS.items()},
            'weight_status':'CANDIDATE_PENDING_REFERENCE_QA',
            'weight_basis':'EXPLICIT_INITIAL_FIT_NOT_MEASURED_SIMILARITY',
            'requires_final_composite':True,
        }
        receipt['pending_quality_items'].append('S07_S08_crossfade_same_frame_composite_qa')
    if frame in BLACK_FRAMES:
        common.setup_lighting('night')
        for node in scene.world.node_tree.nodes:
            if node.type=='BACKGROUND':
                node.inputs['Color'].default_value=(0,0,0,1)
                node.inputs['Strength'].default_value=0
        cam=_camera((0,-2,1),(0,0,1),40)
        common.set_fade(1)
        common.add_title(cam,TITLE)
        receipt.update({'intentional_black_transition':True,'interactions':[],
                        'environment':'black_transition_title_retained','car_state':None})
        return receipt

    location_data=common.build_location(environment) or {}
    mode={'garage':'garage','night_bridge':'night_bridge','neon_street':'neon',
          'mall_lot':'overcast','sunset_road':'sunset','beach':'beach',
          'campus':'day','city_sale':'day'}.get(environment,'golden')
    common.setup_lighting(mode,progress=u if environment=='beach' else 0)
    position=(0.,0.,0.);yaw=0.;spin=0.;steer=0.
    camera_location=(0,-7,1.0);target=(0,0,1.3);lens=40.;roll=0.;focus=None;shift_y=0.
    extras={}
    smoke=[]
    if shot==1:
        camera_location=(3.7,-.12+u*.18,1.30);target=(0,-.18+u*.18,1.20);lens=44
    elif shot==2:
        position=(.30*(1-_ease(u)),.82*(1-_ease(u)),0)
        yaw=_lerp(-.17,-.07,_ease(u));spin=.82*_ease(u)/.3208;steer=-.10*(1-u)
        camera_location=(2.6,6.5,1.90);target=(0,.05,1.08);lens=35
    elif shot==3:
        camera_location=(-3.15,-3.62,.77);target=(.05,-1.10,1.15);lens=35
    elif shot==4:
        # R03 correction: front wheel centre/bottom and side vent are fitted
        # together, preserving the observed oblique wheel ellipse.
        camera_location=(-2.371,.177,1.209);target=(-.459,-1.492,1.039);lens=37
    elif shot in {5,7,17,18}:
        # R01 F101: the negative-X camera mirrored the observed front/side
        # ordering and put the car ~250 reference pixels too low.  Projecting
        # the source GLB vertices through the actual portrait gate gives
        # (263,822)..(948,1178) at 1080x1920 for this correction; reference
        # silhouette is approximately (240,838)..(956,1170).  The phone shots
        # photograph this same view and therefore share the corrected camera.
        camera_location=(3.25,-8.75,.72);target=(-.55,0,.77);lens=41
        if shot in {7,18}:
            camera_location=_add(camera_location,(.025*math.sin(u*math.pi*2),0,.015*math.sin(u*math.pi)))
            roll=.006*math.sin(u*math.pi*2)
            lens=52
        elif shot==17 and frame>=355:
            lens=_lerp(41,52,_clamp((frame-354)/4))
    elif shot==6:
        camera_location=(-1.60,-1.90,1.48);target=(-.10,-3.20,1.37);lens=57;focus=1.99
    elif shot==8:
        travel=19*u
        position=(.25*math.sin(u*math.pi*2),8-travel,0)
        yaw=.045*math.sin(u*math.pi*2+.4);spin=travel/.3208
        steer=.035*math.sin(u*math.pi*2+.7)
        camera_location=_add(position,(2.56,-7.97,1.14));target=_add(position,(-.256,-.261,.878))
        lens=38;roll=-.060+.008*math.sin(u*math.pi*2+.5)
    elif shot==9:
        camera_location=(3.992,-6.973,1.463);target=(.205,-1.122,.508);lens=38
    elif shot==10:
        camera_location=(-1.65,-3.3,1.4);target=(-.12,-1.26,.98);lens=34
    elif shot==11:
        camera_location=(-5.1,-6.1,1.52);target=(.2,-.15,.92);lens=35
    elif shot==12:
        # R01 F242 wheel centre was (915,1624), diameter ~650x675 px.  Using
        # the known detached-wheel centre/radius, this pose projects it to
        # (580,990), diameter ~524x536, matching the observed ~530 px wheel.
        # No mesh scaling or local Blender rendering is used to obtain fit.
        camera_location=(-3.249,-1.05,.60);target=(-.70,-1.640,.310);lens=35
    elif shot==13:
        progress=_ease(u)
        position=(.85*progress,2.0-2.2*_ease(u/.70),0)
        yaw=1.55*progress;spin=15*u;steer=.28*math.sin(u*math.pi)
        camera_location=(10.2,1.0,.22);target=(.2,0,.83);lens=35
        smoke.append((_point_with_car((0,1.5,.1),position,yaw),u,max(.05,u)*1.0))
    elif shot==14:
        position=(0,-.18*u,0);spin=.18*u/.3208
        camera_location=(0,-6.30-.18*u,1.30);target=(-.08,-.18*u,1.05);lens=43
    elif shot==15:
        # F285 vertical corner (27,939)->(189,484) constrains a strong
        # upward wide-angle view.  A car-only 34mm fit could not reproduce
        # that convergence.  These values also fit lamps/roof, with the
        # partly character-occluded wheel given lower confidence.
        camera_location=(1.6206,-5.1583,1.238)
        target=(-.1804,-.3868,3.0857);lens=18;roll=.1994;shift_y=-.1909
    elif shot==16:
        position=(-.90,0,0)
        camera_location=(.2,5.5,1.0);target=(-.05,0,.80);lens=43
    elif shot==19:
        # R02 was in front of the windshield.  At passenger x=-.5, the
        # source glass is around y=-.53,z=1.14.  This moves the camera into
        # the cabin instead of looking through reflective exterior glass.
        camera_location=(-.48,-.50,1.09);target=(.36,-.23,1.00);lens=24
    elif shot==20:
        camera_location=(2.544,-1.7477,1.651);target=(.7145,.1494,.9784);lens=41
    elif shot==21:
        # Lower inside-cabin close-up: owner seen through the far window,
        # roof/header above, steering rim at the right edge (F466 evidence).
        camera_location=(-.35,-.20,.85);target=(2.1,-.20,1.48);lens=28
    elif shot==22:
        moving=_ease((frame-490)/9)
        travel=.72*moving
        position=(0,-travel,0);spin=travel/.3208
        camera_location=(3.35,-.04-.34*moving,1.25);target=(.10,-.12-.34*moving,1.02);lens=44
    elif shot==23:
        # Observed departure is a broad slide out into the road, not a
        # straight forward move.  Directly authored yaw intentionally leads
        # the path during the tire-smoke moment; no physical sim is assumed.
        position,yaw,travel=_departure_pose(u)
        spin=travel/.3208;steer=-.22*math.sin(u*math.pi)
        camera_location=(2.65,3.45,2.30);target=(-4.2,-14,1.10);lens=32
        smoke.append((_departure_rear_emitter(u),u,.72,_departure_rear_emitter))
        smoke.append(((.5,-1.2,.07),u,.30*(1-.40*u)))
    elif shot==24:
        reaction=tuple(location_data.get('seller_reaction_stand',(2.1,-.3,.14)))
        camera_location=_add(reaction,(0,-3.70+.55*u,1.45));target=_add(reaction,(0,0,1.35));lens=43
        # Departure haze builds before the actual crash flash around F570.
        # Afterward dust and licensed detached mesh parts remain in the shot.
        if frame<=558:
            strength=_lerp(.20,1.12,_clamp((frame-534)/24))
        else:
            strength=_lerp(1.12,.14,_clamp((frame-558)/42))
        if strength:
            smoke.append(((reaction[0]-1.4,reaction[1]-.9,.1),u,strength))
        if frame>=568:
            smoke.append((_add(tuple(location_data.get('crash_origin',(2.1,3.2,.14))),
                               (0,.5,.08)),_clamp((frame-568)/54),.55))
        scene.view_settings.exposure=3.2*math.exp(-((frame-570)/2.15)**2)

    vehicle=build_vehicle(position,yaw,state,spin,steer) if state else None
    if vehicle:
        vehicle['root']['shot_id']=shot_id
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    if shot==12 and vehicle:
        # Reference removed wheel lies on the camera-near passenger side (-X).
        # Front points screen-right, so it rolls screen-left toward the arch.
        local_y=_lerp(-1.94,-1.47,_ease(u))
        local_x=_lerp(-1.28,-1.06,_ease(u))
        set_detached_wheel_motion(vehicle,location=(local_x,local_y,.320332),
                                 wheel_spin=-(local_y+1.94)/.320332)
        extras['wheel_grip_L']=_interaction('wheel_grip_L',(local_x,local_y-.13,.60),shot_id,start,end,vehicle['root'])
        extras['wheel_grip_R']=_interaction('wheel_grip_R',(local_x,local_y+.13,.60),shot_id,start,end,vehicle['root'])
        extras['wheel_work_bend']=_interaction('wheel_work_bend',(-1.55,-2.1,0),shot_id,start,end)
    cam=_camera(camera_location,target,lens,roll,focus,shift_y)
    if shot in {19,21}:
        cam.data.clip_start=.006
        scene['interior_camera_requires_pillar_and_roof_occlusion_qa']=True
    for emission in smoke:
        origin,age,strength=emission[:3]
        if len(emission)==4:
            common.add_smoke(origin,age,strength,origin_at_phase=emission[3])
        else:
            common.add_smoke(origin,age,strength)
    if shot==23:
        rubber=common.mat('Reference departure skid rubber',(.018,.019,.018),.95)
        for x in [-.74,.74]:
            points=[]
            for i in range(18):
                t=u*i/17
                path,path_yaw,_=_departure_pose(t)
                points.append(_point_with_car((x,1.25,.008),path,path_yaw))
            if u>0:
                common.path_curve('Departure tire trace',points,.027,rubber)
    if shot==24:
        debris=build_crash_debris(frame,origin=tuple(location_data.get('crash_origin',(2.1,3.2,.14))))
        receipt['crash_debris']=debris['diagnostics']
        extras.update({'crash_'+name:obj for name,obj in debris.get('anchors',{}).items()})
        receipt['pending_quality_items'].append('crash_flash_piece_trajectory_and_settling_qa')

    # Structural placement only: none of these empties render.
    for name,position_extra in [
        ('front_bumper_owner_path',(-.1,-3.15,0)),
        ('photo_crouch',(-.10,-3.20,0) if shot==6 else (-2.25,-3.9,0)),
        ('repair_kneel',(-1.45,-1.35,0)),
        ('repair_front_contact',(-.81,-1.47,.43)),
        ('graduation_stand',tuple(location_data.get('graduation_stand',(2.4,-2,0)))),
        ('beach_sit',tuple(location_data.get('beach_sit',(1.6,2,0)))),
        ('rear_panel_touch',(.15,1.65,.75)),
        ('seller_stand',tuple(location_data.get('seller_stand',(2.1,-.3,0)))),
        ('seller_cash',tuple(location_data.get('seller_cash',(1.72,-.05,1.24)))),
        ('seller_reaction_stand',tuple(location_data.get('seller_reaction_stand',(2.1,-.3,.14)))),
    ]:
        applies={
            'front_bumper_owner_path':{3,4},'photo_crouch':{5,6,7,17,18},
            'repair_kneel':{11},'repair_front_contact':{11},'graduation_stand':{15},
            'beach_sit':{16},'rear_panel_touch':{16},'seller_stand':{19,20,21,22,23},
            'seller_cash':{19,20,21},'seller_reaction_stand':{24},
        }[name]
        if shot in applies:
            extras[name]=_interaction(name,position_extra,shot_id,start,end)
    for name,local in [('driver_seat',(.37,.05,.50)),('passenger_seat',(-.37,.05,.50)),
                       ('steering_wheel',(.36,-.62,.88)),('driver_window',(.80,-.10,1.01)),
                       ('buyer_elbow_sill',(.83,-.10,.84))]:
        _fallback_vehicle_anchor(vehicle,name,local,shot_id,start,end,extras)

    phone_info=None
    if shot==7:
        phone_info=_phone(cam,u)
    elif shot==17 and frame>=355:
        phone_info=_phone(cam,u,rise=(frame-354)/4)
    elif shot==18:
        phone_info=_phone(cam,u,sold=frame>=383)
    if phone_info:
        extras['phone_camera']=phone_info['camera']
        extras['phone_hold']=_interaction('phone_hold',(0,-.10,-.55),shot_id,start,end,parent=cam)
        extras['phone_shutter']=_interaction('phone_shutter',(0,-.14,-.54),shot_id,start,end,parent=cam)
        receipt['phone_screen_render']='REQUIRES_SAME_FRAME_BLENDER_AUXILIARY_PASS'

    if 383 <= frame <=402:
        bills=_money_burst(cam,frame)
        receipt['pending_quality_items'].append('licensed_banknote_burst_reference_motion_qa')
        if bills:
            # Finishing must subtract a native note mask from title alpha.
            # This declares the layer order; it does not claim the driver has
            # consumed that mask until its finishing receipt proves it.
            scene['title_occlusion_pass_index']=TITLE_OCCLUDER_PASS_INDEX
            scene['title_occluder_objects']=json.dumps([ob.name for ob in bills])
            receipt['title_foreground_occlusion']={
                'object_index':TITLE_OCCLUDER_PASS_INDEX,
                'object_names':[ob.name for ob in bills],
                'required_order':'beauty_then_title_with_alpha_times_one_minus_note_mask',
                'status':'REQUIRES_NATIVE_INDEX_MASK_CONSUMPTION',
            }
            receipt['pending_quality_items'].append('currency_occludes_title_mask_qa')
        if 388 <= frame <=392:
            _camera_plane(cam,'Money transition white field',.51,(1,1,1),1)
        elif frame in WHITE_CABIN_OPACITY:
            opacity=WHITE_CABIN_OPACITY[frame]
            _camera_plane(cam,'Money transition white field',.51,(1,1,1),1,opacity)
            receipt['white_to_cabin_native_field']={
                'range':[393,395],'opacity':opacity,
                'opacity_by_frame':{str(k):v for k,v in WHITE_CABIN_OPACITY.items()},
                'weight_status':'CANDIDATE_PENDING_REFERENCE_QA',
                'distance_from_camera_m':.51,
                'camera_rays_only':True,'currency_in_front':True,
                'clear_from_reference_frame':396,
                'requires_final_composite':False,
            }
            receipt['pending_quality_items'].append('white_field_display_transform_and_fade_qa')
        if scene.get('auxiliary_exclude_prefixes'):
            prefixes=json.loads(scene['auxiliary_exclude_prefixes'])
            scene['auxiliary_exclude_prefixes']=json.dumps(prefixes+['Money'])
    fade=_fade_for(frame,row)
    common.set_fade(fade)
    if not 388<=frame<=392:
        _title_independent_fade(cam,fade)
    receipt['title_sharp_overlay_required']=bool(scene.get('title_requires_sharp_overlay',False))
    receipt['interactions']=_export_interactions(vehicle,extras,shot_id,start,end)
    receipt['vehicle_transform']={'location':list(position),'yaw_radians':yaw,
        'wheel_spin_radians':spin,'steer_radians':steer,'axes':'front=-Y,left=+X,up=+Z'} if vehicle else None
    receipt['camera']={'location':list(cam.location),'rotation_euler':list(cam.rotation_euler),
        'lens_mm':cam.data.lens,'sensor_fit':cam.data.sensor_fit,
        'sensor_height_mm':cam.data.sensor_height,
        'shift_x':cam.data.shift_x,'shift_y':cam.data.shift_y,
        'local_optical_axis_roll_radians':roll,'calibration':'CANDIDATE'}
    receipt['fade_factor']=fade
    scene['interaction_manifest']=json.dumps(receipt['interactions'])
    return receipt
