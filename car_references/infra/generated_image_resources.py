"""Read-only persistence proof for used native generated/pathless still images.

The normal external-file inventory cannot see the Yaris DRL mask because it
has no filepath. Capture this manifest after packing, then capture it again
after reopening the actual .blend and compare the two before rendering.
Nothing here packs, reloads, converts, quantizes, modifies or renders an image.
"""
from __future__ import annotations

from array import array
import hashlib
import math
from pathlib import Path
import sys


SCHEMA = 'NATIVE_GENERATED_IMAGE_RESOURCES_R01'
HASH_FORMAT = 'BLENDER_PIXELS_FOREACH_GET_IEEE754_FLOAT32_LITTLE_ENDIAN'
EXCLUDED_TYPES = frozenset({'RENDER_RESULT', 'COMPOSITING'})
SUPPORTED_SOURCES = frozenset({'GENERATED', 'FILE'})
CONTENT_FIELDS = (
    'dimensions', 'channels', 'decoded_channels', 'decoded_value_count',
    'is_float', 'colorspace', 'alpha_mode', 'use_view_as_render',
    'decoded_float32_sha256',
)


class GeneratedImageIntegrityError(RuntimeError):
    """A declared image or its decoded contents failed the persistence gate."""


def _names(values):
    if not isinstance(values, (tuple, list)):
        raise ValueError('Expected generated image names must be a list or tuple')
    if any(not isinstance(name, str) or not name or '\x00' in name for name in values):
        raise ValueError('Expected generated image names must be exact nonempty names')
    if len(values) != len(set(values)):
        raise ValueError('Duplicate expected generated image name')
    return tuple(sorted(values))


def _packed_payloads(image):
    """Record actual bytes; do not mistake container bytes for decoded pixels."""
    collection = list(image.packed_files)
    packed = [image.packed_file] if image.packed_file else []
    packed.extend(item.packed_file for item in collection if item.packed_file)
    unique = {}
    for item in packed:
        value = bytes(item.data)
        if not value:
            raise GeneratedImageIntegrityError('Empty packed image payload: ' + image.name)
        digest = hashlib.sha256(value).hexdigest()
        unique[digest] = {'sha256': digest, 'bytes': len(value)}
    return len(collection), [unique[key] for key in sorted(unique)]


def _capture_image(image, *, expected):
    if image.source not in SUPPORTED_SOURCES or image.is_multiview:
        raise GeneratedImageIntegrityError(
            'Generated image proof supports single-view still buffers only: ' + image.name)
    dimensions = [int(value) for value in image.size]
    if len(dimensions) != 2 or min(dimensions) <= 0:
        raise GeneratedImageIntegrityError('Native image has no loaded dimensions: ' + image.name)
    count = len(image.pixels)
    pixel_count = dimensions[0] * dimensions[1]
    if count <= 0 or count % pixel_count or not 1 <= count // pixel_count <= 4:
        raise GeneratedImageIntegrityError('Unexpected decoded image buffer length: ' + image.name)
    channels = int(image.channels)
    if not 1 <= channels <= 4:
        raise GeneratedImageIntegrityError('Invalid native image channel count: ' + image.name)
    values = array('f', [0.0]) * count
    if values.itemsize != 4:
        raise GeneratedImageIntegrityError('Native image hashing requires IEEE float32 array items')
    image.pixels.foreach_get(values)
    if len(values) != count or any(not math.isfinite(value) for value in values):
        raise GeneratedImageIntegrityError('Non-finite/incomplete native image pixels: ' + image.name)
    decoded_channels = count // pixel_count
    channel_statistics = []
    for channel in range(decoded_channels):
        samples = values[channel::decoded_channels]
        channel_statistics.append({
            'minimum': min(samples), 'maximum': max(samples),
            'nonzero_values': sum(value != 0.0 for value in samples),
            'fractional_unit_values': sum(0.0 < value < 1.0 for value in samples),
        })
    # foreach_get reads Blender's actual float32 pixel values, including the
    # fractional edges of byte-backed masks. Never round these to 8-bit here.
    if sys.byteorder != 'little':
        values.byteswap()
    decoded_hash = hashlib.sha256(values.tobytes()).hexdigest()
    packed_count, payloads = _packed_payloads(image)
    if expected and not payloads:
        raise GeneratedImageIntegrityError('Expected native mask is not packed: ' + image.name)
    return {
        'name': image.name, 'source': image.source, 'type': image.type,
        'filepath': image.filepath, 'users': int(image.users),
        'use_fake_user': bool(image.use_fake_user), 'dimensions': dimensions,
        'channels': channels, 'decoded_channels': decoded_channels,
        'decoded_value_count': count, 'is_float': bool(image.is_float),
        'colorspace': image.colorspace_settings.name, 'alpha_mode': image.alpha_mode,
        'use_view_as_render': bool(image.use_view_as_render),
        'packed_present': bool(payloads), 'packed_files_count': packed_count,
        'packed_payloads': payloads, 'decoded_float32_sha256': decoded_hash,
        'decoded_channel_statistics': channel_statistics,
        'explicitly_expected': bool(expected),
    }


