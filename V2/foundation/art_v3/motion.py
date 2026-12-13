"""Native part and Bézier shape-key animation for the authored V2 drawings.

This module authors keys once. The saved scene requires no frame handler and no
builder on replay. The 589 contact body beneath the source impact is inferred
from its visible silhouette; 588 wind-up and 598 recoil are directly observed.
"""
import math
import bpy
from mathutils import Matrix, Vector
from drawing import CANVAS, parse_path, hero_profile588, friend_profile588


def curve_family(d, name):
    prefix=d.name+' '+name
    return [ob for ob in d.layers if ob.get('shape_label')==name or ob.name in {prefix+' fill',prefix+' ink'}]


def constant_visibility(objects, keys):
    for ob in objects:
        # A state-specific interval replaces the broad shot interval. Keeping
        # old keys could restore a wind-up hand at599 or a worried face at185.
        if ob.animation_data and ob.animation_data.action:
            for fc in list(ob.animation_data.action.fcurves):
                if fc.data_path in {'hide_render','hide_viewport'}:ob.animation_data.action.fcurves.remove(fc)
        for frame,visible in keys:
            ob.hide_render=not visible;ob.hide_viewport=not visible
            ob.keyframe_insert(data_path='hide_render',frame=frame)
            ob.keyframe_insert(data_path='hide_viewport',frame=frame)
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path in {'hide_render','hide_viewport'}:
                for kp in fc.keyframe_points:kp.interpolation='CONSTANT'


def make_shape_key(d,ob,name,path=None,warp=None):
    """Preserve native spline topology, including every explicit cubic handle."""
    if ob.data.shape_keys is None:ob.shape_key_add(name='Basis',from_mix=False)
    key=ob.shape_key_add(name=name,from_mix=False)
    pivot=ob.parent['drawing_pivot'];u=d.unit
    nodes=None
    if path is not None:
        nodes,closed=parse_path(path)
        if len(nodes)!=len(key.data):
            raise ValueError(f'{ob.name}: target {len(nodes)} != basis {len(key.data)}')
        if bool(closed)!=bool(ob.data.splines[0].use_cyclic_u):raise ValueError('Cyclic topology changed')
    for i,pt in enumerate(key.data):
        for attr,srcname in [('co','p'),('handle_left','l'),('handle_right','r')]:
            old=Vector(getattr(pt,attr))
            canvas=(old.x/u+pivot[0],pivot[1]-old.y/u)
            target=nodes[i][srcname] if nodes is not None else warp(*canvas)
            setattr(pt,attr,((target[0]-pivot[0])*u,(pivot[1]-target[1])*u,old.z))
    for frame,value in [(582,0.0),(588,0.0),(589,1.0 if name=='Contact589' else 0.0),
                        (598,1.0 if name=='Recoil598' else 0.0),(599,1.0 if name=='Recoil598' else 0.0)]:
        key.value=value;key.keyframe_insert(data_path='value',frame=frame)
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    return key


def family_keys(d,name,contact=None,recoil=None,contact_path=None,recoil_path=None):
    obs=curve_family(d,name)
    if not obs:raise KeyError(name)
    for ob in obs:
        make_shape_key(d,ob,'Contact589',path=contact_path,warp=contact)
        make_shape_key(d,ob,'Recoil598',path=recoil_path,warp=recoil)


def group_curve_keys(d,group,contact,recoil,exclude=()):
    parent=d.groups[group]
    for ob in d.layers:
        if ob.parent!=parent or any(t in ob.name for t in exclude):continue
        make_shape_key(d,ob,'Contact589',warp=contact)
        make_shape_key(d,ob,'Recoil598',warp=recoil)


def part_keys(d,group,contact,recoil,contact_scale=(1,1),recoil_scale=(1,1)):
    ob=d.groups[group];rest=ob.location.copy()
    for frame,delta,scale in [(582,(0,0),(1,1)),(588,(0,0),(1,1)),(589,contact,contact_scale),(598,recoil,recoil_scale),(599,recoil,recoil_scale)]:
        ob.location=rest+Vector((delta[0]*d.unit,-delta[1]*d.unit,0))
        ob.keyframe_insert(data_path='location',frame=frame)
        ob.scale=(scale[0],scale[1],1);ob.keyframe_insert(data_path='scale',frame=frame)
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'


def offset(dx,dy):return lambda x,y:(x+dx,y+dy)


