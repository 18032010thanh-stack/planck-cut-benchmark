"""Continuous native fruit geometry into the early cell field.

The source keeps its curved floor through Y13/X14; Z15 removes most of the floor; Y16 removes its last
outer corner. Its tissue caption, camera and shader clocks stay independent.
This module contains no camera settings or reference-image inputs.
"""
from mathutils import Vector

LAST_CURVED_FRUIT_CUT=16

def uses_fruit_geometry(film,stage,count):
    return stage=='fruit' or (film=='strawberry' and stage in ('tissue','cells') and 10<=int(count)<=LAST_CURVED_FRUIT_CUT)

def append_cell_cut_planes(planes,keep_negative):
    """Bisect the fixed source domain rather than the curved skin's AABB."""
    lo=Vector((planes[7],planes[0],planes[5]))
    hi=Vector((planes[4],planes[6],planes[8]))
    initial=(lo.copy(),hi.copy())
    for index in range(9,LAST_CURVED_FRUIT_CUT+1):
        axis=(1,0,2)[index%3]
        plane=(lo[axis]+hi[axis])*.5;planes.append(plane)
        if keep_negative(index,axis):hi[axis]=plane
        else:lo[axis]=plane
    # Include the next X17 plane for the incoming physical blade.
    return initial

def apply_cell_domain_handoff(parent,film,owner_count,age,post9_world_extent):
    """Close the authored fruit's small aspect error before the unit-cell handoff.

    Its existing post9 displayed box is1.9964×2.0400×2.0865 rather than an exact
    unit cell. A smooth, at-most4.15% axis normalization over cuts10–16 makes
    the native six-face remainder exactly join the existing count17 cube.
    The transform is applied around the tabletop contact plane; current and
    history use the same owner clock and freeze the aspect at age1. No
    source0–9 shape, camera, cut sign, source coordinate, or shader is changed.
    """
    if film!='strawberry' or not 10<=int(owner_count)<=LAST_CURVED_FRUIT_CUT:return False
    q=int(owner_count)+max(0.,min(1.,float(age)))
    u=max(0.,min(1.,(q-10.)/7.));w=u*u*(3.-2.*u)
    factor=Vector(tuple((2./float(x))**w for x in post9_world_extent))
    parent.scale=Vector(tuple(parent.scale[i]*factor[i]for i in range(3)))
    p=parent.location.copy()
    parent.location=(p.x*factor.x,p.y*factor.y,-1.074+(p.z+1.074)*factor.z)
    return True

def floor_achene_weight(frame):
    """Carry the one original floor achene into the source X11 retained strip."""
    t=max(0.,min(1.,(float(frame)-305.)/24.))
    return t*t*t*(t*(t*6.-15.)+10.)

def carry_floor_achene(mesh,surface,post9_bounds,frame):
    """Attach the existing underside seed to its continuing native skin.

    This is the original single island surviving Z9. Its Y coordinate and
    native dimensions remain unchanged; moving it into the middle of the
    observed X11 strip preserves the remnant visible beneath Z12. The actual
    Y13 cut then owns/discards it normally. No new seed or screen-space decal
    is created, and its transport is continuous during the preceding Y10.
    """
    weight=floor_achene_weight(frame)
    if weight<=0 or not surface or not mesh.vertices or not mesh.materials:return
    if not mesh.materials[0] or not mesh.materials[0].name.startswith('S_Achenes_'):return
    lo,hi=post9_bounds
    center=sum((v.co for v in mesh.vertices),Vector())/len(mesh.vertices)
    if not all(lo[i]-.0001<=center[i]<=hi[i]+.0001 for i in range(3)):return
    tree=surface[0];old_hit=tree.find_nearest(center)
    if old_hit[0] is None:return
    target_x=lo.x+(hi.x-lo.x)*.75
    hit=tree.ray_cast(Vector((target_x,center.y,lo.z-2.)),Vector((0,0,1)))
    if hit[0] is None or hit[1].z>=-.05:return
    distance=max(0.,(center-old_hit[0]).dot(old_hit[1]))
    destination=hit[0]+hit[1]*distance
    from mathutils import Quaternion
    rotation=Quaternion().slerp(old_hit[1].rotation_difference(hit[1]),weight)
    target=center+(destination-center)*weight
    for vertex in mesh.vertices:vertex.co=target+rotation@(vertex.co-center)
    mesh['R09_ORIGINAL_FLOOR_ACHENE_WEIGHT']=weight
