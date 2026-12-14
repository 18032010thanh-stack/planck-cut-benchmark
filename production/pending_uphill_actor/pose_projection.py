"""Pure geometry preparation: fit a fixed seated spine to a source-view ray.

No scene, camera, actor, timeline, render or approval. All inputs must share
one rigid vehicle-local coordinate system. Hidden pelvis/depth are explicit
inferences; the later native canary owns their visible/contact validation.
"""
import math

from motion_master.solve import add, sub, mul, dot, length, unit


def fit_spine_to_ray(origin, direction, pelvis, preferred_neck, *,
                     spine_m=.400, head_link_m=.240, minimum_distance_m=.025):
    """Choose a positive ray/sphere solution without stretching torso links.

    The source neck location defines the ray. A supplied seated pelvis defines
    a sphere with radius spine+head_link. The preferred neck selects between
    valid depth solutions; it does not replace the source ray with a new aim.
    """
    if not (spine_m > 0 and head_link_m > 0 and minimum_distance_m > 0):
        raise ValueError('Positive metre-space link lengths are required')
    for value in (origin, direction, pelvis, preferred_neck):
        if len(value) != 3 or not all(math.isfinite(float(x)) for x in value):
            raise ValueError('Finite three-dimensional input points required')
    ray = unit(direction)
    offset = sub(origin, pelvis)
    b = dot(offset, ray)
    radius = spine_m + head_link_m
    discriminant = b*b - (dot(offset, offset) - radius*radius)
    if discriminant < -1e-10:
        raise ValueError('The observed neck ray is outside the fixed seated spine reach')
    root = math.sqrt(max(0., discriminant))
    candidates = []
    for distance in sorted(set((-b-root, -b+root))):
        if distance <= minimum_distance_m:
            continue
        neck = add(origin, mul(ray, distance))
        if neck[2] <= pelvis[2]:
            continue
        candidates.append((length(sub(neck, preferred_neck)), distance, neck))
    if not candidates:
        raise ValueError('No positive, upright seated neck solution on the observed ray')
    _, distance, neck = min(candidates)
    axis = unit(sub(neck, pelvis))
    chest = add(pelvis, mul(axis, spine_m))
    return dict(pelvis=tuple(pelvis), chest=chest, neck=neck,
                ray_distance_m=distance, spine_m=spine_m, head_link_m=head_link_m,
                alternative_necks=[row[2] for row in candidates],
                status='CANDIDATE_GEOMETRY_NOT_NATIVE_CONTACT_OR_VISUAL_APPROVAL')
