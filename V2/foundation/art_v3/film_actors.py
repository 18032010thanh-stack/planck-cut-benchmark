"""Shot API for the single active V2's native authored curve characters.

Call after the environment camera for the requested frame has been evaluated.
`install_actor_for_frame` authors/evaluates native data; it is a build-time API,
never a frame-change handler. `bake_film_actors` persists all frame transforms.
The root scene owns camera, geometry, lighting, occlusion, final post and sound.
"""
import json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
from drawing import hero_cross24
from poses import (medium_hero,jackpot_kneel,rear_hero,rear_high_view,friend_dialogue,
                   hero_lean_remote,hero_wide_remote,worker_pose,standing_pair,remap_drawing)
from motion import highfive_582_599,constant_visibility,ground_depth,curve_family
from expressions import front_185_199
from expressions_dialogue import apply_observed_dialogue
from views import apply_turn_motion

_SYSTEMS={}

STATES=[
 ('S01_REAR',1,11),('S02_CROSS',12,35),('S03_REAR',36,53),('S04_DISMISS',54,68),
 ('S05_REAR',69,85),('S06_CROSS',86,88),('S06_SHRUG',89,117),
 ('S08_PERFECT',155,184),('S09_FRONT',185,199),('S11_KNEEL',249,262),
 ('S12_SWEEP_FRONT_A',263,267),('S12_SWEEP_BACK',268,272),('S12_SWEEP_FRONT_B',273,280),
 ('S12_SWEEP_LOW',281,283),('S12_JUMP_READY',284,285),
 ('S12_JUMP',286,289),('S12_LAND',290,294),('S12_PUSH_BACK_A',295,301),
 ('S12_PUSH_CAR',302,308),('S12_PUSH_FRONT',309,314),('S12_PUSH_BACK_B',315,320),('S12_WALL',321,334),
 ('S13_BEAM',335,337),('S13_BEAM_CROUCH',338,338),('S13_REAR_ROOF',341,342),
 ('S13_HANG',343,345),('S13_REPAIR_KNEEL',346,348),('S13_REPAIR',349,351),('S13_RUN',352,366),('S14_DIALOGUE',367,413),
 ('S15_REVERSE',414,432),('S16_REMOTE',433,445),('S17_WIDE',446,475),
 ('S19_PAIR',506,531),('S23_HIGHFIVE',582,599)]
NO_ACTOR_RANGES=[(118,154),(200,248),(339,340),(476,505),(532,581)]

# Source-red torso bounds were measured only for trajectory analysis, then
# full-body placement was inferred from the designed body proportions. This
# is not a claim that these inferred full-body boxes are source segmentation.
WORK_BOXES={
 'S12_SWEEP_FRONT_A':[(263,(280,448,116,270)),(267,(344,446,89,199))],
 'S12_SWEEP_BACK':[(268,(358,446,84,181)),(269,(359,446,78,175)),(272,(302,450,49,118))],
 'S12_SWEEP_FRONT_B':[(273,(287,452,39,94)),(275,(276,452,36,90)),(278,(276,452,36,90)),(279,(430,444,104,234)),(280,(430,444,104,234))],
 'S12_SWEEP_LOW':[(281,(430,444,104,234)),(283,(430,444,104,234))],
 'S12_JUMP_READY':[(284,(70,445,72,165)),(285,(70,445,72,165))],
 'S12_JUMP':[(286,(210,381,75,116)),(287,(210,381,75,116)),(288,(210,360,75,116)),(289,(210,360,75,116))],
 'S12_LAND':[(290,(244,477,70,137)),(291,(244,477,70,137)),(292,(244,481,70,137)),(294,(244,481,70,137))],
 'S12_PUSH_BACK_A':[(295,(318,489,61,126)),(299,(432,507,57,130)),(301,(414,502,58,126))],
 'S12_PUSH_CAR':[(302,(250,457,108,183)),(305,(-27,434,179,234)),(308,(-105,435,181,234))],
 'S12_PUSH_FRONT':[(309,(324,495,47,83)),(311,(326,495,44,83)),(314,(325,490,42,83))],
 'S12_PUSH_BACK_B':[(315,(322,489,41,83)),(317,(316,488,40,83)),(320,(233,471,29,67))],
 'S12_WALL':[(321,(205,463,29,68)),(323,(174,462,24,68)),(329,(18,459,47,105)),(334,(92,443,38,89))],
 'S13_BEAM':[(335,(168,255,60,112)),(337,(168,255,60,112))],
 'S13_BEAM_CROUCH':[(338,(202,211,45,74))],
 'S13_REAR_ROOF':[(341,(204,342,35,38)),(342,(204,342,35,38))],
 'S13_HANG':[(343,(202,373,37,67)),(345,(202,373,37,67))],
 'S13_REPAIR_KNEEL':[(346,(220,487,28,55)),(348,(220,487,28,55))],
 'S13_REPAIR':[(349,(269,467,27,51)),(351,(269,467,27,51))],
 'S13_RUN':[(352,(184,452,27,67)),(358,(175,467,25,61)),(361,(205,461,31,76)),(364,(272,440,52,125)),(366,(365,400,85,190))]}

