"""S09/S10 appearance candidate: native paving/sky plus display finishing.

The source uses a warm centre and substantial edge falloff. R11's flat lot
cannot match both with global scene exposure: the measured centre is dark,
while its lower corners are already near the source level. This candidate
keeps the one-key lighting rig, car materials, mesh/UV and contact geometry.

No reference pixels or AI image are read by this production module. The
native scene hook changes only the retained paving colour ramp and the
existing camera-sky branch. Finishing is an explicit display-RGB operation
on a newly rendered main beauty, before the existing fade and title steps.
All parameters remain candidates until native and continuous-motion QA.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


VERSION = 'V01_S09_S10_BOUNDED_APPEARANCE_R12A'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
R11_RUN_ID = 49163408282
R11_COMMIT = '63856e4cb6cdb0300d149caf0297a987094b41bc'
R11_FRAME195_SHA256 = '6a415b9e92791d56d0acb0cb835f1034b8b6bf0d49c3a3964bbdc703ee0f5de6'
PAVING_NAME = 'Open lot dusty pale paving'
PAVING_GAIN_RGB = (2.10, 1.64, 1.00)
PAVING_ORIGINAL_RAMP = ((.24, .21, .135, 1.), (.42, .36, .23, 1.))
# The largest resulting diffuse channel is .882, below the .90 bound.
PAVING_DIFFUSE_MAX = .90

DISPLAY_LIFT = .35
VIGNETTE_ABC = (.036, .039, .158)
VIGNETTE_CENTRE = (.5, .5)

# A smooth fixed-world altitude/solar-angle correction of the inherited
# camera-sky colour, not a pixel-coordinate background or reference texture.
SKY_BASE_RGB = (.6284, .6881, .4402)
SKY_HORIZON_RGB = (2.0294, 1.8477, 1.1241)
SKY_ALTITUDE_SCALE = .08982
SKY_HG_G = .20
SKY_BACKGROUND_FRACTION_PROXY = .85
SKY_GAIN_BOUNDS = (.25, 3.20)
SUN_SOURCE_DIRECTION = (.5628194321952977, .36427939643888185, .7419803286297331)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def shot_for_frame(frame):
    f = int(frame)
    if f != float(frame):
        raise ValueError('Mall appearance requires an absolute integer frame')
    if 188 <= f <= 200:
        return 9
    if 202 <= f <= 217:
        return 10
    return None


def _smooth(value):
    value = min(1., max(0., value))
    return value*value*(3.-2.*value)


def vignette_transmission(x, y):
    """Display-domain optical-style falloff, continuous and content-agnostic."""
    xx = (2.*(x-VIGNETTE_CENTRE[0]))**2
    yy = (2.*(y-VIGNETTE_CENTRE[1]))**2
    a, b, c = VIGNETTE_ABC
    return math.exp(-a*xx-b*yy-c*(xx+yy)**2)


def display_tone(value):
    """Monotone midtone lift; exactly fixes black and white, never clips."""
    if not 0. <= value <= 1.:
        raise ValueError('Display tone input must be in [0,1]')
    return value+DISPLAY_LIFT*value*(1.-value)


def sky_effective_gain(direction):
    """Pure post-volume gain proxy used in the numeric calibration only."""
    size = math.sqrt(sum(float(v)**2 for v in direction))
    if size <= 0:
        raise ValueError('Sky direction must be nonzero')
    direction = tuple(float(v)/size for v in direction)
    cosine = max(-1., min(1., sum(a*b for a, b in zip(direction, SUN_SOURCE_DIRECTION))))
    g = SKY_HG_G
    phase = ((1.+g*g)/(1.+g*g-2.*g*cosine))**1.5
    horizon = math.exp(-max(0., direction[2])/SKY_ALTITUDE_SCALE)
    return tuple((base+amplitude*horizon)*phase
                 for base, amplitude in zip(SKY_BASE_RGB, SKY_HORIZON_RGB))


def sky_world_gain(direction):
    """Bounded native-world multiplier; additive scatter is an uncertainty."""
    lo, hi = SKY_GAIN_BOUNDS
    return tuple(min(hi, max(lo, 1.+(value-1.)/SKY_BACKGROUND_FRACTION_PROXY))
                 for value in sky_effective_gain(direction))


def film_streak_state(frame):
    """Three sparse, deterministic photographic bands; not scene objects."""
    if shot_for_frame(frame) is None:
        return []
    f = float(frame)
    tracks = []
    # F194--199 upper-sky witnesses: X283,242,198,168,128,94 at1080px.
    envelope = _smooth((f-193.)/3.)*(1.-_smooth((f-198.)/1.6))
    if envelope > 0 and f <= 200:
        tracks.append({'id': 'source_observed_S09_band',
                       'centre_x': .224074-.03466*(f-195.),
                       'sigma_x': .0064, 'opacity': .055*envelope,
                       'vertical_phase': .3})
    # A weaker opposite-direction band is visible on the S10 road203--205.
    envelope = _smooth(f-202.)*(1.-_smooth((f-203.)/3.))
    if envelope > 0 and 202 <= f <= 206:
        tracks.append({'id': 'source_observed_S10_early_band',
                       'centre_x': .200+.0305*(f-203.),
                       'sigma_x': .0060, 'opacity': .040*envelope,
                       'vertical_phase': 1.1})
    # F210--213 road witnesses: X341,328,307,280. Only this sparse path
    # and soft width/strength are reconstructed, never sampled source pixels.
    envelope = _smooth((f-208.)/2.)*(1.-_smooth((f-211.)/3.))
    if envelope > 0 and 208 <= f <= 214:
        dt = f-211.
        tracks.append({'id': 'source_observed_S10_late_band',
                       'centre_x': .30254-.01648*dt-.00291*dt*dt,
                       'sigma_x': .0055, 'opacity': .060*envelope,
                       'vertical_phase': 2.0})
    return tracks


def finishing_recipe(frame):
    shot = shot_for_frame(frame)
    return {
        'schema': VERSION, 'frame_zero_based': int(frame), 'shot': shot,
        'required': shot is not None,
        'domain': 'Display sRGB after native AgX beauty; before display fade and independent title',
        'tone_formula': 'c + k*c*(1-c)', 'tone_k': DISPLAY_LIFT,
        'vignette_formula': 'exp(-a*nx^2-b*ny^2-c*(nx^2+ny^2)^2)',
        'vignette_abc': list(VIGNETTE_ABC), 'vignette_centre': list(VIGNETTE_CENTRE),
        'film_streaks': film_streak_state(frame),
        'reference_sha256': REFERENCE_SHA256,
        'input_requirement': 'Fresh main-beauty PNG only; never phone auxiliary, title, mask or already finished input',
        'alpha_preserved': True, 'reference_pixels_used': False,
        'quality_pass': False, 'motion_pass': False,
    }


def _value(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    try:
        return list(value)
    except TypeError:
        return str(value)


def _node_state(node):
    result = {'name': node.name, 'type': node.bl_idname,
              'inputs': [_value(s.default_value) if hasattr(s, 'default_value') else None
                         for s in node.inputs]}
    for key in ('operation', 'blend_type', 'projection', 'vector_type', 'sky_type',
                'sun_disc', 'sun_elevation', 'sun_rotation', 'air_density', 'dust_density'):
        if hasattr(node, key):
            result[key] = _value(getattr(node, key))
    if hasattr(node, 'color_ramp'):
        result['ramp'] = [(e.position, list(e.color)) for e in node.color_ramp.elements]
    if hasattr(node, 'image') and node.image:
        result['image'] = [node.image.name, node.image.filepath]
    return result


def _material_state(material):
    if not material.use_nodes:
        return [material.name, list(material.diffuse_color)]
    tree = material.node_tree
    return {'nodes': [_node_state(n) for n in tree.nodes],
            'links': sorted((l.from_node.name, l.from_socket.identifier,
                             l.to_node.name, l.to_socket.identifier) for l in tree.links)}


def _world_shader(world, sun_direction):
    nodes, links = world.node_tree.nodes, world.node_tree.links
    prefix = 'MALL R12 appearance '
    if nodes.get(prefix+'world gain'):
        raise RuntimeError('Mall appearance was already applied to this world graph')
    branch = nodes.get('Mall physical sky versus unchanged camera sky')
    if branch is None or len(branch.inputs[2].links) != 1 or len(branch.inputs[1].links) != 1:
        raise RuntimeError('Expected the verified one-key mall world split')
    camera_bg = branch.inputs[2].links[0].from_node
    physical_bg = branch.inputs[1].links[0].from_node
    if camera_bg.type != 'BACKGROUND' or camera_bg == physical_bg or len(camera_bg.inputs['Color'].links) != 1:
        raise RuntimeError('Mall camera/physical sky separation no longer matches R11')
    source_socket = camera_bg.inputs['Color'].links[0].from_socket
    old_nodes = list(nodes)
    before = [_node_state(node) for node in old_nodes]

    def original_links():
        return sorted((l.from_node.name, l.from_socket.identifier,
                       l.to_node.name, l.to_socket.identifier) for l in links
                      if l.from_node in old_nodes and l.to_node in old_nodes
                      and not (l.to_node == camera_bg and l.to_socket == camera_bg.inputs['Color']))

    old_links = original_links()

    def scalar(operation, first=None, second=None, name=''):
        node = nodes.new('ShaderNodeMath'); node.operation = operation
        node.name = prefix+(name or operation)
        for index, value in enumerate((first, second)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                node.inputs[index].default_value = value
            else:
                links.new(value, node.inputs[index])
        return node.outputs[0]

    coord = nodes.new('ShaderNodeTexCoord'); coord.name = prefix+'world direction'
    normal = nodes.new('ShaderNodeVectorMath'); normal.operation = 'NORMALIZE'
    links.new(coord.outputs['Generated'], normal.inputs[0])
    separate = nodes.new('ShaderNodeSeparateXYZ'); links.new(normal.outputs['Vector'], separate.inputs[0])
    positive_z = scalar('MAXIMUM', separate.outputs['Z'], 0., 'positive altitude')
    exponent = scalar('MULTIPLY', positive_z, -1./SKY_ALTITUDE_SCALE)
    horizon = scalar('EXPONENT', exponent, name='smooth horizon falloff')
    dot = nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    links.new(normal.outputs['Vector'], dot.inputs[0]); dot.inputs[1].default_value = sun_direction
    g = SKY_HG_G
    denominator = scalar('SUBTRACT', 1.+g*g, scalar('MULTIPLY', dot.outputs['Value'], 2.*g))
    phase = scalar('POWER', scalar('DIVIDE', 1.+g*g, denominator), 1.5, 'solar scattering angle')
    combine = nodes.new('ShaderNodeCombineRGB'); combine.name = prefix+'world gain'
    for index, (base, amplitude) in enumerate(zip(SKY_BASE_RGB, SKY_HORIZON_RGB)):
        effective = scalar('MULTIPLY', scalar('ADD', base, scalar('MULTIPLY', amplitude, horizon)), phase)
        gain = scalar('ADD', 1., scalar('DIVIDE', scalar('SUBTRACT', effective, 1.), SKY_BACKGROUND_FRACTION_PROXY))
        bounded = scalar('MINIMUM', scalar('MAXIMUM', gain, SKY_GAIN_BOUNDS[0]), SKY_GAIN_BOUNDS[1])
        links.new(bounded, combine.inputs[index])
    multiply = nodes.new('ShaderNodeMixRGB'); multiply.blend_type = 'MULTIPLY'
    multiply.name = prefix+'retained camera sky colour'; multiply.inputs[0].default_value = 1.
    links.new(source_socket, multiply.inputs[1]); links.new(combine.outputs[0], multiply.inputs[2])
    links.new(multiply.outputs[0], camera_bg.inputs['Color'])
    if before != [_node_state(node) for node in old_nodes] or old_links != original_links():
        raise RuntimeError('Mall appearance changed an original world node or protected link')
    return {
        'camera_background_node': camera_bg.name,
        'physical_background_node_unchanged': physical_bg.name,
        'base_rgb': list(SKY_BASE_RGB), 'horizon_amplitude_rgb': list(SKY_HORIZON_RGB),
        'altitude_scale': SKY_ALTITUDE_SCALE, 'solar_hg_g': SKY_HG_G,
        'actual_sun_source_direction': list(sun_direction), 'world_gain_bounds': list(SKY_GAIN_BOUNDS),
        'background_fraction_proxy': SKY_BACKGROUND_FRACTION_PROXY,
        'additive_scatter_fraction_measured': False,
        'physical_light_branch_unchanged': True,
        'original_camera_cloud_detail_retained': True,
        'fixed_world_direction_not_camera_pixel_map': True,
        'limitation': 'Camera-sky photometry retains the inherited split. Haze scatter is additive;85% background is an inference, not a measured AOV.',
    }


def refine_mall_appearance(camera, frame, shot=None):
    """Call after mall lighting and context; root owns the environment hook."""
    expected = shot_for_frame(frame)
    if expected is None:
        return {'schema': VERSION, 'applied': False, 'frame': int(frame), 'scene_mutated': False}
    if shot is not None and int(shot) != expected:
        raise ValueError('Mall appearance shot/frame mismatch')
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    if camera != scene.camera or scene.view_settings.view_transform != 'AgX':
        raise RuntimeError('Mall appearance requires the native active AgX camera')
    if scene.view_settings.look != 'AgX - Medium High Contrast' or scene.view_settings.exposure != 0:
        raise RuntimeError('Mall appearance calibration requires the pinned view/look and zero exposure')
    paving = bpy.data.materials.get(PAVING_NAME)
    if paving is None or not paving.use_nodes:
        raise RuntimeError('Expected the licensed native concrete-floor paving')
    ramps = [n for n in paving.node_tree.nodes if n.type == 'VALTORGB']
    if len(ramps) != 1 or len(ramps[0].color_ramp.elements) != 2:
        raise RuntimeError('Mall paving colour-ramp structure changed')
    ramp = ramps[0].color_ramp
    previous_ramp = [list(element.color) for element in ramp.elements]
    for actual, expected_colour in zip(previous_ramp, PAVING_ORIGINAL_RAMP):
        if max(abs(a-b) for a, b in zip(actual, expected_colour)) > 1e-6:
            raise RuntimeError('Mall paving was already changed or differs from the reviewed R11 source')
    protected_materials = {m: _material_state(m) for m in bpy.data.materials if m != paving}
    object_states = {o: (tuple(v for row in o.matrix_world for v in row),
                         o.hide_render, o.data,
                         tuple(s.material for s in o.material_slots)) for o in scene.objects}
    mesh_states = {m: (len(m.vertices), len(m.polygons), len(m.uv_layers)) for m in bpy.data.meshes}
    light_states = {o: (tuple(v for row in o.matrix_world for v in row), o.data.energy, tuple(o.data.color))
                    for o in scene.objects if o.type == 'LIGHT'}
    suns = [o for o in light_states if o.data.type == 'SUN']
    if len(suns) != 1:
        raise RuntimeError('Mall appearance requires the single verified SUN')
    sun_source = -(suns[0].matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    if max(abs(a-b) for a, b in zip(sun_source, SUN_SOURCE_DIRECTION)) > 1e-5:
        raise RuntimeError('Mall single-key direction differs from the R11 source used for calibration')
    for element in ramp.elements:
        colour = [float(element.color[i])*PAVING_GAIN_RGB[i] for i in range(3)]
        if min(colour) < 0 or max(colour) > PAVING_DIFFUSE_MAX:
            raise RuntimeError('Paving candidate exceeds the bounded diffuse reflectance')
        element.color = (*colour, float(element.color[3]))
    sky = _world_shader(scene.world, sun_source)
    if any(_material_state(m) != state for m, state in protected_materials.items()):
        raise RuntimeError('Mall appearance changed a protected car/context material')
    for obj, state in object_states.items():
        actual = (tuple(v for row in obj.matrix_world for v in row), obj.hide_render,
                  obj.data, tuple(s.material for s in obj.material_slots))
        if actual != state:
            raise RuntimeError('Mall appearance changed object pose, visibility, mesh or material binding')
    if mesh_states != {m: (len(m.vertices), len(m.polygons), len(m.uv_layers)) for m in bpy.data.meshes}:
        raise RuntimeError('Mall appearance changed mesh/UV layer structure')
    for light, state in light_states.items():
        if state != (tuple(v for row in light.matrix_world for v in row), light.data.energy, tuple(light.data.color)):
            raise RuntimeError('Mall appearance changed the verified one-key lighting rig')
    recipe = finishing_recipe(frame)
    scene['mall_display_finishing_required'] = True
    scene['mall_display_finishing_recipe_json'] = json.dumps(recipe, sort_keys=True)
    result = {
        'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': expected,
        'module_sha256': _sha(__file__), 'reference_sha256': REFERENCE_SHA256,
        'source_evidence': {'run_id': R11_RUN_ID, 'commit': R11_COMMIT,
                            'frame195_sha256': R11_FRAME195_SHA256},
        'paving_material': paving.name, 'paving_ramp_before': previous_ramp,
        'paving_ramp_after': [list(e.color) for e in ramp.elements],
        'paving_gain_rgb': list(PAVING_GAIN_RGB), 'diffuse_channel_maximum': PAVING_DIFFUSE_MAX,
        'licensed_maps_coordinates_roughness_bump_preserved': True,
        'protected_material_count': len(protected_materials),
        'car_regional_dirty_paint_nodes_unchanged': True,
        'object_pose_bindings_and_mesh_uv_structure_unchanged': True,
        'one_key_direction_energy_colour_unchanged': True,
        'sky': sky, 'display_finishing_recipe': recipe,
        'display_finishing_applied_in_scene': False,
        'billboard_six_people_asset': 'UNRESOLVED; provisional print is not accepted',
        'status': 'CANDIDATE_PENDING_GITHUB_F195_F210_AND_ALL_MALL_MOTION',
        'quality_pass': False, 'motion_pass': False,
    }
    scene['mall_appearance_refinement_json'] = json.dumps(result, sort_keys=True)
    return result


def finish_mall_display(image_path, frame, *, pass_role):
    """Finish fresh native main beauty only; call before fade/title compositing.

    Alpha is copied unchanged. An output-hash receipt prevents double grading.
    Scene-linear EXR/phone auxiliaries, masks and title layers are rejected by
    role. No reference image is opened or used as a pixel source.
    """
    shot = shot_for_frame(frame)
    if shot is None or pass_role != 'main_beauty':
        return {'schema': VERSION, 'applied': False, 'frame': int(frame),
                'pass_role': pass_role, 'image_modified': False}
    import struct
    import subprocess
    import numpy as np
    path = Path(image_path)
    if path.suffix.lower() != '.png':
        raise ValueError('Mall display finishing accepts native display PNG only')
    before_sha = _sha(path)
    sidecar = path.with_suffix('.mall_display.json')
    source_sha = _sha(__file__)
    if sidecar.exists():
        old = json.loads(sidecar.read_text())
        if before_sha == old.get('output_sha256'):
            if old.get('module_sha256') != source_sha or old.get('frame_zero_based') != int(frame):
                raise RuntimeError('Refuse double grading a previous candidate; render a fresh main beauty')
            return {**old, 'idempotent_existing_output': True}
        if before_sha != old.get('input_sha256'):
            raise RuntimeError('A finishing receipt already exists for another processing stage; use a fresh native beauty/output path')
    header = path.read_bytes()[:33]
    if len(header) != 33 or header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR':
        raise ValueError('Mall beauty is not a valid PNG header')
    width, height, depth, colour_type, _, _, _ = struct.unpack('>IIBBBBB', header[16:29])
    if depth != 8 or colour_type not in (2, 6):
        raise ValueError('Mall beauty PNG must use RGB8 or straight RGBA8')
    channels = 4 if colour_type == 6 else 3
    mode, pixel_format = ('RGBA', 'rgba') if channels == 4 else ('RGB', 'rgb24')
    # FFmpeg already belongs to the pinned GitHub finishing path. Avoid a
    # new Pillow dependency in Blender's bundled Python interpreter.
    decoded = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '1',
                              '-i', str(path), '-frames:v', '1', '-f', 'rawvideo',
                              '-pix_fmt', pixel_format, 'pipe:1'], capture_output=True)
    if decoded.returncode or len(decoded.stdout) != width*height*channels:
        raise RuntimeError('Mall beauty PNG decode failed: '+decoded.stderr.decode(errors='replace')[-1200:])
    pixels = np.frombuffer(decoded.stdout, dtype=np.uint8).reshape((height, width, channels))
    x = (np.arange(width, dtype=np.float64)+.5)/width
    y = (np.arange(height, dtype=np.float64)+.5)/height
    xx = (2.*(x-VIGNETTE_CENTRE[0]))**2
    yy = (2.*(y-VIGNETTE_CENTRE[1]))**2
    a, b, c = VIGNETTE_ABC
    transmission = np.exp(-a*xx[None, :]-b*yy[:, None]-c*(xx[None, :]+yy[:, None])**2)
    film_min = 1.
    for track in film_streak_state(frame):
        # Subpixel bend/strength variation is procedural reconstruction, not
        # per-row source measurements or a stored image mask.
        centre = track['centre_x']+.0007*np.sin(math.tau*y+track['vertical_phase'])
        profile = np.exp(-.5*((x[None, :]-centre[:, None])/track['sigma_x'])**2)
        vertical = .86+.14*np.cos(math.pi*y+track['vertical_phase'])**2
        band = 1.-track['opacity']*profile*vertical[:, None]
        film_min = min(film_min, float(band.min()))
        transmission *= band
    rgb = pixels[..., :3].astype(np.float64)/255.
    graded = (rgb+DISPLAY_LIFT*rgb*(1.-rgb))*transmission[..., None]
    if not np.isfinite(graded).all() or graded.min() < 0 or graded.max() > 1.:
        raise RuntimeError('Mall display finishing violated its bounded range')
    output = pixels.copy()
    output[..., :3] = np.rint(graded*255.).astype(np.uint8)
    if mode == 'RGBA' and not np.array_equal(output[..., 3], pixels[..., 3]):
        raise RuntimeError('Mall display finishing changed alpha')
    temporary = path.with_name(path.name+'.mall_display.tmp')
    encoded = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y',
                              '-f', 'rawvideo', '-pix_fmt', pixel_format,
                              '-s', str(width)+'x'+str(height), '-i', 'pipe:0',
                              '-frames:v', '1', '-threads', '1', '-pix_fmt', pixel_format,
                              '-c:v', 'png', '-f', 'image2', '-update', '1', str(temporary)],
                             input=output.tobytes(), capture_output=True)
    if encoded.returncode or not temporary.is_file() or not temporary.stat().st_size:
        raise RuntimeError('Mall beauty PNG encode failed: '+encoded.stderr.decode(errors='replace')[-1200:])
    temporary.replace(path)
    result = {
        **finishing_recipe(frame), 'applied': True,
        'pass_role': pass_role, 'module_sha256': source_sha,
        'input_sha256': before_sha, 'output_sha256': _sha(path),
        'width': width, 'height': height, 'mode': mode,
        'transmission_range': [float(transmission.min()), float(transmission.max())],
        'film_only_min_transmission': film_min,
        'alpha_sha256_before': hashlib.sha256(pixels[..., 3].tobytes()).hexdigest() if mode == 'RGBA' else None,
        'alpha_sha256_after': hashlib.sha256(output[..., 3].tobytes()).hexdigest() if mode == 'RGBA' else None,
        'idempotent_existing_output': False,
        'status': 'DISPLAY_FINISH_APPLIED_NATIVE_AND_MOTION_QA_PENDING',
    }
    sidecar.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    return result
