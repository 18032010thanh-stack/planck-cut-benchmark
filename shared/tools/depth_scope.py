"""Variant-neutral geometry/serialization for own-render warehouse depth passes.

The aperture predicate is the reviewed V2 pilot formula. It consumes each
variant's own camera and roof footprint; it contains no asset geometry or
reference-video pixels.
"""
import hashlib
import json
import numpy as np

SKY_THRESHOLD_M = 1e8
SKY_VALUE = 65535
MAX_FINITE_M = 65.534


def canonical_hash(value):
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def roof_aperture_scope(depth_m, camera_matrix_world, camera_view_frame,
                        roof_plane_z, footprint_xy, sky_threshold_m=SKY_THRESHOLD_M):
    z = np.asarray(depth_m, dtype=np.float64)
    height, width = z.shape
    matrix = np.asarray(camera_matrix_world, dtype=np.float64)
    frame = np.asarray(camera_view_frame, dtype=np.float64)
    x, y = np.meshgrid((np.arange(width) + .5) / width,
                       (np.arange(height) + .5) / height)
    local = np.stack((frame[:, 0].min() + x * np.ptp(frame[:, 0]),
                      frame[:, 1].min() + (1 - y) * np.ptp(frame[:, 1]),
                      np.full_like(x, frame[0, 2])), axis=-1)
    direction = local @ matrix[:3, :3].T
    origin = matrix[:3, 3]
    upward = direction[:, :, 2] > 1e-8
    distance = np.divide(roof_plane_z - origin[2], direction[:, :, 2],
                         out=np.full_like(z, np.inf), where=upward)
    with np.errstate(invalid='ignore'):
        intersection = origin + direction * distance[:, :, None]
    xmin, xmax, ymin, ymax = footprint_xy
    footprint = (upward & np.isfinite(distance) & (distance > 0)
                 & (intersection[:, :, 0] >= xmin)
                 & (intersection[:, :, 0] <= xmax)
                 & (intersection[:, :, 1] >= ymin)
                 & (intersection[:, :, 1] <= ymax))
    infinite = (~np.isfinite(z)) | (z >= sky_threshold_m)
    return infinite & footprint, infinite, footprint


def encode_depth_mm(depth_m):
    z = np.asarray(depth_m, dtype=np.float64)
    infinite = (~np.isfinite(z)) | (z >= SKY_THRESHOLD_M)
    finite = ~infinite
    if np.any(finite & (z <= 0)):
        raise ValueError('Nonpositive finite Z cannot be silently encoded as world infinity')
    if np.any(finite & (z > MAX_FINITE_M)):
        raise ValueError('Finite depth exceeds65.534m; refusing silent saturation that would violate0.5mm error bound')
    result = np.full(z.shape, SKY_VALUE, dtype=np.uint16)
    result[finite] = np.rint(z[finite] * 1000).astype(np.uint16)
    error_mm = float(np.max(np.abs(result[finite].astype(np.float64) - z[finite] * 1000))) if finite.any() else 0.
    if error_mm > .50000001:
        raise ValueError('Depth quantization error exceeds half a millimetre')
    return result, {'finite_pixels': int(finite.sum()), 'world_infinite_pixels': int(infinite.sum()),
                    'finite_depth_max_m': float(z[finite].max()) if finite.any() else None,
                    'max_rounding_error_mm': error_mm, 'finite_depth_saturated_pixels': 0}


def encode_actor_mask(alpha):
    return np.where(np.asarray(alpha) > .01, 255, 0).astype(np.uint8)
