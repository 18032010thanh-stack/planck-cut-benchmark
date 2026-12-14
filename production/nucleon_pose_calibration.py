"""R25 native nucleon trajectory calibration from recovered source MP4s.

Sparse circle landmarks are measured in 1080x1920 reference frames. They
constrain real Blender sphere meshes through the existing camera; no reference
image, texture, overlay or video playback is used. Existing owner topology,
cage motion, clock and volume handoff are retained. Keep the native depth
and bound the physical radius correction. Restore all local transforms before
history capture so fresh and sequential frames use identical source geometry.
"""
from steel_knife_controller import curve_value

# Each row: frame, upper center x/y, upper diameter, lower center x/y,
# lower diameter. Source indices are zero based. Partially occluded diameter
# is estimated from the preceding visible contour (not the clipped HUD mask).
KEYS={
'strawberry':(
 (2072,407,1069,213,433,1240,205),
 (2073,396,1062,217,421,1235,208),
 (2080,258,959,222,290,1140,211),
 (2090,206,926,256,247,1134,242),
 (2091,202,856,261,239,1111,244),
 (2092,202,802,265,234,1075,252),
 (2098,218,468,282,188,861,285),
 (2104,265,388,272,159,853,311),
 (2107,306,362,262,162,845,323),
 (2108,331,354,264,176,838,325),
 (2109,360,355,264,198,829,330),
 (2112,449,353,256,276,801,343),
 (2113,471,349,253,297,793,346),
 (2114,489,348,250,312,786,350),
 (2116,520,340,246,317,779,359),
 (2120,560,320,240,304,768,380),
 (2124,600,300,230,309,775,374)),
'watermelon':(
 (2119,399,1066,215,425,1240,206),
 (2120,385,1055,213,411,1230,204),
 (2125,277,971,220,309,1151,207),
 (2136,205,924,256,246,1132,243),
 (2137,203,855,264,240,1107,246),
 (2138,204,802,267,233,1070,253),
 (2144,228,480,287,187,858,285),
 (2150,284,413,282,155,849,312),
 (2152,315,398,279,156,846,318),
 (2153,343,392,276,172,839,327),
 (2154,374,384,274,191,831,329),
 (2157,473,369,262,271,802,342),
 (2158,501,368,255,293,793,345),
 (2159,524,369,251,310,786,349),
 (2161,560,350,245,318,778,358),
 (2165,600,330,240,304,762,378),
 (2169,640,310,230,311,780,374))}
EXIT={'strawberry':2115,'watermelon':2160}
TERMINAL={'strawberry':2140,'watermelon':2184}

def ease(x):
    x=max(0.,min(1.,float(x)));return x*x*(3.-2.*x)

def restore(shot):
    for ob in shot.slices+shot.ghost_slices:
        if 'r25_pose_location' not in ob:continue
        ob.location=tuple(ob['r25_pose_location'])
        ob.scale=tuple(ob['r25_pose_scale'])
        ob.hide_render=bool(ob['r25_pose_hidden'])
        for k in ('r25_pose_location','r25_pose_scale','r25_pose_hidden'):
            del ob[k]

def _remember(ob):
    if 'r25_pose_location' not in ob:
        ob['r25_pose_location']=tuple(ob.location)
        ob['r25_pose_scale']=tuple(ob.scale)
        ob['r25_pose_hidden']=bool(ob.hide_render)

def _role(ob):
    if ob.get('secondary_nucleon'):return 'upper'
    if ob.get('micro_role')=='single_nucleon':return 'lower'
    if ob.get('micro_role')=='nucleon':
        if '_NUCLEON_05' in ob.name:return 'lower'
        if '_NUCLEON_07' in ob.name:return 'upper'
    return None

def _anchor(film,frame,role):
    keys=KEYS[film];t=max(keys[0][0],min(keys[-1][0],frame))
    cols=(1,2,3) if role=='upper' else (4,5,6)
    return tuple(curve_value(tuple((row[0],row[c]) for row in keys),t) for c in cols)

def _fit(ob,cam,target,weight):
    from mathutils import Vector,Matrix
    if not ob.parent or not ob.data.vertices or weight<=0.:return
    root=ob.parent
    parent=Matrix.LocRotScale(root.location,root.rotation_euler.to_quaternion(),root.scale)
    lo=Vector(tuple(min(v.co[i] for v in ob.data.vertices) for i in range(3)))
    hi=Vector(tuple(max(v.co[i] for v in ob.data.vertices) for i in range(3)))
    ctr=(lo+hi)*.5
    local=Matrix.LocRotScale(ob.location,ob.rotation_euler.to_quaternion(),ob.scale)
    world=parent@local@ctr
    rot=cam.rotation_euler.to_matrix()
    depth=-(rot.transposed()@(world-cam.location)).z
    if depth<=.25:return
    focal=1080.*cam.data.lens/cam.data.sensor_width
    diameter=sum(hi-lo)/3.*sum(root.scale)/3.*sum(ob.scale)/3.
    if diameter<=1e-6:return
    x,y,px=target
    factor=max(.55,min(1.75,px*depth/(focal*diameter)))
    dst=cam.location+rot@Vector(((x-540.)*depth/focal,(960.-y)*depth/focal,-depth))
    target_local=parent.inverted()@dst
    current=local@ctr
    scale=ob.scale.lerp(ob.scale*factor,weight)
    center=current.lerp(target_local,weight)
    _remember(ob)
    ob.scale=scale
    ob.location=center-ob.rotation_euler.to_matrix()@Vector(tuple(ctr[i]*scale[i] for i in range(3)))

def apply(shot,stage,count,frame):
    if stage!='proton':return
    film=shot.film;keys=KEYS[film];start=keys[0][0];end=keys[-1][0];leave=EXIT[film]
    if frame<start-4 or frame>TERMINAL[film]:return
    for role in ('lower','upper'):
        active=[o for o in shot.slices if _role(o)==role]
        history=[o for o in shot.ghost_slices if _role(o)==role]
        # Only one bright selected sphere per identity. Other nucleons in
        # the rejected cluster retain their independent owners and shading.
        candidates=active+history
        if role=='upper' and frame>=leave:
            for ob in candidates:
                _remember(ob);ob.hide_render=True
            continue
        if frame>end or not candidates:continue
        ob=next((o for o in active if o.get('secondary_nucleon') or o.get('micro_role')=='single_nucleon'),candidates[0])
        weight=ease((frame-(start-4))/4.)
        if role=='lower':weight*=1.-ease((frame-(end-8))/8.)
        _fit(ob,shot.cam,_anchor(film,frame,role),weight)
        if role=='upper' and weight>=.99:
            for duplicate in candidates:
                if duplicate==ob:continue
                _remember(duplicate);duplicate.hide_render=True
