"""S21 source-guided rigid cabin camera and metric held-cash registration.

Scope456--474 only. The licensed car/rim and source actor contours are fixed.
The original static camera made the source hand miss the wheel. This joint
roof/window/rim fit has an18.044canvaspx maximum manual-pin residual; it is
a native canary candidate, not a source-camera recovery or visual pass.
"""
from __future__ import annotations
import math

VERSION="V01_S21_SOURCE_RIM_WINDOW_CAMERA_AND_CASH_R14"
SOURCE_SHA256="f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
E46_SHA256="8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e"
FRAME_RANGE=(456,474)
CAMERA={'lens': 24.184668635995966,
 'location': [-0.13489776720121666, -0.2639365900199913, 0.8466466768339445],
 'roll': 0.03993012336455457,
 'shift_y': 0.0,
 'target': [0.804711543491702, -0.1769575166088022, 1.1776587371092597]}
CASH={'position': [1.45245220387148, -0.11082145668105021, 1.1291272202187852],
 'rotation': [[-0.1535837137704122, -0.9794105845446865, 0.13102270698746643],
              [0.9337026731266802, -0.10044059441312109, 0.34367281706592756],
              [-0.32343679608322196, 0.17511879932141583, 0.9299043203812132]]}


def _frame(frame):
    if isinstance(frame,bool) or not isinstance(frame,(int,float)) or not math.isfinite(frame) or not 456<=frame<=474:
        raise ValueError("S21 close cabin registration is scoped to source456--474")
    return float(frame)


def camera_pose(frame):
    return {**{key:list(value) if isinstance(value,list) else value for key,value in CAMERA.items()},
            "frame_zero_based":_frame(frame),"shot_id":21,"focus":None,
            "sensor_fit":"VERTICAL","sensor_height":36.,"shift_x":0.,
            "revision":VERSION,"source_sha256":SOURCE_SHA256,
            "source_calibration_frame":466,"native_car_and_source_actor_geometry_unchanged":True,
            "maximum_manual_roof_window_pin_residual_canvas_px":18.043441712620073,
            "source_pin_status":"MANUAL_SEMANTIC_CORRESPONDENCES_WITH_3_TO_6_PIXEL_UNCERTAINTY",
            "native_visual_pass":False,"native_motion_pass":False,
            "status":"CANDIDATE_REQUIRES_NATIVE_SOURCE_COMPARISON_AND_DENSE_S21_REVIEW"}


def cash_pose(frame):
    return {"position":list(CASH["position"]),"rotation":[list(row) for row in CASH["rotation"]],
            "frame_zero_based":_frame(frame),"revision":VERSION,"source_sha256":SOURCE_SHA256,
            "registration":"RIGID_METRIC_BUNDLE_PRESERVES_ORIGINAL_SOURCE_ALIGNED_PROJECTION",
            "physical_geometry_scale_and_engraving_unchanged":True,
            "maximum_original_corner_projection_error_canvas_px":0.17264764358532397,
            "source_visible_hand_and_owner_occlusion_pass":False,"native_visual_pass":False}


def verify_native_camera(scene,frame):
    from mathutils import Quaternion,Vector
    expected=camera_pose(frame)
    rotation=(Vector(expected["target"])-Vector(expected["location"])).to_track_quat('-Z','Y') @ Quaternion((0.,0.,1.),expected["roll"])
    actual=scene.camera
    if actual is None:
        raise RuntimeError("S21 cash registration requires its actual native cabin camera")
    matrix=rotation.to_matrix()
    errors={"position_m":(actual.matrix_world.translation-Vector(expected["location"])).length,
            "rotation_max":max(abs(actual.matrix_world[i][j]-matrix[i][j]) for i in range(3) for j in range(3)),
            "lens_mm":abs(actual.data.lens-expected["lens"]),
            "shift":max(abs(actual.data.shift_x),abs(actual.data.shift_y)),
            "vertical_gate_mm":abs(actual.data.sensor_height-36.)}
    if max(errors.values())>1e-5 or actual.data.sensor_fit!='VERTICAL':
        raise RuntimeError("S21 cash and rigid cabin camera registrations disagree: "+str(errors))
    return {"kind":"ACTUAL_S21_NATIVE_CAMERA_MATCHES_R14_RIGID_CASH_CALIBRATION",
            "errors":errors,"frame_zero_based":float(frame),"visual_pass":False}
