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
from motion import highfive_582_599,constant_visibility,ground_depth,surface_depth,curve_family
from expressions import front_185_199
from expressions_dialogue import apply_observed_dialogue
from views import apply_turn_motion
from pose_support import world_landmarks,bind_exterior_push_arms
from terminal_actions import apply_opening_action_phases

_SYSTEMS={}

STATES=[
 ('S01_REAR',1,11),('S02_CROSS',12,35),('S03_REAR',36,53),('S04_DISMISS',54,68),
 ('S05_THINK',69,69),('S05_REAR',70,85),('S06_CROSS',86,88),('S06_SHRUG',89,117),
 ('S08_PERFECT',155,184),('S09_FRONT',185,199),('S11_KNEEL',249,262),
 ('S12_BROOM_FRONT_A',263,265),
 ('S12_BROOM_LOW_A',266,267),
 ('S12_BROOM_BACK_HIGH',268,270),
 ('S12_BROOM_BACK_LOW',271,272),
 ('S12_BROOM_FAR_FRONT',273,275),
 ('S12_BROOM_FAR_LOW',276,278),
 ('S12_BROOM_FRONT_B',279,280),
 ('S12_BROOM_LOW_B',281,283),
 ('S12_JUMP_READY',284,285),
 ('S12_JUMP',286,289),
 ('S12_LAND_HIGH',290,291),
 ('S12_LAND_LOW',292,293),
 ('S12_REAR_RAISE',294,295),
 ('S12_REAR_FAR_WRECK',296,297),
 ('S12_KNEEL_NEAR_WRECK',298,299),
 ('S12_PUSH_MID_WRECK',300,302),
 ('S12_PUSH_NEAR_WRECK',303,305),
 ('S12_WORK_PIPE_A',306,307),
 ('S12_PUSH_FLYWHEEL',308,309),
 ('S12_KNEEL_TUB',310,311),
 ('S12_KNEEL_CENTER',312,314),
 ('S12_REAR_STAND',315,316),
 ('S12_KNEEL_LATHE',317,319),
 ('S12_KNEEL_WINDOW',320,321),
 ('S12_WORK_PIPE_B',322,324),
 ('S12_WORK_PIPE_C',325,326),
 ('S12_WALL_LEFT',327,329),
 ('S12_WALL_RIGHT',330,331),
 ('S12_WALL_LEAN',332,334),
 ('S13_BEAM',335,337),('S13_BEAM_CROUCH',338,338),('S13_REAR_ROOF',341,342),
 ('S13_HANG',343,345),('S13_REPAIR_KNEEL',346,348),('S13_REPAIR',349,351),('S13_FLOOR_REPAIR',352,353),('S13_LEFT_REPAIR',354,356),('S13_CENTER_REPAIR',357,358),('S13_RUN',359,361),('S13_SLIP',362,362),('S13_FALL',363,365),('S13_MACHINE_KNEEL',366,366),('S14_DIALOGUE',367,413),
 ('S15_REVERSE',414,432),('S16_REMOTE',433,445),('S17_WIDE',446,475),
 ('S19_PAIR',506,531),('S23_HIGHFIVE',582,599)]
NO_ACTOR_RANGES=[(118,154),(200,248),(339,340),(476,505),(532,581)]

