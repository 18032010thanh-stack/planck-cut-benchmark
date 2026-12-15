"""Independent V02 environment-canary builder.

The 1086-frame car reference is not the legacy DreamHouse project.  This module
never imports V01 scene builders.  Input registration and visual acceptance are
separate: an explicitly configured diagnostic may render while remaining
unreviewed, but empty layouts, unpinned assets and the wrong source cannot render.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SOURCE_SHA256 = 'e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
FRAME_COUNT = 1086
FPS = 24
PREFIX = 'car_references/video02/'


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def project_file(root, relative):
    """Resolve an explicit project file without path traversal or V01 fallback."""
    if not isinstance(relative, str) or not relative.startswith(PREFIX):
        raise ValueError('V02 input must have an explicit car_references/video02 path')
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('V02 input cannot traverse outside its project directory')
    root = Path(root).resolve()
    path = (root / rel).resolve()
    if not path.is_relative_to(root / PREFIX):
        raise ValueError('V02 input resolves outside its project directory')
    return path


def read_json(root, relative):
    path = project_file(root, relative)
    return json.loads(path.read_text()), path


def _vec(value, count, label):
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f'{label} must contain {count} numbers')
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in value):
        raise ValueError(f'{label} contains a non-finite number')
    return value


def inspect_inputs(root, request_path, frame):
    """Pure preflight; always returns explicit blockers and content provenance."""
    root = Path(root).resolve()
    errors, inputs = [], {}
    request, request_file = read_json(root, request_path)
    inputs[request_path] = sha256_file(request_file)
    if request.get('schema') != 'CAR_VIDEO_02_CANARY_REQUEST_R01':
        errors.append('Wrong V02 canary request schema')
    if (request.get('source_sha256'), request.get('fps'), request.get('frame_count')) != (SOURCE_SHA256, FPS, FRAME_COUNT):
        errors.append('Wrong V02 source identity, frame count or frame rate')
    if request.get('purpose') != 'V02_ENVIRONMENT_CANARY' or request.get('production_actors') is not False:
        errors.append('This entrypoint is only for explicit V02 environment canaries')
    if request.get('final_video_pass') is not False:
        errors.append('Canary input cannot claim a final video pass')
    frames = request.get('frames', [])
    if not isinstance(frames, list) or any(type(x) is not int or not 0 <= x < FRAME_COUNT for x in frames) or len(set(frames)) != len(frames):
        errors.append('Request frames must be unique ordinary V02 integers')
    if frame not in frames:
        errors.append(f'Frame {frame} is not in this canary request')
    if request.get('dispatchable') is not True:
        errors.append('Request remains preparation-only (dispatchable is false)')
    render_profile=(request.get('width'),request.get('height'),request.get('samples'),request.get('threads'))
    if render_profile not in ((720,1280,32,4),(1080,1920,32,4)):
        errors.append('Native V02 profiles require720x1280 or1080x1920,32samples and4threads')

    documents = {}
    for key, schema in [('shot_registry', 'CAR_VIDEO_02_SHOTS_R01'), ('asset_manifest', 'CAR_VIDEO_02_ASSET_MANIFEST_R01'), ('layouts', 'CAR_VIDEO_02_CANARY_LAYOUTS_R01')]:
        try:
            value, path = read_json(root, request.get(key))
            inputs[request[key]] = sha256_file(path)
            documents[key] = value
            if value.get('schema') != schema:
                errors.append(f'{key} has the wrong schema')
        except (OSError, ValueError, TypeError) as exc:
            errors.append(f'{key}: {exc}')
    registry = documents.get('shot_registry', {})
    if registry:
        if (registry.get('source_sha256'), registry.get('fps'), registry.get('frame_count')) != (SOURCE_SHA256, FPS, FRAME_COUNT):
            errors.append('Shot registry is not bound to the V02 source')
    shots = [s for s in registry.get('shots', []) if isinstance(s.get('frame_start'), int) and isinstance(s.get('frame_end'), int) and s['frame_start'] <= frame <= s['frame_end']]
    shot = shots[0] if len(shots) == 1 else None
    if shot is None:
        errors.append('Selected frame must belong to exactly one registered V02 shot')
    elif shot.get('cut_evidence', {}).get('reviewed') is not True:
        errors.append('Selected shot has no actual source cut evidence')

    layout = documents.get('layouts', {}).get('profiles', {}).get(str(frame))
    if not isinstance(layout, dict):
        errors.append('Selected frame has no explicit layout')
        layout = {}
    if layout.get('pending_geometry') is not False:
        errors.append('Selected layout still has pending geometry')
    camera = layout.get('camera')
    try:
        if not isinstance(camera, dict):
            raise ValueError('Selected layout has no configured camera')
        _vec(camera.get('location'), 3, 'Camera location')
        _vec(camera.get('target'), 3, 'Camera target')
        if camera['location'] == camera['target'] or not 5 <= camera.get('lens_mm', 0) <= 300:
            raise ValueError('Selected camera has an invalid target or lens')
    except (ValueError, TypeError) as exc:
        errors.append(str(exc))
    instances = layout.get('assets', [])
    if not isinstance(instances, list) or not instances:
        errors.append('Selected layout has no placed licensed asset')
        instances = []
    manifest_assets = documents.get('asset_manifest', {}).get('assets', [])
    assets = {a.get('id'): a for a in manifest_assets}
    if len(assets) != len(manifest_assets):
        errors.append('Asset manifest contains duplicate identifiers')
    required = set(layout.get('required_asset_ids', []))
    if required - {a.get('asset_id') for a in instances}:
        errors.append('A required licensed asset is not placed in this layout')
    verified_assets = {}
    for asset_id in sorted({a.get('asset_id') for a in instances if isinstance(a.get('asset_id'), str)}):
        asset = assets.get(asset_id)
        try:
            if asset is None:
                raise ValueError(f'Asset {asset_id} is not in the explicit V02 manifest')
            if not all(asset.get(k) is True for k in ('usage_in_video', 'redistribution', 'native_import_verified')):
                raise ValueError(f'Asset {asset_id} has incomplete usage/import evidence')
            if asset.get('license') not in ('CC0-1.0', 'CC-BY-4.0') or not asset.get('author') or not asset.get('source_page'):
                raise ValueError(f'Asset {asset_id} lacks supported license attribution')
            path = project_file(root, asset.get('path'))
            if path.suffix.lower() != '.glb':
                raise ValueError(f'Asset {asset_id} must be a self-contained GLB')
            if path.stat().st_size != asset.get('bytes') or sha256_file(path) != asset.get('sha256'):
                raise ValueError(f'Asset {asset_id} bytes/hash mismatch')
            if asset.get('external_resources') != []:
                raise ValueError(f'Asset {asset_id} has unresolved external resources')
            basis = asset.get('canonical_basis', {})
            if basis.get('long_axis') not in ('X', 'Y') or basis.get('length_m', 0) <= 0 or not isinstance(basis.get('yaw_degrees'), (int, float)):
                raise ValueError(f'Asset {asset_id} lacks its inspected uniform canonical basis')
            inputs[asset['path']] = asset['sha256']
            verified_assets[asset_id] = asset
        except (OSError, ValueError, TypeError) as exc:
            errors.append(str(exc))
    for instance in instances:
        try:
            if not instance.get('name') or instance.get('asset_id') not in verified_assets:
                raise ValueError('Every placed asset requires a unique name and verified asset identifier')
            _vec(instance.get('location'), 3, 'Asset location')
            if not isinstance(instance.get('yaw_degrees', 0), (int, float)):
                raise ValueError('Asset yaw must be numeric')
        except (ValueError, TypeError) as exc:
            errors.append(str(exc))
    if len({a.get('name') for a in instances}) != len(instances):
        errors.append('Placed asset names must be unique')
    world_asset = None
    if layout.get('world_hdri'):
        try:
            world_asset = assets.get(layout['world_hdri']['asset_id'])
            if (not world_asset or world_asset.get('type') != 'hdri'
                    or world_asset.get('license') != 'CC0-1.0'
                    or not world_asset.get('usage_in_video') or not world_asset.get('redistribution')
                    or not world_asset.get('source_page') or not world_asset.get('author')):
                raise ValueError('World HDRI lacks explicit licensed source evidence')
            path = project_file(root, world_asset['path'])
            if (path.suffix not in ('.hdr', '.exr') or path.stat().st_size != world_asset['bytes']
                    or sha256_file(path) != world_asset['sha256']):
                raise ValueError('World HDRI file bytes differ from the declared source')
            inputs[world_asset['path']] = world_asset['sha256']
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors.append(str(exc))
    return {'schema': 'CAR_VIDEO_02_CANARY_PREFLIGHT_R01', 'ready_to_render': not errors,
            'frame': frame, 'blockers': errors, 'root': str(root), 'request': request,
            'shot': shot, 'layout': layout, 'assets': verified_assets, 'world_hdri': world_asset, 'input_sha256': inputs,
            'visual_review_complete': False, 'final_video_pass': False}


def _material(bpy, name, config):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    node = material.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = config.get('color', [0.18, 0.18, 0.18, 1])
    node.inputs['Roughness'].default_value = config.get('roughness', 0.5)
    node.inputs['Metallic'].default_value = config.get('metallic', 0)
    if config.get('surface_noise_scale'):
        nodes = material.node_tree.nodes
        geo = nodes.new('ShaderNodeNewGeometry')
        noise = nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = config['surface_noise_scale']
        noise.inputs['Detail'].default_value = 2
        bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .16; bump.inputs['Distance'].default_value = .015
        material.node_tree.links.new(geo.outputs['Position'], noise.inputs['Vector'])
        material.node_tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        material.node_tree.links.new(bump.outputs['Normal'], node.inputs['Normal'])
    return material


def _import_asset(bpy, root, asset, instance):
    from mathutils import Vector, Matrix
    old_objects = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(project_file(root, asset['path'])))
    imported = [o for o in bpy.data.objects if o not in old_objects]
    meshes = [o for o in imported if o.type == 'MESH']
    if not meshes:
        raise ValueError(f"Asset {asset['id']} imported without meshes")
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            raise ValueError(f'Imported asset has an unpacked image: {image.name}')
    points = ([o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
              if asset['canonical_basis'].get('bounds_method') == 'mesh_vertices' else
              [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box])
    low = Vector([min(v[k] for v in points) for k in range(3)])
    high = Vector([max(v[k] for v in points) for k in range(3)])
    basis = asset['canonical_basis']
    scale = basis['length_m'] / (high - low)['XY'.index(basis['long_axis'])]
    normalize = (Matrix.Scale(scale, 4) @ Matrix.Rotation(math.radians(basis['yaw_degrees']), 4, 'Z') @
                 Matrix.Translation(Vector((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))))
    anchor = bpy.data.objects.new(instance['name'], None)
    bpy.context.scene.collection.objects.link(anchor)
    for obj in imported:
        if obj.parent not in imported:
            world = obj.matrix_world.copy()
            obj.parent = anchor
            obj.matrix_world = world
    anchor.matrix_world = Matrix.Translation(Vector(instance['location'])) @ Matrix.Rotation(math.radians(instance.get('yaw_degrees', 0)), 4, 'Z') @ Matrix.Scale(instance.get('uniform_scale', 1), 4) @ normalize
    hidden = set(instance.get('hide_objects', []))
    unknown = hidden - {o.name for o in imported}
    if unknown:
        raise ValueError(f'Unknown asset objects requested for hiding: {sorted(unknown)}')
    overrides = instance.get('material_overrides', {})
    found_materials = {m.name: m for o in meshes for m in o.data.materials if m}
    if set(overrides) - set(found_materials):
        raise ValueError('Material override does not name an actual imported material')
    for name, changes in overrides.items():
        node = found_materials[name].node_tree.nodes.get('Principled BSDF')
        if node is None:
            raise ValueError(f'Cannot apply explicit Principled override to {name}')
        for key, input_name in [('color', 'Base Color'), ('roughness', 'Roughness'), ('metallic', 'Metallic')]:
            if key in changes:
                if node.inputs[input_name].is_linked:
                    raise ValueError(f'Override would obscure a linked texture: {name}/{key}')
                node.inputs[input_name].default_value = changes[key]
    for obj in imported:
        obj.hide_render = obj.name in hidden
        obj['v02_asset_id'] = asset['id']
        obj['v02_asset_sha256'] = asset['sha256']
    return {'asset_id': asset['id'], 'instance': instance['name'], 'mesh_objects': len(meshes),
            'uniform_scale': scale, 'original_bounds': [list(low), list(high)], 'sha256': asset['sha256'],
            'source_match_accepted': asset.get('source_match_accepted') is True}


def build_scene(context):
    """Build only a configured, pinned single-frame environment diagnostic."""
    import bpy
    from mathutils import Vector
    if not context['ready_to_render']:
        raise ValueError('Cannot build an incomplete V02 canary: ' + '; '.join(context['blockers']))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, request, layout = bpy.context.scene, context['request'], context['layout']
    scene.frame_start, scene.frame_end = 0, FRAME_COUNT - 1
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.frame_set(context['frame'])
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x, scene.render.resolution_y = request['width'], request['height']
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = request['threads']
    scene.render.use_persistent_data = True
    cycles = scene.cycles
    cycles.device, cycles.samples = 'CPU', request['samples']
    cycles.use_adaptive_sampling, cycles.adaptive_threshold, cycles.adaptive_min_samples = True, .03, 8
    cycles.use_denoising, cycles.denoiser = True, 'OPENIMAGEDENOISE'
    cycles.denoising_input_passes, cycles.denoising_prefilter = 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces = 12, 4, 4
    cycles.transmission_bounces, cycles.transparent_max_bounces = 12, 16
    cycles.seed, cycles.use_animated_seed = 120126, False
    scene.view_settings.view_transform = layout.get('view_transform', 'AgX')
    scene.view_settings.look = layout.get('look', 'AgX - Medium High Contrast')
    scene.view_settings.exposure = layout.get('exposure', 0)
    scene.view_settings.gamma = 1
    world = bpy.data.worlds.new('V02 world')
    scene.world, world.use_nodes = world, True
    world.node_tree.nodes['Background'].inputs[0].default_value = layout.get('world_color', [.1, .15, .22, 1])
    world.node_tree.nodes['Background'].inputs[1].default_value = layout.get('world_strength', .6)
    if context.get('world_hdri'):
        asset = context['world_hdri']
        texture = world.node_tree.nodes.new('ShaderNodeTexEnvironment')
        texture.image = bpy.data.images.load(str(project_file(context['root'], asset['path'])), check_existing=False)
        if min(texture.image.size) <= 0:
            raise ValueError('Native Blender could not decode the HDRI')
        texture.image.pack()
        coordinate = world.node_tree.nodes.new('ShaderNodeTexCoord')
        mapping = world.node_tree.nodes.new('ShaderNodeMapping')
        mapping.inputs['Rotation'].default_value[2] = math.radians(layout['world_hdri'].get('rotation_degrees', 0))
        world.node_tree.links.new(coordinate.outputs['Generated'], mapping.inputs['Vector'])
        world.node_tree.links.new(mapping.outputs['Vector'], texture.inputs['Vector'])
        world.node_tree.links.new(texture.outputs['Color'], world.node_tree.nodes['Background'].inputs['Color'])
        scene['v02_world_hdri_sha256'] = asset['sha256']
    if layout.get('camera_sky'):
        # The actual licensed HDRI still illuminates and reflects in the scene.
        # This native world shader supplies the observed clear camera sky.
        nodes,links=world.node_tree.nodes,world.node_tree.links
        coord=nodes.new('ShaderNodeTexCoord')
        sep=nodes.new('ShaderNodeSeparateXYZ')
        ramp=nodes.new('ShaderNodeValToRGB')
        cfg=layout['camera_sky']
        ramp.color_ramp.elements[0].position=0.0
        ramp.color_ramp.elements[0].color=cfg['horizon_linear']
        ramp.color_ramp.elements[1].position=.5
        ramp.color_ramp.elements[1].color=cfg['zenith_linear']
        links.new(coord.outputs['Generated'],sep.inputs['Vector'])
        links.new(sep.outputs['Z'],ramp.inputs['Fac'])
        sky=nodes.new('ShaderNodeBackground');sky.inputs['Strength'].default_value=1
        links.new(ramp.outputs['Color'],sky.inputs['Color'])
        rays=nodes.new('ShaderNodeLightPath');mix=nodes.new('ShaderNodeMixShader')
        links.new(rays.outputs['Is Camera Ray'],mix.inputs[0])
        links.new(nodes['Background'].outputs['Background'],mix.inputs[1])
        links.new(sky.outputs['Background'],mix.inputs[2])
        links.new(mix.outputs[0],nodes['World Output'].inputs['Surface'])
    imported = [_import_asset(bpy, context['root'], context['assets'][item['asset_id']], item) for item in layout['assets']]
    if layout.get('native_geometry'):
        if layout.get('native_mesh_construction'):
            from native_mesh_construction_r01 import apply_native_geometry
        else:
            from canary_geometry import apply_native_geometry
        bpy.context.view_layer.update()
        scene['v02_native_geometry_receipts_json'] = json.dumps(apply_native_geometry(layout['native_geometry']), sort_keys=True)
    for item in layout.get('primitives', []):
        kind = item.get('kind')
        if kind == 'plane':
            bpy.ops.mesh.primitive_plane_add(size=1, location=item['location'])
        elif kind == 'cube':
            bpy.ops.mesh.primitive_cube_add(size=1, location=item['location'])
        elif kind == 'cylinder':
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1, location=item['location'])
        else:
            raise ValueError(f'Unsupported explicit primitive: {kind}')
        obj = bpy.context.object
        obj.name, obj.scale = item['name'], item.get('scale', [1, 1, 1])
        obj.rotation_euler = [math.radians(x) for x in item.get('rotation_degrees', [0, 0, 0])]
        obj.data.materials.append(_material(bpy, item['name'] + ' material', item.get('material', {})))
    for item in layout.get('lights', []):
        if item['type'] not in ('SUN', 'AREA', 'POINT'):
            raise ValueError('Only explicit native SUN, AREA and POINT lights are supported')
        light = bpy.data.lights.new(item['name'], item['type'])
        light.energy, light.color = item['energy'], item.get('color', [1, 1, 1])
        if light.type == 'AREA':
            light.size = item.get('size', 5)
        if light.type == 'SUN':
            light.angle = math.radians(item.get('angle_degrees', .5))
        obj = bpy.data.objects.new(item['name'], light)
        scene.collection.objects.link(obj)
        obj.location = item['location']
        obj.rotation_euler = (Vector(item.get('target', [0, 0, 0])) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    cfg = layout['camera']
    camera = bpy.data.cameras.new('V02 registered camera')
    camera.lens, camera.sensor_width = cfg['lens_mm'], cfg.get('sensor_width_mm', 36)
    camera.clip_start, camera.clip_end = .01, 5000
    camera.shift_x, camera.shift_y = cfg.get('shift_x', 0), cfg.get('shift_y', 0)
    obj = bpy.data.objects.new('V02 registered camera', camera)
    scene.collection.objects.link(obj)
    obj.location = cfg['location']
    obj.rotation_euler = (Vector(cfg['target']) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    obj.rotation_euler.rotate_axis('Z', math.radians(cfg.get('roll_degrees', 0)))
    scene.camera = obj
    scene['v02_source_sha256'] = SOURCE_SHA256
    scene['v02_frame'] = context['frame']
    scene['v02_scene_status'] = 'ENVIRONMENT_CANARY_UNREVIEWED'
    scene['v02_input_hashes_json'] = json.dumps(context['input_sha256'], sort_keys=True)
    scene['v02_visual_review_complete'] = False
    scene['v02_final_video_pass'] = False
    if layout.get('native_route_world'):
        from native_route_world_r01 import build_route_world
        build_route_world(scene,context)
    if layout.get('native_railway'):
        import sys
        sys.path.insert(0, str(context['root']))
        from native_railway_r01 import prepare_railway, finish_railway
        prepare_railway(scene, context)
    if layout.get('native_vehicle_scene'):
        from native_vehicle_scene_r01 import prepare_vehicle_scene
        prepare_vehicle_scene(scene,context)
    if layout.get('native_railway'):
        finish_railway(scene, context)
    if layout.get('native_opening_caller'):
        import sys
        sys.path.insert(0, context['root'])
        from native_actors_r01 import build_opening_caller
        build_opening_caller(scene, context)
        scene['v02_scene_status'] = 'INTEGRATED_ENVIRONMENT_AND_ACTOR_CANARY_UNREVIEWED'
    if layout.get('native_driver_phone_cup'):
        import sys
        sys.path.insert(0,context['root'])
        from native_driver_r01 import build_driver
        build_driver(scene,context)
        scene['v02_scene_status']='INTEGRATED_DRIVER_PROP_CANARY_UNREVIEWED'
    if layout.get('native_driver_s05'):
        import sys
        sys.path.insert(0,context['root'])
        from native_driver_s05_r02 import build_driver_s05
        build_driver_s05(scene,context)
        scene['v02_scene_status']='INTEGRATED_DRIVER_S05_R02_CANARY_UNREVIEWED'
    if layout.get('native_passenger_s07'):
        import sys
        sys.path.insert(0,context['root'])
        from native_passenger_s07_r01 import build_passenger
        build_passenger(scene,context)
        scene['v02_scene_status']='INTEGRATED_PASSENGER_S07_CANARY_UNREVIEWED'
    if layout.get('native_passenger_entry'):
        import sys
        sys.path.insert(0,context['root'])
        if layout.get('native_entry_cabin_action'):
            if layout.get('native_entry_cabin_revision')=='R04':
                from native_entry_cabin_r04 import build_passenger_entry_r04 as build_passenger_entry
            else:
                from native_entry_cabin_r03 import build_passenger_entry_r03 as build_passenger_entry
        else:
            from native_passenger_entry_r02 import build_passenger_entry
        build_passenger_entry(scene,context)
        scene['v02_scene_status']='INTEGRATED_PASSENGER_ENTRY_CANARY_UNREVIEWED'
    if layout.get('native_pedal_action'):
        import sys
        sys.path.insert(0,context['root'])
        if layout.get('native_pedal_revision')=='R02':
            from native_pedal_action_r02 import build_pedal_action
        else:
            from native_pedal_action_r01 import build_pedal_action
        build_pedal_action(scene,context)
        scene['v02_scene_status']='INTEGRATED_PEDAL_ACTION_CANARY_UNREVIEWED'
    if layout.get('native_vehicle_action'):
        from native_vehicle_action_r01 import build_vehicle_action
        build_vehicle_action(scene,context)
        scene['v02_scene_status']='NATIVE_VEHICLE_ACTION_CANARY_UNREVIEWED'
    if layout.get('native_exterior_actors'):
        import sys
        sys.path.insert(0,context['root'])
        from native_exterior_actors_r01 import build_exterior_actors
        build_exterior_actors(scene,context)
        scene['v02_scene_status']='NATIVE_EXTERIOR_ACTORS_CANARY_UNREVIEWED'
    if layout.get('native_opening_effects'):
        from native_opening_effects_r01 import build_opening_effects
        build_opening_effects(scene,context)
    if layout.get('native_phone_pov'):
        import sys
        sys.path.insert(0, str(context['root']))
        from native_phone_pov_r01 import build_phone_pov
        build_phone_pov(scene,context)
        scene['v02_scene_status']='INTEGRATED_PHONE_POV_CANARY_UNREVIEWED'
    if layout.get('native_typography'):
        if layout['native_typography'].get('outline_registration')=='R02':
            from native_typography_registration_r02 import build_typography
        else:
            from native_typography_r01 import build_typography
        scene['v02_native_typography_receipt_json']=json.dumps(build_typography(scene,context),sort_keys=True)
    if layout.get('native_cabin_acting'):
        import sys
        sys.path.insert(0,str(context['root']))
        from native_cabin_acting_r01 import build_cabin_acting
        build_cabin_acting(scene, context)
        scene['v02_scene_status']='NATIVE_CABIN_ACTING_CANARY_UNREVIEWED'
    if layout.get('native_phone_pov'):
        from native_phone_pov_r01 import finalize_phone_pov_overlays
        finalize_phone_pov_overlays(scene,context)
    if layout.get('native_vehicle_scene'):
        from native_camera_typography_lock_r01 import lock_camera_typography
        lock_camera_typography(scene,context)
    return scene, imported
