"""Batch native primitive construction without repeated scene operators.

New production families opt in explicitly. Existing scenes retain their old
constructor. Dimensions, subdivision counts, shading and bevel modifiers stay
as authored; licensed imported geometry is not replaced or altered here.
"""
from __future__ import annotations
import math
from contextlib import contextmanager


def _object(name, vertices, faces, location, mat, smooth=False):
    import bpy
    data=bpy.data.meshes.new(name);data.from_pydata(vertices,[],faces);data.update()
    obj=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(obj);obj.location=location
    data.materials.append(mat)
    for face in data.polygons:face.use_smooth=smooth
    obj['v02_direct_native_mesh_constructor']='R01'
    return obj


def cube(name,location,scale,mat,bevel=0):
    points=[(x*scale[0]/2,y*scale[1]/2,z*scale[2]/2) for x,y,z in
            [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
    faces=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    obj=_object(name,points,faces,location,mat)
    if bevel:
        modifier=obj.modifiers.new('Native edge radius','BEVEL');modifier.width=bevel;modifier.segments=3
        obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj


def cylinder(name,location,radius,depth,mat,axis=(0,0,1),vertices=48):
    from mathutils import Vector
    points=[(radius*math.cos(2*math.pi*i/vertices),radius*math.sin(2*math.pi*i/vertices),z) for z in [-depth/2,depth/2] for i in range(vertices)]
    faces=[tuple(reversed(range(vertices))),tuple(range(vertices,2*vertices))]
    faces += [(i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices) for i in range(vertices)]
    obj=_object(name,points,faces,location,mat,True);obj.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return obj


def torus(name,location,radius,thickness,mat,axis=(0,0,1)):
    from mathutils import Vector
    n,m=64,12;points=[]
    for i in range(n):
        a=2*math.pi*i/n
        for j in range(m):
            b=2*math.pi*j/m;r=radius+thickness*math.cos(b)
            points.append((r*math.cos(a),r*math.sin(a),thickness*math.sin(b)))
    faces=[(i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m) for i in range(n) for j in range(m)]
    obj=_object(name,points,faces,location,mat,True);obj.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return obj


@contextmanager
def direct_primitives():
    import canary_geometry as native
    previous={name:getattr(native,name) for name in ['cube','cylinder','torus']}
    try:
        for name in previous:setattr(native,name,globals()[name])
        yield
    finally:
        for name,value in previous.items():setattr(native,name,value)


def apply_native_geometry(config):
    import bpy
    import canary_geometry as native
    with direct_primitives():
        receipts=native.apply_native_geometry(config)
    bpy.context.view_layer.update()
    receipts.append({'construction':'DIRECT_NATIVE_MESH_API_R01',
                     'nominal_primitive_dimensions_and_subdivision_counts_preserved':True,
                     'licensed_imported_geometry_changed_by_constructor':False,
                     'native_visual_pass':False})
    return receipts
