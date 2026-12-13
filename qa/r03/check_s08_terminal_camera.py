"""Read native S08 camera/visible-geometry invariants without rendering."""
import argparse,hashlib,json,sys,math
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--output',required=True)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(args.repo)
sys.path.insert(0,str(root/'V2/foundation'))
import build_v3,film_actors
scene,meta=build_v3.build_shot('S08',SimpleNamespace(samples=32,width=1080,height=1920))
def hash_json(value):return hashlib.sha256(json.dumps(value,separators=(',',':'),sort_keys=True).encode()).hexdigest()
def rounded(value):return [round(float(x),7)for x in value]
data_hash={}
for ob in scene.objects:
    if ob.type=='MESH':data_hash[ob.name]=hash_json([rounded(v.co)for v in ob.data.vertices])
    elif ob.type=='CURVE':
        data_hash[ob.name]=hash_json([[rounded(pt.co)+rounded(pt.handle_left)+rounded(pt.handle_right)for pt in sp.bezier_points]for sp in ob.data.splines])
def screen_point(world):
    p=world_to_camera_view(scene,scene.camera,world);return [float(p.x*1080),float((1-p.y)*1920),float(p.z)]
rows=[]
for frame in [*range(155,185),180.225,180.5,180.775,181.225]:
    scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
    visible={};actor_points=[];new=[];occlusions=[]
    deps=bpy.context.evaluated_depsgraph_get();camera_origin=scene.camera.matrix_world.translation
    for ob in scene.objects:
        if ob.hide_render or ob.type not in {'MESH','CURVE'}:continue
        visible[ob.name]={'data':data_hash[ob.name],'matrix':[rounded(row)for row in ob.matrix_world]}
        if ob.name.startswith('V2 S08 '):new.append(ob.name)
        if ob.type=='CURVE'and ob.get('authored_curve')and ob.get('shape_role')=='flat authored fill':
            for sp in ob.data.splines:
                for pt in sp.bezier_points:
                    point=ob.matrix_world@pt.co;xy=screen_point(point)
                    actor_points.append((ob.name,xy))
                    ray=point-camera_origin
                    hit,at,n,idx,target,matrix=scene.ray_cast(deps,camera_origin,ray.normalized(),distance=ray.length+.001)
                    if hit and target.name.startswith('V2 S08 ')and(at-camera_origin).length<ray.length-.001:
                        occlusions.append({'curve':ob.name,'object':target.name,'point':xy})
    rows.append({'frame':frame,'camera_matrix':[rounded(row)for row in scene.camera.matrix_world],
                 'visible_geometry_hash':hash_json(visible),'visible_count':len(visible),
                 'actor_screen_points':actor_points,'new_visible_objects':new,
                 'new_geometry_occluding_actor_samples':occlusions,
                 'near_pole_xy':screen_point(Vector((-1.1785714626,-3.5198512077,2.0480153561))),
                 'far_pole_xy':screen_point(Vector((1.85,6,3.0)))})
result={'schema':1,'source_root':str(root),'native_rendered':False,'shot':'S08',
        'motion_blur':scene.render.use_motion_blur,'frames':rows,
        'note':'Screen samples/geometry hashes are native checks only, not aesthetic or actual rendered motion approval.'}
out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'output':str(out),'rows':len(rows),'bytes':out.stat().st_size,
                 'new_occlusions':sum(len(r['new_geometry_occluding_actor_samples'])for r in rows)}))
