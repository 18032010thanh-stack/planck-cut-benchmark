"""Licensed cloud detail, separate from the authored sky colour palette.

Only original CC0 HDR pixels enter this helper. The late Belfast texture
contains a strong, broad illumination field; using its luminance divided
only by a latitude average misidentifies that field as large opaque clouds.
An orientation-independent local log-luminance residual retains small real
wisps without copying a source-video sky. The scalar derivative is packed
and checked across the native .blend save/reopen boundary.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

SCHEMA = 'V01_LICENSED_CLOUD_STRUCTURE_R12'
LATE_IMAGE_NAME = 'S16 Belfast licensed cloud-detail scalar R12'
BELFAST_SHA256 = '273003109ca1cfb798ce6b96e09ac8440f763d0ef0c376bbe77492613540b4a3'


def remap_palette_altitudes(palette):
    """Preserve measured palette heights after the rigid lens/pitch correction.

    The old sparse colour knots were measured through the 43mm camera. Move
    those angular knots to the corrected 28mm camera's same screen heights;
    preserve every fitted RGB value. This defines a fixed world atmosphere,
    not a camera-facing colour card. S16 bearing and lens remain constant.
    """
    from .beach_camera_refinement import CAMERA_PITCH, LENS_MM
    old_pitch = math.atan2(.045, math.hypot(.25, 5.5))
    result=[]
    for old_z, color in palette:
        if old_z >= .99999:
            new_z=1.
        else:
            slope=math.tan(math.asin(old_z)-old_pitch)*43./LENS_MM
            new_z=max(0.,math.sin(CAMERA_PITCH+math.atan(slope)))
        if result and abs(new_z-result[-1][0])<1e-8:
            result[-1]=(new_z,tuple(color))
        else:
            result.append((new_z,tuple(color)))
    if any(b[0]<=a[0] for a,b in zip(result,result[1:])):
        raise RuntimeError('S16 palette angular mapping must remain monotonic')
    return result


def local_cloud_detail(rgb_bottom_up):
    """Return a byte scalar map from a linear, bottom-up equirectangular HDR.

    Downsample by exact area averaging to 1024x512 for the locked 2K input.
    Longitude wraps; latitude reflects across the poles. A Gaussian with
    8.44deg horizontal / 4.22deg vertical sigma removes broad illumination.
    Positive/negative residuals both survive: no painted cloud silhouettes.
    """
    rgb = np.asarray(rgb_bottom_up, dtype=np.float32)
    if rgb.shape != (1024, 2048, 3) or not np.isfinite(rgb).all() or rgb.min() < 0:
        raise ValueError('Cloud detail requires the finite locked 2K linear HDR')
    small = rgb.reshape(512, 2, 1024, 2, 3).mean(axis=(1, 3))
    luma = small @ np.array((.2126, .7152, .0722), dtype=np.float32)
    logarithm = np.log(np.maximum(luma, 1e-4))
    # Mirror the full latitude domain before filtering, not a periodic
    # north/south seam which could drag ground light through the zenith.
    extended = np.concatenate((logarithm, logarithm[::-1]), axis=0)
    ky = np.fft.fftfreq(extended.shape[0])[:, None]
    kx = np.fft.rfftfreq(extended.shape[1])[None, :]
    kernel = np.exp(-2*np.pi*np.pi*((12*ky)**2 + (24*kx)**2))
    broad = np.fft.irfft2(np.fft.rfft2(extended)*kernel, s=extended.shape)[:512]
    residual = logarithm-broad
    mask = np.clip(.5 + residual/.30, 0., 1.)
    # The lower hemisphere is not cloud evidence. Keep its response neutral;
    # physical sky/horizon and scene geometry provide the ground instead.
    mask[:256] = .5
    encoded = np.round(mask*255).astype(np.uint8)
    proof = {'schema': SCHEMA, 'method': 'local log-luminance residual of licensed HDR',
             'input_shape': list(rgb.shape), 'output_shape': list(encoded.shape),
             'gaussian_sigma_degrees_xy': [8.4375, 4.21875],
             'log_residual_full_range': .30,
             'upper_hemisphere_residual_p10_p50_p90': np.percentile(residual[256:], [10,50,90]).tolist(),
             'mask_uint8_sha256': hashlib.sha256(encoded.tobytes()).hexdigest(),
             'source_video_pixels': False, 'visual_pass': False}
    return encoded, proof


def build_late_cloud_image(asset_root):
    """Build only on the GitHub Blender runner; no local scene rendering."""
    import bpy
    existing = bpy.data.images.get(LATE_IMAGE_NAME)
    if existing:
        return existing, json.loads(existing['cloud_structure_provenance'])
    path = Path(asset_root)/'sky/belfast_sunset_puresky_2k.hdr'
    if hashlib.sha256(path.read_bytes()).hexdigest() != BELFAST_SHA256:
        raise RuntimeError('Belfast cloud structure source digest changed')
    source = bpy.data.images.load(str(path), check_existing=True)
    width, height = map(int, source.size)
    pixels = np.empty(width*height*4, dtype=np.float32)
    source.pixels.foreach_get(pixels)
    encoded, proof = local_cloud_detail(pixels.reshape(height, width, 4)[..., :3])
    image = bpy.data.images.new(LATE_IMAGE_NAME, width=1024, height=512,
                                alpha=True, float_buffer=False)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'STRAIGHT'
    rgba = np.ones((512,1024,4), dtype=np.float32)
    rgba[..., :3] = encoded[..., None].astype(np.float32)/255.
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    proof.update({'source_sha256': BELFAST_SHA256,
                  'source_page': 'https://polyhaven.com/a/belfast_sunset_puresky',
                  'license': 'CC0-1.0', 'redistribution': True,
                  'source_image': source.name, 'native_image': image.name,
                  'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'status': 'CANDIDATE_NATIVE_IMAGE_REOPEN_AND_MOTION_QA_PENDING'})
    image['cloud_structure_provenance'] = json.dumps(proof, sort_keys=True)
    return image, proof
