import bpy, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100
ca=bpy.data.cameras.new('Camera');c=bpy.data.objects.new('Camera',ca);s.collection.objects.link(c);s.camera=c;ca.sensor_width=36
for loc,target,lens,hero in [((-.55,-5.8,1.65),(0,14,2.9),26,(-.95,-4.2)),((-.55,-5.8,1.65),(0,14,2.9),32,(-.95,-4.7)),((-.55,-5.8,1.65),(0,14,4.2),32,(-1.45,-2.7)),((-.55,-5.8,1.65),(0,14,4.2),32,(-1.8,-2.7)),((-.55,-5.8,1.65),(0,14,4.2),32,(-1.45,-1.8))]:
 c.location=loc;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();ca.lens=lens;bpy.context.view_layer.update()
 print('CAM',loc,target,lens,'HERO',hero)
 for name,pt in [('cottage_base',Vector((0,8.03,0))),('cottage_top',Vector((0,11,6.08))),('cottage_left',Vector((-4.34,8.03,2.5))),('cottage_right',Vector((4.34,8.03,2.5))),('head',Vector((*hero,1.99))),('pelvis',Vector((*hero,.9))),('foot',Vector((*hero,0)))]:
  v=world_to_camera_view(s,c,pt);print(name,tuple(round(k,3)for k in (v.x,1-v.y,v.z)))
