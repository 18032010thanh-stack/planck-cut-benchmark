"""Read-only Blender re-inspection. Reports contact distances, not an aesthetic score."""
import bpy,sys,json,math,os,csv
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
d=Path(os.getenv('STUDIO','../native5'))
out=Path('stage/checks');out.mkdir(exist_ok=True)
rows=[]
for name in ('S11','S12','S13','S14','S15','S16','S17','S19','S23'):
 bpy.ops.wm.open_mainfile(filepath=str((d/(name+'.blend')).resolve()),load_ui=False,use_scripts=False)
 sc=bpy.context.scene
 actors=[o for o in sc.objects if 'drawing' in o]
 for r in json.load((d/(name+'.json')).open()):
  f=r['frame'];sc.frame_set(f);bpy.context.view_layer.update()
  k=r['target'];obj=sc.objects.get(k)
  def distance(p):
   vals=[]
   for q in [obj,*obj.children_recursive]:
    if q.type!='MESH' or q.hide_render:continue
    ok,x,normal,i=q.closest_point_on_mesh(q.matrix_world.inverted_safe()@p)
    if ok:vals.append((p-q.matrix_world@x).length)
   return min(vals,default=None)
  for i,a in enumerate(r['contact']+([r['tip']] if 'tip' in r else [])):
   p=Vector(a);uv=world_to_camera_view(sc,sc.camera,p)
   v=None;measure='pose anchor'
   if name=='S23':
    v=math.dist(r['contact'][0],r['contact'][1]);measure='hand gap'
   elif 'ash handle' in k or r['action']=='rake vines' and i<2:
    rod=obj if 'ash handle' in k else sc.objects['Astra.%04d.vine rake'%f]
    axis=rod.matrix_world.to_3x3()@Vector((0,0,1))
    v=(p-rod.location).cross(axis.normalized()).length;measure='handle centre'
   elif name=='S16':
    key=sc.objects['Astra.%04d.key'%f];v=(p-key.location).length;measure='button centre'
   elif obj and name in ('S11','S12','S13'):
    v=distance(p);measure='nearest visible mesh'
   if r['action']=='straddle beam':measure='palm centre to beam'
   if v is not None:v=round(v*1000,4)
   rows.append((name,f,r['action'],k,r['support'],i,*[round(x,6) for x in p],round(uv.x*1080,2),round((1-uv.y)*1920,2),round(uv.z,5),measure,v))
 print(name,len(rows),flush=True)
with (out/'contacts.csv').open('w') as fp:
 w=csv.writer(fp);w.writerow('scene frame action target support point X Y Z screenX screenY depth check mm'.split());w.writerows(rows)
print([(r[1],r[2],r[-1]) for r in rows if r[-1] and r[-1]>1 and r[1]<582][:30])
