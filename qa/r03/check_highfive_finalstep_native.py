import sys,json,hashlib,struct,math
from pathlib import Path
from types import SimpleNamespace
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'V2/foundation'))
import build_v3
mode=sys.argv[-1] if sys.argv[-1] in {'before','after'} else 'before'
scene,meta=build_v3.build_shot('S23',SimpleNamespace(samples=1,width=1080,height=1920))
rows=[];details={}
for f in range(582,600):
 scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();parts=[]
 active=sorted([ob for ob in scene.objects if ob.type=='CURVE' and ob.get('authored_curve') and not ob.hide_render],key=lambda ob:ob.name)
 for ob in active:
  ev=ob.evaluated_get(dg);mesh=ev.to_mesh();digest=hashlib.sha256();screen=[];z=[]
  for v in mesh.vertices:
   w=ev.matrix_world@v.co;digest.update(struct.pack('<3d',*(round(q,7) for q in w)))
   if f>=598:
    p=world_to_camera_view(scene,scene.camera,w);screen.append((p.x*540,(1-p.y)*960));z.append(w.z)
  parts.append([ob.name,len(mesh.vertices),digest.hexdigest()])
  if f>=598 and ob.get('shape_role')=='flat authored fill':
   details.setdefault(str(f),[]).append({'name':ob.name,'label':ob.get('shape_label'),'bbox_canvas':[min(p[0] for p in screen),min(p[1] for p in screen),max(p[0] for p in screen),max(p[1] for p in screen)],'min_world_z':min(z)})
  ev.to_mesh_clear()
 rows.append({'frame':f,'visible_curves':len(active),'geometry_sha256':hashlib.sha256(json.dumps(parts,separators=(',',':')).encode()).hexdigest(),'parts':parts})
result={'mode':mode,'rendered':False,'motion_source_sha256':hashlib.sha256((root/'V2/foundation/art_v3/motion.py').read_bytes()).hexdigest(),'rows':rows,'last_frame_bounds':details}
if mode=='after':
 old=json.loads((root/'qa/r03/highfive_finalstep_baseline_native.json').read_text());prior=[{'frame':r['frame'],'equal':r['parts']==o['parts']} for r,o in zip(rows[:17],old['rows'][:17])];result['preservation_582_598']=prior;assert all(r['equal'] for r in prior),prior
 result['frame599_changed']=rows[-1]['geometry_sha256']!=old['rows'][-1]['geometry_sha256'];assert result['frame599_changed']
 for ob in active:
  if ob.get('shape_label','').startswith('final599'):
   for sp in ob.data.splines:
    if ob.get('shape_role')=='flat authored fill':assert sp.use_cyclic_u,ob.name
    for p in sp.bezier_points:assert all(math.isfinite(q) for a in ['co','handle_left','handle_right'] for q in getattr(p,a)),ob.name
path=root/('qa/r03/highfive_finalstep_baseline_native.json' if mode=='before' else 'qa/r03/highfive_finalstep_native.json');path.write_text(json.dumps(result,indent=2)+'\n');print('HIGHFIVE_NATIVE',mode,[(r['frame'],r['visible_curves'],r['geometry_sha256'][:12]) for r in rows]);print('BOUNDS598',[(r['label'],[round(v,2) for v in r['bbox_canvas']]) for r in details['598'] if any(x in r['label'] for x in ['hair','shoe','torso','contact'])]);print('BOUNDS599',[(r['label'],[round(v,2) for v in r['bbox_canvas']]) for r in details['599'] if any(x in r['label'] for x in ['hair','shoe','torso','contact'])])
