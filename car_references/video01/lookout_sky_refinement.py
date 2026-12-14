"""R12 lookout camera sky: small licensed clouds, finite ribbons, fixed world.

Only a last camera-ray surface wrapper is constructed. Existing lights,
Nishita illumination, world volume, camera optics and object materials remain
unchanged. S04/S06 are explicit no-ops because their earlier clear profiles
already match the native/reference RGB observations closely.

The generated scalar images contain licensed CloudLayers components and
authored ribbons. They contain no reference-video image data. The two fixed
weather epochs straddle the intervening beach time lapse; neither is tied to
the active camera or the current frame. Native image construction is allowed
only in background Blender on GitHub Actions. Pure numerical functions below
support the required mask and projection audit without rendering a scene.
"""
from __future__ import annotations

from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

SCHEMA = 'V01_R12_LOOKOUT_FIXED_WORLD_SMALL_CLOUDS'
STATUS = 'CANDIDATE_PENDING_NATIVE_CANARIES_AND_CONTINUOUS_MOTION'
IMAGE_SIZE = (4096, 2048)
IMAGE_NAMES = {
    'early': 'Lookout early world cloud coverage and source moment R12',
    'return': 'Lookout return world cloud coverage and source moment R12',
}
SOURCE = {
    'path': 'sky/cloud_layers_4k.hdr',
    'sha256': '1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f',
    'bytes': 27763254, 'dimensions': [4096, 2048],
    'source_page': 'https://polyhaven.com/a/cloud_layers',
    'url': 'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/cloud_layers_4k.hdr',
    'license': 'CC0-1.0', 'author': 'Greg Zaal',
    'official_MD5': 'c93c30e5984e723157c411f32fc9c3e5',
    'verification_run_id': '49179572027',
}

# Bounded, scene-linear clear-sky fit to sparse source RGB at F32/52/101/137.
# It is not an exposure change, a pixel map, or a replacement for native QA.
CLEAR_UPPER = (.054233047, .125328550, .230639060)
CLEAR_HORIZON = (.527528330, .772216590, .900248740)
CLEAR_ALTITUDE_E_FOLD = .190844840
HALO_RGB = (5.849657780, 3.757841420, 1.938960840)
HALO_POWER = 52.440905780
HALO_ALTITUDE_FALLOFF = 4.711044360
# The later return uses the retained, different actual solar direction.
# Two parameters narrow that fixed lobe; no time-varying correction is used.
RETURN_HALO_MULTIPLIER = .8267692433991706
RETURN_HALO_POWER = 91.00317857422827
CLOUD_LOW_RGB = (1.06, .60, .30)
CLOUD_HIGH_RGB = (.68, .39, .32)
CLOUD_SOURCE_FRACTION_RANGE = (.65, 1.)
SOURCE_COMPONENT_PADDING_PX = 15
SOURCE_COMPONENT_THRESHOLD = .25
SOURCE_COMPONENT_FEATHER_SIGMA_PX = 2.4

# SOURCE_COMPONENTS and CLOUD_FIELDS are immutable numerical authoring data.
# Their generated block follows this module's functions. Pixel observations
# and actual H camera receipts are preserved separately in the QA input.


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def scope(frame, shot):
    frame = float(frame)
    if not math.isfinite(frame):
        raise ValueError('Lookout sky frame must be finite')
    shot = int(shot)
    ranges = {1: (0, 14), 2: (15, 35), 3: (36, 69), 4: (70, 94),
              5: (95, 107), 6: (108, 124), 7: (125, 151),
              17: (335, 357), 18: (358, 392)}
    if shot not in ranges or not ranges[shot][0] <= frame <= ranges[shot][1]:
        raise ValueError('Lookout sky requires an explicit permitted shot/frame context')
    return {'active': shot not in (4, 6), 'shot': shot, 'frame': frame,
            'epoch': 'return' if shot in (17, 18) else 'early',
            'frame_range': ranges[shot], 'protected_no_op': shot in (4, 6)}


def recipe_contract(epoch):
    if epoch not in CLOUD_FIELDS:
        raise ValueError('Unknown fixed lookout weather epoch')
    return {'schema': SCHEMA, 'epoch': epoch, 'image_dimensions': IMAGE_SIZE,
            'source': SOURCE, 'source_components': SOURCE_COMPONENTS,
            'components': CLOUD_FIELDS[epoch],
            'saturation_coverage': {'range': [.22, .57], 'smoothstep': True},
            'isolation': {'threshold': SOURCE_COMPONENT_THRESHOLD,
                          'padding_px': SOURCE_COMPONENT_PADDING_PX,
                          'connected_neighbours': 4,
                          'feather_sigma_px': SOURCE_COMPONENT_FEATHER_SIGMA_PX},
            'source_function_fraction_range': CLOUD_SOURCE_FRACTION_RANGE,
            'channels': {'R': 'cloud covering fraction alpha',
                         'G': 'alpha-weighted bounded source-function fraction',
                         'B': '0', 'A': '1'},
            'coordinates': 'Fixed world-direction sphere; equirectangular image',
            'source_metric': 'Longitude scaled by cos(component latitude), PCA aligned, uniformly scaled',
            'opacity_composition': 'Deterministic source-over; clear gaps remain exactly zero',
            'frame_animation': False, 'camera_following': False,
            'reference_image_pixels': False}


def clear_base_and_halo(direction, sun_direction, shot):
    """Separate clear background and foreground aerosol lobe, before glare."""
    d = np.asarray(direction, dtype=np.float64)
    z = np.maximum(d[..., 2], 0.)
    sun = np.asarray(sun_direction, dtype=np.float64)
    sun /= np.linalg.norm(sun)
    dot = np.clip(np.sum(d*sun, axis=-1), 0., 1.)
    if int(shot) == 1:
        from .opening_atmosphere import (CLEAR_HORIZON as horizon,
            CLEAR_UPPER as upper, CLEAR_ALTITUDE_RANGE, HALO_COLOR,
            SOLAR_LOBE_EXPONENT, HALO_ALTITUDE_FALLOFF as falloff)
        t = np.clip(z/CLEAR_ALTITUDE_RANGE, 0., 1.)
        clear = np.asarray(horizon)+(np.asarray(upper)-horizon)*t[..., None]
        return clear, (dot**SOLAR_LOBE_EXPONENT*np.exp(-falloff*z))[..., None]*HALO_COLOR
    if int(shot) in (4, 6):
        raise ValueError('Protected portrait skies use their existing native graph')
    clear = np.asarray(CLEAR_UPPER)+(np.asarray(CLEAR_HORIZON)-CLEAR_UPPER)*np.exp(
        -z/CLEAR_ALTITUDE_E_FOLD)[..., None]
    power = RETURN_HALO_POWER if int(shot) in (17, 18) else HALO_POWER
    amount = RETURN_HALO_MULTIPLIER if int(shot) in (17, 18) else 1.
    return clear, (amount*dot**power*np.exp(-HALO_ALTITUDE_FALLOFF*z))[..., None]*HALO_RGB


def clear_radiance(direction, sun_direction, shot):
    """Pure clear radiance; native atmosphere/DOF/glare remain separate gates."""
    clear, halo = clear_base_and_halo(direction, sun_direction, shot)
    return clear+halo


