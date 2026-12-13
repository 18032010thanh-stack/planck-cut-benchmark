"""Editable native strawberry quarter-to-flesh profile.

The source's broad early quarter and compact late wedge are different shape
constraints. A C2, absolute-frame loft blend carries a canonical set of cuts
through them. Meshes, cap coordinates, seeds and old fragments all use native
vertices; no source raster or per-frame silhouette mesh is used.
"""
from mathutils import Vector
import math
from strawberry_juice import calibrate_juice_material, _juice_floor

LEGACY_PLANES=(-.11000001430511475,.013838917016983032,-.5065562687847796,
 .3999998984111171,.512941791633966,-1.00344,.1449999362230301,
 .26339034736156464,-.7426326870918274)
PRE_SIXTH_FLOOR=-1.0034684837
CANONICAL_Z3=.20
CANONICAL_Y4=1.00
CANONICAL_Z6=(PRE_SIXTH_FLOOR+CANONICAL_Z3)*.5
# These are editable profile timing controls, independent of the source counter.
BLEND_START_FRAME=150.0
BLEND_END_FRAME=168.0
_Y_SCALE=(CANONICAL_Y4-LEGACY_PLANES[0])/(LEGACY_PLANES[3]-LEGACY_PLANES[0])
_Z_SCALE=(CANONICAL_Z3-CANONICAL_Z6)/(LEGACY_PLANES[2]-LEGACY_PLANES[5])
QUARTER_START_FRAME=108.0
QUARTER_END_FRAME=120.0
PHYSICAL_Z3_AT_CONTACT=-.20
_SCALE=Vector((1.,_Y_SCALE,_Z_SCALE))
_OFFSET=Vector((0.,LEGACY_PLANES[0]*(1-_Y_SCALE),CANONICAL_Z3-_Z_SCALE*LEGACY_PLANES[2]))

def canonical_planes():
    p=list(LEGACY_PLANES)
    p[2]=CANONICAL_Z3;p[3]=CANONICAL_Y4;p[5]=CANONICAL_Z6
    p[6]=_Y_SCALE*LEGACY_PLANES[6]+_OFFSET.y
    p[8]=_Z_SCALE*LEGACY_PLANES[8]+_OFFSET.z
    return p

def profile_weight(frame):
    t=max(0.,min(1.,(float(frame)-BLEND_START_FRAME)/(BLEND_END_FRAME-BLEND_START_FRAME)))
    return t*t*t*(t*(t*6.-15.)+10.)

def quarter_growth(frame):
    t=max(0.,min(1.,(float(frame)-QUARTER_START_FRAME)/(QUARTER_END_FRAME-QUARTER_START_FRAME)))
    return t*t*t*(t*(t*6.-15.)+10.)

def _radial_floor(y):
    c=max(-1.,min(1.,(.10-y)/1.30))
    r=1.04*math.sqrt(max(0.,1-c*c))*(.93+.25*c)
    return r,-math.sqrt(max(.000001,r*r-LEGACY_PLANES[1]**2))

def _grow_quarter(point,inverse=False):
    """Map a contacting negative-Z quarter to the enlarged exposed loft.

    Its upper piece undergoes a rigid translation. The lower skin remains a
    radial profile, with the top cap and prior X/Y cuts kept planar. At contact
    the inverse presentation returns the original whole body exactly.
    """
    x,y,z=point;z0=PHYSICAL_Z3_AT_CONTACT;z1=CANONICAL_Z3
    if inverse:z0,z1=z1,z0
    if z>=z0:return Vector((x,y,z+z1-z0))
    radius,floor=_radial_floor(y)
    if floor>=min(z0,z1)-.0001:return Vector((x,y,z+z1-z0))
    zz=floor+(z-floor)*(z1-floor)/(z0-floor)
    old=radius*radius-z*z;new=radius*radius-zz*zz
    ratio=math.sqrt(new/old) if old>.0004 and new>.0004 else 1.
    return Vector((LEGACY_PLANES[1]+(x-LEGACY_PLANES[1])*ratio,y,zz))

def _presentation(frame):
    w=profile_weight(frame)
    return Vector(tuple(1+w*(s-1) for s in _SCALE)),_OFFSET*w

def display_plane(axis,canonical_value,frame):
    scale,offset=_presentation(frame)
    value=(float(canonical_value)-offset[axis])/scale[axis]
    if axis==2 and float(frame)<QUARTER_END_FRAME and abs(canonical_value-CANONICAL_Z3)<1e-6:
        value=PHYSICAL_Z3_AT_CONTACT+(CANONICAL_Z3-PHYSICAL_Z3_AT_CONTACT)*quarter_growth(frame)
    return value

def present_mesh(mesh,frame):
    scale,offset=_presentation(frame)
    growth=quarter_growth(frame)
    if profile_weight(frame)==0 and growth==1:return
    for vertex in mesh.vertices:
        point=Vector(tuple((vertex.co[i]-offset[i])/scale[i] for i in range(3)))
        vertex.co=_grow_quarter(point,True)*(1-growth)+point*growth if growth<1 else point
    mesh.update()

