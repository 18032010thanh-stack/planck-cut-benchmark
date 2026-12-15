"""S20 leaning-window source art registered against the unchanged native car.

The inspected S20 poses put the head and near arm outside the aperture.
Its old driver-seat plane intersected the headrest. An editable side plane
keeps the observed contours, then registers the actual outer forearm to the
licensed shell. The point witness is not a recovered skeleton or a claim
that the entire arm bears weight on the window sill.
"""
from __future__ import annotations

import math
import os

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
CONTACT_CLEARANCE_M = .0015


def prepare(scene, spec, placement):
    from mathutils import Vector
    from .production_r03 import _anchor, _surface_mesh, _depth
    frame = spec.get("placement_evidence", {}).get("frame")
    if (isinstance(frame, bool) or not isinstance(frame, int) or not 423 <= frame <= 455
            or spec.get("source_sha256") != SOURCE_SHA256
            or not spec.get("drawing_id", "").startswith("buyer_s20_f")):
        raise ValueError("Window-plane binding requires an observed S20 buyer pose")
    expected_reference = (423 if frame <= 424 else 425 if frame <= 434 else
                          435 if frame <= 436 else 439 if frame <= 451 else
                          452 if frame <= 453 else 454)
    if (spec.get("reference_frame") != expected_reference or not
            spec["drawing_id"].startswith("buyer_s20_f"+str(expected_reference)+"_")):
        raise ValueError("Window-plane source exposure differs from its exact frame family")
    free_gesture = frame >= 435
    vehicle = scene.objects.get("V01_E46_ROOT")
    guide = _anchor(scene, "buyer_s20_forearm_contact")
    panel = _surface_mesh(scene, {"owner_root": "V01_E46_ROOT",
        "source_part_contains": "/door_4/", "topology_counts": [5889, 8117, 24351],
        "triangles_only": True})
    if vehicle is None:
        raise RuntimeError("Window-plane binding has no licensed car root")
    normal = (vehicle.matrix_world.to_3x3() @ Vector((1., 0., 0.))).normalized()
    # Start each rest family outside the measured local shell. The early
    # pose reaches a different body facet; its closer initial bracket avoids
    # stepping across that facet when solving the unchanged1.5mm witness.
    initial_x = .86 if free_gesture else .848375 if frame <= 424 else .8575
    point = vehicle.matrix_world @ Vector((initial_x, .05, .86))
    if normal.dot((scene.camera.matrix_world.translation-point).normalized()) < .35:
        raise RuntimeError("The source leaning-window view is not outside the driver side")
    depth = _depth(scene, guide.matrix_world.translation)
    if not math.isfinite(depth) or depth <= 0:
        raise RuntimeError("The native window guide is behind the camera")
    return {"kind": "NATIVE_S20_LEANING_WINDOW_ART_PLANE", "planes": [],
            "depth_m": depth, "native_vehicle": vehicle, "native_panel": panel,
            "side_plane_point": point, "side_plane_normal": normal,
            "depth_anchor": guide.name, "frame": frame,
            "free_gesture": free_gesture}


def _car_bvh(scene, vehicle):
    import bpy
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    vertices, faces, owners, polygon_ids, objects = [], [], [], [], []
    for obj in vehicle.children_recursive:
        if obj.type != "MESH" or obj.hide_render or not getattr(obj, "visible_camera", True):
            continue
        if any(mod.show_render != mod.show_viewport for mod in obj.modifiers):
            raise RuntimeError("Window-plane proof needs identical evaluated render modifiers")
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            local = [evaluated.matrix_world @ v.co for v in mesh.vertices]
            triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
            if not triangles:
                continue
            base = len(vertices)
            vertices.extend(local)
            faces.extend(tuple(base+i for i in t) for t in triangles)
            owners.extend([obj.name]*len(triangles))
            polygon_ids.extend(int(t.polygon_index) for t in mesh.loop_triangles)
            objects.append(obj.name)
        finally:
            evaluated.to_mesh_clear()
    if not objects:
        raise RuntimeError("Window-plane proof found no visible native car geometry")
    return BVHTree.FromPolygons(vertices, faces, all_triangles=True), owners, polygon_ids, objects


def _geometry(obj, deps):
    from mathutils import Vector
    evaluated = obj.evaluated_get(deps)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
        samples = vertices+[sum((vertices[i] for i in t), Vector())/3. for t in triangles]
        return vertices, triangles, samples
    finally:
        evaluated.to_mesh_clear()


def _forearm_witness(drawing, car, owners, polygon_ids,
                     label="S20 resting continuous near arm"):
    import bpy
    deps = bpy.context.evaluated_depsgraph_get()
    objects = [o for o in drawing.layers if not o.hide_render
               and o.get("shape_label") == label
               and o.get("shape_role") != "ink stroke"]
    if len(objects) != 1:
        raise RuntimeError("Held leaning pose lost its original continuous forearm")
    _, _, samples = _geometry(objects[0], deps)
    best = None
    for point in samples:
        surface, normal, face, distance = car.find_nearest(point)
        if best is None or distance < best[0]:
            best = (distance, point, surface, normal, owners[face], polygon_ids[face])
    if best is None:
        raise RuntimeError("Native forearm has no evaluated geometry")
    return best


