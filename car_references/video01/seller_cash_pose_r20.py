"""Rigid S19 cash placement under the already validated R13 cabin camera.

The old bundle placement predates that camera change and misses the authored
seller hand by roughly forty canvas pixels. Three visible source corner sets
constrain one proper rotation and three world translations. The paper's
dimensions, uniform scene scale, materials and UVs are unchanged. This is a
world-space prop track, never a camera child or an image-plane replacement.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

DATA_SHA256 = "5b318f2ab290f68330a7082a4c0e9c93a39d6e1eaaa789b8462c5e80cf266c4f"
CAMERA_SHA256 = "a9544b2ca5b7dc390a7f64f3aab90c6326ef4b94a5bb62b93aadda5b50e80684"
FRAME_RANGE = (393, 422)
REVISION = "V01_S19_RIGID_HELD_CASH_R20"
_DATA = None


def _data():
    global _DATA
    if _DATA is None:
        path = Path(__file__).with_name("data") / "seller_cash_pose_r20.json"
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
            raise RuntimeError("S19 rigid cash fit changed without review")
        camera = Path(__file__).with_name("cabin_camera_r13.py")
        if hashlib.sha256(camera.read_bytes()).hexdigest() != CAMERA_SHA256:
            raise RuntimeError("S19 camera differs from the cash calibration")
        _DATA = json.loads(raw)
    return _DATA


def _position(frame, data):
    keys = data["world_translation_keys"]
    if frame < keys[0]["frame"]:
        # The burst hides most of the early bundle. Keep the endpoint tangent;
        # no hidden corner is invented as an independent observation.
        first = keys[0]
        return [first["position"][k] + (frame-first["frame"])*first["velocity_per_frame"][k]
                for k in range(3)]
    for left, right in zip(keys, keys[1:]):
        if left["frame"] <= frame <= right["frame"]:
            span = right["frame"] - left["frame"]
            t = (frame-left["frame"])/span
            h00, h10 = 2*t**3-3*t*t+1, t**3-2*t*t+t
            h01, h11 = -2*t**3+3*t*t, t**3-t*t
            return [h00*left["position"][k]+h10*span*left["velocity_per_frame"][k]
                    +h01*right["position"][k]+h11*span*right["velocity_per_frame"][k]
                    for k in range(3)]
    raise ValueError("S19 cash translation is outside the observed shot")


def pose_at(frame):
    if isinstance(frame, bool) or not isinstance(frame, (float, int)):
        raise ValueError("S19 cash needs a finite source frame")
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError("S19 cash is scoped to source frames393–422")
    data = _data()
    return {"position": _position(float(frame), data),
            "rotation": [list(row) for row in data["proper_rotation"]],
            "revision": REVISION, "data_sha256": DATA_SHA256,
            "source_sha256": data["source_sha256"],
            "calibration_frames": data["calibration_frames"],
            "source_corner_max_residual_canvas": data["source_corner_max_residual_canvas"],
            "early_occluded_pose_inference": frame < 401,
            "geometry_scale_materials_uv_unchanged": True,
            "native_visual_pass": False, "character_contact_pass": False}


def probe_native(scene, root, face, frame):
    """Check the real current mesh and authored hand ray without adding actors.

This probe establishes only that the future contact ray reaches the actual
paper face. Finger articulation, depth ordering and rendered grip are still
checked with the actor stage; a ray hit is not a whole-hand contact pass.
"""
    from mathutils import Matrix, Vector
    from ..characters.owner_sale_tracks_r03 import placement_at
    from ..characters.native_candidate import _point
    from ..characters.contact_planes_r02 import _canvas_ray

    expected = pose_at(frame)
    proper = Matrix(expected["rotation"])
    if abs(proper.determinant()-1.0) > 1e-6:
        raise RuntimeError("Cash calibration is not a proper rigid rotation")
    if max(abs(root.scale[k]-1.6) for k in range(3)) > 1e-6:
        raise RuntimeError("Cash correction changed the original uniform scene scale")
    target = Matrix.Translation(Vector(expected["position"])) @ proper.to_4x4()
    target = target @ Matrix.Diagonal(Vector((1.6, 1.6, 1.6, 1.0)))
    matrix_error = max(abs(root.matrix_world[i][j]-target[i][j]) for i in range(4) for j in range(4))
    if matrix_error > 2e-6:
        raise RuntimeError("Actual cash matrix differs from the rigid source fit")
    placement = placement_at("V01_S19", int(frame))
    canvas = _point((352, 414), placement)
    ray = _canvas_ray(scene, canvas)
    inverse = face.matrix_world.inverted()
    hit, point, normal, polygon = face.ray_cast(
        inverse @ scene.camera.matrix_world.translation,
        (inverse.to_3x3() @ ray).normalized())
    if not hit:
        raise RuntimeError("S19 authored cash hand ray still misses the actual paper")
    margin = min(.066294/2-abs(point.x), .155956/2-abs(point.z))
    if margin < .003:
        raise RuntimeError("S19 cash contact ray is too close to a paper edge")
    return {"schema": "V01_S19_R20_ACTUAL_CASH_RAY_PROBE",
            "frame": int(frame), "revision": REVISION,
            "matrix_max_error": matrix_error,
            "proper_rotation_determinant": proper.determinant(),
            "unchanged_uniform_scale": list(root.scale),
            "native_face": face.name, "native_polygon": int(polygon),
            "source_hand_canvas": list(canvas),
            "paper_hit_local_m": list(point),
            "paper_hit_world_m": list(face.matrix_world @ point),
            "nearest_paper_edge_local_m": margin,
            "actual_native_mesh_ray_hit": True,
            "whole_hand_contact_or_visual_pass": False}
