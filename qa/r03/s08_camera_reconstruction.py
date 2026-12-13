"""Native build-only reconstruction of the four observed S08 parallax keys."""
import sys,json,math,hashlib
from pathlib import Path
from types import SimpleNamespace
import bpy
import numpy as np
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'V2/foundation'))
import build_v3

scene,meta=build_v3.build_shot('S08',SimpleNamespace(samples=32,width=1080,height=1920))
scene.frame_set(180);bpy.context.view_layer.update();cam=scene.camera
base=cam.matrix_world.copy();origin=base.translation.copy();q0=base.to_quaternion()
near=base@Vector(((-120-540)*4/2240,0,-4))
# The retained far pole supplies actual reconstructed depth. The new near
# crossing post lies outside the old frustum and behind the 3.15m actor plane.
far=Vector((1.85,6,3.0))
def point_xy(p):
    v=world_to_camera_view(scene,cam,p);return [float(v.x*1080),float((1-v.y)*1920)]
near0,far0=point_xy(near),point_xy(far)
def project(values):
    dx,yaw=values
    cam.location=origin+Vector((float(dx),0,0))
    cam.rotation_euler=(Matrix.Rotation(-float(yaw),3,'Z')@q0.to_matrix()).to_euler()
    bpy.context.view_layer.update()
    return np.array([point_xy(near)[0],point_xy(far)[0]])
rows=[]
for frame,nearx,far_delta in [(180,-120,0),(181,15,-15),(182,114,-33),(183,255,-66),(184,363,-99)]:
    desired=np.array([nearx,far0[0]+far_delta],dtype=float)
    values=np.array([0.,0.])
    for iteration in range(14):
        current=project(values);error=current-desired
        if max(abs(error))<.005:break
        jac=np.column_stack([(project(values+np.eye(2)[i]*1e-4)-current)/1e-4 for i in range(2)])
        values-=np.linalg.solve(jac,error)
    final=project(values)
    assert max(abs(final-desired))<.02
    rows.append({'frame':frame,'camera_x_offset_m':float(values[0]),'rightward_yaw_radians':float(values[1]),
                 'near_native_x':float(final[0]),'far_native_x':float(final[1]),'desired_native_x':desired.tolist()})
report={'schema':1,'status':'INFERRED_CAMERA_KEYS_NATIVE_ONLY_ACTUAL_RENDER_REQUIRED',
        'reference_frames':[180,181,182,183,184],
        'reference_basis':'Approximate visual pole tracks at360x640; native deltas scaled3. Near180 is an offscreen extrapolation, not a measured visible pixel.',
        'near_world_sample':list(near),'near_view_depth_m':4.,'far_world_sample':list(far),
        'base_camera_position':list(origin),'base_camera_quaternion':list(q0),
        'focal_mm':42,'actor_plane_distance_m':3.15,'near_initial_xy':near0,'far_initial_xy':far0,
        'rows':rows,'new_environment_need':'An off-left foreground crossing post is required; current two retained pole models have similar depths and cannot reproduce this parallax with a plausible short camera move.',
        'method':'One lateral 3D camera track with yaw, static world geometry, fixed lens/pitch, camera-bound native2D hero. No image-plane background slide, reference pixels or local rendering.',
        'rendered':False}
out=ROOT.parent/'r03_camera_draft/S08_PARALLAX_RECONSTRUCTION.json'
out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