def _late_floor_point(point):
    """The existing measured late wedge, expressed as a radial/loft floor."""
    x,y,z=point;high=LEGACY_PLANES[2]
    if z>=high:return point.copy()
    c=max(-1.,min(1.,(.10-y)/1.30))
    radius=1.04*math.sqrt(max(0.,1-c*c))*(.93+.25*c)
    # The retained wedge uses the measured lower floor. Across its X5 seam,
    # retain the original radial arc of the departing outer rind. Dividing by
    # each outer vertex's own radial floor would map every skin point (and its
    # original achene) onto a hidden underside, erasing the visible curved
    # surface at162/168. A shared seam denominator keeps that outer arc open
    # while leaving all retained X<=X5 positions exactly unchanged.
    # Preserve a narrow untouched seam band as well: native triangulated
    # edges crossing the cut then interpolate to exactly the old boundary.
    floor_x=min(x,LEGACY_PLANES[4]+.06)
    natural_floor=-math.sqrt(max(.0001,radius*radius-floor_x*floor_x))
    if natural_floor>=high-.0001:return point.copy()
    u=max(0.,min(.999,(y-LEGACY_PLANES[0])/(LEGACY_PLANES[3]-LEGACY_PLANES[0])))
    floor=PRE_SIXTH_FLOOR+(high-PRE_SIXTH_FLOOR)*_juice_floor(u)
    relative=max(0.,min(1.03,(high-z)/(high-natural_floor)))
    return Vector((x,y,high-relative*(high-floor)))