# Source-red torso bounds were measured only for trajectory analysis, then
# full-body placement was inferred from the designed body proportions. This
# is not a claim that these inferred full-body boxes are source segmentation.
WORK_BOXES={
 'S12_BROOM_FRONT_A':[(263,(287, 441, 111, 279)),(265,(287, 441, 111, 279))],
 'S12_BROOM_LOW_A':[(266,(300, 443, 112, 280)),(267,(300, 443, 112, 280))],
 'S12_BROOM_BACK_HIGH':[(268,(362, 451, 74, 161)),(270,(362, 451, 74, 161))],
 'S12_BROOM_BACK_LOW':[(271,(356, 451, 61, 161)),(272,(356, 451, 61, 161))],
 'S12_BROOM_FAR_FRONT':[(273,(273, 455, 36, 86)),(275,(273, 455, 36, 86))],
 'S12_BROOM_FAR_LOW':[(276,(278, 455, 35, 87)),(278,(278, 455, 35, 87))],
 'S12_BROOM_FRONT_B':[(279,(413, 448, 96, 233)),(280,(413, 448, 96, 233))],
 'S12_BROOM_LOW_B':[(281,(423, 448, 89, 233)),(283,(423, 448, 89, 233))],
 'S12_JUMP_READY':[(284,(71, 447, 59, 123)),(285,(71, 447, 59, 123))],
 'S12_JUMP':[(286,(227,381,72,88)),(287,(227,381,72,88)),(288,(227,361,72,88)),(289,(227,361,72,88))],
 'S12_LAND_HIGH':[(290,(239, 458, 62, 142)),(291,(239, 458, 62, 142))],
 'S12_LAND_LOW':[(292,(243, 477, 69, 124)),(293,(243, 477, 69, 124))],
 'S12_REAR_RAISE':[(294,(54, 461, 64, 132)),(295,(54, 461, 64, 132))],
 'S12_REAR_FAR_WRECK':[(296,(256, 463, 30, 78)),(297,(256, 463, 30, 78))],
 'S12_KNEEL_NEAR_WRECK':[(298,(435, 508, 48, 120)),(299,(435, 508, 48, 120))],
 'S12_PUSH_MID_WRECK':[(300,(235, 466, 39, 101)),(302,(235, 466, 39, 101))],
 'S12_PUSH_NEAR_WRECK':[(303,(-12, 473, 164, 231)),(305,(-12, 473, 164, 231))],
 'S12_WORK_PIPE_A':[(306,(178, 470, 39, 66)),(307,(178, 470, 39, 66))],
 'S12_PUSH_FLYWHEEL':[(308,(286, 467, 47, 89)),(309,(286, 467, 47, 89))],
 'S12_KNEEL_TUB':[(310,(326, 496, 44, 75)),(311,(326, 496, 44, 75))],
 'S12_KNEEL_CENTER':[(312,(252, 492, 32, 57)),(314,(252, 492, 32, 57))],
 'S12_REAR_STAND':[(315,(126, 459, 50, 167)),(316,(126, 459, 50, 167))],
 'S12_KNEEL_LATHE':[(317,(313, 489, 39, 63)),(319,(313, 489, 39, 63))],
 'S12_KNEEL_WINDOW':[(320,(365, 502, 59, 94)),(321,(365, 502, 59, 94))],
 'S12_WORK_PIPE_B':[(322,(176, 467, 24, 69)),(324,(176, 467, 24, 69))],
 'S12_WORK_PIPE_C':[(325,(218, 468, 22, 56)),(326,(218, 468, 22, 56))],
 'S12_WALL_LEFT':[(327,(16, 465, 50, 111)),(329,(16, 465, 50, 111))],
 'S12_WALL_RIGHT':[(330,(490, 463, 130, 371)),(331,(490, 463, 130, 371))],
 'S12_WALL_LEAN':[(332,(37, 467, 37, 101)),(334,(37, 467, 37, 101))],
 'S13_BEAM':[(335,(168,255,60,112)),(337,(168,255,60,112))],
 'S13_BEAM_CROUCH':[(338,(202,211,45,74))],
 'S13_REAR_ROOF':[(341,(204,342,35,45)),(342,(204,342,35,45))],
 'S13_HANG':[(343,(202,373,37,67)),(345,(202,373,37,67))],
 'S13_REPAIR_KNEEL':[(346,(220,487,28,55)),(348,(220,487,28,55))],
 'S13_REPAIR':[(349,(269,467,27,51)),(351,(269,467,27,51))],
 'S13_FLOOR_REPAIR':[(352,(158,486,35,58)),(353,(158,486,35,58))],
 'S13_LEFT_REPAIR':[(354,(139,461,33,76)),(356,(139,461,33,76))],
 'S13_CENTER_REPAIR':[(357,(177,461,23,68)),(358,(178,467,21,61))],
 'S13_RUN':[(359,(121,463,82,98)),(361,(121,463,82,98))],
 'S13_SLIP':[(362,(166,471,82,105))],
 'S13_FALL':[(363,(206,557,111,31)),(365,(206,557,111,31))],
 'S13_MACHINE_KNEEL':[(366,(242,495,58,86))]}

