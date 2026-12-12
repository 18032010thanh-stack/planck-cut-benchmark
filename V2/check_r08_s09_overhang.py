import bpy,json
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(root/'roof_r08_attempt2/V2_FREE_ASSET.blend'),use_scripts=False,load_ui=False)
s=bpy.context.scene;cam=s.camera
pos=Vector((.2,-2.6,1.6));target=Vector((.2,-4.5,1.65));cam.data.lens=48;cam.matrix_world=Matrix.Translation(pos)@(target-pos).to_track_quat('-Z','Y').to_matrix().to_4x4();bpy.context.view_layer.update()
corners=cam.data.view_frame(scene=s);xs=[v.x for v in corners];ys=[v.y for v in corners];z=corners[0].z
roof=bpy.data.objects['roof_R08_existing_plaster_panel'];inv=roof.matrix_world.inverted();tree=BVHTree.FromPolygons([v.co for v in roof.data.vertices],[tuple(p.vertices)for p in roof.data.polygons]);rows=[]
for y in [0,.05,.10,.15,.20,.25,.30,.35]:
 for x in [.1,.3,.5,.7,.9]:
  direction=cam.matrix_world.to_3x3()@Vector((min(xs)+x*(max(xs)-min(xs)),min(ys)+(1-y)*(max(ys)-min(ys)),z));hit,normal,face,dist=tree.ray_cast(inv@pos,(inv.to_3x3()@direction).normalized(),200)
  world=roof.matrix_world@hit if hit is not None else None
  rows.append({'normalized_pixel':[x,y],'new_roof_hit':list(world)if world else None,'hit_forward_of_original_front_edge':bool(world and world.y< -5.3)})
out={'scope':'Read-only ray test of unchanged S09 camera against R08 roof geometry; not a render or full-scene occlusion test.','camera_location':list(pos),'camera_target':list(target),'lens':48,'checks':rows,'new_front_overhang_ray_hits':sum(r['hit_forward_of_original_front_edge']for r in rows)}
(root/'roof_r08_s09_overhang_check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
