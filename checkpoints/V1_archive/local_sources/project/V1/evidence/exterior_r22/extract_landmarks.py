import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path('/workspace/scratch/2a63329d9da4');OUT=ROOT/'project/V1/evidence/exterior_r22'
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'project/V1/evidence/roof_r21/attempt1/DREAM_HOUSE_V1.blend'),use_scripts=False,load_ui=False)
s=bpy.context.scene

def desc(ob):
 out=[]
 for child in ob.children:out.append(child);out+=desc(child)
 return out

def points(ob,root):
 ps=[];inverse=root.matrix_world.inverted()
 for child in desc(ob):
  if child.type not in {'MESH','CURVE'} or child.hide_render or max(abs(x)for x in child.matrix_world.to_scale())<.005:continue
  ps.extend([list(inverse@child.matrix_world@Vector(p))for p in child.bound_box])
 return ps
report={}
for f,actors in [(423,['HERO_AT_DOOR_BACK','FRIEND_AT_DOOR']),(439,['HERO_AT_DOOR'])]:
 s.frame_set(f);bpy.context.view_layer.update();row={'camera_world':[list(r)for r in s.camera.matrix_world],'lens':s.camera.data.lens,'actors':{}}
 for name in actors:
  root=s.objects[name];head=s.objects[name+' head'];hands=[s.objects[name+f' hand {side}']for side in[-1,1]]
  row['actors'][name]={'root_location':list(root.location),'root_rotation':list(root.rotation_euler),'root_scale':list(root.scale),'all_points':points(root,root),'head_points':points(head,root),'hands':[list(root.matrix_world.inverted()@h.matrix_world@Vector((0,0,-.06)))for h in hands]}
 report[str(f)]=row
(OUT/'SCENE_LANDMARKS.json').write_text(json.dumps(report))
print({f:{'camera':r['camera_world'],'lens':r['lens'],'actor_points':{name:len(a['all_points'])for name,a in r['actors'].items()}} for f,r in report.items()})