def actor_state(frame):
    f=int(frame)
    for key,start,end in STATES:
        if start<=f<=end:return key,start,end
    if not 1<=f<=599:raise ValueError('Film frame must be1–599')
    return 'NO_ACTORS',f,f

def _lerp_rows(rows,f):
    if f<=rows[0][0]:return tuple(rows[0][1])
    if f>=rows[-1][0]:return tuple(rows[-1][1])
    for (fa,a),(fb,b) in zip(rows,rows[1:]):
        if fa<=f<=fb:
            t=(f-fa)/(fb-fa);return tuple(x+(y-x)*t for x,y in zip(a,b))

def _reparent(d,predicate,name,pivot):
    group=d.group(name,pivot)
    bpy.context.view_layer.update()
    for ob in d.layers:
        if predicate(ob):
            world=ob.matrix_world.copy();ob.parent=group;ob.matrix_world=world
    return group

def _part_action(ob,rows,kind='rotation_euler'):
    rest=ob.location.copy()
    for f,v in rows:
        if kind=='rotation_euler':ob.rotation_euler.z=math.radians(v)
        else:ob.location=rest+Vector(v)
        ob.keyframe_insert(data_path=kind,frame=f)
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def _static_visibility(d,start,end):
    constant_visibility(d.layers,[(0,False),(start-1,False),(start,True),(end,True),(end+1,False),(600,False)])
    d.root['native_visibility_interval']=[start,end]

def _cross_expression(d,start=12,end=35):
    original=[]
    for n in ['rounded grin opening','upper teeth drawing','lower teeth drawing','smile tooth separation']:
        original+=curve_family(d,n)
    if start!=12:return
    constant_visibility(original,[(0,False),(11,False),(12,False),(14,True),(24,True),(25,False),
                                  (27,True),(30,True),(31,False),(35,False),(36,False),(600,False)])
    before=len(d.layers)
    d.shape('S02 small speech opening','M 284 507 C 297 503 309 507 311 516 C 312 527 303 534 292 531 C 281 530 278 514 284 507 Z','ink',35,'head',(302,563))
    d.shape('S02 speech lower warm shape','M 286 522 C 293 518 302 519 308 524 C 304 530 293 532 286 526 Z','red_shade',36,'head',(302,563))
    constant_visibility(d.layers[before:],[(0,False),(24,False),(25,True),(26,True),(27,False),(600,False)])
    before=len(d.layers)
    d.stroke('S02 closed dismissive mouth','M 264 517 C 283 511 310 513 331 520',35,3,'head',(302,563))
    constant_visibility(d.layers[before:],[(0,False),(11,False),(12,True),(13,True),(14,False),(30,False),(31,True),(35,True),(36,False),(600,False)])

