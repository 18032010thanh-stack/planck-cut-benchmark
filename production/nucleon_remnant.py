"""R26: native fragment nucleons and measured pastel-to-warm surface transition.

Source evidence: lower selected circle RGB medians measured on original MP4
frames, and two distinct departing orange particle silhouettes. Fragment
ownership is a reconstruction hypothesis (Z then Y); test actual Cycles
frames before acceptance. Each object is a closed native mesh, attached to
an existing physical discard parent; no reference raster or camera plane.
The optical anchors constrain 3D placement using the existing camera and
native depth, with bounded sphere diameter adjustments. No new cutter clock.
"""
from steel_knife_controller import curve_value
from nucleon_pose_calibration import _role, _fit, _remember, ease

# Center ROI medians; annulus is measurably darker than the center.
# Do not darken pre-existing nucleus or the terminal volume itself.
COLORS={
 'strawberry':((2103,245,212,193,.0),(2104,246,206,184,.04),
 (2107,241,202,177,.07),(2108,241,200,175,.08),(2112,235,192,165,.09),
 (2114,232,187,159,.10),(2115,230,185,156,.12),(2116,228,181,153,.14),
 (2120,217,171,137,.19),(2123,208,158,123,.24),(2124,203,156,121,.26),
 (2125,200,152,117,.27),(2126,196,148,114,.28),(2127,192,144,109,.29),
 (2128,187,138,105,.30),(2129,181,133,101,.31),(2130,175,128,96,.32),
 (2131,170,123,92,.33),(2132,163,118,92,.34),(2133,158,114,90,.35),
 (2134,152,109,86,.36),(2135,147,106,83,.37)),
 'watermelon':((2149,245,212,193,.0),(2150,245,203,183,.04),
 (2152,242,199,177,.06),(2153,241,197,175,.08),(2154,240,196,174,.08),
 (2158,235,189,164,.10),(2159,234,188,161,.12),(2160,231,184,157,.13),
 (2161,229,182,153,.14),(2165,217,170,136,.19),(2168,208,158,125,.24),
 (2169,204,154,122,.26),(2170,200,152,118,.27),(2171,196,146,112,.28),
 (2172,191,141,107,.29),(2173,186,136,104,.30),(2174,182,131,100,.31),
 (2175,175,125,97,.32),(2176,168,120,94,.33),(2177,163,117,91,.34),
 (2178,156,111,89,.35),(2179,150,107,87,.36),(2180,145,104,85,.37))}
# x/y center, apparent diameter, median RGB of visible remnant.
# First/last partly occluded silhouette centers and diameters are estimates
# constrained by the intervening measured components, not invented source pixels.
REMAINS={
 'strawberry':{
  'lower':(129,2107,2115,((2107,355,1400,206,202,132,87),
   (2108,372,1365,205,208,140,98),(2109,396,1290,210,209,140,97),
   (2112,458,1188,210,213,145,105),(2113,473,1161,210,214,147,106),
   (2114,485,1137,211,213,147,106))),
  'right':(130,2108,2128,((2108,749,710,253,197,133,92),
   (2109,777,704,260,194,132,89),(2112,870,677,277,184,120,78),
   (2113,894,668,282,179,115,75),(2114,908,660,288,174,111,71),
   (2115,924,645,292,170,105,68),(2116,935,636,298,165,103,67),
   (2120,965,626,305,143,87,59),(2123,1000,622,313,124,73,51),
   (2124,1015,628,316,116,67,49),(2126,1060,630,318,93,55,40),
   (2127,1090,630,320,70,42,32)))},
 'watermelon':{
  'lower':(138,2152,2160,((2152,340,1510,200,195,125,83),
   (2153,360,1445,204,200,130,86),(2154,398,1380,211,203,132,88),
   (2157,484,1267,218,203,132,89),(2158,507,1243,218,204,134,90),
   (2159,522,1213,218,204,134,92))),
  'right':(139,2153,2172,((2153,740,718,250,196,133,93),
   (2154,768,706,256,195,129,89),(2157,864,682,270,186,120,78),
   (2158,893,672,278,182,115,75),(2159,914,664,284,175,110,71),
   (2160,932,650,288,170,105,68),(2161,943,644,292,165,101,67),
   (2165,974,626,305,146,85,58),(2168,1003,620,313,125,71,52),
   (2169,1018,626,316,117,67,49),(2170,1044,627,318,110,63,47),
   (2171,1080,630,320,74,44,34)))}}

