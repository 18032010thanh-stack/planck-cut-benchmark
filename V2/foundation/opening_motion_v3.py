"""Native opening-house animation for the active V2 film.

Build-time API, never a handler. The authored house geometry/materials remain in
exteriors_v3. Camera/house keys implement the observed S01 pop, S03 falling
mansion and S05 lateral whip. Numerical screen measurements inform motion only;
no reference pixels are imported into a scene.

Root integration:
  build_opening_sequence(shot, representative_frame)
  opening_camera_spec(shot, frame) -> cameras_v3-compatible dict
  opening_actor_placement(shot, frame) -> film_actors placement or None
The root owns lighting, source embedding, final post, and render gates.
"""
from functools import lru_cache
import bpy
from mathutils import Vector
import exteriors_v3 as exteriors

TAG='V2_OPENING_NATIVE_MOTION_2026_12'
RANGES={'S01':(1,11),'S03':(36,53),'S05':(69,85)}
# A single continuous street contains both S05 houses. Its modern facade stays
# at the measured origin; the mansion occupies the neighbouring lot on the right.
S05_MANSION_X=24.0
S03_PULLBACK=[(36,0.0),(38,0.0),(39,.16),(40,.43),(41,.77),(42,1.0),(53,1.0)]
S05_WHIP=[(69,0.0),(70,0.0),(71,.055),(72,.15),(73,.30),(74,.50),
          (75,.70),(76,.86),(77,.96),(78,1.0),(85,1.0)]
# Exact source head-core measurements, on the540x960 design canvas, relative
# to the actual Risk02 F77 drawing center104.5px. These keys translate the
# complete drawing during the whip. They never stretch or rotate its parts.
# F79 has a real blurred leftward reposition in the supplied sequence.
S05_ACTOR_X=[(69,11.5),(70,-9.5),(71,19.5),(72,28.0),(73,36.5),
             (74,42.5),(75,42.0),(76,42.0),(77,40.5),(78,40.5),
             (79,-17.5),(80,-22.5),(81,-8.0),(82,-9.0),(83,-9.5),
             (84,-10.0),(85,-11.0)]
S01_POP=[(1,(.001,.001,.001)),(2,(.78,.78,.25)),(3,(.90,.90,.68)),
         (4,(1.0,1.0,1.04)),(5,(1.025,1.025,1.025)),
         (6,(1.01,1.01,.99)),(7,(1.0,1.0,1.0)),(11,(1.0,1.0,1.0))]