def _gait(d,start,end):
    """Native two-target knee/foot deformation on existing authored curves."""
    box=tuple(d.root.get('design_canvas_bbox',(0,0,200,380)));x,y,w,h=box
    for ob in d.layers:
        if ob.parent!=d.groups.get('work legs'):continue
        isleft='left' in ob.name;sgn=1 if isleft else -1
        if ob.data.shape_keys is None:ob.shape_key_add(name='Basis',from_mix=False)
        for sign,label in [(1,'StrideA'),(-1,'StrideB')]:
            key=ob.shape_key_add(name=label,from_mix=False);pivot=ob.parent['drawing_pivot']
            for pt in key.data:
                for attr in ['co','handle_left','handle_right']:
                    co=getattr(pt,attr).copy();cx=co.x/d.unit+pivot[0];cy=pivot[1]-co.y/d.unit
                    yy=(cy-y)/max(h,.001);t=max(0,min(1,(yy-.60)/.30))
                    dx=sgn*sign*w*.045*t;dy=-h*.035*t if sgn*sign>0 else 0
                    setattr(pt,attr,(co.x+dx*d.unit,co.y-dy*d.unit,co.z))
            for f in range(start,end+1):
                phase=math.sin((f-start)*math.pi/3.5);key.value=max(0,sign*phase);key.keyframe_insert(data_path='value',frame=f)
            for fc in ob.data.shape_keys.animation_data.action.fcurves:
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def _build_state(scene,key,start,end):
    f=scene.frame_current;depth=float(scene.camera.data.dof.focus_distance or 3.0)
    native_visibility=False
    if key in {'S01_REAR','S03_REAR','S05_REAR'}:
        arts=[rear_hero(scene,depth,f,key!='S01_REAR')]
    elif key in {'S02_CROSS','S06_CROSS'}:
        d=hero_cross24(scene,depth);arts=[d]
        if key=='S06_CROSS':remap_drawing(d,(220,308,206,266),(214,335,165,215))
    elif key=='S04_DISMISS':
        d=medium_hero(scene,depth,'dismiss',60);arts=[d]
        group=_reparent(d,lambda ob:any(s in ob.name for s in ['dismiss bent raised','dismiss raised sleeve','dismiss open palm','dismiss outer finger','dismiss middle crease','dismiss finger crease']),
                        'dismiss gesture',(190,598))
        _part_action(group,[(54,-76),(55,-28),(56,0),(60,0),(68,4)])
    elif key=='S06_SHRUG':
        d=medium_hero(scene,depth,'shrug',105);arts=[d]
        for side,pivot,sgn in [('left',(218,585),1),('right',(365,584),-1)]:
            group=_reparent(d,lambda ob,side=side:('shrug '+side in ob.name)and('torso'not in ob.name),side+' shrug gesture',pivot)
            _part_action(group,[(89,sgn*18),(92,0),(105,0),(117,sgn*3)])
    elif key=='S08_PERFECT':arts=[medium_hero(scene,depth,'perfect',170)]
    elif key=='S09_FRONT':arts,_=front_185_199(scene);native_visibility=True
    elif key=='S11_KNEEL':arts=[jackpot_kneel(scene,depth,255)]
    elif key in WORK_BOXES:
        mode={'S12_SWEEP_FRONT_A':'frontsweep','S12_SWEEP_BACK':'sweep','S12_SWEEP_FRONT_B':'frontsweep',
              'S12_SWEEP_LOW':'lowsweep','S12_JUMP_READY':'jumpready',
              'S12_JUMP':'jump','S12_LAND':'land','S12_PUSH_BACK_A':'pushback','S12_PUSH_CAR':'pushstand',
              'S12_PUSH_FRONT':'push','S12_PUSH_BACK_B':'pushback','S12_WALL':'wallpush','S13_BEAM':'beam','S13_BEAM_CROUCH':'beamcrouch','S13_REAR_ROOF':'beamcrouch','S13_HANG':'hang','S13_REPAIR_KNEEL':'repairkneel','S13_REPAIR':'repair','S13_RUN':'run'}[key]
        d=worker_pose(scene,depth,mode,f);arts=[d]
        if key.startswith('S12_SWEEP')or key=='S13_RUN':_gait(d,start,end)
    elif key=='S14_DIALOGUE':arts=[friend_dialogue(scene,depth,391),hero_lean_remote(scene,depth,391)]
    elif key=='S15_REVERSE':
        back=rear_high_view(scene,depth,423)
        arts=[back,friend_dialogue(scene,depth,423,True)]
    elif key=='S16_REMOTE':arts=[hero_lean_remote(scene,depth,439,True)]
    elif key=='S17_WIDE':
        arts=[hero_wide_remote(scene,depth,461)]
    elif key=='S19_PAIR':arts=standing_pair(scene,depth,516)
    elif key=='S23_HIGHFIVE':arts,_=highfive_582_599(scene);native_visibility=True
    else:raise ValueError('Unimplemented authored state: '+key)
    for i,d in enumerate(arts):
        actor='friend' if 'FRIEND' in d.name else 'hero'
        d.root['art_actor_id']=actor;d.root['art_film_state']=key;d.root['art_state_coverage']=[start,end]
        d.root['art_v3_api']='install_actor_for_frame / bake_film_actors; build-time only, no handlers'
        if not native_visibility:_static_visibility(d,start,end)
    if key=='S02_CROSS':_cross_expression(arts[0])
    apply_observed_dialogue(key,arts)
    apply_turn_motion(key,arts)
    scene.frame_set(f);bpy.context.view_layer.update()
    return arts