def _carry_outer_achenes(mesh,weight):
    """Carry the authored outer-rind seed islands through the same loft.

    The quarter's longitudinal domain contracts from1.11 to.51 units during
    the loft. Cropping the unmapped source islands discarded most of the
    observed outer seeds. Transport their surface parameters, preserving
    each original island's native shape and identity. Retained-side islands
    and every pre-loft frame remain unchanged.
    """
    if weight<=0 or not mesh.materials or not mesh.materials[0] or not mesh.materials[0].name.startswith('S_Achenes_'):return
    neighbors=[[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;neighbors[a].append(b);neighbors[b].append(a)
    seen=set();low=LEGACY_PLANES[0];seam=LEGACY_PLANES[4]
    ratio=(LEGACY_PLANES[3]-low)/(CANONICAL_Y4-low)
    for index in range(len(mesh.vertices)):
        if index in seen:continue
        todo=[index];seen.add(index);island=[]
        while todo:
            i=todo.pop();island.append(i)
            for j in neighbors[i]:
                if j not in seen:seen.add(j);todo.append(j)
        if len(island)<8:continue
        center=sum((mesh.vertices[i].co for i in island),Vector())/len(island)
        x,y,z=center
        if x<=seam+.05 or not low<y<CANONICAL_Y4 or z>=PHYSICAL_Z3_AT_CONTACT:continue
        old_radius,_=_radial_floor(y)
        new_y=low+(y-low)*(1+weight*(ratio-1))
        new_radius,_=_radial_floor(new_y)
        if min(old_radius,new_radius)<=seam+.02:continue
        phi=math.atan2(z,x)
        old_low=-math.acos(min(1.,seam/old_radius))
        old_high=math.asin(max(-1.,min(1.,PHYSICAL_Z3_AT_CONTACT/old_radius)))
        fraction=max(.025,min(.975,(phi-old_low)/max(.001,old_high-old_low)))
        new_low=-math.acos(min(1.,seam/new_radius))
        new_high=math.asin(max(-1.,min(1.,LEGACY_PLANES[2]/new_radius)))
        target_phi=new_low+(new_high-new_low)*fraction
        angle=phi+(target_phi-phi)*weight
        inset_radius=math.hypot(x,z)*new_radius/old_radius
        destination=Vector((inset_radius*math.cos(angle),new_y,inset_radius*math.sin(angle)))
        def normal(yy,aa):
            r0,_=_radial_floor(yy-.001);r1,_=_radial_floor(yy+.001)
            return Vector((math.cos(aa),-(r1-r0)/.002,math.sin(aa))).normalized()
        rotation=normal(y,phi).rotation_difference(normal(new_y,angle))
        for i in island:mesh.vertices[i].co=destination+rotation@(mesh.vertices[i].co-center)

def make_rind_surface(mesh):
    """Immutable per-prepare native skin surface, before any clipping."""
    from mathutils.bvhtree import BVHTree
    points=[v.co.copy() for v in mesh.vertices]
    bounded=[p.x for p in points if LEGACY_PLANES[0]-1e-5<=p.y<=CANONICAL_Y4+1e-5 and p.z<=CANONICAL_Z3+1e-5]
    return (BVHTree.FromPolygons(points,[tuple(p.vertices) for p in mesh.polygons],
                                all_triangles=False),max(p.x for p in points),max(bounded))

def attach_achenes_to_rind(mesh,surface,count,frame):
    """Attach carried original islands to the exposed outer X rind.

    The source copy's native skin supplies every attachment point and normal.
    The helper is independent of camera, frame evaluation order and render.
    It runs before all normal Boolean cuts, so current/history ownership is
    still assigned by the same authoritative planes.
    """
    w=profile_weight(frame)
    if count<4 or w<=0 or not surface:return
    if not mesh.materials or not mesh.materials[0] or not mesh.materials[0].name.startswith('S_Achenes_'):return
    tree,max_x,rind_limit=surface;neighbors=[[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;neighbors[a].append(b);neighbors[b].append(a)
    seen=set();q=min(1.,w/.15);blend=q*q*(3-2*q)
    for index in range(len(mesh.vertices)):
        if index in seen:continue
        todo=[index];seen.add(index);island=[]
        while todo:
            i=todo.pop();island.append(i)
            for j in neighbors[i]:
                if j not in seen:seen.add(j);todo.append(j)
        if len(island)<8:continue
        center=sum((mesh.vertices[i].co for i in island),Vector())/len(island)
        if center.x<=LEGACY_PLANES[4]+.02 or not LEGACY_PLANES[0]<center.y<CANONICAL_Y4 or center.z>=CANONICAL_Z3-.01:continue
        hit=tree.ray_cast(Vector((max_x+1.,center.y,center.z)),Vector((-1,0,0)))
        if hit[0] is None or hit[0].x<=LEGACY_PLANES[4]+.02 or hit[1].x<=.05:continue
        nearest=tree.find_nearest(center)
        if nearest[0] is None:continue
        destination=hit[0]+hit[1]*.004
        rotation=nearest[1].rotation_difference(hit[1])
        from mathutils import Quaternion
        rotation=Quaternion().slerp(rotation,blend)
        transformed=[center+(destination-center)*blend+rotation@(mesh.vertices[i].co-center) for i in island]
        # A transported seed must not change the fruit's framing bounds.
        excess=max(0.,max(p.x for p in transformed)-rind_limit)
        for i,p in zip(island,transformed):mesh.vertices[i].co=p-Vector((excess,0,0))

def prepare_profile(mesh,material,count,frame):
    """Author the current canonical profile and cap field before native clips.

    Material calibration and geometry deformation are deliberately separate.
    Count3 gets the pale upper pith and thin longitudinal strands without the
    late floor warp. The stable cap field blends continuously with the loft.
    """
    if not mesh.vertices or count<3:return
    calibrate_juice_material(material)
    w=profile_weight(frame)
    if count>=4:_carry_outer_achenes(mesh,w)
    early_low=Vector((LEGACY_PLANES[1],LEGACY_PLANES[0],PRE_SIXTH_FLOOR))
    # Early quarter still spans the full positive-X flesh. Its two strands
    # must not be compressed into the future X5 interval before that cut.
    early_high=Vector((1.0120446681976318,CANONICAL_Y4,CANONICAL_Z3))
    late_low=Vector((LEGACY_PLANES[1],LEGACY_PLANES[0],PRE_SIXTH_FLOOR))
    late_high=Vector((LEGACY_PLANES[4],LEGACY_PLANES[3],LEGACY_PLANES[2]))
    early_extent=early_high-early_low;late_extent=late_high-late_low
    names=('source_object','source_generated','cell_material_position')
    for name in names:
        if not mesh.attributes.get(name):mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
    values={name:[] for name in names}
    for vertex in mesh.vertices:
        authored=vertex.co.copy();natural=_grow_quarter(authored);late=_late_floor_point(authored) if w>0 else authored
        target=Vector(tuple(_SCALE[i]*late[i]+_OFFSET[i] for i in range(3)))
        vertex.co=natural*(1-w)+target*w
        a=Vector(tuple((natural[i]-early_low[i])/early_extent[i] for i in range(3)))
        b=Vector(tuple((late[i]-late_low[i])/late_extent[i] for i in range(3)))
        generated=a*(1-w)+b*w
        values['source_generated'].extend(generated)
        values['source_object'].extend(generated*2-Vector((1,1,1)))
        values['cell_material_position'].extend(Vector((0,-3,0))+generated*4)
    for name in names:mesh.attributes[name].data.foreach_set('vector',values[name])
    early=mesh.attributes.get('strawberry_early_profile_weight') or mesh.attributes.new('strawberry_early_profile_weight','FLOAT','POINT')
    early.data.foreach_set('value',[1-w]*len(mesh.vertices))
    while len(mesh.materials)<2:mesh.materials.append(material)
    mesh.materials[1]=material
    mesh['R07_PROFILE_WEIGHT']=w;mesh['R07_PROFILE_FRAME']=float(frame)
