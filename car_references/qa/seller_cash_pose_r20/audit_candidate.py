"""Independent numerical projection and contact-ray preflight, no Blender."""
from __future__ import annotations

import ast
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import seller_cash_pose_r20 as cash
from car_references.video01.cabin_camera_r13 import camera_pose
from car_references.characters.owner_sale_tracks_r03 import placement_at


def camera_matrix(frame):
    pose = camera_pose(frame)
    position = np.array(pose["location"])
    forward = np.array(pose["target"])-position
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, (0., 0., 1.))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    roll = pose["roll"]
    rolled_right = right*math.cos(roll)+up*math.sin(roll)
    rolled_up = up*math.cos(roll)-right*math.sin(roll)
    matrix = np.eye(4)
    matrix[:3, :3] = np.column_stack((rolled_right, rolled_up, -forward))
    matrix[:3, 3] = position
    return matrix, pose["lens"]/36.*960.


def project(frame, record, local):
    cam, focal = camera_matrix(frame)
    world = local @ np.array(record["rotation"]).T*1.6+record["position"]
    view = np.c_[world, np.ones(len(world))] @ np.linalg.inv(cam).T
    return np.c_[270.+focal*view[:, 0]/-view[:, 2], 480.-focal*view[:, 1]/-view[:, 2]]


def audit():
    data = cash._data()
    corners = np.array([[-.066294/2, .003125, .155956/2],
                        [.066294/2, .003125, .155956/2],
                        [.066294/2, .003125, -.155956/2],
                        [-.066294/2, .003125, -.155956/2]])
    ast_tree = ast.parse((ROOT/"car_references/video01/remaining_hand_props.py").read_text())
    old = next(ast.literal_eval(node.value)[19] for node in ast_tree.body
               if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CASH_POSES" for t in node.targets))
    calibrations, rays = [], []
    for frame in data["calibration_frames"]:
        source = np.array(data["source_corners_canvas"][str(frame)])
        new_uv, old_uv = project(frame, cash.pose_at(frame), corners), project(frame, old, corners)
        error = np.linalg.norm(new_uv-source, axis=1)
        assert error.max() < 1.5, (frame, error.tolist())
        assert np.linalg.norm(old_uv.mean(0)-source.mean(0)) > 45., frame
        calibrations.append({"frame": frame, "corner_max_error_canvas": float(error.max()),
                             "old_center_error_canvas": float(np.linalg.norm(old_uv.mean(0)-source.mean(0))),
                             "projected_corners_canvas": new_uv.tolist()})
    for frame in range(393, 423):
        rec = cash.pose_at(frame)
        rotation = np.array(rec["rotation"])
        assert np.max(np.abs(rotation.T@rotation-np.eye(3))) < 1e-12
        assert abs(np.linalg.det(rotation)-1.) < 1e-12
        matrix, focal = camera_matrix(frame)
        placement = placement_at("V01_S19", frame)
        angle = math.radians(placement["rotation_degrees"])
        planar = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
        pivot = np.array(placement["pivot_canvas"])
        uv = planar @ (np.array((352., 414.))-pivot)*placement["scale"]+pivot+placement["translation_canvas"]
        ray = matrix[:3, :3] @ np.array(((uv[0]-270.)/focal, (480.-uv[1])/focal, -1.))
        local_origin = rotation.T @ (matrix[:3, 3]-rec["position"])/1.6
        local_ray = rotation.T @ ray/1.6
        distance = (.003125-local_origin[1])/local_ray[1]
        assert distance > 0
        point = local_origin+distance*local_ray
        margin = min(.066294/2-abs(point[0]), .155956/2-abs(point[2]))
        assert margin > .003, (frame, point.tolist())
        rays.append({"frame": frame, "authored_hand_canvas": uv.tolist(),
                     "paper_local_hit_m": point.tolist(), "nearest_edge_local_m": float(margin)})
    # Actual source-frame continuity matters; no run-time fit or frame-wise
    # rotation/scale adjustment is allowed at the two spline joins.
    derivative_checks = []
    for frame in (401., 410.):
        step = 1e-4
        center = np.array(cash.pose_at(frame)["position"])
        left = (center-cash.pose_at(frame-step)["position"])/step
        right = (np.array(cash.pose_at(frame+step)["position"])-center)/step
        delta = float(np.max(np.abs(left-right)))
        assert delta < 1e-6
        derivative_checks.append({"frame": frame, "max_velocity_jump_m_per_frame": delta})
    for value in (True, None, "401", 392.999, 422.001, float("nan"), float("inf")):
        try:
            cash.pose_at(value)
        except ValueError:
            continue
        raise AssertionError("Accepted invalid source frame: "+str(value))
    return {"schema": "V01_S19_R20_PURE_PROJECTION_CONTACT_PREFLIGHT",
            "source_sha256": data["source_sha256"], "data_sha256": cash.DATA_SHA256,
            "camera_sha256": cash.CAMERA_SHA256,
            "source_corner_uncertainty_canvas": data["manual_corner_uncertainty_canvas"],
            "calibration_frames": calibrations, "all30_source_hand_rays": rays,
            "velocity_join_checks": derivative_checks,
            "unchanged_scale_dimensions_uv_materials": True,
            "source_camera_and_actor_drawings_unchanged": True,
            "pure_preflight_pass": True, "native_mesh_ray_probe_pending": True,
            "native_visual_pass": False, "native_motion_pass": False,
            "whole_hand_contact_pass": False, "complete_current_video_qa_rounds": 0}


if __name__ == "__main__":
    result = audit()
    path = Path(__file__).with_name("PURE_PREFLIGHT.json")
    path.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({"pass": result["pure_preflight_pass"],
                      "frames": len(result["all30_source_hand_rays"]),
                      "corner_max_error_canvas": max(x["corner_max_error_canvas"] for x in result["calibration_frames"]),
                      "min_hand_ray_edge_margin_m": min(x["nearest_edge_local_m"] for x in result["all30_source_hand_rays"]),
                      "report_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}))