def inspect_generated_image_resources(expected_names=(), *, images=None):
    """Return a JSON-safe manifest; missing/unreferenced expected masks fail.

    ``images=None`` uses bpy.data.images. Dependency injection of an iterable
    is only for pure Python guard tests; Blender is imported lazily.
    An explicit name remains tracked if serialization changes GENERATED to
    FILE. Ordinary file-backed images stay with the existing driver inventory.
    A fake user by itself does not count as a production use.
    """
    expected = _names(expected_names)
    if images is None:
        import bpy
        images = bpy.data.images
    records = []
    for image in images:
        selected = (image.source == 'GENERATED' or not image.filepath
                    or image.name in expected)
        used = int(image.users) > int(bool(image.use_fake_user))
        if not selected or not used or image.type in EXCLUDED_TYPES or image.source == 'VIEWER':
            continue
        records.append(_capture_image(image, expected=image.name in expected))
    records.sort(key=lambda item: item['name'])
    names = [item['name'] for item in records]
    if len(names) != len(set(names)):
        raise GeneratedImageIntegrityError('Duplicate native generated image identity')
    missing = sorted(set(expected) - set(names))
    if missing:
        raise GeneratedImageIntegrityError('Expected used native image is absent: ' + ', '.join(missing))
    return {
        'schema': SCHEMA,
        'producer_module': 'car_references.infra.generated_image_resources',
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'hash_format': HASH_FORMAT, 'expected_names': list(expected),
        'images': records,
        'selection': 'Used generated/pathless single-view stills; explicit expected names stay tracked after serialization; render results/viewers excluded',
        'pixel_policy': 'Exact actual float32 readback; no 8-bit cast, threshold, color conversion or quantization tolerance',
    }


def compare_generated_image_resources(before, after):
    """Fail closed on content loss/change; return a compact comparison proof.

    Decoded pixel equality is authoritative. A changed PNG container with
    identical decoded pixels is reported separately, never disguised as the
    same packed bytes. Byte/PNG or float serialization differences are not
    silently tolerated: an actual pixel mismatch fails for diagnosis.
    """
    for label, value in (('before', before), ('after', after)):
        if not isinstance(value, dict) or value.get('schema') != SCHEMA or value.get('hash_format') != HASH_FORMAT:
            raise GeneratedImageIntegrityError('Invalid generated image manifest: ' + label)
    if before['producer_sha256'] != after['producer_sha256']:
        raise GeneratedImageIntegrityError('Generated image proof implementation changed during reopen')
    if before['expected_names'] != after['expected_names']:
        raise GeneratedImageIntegrityError('Expected generated image declaration changed during reopen')
    left = {item['name']: item for item in before['images']}
    right = {item['name']: item for item in after['images']}
    if len(left) != len(before['images']) or len(right) != len(after['images']):
        raise GeneratedImageIntegrityError('Duplicate generated image manifest identity')
    if set(left) != set(right):
        raise GeneratedImageIntegrityError(
            'Used native image set changed: missing=' + repr(sorted(set(left)-set(right)))
            + ', added=' + repr(sorted(set(right)-set(left))))
    expected = set(before['expected_names'])
    if not expected.issubset(left):
        raise GeneratedImageIntegrityError('Expected image is missing from the recorded manifest')
    comparisons = []
    for name in sorted(left):
        old, new = left[name], right[name]
        changed = [key for key in CONTENT_FIELDS if old[key] != new[key]]
        if changed:
            raise GeneratedImageIntegrityError(
                'Native image content changed after reopen: ' + name + '; fields=' + ', '.join(changed)
                + '. PNG/float quantization is not silently accepted; retain both manifests for diagnosis.')
        if (old['packed_present'] and not new['packed_present']) or (
                name in expected and not (old['packed_present'] and new['packed_present'])):
            raise GeneratedImageIntegrityError('Native image lost its packed payload: ' + name)
        comparisons.append({
            'name': name, 'decoded_pixels_exact': True,
            'decoded_float32_sha256': new['decoded_float32_sha256'],
            'packed_payloads_exact': old['packed_payloads'] == new['packed_payloads'],
            'source_before_after': [old['source'], new['source']],
            'filepath_before_after': [old['filepath'], new['filepath']],
        })
    return {
        'status': 'EXACT_GENERATED_IMAGE_REOPEN_PASS',
        'producer_sha256': before['producer_sha256'],
        'expected_names': before['expected_names'],
        'image_count': len(comparisons), 'images': comparisons,
        'visual_quality_proven': False,
    }
