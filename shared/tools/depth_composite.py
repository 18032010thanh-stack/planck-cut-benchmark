"""Bounded warehouse atmosphere from this variant's own Blender depth passes.

No reference picture is read. All scalar parameters are the fixed, reviewed
pilot. The optional effect is bound to the current beauty frame provenance.
"""
from pathlib import Path
import hashlib
import json
import time

import numpy as np
from PIL import Image, ImageFilter


PARAMETERS = {
    'haze_density_per_m': .018,
    'haze_start_m': 2.5,
    'haze_opacity_cap': .24,
    'airlight_srgb': [.88, .85, .79],
    'sky_white_srgb': [1., 1., 1.],
    'actor_protect_dilate_radius_at_360': 1.,
    'actor_protect_feather_sigma_at_360': .65,
    'sky_edge_sigma_at_360': .35,
    'glow_sigma_at_360': [3.2, 9.],
    'glow_linear_strengths': [.18, .06],
    'glow_color_linear': [1., .96, .88],
    'first_frame': 200,
    'full_weight_last_frame': 335,
    'fade_last_frame': 356,
}


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def srgb_linear(x):
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)


def linear_srgb(x):
    return np.where(x <= .0031308, x * 12.92,
                    1.055 * np.maximum(x, 0) ** (1 / 2.4) - .055)


def blur(mask, radius):
    im = Image.fromarray(np.round(np.clip(mask, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)),
                      dtype=np.float64) / 255


def frame_weight(frame):
    if frame < PARAMETERS['first_frame'] or frame > PARAMETERS['fade_last_frame']:
        return 0.
    if frame <= PARAMETERS['full_weight_last_frame']:
        return 1.
    span = PARAMETERS['fade_last_frame'] - PARAMETERS['full_weight_last_frame']
    t = (PARAMETERS['fade_last_frame'] - frame) / span
    return t * t * (3 - 2 * t)


def composite(rgb8, depth_mm, actor_mask, roof_sky_scope, weight=1.):
    """Apply the one fixed formula. Pixel arrays must already match exactly."""
    if rgb8.ndim != 3 or rgb8.shape[2] != 3:
        raise ValueError('Expected an RGB picture')
    shape = rgb8.shape[:2]
    if any(a.shape != shape for a in (depth_mm, actor_mask, roof_sky_scope)):
        raise ValueError('Depth, actor ID and roof scope must match beauty pixels')
    if depth_mm.dtype != np.uint16 or actor_mask.dtype != np.uint8:
        raise ValueError('Expected uint16 millimetres and uint8 actor coverage')
    if roof_sky_scope.dtype != np.bool_:
        raise ValueError('Roof scope must be the Blender-camera geometric predicate')
    if not 0 <= weight <= 1:
        raise ValueError('Atmosphere weight must be within zero and one')
    if weight == 0:
        return rgb8.copy(), {'weight': 0., 'actor_max_channel_delta_8bit': 0}

    scale = shape[1] / 360.
    rgb = rgb8.astype(np.float64) / 255
    infinite = depth_mm == 65535
    # Only actual upward rays through the roof footprint can become white sky.
    # Infinite-depth gaps at windows or machinery do not become white speckles.
    sky = infinite & roof_sky_scope
    z = depth_mm.astype(np.float64) * .001
    actor_binary = (actor_mask > 2).astype(np.uint8) * 255
    radius = max(1, round(PARAMETERS['actor_protect_dilate_radius_at_360'] * scale))
    dilated = np.asarray(Image.fromarray(actor_binary).filter(
        ImageFilter.MaxFilter(radius * 2 + 1)), dtype=np.float64) / 255
    protect = np.maximum(dilated, blur(
        dilated, PARAMETERS['actor_protect_feather_sigma_at_360'] * scale))
    finite_z = np.where(infinite, PARAMETERS['haze_start_m'], z)
    haze = np.clip(1 - np.exp(-PARAMETERS['haze_density_per_m'] *
                    np.maximum(finite_z - PARAMETERS['haze_start_m'], 0)),
                   0, PARAMETERS['haze_opacity_cap']) * (1 - protect) * weight
    linear = srgb_linear(rgb)
    air = srgb_linear(np.asarray(PARAMETERS['airlight_srgb']))
    result = linear * (1 - haze[:, :, None]) + air * haze[:, :, None]
    sky_alpha = blur(sky.astype(float), PARAMETERS['sky_edge_sigma_at_360'] * scale)
    sky_alpha *= (1 - protect) * weight
    white = np.asarray(PARAMETERS['sky_white_srgb'])
    result = result * (1 - sky_alpha[:, :, None]) + white * sky_alpha[:, :, None]
    glow = np.zeros(shape, dtype=np.float64)
    for sigma, strength in zip(PARAMETERS['glow_sigma_at_360'],
                               PARAMETERS['glow_linear_strengths']):
        glow += blur(sky.astype(float), sigma * scale) * strength
    glow *= (1 - protect) * weight
    result += glow[:, :, None] * np.asarray(PARAMETERS['glow_color_linear'])
    result8 = np.round(np.clip(linear_srgb(result), 0, 1) * 255).astype(np.uint8)
    # Restore the complete dilated actor core exactly, including black outlines.
    core = dilated > .5
    result8[core] = rgb8[core]
    delta = int(np.abs(result8[core].astype(np.int16) -
                       rgb8[core].astype(np.int16)).max()) if core.any() else 0
    return result8, {
        'weight': weight, 'actor_protected_pixels': int(core.sum()),
        'actor_max_channel_delta_8bit': delta,
        'infinite_depth_pixels': int(infinite.sum()),
        'roof_sky_pixels': int(sky.sum()),
        'haze_opacity_max': float(haze.max()),
    }