def candidate_radiance(direction, sun_direction, shot, alpha, moment):
    """Cloud transfer preserves the foreground aerosol halo.

    The earlier golden graph also added its halo after cloud mixing. It must
    not be extinguished wholesale when a licensed cloud crosses the sunward
    direction. The separate inherited scene volume is unchanged.
    """
    clear, halo = clear_base_and_halo(direction, sun_direction, shot)
    blend = np.clip((np.asarray(direction)[..., 2]-.12)/.5, 0., 1.)
    cloud = np.asarray(CLOUD_LOW_RGB)*(1.-blend[..., None])+np.asarray(CLOUD_HIGH_RGB)*blend[..., None]
    return clear*(1.-np.asarray(alpha)[..., None])+np.asarray(moment)[..., None]*cloud+halo


def _smoothstep(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3.-2.*t)


def _gaussian(array, sigma):
    radius = int(math.ceil(4.*sigma))
    x = np.arange(-radius, radius+1, dtype=np.float64)
    kernel = np.exp(-.5*(x/sigma)**2)
    kernel /= kernel.sum()
    result = np.pad(np.asarray(array, dtype=np.float64), ((radius, radius), (radius, radius)))
    result = np.apply_along_axis(lambda row: np.convolve(row, kernel, mode='valid'), 0, result)
    return np.apply_along_axis(lambda row: np.convolve(row, kernel, mode='valid'), 1, result)


def isolate_source_components(source_rgb_top_down):
    """Extract scalar licensed masks, preserving angular shape and zero edges.

    Only a connected cloud around each recorded licensed-asset seed survives.
    A broad bank crossing the crop, horizon, sun, and photograph colour cannot
    leak into the new world field. NumPy-only code is identical in native Blender
    and the numerical probe; no local Blender operation is necessary.
    """
    rgb = np.asarray(source_rgb_top_down, dtype=np.float32)
    if rgb.shape != (2048, 4096, 3) or not np.isfinite(rgb).all() or rgb.min() < 0.:
        raise ValueError('CloudLayers source requires finite nonnegative 4096x2048 RGB')
    result = {}
    for key, spec in SOURCE_COMPONENTS.items():
        x0, y0, x1, y1 = spec['bounds']
        pad = SOURCE_COMPONENT_PADDING_PX
        x0, y0, x1, y1 = x0-pad, y0-pad, x1+pad, y1+pad
        crop = rgb[y0:y1, x0:x1]
        saturation = (crop.max(-1)-crop.min(-1))/np.maximum(crop.max(-1), 1e-8)
        alpha = _smoothstep((.57-saturation)/.35)
        allowed = alpha > SOURCE_COMPONENT_THRESHOLD
        mask = np.zeros(allowed.shape, dtype=bool)
        sx, sy = spec['seed'][0]-x0, spec['seed'][1]-y0
        if not allowed[sy, sx]:
            raise RuntimeError('Locked CloudLayers connected-component seed is invalid')
        todo = deque([(sy, sx)])
        mask[sy, sx] = True
        while todo:
            y, x = todo.popleft()
            for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
                if (0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1]
                        and allowed[yy, xx] and not mask[yy, xx]):
                    mask[yy, xx] = True
                    todo.append((yy, xx))
        if np.any(mask[[0, -1], :]) or np.any(mask[:, [0, -1]]):
            raise RuntimeError('Licensed cloud touches its padded crop boundary')
        coverage = alpha*np.minimum(_gaussian(mask, SOURCE_COMPONENT_FEATHER_SIGMA_PX)*1.6, 1.)
        # Exact black padding; the last three rows are below alpha encoding noise.
        coverage[:3] = 0.; coverage[-3:] = 0.; coverage[:, :3] = 0.; coverage[:, -3:] = 0.
        yy, xx = np.nonzero(mask)
        cosine = math.cos(math.radians(spec['latitude_degrees']))
        metric = np.column_stack((xx*cosine, yy)).astype(np.float64)
        centre = metric.mean(0)
        eigenvalues, eigenvectors = np.linalg.eigh(np.cov(metric.T))
        major = eigenvectors[:, 1]
        if major[0] < 0.:
            major = -major
        minor = np.array((-major[1], major[0]))
        pca = (metric-centre)@np.column_stack((major, minor))
        span = float(np.ptp(pca[:, 0]))
        corners = np.array(((0., 0.), ((crop.shape[1]-1)*cosine, 0.),
                            (0., crop.shape[0]-1),
                            ((crop.shape[1]-1)*cosine, crop.shape[0]-1)))
        radius = float(np.linalg.norm(corners-centre, axis=1).max())
        luminance = crop@np.array((.2126, .7152, .0722), dtype=np.float32)
        lo, hi = np.percentile(luminance[mask], [8., 92.])
        source_fraction = .65+.35*np.clip((luminance-lo)/max(float(hi-lo), 1e-8), 0., 1.)
        moment = coverage*source_fraction
        encoded = np.rint(np.stack((coverage, moment), -1)*65535.).astype('<u2')
        result[key] = {'coverage': coverage, 'source_moment': moment,
                       'metric_centre': centre, 'metric_major': major, 'metric_minor': minor,
                       'longitude_cosine': cosine, 'major_span_metric_px': span,
                       'support_radius_metric_px': radius,
                       'angular_aspect': math.sqrt(float(eigenvalues[1]/eigenvalues[0])),
                       'licensed_source_pixels': int(mask.sum()),
                       'mask_and_moment_u16_sha256': hashlib.sha256(encoded.tobytes()).hexdigest(),
                       'clear_crop_border': bool(np.all(coverage[[0, -1]] == 0.)
                                                 and np.all(coverage[:, [0, -1]] == 0.))}
    return result


def _bilinear(array, x, y):
    height, width = array.shape
    inside = (x >= 0.) & (y >= 0.) & (x <= width-1.) & (y <= height-1.)
    xi, yi = np.floor(np.clip(x, 0, width-1)).astype(int), np.floor(np.clip(y, 0, height-1)).astype(int)
    xx, yy = np.minimum(xi+1, width-1), np.minimum(yi+1, height-1)
    fx, fy = np.clip(x-xi, 0., 1.), np.clip(y-yi, 0., 1.)
    value = ((array[yi, xi]*(1.-fx)+array[yi, xx]*fx)*(1.-fy)
             +(array[yy, xi]*(1.-fx)+array[yy, xx]*fx)*fy)
    return np.where(inside, value, 0.)


def _tangent(direction, spec):
    centre, major = np.asarray(spec['direction']), np.asarray(spec['axis_major'])
    minor = np.cross(centre, major)
    depth = np.sum(direction*centre, axis=-1)
    denominator = np.maximum(depth, 1e-6)
    return (np.sum(direction*major, axis=-1)/denominator,
            np.sum(direction*minor, axis=-1)/denominator, depth > 0.)


def _clump(direction, spec, component):
    scale = 2.*math.tan(spec['major_span_radians']*.5)/component['major_span_metric_px']
    radius = scale*component['support_radius_metric_px']
    selected = np.sum(direction*np.asarray(spec['direction']), axis=-1) >= 1./math.sqrt(1.+radius*radius)
    alpha, moment = np.zeros(direction.shape[:-1]), np.zeros(direction.shape[:-1])
    if not selected.any():
        return alpha, moment
    u, v, _ = _tangent(direction[selected], spec)
    source = (component['metric_centre']+u[..., None]/scale*component['metric_major']
              +v[..., None]/scale*component['metric_minor'])
    x = source[..., 0]/component['longitude_cosine']
    y = source[..., 1]
    alpha[selected] = _bilinear(component['coverage'], x, y)*spec['opacity']
    moment[selected] = _bilinear(component['source_moment'], x, y)*spec['opacity']
    return alpha, moment