def bands(rows):
    """Continuous contour deformation from authored body/foot landmark offsets."""
    def warp(x,y):
        if y<=rows[0][0]:dx,dy=rows[0][1:]
        elif y>=rows[-1][0]:dx,dy=rows[-1][1:]
        else:
            for a,b in zip(rows,rows[1:]):
                if a[0]<=y<=b[0]:
                    t=(y-a[0])/(b[0]-a[0]);dx=a[1]+t*(b[1]-a[1]);dy=a[2]+t*(b[2]-a[2]);break
        return x+dx,y+dy
    return warp


def transform_path(path,fn):
    """Only transform authored path coordinates; never trace an input picture."""
    import re
    tokens=re.findall(r'[MLCQZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',path)
    out=[];i=0
    while i<len(tokens):
        cmd=tokens[i];i+=1;out.append(cmd)
        n={'M':2,'L':2,'C':6,'Q':4,'Z':0}[cmd]
        for j in range(0,n,2):
            q=fn(float(tokens[i+j]),float(tokens[i+j+1]));out.extend([str(q[0]),str(q[1])])
        i+=n
    return ' '.join(out)


def ground_depth(scene,screen,ground_z=.005):
    cam=scene.camera;vv=cam.data.view_frame(scene=scene)
    hx=max(abs(v.x/v.z)for v in vv);hy=max(abs(v.y/v.z)for v in vv)
    ray=cam.matrix_world.to_3x3()@Vector(((screen[0]/540-.5)*2*hx,(.5-screen[1]/960)*2*hy,-1))
    # A support plane can be a roof/beam above the camera. An upward ray
    # is valid there; only parallel rays and intersections behind the camera
    # are undefined. This also supports off-frame soles for medium shots.
    if abs(ray.z)<1e-8:raise ValueError('Support ray is parallel to contact plane')
    depth=(ground_z-cam.matrix_world.translation.z)/ray.z
    if depth<=0:raise ValueError('Sole is behind camera')
    return depth


def surface_depth(scene,screen,object_name,clearance=.005):
    """Intersect the actual support mesh only, retaining the screen anchor.

    This avoids binding the character to wrecks, fragments or props that
    happen to cross a general scene ray. Local mesh displacement is included.
    Returned depth is camera-space distance, compatible with ground_depth.
    """
    ob=scene.objects.get(object_name)
    if ob is None or ob.type!='MESH':raise ValueError('Missing support surface mesh: '+object_name)
    cam=scene.camera;vv=cam.data.view_frame(scene=scene)
    hx=max(abs(v.x/v.z)for v in vv);hy=max(abs(v.y/v.z)for v in vv)
    ray=cam.matrix_world.to_3x3()@Vector(((screen[0]/540-.5)*2*hx,(.5-screen[1]/960)*2*hy,-1))
    origin=cam.matrix_world.translation.copy();evaluated=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inverse=evaluated.matrix_world.inverted()
    hit,local,normal,index=evaluated.ray_cast(inverse@origin,(inverse.to_3x3()@ray).normalized())
    if not hit:raise ValueError('Sole ray missed support surface: '+object_name)
    point=evaluated.matrix_world@local
    normal=(evaluated.matrix_world.inverted().transposed().to_3x3()@normal).normalized()
    if normal.z<0:normal=-normal
    depth=-(cam.matrix_world.inverted()@point).z
    den=normal.dot(ray)
    if den>=-1e-8:raise ValueError('Sole ray meets back-facing or parallel support')
    depth+=float(clearance)/den
    if depth<=0:raise ValueError('Support contact behind camera')
    contact=origin+ray*depth
    return depth,{'object':object_name,'surface_world':list(point),'normal_world':list(normal),
                  'clearance_m':float(clearance),'contact_world':list(contact),'polygon_index':int(index)}


def bind_camera_and_sole(d,anchors,frames,ground_z=.005):
    """Bake camera-relative drawing placement into ordinary transform actions."""
    sc=d.scene;root=d.root;root.rotation_mode='QUATERNION';records=[]
    def sample(frame):
        if frame<=anchors[0][0]:return anchors[0][1]
        if frame>=anchors[-1][0]:return anchors[-1][1]
        for a,b in zip(anchors,anchors[1:]):
            if a[0]<=frame<=b[0]:
                t=(frame-a[0])/(b[0]-a[0]);return [a[1][i]+t*(b[1][i]-a[1][i])for i in range(2)]
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update();anchor=sample(f)
        depth=ground_depth(sc,anchor,ground_z)
        vv=sc.camera.data.view_frame(scene=sc);unit=2*max(abs(v.y/v.z)for v in vv)*depth/960
        root.matrix_world=sc.camera.matrix_world@Matrix.Translation((0,0,-depth))@Matrix.Scale(unit/d.unit,4)
        for prop in ['location','rotation_quaternion','scale']:root.keyframe_insert(data_path=prop,frame=f)
        records.append({'frame':f,'sole_canvas':anchor,'depth_m':depth})
    for fc in root.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    root['placement_method']='Native baked transforms; camera-relative canvas plus own ground-ray sole anchor'
    return records


