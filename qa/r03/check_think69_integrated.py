import sys,json,math,hashlib
from pathlib import Path
from types import SimpleNamespace
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils.geometry import interpolate_bezier
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'V2/foundation'))
import build_v3,film_actors
from poses_ab import authored_pose
from pose_support import check_construction
from opening_motion_v3 import S05_ACTOR_X
files=['V2/foundation/art_v3/poses.py','V2/foundation/art_v3/hands.py','V2/foundation/art_v3/film_actors.py','V2/foundation/art_v3/poses_ab.py','V2/foundation/art_v3/pose_support.json','V2/foundation/opening_motion_v3.py','V2/foundation/build_v3.py']
sha={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in files}
scene,meta=build_v3.build_shot('S05',SimpleNamespace(samples=1,width=1080,height=1920));offsets=dict(S05_ACTOR_X);rows=[]
for f in range(69,86):
 scene.frame_set(f);bpy.context.view_layer.update();active=[ob for ob in scene.objects if ob.type=='CURVE' and ob.get('authored_curve') and not ob.hide_render]
 thinking=[ob for ob in active if ob.get('shape_label')=='S05 hand beside cheek'];crossed=[ob for ob in active if ob.get('shape_label')=='S05 fingers over upper arm']
 assert (len(thinking)==2 and not crossed) if f==69 else (len(crossed)==2 and not thinking),(f,len(thinking),len(crossed))
 states={ob.parent.parent.get('art_film_state') for ob in active if ob.parent and ob.parent.parent and ob.parent.parent.get('art_film_state')};assert states==({'S05_THINK'} if f==69 else {'S05_REAR'}),(f,states)
 heads=[ob for ob in active if ob.get('shape_label')==('S05 think69 raised rear crown' if f==69 else 'rear hair and nape') and ob.get('shape_role')=='flat authored fill'];assert len(heads)==1,(f,len(heads));ob=heads[0];points=[]
 for sp in ob.data.splines:
  pts=sp.bezier_points
  for i,p in enumerate(pts):
   q=pts[(i+1)%len(pts)]
   for co in interpolate_bezier(p.co,p.handle_right,q.handle_left,q.co,17):
    v=world_to_camera_view(scene,scene.camera,ob.matrix_world@co);points.append((v.x*540,(1-v.y)*960))
 left,right=min(x[0] for x in points),max(x[0] for x in points);top,bottom=min(x[1] for x in points),max(x[1] for x in points);center=(left+right)/2;target=104.5+offsets[f]
 assert abs(center-target)<2,(f,center,target)
 rows.append({'frame':f,'states':sorted(states),'thinking_hand_curves':len(thinking),'crossed_hand_curves':len(crossed),'camera_space_hair_center_x':center,'reference_hair_core_target_x':target,'center_difference_pixels':center-target,'camera_space_hair_left':left,'camera_space_hair_width':right-left,'camera_space_hair_top':top,'camera_space_hair_height':bottom-top})
assert scene.render.use_motion_blur and abs(scene.render.motion_blur_shutter-.45)<1e-5
assert max(r['camera_space_hair_width'] for r in rows[1:])-min(r['camera_space_hair_width'] for r in rows[1:])<.1
assert max(r['camera_space_hair_top'] for r in rows[1:])-min(r['camera_space_hair_top'] for r in rows[1:])<.1

result={'status':'APPLIED_S05_PRODUCTION_BUILD_CACHE_PASS_ACTUAL69_PENDING','rendered':False,'poses_sha256':sha['V2/foundation/art_v3/poses.py'],'frames':rows,'motion_blur_enabled':scene.render.use_motion_blur,'shutter':scene.render.motion_blur_shutter,'new_view_scope':[69],'unchanged_rear_view_range':[70,85]}
(root/'qa/r03/think69_rear_view_integrated.json').write_text(json.dumps(result,indent=2)+'\n');print('INTEGRATED_THINK69_PASS',json.dumps(result))
