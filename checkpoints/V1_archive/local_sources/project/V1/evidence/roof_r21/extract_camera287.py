import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path('/workspace/scratch/2a63329d9da4')
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'project/V1/evidence/release_r20/DREAM_HOUSE_V1.blend'),use_scripts=False,load_ui=False)
s=bpy.context.scene;s.frame_set(287);bpy.context.view_layer.update();c=s.camera
projection=c.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=360,y=640,scale_x=1,scale_y=1)
data={'frame':287,'camera_matrix_world':[list(row)for row in c.matrix_world],'projection_inverse':[list(row)for row in projection.inverted()],'projection':[list(row)for row in projection],'resolution':[360,640],'lens':c.data.lens,'sensor_fit':c.data.sensor_fit,'roof_underside_z':5.71}
(ROOT/'project/V1/evidence/roof_r21/CAMERA287_PROJECTION.json').write_text(json.dumps(data,indent=2))
print(json.dumps(data))