def contact_palm_layer(hero,friend):
    """Bake the near clasp drawing onto a shared depth layer in camera space.

    This is explicit 2.5D drawing layer order, not a claim that flat actor
    boards form volumetric anatomical contact. Screen anchors are unchanged.
    """
    sc=hero.scene;group=hero.groups['contact palm'];group.rotation_mode='QUATERNION'
    for f in range(589,600):
        sc.frame_set(f);bpy.context.view_layer.update();t=min(1,(f-589)/9)
        xy=(304,455) if f==599 else (286+11*t,438+8*t);cam_inv=sc.camera.matrix_world.inverted()
        depth=min(-(cam_inv@d.root.matrix_world.translation).z for d in [hero,friend])-.02
        vv=sc.camera.data.view_frame(scene=sc);unit=2*max(abs(v.y/v.z)for v in vv)*depth/960
        world=sc.camera.matrix_world@Matrix.Translation(((xy[0]-270)*unit,(480-xy[1])*unit,-depth))@Matrix.Scale(unit/hero.unit,4)
        group.matrix_world=world
        for prop in ['location','rotation_quaternion','scale']:group.keyframe_insert(data_path=prop,frame=f)
    for fc in group.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    group['depth_layer_purpose']='Near pink palm appears in front of tan wrist at same measured screen contact; explicitly layered 2.5D'


