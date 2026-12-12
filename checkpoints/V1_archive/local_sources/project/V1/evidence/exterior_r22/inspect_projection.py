import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path('/workspace/scratch/2a63329d9da4');OUT=ROOT/'project/V1/evidence/exterior_r22/attempt1'
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
bpy.ops.wm.open_mainfile(filepath=str(OUT/'DREAM_HOUSE_V1.blend'),use_scripts=False,load_ui=False)
s=bpy.context.scene
roots=['HERO_OUTDOOR','HERO_BACK','HERO_RENOVATE','HERO_RENOVATE_BACK','HERO_AT_DOOR','HERO_AT_DOOR_BACK','FRIEND_AT_DOOR','HERO_FINAL','FRIEND_FINAL']
def desc(ob):
 out=[]
 for c in ob.children:out.append(c);out+=desc(c)
 return out

def bbox(ob):
 ps=[]
 for c in [ob]+desc(ob):
  if c.type not in {'MESH','CURVE'} or c.hide_render or max(abs(x)for x in c.matrix_world.to_scale())<.005:continue
  for co in c.bound_box:
   p=world_to_camera_view(s,s.camera,c.matrix_world@Vector(co))
   if p.z>0:ps.append((float(p.x),1-float(p.y)))
 if not ps:return None
 return {'u_min':min(p[0]for p in ps),'u_max':max(p[0]for p in ps),'v_min':min(p[1]for p in ps),'v_max':max(p[1]for p in ps)}

report={'source_sha256':hashlib.sha256((ROOT/'project/V1/build_repair_r22_candidate.py').read_bytes()).hexdigest(),'actor_mesh_curve_count':sum(o.type in {'MESH','CURVE'}for name in roots for o in desc(s.objects[name])),'frames':{}}
for f in [423,439,588,589,598]:
 s.frame_set(f);bpy.context.view_layer.update();row={'camera_location':list(s.camera.location),'lens':s.camera.data.lens,'actors':{}}
 names=['HERO_AT_DOOR_BACK','FRIEND_AT_DOOR']if f==423 else ['HERO_AT_DOOR']if f==439 else['HERO_FINAL','FRIEND_FINAL']
 for name in names:
  root=s.objects[name];head=s.objects[name+(' side profile'if f>=582 else ' head')]
  row['actors'][name]={'head':bbox(head),'whole':bbox(root),'root_scale':list(root.scale),'root_location':list(root.location)}
 if f==423:row['pillar']=bbox(s.objects['S15 warehouse door reveal'])
 if f==439:row['remote']=bbox(s.objects['handheld shutter remote'])
 if f>=582:
  red=s.objects['HERO_FINAL hand 1'].matrix_world@Vector((0,0,-.06));green=s.objects['FRIEND_FINAL hand -1'].matrix_world@Vector((0,0,-.06))
  row['palm_gap_m']=(red-green).length;row['palms']=[list(red),list(green)]
  for key,slug in [('car','nissan_gtr_r35'),('white_car','honda_nsx_1990'),('bench','weight-bench'),('chair','office-chair')]:
   candidates=[o for o in s.objects if o.get('provenance')==slug and o.location.x>90 and o.location.x<110]
   row[key]=[bbox(o)for o in candidates]
 report['frames'][str(f)]=row
(OUT/'PROJECTED_LANDMARKS.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
