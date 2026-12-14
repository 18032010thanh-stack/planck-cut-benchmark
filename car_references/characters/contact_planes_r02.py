"""Native planar-contact correction after AC exposed a hidden phone finger.

The authored hand stays a native planar Bezier drawing. Its control points
are projected onto the real phone's tangent plane, rather than keeping one
camera-facing plane that cuts through an oblique phone. No phone/camera
transform changes. This fixes a layer construction; it is not a full grasp
or anatomical arm solve.
"""
from __future__ import annotations

import math


def _canvas_ray(scene, canvas):
    from mathutils import Vector
    corners = scene.camera.data.view_frame(scene=scene)
    xs = [p.x / -p.z for p in corners]
    ys = [p.y / -p.z for p in corners]
    x = min(xs) + float(canvas[0]) / 540.0 * (max(xs) - min(xs))
    y = max(ys) - float(canvas[1]) / 960.0 * (max(ys) - min(ys))
    return scene.camera.matrix_world.to_3x3() @ Vector((x, y, -1.0))


def _intersection(origin, ray, plane_point, normal):
    denominator = normal.dot(ray)
    if abs(denominator) < 1e-10:
        raise ValueError("Canvas ray is parallel to the native contact plane")
    distance = normal.dot(plane_point - origin) / denominator
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError("Contact plane is behind the camera")
    return origin + ray * distance


def point_on_bound_plane(drawing, canvas, group, layer):
    from mathutils import Vector
    obj = drawing.groups[group]
    normal = Vector(obj["contact_plane_normal_world"])
    origin = Vector(obj["contact_plane_origin_world"])
    origin += normal * ((float(layer) - obj["contact_plane_base_layer"]) * obj["contact_plane_layer_step_m"])
    return _intersection(drawing.scene.camera.matrix_world.translation,
                         _canvas_ray(drawing.scene, canvas), origin, normal)


def bind_group_to_contact_plane(drawing, group_name, surface_world,
                                normal_world, clearance_m=.0015):
    import bpy
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .native_candidate import LAYER_DEPTH_M

    if not math.isfinite(clearance_m) or clearance_m <= 0:
        raise ValueError("A contact-layer clearance must be finite and positive")
    group = drawing.groups[group_name]
    objects = [ob for ob in drawing.layers if ob.parent == group]
    if not objects:
        raise ValueError("No authored contours belong to the contact group")
    camera = drawing.scene.camera
    camera_origin = camera.matrix_world.translation.copy()
    normal = Vector(normal_world).normalized()
    surface = Vector(surface_world)
    if normal.dot(camera_origin - surface) < 0:
        raise ValueError("Phone surface normal must point toward the visible hand")
    plane_point = surface + normal * clearance_m
    right = camera.matrix_world.to_3x3() @ Vector((1, 0, 0))
    right = (right - normal * right.dot(normal)).normalized()
    up = normal.cross(right).normalized()
    matrix = Matrix((right, up, normal)).transposed().to_4x4()
    matrix.translation = plane_point
    inverse = matrix.inverted()
    base_layer = min(float(ob["drawing_layer"]) for ob in objects)

    # Capture native control-point projections before changing any transform.
    records = []
    for ob in objects:
        for spline in ob.data.splines:
            records.append((ob, spline, [(ob.matrix_world @ p.co,
                                         ob.matrix_world @ p.handle_left,
                                         ob.matrix_world @ p.handle_right)
                                        for p in spline.bezier_points]))
    group.matrix_world = matrix
    group["canvas_bound_to_contact_plane"] = True
    group["contact_plane_origin_world"] = list(plane_point)
    group["contact_plane_normal_world"] = list(normal)
    group["contact_plane_base_layer"] = base_layer
    group["contact_plane_layer_step_m"] = LAYER_DEPTH_M
    source_depth = drawing.depth
    target_depth = -(camera.matrix_world.inverted() @ plane_point).z
    control_projection_error = 0.0
    converted_count = 0
    for ob, spline, rows in records:
        is_ink = ob["shape_role"] == "ink stroke"
        layer_offset = (float(ob["drawing_layer"]) - base_layer) * LAYER_DEPTH_M
        layer_offset += LAYER_DEPTH_M * .2 if is_ink else 0.0
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.location = (0.0, 0.0, layer_offset)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, .003 if is_ink else 1.0)
        if is_ink:
            ob.data.bevel_depth *= target_depth / source_depth
        for point, old in zip(spline.bezier_points, rows):
            converted = []
            for original in old:
                ray = original - camera_origin
                world = _intersection(camera_origin, ray,
                                      plane_point + normal * layer_offset, normal)
                local = inverse @ world
                local.z = 0.0
                converted.append(local)
                old_uv = world_to_camera_view(drawing.scene, camera, original)
                new_uv = world_to_camera_view(drawing.scene, camera, world)
                error = math.hypot((new_uv.x-old_uv.x)*540.0, (new_uv.y-old_uv.y)*960.0)
                control_projection_error = max(control_projection_error, error)
            point.co, point.handle_left, point.handle_right = converted
            converted_count += 1
        ob["contact_plane_projection"] = "NATIVE_PHONE_SURFACE_TANGENT_WITH_NORMAL_CLEARANCE"
    bpy.context.view_layer.update()
    return {
        "method": "AUTHORED_BEZIER_CONTROL_POINTS_PROJECTED_TO_NATIVE_PHONE_PLANE",
        "group": group_name,
        "native_surface_world_m": list(surface),
        "native_surface_normal_world": list(normal),
        "plane_origin_world_m": list(plane_point),
        "normal_clearance_m": clearance_m,
        "base_layer": base_layer,
        "converted_native_curve_points": converted_count,
        "max_control_projection_error_canvas": control_projection_error,
        "interpolated_curve_projection_requires_visual_review": True,
        "wrist_and_anatomical_arm_validated": False,
        "whole_hand_collision_pass": False,
        "contact_pass": False,
    }
