"""Offline authored cloth bake. Output is editable mesh, never a rendered image."""
import bpy,math,json,time,hashlib,random
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;OUT=HERE/'derived_assets';OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.render.fps=24;S.frame_start=1;S.frame_end=52
def collider(name,loc,scale,bevel):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        m=o.modifiers.new('rounded mattress corners','BEVEL');m.width=bevel;m.segments=4;bpy.ops.object.modifier_apply(modifier=m.name)
    o.modifiers.new('cloth collision','COLLISION');o.collision.thickness_outer=.006;o.collision.cloth_friction=8;return o
collider('cloth bake mattress',(0,0,.19),(1.60,2.02,.24),.065)
collider('cloth bake black platform',(0,0,.04),(1.98,2.25,.08),.015)
collider('cloth bake ground',(0,0,-.04),(200,200,.08),0)
nx,ny=66,64;verts=[];faces=[]
for j in range(ny+1):
    q=j/ny;y=-1.12+1.91*q
    for i in range(nx+1):
        x=-1.045+2.09*i/nx
        # Irregular initial slack, turned back at the top; physical gravity and
        # collisions determine the baked folds instead of a periodic final shape.
        z=.51+.035*math.sin(x*7+y*3)+.018*math.sin(x*17-y*11)
        if q>.84:
            a=(q-.84)/.16*math.pi*.84;y=.484+.09*math.sin(a);z+=.10*(1-math.cos(a))
        verts.append((x*(1-.045*q),y,z))
for j in range(ny):
    for i in range(nx):a=j*(nx+1)+i;faces.append((a,a+1,a+nx+2,a+nx+1))
me=bpy.data.meshes.new('authored duvet simulation mesh');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new('V3_PHYSICS_DUVET',me);S.collection.objects.link(o)
for p in me.polygons:p.use_smooth=True
cloth=o.modifiers.new('authored quilt physics','CLOTH');c=cloth.settings;c.quality=7;c.mass=.34;c.air_damping=4;c.tension_stiffness=18;c.compression_stiffness=18;c.shear_stiffness=6;c.bending_stiffness=.6
cc=cloth.collision_settings;cc.use_collision=True;cc.distance_min=.008;cc.collision_quality=4;cc.use_self_collision=True;cc.self_distance_min=.012;cc.self_friction=10
cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=52
# Two very soft gathering pins hold the top under the pillows while most of
# the quilt remains unconstrained; there is no body/actor constraint involved.
vg=o.vertex_groups.new(name='two soft tucked points')
for j in range(ny-2,ny+1):
    for i in range(nx+1):
        if abs(abs(verts[j*(nx+1)+i][0])-.54)<.065:vg.add([j*(nx+1)+i],.25,'REPLACE')
c.vertex_group_mass=vg.name;c.pin_stiffness=.4
t=time.time()
for f in range(1,53):
    S.frame_set(f);bpy.context.view_layer.update();o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    if f%10==0:print('CLOTH_BAKE_PROGRESS',f,round(time.time()-t,2),flush=True)
dg=bpy.context.evaluated_depsgraph_get();evaluated=o.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(evaluated);data=np.array([v.co[:]for v in mesh.vertices],dtype=np.float32);quads=np.array([list(p.vertices)for p in mesh.polygons],dtype=np.int32)
np.savez_compressed(OUT/'bed_duvet_simulation_v4.npz',vertices=data,faces=quads)
for mod in list(o.modifiers):o.modifiers.remove(mod)
o.data=mesh;o['source_asset']='INTERIOR_V4_AUTHORED_CLOTH_SIMULATION';o['simulation_frames']=52;o['derivation']='Authored cloth surface physically settled against rounded bed and platform, then baked to editable mesh.'
for other in list(bpy.data.objects):
    if other!=o:bpy.data.objects.remove(other,do_unlink=True)
txt=bpy.data.texts.new('BAKE_SOURCE.py');txt.write(Path(__file__).read_text());bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'BED_DUVET_SIMULATION_V4.blend'))
file=OUT/'bed_duvet_simulation_v4.npz';receipt={'source_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'mesh_cache_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'bytes':file.stat().st_size,'simulation_seconds':time.time()-t,'frames':52,'vertices':len(data),'quads':len(quads),'bounds':[data.min(0).tolist(),data.max(0).tolist()],'scope':'Authored offline simulation geometry; no reference image pixels.'};(OUT/'BED_DUVET_SIMULATION_V4_RECEIPT.json').write_text(json.dumps(receipt,indent=2));print('CLOTH_BAKE_DONE',receipt,flush=True)
