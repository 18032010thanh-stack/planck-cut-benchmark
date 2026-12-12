#!/usr/bin/env python3
"""Render Z/actor ID from one verified packed scene, without builder execution.

Blender CLI: blender --disable-autoexec -b --python shared/tools/render_depth_passes.py
             -- --config depth_job_config.json
The native production planner supplies a strict scene hash and source identity.
No beauty PNG, source .blend or reference-video picture is modified.
"""
import argparse
import hashlib
import json
import resource
import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from depth_scope import canonical_hash, encode_actor_mask, encode_depth_mm, roof_aperture_scope


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def scalar_exr(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        values = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(values)
        return np.flipud(values.reshape(height, width, 4)[:, :, 0]).copy()
    finally:
        bpy.data.images.remove(image)


def camera_metadata(scene, frame):
    camera = scene.camera
    if camera.data.type != 'PERSP':
        raise ValueError('Reviewed roof predicate requires a perspective camera')
    data = camera.data
    return {'schema': 1, 'frame': frame, 'object': camera.name, 'type': data.type,
            'matrix_world': [list(row) for row in camera.matrix_world],
            'view_frame_camera_local': [list(v) for v in data.view_frame(scene=scene)],
            'lens_mm': data.lens, 'sensor_width_mm': data.sensor_width,
            'sensor_height_mm': data.sensor_height, 'sensor_fit': data.sensor_fit,
            'shift_xy': [data.shift_x, data.shift_y], 'clip_m': [data.clip_start, data.clip_end],
            'resolution': [scene.render.resolution_x, scene.render.resolution_y],
            'pixel_aspect': [scene.render.pixel_aspect_x, scene.render.pixel_aspect_y],
            'dof': {'enabled': data.dof.use_dof, 'focus_distance': data.dof.focus_distance,
                    'focus_object': data.dof.focus_object.name if data.dof.focus_object else None,
                    'aperture_fstop': data.dof.aperture_fstop,
                    'aperture_blades': data.dof.aperture_blades,
                    'aperture_ratio': data.dof.aperture_ratio,
                    'aperture_rotation': data.dof.aperture_rotation}}


def roof_snapshot(scene, config):
    frame = int(config.get('reference_frame', 220))
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    names = config.get('object_names')
    if names is None:
        prop = config.get('required_property')
        prefix = config.get('name_prefix')
        if not prop or not prefix:
            raise ValueError('Roof selector requires exact names or a reviewed property plus name prefix')
        names = sorted(obj.name for obj in scene.objects
                       if obj.get(prop) is True and obj.name.startswith(prefix))
    if not names or any(name not in scene.objects for name in names):
        raise ValueError('Required selected-revision roof objects are missing')
    if config.get('expected_object_count') is not None and len(names) != config['expected_object_count']:
        raise ValueError('Selected roof object count differs from reviewed profile')
    points, records = [], []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for name in names:
        obj = scene.objects[name]
        if obj.type != 'MESH':
            raise ValueError('Roof bounds must derive from actual mesh vertices')
        expected_asset = config.get('source_asset')
        if expected_asset and obj.get('source_asset') != expected_asset:
            raise ValueError('Roof source asset does not match the independent variant profile')
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            world = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
            if not world:
                raise ValueError('Roof mesh contains no vertices')
            points.extend(world)
            records.append({'name': name, 'source_asset': obj.get('source_asset'),
                            'vertex_count': len(world), 'hide_render_at_snapshot': obj.hide_render})
        finally:
            evaluated.to_mesh_clear()
    footprint = [min(p.x for p in points), max(p.x for p in points),
                 min(p.y for p in points), max(p.y for p in points)]
    method = config.get('plane_method', 'max_z')
    if method not in {'min_z', 'max_z'}:
        raise ValueError('Unsupported unreviewed roof-plane rule')
    result = {'reference_frame': frame, 'plane_method': method,
              'plane_z': (min if method == 'min_z' else max)(p.z for p in points), 'footprint_xy': footprint,
              'objects': records,
              'policy': 'Architectural aperture plane sampled before renovation; retained when roof pieces move later'}
    expected = config.get('expected_plane_z')
    tolerance = float(config.get('bounds_tolerance_m', .001))
    if expected is not None and abs(result['plane_z'] - expected) > tolerance:
        raise ValueError('Selected roof plane differs from reviewed bounds')
    if 'expected_footprint_xy' in config:
        if any(abs(a - b) > tolerance for a, b in zip(footprint, config['expected_footprint_xy'])):
            raise ValueError('Selected roof footprint differs from reviewed bounds')
    result['snapshot_hash'] = canonical_hash(result)
    return result


def select_actors(scene, config):
    roots = set(config.get('root_names', []))
    source_asset = config.get('source_asset')
    if not roots and not source_asset:
        raise ValueError('Explicit independent-variant actor selector is required')
    if roots and any(name not in scene.objects for name in roots):
        raise ValueError('An expected actor root is absent from the selected scene')
    selected = []
    for obj in scene.objects:
        if obj.type not in {'MESH', 'CURVE'}:
            continue
        actor = bool(source_asset and obj.get('source_asset') == source_asset)
        parent = obj
        while parent and not actor:
            actor = parent.name in roots
            parent = parent.parent
        obj.pass_index = 1 if actor else 0
        if actor:
            selected.append(obj.name)
    if not selected:
        raise ValueError('Actor selector found no actual mesh/curve objects')
    expected = config.get('expected_object_count')
    if expected is not None and len(selected) != expected:
        raise ValueError('Actor object count differs from reviewed profile')
    return sorted(selected)


def clear_volume_outputs(scene):
    changed = []
    for owner in [*bpy.data.materials, scene.world]:
        if not owner or not owner.use_nodes:
            continue
        for output in list(owner.node_tree.nodes):
            if output.type not in {'OUTPUT_MATERIAL', 'OUTPUT_WORLD'}:
                continue
            volume = output.inputs.get('Volume')
            if not volume or not volume.is_linked:
                continue
            former = [link.from_node.name for link in volume.links]
            zero = owner.node_tree.nodes.new('ShaderNodeVolumeAbsorption')
            zero.inputs['Density'].default_value = 0.
            for link in list(volume.links):
                owner.node_tree.links.remove(link)
            owner.node_tree.links.new(zero.outputs[0], volume)
            changed.append({'datablock': owner.name, 'former_volume_nodes': former, 'auxiliary_density': 0.})
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    config = json.loads(args.config.read_text())
    started = time.perf_counter()
    scene_path, out = Path(config['scene_path']).resolve(), Path(config['output']).resolve()
    out.mkdir(parents=True, exist_ok=True)
    expected_scene_sha = config['source_scene_sha256']
    if sha256(scene_path) != expected_scene_sha:
        raise ValueError('Packed-scene SHA differs from the verified native receipt')
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    bpy.ops.wm.open_mainfile(filepath=str(scene_path), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    source = bpy.data.texts.get(config['embedded_source_text'])
    if source is None or hashlib.sha256(source.as_string().encode()).hexdigest() != config['embedded_source_sha256']:
        raise ValueError('Embedded builder differs from selected source revision; refusing baseline fallback')
    if getattr(bpy.app, 'autoexec_fail', False):
        raise ValueError('Packed scene requires disabled script execution')
    width, height = map(int, config['resolution'])
    if [scene.render.resolution_x, scene.render.resolution_y] != [width, height]:
        raise ValueError('Packed native scene resolution differs from depth request')
    if scene.render.resolution_percentage != 100 or scene.render.fps != 24:
        raise ValueError('Scene scale/fps does not match the native picture master')
    if scene.render.engine != 'CYCLES':
        raise ValueError('Expected the validated Cycles native scene')
    roof = roof_snapshot(scene, config['roof'])
    actors = select_actors(scene, config['actors'])
    overrides = clear_volume_outputs(scene)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.use_persistent_data = True
    scene.render.film_transparent = False
    layer = scene.view_layers[0]
    layer.use_pass_z = True
    layer.use_pass_object_index = True
    scene.use_nodes = True
    nodes, links = scene.node_tree.nodes, scene.node_tree.links
    nodes.clear()
    render_layer = nodes.new('CompositorNodeRLayers')
    render_layer.layer = layer.name
    actor = nodes.new('CompositorNodeIDMask')
    actor.index = 1
    actor.use_antialiasing = True
    links.new(render_layer.outputs['IndexOB'], actor.inputs[0])
    composite = nodes.new('CompositorNodeComposite')
    links.new(render_layer.outputs['Image'], composite.inputs[0])
    manifest = {'schema': 1, 'variant': config['variant'], 'resolution': [width, height],
                'fps': 24, 'depth_units': 'millimetres', 'sky_value': 65535,
                'source_scene_sha256': expected_scene_sha,
                'beauty_source_id': config['beauty_source_id'], 'frames': []}
    metrics = {'schema': 1, 'variant': config['variant'], 'engine': 'CYCLES', 'samples': 1,
               'threads': 4, 'builder_executed': False, 'autoexec_enabled': False,
               'source_scene_sha256': expected_scene_sha,
               'embedded_source_sha256': config['embedded_source_sha256'],
               'beauty_source_id': config['beauty_source_id'], 'blender': bpy.app.version_string,
               'actor_selector': config['actors'], 'actor_objects': actors,
               'actor_mask_rule': 'IDMaskAlpha > .01 =>255, otherwise0; binary uint8',
               'roof_snapshot': roof, 'surface_depth_volume_overrides': overrides,
               'load_hash_and_setup_seconds': time.perf_counter() - started, 'frames': []}
    with tempfile.TemporaryDirectory(prefix='depth_exr_', dir=out) as temporary:
        temp = Path(temporary)
        for label, socket in [('depth', render_layer.outputs['Depth']), ('actor', actor.outputs[0])]:
            node = nodes.new('CompositorNodeOutputFile')
            node.base_path = str(temp)
            node.format.file_format = 'OPEN_EXR'
            node.format.color_depth = '32'
            node.format.color_mode = 'RGB'
            node.format.exr_codec = 'ZIP'
            node.file_slots[0].path = label + '_'
            links.new(socket, node.inputs[0])
        for frame in config['frames']:
            frame = int(frame)
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            camera = camera_metadata(scene, frame)
            camera_hash = canonical_hash(camera)
            st = time.perf_counter()
            bpy.ops.render.render(write_still=False)
            render_seconds = time.perf_counter() - st
            post_start = time.perf_counter()
            exrs = {label: temp / (label + '_' + f'{frame:04d}' + '.exr') for label in ('depth', 'actor')}
            z, alpha = scalar_exr(exrs['depth']), scalar_exr(exrs['actor'])
            if z.shape != (height, width) or alpha.shape != z.shape:
                raise ValueError('Unexpected auxiliary array dimensions')
            depth_mm, depth_stats = encode_depth_mm(z)
            if depth_stats['finite_pixels'] == 0:
                raise ValueError('Entire depth frame is world infinity; scene/camera validation failed')
            actor_mask = encode_actor_mask(alpha)
            roof_sky, raw_infinite, geometric = roof_aperture_scope(z, camera['matrix_world'],
                camera['view_frame_camera_local'], roof['plane_z'], roof['footprint_xy'])
            target = out / f'frame_{frame:04d}.npz'
            np.savez_compressed(target, depth_mm=depth_mm, actor_mask=actor_mask,
                roof_sky_scope=roof_sky.astype(np.bool_), frame=np.int32(frame),
                resolution=np.asarray([width, height], dtype=np.int32),
                source_scene_sha256=np.asarray(expected_scene_sha), camera_hash=np.asarray(camera_hash))
            row = {'frame': frame, 'path': target.name, 'sha256': sha256(target),
                   'bytes': target.stat().st_size, 'camera_hash': camera_hash}
            manifest['frames'].append(row)
            metrics['frames'].append({**row, 'render_seconds': render_seconds,
                'exr_decode_quantize_pack_seconds': time.perf_counter() - post_start,
                'camera': camera, **depth_stats, 'actor_pixels': int((actor_mask > 0).sum()),
                'roof_sky_pixels': int(roof_sky.sum()),
                'nonroof_infinite_pixels_excluded': int((raw_infinite & ~geometric).sum())})
            for exr in exrs.values():
                exr.unlink()
            (out / 'DEPTH_CHUNK_MANIFEST.json').write_text(json.dumps(manifest, indent=2))
            (out / 'DEPTH_RENDER_METRICS.json').write_text(json.dumps(metrics, indent=2))
            print('DEPTH_FRAME', json.dumps(metrics['frames'][-1]), flush=True)
    metrics.update({'wall_seconds': time.perf_counter() - started,
                    'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    'source_scene_unchanged': sha256(scene_path) == expected_scene_sha,
                    'beauty_combined_saved': False, 'exr_files_retained': False})
    (out / 'DEPTH_RENDER_METRICS.json').write_text(json.dumps(metrics, indent=2))
    if not metrics['source_scene_unchanged']:
        raise ValueError('Input .blend unexpectedly changed')
    print('DEPTH_COMPLETE', json.dumps({'frames': len(manifest['frames']),
        'wall_seconds': metrics['wall_seconds'], 'source_scene_unchanged': True}), flush=True)


if __name__ == '__main__':
    main()