def _screen_matrix(d,camera,scene,depth,source_box=None,target_box=None,offset=(0,0),scale=(1,1)):
    vv=camera.data.view_frame(scene=scene);u=2*max(abs(v.y/v.z)for v in vv)*depth/960
    sx,sy=scale;tx,ty=offset
    if source_box is not None and target_box is not None:
        ax,ay,aw,ah=source_box;bx,by,bw,bh=target_box;sx=bw/aw;sy=bh/ah
        tx+=bx-ax*sx+270*(sx-1);ty+=by-ay*sy+480*(sy-1)
    mat=(camera.matrix_world@Matrix.Translation((0,0,-depth))@
         Matrix.Scale(u/d.unit,4)@Matrix.Translation((tx*d.unit,-ty*d.unit,0))@
         Matrix.Diagonal((sx,sy,1,1)))
    return mat

def _remap_point(p,source_box,target_box):
    if source_box is None or target_box is None:return tuple(p)
    ax,ay,aw,ah=source_box;bx,by,bw,bh=target_box
    return bx+(p[0]-ax)*bw/aw,by+(p[1]-ay)*bh/ah

def _pose_placement(d,key,f,override):
    src=tuple(d.root['design_canvas_bbox'])if 'design_canvas_bbox'in d.root else None
    dst=_lerp_rows(WORK_BOXES[key],f)if key in WORK_BOXES else None
    if 'source_bbox'in override:src=tuple(override['source_bbox'])
    if 'canvas_bbox'in override:dst=tuple(override['canvas_bbox'])
    offset=tuple(override.get('offset_px',(0,0)));scale=tuple(override.get('scale_xy',(1,1)))
    if 'screen_offset'in override:offset=(override['screen_offset'][0]*540,override['screen_offset'][1]*960)
    return src,dst,offset,scale

