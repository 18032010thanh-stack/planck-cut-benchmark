"""Native particle-level projection receipts and bounded density correction.

All sphere centers remain in their original retained/discarded octants.
The extra mesh attributes are never shader inputs. Projection evidence comes
from the actual baked vertices after topology, parent pose and zoom, and uses
Blender's actual projection rather than a separately assumed camera gauge.
A projected sphere can still be occluded; the receipt does not claim visibility.
"""
import math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import bpy


def _ease(x):
    t=max(0.,min(1.,float(x)))
    return t*t*(3.-2.*t)


def coverage_scale(film,owner,phase,role):
    # Measured source/R15 W1609 blue background:14.45%/30.65%, red
    # 23.43%/16.81%, pale 26.39%/19.77%. A first bounded physical radius
    # correction, not an assertion of exact image coverage. Smoothly
    # fade back before the final carbon sequence; preserve the known focus.
    start=72 if film=='strawberry' else 81
    q=float(owner)-start+max(0.,min(1.,float(phase)))
    w=_ease((q+1.)/2.)*(1.-_ease((q-7.)/2.))
    return 1.+{'atom_C':.13,'atom_O':.22,'atom_H':.16}.get(role,0.)*w


def tag_particle(ob,identity,owner,center,pure):
    data=ob.data;n=len(data.vertices)
    ids=data.attributes.new('r16_particle_id','INT','POINT')
    ids.data.foreach_set('value',np.full(n,identity,dtype=np.int32))
    ob['r16_molecular_owner']=int(owner)
    if not pure:return
    positions=np.empty(n*3,dtype=np.float32)
    data.vertices.foreach_get('co',positions)
    positions=positions.reshape(-1,3)
    c=np.asarray(tuple(center),dtype=np.float32)
    centers=data.attributes.new('r16_rest_center','FLOAT_VECTOR','POINT')
    offsets=data.attributes.new('r16_rest_offset','FLOAT_VECTOR','POINT')
    centers.data.foreach_set('vector',np.tile(c,n))
    offsets.data.foreach_set('vector',(positions-c).reshape(-1))


def update_pure_molecule_sizes(film,frame):
    for ob in film.slices+film.ghost_slices:
        if ob.type!='MESH' or not str(ob.get('micro_role','')).startswith('atom_'):continue
        data=ob.data;centers=data.attributes.get('r16_rest_center');offsets=data.attributes.get('r16_rest_offset')
        if centers is None or offsets is None:continue
        owner=int(ob['r16_molecular_owner'])
        start=film.cut_frames.get(owner,frame);end=film.cut_frames.get(owner+1,start+1)
        phase=max(0.,min(1.,(frame-start)/max(1.,end-start)))
        factor=coverage_scale(film.film,owner,phase,ob.get('micro_role',''))
        # Do not add a tag on the original unmoved spheres before merging.
        if abs(float(ob.get('r16_last_radius',1.))-factor)<1e-7:continue
        n=len(data.vertices)*3;c=np.empty(n,dtype=np.float32);d=np.empty(n,dtype=np.float32)
        centers.data.foreach_get('vector',c);offsets.data.foreach_get('vector',d)
        data.vertices.foreach_set('co',c+d*factor);data.update()
        ob['r16_last_radius']=factor


def project_molecular_particles(film):
    scene=bpy.context.scene;camera=film.cam;inv=camera.matrix_world.inverted()
    basis=camera.matrix_world.to_quaternion()
    right=basis@Vector((1,0,0));up=basis@Vector((0,1,0))
    width=scene.render.resolution_x;height=scene.render.resolution_y
    rows=[]
    def project(p):
        q=world_to_camera_view(scene,camera,p)
        return (float(q.x*width),float((1.-q.y)*height))
    for ob in film.slices+film.ghost_slices:
        if ob.type!='MESH' or ob.hide_render:continue
        data=ob.data;attr=data.attributes.get('r16_particle_id')
        if attr is None:continue
        n=len(data.vertices);ids=np.empty(n,dtype=np.int32)
        attr.data.foreach_get('value',ids)
        points=np.empty(n*3,dtype=np.float32);data.vertices.foreach_get('co',points)
        points=points.reshape(-1,3)
        unique,group=np.unique(ids,return_inverse=True)
        lows=np.full((len(unique),3),np.inf,dtype=np.float32);highs=np.full((len(unique),3),-np.inf,dtype=np.float32)
        np.minimum.at(lows,group,points);np.maximum.at(highs,group,points)
        for identity,lo,hi in zip(unique,lows,highs):
            if int(identity)<=0:continue
            local=Vector(tuple(float(x) for x in (lo+hi)*.5))
            world=ob.matrix_world@local;depth=-(inv@world).z
            if depth<=.015:continue
            radius=float(np.mean((hi-lo)*.5))*abs(float(ob.matrix_world.to_scale().x))
            x,y=project(world);rx=abs(project(world+right*radius)[0]-x);ry=abs(project(world+up*radius)[1]-y)
            if x+rx<0 or y+ry<0 or x-rx>width or y-ry>height:continue
            base=int(identity)%1000-1
            rows.append({'id':int(identity),'cluster':base//24,'atom':base%24,
                         'kind':str(ob.get('micro_role',''))[-1:],
                         'owner':int(ob.get('r16_molecular_owner',-1)),
                         'parent':ob.parent.name if ob.parent else '',
                         'center_px':[round(x,3),round(y,3)],
                         'projected_radius_px':[round(rx,3),round(ry,3)],
                         'camera_depth':round(depth,6),'local_center':list(local),
                         'world_center':list(world),'world_radius':round(radius,7)})
    rows.sort(key=lambda r:(r['camera_depth'],r['parent'],r['id']))
    return {'schema':'planck-native-molecular-projection/1','coordinate_space':'full native image pixels, zero based',
            'projection_scope':'native in-frustum spheres; occlusion not inferred',
            'camera_world_matrix':[list(row) for row in camera.matrix_world],
            'resolution':[width,height],'particles':rows}