class DepthComposite:
    def __init__(self, directory, variant, size, frame_manifest):
        self.directory = Path(directory).resolve()
        self.size = tuple(size)
        self.variant = variant
        self.manifest_path = self.directory / 'DEPTH_MANIFEST.json'
        self.manifest = json.loads(self.manifest_path.read_text())
        m = self.manifest
        if m.get('variant') != variant or tuple(m.get('resolution', [])) != self.size:
            raise ValueError('Depth variant/resolution differs from beauty')
        if m.get('fps') != 24 or m.get('depth_units') != 'millimetres':
            raise ValueError('Unexpected depth temporal/physical units')
        if m.get('sky_value') != 65535:
            raise ValueError('Unexpected infinity sentinel')
        self.rows = {int(r['frame']): r for r in m['frames']}
        required = set(range(PARAMETERS['first_frame'], PARAMETERS['fade_last_frame'] + 1))
        if len(self.rows) != len(m['frames']) or set(self.rows) != required:
            raise ValueError('Depth coverage must contain each frame200–356 exactly once')
        beauty_rows = json.loads(Path(frame_manifest).read_text())
        if not isinstance(beauty_rows, list):
            raise ValueError('Expected the verified assembly frame ledger')
        beauty = {int(r['frame']): r for r in beauty_rows}
        for frame in required:
            if beauty.get(frame, {}).get('source_id') != m.get('beauty_source_id'):
                raise ValueError(f'Depth/beauty scene identity differs at frame{frame}')
        self.records = []
        self.total_seconds = 0.
        self.receipt = {
            'variant': variant, 'manifest_sha256': sha256(self.manifest_path),
            'source_scene_sha256': m['source_scene_sha256'],
            'beauty_source_id': m['beauty_source_id'],
            'resolution': list(self.size), 'parameters': PARAMETERS,
            'source_reference_used_in_transform': False,
            'depth_quantization_mm': 1,
            'maximum_depth_rounding_error_mm': .5,
            'sky_scope': 'Upward camera ray intersects actual roof plane within its footprint',
            'frames': self.records,
        }

    def applies(self, frame):
        return PARAMETERS['first_frame'] <= frame <= PARAMETERS['fade_last_frame']

    def process(self, picture, frame):
        start = time.perf_counter()
        row = self.rows[frame]
        relative = Path(row['path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Unsafe depth file path')
        path = self.directory / relative
        if path.stat().st_size != row['bytes'] or sha256(path) != row['sha256']:
            raise ValueError(f'Depth file integrity failed at frame{frame}')
        with np.load(path, allow_pickle=False) as data:
            if int(data['frame'].item()) != frame:
                raise ValueError('Depth frame index differs')
            if tuple(data['resolution'].tolist()) != self.size:
                raise ValueError('Depth array resolution differs')
            if str(data['source_scene_sha256'].item()) != self.manifest['source_scene_sha256']:
                raise ValueError('Depth file came from a different packed scene')
            camera_hash = str(data['camera_hash'].item())
            if camera_hash != row['camera_hash']:
                raise ValueError('Camera metadata differs from depth manifest')
            result, metrics = composite(np.asarray(picture.convert('RGB')),
                data['depth_mm'], data['actor_mask'], data['roof_sky_scope'],
                frame_weight(frame))
        elapsed = time.perf_counter() - start
        self.total_seconds += elapsed
        self.records.append({'frame': frame, 'path': row['path'],
            'sha256': row['sha256'], 'camera_hash': camera_hash,
            'composite_seconds': elapsed, **metrics})
        self.receipt['composite_seconds'] = self.total_seconds
        return Image.fromarray(result)
