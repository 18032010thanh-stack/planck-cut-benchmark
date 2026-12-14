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
# R27: source-connected orange silhouette measured by its enclosing circle.
# Round, coherent contour through S2134/W2179; beyond this, the interior
# becomes a volume and the same circle fit no longer has a reliable contour.
# Keep the calibrated physical sphere through the next cut rather than
# returning prematurely to the generic native trajectory at S2124/W2169.
LOWER_TAIL={
 'strawberry':((2120,304,770,394),(2121,300,768,399),
 (2122,297,767,406),(2123,300,768,412),(2124,307,777,423),
 (2125,320,785,433),(2126,334,800,444),(2127,350,814,456),
 (2128,367,828,468),(2129,382,841,480),(2130,396,850,493),
 (2131,400,858,499),(2132,402,858,507),(2133,400,857,514),
 (2134,398,856,520),(2135,397,855,526)),
 'watermelon':((2165,304,769,393),(2166,301,766,399),
 (2167,298,764,406),(2168,301,768,413),(2169,310,776,423),
 (2170,323,788,434),(2171,339,801,446),(2172,355,818,460),
 (2173,372,832,472),(2174,382,845,488),(2175,395,854,494),
 (2176,399,860,505),(2177,399,858,510),(2178,396,858,515),
 (2179,395,857,521),(2180,392,856,526))}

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
    normal=tuple(curve_value(tuple((row[0],row[c]) for row in keys),t) for c in cols)
    if role=='lower':
        tail=LOWER_TAIL[film]
        if frame>=tail[0][0]-3:
            t2=max(tail[0][0],min(tail[-1][0],frame))
            fitted=tuple(curve_value(tuple((row[0],row[c]) for row in tail),t2) for c in (1,2,3))
            q=ease((frame-tail[0][0]+3)/3.)
            return tuple(a+(b-a)*q for a,b in zip(normal,fitted))
    return normal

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
        if not candidates or (role=='upper' and frame>end):continue
        ob=next((o for o in active if o.get('secondary_nucleon') or o.get('micro_role')=='single_nucleon'),candidates[0])
        weight=ease((frame-(start-4))/4.)
        if role=='lower':
            tail_end=LOWER_TAIL[film][-1][0]
            weight*=1.-ease((frame-tail_end)/max(1.,TERMINAL[film]-tail_end))
        _fit(ob,shot.cam,_anchor(film,frame,role),weight)
        if role=='upper' and weight>=.99:
            for duplicate in candidates:
                if duplicate==ob:continue
                _remember(duplicate);duplicate.hide_render=True
