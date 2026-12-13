import bpy,sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'V2/foundation')]
from build_v3 import configure
from film_environment import build_environment
from cameras_v3 import install_camera
from motion import surface_depth
FILES=['V2/foundation/film_environment.py','V2/foundation/ruin_v3.py','V2/foundation/cameras_v3.py','V2/foundation/art_v3/motion.py']
def hashes():return {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in FILES}
out={'rendered':False,'source_hashes_before':hashes(),'frame':249,'camera_shot':'S11'}
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
configure(scene,SimpleNamespace(samples=4,width=1080,height=1920));build_environment('S11',249);install_camera(scene,'S11');scene.frame_set(249);bpy.context.view_layer.update()
target='V2 continuous layered debris terrain'
depth,contact=surface_depth(scene,(360,780),target,.005);out['new_front_shoe_contact']={'canvas':[360,780],'camera_depth_m':depth,**contact}
old_depth,old_contact=surface_depth(scene,(216,836),target,.005);out['old_later_knee_contact']={'canvas':[216,836],'camera_depth_m':old_depth,**old_contact}
cam=scene.camera;vv=cam.data.view_frame(scene=scene);hx=max(abs(v.x/v.z)for v in vv);hy=max(abs(v.y/v.z)for v in vv)
terrain=scene.objects[target].evaluated_get(bpy.context.evaluated_depsgraph_get());inv=terrain.matrix_world.inverted()
out['same_plane_landmarks']=[]
for name,xy in [('front_heel',(334,728)),('front_toe',(376,781)),('folded_rear_knee',(164,650))]:
 ray=cam.matrix_world.to_3x3()@Vector(((xy[0]/540-.5)*2*hx,(.5-xy[1]/960)*2*hy,-1));point=cam.matrix_world.translation+ray*depth
 origin=Vector((point.x,point.y,20));ok,local,normal,idx=terrain.ray_cast(inv@origin,(inv.to_3x3()@Vector((0,0,-1))).normalized())
 surface=terrain.matrix_world@local if ok else None
 out['same_plane_landmarks'].append({'label':name,'canvas':list(xy),'world':list(point),'terrain_below_world':list(surface)if surface is not None else None,'vertical_clearance_m':point.z-surface.z if surface is not None else None})
out['source_hashes_after']=hashes();out['source_stable']=out['source_hashes_before']==out['source_hashes_after'];out['limitation']='These are support and same-camera-plane landmark queries, not a built new character contour or a visual PASS.'
path=ROOT/'qa/r03/final_repair_evidence/s11_front_support_native.json';path.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