def _wisp(direction, spec):
    half = math.tan(spec['major_span_radians']*.5)
    sigma = math.tan(spec['sigma_radians'])
    radius = math.hypot(half*1.65, sigma*8.)
    selected = np.sum(direction*np.asarray(spec['direction']), axis=-1) >= 1./math.sqrt(1.+radius*radius)
    full_alpha = np.zeros(direction.shape[:-1])
    if not selected.any():
        return full_alpha, full_alpha.copy()
    u, v, front = _tangent(direction[selected], spec)
    t = u/half
    phase = spec['phase']
    envelope = np.exp(-np.minimum(np.abs(t)**6, 90.))
    centre = sigma*(.30*np.sin(3.*t+phase)+.12*np.sin(11.*t+phase*.7))
    width = sigma*(.82+.18*np.cos(4.*t+phase))
    alpha = np.zeros(u.shape, dtype=np.float64)
    for offset, strength, narrowing in ((0., 1., 1.), (1.6, .24, .48), (-1.9, .15, .38)):
        density = (.73+.17*np.sin(10.*t+phase)+.10*np.sin(23.*t+phase*.43))
        a = spec['opacity']*strength*envelope*density*np.exp(-.5*((v-centre-offset*sigma)/(width*narrowing))**2)
        alpha = alpha+a*(1.-alpha)
    # Compact support is an angular weather field, never a frame/time mask.
    alpha = np.where(front & (np.abs(t) < 1.65) & (np.abs(v) < sigma*8.), alpha, 0.)
    full_alpha[selected] = alpha
    return full_alpha, full_alpha*.86


def cloud_field(direction, epoch, components):
    """Pure covering fraction and source moment for unit world directions."""
    d = np.asarray(direction, dtype=np.float64)
    if d.shape[-1] != 3:
        raise ValueError('Cloud directions require xyz')
    alpha, moment = np.zeros(d.shape[:-1]), np.zeros(d.shape[:-1])
    for spec in CLOUD_FIELDS[epoch]['clumps']:
        a, m = _clump(d, spec, components[spec['component']])
        moment = moment*(1.-a)+m
        alpha = alpha*(1.-a)+a
    for spec in CLOUD_FIELDS[epoch]['wisps']:
        a, m = _wisp(d, spec)
        moment = moment*(1.-a)+m
        alpha = alpha*(1.-a)+a
    visible = d[..., 2] > 0.
    return np.where(visible, alpha, 0.), np.where(visible, moment, 0.)


def encode_world_field(epoch, components, dimensions=IMAGE_SIZE):
    """Pure numeric scalar atlas, not a scene or a beauty render.

    Rows are Blender bottom-up. Each epoch is constructed once, independently
    of camera pose and frame number; it is reused across a native chunk.
    """
    width, height = map(int, dimensions)
    encoded = np.zeros((height, width, 4), dtype=np.uint8)
    longitude = math.pi-(np.arange(width)+.5)*math.tau/width
    cosine, sine = np.cos(longitude), np.sin(longitude)
    for start in range(0, height, 32):
        end = min(start+32, height)
        latitude = ((np.arange(start, end)+.5)/height-.5)*math.pi
        c, z = np.cos(latitude), np.sin(latitude)
        if z.max() <= 0.:
            encoded[start:end, :, 3] = 255
            continue
        directions = np.stack((c[:, None]*cosine[None, :], c[:, None]*sine[None, :],
                               np.broadcast_to(z[:, None], (end-start, width))), -1)
        alpha, moment = cloud_field(directions, epoch, components)
        if (not np.isfinite(alpha).all() or alpha.min() < 0. or alpha.max() > 1.+1e-8
                or (moment < .65*alpha-1e-8).any() or (moment > alpha+1e-8).any()):
            raise RuntimeError('Lookout scalar cloud field violates its radiance contract')
        encoded[start:end, :, 0] = np.rint(alpha*255.).astype(np.uint8)
        encoded[start:end, :, 1] = np.rint(moment*255.).astype(np.uint8)
        encoded[start:end, :, 3] = 255
    return encoded


def _native_only():
    import bpy
    if os.environ.get('GITHUB_ACTIONS', '').lower() != 'true' or not bpy.app.background:
        raise RuntimeError('Construct lookout sky only in background Blender on GitHub Actions')
    return bpy