S13_FINISH_MODES={'S13_FLOOR_REPAIR':'floorcrouch','S13_LEFT_REPAIR':'rearraise','S13_CENTER_REPAIR':'repair','S13_RUN':'runright','S13_SLIP':'slip','S13_FALL':'fallflat','S13_MACHINE_KNEEL':'machinekneel'}

S12_POSE_MODES={'S12_BROOM_FRONT_A': 'frontsweep', 'S12_BROOM_LOW_A': 'lowsweep', 'S12_BROOM_BACK_HIGH': 'sweep', 'S12_BROOM_BACK_LOW': 'backsweeplow', 'S12_BROOM_FAR_FRONT': 'frontsweep', 'S12_BROOM_FAR_LOW': 'lowsweep', 'S12_BROOM_FRONT_B': 'frontsweep', 'S12_BROOM_LOW_B': 'lowsweep', 'S12_JUMP_READY': 'jumpready', 'S12_JUMP': 'jump', 'S12_LAND_HIGH': 'land', 'S12_LAND_LOW': 'landlow', 'S12_REAR_RAISE': 'rearraise', 'S12_REAR_FAR_WRECK': 'wallpush', 'S12_KNEEL_NEAR_WRECK': 'kneelrear', 'S12_PUSH_MID_WRECK': 'sidepush', 'S12_PUSH_NEAR_WRECK': 'pushstand', 'S12_WORK_PIPE_A': 'sideworkright', 'S12_PUSH_FLYWHEEL': 'flywheelpush', 'S12_KNEEL_TUB': 'tubkneel', 'S12_KNEEL_CENTER': 'floorworkkneel', 'S12_REAR_STAND': 'beam', 'S12_KNEEL_LATHE': 'kneelwork', 'S12_KNEEL_WINDOW': 'kneelright', 'S12_WORK_PIPE_B': 'sideworkright', 'S12_WORK_PIPE_C': 'sidework', 'S12_WALL_LEFT': 'wallleft', 'S12_WALL_RIGHT': 'wallright', 'S12_WALL_LEAN': 'sidelean'}
S12_PROP_CUES={'S12_BROOM_FRONT_A': 'broom', 'S12_BROOM_LOW_A': 'broom', 'S12_BROOM_BACK_HIGH': 'broom', 'S12_BROOM_BACK_LOW': 'broom', 'S12_BROOM_FAR_FRONT': 'broom', 'S12_BROOM_FAR_LOW': 'broom', 'S12_BROOM_FRONT_B': 'broom', 'S12_BROOM_LOW_B': 'broom', 'S12_JUMP_READY': 'broom; lower body occluded by wreck', 'S12_JUMP': 'broom', 'S12_LAND_HIGH': 'broom', 'S12_LAND_LOW': 'broom', 'S12_REAR_RAISE': 'wreck; lower body occluded', 'S12_REAR_FAR_WRECK': 'wreck; lower body occluded', 'S12_KNEEL_NEAR_WRECK': 'near wreck/wheel', 'S12_PUSH_MID_WRECK': 'blue wreck', 'S12_PUSH_NEAR_WRECK': 'rose wreck; left hands clipped', 'S12_WORK_PIPE_A': 'left pipe bank', 'S12_PUSH_FLYWHEEL': 'center flywheel', 'S12_KNEEL_TUB': 'metal tub; lower body partly hidden', 'S12_KNEEL_CENTER': 'center floor equipment', 'S12_REAR_STAND': 'transition stand', 'S12_KNEEL_LATHE': 'lathe', 'S12_KNEEL_WINDOW': 'narrow window equipment', 'S12_WORK_PIPE_B': 'left pipe equipment', 'S12_WORK_PIPE_C': 'center pipe equipment', 'S12_WALL_LEFT': 'left wall', 'S12_WALL_RIGHT': 'right wall; actor mostly outside right crop', 'S12_WALL_LEAN': 'left wall'}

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