def install_actor_for_frame(scene,frame,camera=None,placement=None,*,bake=True,force_stage=None):
    """Install/evaluate the actual shot's authored native actors.

    `placement` is keyed by hero/friend, each optional entry accepts depth_m,
    canvas_bbox/source_bbox, offset_px, normalized screen_offset and scale_xy.
    Source canvas is540×960. World-depth placement is independent of renderer.
    Call on a COPY for force_stage='S08_PERFECT' auxiliary plates, and mute
    native visibility for that dedicated pass; the main film interval stays155–184.
    """
    if camera is not None:scene.camera=camera
    scene.frame_set(int(frame));bpy.context.view_layer.update()
    state=actor_state(frame)
    if force_stage:
        state=next((s for s in STATES if s[0]==force_stage),None)
        if state is None:raise ValueError('Unknown force_stage: '+force_stage)
    key,start,end=state
    if key=='NO_ACTORS':return []
    system=_SYSTEMS.setdefault(scene.as_pointer(),{})
    if key not in system:system[key]=_build_state(scene,key,start,end)
    arts=system[key];scene.frame_set(int(frame));bpy.context.view_layer.update()
    records=[]
    for d in arts:
        actor=d.root['art_actor_id'];ov=(placement or {}).get(actor,{})
        src,dst,offset,scale=_pose_placement(d,key,frame,ov)
        depth=ov.get('depth_m')
        sole=d.root.get('sole_canvas_anchor')
        support=d.root.get('support_canvas_anchor')
        contact_anchor=support if support is not None else sole
        if depth is None and contact_anchor is not None and (support is not None or not d.root.get('airborne',False)):
            anchor=_remap_point(contact_anchor,src,dst)
            anchor=(270+(anchor[0]-270)*scale[0]+offset[0],480+(anchor[1]-480)*scale[1]+offset[1])
            try:depth=ground_depth(scene,anchor,float(ov.get('ground_z',.005)))
            except ValueError:depth=None
        if depth is None:depth=float(scene.camera.data.dof.focus_distance or d.depth)
        if depth<=0:raise ValueError('Character depth must be positive')
        # The high-five uses its already-baked per-frame sole calibration and
        # foreground palm ordering. Preserve that verified matrix unless the
        # integrator explicitly requests new placement for the rebuilt scene.
        if key!='S23_HIGHFIVE' or ov:
            d.root.rotation_mode='QUATERNION';d.root.matrix_world=_screen_matrix(d,scene.camera,scene,depth,src,dst,offset,scale)
        if bake:
            for prop in ['location','rotation_quaternion','scale']:d.root.keyframe_insert(data_path=prop,frame=int(frame))
        grips=list(d.root.get('grip_canvas_anchors',[]));world_grips=[]
        for i in range(0,len(grips),2):
            local=Vector(((grips[i]-270)*d.unit,(480-grips[i+1])*d.unit,0))
            world_grips.append(list(d.root.matrix_world@local))
        contact_world=None
        if sole is not None:
            contact_world=list(d.root.matrix_world@Vector(((sole[0]-270)*d.unit,(480-sole[1])*d.unit,0)))
        records.append({'actor':actor,'state':key,'drawing_root':d.root.name,'depth_m':float(depth),
                        'source_canvas_bbox':src,'target_canvas_bbox':dst,'native_curves':len(d.layers),
                        'grip_canvas_anchors':grips,'grip_world_anchors':world_grips,'airborne':bool(d.root.get('airborne',False)),
                        'contact_world_anchor':contact_world,'ground_contact_kind':d.root.get('ground_contact_kind','sole'),
                        'support_contact_kind':d.root.get('support_contact_kind',''),
                        'support_world_anchor':list(d.root.matrix_world@Vector(((support[0]-270)*d.unit,(480-support[1])*d.unit,0))) if support is not None else None})
    if bake:
        for d in arts:
            for fc in d.root.animation_data.action.fcurves:
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    return records

def bake_film_actors(scene,frames=range(1,600),camera=None,placement_provider=None):
    """Bake native transforms/visibility, then return a truthful coverage ledger."""
    rows=[]
    for f in frames:
        supplied=placement_provider(f)if placement_provider else None
        rows.append({'frame':int(f),'actors':install_actor_for_frame(scene,f,camera,supplied,bake=True)})
    scene['art_v3_frame_change_handlers_required']=False
    scene['art_v3_coverage_status']='ALL_FILM_STATES_AUTHORED; representative actual-pose and motion QA still required'
    scene['art_v3_no_actor_ranges']=json.dumps(NO_ACTOR_RANGES)
    return rows

def save_art_library(scene,path,source_texts=None):
    """Write only new native character collections/actions, without old environment."""
    collections={d.collection for arts in _SYSTEMS.get(scene.as_pointer(),{}).values()for d in arts}
    if not collections:raise RuntimeError('No film actors installed')
    texts=set()
    for filename in ['drawing.py','motion.py','expressions.py','expressions_dialogue.py','poses.py','views.py','film_actors.py']:
        name='ART_V3_'+filename;txt=bpy.data.texts.get(name)or bpy.data.texts.new(name)
        txt.clear();txt.write(source_texts[filename]if source_texts and filename in source_texts else (Path(__file__).parent/filename).read_text());texts.add(txt)
    bpy.data.libraries.write(str(Path(path).resolve()),collections|texts,fake_user=True,compress=True)
