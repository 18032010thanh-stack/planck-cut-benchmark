"""Validate shutter-closeup camera crop against actual shell rays, no render."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'V2/foundation'))
from architecture_v3 import build_shell
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;build_shell(exterior=True)
d=bpy.data.cameras.new('R03 S16 camera geometry');o=bpy.data.objects.new(d.name,d)
s.collection.objects.link(o);s.camera=o;d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=22
rows=[]
for name,pos,target in [('R02',(2.05601328,-1.35063249,1.00341310),(-6.90400429,3.08786648,1.13687412)),
                        ('R03_candidate',(1.40,-1.35,1.00341310),(-6.60,4.65,1.13687412))]:
    o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();hits=[]
    for y in (300,540,700):
        for x in (10,50,100,200,300,400,530):
            v=Vector(((x/540-.5)*36*(540/960)/22,(.5-y/960)*36/22,-1)).normalized()
            ray=o.matrix_world.to_3x3()@v
            hit,loc,n,index,ob,mat=s.ray_cast(bpy.context.evaluated_depsgraph_get(),o.location,ray)
            hits.append({'pixel':[x,y],'first_object':ob.name if hit else None,
                         'world':list(loc)if hit else None})
    rows.append({'camera':name,'position':list(pos),'target':list(target),'lens':22,'hits':hits})
out=ROOT/'audit/evidence/r03/S16_CAMERA_RAYS.json'
out.write_text(json.dumps({'status':'ACTUAL_FACADE_RAYS_NOT_VISUAL_PASS','rendered':False,'rows':rows},indent=2)+'\n')
print(json.dumps({'output':str(out),'rows':rows}),flush=True)