def build_cloud_image(assets, epoch):
    bpy = _native_only()
    signature = _hash(recipe_contract(epoch))
    name = IMAGE_NAMES[epoch]
    existing = bpy.data.images.get(name)
    if existing:
        proof = json.loads(existing.get('lookout_sky_provenance', '{}'))
        if (proof.get('recipe_sha256') != signature or tuple(existing.size) != IMAGE_SIZE
                or proof.get('module_sha256') != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
                or existing.colorspace_settings.name != 'Non-Color' or existing.is_float
                or existing.alpha_mode != 'STRAIGHT' or not existing.packed_file):
            raise RuntimeError('Stale or incompatible generated lookout sky image')
        return existing, proof
    path = Path(assets)/SOURCE['path']
    if path.stat().st_size != SOURCE['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE['sha256']:
        raise RuntimeError('Lookout sky requires the exact verified CloudLayers4K source')
    source = bpy.data.images.load(str(path), check_existing=True)
    if list(source.size) != SOURCE['dimensions']:
        raise RuntimeError('CloudLayers native dimensions differ from the asset lock')
    pixels = np.empty(4096*2048*4, dtype=np.float32)
    source.pixels.foreach_get(pixels)
    components = isolate_source_components(pixels.reshape(2048, 4096, 4)[::-1, :, :3])
    encoded = encode_world_field(epoch, components)
    image = bpy.data.images.new(name, width=IMAGE_SIZE[0], height=IMAGE_SIZE[1], alpha=True, float_buffer=False)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'STRAIGHT'
    image.use_view_as_render = False
    image.pixels.foreach_set((encoded.astype(np.float32)/255.).ravel())
    image.update()
    image.pack()
    proof = {'schema': SCHEMA, 'epoch': epoch, 'recipe_sha256': signature,
             'recipe': recipe_contract(epoch), 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'source': SOURCE, 'source_native_colorspace': source.colorspace_settings.name,
             'image_name': name, 'dimensions': list(IMAGE_SIZE), 'colorspace': 'Non-Color',
             'alpha_mode': 'STRAIGHT', 'is_float': False,
             'encoded_RGBA8_bottom_up_sha256': hashlib.sha256(encoded.tobytes()).hexdigest(),
             'packed_image_sha256': hashlib.sha256(bytes(image.packed_file.data)).hexdigest(),
             'components': {key: {k: v for k, v in value.items() if k in (
                 'angular_aspect', 'licensed_source_pixels', 'mask_and_moment_u16_sha256', 'clear_crop_border')}
                 for key, value in components.items()},
             'native_persistence_gate': 'generated_image_resources exact decoded-float32 save/reopen comparison',
             'reference_pixels_used': False, 'status': STATUS,
             'quality_pass': False, 'motion_pass': False}
    image['lookout_sky_provenance'] = json.dumps(proof, sort_keys=True, allow_nan=False)
    return image, proof


def _number(value):
    if isinstance(value, (str, bool, int, float)) or value is None:
        return value
    try:
        return [_number(v) for v in value]
    except TypeError:
        return str(value)


def _preservation_snapshot(scene, old_nodes, old_links, output, cam):
    node_values = {}
    for node in old_nodes:
        entry = {'type': node.bl_idname,
                 'inputs': {s.identifier: _number(s.default_value)
                            for s in node.inputs if hasattr(s, 'default_value')}}
        for key in ('operation', 'blend_type', 'use_clamp', 'sky_type', 'sun_elevation',
                    'sun_rotation', 'sun_intensity', 'sun_disc', 'altitude',
                    'air_density', 'dust_density', 'ozone_density', 'projection', 'interpolation'):
            if hasattr(node, key):
                entry[key] = _number(getattr(node, key))
        if hasattr(node, 'image'):
            entry['image'] = node.image.name if node.image else None
        if hasattr(node, 'color_ramp'):
            entry['ramp'] = [(e.position, tuple(e.color)) for e in node.color_ramp.elements]
        node_values[node.name] = entry
    links = sorted((link.from_node.name, link.from_socket.identifier,
                    link.to_node.name, link.to_socket.identifier)
                   for link in scene.world.node_tree.links
                   if link.from_node in old_nodes and link.to_node in old_nodes
                   and not (link.to_node == output and link.to_socket == output.inputs['Surface']))
    lights = {ob.name: {'type': ob.data.type, 'energy': ob.data.energy,
                        'color': tuple(ob.data.color), 'matrix': [list(row) for row in ob.matrix_world],
                        'angle': getattr(ob.data, 'angle', None)}
              for ob in scene.objects if ob.type == 'LIGHT'}
    camera = {'name': cam.name, 'matrix': [list(row) for row in cam.matrix_world],
              'lens': cam.data.lens, 'sensor_fit': cam.data.sensor_fit,
              'sensor_height': cam.data.sensor_height, 'shift_x': cam.data.shift_x,
              'shift_y': cam.data.shift_y, 'dof': cam.data.dof.use_dof,
              'fstop': cam.data.dof.aperture_fstop, 'focus_distance': cam.data.dof.focus_distance}
    return {'old_nodes': node_values, 'old_links_except_surface_output': links,
            'lights': lights, 'camera': camera,
            'object_names': sorted(ob.name for ob in scene.objects),
            'view': [scene.view_settings.view_transform, scene.view_settings.look,
                     scene.view_settings.exposure, scene.view_settings.gamma]}


def refine_lookout_camera_sky(frame, shot, cam, assets):
    """Root hook: call after opening/portrait/return sky overrides.

    Protected S04/S06 return before constructing a node or loading an image.
    Other shots wrap the existing Surface with Is Camera Ray. Its non-camera
    input is the exact previous Surface source, and Volume remains untouched.
    """
    context = scope(frame, shot)
    bpy = _native_only()
    scene = bpy.context.scene
    world = scene.world
    if not world or not world.use_nodes:
        raise RuntimeError('Lookout refinement requires the inherited node world')
    if context['protected_no_op']:
        return {'schema': SCHEMA, **context, 'status': 'PROTECTED_EXACT_NO_OP',
                'reason': 'Preserve previously fitted S04/S06 clear profile and clouds',
                'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'added_nodes': 0, 'generated_images': [],
                'expected_native_generated_images': [], 'quality_pass': False}
    nodes, links = world.node_tree.nodes, world.node_tree.links
    output = next((node for node in nodes if node.bl_idname == 'ShaderNodeOutputWorld' and node.is_active_output), None)
    if output is None or len(output.inputs['Surface'].links) != 1:
        raise RuntimeError('Lookout world must have one inherited Surface source')
    if nodes.get('R12 lookout fixed world camera mix'):
        raise RuntimeError('Lookout camera wrapper must be installed once per built frame')
    old_nodes = set(nodes)
    old_source = output.inputs['Surface'].links[0].from_socket
    old_links = list(links)
    before = _preservation_snapshot(scene, old_nodes, old_links, output, cam)
    sun_ob = bpy.data.objects.get('Directional sunlight')
    if sun_ob is None or sun_ob.type != 'LIGHT' or sun_ob.data.type != 'SUN':
        raise RuntimeError('Lookout camera halo requires the retained physical SUN')
    from mathutils import Vector
    sun = tuple((sun_ob.rotation_euler.to_quaternion() @ Vector((0., 0., 1.))).normalized())
    image, image_proof = build_cloud_image(assets, context['epoch'])
    def math_node(operation, a=None, b=None, name=None):
        node = nodes.new('ShaderNodeMath'); node.operation = operation
        if name: node.name = name
        for index, value in enumerate((a, b)):
            if value is None: continue
            if hasattr(value, 'node'): links.new(value, node.inputs[index])
            else: node.inputs[index].default_value = value
        return node.outputs[0]
    def rgb_node(operation, a, b, factor=1., name=None):
        node = nodes.new('ShaderNodeMixRGB'); node.blend_type = operation
        if name: node.name = name
        if hasattr(factor, 'node'): links.new(factor, node.inputs[0])
        else: node.inputs[0].default_value = factor
        for index, value in ((1, a), (2, b)):
            if hasattr(value, 'node'): links.new(value, node.inputs[index])
            else: node.inputs[index].default_value = (*value, 1.)
        return node.outputs[0]
    direction = nodes.new('ShaderNodeTexCoord'); direction.name = 'R12 lookout fixed world sky directions'
    separate = nodes.new('ShaderNodeSeparateXYZ'); links.new(direction.outputs['Generated'], separate.inputs[0])
    z = math_node('MAXIMUM', separate.outputs['Z'], 0.)
    dot = nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = sun; links.new(direction.outputs['Generated'], dot.inputs[0])
    cosine = math_node('MINIMUM', math_node('MAXIMUM', dot.outputs['Value'], 0.), 1.)
    if int(shot) == 1:
        from .opening_atmosphere import (CLEAR_HORIZON as horizon, CLEAR_UPPER as upper,
            CLEAR_ALTITUDE_RANGE, HALO_COLOR, SOLAR_LOBE_EXPONENT,
            HALO_ALTITUDE_FALLOFF as falloff)
        amount = math_node('MINIMUM', math_node('DIVIDE', z, CLEAR_ALTITUDE_RANGE), 1.)
        clear = rgb_node('MIX', horizon, upper, amount)
        power, halo_rgb = SOLAR_LOBE_EXPONENT, HALO_COLOR
    else:
        amount = math_node('EXPONENT', math_node('MULTIPLY', z, -1./CLEAR_ALTITUDE_E_FOLD))
        clear = rgb_node('MIX', CLEAR_UPPER, CLEAR_HORIZON, amount)
        power = RETURN_HALO_POWER if int(shot) in (17, 18) else HALO_POWER
        multiplier = RETURN_HALO_MULTIPLIER if int(shot) in (17, 18) else 1.
        halo_rgb = tuple(value*multiplier for value in HALO_RGB)
        falloff = HALO_ALTITUDE_FALLOFF
    halo = math_node('MULTIPLY', math_node('POWER', cosine, power),
                     math_node('EXPONENT', math_node('MULTIPLY', z, -falloff)))
    texture = nodes.new('ShaderNodeTexEnvironment'); texture.name = 'R12 lookout fixed licensed cloud field'
    texture.image = image; texture.interpolation = 'Linear'
    links.new(direction.outputs['Generated'], texture.inputs['Vector'])
    channels = nodes.new('ShaderNodeSeparateColor'); channels.mode = 'RGB'
    links.new(texture.outputs['Color'], channels.inputs['Color'])
    one_minus = math_node('SUBTRACT', 1., channels.outputs['Red'])
    cloud_z = math_node('MINIMUM', math_node('MAXIMUM', math_node('DIVIDE', math_node('SUBTRACT', z, .12), .5), 0.), 1.)
    cloud_color = rgb_node('MIX', CLOUD_LOW_RGB, CLOUD_HIGH_RGB, cloud_z)
    # Exact linear transfer; the foreground aerosol halo is added afterwards.
    transmit = nodes.new('ShaderNodeVectorMath'); transmit.operation = 'SCALE'
    links.new(clear, transmit.inputs[0]); links.new(one_minus, transmit.inputs['Scale'])
    source_term = nodes.new('ShaderNodeVectorMath'); source_term.operation = 'SCALE'
    links.new(cloud_color, source_term.inputs[0]); links.new(channels.outputs['Green'], source_term.inputs['Scale'])
    total = nodes.new('ShaderNodeVectorMath'); total.operation = 'ADD'
    links.new(transmit.outputs['Vector'], total.inputs[0]); links.new(source_term.outputs['Vector'], total.inputs[1])
    final_color = rgb_node('ADD', total.outputs['Vector'], halo_rgb, halo,
                           'R12 lookout clouds plus foreground solar aerosol lobe')
    background = nodes.new('ShaderNodeBackground'); background.name = 'R12 lookout camera sky only'
    background.inputs['Strength'].default_value = 1.; links.new(final_color, background.inputs['Color'])
    rays = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixShader'); mix.name = 'R12 lookout fixed world camera mix'
    links.new(rays.outputs['Is Camera Ray'], mix.inputs[0])
    links.new(old_source, mix.inputs[1]); links.new(background.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])
    after = _preservation_snapshot(scene, old_nodes, old_links, output, cam)
    if before != after:
        raise RuntimeError('Lookout camera refinement modified a protected scene component')
    proof = {'schema': SCHEMA, **context, 'status': STATUS,
             'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'physical_sun_direction_world': sun, 'old_surface_source': [old_source.node.name, old_source.identifier],
             'physical_scene_before_sha256': _hash(before), 'physical_scene_after_sha256': _hash(after),
             'physical_scene_exactly_preserved': True,
             'camera_ray_only': True, 'world_fixed_field': True, 'frame_animation': False,
             'protected_portrait_skies_unchanged': True, 'source_video_pixels': False,
             'generated_images': [image.name], 'expected_native_generated_images': [image.name],
             'image_provenance': image_proof,
             'added_node_count': len(nodes)-len(old_nodes), 'quality_pass': False, 'motion_pass': False,
             'known_residuals': ['Return source continues optical zoom-out after F357; inherited camera holds at41mm',
                 'Cloud source-component shape is inferred, not source-video pixels',
                 'Cloud field is camera-visible only; inherited reflections and illumination are preserved',
                 'Native glare, finite DOF, auxiliary capture and full-speed continuity remain verification gates']}
    scene['lookout_sky_refinement_json'] = json.dumps(proof, sort_keys=True, allow_nan=False)
    return proof


