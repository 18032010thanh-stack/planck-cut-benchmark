"""Native fruit-to-cell cap domain; curved skin/achenes remain original meshes."""
import math
from mathutils import Vector

def prepare_juice_cap(mesh, material, planes):
    if not mesh.vertices:return
    # Reference box after the source's fifth cut, before the grazing sixth
    # cut. This stable field survives all later bmesh caps and old fragments.
    low=Vector((planes[4],planes[0],-1.0034684837))
    high=Vector((planes[1],planes[3],planes[2]))
    middle=(low+high)*.5;extent=high-low
    # Source180's tip meets its top plane; source240 retains a raised curved
    # lower-right edge. Remap the authored fruit's existing skin/seed vertices
    # into that measured parabolic segment, keeping top and cut planes flat.
    # The original strawberry_rest_position and seed_halo remain untouched.
    for vertex in mesh.vertices:
        x,y,z=vertex.co
        if z>=high.z:continue
        c=max(-1.,min(1.,(.10-y)/1.30));radius=1.04*math.sqrt(max(0.,1-c*c))*(.93+.25*c)
        natural_floor=-math.sqrt(max(.0001,radius*radius-x*x))
        if natural_floor>=high.z-.0001:continue
        u=max(0.,min(.999,(y-low.y)/extent.y))
        measured_floor=low.z+extent.z*u*u
        relative=max(0.,min(1.03,(high.z-z)/(high.z-natural_floor)))
        vertex.co.z=high.z-relative*(high.z-measured_floor)

    names=('source_object','source_generated','cell_material_position')
    for name in names:
        if not mesh.attributes.get(name):mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
    values={name:[] for name in names}
    for vertex in mesh.vertices:
        generated=Vector(tuple((vertex.co[i]-low[i])/max(extent[i],1e-8) for i in range(3)))
        values['source_generated'].extend(generated)
        values['source_object'].extend(generated*2-Vector((1,1,1)))
        values['cell_material_position'].extend(Vector((0,-3,0))+generated*4)
    for name in names:mesh.attributes[name].data.foreach_set('vector',values[name])
    while len(mesh.materials)<2:mesh.materials.append(material)
    mesh.materials[1]=material
