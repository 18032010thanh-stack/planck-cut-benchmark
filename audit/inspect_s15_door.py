"""Project recovered native door geometry for camera/hinge diagnosis, no render."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

base=Path(__file__).resolve().parents[1]
for p in [base/'V2/foundation',base/'V2/foundation/art_v3',base/'V2/candidatecar_v3',base/'shared/tools']:
    sys.path.insert(0,str(p))
from cameras_v3 import install_camera
scene=bpy.context.scene
scene.frame_set(423)
cam=install_camera(scene,'S15',range(423,424));scene.frame_set(423)
hinge=bpy.data.objects.get('V2 personnel door hinge')
door=bpy.data.objects['V2 personnel door']
rows=[]
cam.animation_data_clear();cam.data.animation_data_clear()
cam.location=(1.65,-.4,2.3)
cam.rotation_euler=(Vector((3.2,-4.3,.25))-cam.location).to_track_quat('-Z','Y').to_euler()
for angle in [-95,95,80,110]:
    hinge.rotation_euler.z=math.radians(angle);bpy.context.view_layer.update()
    points=[]
    for v in door.bound_box:
        p=world_to_camera_view(scene,cam,door.matrix_world@Vector(v))
        points.append([round(p.x*540,2),round((1-p.y)*960,2),round(p.z,4)])
    rows.append({'angle':angle,'door_projected_corners_540':points})
out=base/'qa/takeover/s15_door_projection_r02.json'
out.write_text(json.dumps({'rendered':False,'camera':list(cam.location),'rows':rows},indent=2)+'\n')
print(out.read_text())
