import sys,json,math,hashlib,importlib.util
from pathlib import Path
import bpy
from mathutils.geometry import interpolate_bezier
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'V2/foundation/art_v3'));sys.path.insert(0,sys.argv[sys.argv.index('--draft-dir')+1])
import poses_ab
from film_actors import _authored_actor_bounds
from pose_support import check_construction
sp=importlib.util.spec_from_file_location('frozen_tub_poses',Path(sys.argv[sys.argv.index('--baseline-module')+1]) if '--baseline-module' in sys.argv else root/'V2/foundation/art_v3/poses_ab.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
scene=bpy.context.scene;scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.camera=bpy.data.objects.get('Camera');scene.camera.data.lens=50
rows=[];headpolys={}
def sig(d,body_only=False):
 out={}
 for ob in d.layers:
  if body_only and (ob.parent==d.groups.get('head') or ob['shape_label']=='AB front kneel neck'):continue
  out[(ob['shape_label'],ob['shape_role'])]=(ob['source_path'],ob['drawing_layer'],round(ob.data.bevel_depth,9))
 return out
for f in (310,311,352,353):
 scene.frame_set(f);a=old.authored_pose(scene,3.15,'frontkneel',f);b=poses_ab.authored_pose(scene,3.15,'frontkneel',f);bpy.context.view_layer.update()
 assert sig(a,True)==sig(b,True),(f,'Body changed')
 assert list(a.root['grip_canvas_anchors'])==list(b.root['grip_canvas_anchors'])==[81,225,171,236]
 assert list(a.root['sole_canvas_anchor'])==list(b.root['sole_canvas_anchor'])==[145,323]
 before,after=_authored_actor_bounds(a),_authored_actor_bounds(b)
 assert abs(before[3]-after[3])<.01,(f,before,after)
 assert abs(before[0]+before[2]/2-after[0]-after[2]/2)<1e-5,(f,before,after)
 hg=b.groups['head'];assert max(abs(x) for x in hg.rotation_euler)<1e-9 and all(abs(x-1)<1e-9 for x in hg.scale)
 if f in (352,353):assert sig(a)==sig(b),'Other frontkneel drawing changed'
 else:
  eyes=[o for o in b.layers if 'downward' in o['shape_label'] and o['shape_label'].endswith(' eye') and o['shape_role']=='flat authored fill'];assert len(eyes)==2
  assert b.root['face_structure']['near_eye_side']=='left'
 for ob in b.layers:
  for spline in ob.data.splines:
   if ob.get('shape_role')=='flat authored fill':assert spline.use_cyclic_u
   for point in spline.bezier_points:assert all(math.isfinite(x) for attr in ['co','handle_left','handle_right'] for x in getattr(point,attr))
  if f==310 and ob.get('shape_role')=='flat authored fill' and ob.parent==b.groups['head']:
   pivot=ob.parent['drawing_pivot'];points=[]
   for spline in ob.data.splines:
    for i,point in enumerate(spline.bezier_points):
     nxt=spline.bezier_points[(i+1)%len(spline.bezier_points)]
     for co in interpolate_bezier(point.co,point.handle_right,nxt.handle_left,nxt.co,17)[:-1]:points.append([pivot[0]+co.x/b.unit,pivot[1]-co.y/b.unit])
   headpolys[ob['shape_label']]=points
 rows.append({'frame':f,'old_bounds':before,'draft_bounds':after,'height_delta_native':after[3]-before[3],'body_contours_unchanged':True,'all_contours_unchanged':sig(a)==sig(b),'native_curves':len(b.layers),'head_view':b.root.get('head_view'),'head_group_rotation':list(hg.rotation_euler),'head_group_scale':list(hg.scale),'construction':check_construction(b)})
p=root/'qa/r03/frontkneel_down_310_311_native.json';j=json.loads(p.read_text());j.update({'status':'UNAPPLIED_DRAFT_NATIVE_GEOMETRY_PASS_ACTUAL_PENDING','native_geometry':{'rendered':False,'rows':rows,'grips_unchanged':[81,225,171,236],'sole_unchanged':[145,323],'maximum_body_screen_scale_change_at75px_height':max(abs(r['height_delta_native'])/r['old_bounds'][3]*75 for r in rows)},'draft_head_polygons':headpolys});p.write_text(json.dumps(j,indent=2)+'\n');print('TUB_GAZE_NATIVE_PASS',json.dumps(rows))