def _authored_actor_bounds(d):
    """Native cubic silhouette bounds, excluding held broom geometry.

    Uses actual curve samples after group transforms, never curve-handle
    boxes or source-image segmentation. This calibrates a designed body to
    the manually observed full-body rectangle; occlusion stays in the scene.
    """
    bpy.context.view_layer.update();inv=d.root.matrix_world.inverted();points=[]
    for ob in d.layers:
        if ob.get('shape_role')!='flat authored fill':continue
        name=str(ob.get('shape_label',ob.name)).lower()
        held_part=any(t in name for t in ['sleeve','grip','fingers']) or ('hand' in name and 'handle' not in name)
        if 'broom' in name and not held_part:continue
        matrix=inv@ob.matrix_world
        for sp in ob.data.splines:
            bp=sp.bezier_points;n=len(bp)
            for i in range(n if sp.use_cyclic_u else n-1):
                a=bp[i];b=bp[(i+1)%n]
                for j in range(9):
                    t=j/8;v=(1-t)**3*a.co+3*(1-t)**2*t*a.handle_right+3*(1-t)*t*t*b.handle_left+t**3*b.co
                    q=matrix@v;points.append((270+q.x/d.unit,480-q.y/d.unit))
    if not points:raise ValueError('No actor contours for '+d.name)
    xmin=min(p[0]for p in points);ymin=min(p[1]for p in points)
    return [xmin,ymin,max(p[0]for p in points)-xmin,max(p[1]for p in points)-ymin]

def _build_state(scene,key,start,end):
    f=scene.frame_current;depth=float(scene.camera.data.dof.focus_distance or 3.0)
    native_visibility=False
    if key in {'S01_REAR','S03_REAR','S05_THINK','S05_REAR'}:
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
        mode=S12_POSE_MODES.get(key) or S13_FINISH_MODES.get(key) or {'S13_BEAM':'beamdangle','S13_BEAM_CROUCH':'beamcrouch','S13_REAR_ROOF':'beamsit','S13_HANG':'hang','S13_REPAIR_KNEEL':'repairkneel','S13_REPAIR':'repair','S13_RUN':'run'}[key]
        d=worker_pose(scene,depth,mode,f,bbox=(0,0,200,380))
        d.root['design_canvas_bbox']=list(d.root['placement_canvas_bbox']) if 'placement_canvas_bbox'in d.root else _authored_actor_bounds(d)
        d.root['preserve_drawn_proportions']=True
        d.root['reference_prop_cue']=S12_PROP_CUES.get(key,'S13 exact repair/slip/flash transition')
        d.root['work_motion_basis']='Exact discrete source pose interval; no synthesized travel or idle gait'
        if mode=='jump':d.root['airborne_ground_proxy']=[270,600]
        arts=[d]
        # Source holds the stride drawing359–361 and changes to the slip362.
        # Do not synthesize an unrelated periodic gait over these two frames.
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
    apply_opening_action_phases(key,arts)
    scene.frame_set(f);bpy.context.view_layer.update()
    return arts

def _screen_matrix(d,camera,scene,depth,source_box=None,target_box=None,offset=(0,0),scale=(1,1)):
    vv=camera.data.view_frame(scene=scene);u=2*max(abs(v.y/v.z)for v in vv)*depth/960
    sx,sy=scale;tx,ty=offset
    if source_box is not None and target_box is not None:
        ax,ay,aw,ah=source_box;bx,by,bw,bh=target_box;sx=bw/aw;sy=bh/ah
        if d.root.get('preserve_drawn_proportions'):
            # Height and center are observed placement guides. Width is not
            # permission to squash the anatomy. Contours keep one uniform scale.
            sx=sy;bx=bx+(bw-aw*sx)/2
        tx+=bx-ax*sx+270*(sx-1);ty+=by-ay*sy+480*(sy-1)
    mat=(camera.matrix_world@Matrix.Translation((0,0,-depth))@
         Matrix.Scale(u/d.unit,4)@Matrix.Translation((tx*d.unit,-ty*d.unit,0))@
         Matrix.Diagonal((sx,sy,1,1)))
    return mat

