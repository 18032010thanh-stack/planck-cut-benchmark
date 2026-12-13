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
    natural_floor=-math.sqrt(max(.0001,radius*radius-x*x))
    if natural_floor>=high-.0001:return point.copy()
    u=max(0.,min(.999,(y-LEGACY_PLANES[0])/(LEGACY_PLANES[3]-LEGACY_PLANES[0])))
    floor=PRE_SIXTH_FLOOR+(high-PRE_SIXTH_FLOOR)*_juice_floor(u)
    relative=max(0.,min(1.03,(high-z)/(high-natural_floor)))
    return Vector((x,y,high-relative*(high-floor)))

def prepare_profile(mesh,material,count,frame):
    """Author the current canonical profile and cap field before native clips.

    Material calibration and geometry deformation are deliberately separate.
    Count3 gets the pale upper pith and thin longitudinal strands without the
    late floor warp. The stable cap field blends continuously with the loft.
    """
    if not mesh.vertices or count<3:return
    calibrate_juice_material(material)
    w=profile_weight(frame)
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
