import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'roof_r08_depth_pilot'

def sha(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def roof_tree():
 roof=bpy.data.objects['roof_R08_existing_plaster_panel'];points=[roof.matrix_world@v.co for v in roof.data.vertices];faces=[tuple(p.vertices)for p in roof.data.polygons]
 return BVHTree.FromPolygons(points,faces),points

oldpath=ROOT/'roof_r08_attempt2/V2_FREE_ASSET.blend';newpath=ROOT/'roof_r08_scope_fix/V2_FREE_ASSET.blend';hashes={str(p):sha(p)for p in [oldpath,newpath]}
bpy.ops.wm.open_mainfile(filepath=str(oldpath),use_scripts=False,load_ui=False)
oldtree,oldpoints=roof_tree();scene=bpy.context.scene;cam=scene.camera
camera287={'matrix_world':[list(row)for row in cam.matrix_world],'view_frame':[list(v)for v in cam.data.view_frame(scene=scene)],'lens_mm':cam.data.lens,'resolution':[scene.render.resolution_x,scene.render.resolution_y],'pixel_aspect':[scene.render.pixel_aspect_x,scene.render.pixel_aspect_y],'frame':scene.frame_current,'source_scene_sha256':hashes[str(oldpath)]}
assert scene.frame_current==287
bpy.ops.wm.open_mainfile(filepath=str(newpath),use_scripts=False,load_ui=False)
newtree,newpoints=roof_tree();scene=bpy.context.scene;cam=scene.camera
lo=[min(p[i]for p in newpoints)for i in range(3)];hi=[max(p[i]for p in newpoints)for i in range(3)]
assert abs(lo[1]+5.3)<.00001
scope={'schema':1,'variant':'V2','camera':camera287,'architectural_roof_plane_z':(lo[2]+hi[2])/2,'roof_footprint_world_xy':[lo[0],hi[0],lo[1],hi[1]],'footprint_source_scene_sha256':hashes[str(newpath)],'roof_source_asset':'plaster-ceiling-panel','roof_object':'roof_R08_existing_plaster_panel','scope_definition':'Z infinite AND nominal pinhole camera ray points upward AND positive intersection distance with architectural roof plane AND intersection XY within actual edited roof footprint. No colour/reference pixels.','building_plane_when_roof_animates':'Sample this architectural plane and footprint at intact frame220; do not move the aperture-plane with the flying roof slab.'}
(OUT/'ROOF_SCOPE_INPUTS.json').write_text(json.dumps(scope,indent=2))
spec=json.loads((ROOT.parent/'shared/reference_spec.json').read_text())['shots'];sh=next(s for s in spec if s['start']<=220<=s['end']);u=(220-sh['start'])/(sh['end']-sh['start'])
camera_specs={287:((.2,-6,2.4),(0,2.4,1.95),23),220:((-.9,-5.2+u*.4,1.9),(1,2.4,1.9),23),194:((.2,-2.6,1.6),(.2,-4.5,1.65),48)}
checks=[]
for frame,(pos0,target0,lens)in camera_specs.items():
 pos=Vector(pos0);target=Vector(target0);cam.data.lens=lens;cam.matrix_world=Matrix.Translation(pos)@(target-pos).to_track_quat('-Z','Y').to_matrix().to_4x4();bpy.context.view_layer.update();vf=cam.data.view_frame(scene=scene);xs=[v.x for v in vf];ys=[v.y for v in vf];z=vf[0].z
 mismatch=0;oldhits=0;newhits=0;max_delta=0;oldfront=0;newfront=0
 samples=[((i+.5)/37,(j+.5)/65)for j in range(65)for i in range(37)]
 if frame==194:samples=[(x,y)for x in [.1,.3,.5,.7,.9]for y in [0,.05,.1,.15,.2,.25,.3,.35]]
 for x,y in samples:
  direction=(cam.matrix_world.to_3x3()@Vector((min(xs)+x*(max(xs)-min(xs)),min(ys)+(1-y)*(max(ys)-min(ys)),z))).normalized();a,_,_,da=oldtree.ray_cast(pos,direction,200);b,_,_,db=newtree.ray_cast(pos,direction,200)
  oldhits+=a is not None;newhits+=b is not None;oldfront+=a is not None and a.y< -5.3;newfront+=b is not None and b.y< -5.30001
  if (a is None)!=(b is None):mismatch+=1
  elif a is not None:
   delta=(a-b).length;max_delta=max(max_delta,delta)
   if delta>0.00005:mismatch+=1
 checks.append({'frame':frame,'rays_tested':len(samples),'old_hits':oldhits,'new_hits':newhits,'geometry_ray_mismatches':mismatch,'max_hit_delta_m':max_delta,'old_front_overhang_hits':oldfront,'new_front_overhang_hits':newfront})
report={'scope':'Read-only roof-only ray comparison. Source/camera at287 and220 unchanged; this does not assert unchanged indirect illumination.','footprint_after_crop':scope['roof_footprint_world_xy'],'checks':checks,'scene_files_unchanged':all(sha(Path(p))==h for p,h in hashes.items())}
assert report['scene_files_unchanged'];assert all(r['geometry_ray_mismatches']==0 for r in checks if r['frame']in [220,287]);assert next(r for r in checks if r['frame']==194)['new_front_overhang_hits']==0
(ROOT/'roof_r08_crop_ray_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
