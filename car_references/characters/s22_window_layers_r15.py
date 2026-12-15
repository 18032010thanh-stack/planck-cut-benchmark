"""Observed S22 outside-window gesture on native side layers.

CP475/482/489 exposed a real occlusion error: the original driver-seat plane
placed the source-visible cap and near forearm behind the roof and door.
Keep the authored curves, screen placement, palette and far steering hand.
The head, torso and near gesture use the same native outside-shell plane
already proved for the S20 free gesture. Every moved mesh is checked against
the actual unchanged car. This is 2.5D staging, not a recovered 3D skeleton.
"""
from __future__ import annotations

import copy
import math
import os

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
KIND = "NATIVE_S22_OUTSIDE_WINDOW_GESTURE_LAYERS"
FRAME_RANGE = (475, 489)
INSIDE_GROUPS = frozenset({"far_steering_arm"})
PROTECTED_GROUPS = frozenset({"head", "face", "neck", "gesture_arm", "gesture_hand"})
SIDE_PLANE_LOCAL_X_M = .86
MINIMUM_CLEARANCE_M = .003


def _validate_source(spec):
    frame = spec.get("placement_evidence", {}).get("frame")
    if (isinstance(frame, bool) or not isinstance(frame, int)
            or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]
            or spec.get("source_sha256") != SOURCE_SHA256
            or not spec.get("drawing_id", "").startswith("buyer_s22_f")):
        raise ValueError("S22 window layers require the observed475--489 buyer source")
    reference = 475 if frame <= 476 else 477 if frame <= 478 else 483
    if spec.get("reference_frame") != reference:
        raise ValueError("S22 outside-window exposure changed from its observed source family")
    rows = spec["factory"]()
    groups = {row["group"] for row in rows}
    if not INSIDE_GROUPS | PROTECTED_GROUPS <= groups:
        raise ValueError("S22 layer binding lost a required source body/face/gesture group")
    if len(rows) != len({row["name"] for row in rows}):
        raise ValueError("S22 source contours must remain uniquely identified")
    return frame


def prepare(scene, spec, placement):
    from mathutils import Vector
    from .production_r03 import _anchor, _depth, _surface_mesh
    frame = _validate_source(spec)
    vehicle = scene.objects.get("V01_E46_ROOT")
    if vehicle is None:
        raise RuntimeError("S22 outside-window geometry requires the existing licensed car")
    panel = _surface_mesh(scene, {"owner_root": "V01_E46_ROOT",
        "source_part_contains": "/door_4/", "topology_counts": [5889, 8117, 24351],
        "triangles_only": True})
    seat = _anchor(scene, "driver_seat")
    depth = _depth(scene, seat.matrix_world.translation)
    normal = (vehicle.matrix_world.to_3x3() @ Vector((1., 0., 0.))).normalized()
    point = vehicle.matrix_world @ Vector((SIDE_PLANE_LOCAL_X_M, .05, .86))
    if normal.dot((scene.camera.matrix_world.translation-point).normalized()) < .35:
        raise RuntimeError("S22 source camera is not outside the native driver window")
    if not math.isfinite(depth) or depth <= 0:
        raise RuntimeError("S22 native seat anchor lies behind the camera")
    # production_r03 retains all original declared rim contacts. Its ordinary
    # contact pass binds the inside steering group after these outside layers.
    return {"kind": KIND, "frame": frame, "depth_m": depth, "planes": [],
            "depth_anchor": seat.name, "native_vehicle": vehicle,
            "native_panel": panel, "side_plane_point": point,
            "side_plane_normal": normal}