def highfive_582_599(scene,ground_z=.005):
    from highfive_final_step import (install_final_step599,hold_final_boundary,
                                     FINAL_HERO_SOLE,FINAL_FRIEND_SOLE)
    scene.frame_set(588);bpy.context.view_layer.update()
    hero=hero_profile588(scene,ground_depth(scene,[155,692.5],ground_z))
    friend=friend_profile588(scene,ground_depth(scene,[350,720],ground_z))
    for d in [hero,friend]:constant_visibility(d.layers,[(581,False),(582,True),(599,True),(600,False)])

    # Torso/head advance is distinct from arm deformation; neck bridges follow
    # both endpoints, so the head never disconnects when the shoulders lean.
    part_keys(hero,'torso',(61,0),(68,4))
    part_keys(hero,'profile head',(70,-2),(80,2),contact_scale=(1,1.04),recoil_scale=(1,1.1))
    group_curve_keys(hero,'neck',bands([(431,70,-2.4),(455,61,0)]),bands([(431,80,1),(455,68,4)]))
    group_curve_keys(hero,'hood',offset(61,0),offset(68,4))
    group_curve_keys(hero,'far lowered arm',bands([(464,61,0),(530,38,15)]),bands([(464,68,4),(530,43,17)]))

    near598='M 299 451 L 283 439 C 272 452 257 468 245 479 C 235 468 226 455 217 452 L 213 475 C 220 489 238 505 250 499 C 266 489 286 467 299 451 Z'
    def near_contact(x,y):
        t=max(0,min(1,(x-215)/84));return x-7-4*t,y-4-4*t
    near589=transform_path(near598,near_contact)
    for name in ['wind-up bent sleeve','wind-up final ink']:
        family_keys(hero,name,contact_path=near589,recoil_path=near598)
    # Shade is an authored strip bounded by the same sleeve, not an offset mesh.
    shadow598='M 297 450 L 292 446 L 250 488 C 239 493 226 482 217 466 L 214 474 C 221 489 239 502 250 497 Z'
    shadow589=transform_path(shadow598,near_contact)
    family_keys(hero,'wind-up sleeve shadow',contact_path=shadow589,recoil_path=shadow598)
    constant_visibility(curve_family(hero,'hand cocked by own head')+curve_family(hero,'raised finger fold'),[(581,False),(582,True),(588,True),(589,False),(600,False)])

    # The one-frame snap changes the drawn hand view. Finger contours are
    # authored for the clasp; the existing wind-up hand is not rigidly spun.
    before=len(hero.layers)
    palm='M 285 444 C 287 440 291 437 294 438 L 298 441 C 299 437 302 438 304 442 L 308 445 C 311 447 311 450 309 452 L 305 457 C 303 459 300 459 297 456 L 288 450 Z'
    hero.shape('contact clasp palm',palm,'skin',33,'contact palm',(297,446),1.5)
    hero.stroke('contact index fold','M 291 441 C 295 442 298 445 301 447',34,.75,'contact palm',(297,446))
    hero.stroke('contact middle fold','M 288 445 L 297 451',34,.65,'contact palm',(297,446))
    constant_visibility(hero.layers[before:],[(581,False),(588,False),(589,True),(599,True),(600,False)])
    part_keys(hero,'contact palm',(-11,-8),(0,0))

    for name in ['far trouser leg','far trouser light','far white shoe inferred behind bench']:
        family_keys(hero,name,bands([(550,61,0),(615,29,-6),(670,0,-7)]),bands([(550,68,4),(620,60,4),(670,66,2)]))
    for name in ['bent near trouser leg','bent knee light','near white shoe inferred behind bench']:
        family_keys(hero,name,bands([(550,61,0),(610,35,-3),(670,33,-5)]),bands([(550,68,4),(610,48,0),(670,44,11)]))

    part_keys(friend,'profile head',(-26,0),(-30,0),contact_scale=(1,1.07),recoil_scale=(1,1.16))
    def torso589(x,y):return 387+(x-387)*1.26-9,y+4
    def torso598(x,y):return 387+(x-387)*1.35-12,y+6
    group_curve_keys(friend,'torso',torso589,torso598)
    group_curve_keys(friend,'polo collar',torso589,torso598)
    group_curve_keys(friend,'neck',bands([(434,-26,-.28),(452,-9,4)]),bands([(434,-30,-.64),(452,-12,6)]))
    family_keys(friend,'near polo short sleeve',torso589,torso598)
    for name in ['relaxed forearm and curved fingers','relaxed finger division']:
        family_keys(friend,name,bands([(475,-2,4),(520,18,24)]),bands([(475,-4,6),(520,22,28)]))

    far598='M 343 482 L 329 478 L 316 462 C 313 458 309 456 305 453 L 291 446 C 288 445 287 441 290 440 C 296 438 304 443 310 447 C 316 450 320 454 322 458 L 344 469 Z'
    def far_contact(x,y):
        t=max(0,min(1,(344-x)/56));return x+5-16*t,y-2-6*t
    far589=transform_path(far598,far_contact)
    family_keys(friend,'extended far arm and hand',contact_path=far589,recoil_path=far598)
    # Existing far finger marks are wind-up-only; new fold marks accompany the
    # contact hand on the same native action and layer order.
    constant_visibility(curve_family(friend,'far finger contour one')+curve_family(friend,'far finger contour two'),[(581,False),(582,True),(588,True),(589,False),(600,False)])
    before=len(friend.layers)
    friend.stroke('contact far finger crease','M 293 441 C 299 442 304 447 308 450',31,.65,'contact fingers',(297,446))
    constant_visibility(friend.layers[before:],[(581,False),(588,False),(589,True),(599,True),(600,False)])
    part_keys(friend,'contact fingers',(-11,-8),(0,0))

    for name in ['far trouser leg','far shoe']:
        family_keys(friend,name,bands([(550,-14,4),(620,-34,-1),(690,-48,1)]),bands([(550,-20,6),(620,-46,0),(690,-63,7)]))
    for name in ['near trouser leg with soft knee','near knee and shin light','near broad white sneaker','sneaker upper highlight']:
        family_keys(friend,name,bands([(550,-14,4),(620,-10,0),(690,0,4)]),bands([(550,-21,6),(620,-18,1),(690,5,9)]))

    install_final_step599(hero,friend)
    records={}
    records['hero']=bind_camera_and_sole(hero,[(582,[155,692.5]),(588,[155,692.5]),(589,[234,686]),(598,[246,699]),(599,list(FINAL_HERO_SOLE))],range(582,600),ground_z)
    records['friend']=bind_camera_and_sole(friend,[(582,[350,720]),(588,[350,720]),(589,[350,724]),(598,[354,729]),(599,list(FINAL_FRIEND_SOLE))],range(582,600),ground_z)
    contact_palm_layer(hero,friend)
    hold_final_boundary([hero.root,friend.root,hero.groups['contact palm']])
    for d in [hero,friend]:
        d.root['probe_only']=False
        d.root['animation_coverage']='582–599 only; native transform, visibility and Bézier shape-key actions'
        d.root['contact_frame']=589;d.root['recoil_frame']=598
        d.root['reference_inference']='589 body under impact partially inferred; 588,598 and599 directly observed.599 is an independently authored final inward step. No impact effect used in validation render.'
        d.root['authored_layer_count']=len(d.layers)
    scene.frame_set(588);bpy.context.view_layer.update()
    return [hero,friend],records
