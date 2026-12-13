"""Same-beauty Cryptomatte coverage for Video 1's real foreground notes.

The old Object Index mask produced stochastic holes behind the translucent
F394 white field. This branch selects the actual note object IDs in Cycles'
Cryptomatte coverage. It does not render a second scene, alter geometry, or
filter/threshold a silhouette. Native GitHub F394/F400 verification is required.

Blender 4.3.2's dynamic layer identifier is ``<view layer>.CryptoObject``;
the short names shown by generated API documentation are fallback enum items.
Pinned RNA/Blender implementation evidence is recorded in the accompanying QA.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import struct


PROVENANCE = 'OWN_NATIVE_CRYPTOMATTE_OBJECT_COVERAGE_FROM_SAME_GITHUB_BEAUTY_RENDER'
ALPHA_RULE = 'title_alpha * (1 - native_cryptomatte_object_coverage)'
CRYPTO_DEPTH = 16
NODE_PREFIX = 'V01 same-beauty money Cryptomatte'


def producer_identity():
    return {'module': 'car_references.infra.money_occlusion',
            'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'method': 'CYCLES_CRYPTOMATTE_OBJECT_ACCURATE',
            'additional_scene_renders': 0}


def selection_string(names):
    """Exact literal names, compatible with the pinned comma-delimited parser."""
    if not isinstance(names, (list, tuple)) or not names:
        raise ValueError('Cryptomatte requires a nonempty exact note-name list')
    if any(not isinstance(name, str) or not name or name.strip() != name
           or any(char in name for char in ',<>\r\n\x00')
           or len(name.encode('utf8')) > 63 for name in names):
        raise ValueError('Note names must round-trip through Blender Cryptomatte IDs')
    if len(set(names)) != len(names):
        raise ValueError('Duplicate native money object name')
    return ','.join(names)


def _links(tree):
    return {(link.from_node.as_pointer(), link.from_socket.identifier,
             link.to_node.as_pointer(), link.to_socket.identifier)
            for link in tree.links}


def prepare_money_occlusion(scene, output, frame, names, *, shot, view_layer=None):
    """Attach one data-mask output branch; return fields for the driver proof.

    Call inside ``prepare_title_occlusion`` after its existing declaration and
    source/quality guards, only when the title is visible. Merge this return
    value into that proof. The existing finishing PNG validation and raw
    8-bit alpha composition remain applicable. No render operator is called.
    """
    import bpy

    matte_ids = selection_string(names)
    if isinstance(frame, bool) or not isinstance(frame, int) or not 0 <= frame <= 622:
        raise ValueError('Money mask requires the absolute Video 1 frame')
    if not isinstance(shot, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', shot):
        raise ValueError('Unsafe shot identifier for native mask output')
    if scene.render.engine != 'CYCLES' or not scene.use_nodes or not scene.render.use_compositing:
        raise RuntimeError('Same-beauty Cryptomatte requires the active Cycles compositor')
    if scene.frame_current != frame:
        raise RuntimeError('Cryptomatte setup frame differs from its beauty frame')
    if any(node.name.startswith(NODE_PREFIX) for node in scene.node_tree.nodes):
        raise RuntimeError('A money mask branch is already attached to this scene')
    for name in names:
        ob = scene.objects.get(name)
        if ob is None or ob.type != 'MESH' or ob.hide_render or ob.pass_index != 1901:
            raise RuntimeError('Declared native note is unavailable or wrongly indexed: ' + name)
    layer = view_layer or bpy.context.view_layer
    if scene.view_layers.get(layer.name) != layer:
        raise RuntimeError('Cryptomatte view layer does not belong to the beauty scene')

    old_links = _links(scene.node_tree)
    layer.use_pass_cryptomatte_object = True
    layer.use_pass_cryptomatte_accurate = True
    layer.pass_cryptomatte_depth = CRYPTO_DEPTH
    layer.update()
    nodes, links = scene.node_tree.nodes, scene.node_tree.links
    source = nodes.new('CompositorNodeRLayers')
    source.name = NODE_PREFIX + ' render layer'
    source.scene = scene
    source.layer = layer.name
    mask = nodes.new('CompositorNodeCryptomatteV2')
    mask.name = NODE_PREFIX + ' selected notes'
    mask.source = 'RENDER'
    mask.scene = scene
    # Enabling the object pass before assigning the scene populates the pinned
    # dynamic enum. Never fall back silently to material/asset/another layer.
    layer_id = layer.name + '.CryptoObject'
    mask.layer_name = layer_id
    if mask.layer_name != layer_id:
        raise RuntimeError('Cryptomatte selected the wrong native render layer')
    mask.matte_id = matte_ids
    entries = list(mask.entries)
    if [entry.name for entry in entries] != list(names):
        raise RuntimeError('Cryptomatte selection did not preserve exact note IDs')
    encoded = [float(entry.encoded_hash) for entry in entries]
    if not all(math.isfinite(value) for value in encoded):
        raise RuntimeError('Nonfinite native Cryptomatte ID')
    hash_bits = [struct.pack('>f', value).hex() for value in encoded]
    if len(set(hash_bits)) != len(hash_bits):
        raise RuntimeError('Native note Cryptomatte IDs collide')
    links.new(source.outputs['Image'], mask.inputs['Image'])

    sink = nodes.new('CompositorNodeOutputFile')
    sink.name = NODE_PREFIX + ' raw coverage PNG'
    output = Path(output).resolve()
    directory = output / 'receipts' / 'title_occlusion'
    directory.mkdir(parents=True, exist_ok=True)
    sink.base_path = str(directory)
    sink.format.file_format = 'PNG'
    sink.format.color_mode = 'RGB'
    sink.format.color_depth = '8'
    sink.format.color_management = 'OVERRIDE'
    sink.format.display_settings.display_device = 'sRGB'
    sink.format.view_settings.view_transform = 'Raw'
    sink.format.view_settings.look = 'None'
    sink.format.view_settings.exposure = 0
    sink.format.view_settings.gamma = 1
    sink.save_as_render = True
    slot = sink.file_slots[0]
    slot.use_node_format = True
    slot.save_as_render = True
    slot.path = 'frame_%06d_%s_' % (frame, shot)
    links.new(mask.outputs['Matte'], sink.inputs[0])
    expected = directory / (slot.path + '%04d.png' % frame)
    if expected.exists():
        expected.unlink()
    if not old_links.issubset(_links(scene.node_tree)):
        raise RuntimeError('Money mask setup changed an existing beauty compositor link')

    return {'file': str(expected.relative_to(output)), 'view_layer': layer.name,
            'provenance': PROVENANCE, 'producer': producer_identity(),
            'mask_kind': 'CRYPTOMATTE_OBJECT_COVERAGE',
            'crypto_layer': layer_id, 'crypto_depth': CRYPTO_DEPTH,
            'crypto_accurate': True, 'crypto_source': 'RENDER',
            'crypto_matte_id': matte_ids,
            'crypto_selected_ids': dict(zip(names, hash_bits)),
            'object_names_sha256': hashlib.sha256(json.dumps(list(names),
                separators=(',', ':'), ensure_ascii=False).encode()).hexdigest(),
            'antialiasing': True, 'transparency_coverage': True,
            'color_management': 'RAW_DATA_OVERRIDE_NO_AGX',
            'coverage_quantization_bits': 8,
            'additional_scene_renders': 0,
            'post_mask_filtering': 'NONE', 'beauty_compositor_links_preserved': True,
            'nodes': [source.name, mask.name, sink.name],
            'status': 'AWAITING_SAME_BEAUTY_CRYPTOMATTE_NOT_VISUAL_PASS'}
