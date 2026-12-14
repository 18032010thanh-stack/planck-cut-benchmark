"""Strict source, linear-image and live-compositor gates for native currency FX.

This does not render or accept appearance. Both the Blender driver and the
outer artifact verifier use the same explicit independent-FX contract.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from ..video01 import currency_optical_layer as fx
from . import money_occlusion


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def validate_capture(record, *, frame, shot, plan_id, git_sha, run_id,
                     run_attempt, width, height, samples):
    """Reject a substituted camera/pass/producer, or display-baked FX image."""
    if not isinstance(record, dict) or not 383 <= frame <= 402:
        raise ValueError('Independent FX is restricted to its declared absolute frames')
    capture, composite = record.get('capture', {}), record.get('composite', {})
    for value in (capture, composite):
        if value.get('schema') != fx.SCHEMA or value.get('frame_zero_based') != frame:
            raise ValueError('FX capture/compositor schema or frame mismatch')
    if frame >= 401:
        if (capture.get('enabled') is not False or composite.get('enabled') is not False
                or capture.get('additional_scene_renders') != 0
                or composite.get('main_beauty_ready') is not True):
            raise ValueError('Clear currency tail must have no extra render or composite')
        return False
    if (capture.get('enabled') is not True or composite.get('enabled') is not True
            or composite.get('main_beauty_ready') is not True
            or capture.get('producer') != fx.producer_identity()
            or composite.get('producer') != fx.producer_identity()):
        raise ValueError('Active FX capture/compositor has an unreviewed producer')
    source = {'shot': shot, 'source_plan_id': plan_id, 'source_commit': git_sha,
              'run_id': str(run_id), 'run_attempt': str(run_attempt)}
    if any(capture.get(k) != v for k, v in source.items()):
        raise ValueError('FX capture source, shot or run differs from the main frame')
    if (capture.get('additional_scene_renders') != 1
            or capture.get('capture_state_restored_exact') is not True
            or capture.get('state_before') != capture.get('state_after')
            or not capture.get('state_before', {}).get('sha256')
            or capture.get('glare_in_capture') is not False
            or capture.get('AgX_baked_into_capture') is not False
            or capture.get('white_field_in_capture') is not False):
        raise ValueError('FX capture did not retain its one-render linear isolation contract')
    for key in ('render_seconds', 'total_seconds'):
        if not isinstance(capture.get(key), (int, float)) or not math.isfinite(capture[key]) or capture[key] < 0:
            raise ValueError('Invalid FX render timing')
    rgba, mask = capture.get('RGBA', {}), capture.get('note_mask', {})
    if (rgba.get('format') != 'OPEN_EXR' or rgba.get('channel_type') != 'FLOAT32'
            or rgba.get('colorspace') != 'Linear Rec.709' or rgba.get('alpha_mode') != 'PREMUL'
            or rgba.get('is_float') is not True or rgba.get('color_pipeline') != fx.LINEAR_PIPELINE
            or mask.get('format') != 'PNG' or mask.get('channel_type') != 'UINT8_RAW_COVERAGE'
            or mask.get('colorspace') != 'Non-Color' or mask.get('alpha_mode') != 'NONE'):
        raise ValueError('FX RGBA or note coverage has the wrong linear/data interpretation')
    expected_names = ['V01_OWN_BLENDER_CURRENCY_FX_LINEAR_F%06d' % frame,
                      'V01_OWN_BLENDER_CURRENCY_NOTE_MASK_F%06d' % frame]
    for image, expected in zip((rgba, mask), expected_names):
        if (image.get('name') != expected or image.get('width') != width or image.get('height') != height
                or image.get('source_frame_zero_based') != frame
                or image.get('view_transform_baked') is not False
                or image.get('packed_payload_sha256') != image.get('sha256')
                or not image.get('decoded_float32_sha256') or not image.get('sha256')):
            raise ValueError('FX native image identity, packed bytes or decoded pixels are incomplete')
    if (capture.get('expected_native_generated_images') != expected_names
            or composite.get('expected_native_generated_images') != expected_names
            or composite.get('RGBA_sha256') != rgba['sha256']
            or composite.get('note_mask_sha256') != mask['sha256']
            or composite.get('capture_provenance_sha256') != canonical_hash(capture)
            or composite.get('premultiply_conversion') is not False
            or composite.get('display_images_composited') is not False
            or composite.get('alpha_equation_scene_linear') != 'C = C_FX_premultiplied + (1 - alpha_FX) * C_main'
            or set(composite.get('hidden_from_main_beauty_only', [])) != set(capture.get('FX_object_names', []))
            or not capture.get('FX_object_names')):
        raise ValueError('FX compositor is not bound to the exact linear capture and geometry')
    camera = capture.get('source_camera', {})
    optics = fx.source_optics(frame)
    expected_matrix = [v for row in optics['matrix_world'] for v in row]
    actual_matrix = camera.get('matrix_world', [])
    if (camera.get('name') != fx.CAMERA_NAME or camera.get('lens') != optics['lens']
            or camera.get('sensor_fit') != 'VERTICAL' or camera.get('sensor_height') != 36.
            or camera.get('shift_x') != 0. or camera.get('shift_y') != optics['shift_y']
            or len(actual_matrix) != 16
            or max(abs(a-b) for a, b in zip(actual_matrix, expected_matrix)) > 1e-5
            or composite.get('FX_camera') != camera
            or composite.get('main_camera') != capture.get('main_camera_preserved')):
        raise ValueError('FX optical camera or preserved main camera changed')
    proof = capture.get('title_occlusion_setup') or {}
    for key, value in {**source, 'frame_zero_based': frame, 'width': width,
                       'height': height, 'samples': samples}.items():
        if proof.get(key) != value:
            raise ValueError('FX note mask source/frame/quality mismatch: ' + key)
    if (proof.get('producer') != fx.producer_identity()
            or proof.get('cryptomatte_algorithm_producer') != money_occlusion.producer_identity()
            or proof.get('provenance') != fx.MASK_PROVENANCE
            or proof.get('mask_kind') != 'CRYPTOMATTE_OBJECT_COVERAGE'
            or proof.get('object_index') != 1901 or proof.get('additional_scene_renders') != 1
            or proof.get('mask_additional_renders_beyond_FX') != 0
            or proof.get('same_native_FX_render_as_RGBA') is not True
            or proof.get('SOLD_excluded_from_selected_ids') is not True
            or proof.get('main_composite_binding_required') is not True
            or proof.get('crypto_accurate') is not True or proof.get('crypto_depth') != 16
            or proof.get('color_management') != 'RAW_DATA_OVERRIDE_NO_AGX'
            or proof.get('coverage_quantization_bits') != 8
            or proof.get('post_mask_filtering') != 'NONE'
            or proof.get('antialiasing') is not True
            or proof.get('transparency_coverage') is not True
            or not proof.get('object_names')
            or set(proof.get('crypto_selected_ids', {})) != set(proof['object_names'])
            or proof.get('file') != mask['file']
            or proof.get('FX_RGBA_sha256') != rgba['sha256']
            or proof.get('mask_sha256_at_capture') != mask['sha256']
            or proof.get('source_camera') != camera):
        raise ValueError('FX note mask lost exact native Cryptomatte/capture binding')
    return True


def verify_native_binding(scene, frame, record):
    """Read actual native images, hidden meshes and compositor links after reopen."""
    import bpy
    declaration = json.loads(scene.get(fx.DECLARATION, '{}'))
    capture, composite = record['capture'], record['composite']
    if (declaration.get('schema') != fx.SCHEMA or declaration.get('frame_zero_based') != frame
            or declaration.get('main_beauty_ready') is not True):
        raise RuntimeError('Native main scene has not completed its currency installation')
    if not capture['enabled']:
        if declaration.get('enabled') or declaration.get('notes') or declaration.get('SOLD'):
            raise RuntimeError('Currency persists after its clear source tail')
        return {'frame_zero_based': frame, 'enabled': False, 'native_binding_verified': True}
    if (json.loads(scene.get(fx.CAPTURE_PROPERTY, '{}')) != capture
            or json.loads(scene.get(fx.COMPOSITE_PROPERTY, '{}')) != composite
            or declaration.get('captured_RGBA_sha256') != capture['RGBA']['sha256']
            or declaration.get('main_composite_binding_sha256') != canonical_hash(composite)
            or fx._camera_state(scene.camera) != composite['main_camera']):
        raise RuntimeError('Packed native FX scene properties/camera changed after installation')
    if set(declaration.get('notes', [])) != set(capture['title_occlusion_setup']['object_names']):
        raise RuntimeError('FX native selected notes differ from source declaration')
    for name in capture['FX_object_names']:
        ob = scene.objects.get(name)
        if ob is None or ob.type != 'MESH' or not ob.hide_render:
            raise RuntimeError('Captured native FX geometry would be missing or drawn twice: ' + name)
    tree = scene.node_tree
    image_node = tree.nodes.get(fx.NODE_PREFIX + ' packed linear RGBA')
    mask_node = tree.nodes.get(fx.NODE_PREFIX + ' packed note mask for title finishing')
    over = tree.nodes.get(fx.NODE_PREFIX + ' premultiplied over main Combined')
    fade = tree.nodes.get('Reference fade')
    if (image_node is None or mask_node is None or over is None or fade is None
            or over.type != 'ALPHAOVER' or over.mute or over.inputs[0].default_value != 1.
            or over.premul != 0. or over.use_premultiply):
        raise RuntimeError('Native currency compositor no longer uses the reviewed premultiplied AlphaOver')
    for node, identity in ((image_node, capture['RGBA']), (mask_node, capture['note_mask'])):
        image = node.image
        if (image is None or image.name != identity['name'] or not image.packed_file
                or hashlib.sha256(image.packed_file.data).hexdigest() != identity['sha256']
                or image.colorspace_settings.name != identity['colorspace']
                or image.alpha_mode != identity['alpha_mode']):
            raise RuntimeError('Live compositor image no longer matches its captured native bytes')
    def sole_link(socket, node, output_name):
        return (len(socket.links) == 1 and socket.links[0].from_node == node
                and socket.links[0].from_socket.name == output_name)
    if (not sole_link(over.inputs[2], image_node, 'Image')
            or not sole_link(fade.inputs['Image'], over, 'Image')
            or len(over.inputs[1].links) != 1
            or over.inputs[1].links[0].from_node.type != 'R_LAYERS'
            or over.inputs[1].links[0].from_socket.name != 'Image'
            or mask_node.outputs['Image'].is_linked):
        raise RuntimeError('Live FX beauty or data-only mask link order changed')
    return {'frame_zero_based': frame, 'enabled': True, 'native_binding_verified': True,
            'RGBA_sha256': capture['RGBA']['sha256'], 'note_mask_sha256': capture['note_mask']['sha256'],
            'composite_sha256': canonical_hash(composite), 'main_camera': fx._camera_state(scene.camera)}


def verify_artifacts(record, output, *, png_inspector, exr_inspector, **context):
    """Bind retained FX files and decoded native image proof to the main frame."""
    from . import generated_image_resources
    active = validate_capture(record, **context)
    binding = record.get('native_binding') or {}
    if (binding.get('native_binding_verified') is not True
            or binding.get('frame_zero_based') != context['frame']
            or binding.get('enabled') is not active):
        raise ValueError('Missing actual pre-beauty native FX binding readback')
    if not active:
        return {'enabled': False, 'additional_scene_renders': 0}
    capture, composite = record['capture'], record['composite']
    if (binding.get('RGBA_sha256') != capture['RGBA']['sha256']
            or binding.get('note_mask_sha256') != capture['note_mask']['sha256']
            or binding.get('composite_sha256') != canonical_hash(composite)
            or binding.get('main_camera') != composite['main_camera']):
        raise ValueError('Actual native FX binding changed its capture/compositor identity')
    resources = record.get('native_image_resources') or {}
    if (resources.get('schema') != generated_image_resources.SCHEMA
            or resources.get('producer_sha256') != hashlib.sha256(Path(generated_image_resources.__file__).read_bytes()).hexdigest()
            or resources.get('hash_format') != generated_image_resources.HASH_FORMAT
            or resources.get('expected_names') != sorted(capture['expected_native_generated_images'])):
        raise ValueError('FX native decoded-image proof has an unreviewed producer or image set')
    native = {value['name']: value for value in resources.get('images', [])}
    output = Path(output).resolve()
    files = []
    for role, subdirectory in (('RGBA', 'currency_fx'), ('note_mask', 'title_occlusion')):
        identity = capture[role]
        path = (output / identity['file']).resolve()
        if not path.is_relative_to(output / 'receipts' / subdirectory):
            raise ValueError('FX native artifact leaves its evidence directory')
        info = (exr_inspector(path, expected_channels=('R', 'G', 'B', 'A'))
                if role == 'RGBA' else png_inspector(path))
        if (info['width'] != context['width'] or info['height'] != context['height']
                or info['sha256'] != identity['sha256']
                or (role == 'note_mask' and info['channels'] != 3)):
            raise ValueError('FX retained native image has changed bytes or dimensions')
        image = native.get(identity['name'], {})
        if (image.get('dimensions') != [context['width'], context['height']]
                or image.get('decoded_float32_sha256') != identity['decoded_float32_sha256']
                or image.get('colorspace') != identity['colorspace']
                or image.get('alpha_mode') != identity['alpha_mode']
                or image.get('is_float') != identity['is_float']
                or identity['sha256'] not in {r['sha256'] for r in image.get('packed_payloads', [])}
                or not image.get('explicitly_expected') or image.get('users', 0) < 1):
            raise ValueError('Live packed FX resource no longer matches captured decoded float32 pixels')
        files.append({'role': role, 'file': identity['file'], **info,
                      'decoded_float32_sha256': image['decoded_float32_sha256']})
    return {'enabled': True, 'files': files, 'additional_scene_renders': 1,
            'render_seconds': capture['render_seconds'], 'main_composite_sha256': canonical_hash(composite)}