def bind_geometry(scene, drawing, spec, binding):
    """Pure native geometry operation; callable for honest Cloud inspections."""
    import bpy
    from mathutils.bvhtree import BVHTree
    from bpy_extras.object_utils import world_to_camera_view
    from .grounded_actor_plane_r03 import _project_groups
    vehicle = binding["native_vehicle"]
    panel = binding["native_panel"]
    normal = binding["side_plane_normal"].copy()
    point = binding["side_plane_point"].copy()
    car, owners, polygon_ids, objects = _car_bvh(scene, vehicle)
    origin = scene.camera.matrix_world.translation
    history = []
    free_gesture = bool(binding.get("free_gesture", False))
    if free_gesture:
        # Source435–455 gestures hang outside the door; they do not claim
        # pressure on the sill. This +X plane retains source projections.
        # Its actual complete native geometry must clear the car below.
        records = _project_groups(drawing, point, normal)
    else:
        for iteration in range(4):
            records = _project_groups(drawing, point, normal)
            distance, actor, surface, surface_normal, owner, face = _forearm_witness(
                drawing, car, owners, polygon_ids,
                "early S20 resting continuous near arm" if binding["frame"] <= 424
                else "S20 resting continuous near arm")
            gap = (actor-surface).dot(surface_normal)
            ray = actor-origin
            denominator = normal.dot(ray)
            derivative = surface_normal.dot(ray)/denominator if abs(denominator) > 1e-8 else 0.
            if owner != panel.name or gap <= 0 or derivative < .2 or surface_normal.dot(normal) < .5:
                raise RuntimeError("The source forearm has no positive outside-shell contact witness")
            uv = world_to_camera_view(scene, scene.camera, actor)
            history.append({"iteration": iteration, "plane_point_world_m": list(point),
                            "actual_forearm_world_m": list(actor), "native_surface_world_m": list(surface),
                            "native_normal_world": list(surface_normal), "native_surface": owner,
                            "native_surface_polygon": int(face), "normal_clearance_m": gap,
                            "forearm_canvas": [uv.x*540., (1.-uv.y)*960.]})
            if abs(gap-CONTACT_CLEARANCE_M) < .00005:
                break
            point -= normal*((gap-CONTACT_CLEARANCE_M)/derivative)
            local = vehicle.matrix_world.inverted() @ point
            if not .82 < local.x < .89:
                raise RuntimeError("Window-plane contact exceeds the bounded outside-shell placement")
        else:
            raise RuntimeError("Native forearm contact plane did not converge")
    deps = bpy.context.evaluated_depsgraph_get()
    protected = {"head", "face", "neck", "gesture_arm", "gesture_hand",
                 "gesture_upper_arm", "gesture_forearm"}
    minimum_free_clearance = float("inf")
    samples_checked, mesh_count, occlusion_count = 0, 0, 0
    for obj in drawing.layers:
        if obj.hide_render:
            continue
        vertices, triangles, samples = _geometry(obj, deps)
        if not triangles:
            continue
        mesh_count += 1
        if car.overlap(BVHTree.FromPolygons(vertices, triangles, all_triangles=True)):
            raise RuntimeError("Native leaning actor intersects the unchanged car: "+obj.name)
        if free_gesture:
            distance = min(car.find_nearest(p)[3] for p in samples)
            minimum_free_clearance = min(minimum_free_clearance, distance)
            if distance < .003:
                raise RuntimeError("Free source gesture is too close to the actual car: "+obj.name)
        if obj.get("character_part") not in protected or obj.get("shape_role") == "ink stroke":
            continue
        for actor in samples:
            ray = actor-origin
            distance = ray.length
            ray.normalize()
            hit, _, face, near = car.ray_cast(origin, ray, distance+.001)
            samples_checked += 1
            if hit is not None and near < distance-.00005:
                occlusion_count += 1
                raise RuntimeError("Visible source head or near arm remains hidden by "+owners[face])
    for record in records:
        record["method"] = "NATIVE_LEANING_WINDOW_SOURCE_ART_PLANE"
        record["ground_or_phone_support_claimed"] = False
    for obj in drawing.layers:
        obj["contact_plane_projection"] = "NATIVE_LEANING_WINDOW_SOURCE_ART_PLANE"
    return {"schema": "CAR_S20_NATIVE_LEANING_WINDOW_PLANE_R08", "frame": binding["frame"],
            "source_sha256": SOURCE_SHA256, "native_car_meshes_checked": len(objects),
            "actual_actor_meshes_checked": mesh_count, "protected_camera_samples_checked": samples_checked,
            "car_intersections": 0, "protected_part_car_occlusions": occlusion_count,
            "native_forearm_contact_history": history, "group_projection_records": records,
            "plane_point_world_m": list(point), "plane_normal_world": list(normal),
            "native_camera_car_seat_or_prop_changed": False, "source_contours_changed": False,
            "pressure_witness_scope": ("NONE_SOURCE_FREE_POINTING_GESTURE" if free_gesture else
                                       "ONE_OUTER_FOREARM_POINT_ON_REAL_SHELL_NOT_FULL_SILL_WEIGHT_SUPPORT"),
            "free_gesture_minimum_native_clearance_m": minimum_free_clearance if free_gesture else None,
            "source_exposure_reference_frame": spec["reference_frame"],
            "source_metric_skeleton_recovered": False, "whole_arm_contact_pass": False,
            "native_visual_pass": False, "native_motion_pass": False}


def bind(scene, drawing, spec, binding):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Native leaning actor construction requires genuine GitHub Blender")
    return bind_geometry(scene, drawing, spec, binding)