def bind_geometry(scene, drawing, spec, binding):
    """Pure native geometry inspection; it creates no production identity."""
    import bpy
    from mathutils.bvhtree import BVHTree
    from .grounded_actor_plane_r03 import _project_groups
    from .window_lean_art_r08 import _car_bvh, _geometry
    frame = _validate_source(spec)
    if binding.get("kind") != KIND or binding.get("frame") != frame:
        raise ValueError("S22 geometry binding and source frame do not agree")
    if not INSIDE_GROUPS <= drawing.groups.keys():
        raise RuntimeError("S22 native drawing lost its original steering-arm group")
    for obj in drawing.layers:
        if obj.type == "CURVE" and obj.data.render_resolution_u:
            obj.data.resolution_u = obj.data.render_resolution_u
    outside = copy.copy(drawing)
    outside.groups = {name: group for name, group in drawing.groups.items()
                      if name not in INSIDE_GROUPS}
    outside.layers = [obj for obj in drawing.layers
                      if obj.get("character_part") in outside.groups]
    if not PROTECTED_GROUPS <= outside.groups.keys():
        raise RuntimeError("S22 outside layer set is incomplete")
    inside_world_before = {obj.name: [list(row) for row in obj.matrix_world]
                           for obj in drawing.layers
                           if obj.get("character_part") in INSIDE_GROUPS}
    records = _project_groups(outside, binding["side_plane_point"],
                              binding["side_plane_normal"])
    bpy.context.view_layer.update()
    for obj in drawing.layers:
        if obj.name in inside_world_before and [list(row) for row in obj.matrix_world] != inside_world_before[obj.name]:
            raise RuntimeError("S22 outside binding moved the retained steering arm")
    car, owners, _, native_objects = _car_bvh(scene, binding["native_vehicle"])
    origin = scene.camera.matrix_world.translation
    deps = bpy.context.evaluated_depsgraph_get()
    checked, samples_checked, minimum_clearance = [], 0, float("inf")
    for obj in outside.layers:
        if obj.hide_render:
            continue
        vertices, triangles, samples = _geometry(obj, deps)
        if not triangles:
            continue
        overlap = car.overlap(BVHTree.FromPolygons(vertices, triangles, all_triangles=True))
        if overlap:
            raise RuntimeError("S22 outside source layer intersects the native car: "+obj.name)
        clearance = min(car.find_nearest(point)[3] for point in samples)
        minimum_clearance = min(minimum_clearance, clearance)
        if clearance < MINIMUM_CLEARANCE_M:
            raise RuntimeError("S22 outside source layer lacks actual car clearance: "+obj.name)
        visible_samples = 0
        if obj.get("character_part") in PROTECTED_GROUPS and obj.get("shape_role") != "ink stroke":
            for actor in samples:
                ray = actor-origin
                hit, _, face, near = car.ray_cast(origin, ray.normalized(), ray.length+.001)
                if hit is not None and near < ray.length-.00005:
                    raise RuntimeError("S22 visible source cap/face/gesture remains hidden by "+owners[face])
                visible_samples += 1
            samples_checked += visible_samples
        checked.append({"label": obj.get("shape_label"), "group": obj.get("character_part"),
                        "role": obj.get("shape_role"), "triangles": len(triangles),
                        "car_intersections": 0, "minimum_native_clearance_m": clearance,
                        "protected_visibility_samples": visible_samples})
        obj["contact_plane_projection"] = KIND
    for record in records:
        record["method"] = KIND
        record["pressure_contact_claimed"] = False
    return {"schema": "CAR_S22_OUTSIDE_WINDOW_SOURCE_LAYERS_R15", "frame": frame,
            "source_sha256": SOURCE_SHA256, "source_reference_frame": spec["reference_frame"],
            "native_car_meshes_checked": len(native_objects), "moved_actor_meshes_checked": len(checked),
            "protected_camera_samples_checked": samples_checked,
            "native_car_intersections": 0, "protected_part_car_occlusions": 0,
            "minimum_native_clearance_m": minimum_clearance,
            "side_plane_point_world_m": list(binding["side_plane_point"]),
            "side_plane_normal_world": list(binding["side_plane_normal"]),
            "group_projection_records": records, "mesh_checks": checked,
            "retained_inside_groups": sorted(INSIDE_GROUPS),
            "original_steering_contact_binding_retained": True,
            "source_paths_palette_and_screen_placement_changed": False,
            "native_environment_camera_car_and_seat_changed": False,
            "source_metric_skeleton_recovered": False, "near_arm_pressure_contact_claimed": False,
            "native_visual_pass": False, "native_motion_pass": False}


def bind(scene, drawing, spec, binding):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("S22 production layer binding requires genuine GitHub Blender")
    return bind_geometry(scene, drawing, spec, binding)
