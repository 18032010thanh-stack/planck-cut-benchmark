"""S08 shared-lens camera and one static context calibration candidate.

The 38 mm R12 lens was an authoring prior, not reference-camera metadata.
One focal length, three bounded 6-DOF camera keys and two common road-frame
parameters reduce the actual source optics/glass/road conflict.  The locked
E46 and the R12 integrated rear-axle trajectory are unchanged.

This module is a native-canary candidate, not a visual or motion pass.  In
particular, F156 body bounds and the incoming transition remain open.  The
world must be authored once at F166 with this same calibration: keeping the
old 38 mm-derived facade coordinates would move the left skyline into the
middle of the image.  All world coordinates are then fixed for the shot.
No source pixels are loaded or used as production textures.
"""
import math

from . import location_sunset_context as _baseline


SCHEMA = 'V01_S08_R13_SHARED_LENS_STATIC_WORLD_CANDIDATE'
STATUS = 'PENDING_NATIVE_F156_F166_F181_AND_CONTIGUOUS_MOTION_REVIEW'
LENS_MM = 21.500909575982764
SENSOR_HEIGHT_MM = 36.0
AUTHORING_FRAME = 166.0
FRAME_RANGE = (144, 185)
ROAD_YAW = 0.1685684316537582
ROAD_LATERAL_M = -0.08402579425825721

# World-axis camera offset XYZ, heading, pitch, roll.  F156/166/181 are
# fitted jointly to independently observed source optics, upper glass,
# lower-confidence tire contacts and ground markings.  F144/185 are
# adjacent-velocity extensions under the source transitions, not new data.
CAMERA_KEYS = (
    (144, (2.171915443615963, -5.330065178769199, 1.1263846219450775,
           2.0297653629533414, -0.07488477985024303, -0.08033485185274152)),
    (156, (2.152698209196809, -5.019031671648994, 1.0915817254561788,
           2.0384002182866654, -0.058549006646663675, -0.08136392492540233)),
    (166, (2.136683847180848, -4.759837082382157, 1.0625793117154299,
           2.0455959310644354, -0.04493586231034755, -0.08222148581928634)),
    (181, (2.1089336890742265, -4.4299160501092825, 1.0650462512544736,
           2.0529709515840824, -0.019683594194606545, -0.07327158114473543)),
    (185, (2.101533646912461, -4.341937108169849, 1.0657041017982185,
           2.054937623722655, -0.012949656030408943, -0.07088493989818853)),
)
_CHANNELS = tuple(tuple((frame, values[index]) for frame, values in CAMERA_KEYS)
                  for index in range(6))


def sunset_road_state(frame, camera_drift=True):
    """Return the existing 7-tuple; car position/yaw/spin/steer stay exact."""
    frame = float(frame)
    if not math.isfinite(frame):
        raise ValueError('S08 camera frame must be finite')
    original = _baseline.sunset_road_state(frame, camera_drift=camera_drift)
    x, y, z, heading, pitch, roll = (
        _baseline._sample(channel, frame) for channel in _CHANNELS)
    if not camera_drift:
        heading, pitch, roll = CAMERA_KEYS[2][1][3:]
    position = original[0]
    location = (position[0] + x, position[1] + y, position[2] + z)
    forward = (math.cos(pitch) * math.cos(heading),
               math.cos(pitch) * math.sin(heading), math.sin(pitch))
    target = tuple(a + 8.0 * b for a, b in zip(location, forward))
    return (*original[:4], location, target, roll)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _unit(value):
    length = math.sqrt(_dot(value, value))
    if not math.isfinite(length) or length <= 1e-12:
        raise ValueError('Degenerate S08 camera axis')
    return tuple(component / length for component in value)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def camera_basis(frame=AUTHORING_FRAME, camera_drift=True):
    *_, location, target, roll = sunset_road_state(frame, camera_drift)
    forward = _unit(tuple(b - a for a, b in zip(location, target)))
    right = _unit(_cross(forward, (0.0, 0.0, 1.0)))
    up = _cross(right, forward)
    cosine, sine = math.cos(roll), math.sin(roll)
    return (location, forward,
            tuple(r * cosine + u * sine for r, u in zip(right, up)),
            tuple(u * cosine - r * sine for r, u in zip(right, up)))


