import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
s=bpy.context.scene;s.frame_set(423)
for n in ['HERO_AT_DOOR_BACK','FRIEND_AT_DOOR']:
 r=bpy.data.objects.get(n);print('CHAR',n,'root',list(r.location),'rot',list(r.rotation_euler));
 for v in [(0,0,0),(0,0,1.4),(0,0,2.13)]:
  q=world_to_camera_view(s,s.camera,r.matrix_world@Vector(v));print('POINT',v,list(q))
