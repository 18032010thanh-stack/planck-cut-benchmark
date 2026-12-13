"""Build isolated native prop candidates and inspect bounds; never render."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'V2/foundation'))
from ruin_v3 import source_cleanup_equipment
from cameras_v3 import install_camera

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.resolution_x=540;scene.render.resolution_y=960;scene.render.resolution_percentage=100
scene.render.engine='CYCLES'
camera=install_camera(scene,'S12',range(263,336));scene.frame_set(315)
rows=[]
for kind,loc in [('pipe_bank',(-1.2,15.65,.025)),('pipe_riser',(-1.25,15.43,.025)),('window_equipment',(3.12,9.65,.025))]:
    root,objects=source_cleanup_equipment(kind,loc);bpy.context.view_layer.update()
    points=[o.matrix_world@v.co for o in objects if o.type=='MESH'for v in o.data.vertices]
    pixels=[world_to_camera_view(scene,camera,v)for v in points]
    row={'kind':kind,'location':list(root.location),'uniform_scale':list(root.scale),
         'world_bbox_min':[min(v[i]for v in points)for i in range(3)],
         'world_bbox_max':[max(v[i]for v in points)for i in range(3)],
         'projected_bbox_540':[min(v.x for v in pixels)*540,(1-max(v.y for v in pixels))*960,
                               max(v.x for v in pixels)*540,(1-min(v.y for v in pixels))*960],
         'mesh_count':sum(o.type=='MESH'for o in objects),
         'vertices':sum(len(o.data.vertices)for o in objects if o.type=='MESH'),
         'faces':sum(len(o.data.polygons)for o in objects if o.type=='MESH'),
         'source_bounds':root['component_source_bounds_m'],'derivation':root['derivation']}
    assert row['vertices']>0 and row['faces']>0
    assert abs(row['world_bbox_min'][2]-.025)<1e-4
    rows.append(row)
out=ROOT/'audit/evidence/environment_v4/r02_prop_geometry.json'
out.write_text(json.dumps({'status':'NATIVE_GEOMETRY_BUILT_NO_RENDER_VISUAL_UNREVIEWED','rendered':False,
                           'source_sha256':hashlib.sha256((ROOT/'V2/foundation/ruin_v3.py').read_bytes()).hexdigest(),
                           'rows':rows},indent=2)+'\n')
print(json.dumps({'output':str(out),'rendered':False,'rows':rows}))
