import sys,json,hashlib,struct,math,importlib.util
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'V2/foundation/art_v3'));sys.path.insert(0,str(root/'V2/foundation'))
mode=sys.argv[-1]
if mode=='before':
 spec=importlib.util.spec_from_file_location('motion',sys.argv[sys.argv.index('--baseline-motion')+1]);m=importlib.util.module_from_spec(spec);sys.modules['motion']=m;spec.loader.exec_module(m)
import build_v3
scene,meta=build_v3.build_shot('S23',SimpleNamespace(samples=1,width=1080,height=1920));rows=[]
for f in (597.775,598.0,598.225):
 scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();parts=[]
 for ob in sorted([ob for ob in scene.objects if ob.type=='CURVE' and ob.get('authored_curve') and not ob.hide_render],key=lambda ob:ob.name):
  ev=ob.evaluated_get(dg);mesh=ev.to_mesh();digest=hashlib.sha256()
  for v in mesh.vertices:
   w=ev.matrix_world@v.co;digest.update(struct.pack('<3d',*(round(q,7) for q in w)))
  parts.append([ob.name,len(mesh.vertices),digest.hexdigest()]);ev.to_mesh_clear()
 rows.append({'frame':f,'visible_curves':len(parts),'geometry_sha256':hashlib.sha256(json.dumps(parts,separators=(',',':')).encode()).hexdigest(),'parts':parts})
result={'mode':mode,'rendered':False,'use_motion_blur':scene.render.use_motion_blur,'motion_blur_shutter':scene.render.motion_blur_shutter,'shutter_samples':rows}
if mode=='after':
 old=json.loads((root/'qa/r03/highfive_finalstep_shutter_baseline.json').read_text());equal=[r['parts']==o['parts'] for r,o in zip(rows,old['shutter_samples'])];assert all(equal),equal;result['preserved_samples']=equal
 scene.frame_set(599);bpy.context.view_layer.update();polygons={};soles=[];heads=[]
 for ob in scene.objects:
  if ob.type=='CURVE' and ob.get('authored_curve') and not ob.hide_render and ob.get('shape_role')=='flat authored fill':
   if ob.get('shape_label','').startswith('final599') or ob.get('shape_label')=='contact clasp palm':
    points=[]
    for sp in ob.data.splines:
     for i,p in enumerate(sp.bezier_points):
      q=sp.bezier_points[(i+1)%len(sp.bezier_points)]
      for co in interpolate_bezier(p.co,p.handle_right,q.handle_left,q.co,17)[:-1]:
       v=world_to_camera_view(scene,scene.camera,ob.matrix_world@co);points.append([v.x*540,(1-v.y)*960])
    polygons[ob.name]=points
  if ob.type=='EMPTY' and 'final_step_primary_sole_canvas' in ob:
   a=ob['final_step_primary_sole_canvas'];u=ob['world_units_per_canvas_unit'];w=ob.matrix_world@Vector(((a[0]-270)*u,(480-a[1])*u,0));assert abs(w.z-.005)<1e-5,(ob.name,w.z)
   soles.append({'root':ob.name,'canvas':list(a),'world':list(w),'floor_error_m':w.z-.005})
 result['primary_soles']=soles;result['polygons599']=polygons
 assert len(soles)==2
 support=[ob for ob in scene.objects if ob.get('pose_support_only') and ob.get('visible_film_frame')==599];assert len(support)==20 and all(ob.hide_render for ob in support);result['hidden_construction_joints']=len(support)
path=root/('qa/r03/highfive_finalstep_shutter_baseline.json' if mode=='before' else 'qa/r03/highfive_finalstep_shutter.json');path.write_text(json.dumps(result,indent=2)+'\n');print('FINALSTEP_SHUTTER',mode,[(r['frame'],r['geometry_sha256'][:12]) for r in rows]);print('PROFILE',scene.render.use_motion_blur,scene.render.motion_blur_shutter);print('SOLE_CHECK',result.get('primary_soles'))
