"""Native geometry only for the collected, unapplied S20 camera/chair batch."""
import bpy,sys,json,hashlib,time,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
for p in [R/'V2/foundation',R/'V2/candidatecar_v3',R/'shared/tools']:sys.path.insert(0,str(p))
from film_environment import build_environment
import cameras_v3
spec={'position':(3.82,8.4330848160,2.30),'target':(-1.7957607436,16.5663185421,.7789015718),'lens':37.3352486645,'roll':.02612607215,'status':'Unapplied S20 native projection candidate'}
original=cameras_v3.camera_spec
cameras_v3.camera_spec=lambda shot,frame:dict(spec)if shot=='S20'else original(shot,frame)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
start=time.monotonic();env=build_environment('S20',540);c=env['contents'];chair=c['desk']['anchors']['chair'];bpy.context.view_layer.update();mx=chair.matrix_world.copy();mx.translation.x-=.55;chair.matrix_world=mx;bpy.context.view_layer.update();cam=cameras_v3.install_camera(s,'S20')
def meshpoints(root,omit=None):
 rows=[]
 for ob in root.children_recursive:
  if ob.type!='MESH' or ob.hide_render or(omit and(ob==omit or ob in omit.children_recursive)):continue
  coords=np.empty(len(ob.data.vertices)*3);ob.data.vertices.foreach_get('co',coords);coords=coords.reshape(-1,3);M=np.array(ob.matrix_world);rows.append(coords@M[:3,:3].T+M[:3,3])
 return np.concatenate(rows)
def bbox(pts):return [pts.min(axis=0).tolist(),pts.max(axis=0).tolist()]
groups={'gtr':meshpoints(c['gtr']),'nsx':meshpoints(c['nsx']),'chair':meshpoints(chair),'cage':meshpoints(c['gym']['anchors']['cage']),'bed':meshpoints(c['bed']['root']),'desk_without_chair':meshpoints(c['desk']['root'],chair),'bench':meshpoints(c['gym']['anchors']['bench'])};boxes={k:bbox(v)for k,v in groups.items()}
# Disjoint AABBs are a conservative decisive proof that these groups cannot intersect.
clo,chi=map(np.array,boxes['chair']);separations={}
for k,(lo,hi)in boxes.items():
 if k=='chair':continue
 lo,hi=np.array(lo),np.array(hi);gaps=np.maximum(lo-chi,clo-hi);separations[k]={'axis_gaps_m':gaps.tolist(),'disjoint':bool(np.any(gaps>0)),'largest_separating_gap_m':float(np.max(gaps))}
def projected(pts):
 M=np.array(cam.matrix_world);pc=(pts-M[:3,3])@M[:3,:3];dep=-pc[:,2];valid=dep>cam.data.clip_start;pc=pc[valid];dep=dep[valid];ff=1920*cam.data.lens/36;xy=np.column_stack([540+ff*pc[:,0]/dep,960-ff*pc[:,1]/dep]);vis=(xy[:,0]>=0)&(xy[:,0]<=1080)&(xy[:,1]>=0)&(xy[:,1]<=1920)
 return {'all_front_bounds_px':[*xy.min(axis=0).tolist(),*xy.max(axis=0).tolist()],'in_frame_bounds_px':([*xy[vis].min(axis=0).tolist(),*xy[vis].max(axis=0).tolist()]if vis.any()else None),'in_frame_samples':int(vis.sum()),'behind_clip_vertices':int((~valid).sum())}
rows=[]
for f in range(532,549):
 s.frame_set(f);bpy.context.view_layer.update();row={'frame':f,'camera_position':list(cam.location),'camera_inside_shell_xy':bool(-3.98<cam.location.x<3.98 and .02<cam.location.y<17.98),'camera_above_floor':cam.location.z>.1}
 if f in [532,540,548]:row['projected']={k:projected(groups[k])for k in ['gtr','chair','cage']}
 rows.append(row)
res={'status':'NATIVE_ONLY_UNAPPLIED_BATCH_GEOMETRY','rendered':False,'camera_spec':spec,'chair_world_translation_m':[-.55,0,0],'chair_root_world':list(chair.matrix_world.translation),'world_bounds_m':boxes,'chair_aabb_separation':separations,'frames':rows,'camera_all_keys_inside_room':all(r['camera_inside_shell_xy']and r['camera_above_floor']for r in rows),'chair_floor_min_z_m':float(clo[2]),'seconds':time.monotonic()-start,'source_hashes':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [R/'V2/foundation/film_environment.py',R/'V2/foundation/cameras_v3.py',R/'V2/foundation/interiors_v3.py']}}
out=R/'audit/evidence/r03/S20_BATCH_NATIVE_ENDPOINTS.json';out.write_text(json.dumps(res,indent=2)+'\n');print('S20_BATCH_NATIVE',json.dumps({'output':str(out),'seconds':res['seconds'],'all_camera_keys_inside':res['camera_all_keys_inside_room'],'chair_floor':res['chair_floor_min_z_m'],'chair_clearance':separations,'endpoints':[r for r in rows if 'projected'in r]}),flush=True)