SOURCE_COMPONENTS = {'112': {'bounds': [1804, 240, 1930, 294], 'seed': [1858, 266], 'latitude_degrees': 66.533203125},
 '328': {'bounds': [1806, 313, 1927, 362], 'seed': [1839, 339], 'latitude_degrees': 60.3369140625},
 '373': {'bounds': [876, 329, 976, 390], 'seed': [945, 357], 'latitude_degrees': 58.4033203125},
 '83': {'bounds': [1684, 228, 1817, 266], 'seed': [1750, 247], 'latitude_degrees': 68.291015625},
 '316': {'bounds': [1362, 309, 1439, 356], 'seed': [1371, 333], 'latitude_degrees': 60.7763671875},
 '501': {'bounds': [1755, 367, 1852, 413], 'seed': [1800, 393], 'latitude_degrees': 55.72265625},
 '189': {'bounds': [1952, 267, 2099, 301], 'seed': [1968, 280], 'latitude_degrees': 65.0390625},
 '1454': {'bounds': [368, 609, 483, 647], 'seed': [469, 628], 'latitude_degrees': 34.8046875},
 '94': {'bounds': [617, 231, 737, 261], 'seed': [639, 248], 'latitude_degrees': 68.37890625},
 '55': {'bounds': [1904, 209, 1992, 241], 'seed': [1924, 222], 'latitude_degrees': 70.224609375},
 '575': {'bounds': [1599, 386, 1684, 423], 'seed': [1628, 402], 'latitude_degrees': 54.4482421875},
 '647': {'bounds': [1365, 410, 1433, 435], 'seed': [1374, 423], 'latitude_degrees': 52.8662109375},
 '1353': {'bounds': [3571, 578, 3616, 607], 'seed': [3584, 593], 'latitude_degrees': 37.9248046875},
 '336': {'bounds': [1563, 315, 1628, 341], 'seed': [1590, 328], 'latitude_degrees': 61.171875},
 '765': {'bounds': [1487, 443, 1547, 468], 'seed': [1537, 456], 'latitude_degrees': 49.9658203125}}