def _row_value(rows,frame):
    if frame<=rows[0][0]:return rows[0][1]
    if frame>=rows[-1][0]:return rows[-1][1]
    for (a,x),(b,y) in zip(rows,rows[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a)
            if isinstance(x,(tuple,list)):return tuple(v+(w-v)*t for v,w in zip(x,y))
            return x+(y-x)*t


@lru_cache(maxsize=3)
def _base(frame):
    c=exteriors.camera_parameters(frame)
    return {'position':tuple(c['position_m']),'target':tuple(c['target_m']),
            'lens':float(c['lens_mm'])}


def _camera_mix(a,b,t):
    return {'position':tuple(x+(y-x)*t for x,y in zip(a['position'],b['position'])),
            'target':tuple(x+(y-x)*t for x,y in zip(a['target'],b['target'])),
            'lens':a['lens']+(b['lens']-a['lens'])*t}


def opening_camera_spec(shot,frame):
    """Return position/target/lens for native per-frame camera keying.

    S03 base viewpoints are the existing measured F7/F45 reconstruction, not a
    solved original camera. S05 motion is real camera travel between two lots.
    The observed sky/ground parallax does not uniquely determine metric travel.
    """
    if shot not in RANGES:raise ValueError('Opening motion only owns S01/S03/S05')
    if shot=='S01':
        c=dict(_base(7))
        status='Measured F7 camera; subtle finite-ground drift is below current reconstruction confidence'
    elif shot=='S03':
        c=_camera_mix(_base(7),_base(45),_row_value(S03_PULLBACK,frame))
        status='Native pullback/orientation change39–42; mansion descends40–42, not a whip'
    else:
        start=dict(_base(45));end=dict(_base(80))
        for k in ('position','target'):
            p=start[k];start[k]=(p[0]+S05_MANSION_X,p[1],p[2])
        c=_camera_mix(start,end,_row_value(S05_WHIP,frame))
        status='Native lateral camera whip71–78 between separate mansion and modern lots; settles by79'
    c['status']=status
    return c


def opening_actor_placement(shot,frame):
    """Place the native rear drawings using observed whole-character motion.

    The existing small rear artwork has bbox15,548,177,495 on the540x960
    design canvas. Source F36 has a close cropped hero (head top~.366H), while
    F42 has a smaller complete head (top~.555H). The target boxes reproduce that
    change using native placement, without redrawing the stable character.
    """
    if shot=='S05':
        return {'hero':{'offset_px':(_row_value(S05_ACTOR_X,frame),0.0)}}
    if shot!='S03':return None
    small=(15.0,548.0,177.0,495.0)
    close=(-113.0,344.0,250.0,784.0)
    t=_row_value(S03_PULLBACK,frame)
    target=tuple(a+(b-a)*t for a,b in zip(close,small))
    return {'hero':{'source_bbox':small,'canvas_bbox':target}}


def _empty(name,parent=None):
    ob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(ob)
    ob['foundation_module']=TAG
    if parent is not None:ob.parent=parent
    return ob


def _descendants(root):
    out=[];stack=list(root.children)
    while stack:
        o=stack.pop();out.append(o);stack.extend(o.children)
    return out


def _visibility(objects,rows):
    for ob in objects:
        if ob.type not in {'MESH','CURVE','SURFACE','FONT','META','VOLUME'}:continue
        for frame,visible in rows:
            ob.hide_render=not visible;ob.hide_viewport=not visible
            ob.keyframe_insert('hide_render',frame=frame)
            ob.keyframe_insert('hide_viewport',frame=frame)
        if ob.animation_data and ob.animation_data.action:
            for fc in ob.animation_data.action.fcurves:
                if fc.data_path in {'hide_render','hide_viewport'}:
                    for p in fc.keyframe_points:p.interpolation='CONSTANT'


def _transform_keys(root,rows,prop):
    for frame,value in rows:
        setattr(root,prop,value);root.keyframe_insert(prop,frame=frame)
    for fc in root.animation_data.action.fcurves:
        if fc.data_path==prop:
            for p in fc.keyframe_points:p.interpolation='LINEAR'


def _context(representative,parent):
    root=_empty('Opening stable street context',parent)
    previous=exteriors._ROOT
    try:
        exteriors._ROOT=root
        exteriors.context(representative)
    finally:exteriors._ROOT=previous
    for ob in _descendants(root):ob['exterior_role']='street_context'
    return root


def _house(representative,parent,x=0):
    result=exteriors.build_opening_house(representative,include_context=False)
    root=result['root'];root.parent=parent;root.location.x=x
    root['opening_house_representative']=representative
    return result


def _project_y(c,point):
    """Top-down normalized vertical projection, vertical sensor36mm."""
    position=Vector(c['position']);forward=(Vector(c['target'])-position).normalized()
    right=forward.cross(Vector((0,0,1))).normalized();up=right.cross(forward).normalized()
    d=Vector(point)-position;depth=d.dot(forward)
    if depth<=0:raise ValueError('Falling house projection lies behind camera')
    return .5-d.dot(up)/depth*c['lens']/36.0


def _floor_bottom_y(c,z):
    # Main stone plinth lower corners, exact to mansion() dimensions. The
    # underside is physical existing geometry, not an inserted screen image.
    return max(_project_y(c,(x,y,z)) for x in (-7.3,7.3) for y in (-.8,7.2))


def _drop_height(frame,target_bottom_y):
    c=opening_camera_spec('S03',frame);low,high=0.0,60.0
    for _ in range(60):
        mid=(low+high)/2
        if _floor_bottom_y(c,mid)>target_bottom_y:low=mid
        else:high=mid
    return (low+high)/2


def _mansion_lamp(parent,xoffset):
    """Existing context45 lamp geometry, placed on the mansion's S05 lot."""
    previous=exteriors._ROOT
    try:
        exteriors._ROOT=parent
        pole=exteriors.mat('S05 existing foreground lamp paint',(.035,.039,.04),.48,.65)
        pale=exteriors.mat('S05 existing lamp pale housing',(.48,.49,.47),.9)
        x=xoffset+6.2
        exteriors.box('mansion foreground lamp post',(x,-17.6,2.5),(.075,.075,5.0),pole,.012)
        exteriors.box('mansion foreground lamp plinth',(x,-17.6,.18),(.21,.21,.36),pole,.01)
        exteriors.box('mansion foreground silver lamp head',(x,-17.6,4.96),(.12,.13,.42),pale,.035)
    finally:exteriors._ROOT=previous


def build_opening_sequence(shot,frame):
    """Build the requested shot once; all visible changes persist as keys.

    `frame` is the caller's requested/current frame, not a substitute for the
    whole shot animation. This function keys the full shot and then evaluates
    the requested frame. Native save/reopen requires no callback or builder.
    """
    if shot not in RANGES:raise ValueError('Opening motion only owns S01/S03/S05')
    scene=bpy.context.scene;root=_empty('Opening native sequence '+shot)
    root['native_frame_change_handler_required']=False
    root['source_observation']='S01 pop; S03 overhead mansion drop40–42; S05 lateral whip71–78'
    houses=[];drop_rows=[]
    if shot=='S01':
        context=_context(7,root);cottage=_house(7,root);houses=[cottage]
        _transform_keys(cottage['root'],S01_POP,'scale')
        _visibility(cottage['house_objects'],[(0,False),(1,False),(2,True),(11,True),(12,False)])
    elif shot=='S03':
        context=_context(45,root);cottage=_house(7,root);mansion=_house(45,root)
        houses=[cottage,mansion]
        _visibility(cottage['house_objects'],[(0,False),(35,False),(36,True),(41,True),(42,False),(54,False)])
        _visibility(mansion['house_objects'],[(0,False),(39,False),(40,True),(53,True),(54,False)])
        heights={39:_drop_height(39,-.30),40:_drop_height(40,.04),41:_drop_height(41,.293),42:0.0,53:0.0}
        drop_rows=[(f,(0.0,0.0,z))for f,z in heights.items()]
        _transform_keys(mansion['root'],drop_rows,'location')
        mansion['root']['drop_screen_bottom_measurement_f40']=.04
        mansion['root']['drop_screen_bottom_measurement_f41']=.293
    else:
        context=_context(80,root)
        # The measured modern-lot context has one35m grass patch. Extend only
        # that patch across the adjoining mansion lot; no duplicated road or
        # coplanar sidewalk is introduced during the native camera travel.
        for ob in _descendants(context):
            if ob.type=='MESH' and 'house ground plot' in ob.name:ob.scale.x=2.0
        _mansion_lamp(context,S05_MANSION_X)
        mansion=_house(45,root,S05_MANSION_X);modern=_house(80,root)
        houses=[mansion,modern]
        for h in houses:_visibility(h['house_objects'],[(0,False),(68,False),(69,True),(85,True),(86,False)])
    scene.frame_set(int(frame));bpy.context.view_layer.update()
    return {'state':'OPENING_NATIVE_HOUSE_AND_CAMERA_ANIMATION','shot':shot,'root':root,
            'context_root':context,'houses':houses,'house_objects':[o for h in houses for o in h['house_objects']],
            'native_animation':True,'frame_interval':RANGES[shot],
            'drop_location_keys':drop_rows,'camera_parameters':opening_camera_spec(shot,frame),
            'actor_placement_required':shot=='S03','render_validation_pending':True,
            'limitations':['Metric camera path is a reconstruction from observed image motion, not original project data.',
                           'S03 cottage disappears when the mansion lands; physical crushing was not observed.',
                           'Final integrated motion blur and exact street parallax require actual sequence review.']}
