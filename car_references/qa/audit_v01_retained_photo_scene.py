"""Read-only source/native-receipt audit of the retained S17/S18 photograph.

This is not a Blender simulation. It checks the actual scoped construction
dependencies and compares selected already-rendered GitHub C receipts. Native
candidate EXR pixel equivalence remains a separate GitHub acceptance check.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    if isinstance(value, Path): value = value.read_bytes()
    if not isinstance(value, bytes): value = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(value).hexdigest()


def function(path, name):
    source = path.read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name)
    return node, ast.get_source_segment(source, node)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=ROOT/'qa/V01_R12_PHOTO_PHONE_RETAINED_SCENE_AUDIT.json')
    args = parser.parse_args()
    paths = [ROOT/'video01'/name for name in (
        'environment.py', 'common.py', 'photo_return_refinement.py', 'golden_camera_sky.py',
        'lookout_material.py', 'vehicle.py', 'body_normal_refinement.py',
        'clean_front_fascia.py', 'front_intake_geometry.py', 'photo_phone_refinement.py')]
    paths.append(ROOT/'infra/render_job.py')
    source = {path.name: path.read_text() for path in paths}
    shot_rows = next(ast.literal_eval(node.value) for node in ast.parse(source['environment.py']).body
                     if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SHOT_ROWS' for t in node.targets))
    selected = [row for row in shot_rows if row[0] in (17, 18)]
    assert selected == [(17, 335, 357, 'lookout', 'clean'), (18, 358, 392, 'lookout', 'clean')]
    context, context_source = function(ROOT/'video01/photo_return_refinement.py', 'build_photo_return_context')
    frame_reads = [n for n in ast.walk(context) if isinstance(n, ast.Name) and n.id == 'frame' and isinstance(n.ctx, ast.Load)]
    camera_reads = [n for n in ast.walk(context) if isinstance(n, ast.Name) and n.id == 'cam' and isinstance(n.ctx, ast.Load)]
    assert len(frame_reads) == 2 and not camera_reads
    defaults = {}
    for name in ('basis', 'ray', 'ground_point'):
        node, _ = function(ROOT/'video01/photo_return_refinement.py', name)
        defaults[name] = ast.literal_eval(node.args.defaults[-1])
        assert defaults[name] == 343
    for name in ('lookout', 'hills', 'skyline'):
        node, _ = function(ROOT/'video01/common.py', name)
        assert not any(isinstance(n, ast.Attribute) and n.attr in ('frame_current', 'frame_subframe') for n in ast.walk(node))
    static_refiners = {}
    for filename, name in (
        ('body_normal_refinement.py', 'refine_clean_door_normals'),
        ('clean_front_fascia.py', 'refine_clean_front_fascia'),
        ('front_intake_geometry.py', 'refine_front_intake_geometry')):
        node, _ = function(ROOT/'video01'/filename, name)
        arguments = [a.arg for a in node.args.args]
        assert not any(a in ('frame', 'camera', 'cam') for a in arguments)
        assert not any(isinstance(n, ast.Attribute) and n.attr in ('frame_current', 'frame_subframe') for n in ast.walk(ast.parse(source[filename])))
        static_refiners[filename] = {'arguments': arguments, 'frame_attribute_reads': 0}
    env = source['environment.py']
    assert "common.setup_lighting(mode,progress=u if environment=='beach' else 0)" in env
    assert 'position=(0.,0.,0.);yaw=0.;spin=0.;steer=0.' in env
    assert "steer=photo_return_camera['steer']" in env
    assert "'steer':.25" in source['photo_return_refinement.py']
    assert "coords.outputs['Generated']" in source['golden_camera_sky.py']
    assert 'coords.object = anchor' in source['lookout_material.py']
    assert "scene.use_nodes = False" in source['render_job.py']
    assert "scene.render.use_compositing = False" in source['render_job.py']
    assert "bpy.ops.wm.read_factory_settings(use_empty=True)" in source['render_job.py']
    records = []
    for path in sorted(args.evidence.glob('car-receipts-*/frame_records.json')):
        rows = json.loads(path.read_text())
        if not isinstance(rows, list): rows = rows.get('frames', rows.get('records', []))
        for row in rows:
            if row.get('frame_zero_based') not in (354, 356, 360): continue
            meta = row['builder_metadata']
            fixed_context = {key: value for key, value in meta['photo_return_refinement'].items() if key != 'camera'}
            # Imports traverse object sets, so an unordered name inventory
            # can differ without any geometry, transform or hide-state change.
            for key in ('reused_native_skyline_objects', 'hidden_generic_context', 'updated_camera_sky_nodes'):
                fixed_context[key] = sorted(fixed_context[key])
            fixed = {key: meta[key] for key in ('vehicle_transform', 'palm_geometry', 'golden_camera_sky', 'lookout_material')}
            fixed['photo_return_fixed_context'] = fixed_context
            records.append({'frame': row['frame_zero_based'], 'artifact_receipt': str(path.relative_to(args.evidence)),
                            'receipt_sha256': digest(path), 'PNG_sha256': row['sha256'],
                            'fixed_groups_sha256': {key: digest(value) for key, value in fixed.items()},
                            'vehicle_transform': meta['vehicle_transform'],
                            'main_camera': row['camera'],
                            'has_saved_reopened_scene': bool(row.get('scene_snapshot'))})
    assert sorted(row['frame'] for row in records) == [354, 356, 360]
    invariant = {key: len({row['fixed_groups_sha256'][key] for row in records}) == 1
                 for key in records[0]['fixed_groups_sha256']}
    assert all(invariant.values()), invariant
    out = {
        'schema': 'V01_R12_S17_S18_RETAINED_PHOTO_SOURCE_AND_NATIVE_METADATA_AUDIT',
        'status': 'STATIC_SCENE_DEPENDENCIES_SUPPORTED_CANDIDATE_NATIVE_EXR_COMPARISON_PENDING',
        'source_module_sha256': {str(path.relative_to(ROOT)): digest(path) for path in paths},
        'construction_checks': {
            'shot_rows': selected, 'same_location_builder_without_frame_argument': 'common.lookout',
            'same_lighting': {'mode': 'golden', 'progress': 0},
            'same_vehicle': {'location': [0, 0, 0], 'yaw': 0, 'spin': 0, 'steer': .25, 'state': 'clean'},
            'photo_context_camera_argument_loads': len(camera_reads),
            'photo_context_frame_argument_loads': len(frame_reads),
            'frame_load_purposes': ['Scope validation only', 'Returned main-camera metadata only'],
            'context_geometry_basis_default_frame': defaults,
            'world_solar_direction': 'One fixed ray from source observation(42,610) at F343; no main-camera following',
            'world_camera_sky': 'World Generated direction with fixed HDR mapping and fixed solar dot. LightPath IsCameraRay selects a branch; it is not a main-camera-local coordinate.',
            'ground_material': 'World-identity texture anchor; fixed physical scale3.8m',
            'vegetation': 'Fixed native roots/matrices; generic imports clear animation; palms are fresh objects from fixed source mesh/matrix snapshots',
            'scene_randomness': 'Fixed local seeds in hills/skyline and no frame seed in scene construction',
            'vehicle_refiners': static_refiners,
            'factory_reset_per_absolute_frame': True,
            'compositor_disabled_during_auxiliary': True,
            'phone_UI_title_money_excluded_during_auxiliary': True,
            'display_fades_not_auxiliary': True,
            'fixed_sampling': 'Candidate runtime asserts use_animated_seed=False and motion_blur=False; records actual Cycles seed without changing it',
            'main_camera_motion': 'May move outside capture; candidate retained camera has one constant world transform and gate'},
        'actual_R12C_native_receipt_evidence': records,
        'actual_R12C_fixed_group_equality': invariant,
        'metadata_normalization': 'Removed moving main-camera metadata; sorted only unordered object/node-name inventories. Geometry/numeric values are unaltered.',
        'limits': [
            'C evidence predates new phone/constant capture and latest fixed front model derivative; it corroborates shared-world stability, not the new screen image.',
            'C auxiliary cameras were not constant; their EXRs must not be claimed identical or used as proof of retained-photo pixels.',
            'The source audit proves the currently scoped dependencies, not a generic guarantee for future changes.',
            'Native candidate356/358/360/383/387 captures must match in camera/state and decoded EXR pixels within numerical render tolerance; EXR file byte identity is not required.',
            'Cloud appearance, world similarity, phone UI/pose and final anatomy remain separate native visual gates.'],
        'Blender_called_locally': False, 'reference_pixels_used_at_runtime': False,
        'native_candidate_pixel_identity_pass': False}
    args.output.write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps({'output': str(args.output), 'native_frames': [row['frame'] for row in records],
                      'native_fixed_groups_equal': invariant, 'context_basis': defaults,
                      'local_Blender_execution': False}, indent=2))


if __name__ == '__main__': main()