def road_to_world(point):
    """One frame-independent rigid road/context transform."""
    x, y, z = point
    x += ROAD_LATERAL_M
    cosine, sine = math.cos(ROAD_YAW), math.sin(ROAD_YAW)
    return (cosine * x - sine * y, sine * x + cosine * y, z)


def world_to_road(point):
    x, y, z = point
    cosine, sine = math.cos(ROAD_YAW), math.sin(ROAD_YAW)
    return (cosine * x + sine * y - ROAD_LATERAL_M,
            -sine * x + cosine * y, z)


def world_root_pose():
    """Native context-root location and yaw; never apply to the car root."""
    return road_to_world((0.0, 0.0, 0.0)), ROAD_YAW


def project_world(point, frame=AUTHORING_FRAME, camera_drift=True):
    location, forward, right, up = camera_basis(frame, camera_drift)
    delta = tuple(p - c for p, c in zip(point, location))
    depth = _dot(delta, forward)
    if depth <= 1e-9:
        raise ValueError('S08 world point is behind the candidate camera')
    focal = 1920.0 * LENS_MM / SENSOR_HEIGHT_MM
    return (540.0 + focal * _dot(delta, right) / depth,
            960.0 - focal * _dot(delta, up) / depth)


def pixel_at_height(pixel, height):
    """Author a fixed world anchor once from the existing F166 observation.

    Metre-scale facade heights/bases/depths remain explicit scene priors.
    The inferred world positions and front widths must be recomputed when
    the authoring lens changes; they are not independent measurements.
    This function intentionally has no variable frame argument.
    """
    location, forward, right, up = camera_basis(AUTHORING_FRAME)
    focal = 1920.0 * LENS_MM / SENSOR_HEIGHT_MM
    ray = tuple(f + r * (pixel[0] - 540.0) / focal
                - u * (pixel[1] - 960.0) / focal
                for f, r, u in zip(forward, right, up))
    if abs(ray[2]) < 1e-12:
        raise ValueError('S08 authoring ray is parallel to its height plane')
    scale = (height - location[2]) / ray[2]
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError('S08 authoring anchor is behind the candidate camera')
    return world_to_road(tuple(c + scale * d for c, d in zip(location, ray)))


def calibration_receipt():
    return {
        'schema': SCHEMA, 'status': STATUS, 'lens_mm': LENS_MM,
        'lens_time_varying': False, 'lens_is_source_metadata': False,
        'sensor_height_mm': SENSOR_HEIGHT_MM,
        'road_yaw_rad': ROAD_YAW, 'road_lateral_m': ROAD_LATERAL_M,
        'world_authoring_frame': AUTHORING_FRAME,
        'world_geometry_frame_independent': True,
        'world_observations': 'Existing independently measured F166 roof/palm pixels',
        'world_inferences': 'Heights/bases/depths retained; positions/front widths recalibrated once',
        'camera_keys': [(frame, list(values)) for frame, values in CAMERA_KEYS],
        'car_first_four_state_fields_unchanged': True,
        'vehicle_mesh_deformed': False, 'reference_pixels_loaded': False,
        'native_visual_pass': False, 'motion_pass': False,
        'required_canaries': [156, 166, 181],
        'required_motion_range': list(FRAME_RANGE),
        'open_holdouts': [
            'F156 body bounds worsen from5.14px to13.74px coordinate RMS',
            'F152 interpolated road holdout is27.07px; incoming transition needs native review',
            'F156/F181 static facade/palm parallax after one F166 calibration',
            'Roofline and tire-contact identity/model correspondence',
        ],
    }
