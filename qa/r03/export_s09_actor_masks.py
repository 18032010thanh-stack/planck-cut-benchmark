"""Export projected native curve geometry for a finishing mask; never render.

Only this project's own Blender character meshes are projected. No image or
reference file is read. The output is geometric coverage data, not artwork.
"""
import argparse,base64,hashlib,json,sys,zlib
from pathlib import Path
from types import SimpleNamespace
import bpy
from bpy_extras.object_utils import world_to_camera_view

p=argparse.ArgumentParser();p.add_argument('--project',required=True);p.add_argument('--output',required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(a.project).resolve()
sys.path[:0]=[str(root/'V2/foundation'),str(root/'infra')]
import build_v3
from foundation_v3 import dependency_paths,dependencies_for_foundation
from reuse_policy import quality

request=json.loads((root/'infra/render_request.json').read_text())
paths,_,_=dependency_paths(root)
files={s:hashlib.sha256((root/s).read_bytes()).hexdigest() for s in paths}
deps=dependencies_for_foundation(files,request,'V2',root=root)
native_id=hashlib.sha256(json.dumps({'files':deps,'quality':quality(request,'V2')},sort_keys=True).encode()).hexdigest()
scene,_=build_v3.build_shot('S09',SimpleNamespace(samples=32,width=1080,height=1920))
rows=[]
for frame in range(186,193):
    scene.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    polygons=[];curve_count=0
    for ob in sorted(scene.objects,key=lambda x:x.name):
        if ob.type!='CURVE' or not ob.get('authored_curve') or ob.hide_render:continue
        ev=ob.evaluated_get(dg);mesh=ev.to_mesh();curve_count+=1
        try:
            projected=[]
            for v in mesh.vertices:
                q=world_to_camera_view(scene,scene.camera,ev.matrix_world@v.co)
                projected.append((round(q.x*1080,3),round((1-q.y)*1920,3),q.z))
            for poly in mesh.polygons:
                pts=[projected[i] for i in poly.vertices]
                if any(q[2]<=0 for q in pts):continue
                xy=[[q[0],q[1]] for q in pts]
                area=abs(sum(xy[i][0]*xy[(i+1)%len(xy)][1]-xy[(i+1)%len(xy)][0]*xy[i][1] for i in range(len(xy))))*.5
                if area>.005:polygons.append(xy)
        finally:ev.to_mesh_clear()
    assert polygons and curve_count>10
    raw=json.dumps(polygons,separators=(',',':')).encode()
    rows.append({'frame':frame,'curve_count':curve_count,'polygon_count':len(polygons),
                 'geometry_sha256':hashlib.sha256(raw).hexdigest(),'geometry_bytes':len(raw),
                 'polygons_zlib_base64':base64.b64encode(zlib.compress(raw,9)).decode()})
    print('NATIVE MASK GEOMETRY',frame,curve_count,len(polygons),flush=True)
out={'schema':1,'kind':'PROJECTED_OWN_BLENDER_CURVE_GEOMETRY_NOT_REFERENCE_PIXELS',
     'native_source_id':native_id,'dependency_hashes':deps,'size':[1080,1920],'fps':24,
     'rendered_locally':False,'frames':rows,
     'method':'Visible evaluated filled/stroked native2D curve meshes projected by the actual S09 camera. Coverage only; final character pixels remain the original GitHub render.'}
target=Path(a.output);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(out,indent=2)+'\n')
assert files=={s:hashlib.sha256((root/s).read_bytes()).hexdigest() for s in paths},'Native source changed during mask export'
print(json.dumps({'path':str(target),'native_source_id':native_id,'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'rendered_locally':False}),flush=True)
