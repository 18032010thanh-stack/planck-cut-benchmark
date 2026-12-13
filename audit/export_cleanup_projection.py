"""Native reconstruction export for data-only contact fitting, no render."""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'V2/foundation',ROOT/'V2/foundation/art_v3',ROOT/'V2/candidatecar_v3'):sys.path.insert(0,str(p))
from ruin_v3 import source_cleanup_equipment,cleanup_control
sc=bpy.context.scene;sc.frame_set(281);bpy.context.view_layer.update()
roots={'near_wreck':bpy.data.objects['V2 original sourced wreck 0'],
       'rear_wreck':bpy.data.objects['V2 original sourced wreck 1'],
       'lathe':bpy.data.objects['V2 sourced rear machine group']}
for name,patterns,loc in [
 ('engine',['near engine','engine dark gauge','engine front control'],(2.25,8.85,0)),
 ('cover',['discarded near cast iron cover','cast cover'],(2.4,4.6,0)),
 ('flywheel',['rear lathe large flywheel','rear flywheel stand'],(-.2,12.55,0)),
 ('near_side_wheel',['near machine hand wheel'],(3.13,8.88,0))]:
 obs=[o for o in sc.objects if any(s in o.name for s in patterns)]
 roots[name]=cleanup_control(name,obs,loc)
for name,loc in [('window_equipment',(3.12,9.65,.025)),('pipe_bank',(-1.2,15.65,.025)),('pipe_riser',(-1.25,15.43,.025))]:
 roots[name]=source_cleanup_equipment(name,loc)[0]
bpy.context.view_layer.update()
rows={}
for name,root in roots.items():
    obs=[o for o in root.children_recursive if o.type=='MESH']
    pts=[root.matrix_world.inverted()@o.matrix_world@v.co for o in obs for v in o.data.vertices]
    # A stride sample preserves broad shape; fitting remains a hypothesis.
    if len(pts)>15000:pts=pts[::max(1,len(pts)//15000)]
    rows[name]={'root_location':list(root.location),'root_scale':list(root.scale),'root_rotation':list(root.rotation_euler),'points':[list(v)for v in pts]}
rows['_camera']={'matrix_world':[list(r)for r in sc.camera.matrix_world],'lens':sc.camera.data.lens}
p=ROOT/'qa/takeover/cleanup_projection_points.json';p.write_text(json.dumps(rows))
print(json.dumps({'file':str(p),'groups':{k:len(v.get('points',[]))for k,v in rows.items()}}))
