"""Native low-cloud wrapper: fixed mass-preserving columns and shared transport.

Actual V316 retained smooth brown caps; AC R15 reduced them to a faint veil.
R16 keeps the fixed contours, weather and RF gaps, and preserves each retained
material column when compressing cap height. Direct solar plus diffuse sky
illumination uses the SAME material that supplies view optical depth.
No independent colour mask is used. The existing camera, solar direction,
wind, RGB transfer, opacity ceiling, physical vehicle lighting and high cirrus
remain unchanged. All production volume tables and packed images are built
only in GitHub Blender. Reference raster pixels never enter this pipeline.
Native image quality and continuous motion remain pending.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np


SCHEMA = 'V01_S16_R16_MASS_PRESERVING_COLUMN_VOLUME_R01'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
STATUS = 'COLUMN_MASS_CANDIDATE_PENDING_NATIVE_F300_F309_F316_AND_SOURCE_FPS_MOTION'
DRY_FRONT_START_FRAME = 318.0
DRY_FRONT_SCALE_OUTPUT_FRAMES = 4.6

# Historical R13 sparse centres retained for receipt/provenance compatibility.
# They DO NOT construct R14 production density; the new helper reads fixed
# nonconvex world contours from its SHA-locked JSON.
# Sparse semantic estimates from exact original frames, not pixel contours.
# Each tuple is (id, source frame, sunlit body cx/cy/width/height,
#               amber cap cx/cy/width/height, optical strength).
# Width/height are soft-support diameters; centre uncertainty~10px and
# diameter uncertainty~20percent.  Each pair describes one connected cloud
# body with an illuminated region and a denser shaded region.
MASS_OBSERVATIONS = (
    ('early_upper_body', 300, (427., 56., 210., 164.), (562., 61., 148., 116.), 5.2),
    ('early_top_fragment', 300, (472., -30., 164., 120.), (543., -18., 104., 88.), 4.2),
    ('left_upper_body', 309, (209., 70., 130., 118.), (260., 76., 88., 66.), 5.0),
    ('left_middle_body', 309, (236., 166., 132., 130.), (283., 133., 102., 88.), 5.2),
    ('left_lower_body', 309, (274., 242., 154., 115.), (329., 246., 90., 70.), 4.7),
    ('middle_upper_body', 309, (360., 119., 140., 84.), (418., 110., 96., 63.), 5.2),
    ('middle_lower_body', 309, (414., 236., 156., 104.), (467., 223., 100., 68.), 4.5),
    ('middle_vertical_body', 309, (495., 187., 114., 143.), (538., 215., 88., 87.), 5.0),
    ('right_upper_body', 309, (574., 127., 122., 123.), (637., 120., 104., 79.), 5.4),
    ('right_lower_body', 309, (569., 251., 145., 86.), (612., 239., 96., 61.), 4.8),
    ('far_right_upper_fragment', 309, (788., 120., 115., 76.), (832., 132., 65., 52.), 3.8),
    ('far_right_middle_fragment', 309, (852., 225., 139., 83.), (897., 215., 88., 58.), 3.8),
    ('far_right_lower_fragment', 309, (807., 266., 134., 74.), (847., 261., 89., 60.), 3.6),
    ('upper_cut_fragment', 309, (563., 15., 126., 107.), (612., 10., 87., 75.), 4.4),
)


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def recipe_contract():
    from .coastal_cloudlet_columns_r16 import producer_contract
    return {
        'schema': SCHEMA, 'sparse_geometry_source': producer_contract()['sparse_geometry_data_sha256'],
        'observations_are_exact_masks': False,
        'reference_sha256': REFERENCE_SHA256,
        'profile': 'Fixed sparse contours and clear bays with mass-preserving thin cap columns and coherent RF gaps',
        'body_source': 'Camera optical depth and weighted direct-plus-diffuse source integrated through the SAME density',
        'connected_density_producer': producer_contract(),
        'detail_source': 'Exact licensed CloudLayers4K saturation modulates material extinction only',
        'macro_support_depends_on_photographic_saturation': False,
        'transport': 'Existing fixed world low-plane velocity/bank, with one continuous world humidity formation front',
        'raw_depth_is_integrated_material_extinction': True,
        'output_R': 'effective depth/(1+effective depth); invert before weather evolution and slab transmission',
        'output_G': 'Bounded direct-plus-diffuse light moment divided by camera optical depth; no independent shade mask',
        'weather_evolution': {
            'front_start_output_frame': DRY_FRONT_START_FRAME,
            'front_scale_output_frames': DRY_FRONT_SCALE_OUTPUT_FRAMES,
            'law': 'd(tau)/dw=-2*max(0,w-w0)/scale^2*tau; no negative density or new cloud births',
            'real_weather_time_and_humidity_unmeasured': True,
        },
        'source_images_loaded': False, 'frame_image_crossfade_or_spawn': False,
    }


RECIPE_SHA256 = _hash(recipe_contract())


@lru_cache(maxsize=1)
def world_recipes():
    """Freeze the sparse observed geometry in the existing advected world."""
    from . import layered_cloud_refinement as layers
    from .beach_camera_refinement import pixel_ray
    axes = np.array((layers.WORLD_RIGHT_XY, layers.WORLD_FORWARD_XY))

    def plane(frame, x, y):
        q = layers.plane_coordinates(pixel_ray((x, y), frame, True), frame, 'low')
        return axes @ q

    def ellipse(frame, observation):
        x, y, width, height = observation
        center = plane(frame, x, y)
        # A symmetric derivative avoids bias from a one-sided projective
        # offset.  Its metric is fixed here, never rebuilt at render time.
        horizontal = (plane(frame, x + width / 2, y)
                      - plane(frame, x - width / 2, y)) / 2
        vertical = (plane(frame, x, y + height / 2)
                    - plane(frame, x, y - height / 2)) / 2
        metric = np.column_stack((horizontal, vertical))
        if not np.isfinite(metric).all() or abs(np.linalg.det(metric)) < 1e-8:
            raise RuntimeError('Invalid finite cloud mass metric')
        return {'center_RF': tuple(center),
                'inverse_metric': tuple(tuple(row) for row in np.linalg.inv(metric)),
                'metric': tuple(tuple(row) for row in metric)}

    return tuple({'id': name, 'source_frame': frame,
                  'sunlit': ellipse(frame, lit), 'shaded': ellipse(frame, shaded),
                  'strength': strength}
                 for name, frame, lit, shaded, strength in MASS_OBSERVATIONS)


def raw_optical_state_rf(r, f, *, native_field):
    """Sample explicit native same-density tables; no legacy ellipse fallback.

    The previous frame-independent numerical API cannot describe a solar
    volume integral. Callers must supply the exact frame-bound native field.
    Small synthetic transport audits use the connected helper directly.
    """
    from .coastal_cloudlet_columns_r16 import integrate_optical
    return integrate_optical(native_field.density, native_field.sunlight, native_field.bounds,
                             r, f, native_field.camera, native_field.moisture)


def optical_channels_rf(r, f, *, native_field):
    """Rational depth/source channels from the same bounded native volume."""
    return native_field.optical_channels(r, f)


def weather_state(frame):
    """Positive C1 optical-depth evolution on the compressed weather clock.

    The source sun/sky cross a large lighting regime in40 output frames.
    Coarse log-luma cloud contrast rises through316/320, then falls to the
    thin-cirrus floor by329. Drying time is inferred, not meteorology data.
    """
    frame = float(frame)
    if not math.isfinite(frame) or not 293. <= frame <= 332.:
        raise ValueError('S16 weather clock requires finite F293--332')
    age = max(0., frame - DRY_FRONT_START_FRAME)
    moisture = math.exp(-(age / DRY_FRONT_SCALE_OUTPUT_FRAMES) ** 2)
    return {'frame_zero_based': frame, 'remaining_low_optical_depth_fraction': moisture,
            'drying_rate_per_output_frame': 2. * age / DRY_FRONT_SCALE_OUTPUT_FRAMES ** 2,
            'front_start_output_frame': DRY_FRONT_START_FRAME,
            'source_contrast_support': 'Coarse log-luma RMS316=.07065,320=.06641,324=.03316,329=.02064 cirrus floor',
            'physical_assumption': 'Low cloud erosion in a compressed weather time lapse; high cirrus remains',
            'frame_image_crossfade': False, 'real_elapsed_weather_time_measured': False}


def optical_state(world_direction, frame, *, native_field):
    """Explicit frame-bound witness through the retained world transport."""
    from . import layered_cloud_refinement as layers
    d = np.asarray(world_direction, dtype=np.float64)
    q = layers.plane_coordinates(d, frame, 'low')
    r = q @ np.asarray(layers.WORLD_RIGHT_XY)
    f = q @ np.asarray(layers.WORLD_FORWARD_XY)
    if native_field.proof['frame_contract']['frame_zero_based'] != float(frame):
        raise ValueError('Connected cloud witness has a different native frame')
    encoded_depth, fraction = optical_channels_rf(r, f, native_field=native_field)
    depth = encoded_depth / np.maximum(1. - encoded_depth, 1. / 255.)
    depth *= weather_state(frame)['remaining_low_optical_depth_fraction']
    coverage = -np.expm1(-depth)
    alpha = coverage * layers.low_bank_envelope(q) * layers.LOW_OPACITY_MAX
    alpha = np.where(d[..., 2] > 0., alpha, 0.)
    return alpha, fraction


def validate_native_low_chain(nodes, frame, low_image, low_proof):
    """Fail closed if the actual shader bypasses depth decode or weather law."""
    from . import layered_cloud_refinement as layers
    from . import coastal_cloudlet_columns_r16 as connected
    layers._native_only()
    module_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if (low_proof.get('schema') != SCHEMA
            or low_proof.get('mass_recipe_sha256') != RECIPE_SHA256
            or low_proof.get('mass_module_sha256') != module_sha
            or low_proof.get('source') != layers.CLOUD_LAYERS_4K
            or low_image.name != layers.LOW_IMAGE_NAME):
        raise RuntimeError('Finite cloud native image provenance differs from its producer')
    volume = low_proof.get('connected_density_field', {})
    if (_hash(volume.get('producer')) != _hash(connected.producer_contract())
            or _hash(volume.get('frame_contract')) != _hash(connected.frame_contract(frame))
            or volume.get('licensed_asset_sha256') != layers.CLOUD_LAYERS_4K['sha256']
            or volume.get('density_grid_shape_RFZ') != list(connected.GRID_SHAPE)
            or volume.get('persistent_array_bytes') != 2 * 4 * math.prod(connected.GRID_SHAPE)
            or volume.get('source_moment_from_same_density_only') is not True
            or volume.get('independent_shadow_colour_mask') is not False
            or volume.get('source_images_or_AI') is not False
            or not 0. < volume.get('rational_R8_global_upper_bound', 1.) < 254.5 / 255.
            or not 0. < volume.get('native_field_seconds', math.inf) <= connected.MAX_FIELD_SECONDS
            or not all(len(volume.get(key, '')) == 64 for key in
                       ('density_grid_float32_sha256', 'sunlight_grid_float32_sha256',
                        'licensed_coverage_float_sha256'))):
        raise RuntimeError('Connected cloud native frame, same-density moments or bounded bake differs')

    def required(label, kind, operation=None):
        node = nodes.get('S16 LAYERED ' + label)
        if (node is None or node.bl_idname != kind
                or (operation is not None and node.operation != operation)):
            raise RuntimeError('Finite cloud shader node changed: ' + label)
        return node

    def incoming(socket):
        links = list(socket.links)
        if len(links) != 1:
            raise RuntimeError('Finite cloud shader requires one exact input link: ' + socket.name)
        return links[0].from_socket

    def linked(socket, output):
        if incoming(socket) != output:
            raise RuntimeError('Finite cloud shader has an unexpected optical input link')

    def constant(socket, expected):
        if socket.is_linked or abs(float(socket.default_value) - expected) > 1e-7:
            raise RuntimeError('Finite cloud shader coefficient changed')

    channels = required('low optical channels', 'ShaderNodeSeparateColor')
    texture = required('licensed lower cloud field', 'ShaderNodeTexEnvironment')
    if channels.mode != 'RGB' or texture.image != low_image or texture.interpolation != 'Linear':
        raise RuntimeError('Finite cloud channel/image binding changed')
    linked(channels.inputs['Color'], texture.outputs['Color'])
    denominator = required('invertible low depth denominator', 'ShaderNodeMath', 'MAXIMUM')
    complement = incoming(denominator.inputs[0]).node
    if complement.bl_idname != 'ShaderNodeMath' or complement.operation != 'SUBTRACT':
        raise RuntimeError('Finite cloud rational denominator is not one-minus-R')
    constant(complement.inputs[0], 1.)
    linked(complement.inputs[1], channels.outputs['Red'])
    constant(denominator.inputs[1], 1. / 255.)
    material = required('finite mass material optical depth', 'ShaderNodeMath', 'DIVIDE')
    linked(material.inputs[0], channels.outputs['Red'])
    linked(material.inputs[1], denominator.outputs[0])
    evolved = required('weather evolved material optical depth', 'ShaderNodeMath', 'MULTIPLY')
    linked(evolved.inputs[0], material.outputs[0])
    remaining = weather_state(frame)['remaining_low_optical_depth_fraction']
    constant(evolved.inputs[1], remaining)
    transmission = required('weather evolved material transmission', 'ShaderNodeMath', 'EXPONENT')
    negative = incoming(transmission.inputs[0]).node
    if negative.bl_idname != 'ShaderNodeMath' or negative.operation != 'MULTIPLY':
        raise RuntimeError('Finite cloud transmission is missing its negative optical depth')
    linked(negative.inputs[0], evolved.outputs[0])
    constant(negative.inputs[1], -1.)
    coverage = required('finite mass coverage', 'ShaderNodeMath', 'SUBTRACT')
    constant(coverage.inputs[0], 1.)
    linked(coverage.inputs[1], transmission.outputs[0])
    alpha = required('low cloud opacity', 'ShaderNodeMath', 'MULTIPLY')
    bank_product = incoming(alpha.inputs[0]).node
    bank = required('finite advected low bank', 'ShaderNodeMath', 'EXPONENT')
    if bank_product.bl_idname != 'ShaderNodeMath' or bank_product.operation != 'MULTIPLY':
        raise RuntimeError('Finite cloud coverage is missing its finite-bank product')
    linked(bank_product.inputs[0], coverage.outputs[0])
    linked(bank_product.inputs[1], bank.outputs[0])
    constant(alpha.inputs[1], layers.LOW_OPACITY_MAX)
    above = required('low upper-hemisphere opacity', 'ShaderNodeMath', 'MULTIPLY')
    linked(above.inputs[0], alpha.outputs[0])
    linked(above.inputs[1], required('upper hemisphere', 'ShaderNodeMath', 'GREATER_THAN').outputs[0])
    return {'schema': SCHEMA, 'status': 'PASSED_IN_THIS_NATIVE_BUILD',
            'mass_module_sha256': module_sha, 'mass_recipe_sha256': RECIPE_SHA256,
            'rational_R8_decode_exactly_bound': True, 'native_transmission_exp_minus_tau': True,
            'native_weather_remaining_depth': remaining,
            'finite_bank_and_opacity_ceiling_bound': layers.LOW_OPACITY_MAX,
            'native_image_source_and_channel_bindings_checked': True,
            'connected_density_module_sha256': volume['producer']['module_sha256'],
            'native_camera_solar_advection_weather_binding_verified': True,
            'same_density_camera_and_solar_moments_verified': True,
            'reference_pixels': False, 'visual_pass': False, 'motion_pass': False}


def build_low_image(asset_root, source_contract, *, frame):
    """Replace only the native low image; all image generation stays on GH."""
    from . import layered_cloud_refinement as layers
    from . import coastal_cloudlet_columns_r16 as connected
    bpy = layers._native_only()
    bake_started = time.monotonic()
    source_contract = layers._cloud_source_contract(source_contract)
    if source_contract != layers.CLOUD_LAYERS_4K:
        raise RuntimeError('Finite S16 masses require the reviewed exact CloudLayers4K contract')
    module_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    contract = {'mass_recipe_sha256': RECIPE_SHA256, 'mass_module_sha256': module_sha,
                'retained_layer_recipe_sha256': layers.RECIPE_SHA256,
                'connected_density_producer': connected.producer_contract(),
                'frame_contract': connected.frame_contract(frame),
                'source': source_contract}
    signature = _hash(contract)
    existing = layers._cached_image(layers.LOW_IMAGE_NAME, signature, source_contract['dimensions'])
    if existing:
        return existing
    path = Path(asset_root) / source_contract['path']
    if (path.stat().st_size != source_contract['bytes']
            or hashlib.sha256(path.read_bytes()).hexdigest() != source_contract['sha256']):
        raise RuntimeError('Finite cloud internal-detail asset differs from its licensed lock')
    source = bpy.data.images.load(str(path), check_existing=True)
    width, height = map(int, source.size)
    if [width, height] != source_contract['dimensions']:
        raise RuntimeError('Finite cloud internal-detail image dimensions changed')
    pixels = np.empty(width * height * 4, dtype=np.float32)
    source.pixels.foreach_get(pixels)
    rgb = pixels.reshape(height, width, 4)[..., :3]
    if not np.isfinite(rgb).all() or rgb.min() < 0.:
        raise RuntimeError('CloudLayers4K must contain finite nonnegative scene-linear RGB')
    licensed_coverage = np.empty((height, width), np.float32)
    for row0 in range(0, height, 32):
        block = rgb[row0:row0+32]
        maximum, minimum = block.max(axis=-1), block.min(axis=-1)
        licensed_coverage[row0:row0+32] = np.clip(
            (.57 - (maximum - minimum) / np.maximum(maximum, 1e-8)) / .35, 0., 1.)
    del pixels, rgb, block, maximum, minimum
    field = connected.prepare_native_field(licensed_coverage, frame)
    del licensed_coverage

    encoded = np.zeros((height, width, 4), dtype=np.uint8)
    encoded[..., 3] = 255
    longitude = (.5 - (np.arange(width, dtype=np.float64) + .5) / width) * math.tau
    cosine, sine = np.cos(longitude)[None, :], np.sin(longitude)[None, :]
    max_encoded_depth = 0.
    max_source = 0.
    # Bottom-up native pixels use z=sin((v-.5)*pi). The inverse longitude
    # is exactly u=.5-atan2(y,x)/(2*pi), matching Blender environment maps.
    # Evaluate in small blocks to keep the GH builder's memory bounded.
    for row0 in range(height // 2, height, 32):
        row1 = min(height, row0 + 32)
        latitude = ((np.arange(row0, row1, dtype=np.float64) + .5) / height - .5) * math.pi
        tangent = np.cos(latitude) / np.maximum(np.sin(latitude), 1e-8)
        x, y = tangent[:, None] * cosine, tangent[:, None] * sine
        r = x * layers.WORLD_RIGHT_XY[0] + y * layers.WORLD_RIGHT_XY[1]
        f = x * layers.WORLD_FORWARD_XY[0] + y * layers.WORLD_FORWARD_XY[1]
        depth_channel, fraction = optical_channels_rf(r, f, native_field=field)
        if not np.isfinite(depth_channel).all() or not np.isfinite(fraction).all():
            raise RuntimeError('Finite cloud image acquired nonfinite optical data')
        encoded[row0:row1, :, 0] = np.rint(depth_channel * 255.).astype(np.uint8)
        encoded[row0:row1, :, 1] = np.rint(fraction * 255.).astype(np.uint8)
        max_encoded_depth = max(max_encoded_depth, float(depth_channel.max()))
        max_source = max(max_source, float(fraction.max()))
    if int(encoded[..., 0].max()) >= 255:
        raise RuntimeError('Rational cloud depth must remain invertible after RGBA8 encoding')
    connected._budget(field.deadline)
    field.proof['native_field_seconds'] = connected.MAX_FIELD_SECONDS - (field.deadline - time.monotonic())
    proof = {
        'schema': SCHEMA, 'contract_sha256': signature, 'contract': contract,
        'source': source_contract, 'source_image': source.name,
        'source_native_colorspace': source.colorspace_settings.name,
        'source_native_is_float': bool(source.is_float),
        'recipe_sha256': layers.RECIPE_SHA256, 'mass_recipe_sha256': RECIPE_SHA256,
        'mass_module_sha256': module_sha, 'mass_recipe': recipe_contract(),
        'method': 'Fixed mass-preserving cloud columns; view depth and direct-plus-diffuse moment from the same formed/advected density',
        'connected_density_field': field.proof,
        'native_bake_before_image_pack_seconds': time.monotonic() - bake_started,
        'native_Python_array_budget': {
            'density_plus_sunlight_bytes_enforced': 2 * 4 * math.prod(connected.GRID_SHAPE),
            'source_float_RGBA_read_bytes': width * height * 4 * 4,
            'licensed_float_coverage_bytes_released_before_atlas': width * height * 4,
            'output_RGBA8_bytes': width * height * 4,
            'output_float_pack_buffer_bytes': width * height * 4 * 4,
            'source_decode_rows_per_block': 32, 'atlas_rows_per_block': 32,
            'Blender_internal_images_and_renderer_memory_excluded': True},
        'finite_world_bank_and_continuous_weather_clock': True,
        'frame_image_crossfade': False,
        'photographed_horizon_or_land_used': False,
        'high_cirrus_field_coordinates_and_data_unchanged': True,
        'low_world_transport_and_finite_bank_unchanged': True,
        'low_opacity_ceiling_unchanged': layers.LOW_OPACITY_MAX,
        'radiance_interval_guard_unchanged': True,
        'maximum_encoded_channel_prior': {'rational_depth': max_encoded_depth, 'source_fraction': max_source},
        'invertible_R8_depth_encoding_checked': True,
        'source_hemisphere': 'Authored finite upper world masses; photographed land is never macro support',
        'new_native_image_count': 0, 'replaces_existing_low_image': True,
        'native_visual_pass': False, 'motion_pass': False, 'status': STATUS,
    }
    return layers._pack_image(layers.LOW_IMAGE_NAME, encoded, proof)