CLOUD_FIELDS = {'early': {'clumps': [{'direction': [-0.9550938507169224, -0.11763170430599322, 0.2719531549086876],
                       'axis_major': [-0.14074151263188603, 0.9877750038935085, -0.06702513189295463],
                       'major_span_radians': 0.025872218124812264,
                       'component': '1454',
                       'opacity': 0.5,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.953996477110622, -0.06436129642028289, 0.29282818372489894],
                       'axis_major': [-0.06292516300063337, 0.9979153394567757, 0.014331752796211543],
                       'major_span_radians': 0.010631422562476213,
                       'component': '1353',
                       'opacity': 0.33,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9588314778663634, 0.11763632504780425, 0.2584644890151309],
                       'axis_major': [0.1460945075207535, 0.9848189857650862, 0.09374412060975089],
                       'major_span_radians': 0.03820525760645775,
                       'component': '189',
                       'opacity': 0.74,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9645612405347421, 0.08060035693043932, 0.25124728002660063],
                       'axis_major': [0.06017786315169968, 0.9943058584979997, -0.08794591828533566],
                       'major_span_radians': 0.0262822520777211,
                       'component': '575',
                       'opacity': 0.52,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9669672586886107, 0.10499503679734137, 0.23227217412371706],
                       'axis_major': [0.11278554574033572, 0.993408264482818, 0.02048025217838222],
                       'major_span_radians': 0.025808726359389914,
                       'component': '1454',
                       'opacity': 0.65,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9616723835912306, 0.17189456546450815, 0.21363165730230319],
                       'axis_major': [0.1670265609151939, 0.985109040538463, -0.04077138945672213],
                       'major_span_radians': 0.03486612288010574,
                       'component': '647',
                       'opacity': 0.75,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9622825005183638, 0.1817625930709646, 0.2024222047015697],
                       'axis_major': [0.21581002303197658, 0.9630414380476062, 0.16117450965377952],
                       'major_span_radians': 0.020871199782466415,
                       'component': '328',
                       'opacity': 0.73,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9703184791061149, 0.13308047919265692, 0.20191987312557663],
                       'axis_major': [0.11557189335052118, 0.9886292180436299, -0.09620502428572283],
                       'major_span_radians': 0.023193355653018596,
                       'component': '83',
                       'opacity': 0.62,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9776823779960853, 0.05128646592928348, 0.20373233952518238],
                       'axis_major': [0.07643184618828883, 0.9901227859157442, 0.1175374055298783],
                       'major_span_radians': 0.017394509287380292,
                       'component': '94',
                       'opacity': 0.57,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.9723877161353373, -0.11887913222064025, 0.2008230102143931],
                       'axis_major': [-0.11708843551454066, 0.9929033357437587, 0.020814997902334726],
                       'major_span_radians': 0.008882034746577215,
                       'component': '1353',
                       'opacity': 0.3,
                       'authoring_reference_frame': 0},
                      {'direction': [-0.8064747349226579, -0.5292929071131207, 0.26352897451925467],
                       'axis_major': [-0.4998582313188492, 0.8483933381854152, 0.17427131808016944],
                       'major_span_radians': 0.05015888829169824,
                       'component': '1454',
                       'opacity': 0.9,
                       'authoring_reference_frame': 14},
                      {'direction': [-0.8271087327361778, -0.5063336837253264, 0.24396176945721462],
                       'axis_major': [-0.5208476665210526, 0.8536296895871907, 0.005836208945089192],
                       'major_span_radians': 0.07389181366591108,
                       'component': '189',
                       'opacity': 0.9,
                       'authoring_reference_frame': 14},
                      {'direction': [-0.8463704785148997, -0.47921667035769305, 0.23239706527782542],
                       'axis_major': [-0.47123155533641753, 0.8771421041591826, 0.09253404976776194],
                       'major_span_radians': 0.07328850916757837,
                       'component': '501',
                       'opacity': 0.85,
                       'authoring_reference_frame': 14},
                      {'direction': [-0.8141224452405382, -0.5413293767432891, 0.2101598202090232],
                       'axis_major': [-0.545882757981441, 0.8368611803205969, 0.040931398839923895],
                       'major_span_radians': 0.05643601666679193,
                       'component': '647',
                       'opacity': 0.82,
                       'authoring_reference_frame': 14},
                      {'direction': [-0.8474366591475616, -0.4918222286672045, 0.1999049877357827],
                       'axis_major': [-0.5176244948176333, 0.8491071015492214, -0.10527113784637313],
                       'major_span_radians': 0.052269794401577446,
                       'component': '575',
                       'opacity': 0.85,
                       'authoring_reference_frame': 14},
                      {'direction': [-0.8591654444351057, -0.45227211345781276, 0.23934217028561983],
                       'axis_major': [-0.4608843383815684, 0.8871866162596401, 0.022034848861608888],
                       'major_span_radians': 0.0369089872522531,
                       'component': '94',
                       'opacity': 0.78,
                       'authoring_reference_frame': 14},
                      {'direction': [-0.3704331015216248, -0.6660015726775923, 0.6474729511632462],
                       'axis_major': [-0.7425111069214706, 0.6311321957086623, 0.22438673676983564],
                       'major_span_radians': 0.13698931883700394,
                       'component': '1454',
                       'opacity': 0.6,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.49277455090420275, -0.6065136753867516, 0.6239506419181051],
                       'axis_major': [-0.7175745850992001, -0.12235403049206914, -0.6856502067687696],
                       'major_span_radians': 0.03199229302496015,
                       'component': '373',
                       'opacity': 0.7,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.5462548820249621, -0.5751926633552693, 0.6088998307490048],
                       'axis_major': [-0.7098892086862532, -0.06793577577732372, -0.7010292731122849],
                       'major_span_radians': 0.039972227217468355,
                       'component': '328',
                       'opacity': 0.68,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.5805647491043301, -0.5416523033549223, 0.6079122916735056],
                       'axis_major': [-0.5764409675644004, -0.25386466887357084, -0.7767036376965992],
                       'major_span_radians': 0.027430153478433448,
                       'component': '316',
                       'opacity': 0.66,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.5962180032505271, -0.5595996409789433, 0.575649489199975],
                       'axis_major': [-0.6698502146224191, 0.7419862946801163, 0.027514150489711744],
                       'major_span_radians': 0.04433873332404495,
                       'component': '647',
                       'opacity': 0.6,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.6687172665350944, -0.49750274929013516, 0.552547040428766],
                       'axis_major': [-0.5853167896193052, 0.8105221855453792, 0.021401928148922823],
                       'major_span_radians': 0.04222583565096934,
                       'component': '189',
                       'opacity': 0.46,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.711471105917365, -0.5537306782017196, 0.4326559851232678],
                       'axis_major': [-0.7018703771040035, 0.5901401820539354, -0.39888913155065037],
                       'major_span_radians': 0.04580361726991908,
                       'component': '94',
                       'opacity': 0.76,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.4354632847087265, -0.7975130559039444, 0.41754598948312144],
                       'axis_major': [-0.894414176350941, 0.43583737390592137, -0.10034472905567984],
                       'major_span_radians': 0.08958767294907599,
                       'component': '1454',
                       'opacity': 0.82,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.48588131150540725, -0.7831266421353409, 0.38811340289612667],
                       'axis_major': [-0.87357448577301, 0.44937805177743695, -0.18688762502406778],
                       'major_span_radians': 0.05601362671980154,
                       'component': '647',
                       'opacity': 0.75,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.3206874243213262, -0.8568988735073076, 0.4035887714791641],
                       'axis_major': [-0.9336078330009637, 0.35784689364659183, 0.017944772685366643],
                       'major_span_radians': 0.029581536584577052,
                       'component': '1353',
                       'opacity': 0.7,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.37819596602280836, -0.8613619966041701, 0.3391508839589722],
                       'axis_major': [-0.7536906296398553, 0.07378061540257272, -0.6530749234076408],
                       'major_span_radians': 0.09053428904046111,
                       'component': '501',
                       'opacity': 0.83,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.4758300095264492, -0.8207918341502535, 0.3160483618472365],
                       'axis_major': [-0.8789632372599674, 0.45673915028616013, -0.13716040296439286],
                       'major_span_radians': 0.12978264589743244,
                       'component': '189',
                       'opacity': 0.8,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.6322599031676729, -0.6881449535053457, 0.3559549659880173],
                       'axis_major': [-0.7017396551923443, 0.7033643071326062, 0.11331419938559587],
                       'major_span_radians': 0.06410586574077204,
                       'component': '328',
                       'opacity': 0.77,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.6521179862969075, -0.6602282632194397, 0.3726134356062706],
                       'axis_major': [-0.6490689290727679, 0.740189364329733, 0.1755825453895581],
                       'major_span_radians': 0.044435762951378875,
                       'component': '575',
                       'opacity': 0.67,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.532971398351998, -0.8045807005733676, 0.26189957007140113],
                       'axis_major': [-0.828391301195907, 0.5592238667791278, 0.032195014016960156],
                       'major_span_radians': 0.0776245788375468,
                       'component': '83',
                       'opacity': 0.81,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.7024838381548686, -0.6234827742242535, 0.3431991948953741],
                       'axis_major': [-0.6961369272828691, 0.7022454416267462, -0.14914663317561547],
                       'major_span_radians': 0.0245507868065403,
                       'component': '336',
                       'opacity': 0.65,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.28273322502492504, -0.9130995214088723, 0.29378765710950755],
                       'axis_major': [-0.9520591693140208, 0.3044416766406293, 0.02997671845514745],
                       'major_span_radians': 0.06729823565989508,
                       'component': '765',
                       'opacity': 0.54,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.21660736754468987, -0.9445489226143078, 0.2467966391860108],
                       'axis_major': [-0.9431447516079735, 0.26774598190605076, 0.19695194004502414],
                       'major_span_radians': 0.10327457458486093,
                       'component': '1454',
                       'opacity': 0.75,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.02538297800704449, -0.9467643657081622, 0.3209251318496501],
                       'axis_major': [-0.9904412516113282, 0.06735628873081537, 0.12037133161594887],
                       'major_span_radians': 0.029012138322195197,
                       'component': '1353',
                       'opacity': 0.75,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.019581703176066816, -0.9561116803502395, 0.2923474159259252],
                       'axis_major': [-0.9920938223966799, 0.05483506586147718, 0.11288473375223398],
                       'major_span_radians': 0.06445868992618513,
                       'component': '647',
                       'opacity': 0.7,
                       'authoring_reference_frame': 32},
                      {'direction': [0.04055426295191912, -0.9619901278620904, 0.27005618980557644],
                       'axis_major': [-0.9051823603972695, 0.07907285699984301, 0.4176031342213682],
                       'major_span_radians': 0.034867693866297345,
                       'component': '336',
                       'opacity': 0.69,
                       'authoring_reference_frame': 32},
                      {'direction': [0.03275173707883694, -0.9715411288945077, 0.2345957343702227],
                       'axis_major': [-0.9942490251175706, -0.007725159022793723, 0.10681384728036458],
                       'major_span_radians': 0.04976947359655685,
                       'component': '765',
                       'opacity': 0.64,
                       'authoring_reference_frame': 32},
                      {'direction': [-0.09447233628462488, -0.9712376578642533, 0.21856895850802843],
                       'axis_major': [-0.9938909167876581, 0.10459961071152728, 0.035210324707183605],
                       'major_span_radians': 0.06269539995496334,
                       'component': '189',
                       'opacity': 0.55,
                       'authoring_reference_frame': 32},
                      {'direction': [0.8041766551849202, 0.2695650597034545, 0.529749550110868],
                       'axis_major': [0.33942208660146794, -0.9399070459527613, -0.03697826517644312],
                       'major_span_radians': 0.1415289859446571,
                       'component': '1454',
                       'opacity': 0.48,
                       'authoring_reference_frame': 52},
                      {'direction': [0.8615309650009043, 0.44175404281197367, 0.25023541316905495],
                       'axis_major': [0.4597456115900364, -0.8879178003224574, -0.015360745236877624],
                       'major_span_radians': 0.1482844388194367,
                       'component': '1454',
                       'opacity': 0.9,
                       'authoring_reference_frame': 52},
                      {'direction': [0.8524509323705046, -0.02172768330807375, 0.5223555452742138],
                       'axis_major': [-0.2947380503400664, -0.8451974058069888, 0.44583722018116984],
                       'major_span_radians': 0.044038213785699415,
                       'component': '575',
                       'opacity': 0.55,
                       'authoring_reference_frame': 52},
                      {'direction': [0.920281556357845, -0.007450574584499767, 0.3911858202516338],
                       'axis_major': [0.00014615101573435232, -0.9998120559217903, -0.019386373392758567],
                       'major_span_radians': 0.03732924405577836,
                       'component': '189',
                       'opacity': 0.57,
                       'authoring_reference_frame': 52},
                      {'direction': [0.9044707060102759, 0.3345301387924419, 0.2646173240904358],
                       'axis_major': [0.3405141261843193, -0.9399236226810316, 0.024366234733646124],
                       'major_span_radians': 0.014608855250204805,
                       'component': '1353',
                       'opacity': 0.52,
                       'authoring_reference_frame': 52},
                      {'direction': [-0.3121294976499201, 0.8928855412253697, 0.3245467408055227],
                       'axis_major': [0.8750595420930406, 0.13718183915924612, 0.4641680092345926],
                       'major_span_radians': 0.027872346218344345,
                       'component': '328',
                       'opacity': 0.8,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.27351274597385444, 0.9044110814072536, 0.3274620185878113],
                       'axis_major': [0.9615816102520162, 0.26541034102575584, 0.0701295779377833],
                       'major_span_radians': 0.03118851456784073,
                       'component': '189',
                       'opacity': 0.65,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.29329131197489133, 0.9090380670360628, 0.29602364601393877],
                       'axis_major': [0.9550720844270468, 0.29240764001193403, 0.04832272354521213],
                       'major_span_radians': 0.017731004043208733,
                       'component': '83',
                       'opacity': 0.7,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.3336643493802005, 0.8993581274782305, 0.2825297515157272],
                       'axis_major': [0.9212100209840978, 0.247455506966582, 0.3002296942515684],
                       'major_span_radians': 0.009585384289737832,
                       'component': '336',
                       'opacity': 0.61,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.30351803793883814, 0.909216229211142, 0.28496078534568625],
                       'axis_major': [0.9518820012719692, 0.2760323828920433, 0.1331419515006866],
                       'major_span_radians': 0.008890020306254076,
                       'component': '647',
                       'opacity': 0.66,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.29986712889826034, 0.9164460780360774, 0.2649646977591662],
                       'axis_major': [0.9407961498300951, 0.33010503665105045, -0.07702771736510154],
                       'major_span_radians': 0.020049109312192188,
                       'component': '575',
                       'opacity': 0.72,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.2269204664265221, 0.9414221257612956, 0.24946238803445495],
                       'axis_major': [0.9738395854760679, 0.21618218972034495, 0.07001230325819358],
                       'major_span_radians': 0.06048348822517587,
                       'component': '1454',
                       'opacity': 0.85,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.21197185037686314, 0.9305766771752306, 0.2984878264608382],
                       'axis_major': [0.3475992889416775, 0.35724741536040694, -0.866919268758948],
                       'major_span_radians': 0.01827398904077439,
                       'component': '316',
                       'opacity': 0.79,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.28058734055620443, 0.9250841277441769, 0.25591033764854465],
                       'axis_major': [0.9595330807904782, 0.2637327712745843, 0.09869798490628583],
                       'major_span_radians': 0.009952333268678955,
                       'component': '765',
                       'opacity': 0.65,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.3782160324636169, 0.8922987939212291, 0.24648629810640652],
                       'axis_major': [0.9240518272890039, 0.3798715437560323, 0.04272974055926103],
                       'major_span_radians': 0.019234561011321028,
                       'component': '189',
                       'opacity': 0.55,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.5143155011845894, 0.8173303516467476, 0.2597126518255292],
                       'axis_major': [0.8551015183353302, 0.46563166438738907, 0.22800997009000054],
                       'major_span_radians': 0.014746362540426043,
                       'component': '94',
                       'opacity': 0.75,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.493792286831093, 0.8141941782481298, 0.3053801198064018],
                       'axis_major': [0.8268058453603174, 0.5483854748458805, -0.12516175556482534],
                       'major_span_radians': 0.014397138257144206,
                       'component': '1353',
                       'opacity': 0.63,
                       'authoring_reference_frame': 137},
                      {'direction': [-0.4817923496882415, 0.8270125261705296, 0.2897005580576649],
                       'axis_major': [0.07248804847544671, 0.36708140597972017, -0.9273600833614596],
                       'major_span_radians': 0.009147487017133513,
                       'component': '55',
                       'opacity': 0.44,
                       'authoring_reference_frame': 137}],
           'wisps': [{'direction': [-0.8155724829841233, -0.5491579537424407, 0.1823926172862462],
                      'axis_major': [-0.5429863051165423, 0.8352416256959778, 0.08681762010459176],
                      'major_span_radians': 0.04125879737547429,
                      'sigma_radians': 0.001704543803710147,
                      'opacity': 0.26,
                      'phase': 1.3,
                      'authoring_reference_frame': 14},
                     {'direction': [-0.48551105934049804, -0.675874543242889, 0.5545021307932763],
                      'axis_major': [-0.7196713157581893, 0.6690974737902061, 0.18542321279289964],
                      'major_span_radians': 0.11281182775563885,
                      'sigma_radians': 0.006372605772348686,
                      'opacity': 0.27,
                      'phase': 2.2,
                      'authoring_reference_frame': 32},
                     {'direction': [-0.6901623705746599, -0.523404284330415, 0.4997237810904462],
                      'axis_major': [-0.5432054317060911, 0.8309620483304505, 0.12012465691714334],
                      'major_span_radians': 0.06348882693265562,
                      'sigma_radians': 0.0050981094619448756,
                      'opacity': 0.21,
                      'phase': 1.1,
                      'authoring_reference_frame': 32},
                     {'direction': [-0.3862673466810501, -0.8823445627925239, 0.2688226355767889],
                      'axis_major': [-0.8031888756178219, 0.4650476642351079, 0.37231478626727876],
                      'major_span_radians': 0.17009655325057235,
                      'sigma_radians': 0.0050981094619448756,
                      'opacity': 0.15,
                      'phase': 3.1,
                      'authoring_reference_frame': 32},
                     {'direction': [0.840486800643777, 0.1410537555033641, 0.5231498599846749],
                      'axis_major': [0.21386155183771965, -0.9734907385068913, -0.08111115020063445],
                      'major_span_radians': 0.21943763304301125,
                      'sigma_radians': 0.0037499824220233137,
                      'opacity': 0.24,
                      'phase': 4.1,
                      'authoring_reference_frame': 52},
                     {'direction': [0.7854876693877136, 0.2821606468275655, 0.5508125730425075],
                      'axis_major': [0.37641625687557145, -0.9242847377987006, -0.06331291362882555],
                      'major_span_radians': 0.08378536760256107,
                      'sigma_radians': 0.002678565022576775,
                      'opacity': 0.2,
                      'phase': 2.2,
                      'authoring_reference_frame': 52},
                     {'direction': [0.8369777169773241, 0.4163403976630883, 0.3551464128456987],
                      'axis_major': [0.43841046961409874, -0.8985485783278762, 0.020167114758885236],
                      'major_span_radians': 0.05775384579497106,
                      'sigma_radians': 0.0021428538629827973,
                      'opacity': 0.2,
                      'phase': 1.1,
                      'authoring_reference_frame': 52},
                     {'direction': [0.8595657307211536, 0.37872236845477936, 0.3430978318232449],
                      'axis_major': [0.3741049265598671, -0.9237199013308465, 0.08238354088631868],
                      'major_span_radians': 0.061641942504936514,
                      'sigma_radians': 0.0016071414734441997,
                      'opacity': 0.13,
                      'phase': 3.0,
                      'authoring_reference_frame': 52}]},
 'return': {'clumps': [{'direction': [-0.2728691225486514, 0.9351301590641115, 0.22599563617083102],
                        'axis_major': [0.15595093416751485, 0.27479827820658753, -0.9487703686493242],
                        'major_span_radians': 0.025942323762146776,
                        'component': '316',
                        'opacity': 0.72,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.23723051308079754, 0.947097176407421, 0.21616804135790374],
                        'axis_major': [0.9714171789547654, 0.23319527100003182, 0.04436924627247044],
                        'major_span_radians': 0.018844353494409348,
                        'component': '647',
                        'opacity': 0.7,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.2278515048136208, 0.9480628797819506, 0.22194699307204685],
                        'axis_major': [0.9729296133886208, 0.21263717470807159, 0.09051739790580524],
                        'major_span_radians': 0.027651244310034486,
                        'component': '1454',
                        'opacity': 0.72,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.259790000594979, 0.9520548434754789, 0.1615572053662174],
                        'axis_major': [0.9641469813297793, 0.2651033333548055, -0.011866803986121903],
                        'major_span_radians': 0.014902891491074474,
                        'component': '336',
                        'opacity': 0.68,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.243976630353443, 0.9578466446117246, 0.15167468228890413],
                        'axis_major': [0.9684514317625104, 0.24883109153800442, -0.013598242575760163],
                        'major_span_radians': 0.017522164395305035,
                        'component': '189',
                        'opacity': 0.65,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.15804340013169665, 0.9782993609057796, 0.13398747749754766],
                        'axis_major': [0.9866024036848675, 0.15088841489300928, 0.062035339076341636],
                        'major_span_radians': 0.07081030719280212,
                        'component': '1454',
                        'opacity': 0.86,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.15164441208111362, 0.9818433312349948, 0.1139633502225244],
                        'axis_major': [0.9849707489069116, 0.14046045342739572, 0.1005160923470873],
                        'major_span_radians': 0.06701033097473798,
                        'component': '189',
                        'opacity': 0.75,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.3331986191732844, 0.9328567882511961, 0.13695580599112808],
                        'axis_major': [0.9422249107176063, 0.32412734412485505, 0.08457944439263532],
                        'major_span_radians': 0.03242489762608843,
                        'component': '1454',
                        'opacity': 0.65,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.3115570244348624, 0.9427080370377683, 0.11930539564366782],
                        'axis_major': [0.949411991198047, 0.3140268093516876, -0.002008476476934445],
                        'major_span_radians': 0.015156261531650955,
                        'component': '765',
                        'opacity': 0.6,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.33777052395851653, 0.9353056337605766, 0.10542506628176804],
                        'axis_major': [0.940594089406833, 0.33953054700948204, 0.001329142720920144],
                        'major_span_radians': 0.019694870251437943,
                        'component': '647',
                        'opacity': 0.62,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.29937752994109823, 0.9490002131270873, 0.09885185911812537],
                        'axis_major': [0.953588314350751, 0.30110174989350164, -0.0026576201317035602],
                        'major_span_radians': 0.016100354555304914,
                        'component': '336',
                        'opacity': 0.6,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.25348952852122597, 0.9617965088046679, 0.10339504137645568],
                        'axis_major': [0.9673378640315669, 0.25211663744188606, 0.02635636423792765],
                        'major_span_radians': 0.01906834975270185,
                        'component': '94',
                        'opacity': 0.66,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.20500835591234035, 0.9738728713279885, 0.09768932642565523],
                        'axis_major': [0.9782325383279984, 0.20715168866353645, -0.012217972016929547],
                        'major_span_radians': 0.015361807508008472,
                        'component': '1353',
                        'opacity': 0.63,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.47442490360613365, 0.8672130304095524, 0.15120373912767962],
                        'axis_major': [0.8776268695184347, 0.4525913083530518, 0.15789928911348855],
                        'major_span_radians': 0.01654280414265005,
                        'component': '83',
                        'opacity': 0.65,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.42781166384337005, 0.8550320106422433, 0.2930826522615249],
                        'axis_major': [0.8701249540065703, 0.4773593130096891, -0.12251796071589481],
                        'major_span_radians': 0.013208260719384796,
                        'component': '1353',
                        'opacity': 0.46,
                        'authoring_reference_frame': 343},
                       {'direction': [-0.36217655952371286, 0.8753849491302722, 0.3202020152462455],
                        'axis_major': [0.22870310318337547, 0.4164791379831498, -0.879909096565723],
                        'major_span_radians': 0.01545994888281986,
                        'component': '112',
                        'opacity': 0.79,
                        'authoring_reference_frame': 355}],
            'wisps': []}}
