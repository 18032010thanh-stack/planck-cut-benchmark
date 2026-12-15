"""Place the S19 source owner behind the unchanged native banknote stack.

The arbitrary standing guide put the owner torso in front of the cash.
This derives the initial body plane from the evaluated paper's depth bound;
the existing hand-to-paper binding still executes separately. This is a
source projection preserving 2.5D placement, not a metric skeleton solve.
"""
from __future__ import annotations

import math

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
BODY_DEPTH_MARGIN_M = .0034


def prepare(scene, spec, original_depth_m):
    import bpy
    from .native_candidate import LAYER_DEPTH_M

    evidence = spec.get("placement_evidence", {})
    frame = evidence.get("frame")
    if (evidence.get("shot_id") != "V01_S19" or isinstance(frame, bool)
            or not isinstance(frame, int) or not 393 <= frame <= 422
            or spec.get("source_sha256") != SOURCE_SHA256
            or spec.get("drawing_id") != "owner_s19_sad_listening_front_cash"):
        raise ValueError("Held-cash body depth needs the observed S19 owner pose")
    roots = [obj for obj in scene.objects if obj.get("object_id") == "seller_cash_bundle"]
    if len(roots) != 1 or roots[0].name != "V01_S19_SELLER_CASH_ROOT":
        raise RuntimeError("Held-cash body depth needs the unique current S19 stack")
    root = roots[0]
    if not all(math.isfinite(v) for v in root.matrix_world.translation):
        raise RuntimeError("Held cash has a non-finite native pose")
    if not math.isfinite(original_depth_m) or original_depth_m <= 0:
        raise ValueError("The original owner guide must be in front of the camera")
    layers = [float(row["layer"]) for row in spec["factory"]()]
    if not layers or max(layers)*LAYER_DEPTH_M + .2*LAYER_DEPTH_M > .0004:
        raise RuntimeError("Owner layer stack exceeds the witnessed cash depth margin")
    inverse = scene.camera.matrix_world.inverted()
    deps = bpy.context.evaluated_depsgraph_get()
    depths, objects = [], []
    for obj in root.children_recursive:
        if obj.type != "MESH" or obj.hide_render:
            continue
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        if mesh is None:
            continue
        try:
            depths.extend(-(inverse @ (evaluated.matrix_world @ v.co)).z for v in mesh.vertices)
            objects.append(obj.name)
        finally:
            evaluated.to_mesh_clear()
    if (not depths or "V01 USD100 obverse" not in objects
            or min(depths) <= 0 or not all(math.isfinite(v) for v in depths)):
        raise RuntimeError("Native visible cash geometry has no valid camera-depth bound")
    depth = max(original_depth_m, max(depths) + BODY_DEPTH_MARGIN_M)
    ratio = depth / original_depth_m
    if ratio > 1.08:
        raise RuntimeError("S19 cash/body registration exceeds the bounded source placement")
    return {"schema": "CAR_S19_HELD_CASH_BODY_DEPTH_R08", "frame": frame,
            "source_sha256": SOURCE_SHA256, "native_cash_root": root.name,
            "evaluated_native_meshes": sorted(objects),
            "actual_cash_camera_depth_bounds_m": [min(depths), max(depths)],
            "original_actor_guide_depth_m": original_depth_m, "actor_depth_m": depth,
            "body_plane_depth_margin_m": BODY_DEPTH_MARGIN_M,
            "source_projection_preserving_uniform_metric_ratio": ratio,
            "cash_object_moved": False, "hand_contact_binding_retained": True,
            "metric_wrist_or_skeleton_pass": False, "contact_pass": False,
            "native_visual_pass": False, "native_motion_pass": False}