def _remap_point(p,source_box,target_box,preserve=False):
    if source_box is None or target_box is None:return tuple(p)
    ax,ay,aw,ah=source_box;bx,by,bw,bh=target_box
    if preserve:
        scale=bh/ah
        return bx+bw/2+(p[0]-ax-aw/2)*scale,by+(p[1]-ay)*scale
    return bx+(p[0]-ax)*bw/aw,by+(p[1]-ay)*bh/ah

def _pose_placement(d,key,f,override):
    src=tuple(d.root['design_canvas_bbox'])if 'design_canvas_bbox'in d.root else None
    dst=_lerp_rows(WORK_BOXES[key],f)if key in WORK_BOXES else None
    if 'source_bbox'in override:src=tuple(override['source_bbox'])
    if 'canvas_bbox'in override:dst=tuple(override['canvas_bbox'])
    if key=='S03_REAR' and dst is not None:
        # Source F36 close crop and F45 settled rear differ in more than the
        # original nominal box. R01 comparison measures the smaller final
        # head/shoulder width and head top at535 on the540px design canvas.
        t=max(0.0,min(1.0,(250.0-dst[2])/(250.0-177.0)))
        dst=tuple(a+(b-a)*t for a,b in zip((-113.,344.,250.,784.),(18.,531.,132.75,495.)))
    offset=tuple(override.get('offset_px',(0,0)));scale=tuple(override.get('scale_xy',(1,1)))
    if 'screen_offset'in override:offset=(override['screen_offset'][0]*540,override['screen_offset'][1]*960)
    return src,dst,offset,scale

