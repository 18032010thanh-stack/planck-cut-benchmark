import bpy,math
from mathutils import Vector
s=bpy.context.scene;s.frame_set(24);cam=s.camera;dg=bpy.context.evaluated_depsgraph_get()
for x,y in [(90,480),(440,480),(90,590),(450,590),(300,210)]:
 d=Vector(((x/540-.5)*2*18/cam.data.lens*540/960,(.5-y/960)*2*18/cam.data.lens,-1));d=cam.matrix_world.to_3x3()@d.normalized();origin=cam.location.copy();hits=[]
 for q in range(8):
  result=s.ray_cast(dg,origin,d,distance=1000)
  if not result[0]:break
  _,pos,n,ix,ob,mat=result;hits.append([ob.name,list(round(a,2)for a in pos),ob.hide_render]);origin=pos+d*.01
 print('BACKGROUND_RAY',x,y,hits)