def _interp(rows,frame,cols):
    t=max(rows[0][0],min(rows[-1][0],float(frame)))
    return tuple(curve_value(tuple((r[0],r[c]) for r in rows),t) for c in cols)

def _linear(v):
    q=max(0.,min(255.,float(v)))/255.
    return q/12.92 if q<=.04045 else ((q+.055)/1.055)**2.4

def _color(rgb,edge):
    # Existing native pastel reference is ~245/212/193 sRGB.
    return tuple(max(0.,min(1.,_linear(v)/_linear(b))) for v,b in zip(rgb,(245.,212.,193.)))+(1.-max(0.,min(.55,edge)),)

def restore_colors(shot):
    # All non-volume nucleon objects default to unit color. Explicitly restore
    # per-object overrides before history capture or backward seeks.
    for ob in shot.slices+shot.ghost_slices:
        if 'r26_saved_color' in ob:
            ob.color=tuple(ob['r26_saved_color'])
            del ob['r26_saved_color']

def _set_color(ob,value):
    if 'r26_saved_color' not in ob:ob['r26_saved_color']=tuple(ob.color)
    ob.color=value

def append_remnants(shot,stage,count,iswhole):
    if stage!='proton' or iswhole:return
    specs=[(role,spec) for role,spec in REMAINS[shot.film].items() if spec[0]==count]
    if not specs:return
    import bpy
    from micro_assets import _nucleon_material
    template=next((o for o in shot.slices if o.parent==shot.retain and _role(o)=='lower'),None)
    if template is None:return
    for role,spec in specs:
        # Reuse actual native sphere topology; new remnant has a separate
        # opaque pastel material, not the terminal proton volume shader.
        mesh=template.data.copy()
        mat_name='R26_FRAGMENT_'+shot.film+'_'+role
        mat=bpy.data.materials.get(mat_name)
        if mat is None:mat=_nucleon_material(mat_name,True)
        mesh.materials.clear();mesh.materials.append(mat)
        for poly in mesh.polygons:poly.material_index=0
        ob=bpy.data.objects.new(mat_name+'_OWNER_'+str(count),mesh)
        bpy.context.collection.objects.link(ob)
        ob.parent=shot.discard
        ob['micro_role']='nucleon_remnant'
        ob['r26_remnant_role']=role;ob['r26_remnant_owner']=int(count)
        ob.hide_render=True
        shot.slices.append(ob)

def apply(shot,stage,frame):
    film=shot.film;rows=COLORS[film]
    if stage=='proton' and rows[0][0]<=frame<=rows[-1][0]+7:
        rgb=_interp(rows,frame,(1,2,3))
        edge=_interp(rows,frame,(4,))[0]
        # Measured source remains warm/dark through the next cut. Do not
        # reset to bright pastel before the terminal volume takes over.
        hold=1.-ease((frame-rows[-1][0])/5.)
        wanted=_color(rgb,edge)
        for ob in shot.slices:
            if ob.parent==shot.retain and _role(ob)=='lower':
                _set_color(ob,tuple(1.+hold*(x-1.) for x in wanted))
    for ob in shot.slices+shot.ghost_slices:
        role=ob.get('r26_remnant_role')
        if not role:continue
        _,start,end,keys=REMAINS[film][role]
        _remember(ob)
        if not start<=frame<end or stage!='proton':
            ob.hide_render=True;continue
        target=_interp(keys,frame,(1,2,3))
        rgb=_interp(keys,frame,(4,5,6))
        _fit(ob,shot.cam,target,1.)
        _set_color(ob,_color(rgb,.23 if role=='right' else .18))
        ob.hide_render=False
