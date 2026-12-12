import bpy,json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/workspace/scratch/2a63329d9da4/project/V2/candidatecar_v3/correction_r02/CAR_V3.blend")
s=bpy.context.scene;c=s.camera;dg=bpy.context.evaluated_depsgraph_get();fr=c.data.view_frame(scene=s);out=[]
for x,y in [(368,519),(481,518),(428,541),(400,486),(446,538)]:
 u=x/540;v=1-y/960;view=fr[2]*(1-u)*(1-v)+fr[1]*u*(1-v)+fr[0]*u*v+fr[3]*(1-u)*v;direction=(c.matrix_world.to_3x3()@view).normalized();origin=c.matrix_world.translation.copy();hits=[]
 for k in range(8):
  r,loc,n,idx,obj,m=s.ray_cast(dg,origin,direction)
  if not r:break
  hits.append({"object":obj.name,"location":list(loc),"face":idx});origin=loc+direction*.001
 out.append({"pixel":[x,y],"hits":hits})
print(json.dumps(out,indent=2))
