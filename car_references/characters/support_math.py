"""Small, dependency-free construction checks for authored 2D characters.

These functions operate on explicit metric construction, never on projected
limb lengths.  Foreshortening can shorten a drawing without shortening a bone.
No solver here changes an authored contour or claims that its result is pretty.
"""
from __future__ import annotations

import math


class ConstructionError(ValueError):
    """A requested pose is not established by the supplied construction."""


def _v(value):
    if len(value) != 3:
        raise ConstructionError("A world point must have exactly three coordinates")
    result = tuple(float(x) for x in value)
    if not all(math.isfinite(x) for x in result):
        raise ConstructionError("Non-finite construction coordinate")
    return result


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(a, scale):
    return tuple(x * scale for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    a = _v(a)
    n = length(a)
    if n <= 1e-12:
        raise ConstructionError("A zero vector has no direction")
    return mul(a, 1.0 / n)


def solve_two_bone(root, target, pole, upper_m, lower_m):
    """Return an elbow/knee on the sphere intersection, preserving both bones.

    ``pole`` is a world point defining the intended bend side, not a guessed
    camera-facing left/right label.  Unreachable targets and ambiguous poles
    fail; the target is never clamped and a limb is never stretched to reach it.
    At a fully straight/folded singularity the pole is unnecessary.
    """
    root, target, pole = _v(root), _v(target), _v(pole)
    upper_m, lower_m = float(upper_m), float(lower_m)
    if not all(math.isfinite(x) and x > 0 for x in (upper_m, lower_m)):
        raise ConstructionError("Bone lengths must be finite positive metres")
    delta = sub(target, root)
    distance = length(delta)
    tolerance = 1e-10 * max(upper_m, lower_m, 1.0)
    if distance <= tolerance:
        raise ConstructionError("Coincident root/target needs an explicit folded-pose drawing")
    if distance > upper_m + lower_m + tolerance:
        raise ConstructionError("Contact is out of reach; change pose/placement, never stretch the arm")
    if distance < abs(upper_m - lower_m) - tolerance:
        raise ConstructionError("Contact is inside the two-bone reach envelope")
    axis = mul(delta, 1.0 / distance)
    along = (upper_m * upper_m - lower_m * lower_m + distance * distance) / (2 * distance)
    height_sq = upper_m * upper_m - along * along
    if height_sq < -tolerance:
        raise ConstructionError("Inconsistent sphere intersection")
    height = math.sqrt(max(0.0, height_sq))
    centre = add(root, mul(axis, along))
    if height <= tolerance:
        joint = centre
    else:
        pole_vector = sub(pole, centre)
        lateral = sub(pole_vector, mul(axis, dot(pole_vector, axis)))
        if length(lateral) <= tolerance:
            raise ConstructionError("Bend side is ambiguous; supply a non-collinear pole")
        joint = add(centre, mul(unit(lateral), height))
    residuals = [abs(length(sub(joint, root)) - upper_m),
                 abs(length(sub(target, joint)) - lower_m)]
    if max(residuals) > 1e-8:
        raise ConstructionError("Two-bone numerical residual exceeded 10 nanometres")
    return {"root_world_m": list(root), "joint_world_m": list(joint),
            "target_world_m": list(target), "bone_lengths_m": [upper_m, lower_m],
            "length_residuals_m": residuals,
            "status": "METRIC_CONSTRUCTION_ONLY_NATIVE_POSE_REVIEW_REQUIRED"}


def check_bone_lengths(joints, bones, tolerance_fraction=0.01):
    """Compare named 3D joints against explicitly supplied actor rest lengths.

    Missing joints remain missing.  An unobserved/hidden joint is not silently
    inferred from a shoe outline, a prop locator, or a screen pixel.
    """
    if not math.isfinite(tolerance_fraction) or tolerance_fraction < 0:
        raise ConstructionError("Invalid bone-length tolerance")
    checked, missing, failures = [], [], []
    for bone in bones:
        a, b, expected = bone["from"], bone["to"], float(bone["length_m"])
        if not math.isfinite(expected) or expected <= 0:
            raise ConstructionError("Invalid rest length")
        if a not in joints or b not in joints:
            missing.append([a, b])
            continue
        actual = length(sub(_v(joints[a]), _v(joints[b])))
        relative = abs(actual / expected - 1.0)
        row = {"bone": [a, b], "actual_m": actual, "rest_m": expected,
               "relative_error": relative}
        checked.append(row)
        if relative > tolerance_fraction:
            failures.append(row)
    status = "FAILED" if failures else "INCOMPLETE" if missing else "CONSTRUCTION_VALID"
    return {"status": status, "checked": checked, "missing": missing,
            "failures": failures, "visual_pass": False, "motion_pass": False}


def check_surface_contact(point_world, surface_point_world, normal_world,
                          desired_gap_m=0.0, gap_tolerance_m=0.003,
                          tangent_tolerance_m=0.01):
    """Check an authored contact against an already verified native surface hit.

    The caller must retain mesh, polygon, frame and evaluated-matrix evidence.
    A surface-normal claim is deliberately not inferred from an anchor rotation.
    This local contact test is not a whole-hand/body collision test.
    """
    point, surface = _v(point_world), _v(surface_point_world)
    normal = unit(normal_world)
    scalars = (desired_gap_m, gap_tolerance_m, tangent_tolerance_m)
    if not all(math.isfinite(x) for x in scalars) or min(scalars[1:]) < 0:
        raise ConstructionError("Invalid contact tolerance")
    delta = sub(point, surface)
    gap = dot(delta, normal)
    tangent = length(sub(delta, mul(normal, gap)))
    valid = abs(gap - desired_gap_m) <= gap_tolerance_m and tangent <= tangent_tolerance_m
    return {"status": "CONTACT_POINT_VALID" if valid else "FAILED",
            "signed_gap_m": gap, "tangent_error_m": tangent,
            "visual_pass": False, "whole_hand_collision_pass": False}


def check_uniform_scale(scale, tolerance=1e-6):
    """Reject width/height squashing as a substitute for a new head or pose view."""
    xyz = _v(scale)
    if min(xyz) <= 0:
        raise ConstructionError("Mirroring/reflection requires its own authored-view contract")
    if max(xyz) - min(xyz) > tolerance * max(xyz):
        raise ConstructionError("Anisotropic actor scale would alter the authored proportions")
    return sum(xyz) / 3.0


def check_eye_axis(near_uv, far_uv, expected_delta_uv, tolerance_uv):
    """Compare eye placement with the authored view's own axis, not global Y.

    A tilted or foreshortened head need not have equal image-space eye heights.
    Solid heavy-lid eyes (the V01 owner) have no measurable iris target; this
    alignment check never labels their gaze correct.
    """
    values = [*near_uv, *far_uv, *expected_delta_uv, tolerance_uv]
    if len(near_uv) != 2 or len(far_uv) != 2 or len(expected_delta_uv) != 2:
        raise ConstructionError("Eye axis requires two-dimensional head-local points")
    if not all(math.isfinite(float(x)) for x in values) or tolerance_uv < 0:
        raise ConstructionError("Invalid eye axis data")
    measured = [float(near_uv[i]) - float(far_uv[i]) for i in range(2)]
    residual = math.hypot(*(measured[i] - expected_delta_uv[i] for i in range(2)))
    return {"status": "AXIS_VALID" if residual <= tolerance_uv else "FAILED",
            "residual_head_units": residual, "gaze_pass": False}