def install_actor_for_frame(scene,frame,camera=None,placement=None,*,bake=True,force_stage=None):
    """Install/evaluate the actual shot's authored native actors.

    `placement` is keyed by hero/friend, each optional entry accepts depth_m,
    canvas_bbox/source_bbox, offset_px, normalized screen_offset and scale_xy.
    ground_surface_object optionally binds a grounded sole to one native mesh
    with ground_clearance normal offset, excluding all other scene objects.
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
        depth=ov.get('depth_m');surface_contact=None
        sole=d.root.get('sole_canvas_anchor')
        contact_kind=d.root.get('ground_contact_kind','sole')
        if key=='S11_KNEEL' and 249<=frame<=250:
            # Bind the authored outer sole ink to the exposed plank it rests
            # on, rather than the terrain recessed behind loose fragments.
            # Changing camera depth with a uniform screen fit preserves every
            # drawn contour/projection; the later knee support stays intact.
            sole=d.root.get('clasp_sole_canvas_anchor',sole)
            ov=dict(ov,ground_surface_object='V2 photographed splinter 155',ground_clearance=.003)
            contact_kind='extended front shoe outer sole on exposed rubble'
        support=d.root.get('support_canvas_anchor')
        contact_anchor=support if support is not None else sole
        if depth is None and contact_anchor is not None and (support is not None or not d.root.get('airborne',False)):
            anchor=_remap_point(contact_anchor,src,dst,bool(d.root.get('preserve_drawn_proportions')))
            anchor=(270+(anchor[0]-270)*scale[0]+offset[0],480+(anchor[1]-480)*scale[1]+offset[1])
            if ov.get('ground_surface_object'):
                depth,surface_contact=surface_depth(scene,anchor,str(ov['ground_surface_object']),float(ov.get('ground_clearance',.005)))
            else:
                try:depth=ground_depth(scene,anchor,float(ov.get('ground_z',.005)))
                except ValueError:depth=None
        if depth is None and d.root.get('airborne_ground_proxy') is not None:
            depth=ground_depth(scene,d.root['airborne_ground_proxy'],float(ov.get('ground_z',.005)))
        if depth is None:depth=float(scene.camera.data.dof.focus_distance or d.depth)
        if depth<=0:raise ValueError('Character depth must be positive')
        if support is not None and 'support_beam_y' in ov:
            # A horizontal support plane alone can put a hand between beams.
            # Resolve the intended physical beam, then project that actual
            # support back through the camera. Placement moves as one drawing;
            # its head, limbs and contours are never deformed to reach it.
            desired_y=float(ov['support_beam_y'])
            candidates=[]
            for ob in scene.objects:
                if ob.type=='MESH' and 'structural concrete beam' in ob.name:
                    corners=[ob.matrix_world@Vector(v) for v in ob.bound_box]
                    center_y=(min(v.y for v in corners)+max(v.y for v in corners))/2
                    candidates.append((abs(center_y-desired_y),ob,corners,center_y))
            if not candidates:raise ValueError('Required physical beam missing')
            _,beam,corners,beam_y=min(candidates,key=lambda r:r[0])
            before=_screen_matrix(d,scene.camera,scene,depth,src,dst,offset,scale)
            local_support=Vector(((support[0]-270)*d.unit,(480-support[1])*d.unit,0))
            support_world=before@local_support
            # A seated actor rests on the near top edge so the hanging shins
            # can clear the front face. A crouch still uses the beam centre.
            support_world.y=(min(v.y for v in corners)+.012
                             if ov.get('support_beam_edge')=='near' else beam_y)
            support_world.z=max(v.z for v in corners)
            support_world.x=max(min(v.x for v in corners)+.12,min(max(v.x for v in corners)-.12,support_world.x))
            projected=world_to_camera_view(scene,scene.camera,support_world)
            old_anchor=_remap_point(support,src,dst,bool(d.root.get('preserve_drawn_proportions')))
            offset=(projected.x*540-old_anchor[0],(1-projected.y)*960-old_anchor[1])
            depth=-(scene.camera.matrix_world.inverted()@support_world).z
            d.root['physical_support_object']=beam.name
        # The high-five uses its already-baked per-frame sole calibration and
        # foreground palm ordering. Preserve that verified matrix unless the
        # integrator explicitly requests new placement for the rebuilt scene.
        if key!='S23_HIGHFIVE' or ov:
            d.root.rotation_mode='QUATERNION';d.root.matrix_world=_screen_matrix(d,scene.camera,scene,depth,src,dst,offset,scale)
        if bake:
            for prop in ['location','rotation_quaternion','scale']:d.root.keyframe_insert(data_path=prop,frame=int(frame))
        exterior_binding=(bind_exterior_push_arms(d,scene,frame,bake)
                          if key in {'S12_PUSH_NEAR_WRECK','S12_KNEEL_TUB'} else None)
        grips=list(d.root.get('grip_canvas_anchors',[]));world_grips=[]
        for i in range(0,len(grips),2):
            local=Vector(((grips[i]-270)*d.unit,(480-grips[i+1])*d.unit,0))
            world_grips.append(list(d.root.matrix_world@local))
        if exterior_binding:world_grips=exterior_binding['grip_world_anchors']
        contact_world=None
        if sole is not None:
            contact_world=list(d.root.matrix_world@Vector(((sole[0]-270)*d.unit,(480-sole[1])*d.unit,0)))
        records.append({'actor':actor,'state':key,'drawing_root':d.root.name,'depth_m':float(depth),
                        'source_canvas_bbox':src,'target_canvas_bbox':dst,'native_curves':len(d.layers),
                        'grip_canvas_anchors':grips,'grip_world_anchors':world_grips,'airborne':bool(d.root.get('airborne',False)),
                        'contact_world_anchor':contact_world,'surface_contact':surface_contact,'ground_contact_kind':contact_kind,
                        'construction_world_landmarks':world_landmarks(d),
                        'exterior_contact_binding':exterior_binding,
                        'proportions_preserved':bool(d.root.get('preserve_drawn_proportions')),
                        'support_contact_kind':d.root.get('support_contact_kind',''),
                        'physical_support_object':d.root.get('physical_support_object',''),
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
    for filename in ['drawing.py','motion.py','expressions.py','expressions_dialogue.py','poses.py','views.py','film_actors.py','hands.py','poses_ab.py','pose_support.py','pose_support.json','character_bible.json']:
        name='ART_V3_'+filename;txt=bpy.data.texts.get(name)or bpy.data.texts.new(name)
        txt.clear();txt.write(source_texts[filename]if source_texts and filename in source_texts else (Path(__file__).parent/filename).read_text());texts.add(txt)
    bpy.data.libraries.write(str(Path(path).resolve()),collections|texts,fake_user=True,compress=True)
