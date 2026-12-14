"""Pure 2.5D reprojection of an authored POV hand with its rigid phone.

Canonical canvas controls are intersected with the original front plane
of the existing native20cm phone. Those local points follow the same
proper rigid phone rotation/translation and main camera on each frame.
This preserves attachment under the S07 dissolve and S18 two-frame holds
without freezing the last visible frame. It does not animate mesh scale,
change the phone/camera or infer unseen anatomy. Cubic handles are mapped
as points; their projective-curve approximation remains a visual QA item.
"""
from __future__ import annotations

import math
import re

FRONT_PLANE_Y_M = -.0038499999791383743*4.0/3.0
_TOKEN = re.compile(r"[MLCQZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")


def _dot(a,b): return sum(x*y for x,y in zip(a,b))
def _sub(a,b): return tuple(x-y for x,y in zip(a,b))
def _add(a,b): return tuple(x+y for x,y in zip(a,b))
def _mul(a,v): return tuple(x*v for x in a)
def _mv(matrix,point): return tuple(_dot(row,point) for row in matrix)
def _inverse_rotation(matrix,point): return tuple(sum(matrix[i][j]*point[i] for i in range(3)) for j in range(3))


def _state(shot_id,frame):
    if isinstance(frame,bool) or int(frame)!=frame:
        raise ValueError("Phone-relative artwork uses integral absolute source frames")
    if shot_id=="V01_S07" and 125<=frame<=151:
        from ..video01.listing_phone_motion_refinement import phone_pose,camera_basis,LENS_MM
        return phone_pose(frame),camera_basis(frame),LENS_MM
    if shot_id=="V01_S18" and 358<=frame<=392:
        from ..video01.photo_phone_refinement import phone_pose
        from ..video01.photo_return_refinement import basis,LENS_MM
        return phone_pose(frame),basis(frame),LENS_MM
    raise ValueError("No rigid phone projection for this source component")


def _local_point(canvas,shot_id,reference_frame):
    phone,camera,lens=_state(shot_id,reference_frame)
    origin,right,up,forward=camera
    focal=960.0*lens/36.0
    ray=_add(forward,_add(_mul(right,(canvas[0]-270.0)/focal),
                         _mul(up,(480.0-canvas[1])/focal)))
    plane_origin=_add(phone["position"],_mv(phone["rotation"],(0.0,FRONT_PLANE_Y_M,0.0)))
    normal=_mv(phone["rotation"],(0.0,-1.0,0.0))
    denominator=_dot(ray,normal)
    if abs(denominator)<1e-10:
        raise ValueError("Authored hand ray is parallel to the native phone front plane")
    distance=_dot(_sub(plane_origin,origin),normal)/denominator
    if distance<=0:
        raise ValueError("Authored hand front plane lies behind its canonical camera")
    world=_add(origin,_mul(ray,distance))
    return _inverse_rotation(phone["rotation"],_sub(world,phone["position"]))


def reproject_canvas(canvas,shot_id,reference_frame,frame):
    if frame==reference_frame:
        _state(shot_id,frame)
        return list(canvas)
    local=_local_point(canvas,shot_id,reference_frame)
    phone,camera,lens=_state(shot_id,frame)
    origin,right,up,forward=camera
    world=_add(phone["position"],_mv(phone["rotation"],local))
    delta=_sub(world,origin);depth=_dot(delta,forward)
    if depth<=0:
        raise ValueError("Phone-relative authored control moved behind the main camera")
    focal=960.0*lens/36.0
    return [270.0+focal*_dot(delta,right)/depth,480.0-focal*_dot(delta,up)/depth]


def reproject_path(path,shot_id,reference_frame,frame):
    if frame==reference_frame:
        return path
    tokens=_TOKEN.findall(path);parts=[];index=0
    while index<len(tokens):
        command=tokens[index];index+=1;parts.append(command)
        count={"M":2,"L":2,"C":6,"Q":4,"Z":0}[command]
        values=[float(v) for v in tokens[index:index+count]];index+=count
        if len(values)!=count:
            raise ValueError("Incomplete authored phone-relative path")
        for offset in range(0,count,2):
            point=reproject_canvas(values[offset:offset+2],shot_id,reference_frame,frame)
            parts.extend(format(value,".8f").rstrip("0").rstrip(".") for value in point)
    return " ".join(parts)


def local_image_scale(canvas,shot_id,reference_frame,frame):
    p=reproject_canvas(canvas,shot_id,reference_frame,frame)
    x=reproject_canvas([canvas[0]+1.,canvas[1]],shot_id,reference_frame,frame)
    y=reproject_canvas([canvas[0],canvas[1]+1.],shot_id,reference_frame,frame)
    determinant=(x[0]-p[0])*(y[1]-p[1])-(y[0]-p[0])*(x[1]-p[1])
    if determinant<=0 or not math.isfinite(determinant):
        raise ValueError("Phone-relative artwork projection reflects or collapses its plane")
    return math.sqrt(determinant)


def reproject_rows(rows,shot_id,reference_frame,frame,pivot):
    scale=local_image_scale(pivot,shot_id,reference_frame,frame)
    return [dict(row,path=reproject_path(row["path"],shot_id,reference_frame,frame),
                 outline_width=row["outline_width"]*scale) for row in rows]


def receipt_at(shot_id,reference_frame,frame):
    state,_,lens=_state(shot_id,frame)
    return {"schema":"CAR_POV_RIGID_PHONE_RELATIVE_PLACEMENT_R03",
        "kind":"AUTHORED_HAND_CONTROL_PLANE_FOLLOWS_EXISTING_RIGID_NATIVE_PHONE",
        "source_reference_frame":int(reference_frame),"frame":int(frame),"shot_id":shot_id,
        "phone_metric_owner":state["metric_owner"],"phone_height_m":state["physical_height_m"],
        "main_camera_lens_mm":lens,"phone_local_front_plane_m":FRONT_PLANE_Y_M,
        "source_phone_pose_frame":state.get("source_pose_frame",frame),
        "continuation_inferred_under_transition":state.get("continuation_inferred_under_transition",False),
        "native_object_scale_or_part_deformation_changed":False,
        "cubic_handle_projective_approximation_requires_native_review":True,
        "hand_relative_to_phone_source_holdouts_pass":False,
        "native_visual_pass":False,"native_motion_pass":False,"contact_pass":False}
