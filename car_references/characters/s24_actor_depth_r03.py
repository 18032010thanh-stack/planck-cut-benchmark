"""Keep the source-cropped S24 trousers in front of actual native pavement.

AG F622 exposed a real ground intersection at image y935 even though the
authored trousers continued past the crop. The inherited seller locator is
a ground reference, not evidence that this editorial figure has visible feet
there. This helper limits the common actor/cash depth using actual pavement
below an off-image continuation sample. It neither moves that locator nor
adds feet, a floor, a mask, or a camera adjustment.
"""
from __future__ import annotations

import math
import os

SCHEMA = "CAR_V01_S24_CROPPED_ACTOR_DEPTH_R03"
CROP_GUARD_Y = 980.0
MINIMUM_CLEARANCE_M = 0.005
REFERENCE_CAMERA_HEIGHT_ABOVE_PAVEMENT_M = 1.45  # AG camera1.59 minus actual walk0.14.
CANONICAL_TROUSER_END_Y = 1200.0


def limit_depth(stand_depth, camera_z, samples, clearance=MINIMUM_CLEARANCE_M):
    """Pure bound for a camera ray whose local camera Z component is -1.

    Samples are (world ray Z per camera-depth metre, native ground height).
    This is a visibility bound on cropped artwork, never a foot contact.
    """
    values = [float(stand_depth), float(camera_z), float(clearance)]
    if not all(math.isfinite(v) for v in values) or stand_depth <= 0 or clearance <= 0:
        raise ValueError("A cropped actor needs finite positive depth and clearance")
    limits = []
    for ray_z, ground_z in samples:
        ray_z, ground_z = float(ray_z), float(ground_z)
        if not math.isfinite(ray_z + ground_z) or ray_z >= -1.e-6:
            raise ValueError("The source lower crop must look down toward native pavement")
        depth = (camera_z-ground_z-clearance)/-ray_z
        if depth <= 0:
            raise ValueError("Native pavement reaches or exceeds the camera crop ray")
        limits.append(depth)
    if not limits:
        raise ValueError("Cropped actor depth requires actual native pavement samples")
    return min(float(stand_depth), *limits)


def prepare(scene, frame):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Cropped actor depth is evaluated in GitHub Blender only")
    from .s24_editorial_placement_r01 import placement_at, transform_canvas
    from .contact_planes_r02 import _canvas_ray
    # This is the existing read-only evaluated-triangle ground observer. It
    # accepts the current fixed-union pavement and never edits its geometry.
    from ..video01.s24_metric_camera_r17 import _ground
    import bpy
    placement = placement_at(frame)
    end_y = transform_canvas((270.0, CANONICAL_TROUSER_END_Y), frame)[1]
    if end_y <= CROP_GUARD_Y + 8.0:
        raise RuntimeError("Authored trouser continuation no longer extends beyond the source crop")
    bpy.context.view_layer.update()
    stands = [o for o in scene.objects if o.get("interaction_id") == "seller_reaction_stand"]
    if len(stands) != 1:
        raise RuntimeError("Cropped seller needs the original unique native stand locator")
    camera = scene.camera
    origin = camera.matrix_world.translation.copy()
    stand = stands[0]
    stand_depth = -(camera.matrix_world.inverted() @ stand.matrix_world.translation).z
    ground = _ground(scene)
    stand_height, stand_surface = ground["ray"](stand.matrix_world.translation.x,
                                                stand.matrix_world.translation.y)
    if abs(stand_height-stand.matrix_world.translation.z) > .003:
        raise RuntimeError("The retained seller locator is no longer on actual native pavement")
    clearance = (MINIMUM_CLEARANCE_M * (origin.z-stand_height) /
                 REFERENCE_CAMERA_HEIGHT_ABOVE_PAVEMENT_M)
    if not math.isfinite(clearance) or clearance <= 0:
        raise RuntimeError("Native camera must remain above the retained pavement")
    samples = []
    for canonical_x in (208.0, 329.0):
        x = transform_canvas((canonical_x, 480.0), frame)[0]
        ray = _canvas_ray(scene, (x, CROP_GUARD_Y))
        height, surface = stand_height, stand_surface
        # The finite native sidewalk may cross a curb in a new camera view.
        # Resolve the actual upward surface at the ray intersection instead
        # of assuming the source locator's height across the entire pavement.
        for _ in range(4):
            if ray.z >= -1.e-6:
                raise RuntimeError("S24 crop ray cannot meet forward native pavement")
            depth = (origin.z-height)/-ray.z
            if depth <= 0:
                raise RuntimeError("S24 crop ray cannot meet forward native pavement")
            point = origin+ray*depth
            next_height, surface = ground["ray"](point.x, point.y)
            if abs(next_height-height) < 1.e-6:
                height = next_height
                break
            height = next_height
        else:
            raise RuntimeError("Actual pavement height did not converge at the cropped trouser ray")
        samples.append({"canvas": [x, CROP_GUARD_Y], "world_ray_z_per_depth_m": float(ray.z),
                        "ground_height_m": float(height), "surface": surface,
                        "actual_ground_ray_point_world_m": list(point)})
    depth = limit_depth(stand_depth, origin.z,
                        [(s["world_ray_z_per_depth_m"], s["ground_height_m"]) for s in samples],
                        clearance=clearance)
    for sample in samples:
        ray = _canvas_ray(scene, sample["canvas"])
        point = origin+ray*depth
        height, owner = ground["ray"](point.x, point.y)
        gap = point.z-height
        if gap < clearance-1.e-6:
            raise RuntimeError("The source crop remains occluded by current native pavement")
        sample.update({"actor_continuation_world_m": list(point),
                       "actual_pavement_below_actor": owner,
                       "vertical_clearance_m": float(gap)})
    return {"schema": SCHEMA, "frame": int(frame), "actor_depth_m": float(depth),
            "stand_depth_m": float(stand_depth), "depth_ratio_from_stand": float(depth/stand_depth),
            "depth_guide_object": stand.name, "placement": placement,
            "crop_guard_y_canvas": CROP_GUARD_Y,
            "crop_clearance_m": clearance,
            "clearance_scales_with_native_camera_to_pavement_height": True,
            "authored_trouser_end_y_canvas": end_y,
            "actual_pavement_sha256": ground["sha256"], "samples": samples,
            "existing_environment_and_camera_moved": False,
            "support_or_hidden_feet_inferred_as_contacts": False,
            "metric_anatomy_pass": False, "native_visual_pass": False,
            "status": "CROPPED_ART_DEPTH_CANDIDATE_REQUIRES_NATIVE_IMAGE_REVIEW"}
