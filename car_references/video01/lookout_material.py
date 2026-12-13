"""Bounded lookout-concrete replacement using the locked Poly Haven maps.

Call ``apply_lookout_material(ground_object)`` only for the ground returned by
``common.ground(1100, 1100)`` inside ``common.lookout``.  It changes that mesh's
material, not exposure, lights, the car, or another location.  Its return value
is JSON-safe provenance for a frame receipt; it is also stored on the scene.

The diffuse derivative is an ordinary, deterministic texture conversion, not
a render.  Blender 4.3's byte-image pixels expose decoded sRGB bytes / 255;
we explicitly filter them in linear light and write a tagged sRGB PNG.  The
original JPEG is neither resized nor rewritten.  No reference-image pixels
or image-generation outputs are used.
"""
from array import array
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import zlib

import bpy


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
SOURCE_NAME = 'concrete_floor_02'
SOURCE_HASHES = {
    'diff': 'b08a20dcb306d08ee7f4a05ec216b19b7fd37e95745998ec5f81ecedaac1f0e9',
    'rough': 'cb539b0f8fdc8c63241683e01c923eb040fa701ec4c60cff27b674294746ae67',
    'disp': '42d7bc227614d6a12a7d0d4f009bd17db478965957b9b23b87daceaa10eb1d08',
}
RECIPE = {
    'version': 'LOOKOUT_CONCRETE_LINEAR_AREA4_V1',
    'source_size': [2048, 2048],
    'output_size': [512, 512],
    'filter': 'Exact 4x4 equal-area average in linear Rec.709 RGB',
    'transfer': 'IEC 61966-2-1 sRGB decode, then encode',
    'quantization': '8-bit RGB, round-half-up, clamp to 0..255',
    'orientation': 'Blender bottom-up rows to PNG top-down rows',
    'png': 'RGB8, filter 0, sRGB intent 0, zlib level 9',
}
_DERIVATIVE_CACHE = {}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _chunk(kind, data):
    return (struct.pack('>I', len(data)) + kind + data +
            struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff))


def _filter_png(pixels, width, height, channels, factor=4):
    """Return deterministic PNG and top-down RGB bytes; no Blender calls."""
    if width % factor or height % factor or channels not in (3, 4):
        raise ValueError('The diffuse requires an integral RGB/RGBA area filter')
    if len(pixels) != width * height * channels:
        raise ValueError('Decoded diffuse pixel length is inconsistent')
    out_width, out_height = width // factor, height // factor
    decode = [(v / 255 / 12.92 if v / 255 <= .04045 else
               ((v / 255 + .055) / 1.055) ** 2.4) for v in range(256)]
    rgb = bytearray(out_width * out_height * 3)
    denominator = factor * factor
    for py in range(out_height):
        source_y = (out_height - 1 - py) * factor
        for px in range(out_width):
            total = [0.0, 0.0, 0.0]
            for dy in range(factor):
                offset = ((source_y + dy) * width + px * factor) * channels
                for dx in range(factor):
                    index = offset + dx * channels
                    for c in range(3):
                        byte = min(255, max(0, int(pixels[index + c] * 255 + .5)))
                        total[c] += decode[byte]
            dest = (py * out_width + px) * 3
            for c in range(3):
                linear = total[c] / denominator
                srgb = 12.92 * linear if linear <= .0031308 else 1.055 * linear ** (1 / 2.4) - .055
                rgb[dest + c] = min(255, max(0, int(srgb * 255 + .5)))
    row_bytes = out_width * 3
    raw = b''.join(b'\x00' + rgb[y * row_bytes:(y + 1) * row_bytes]
                   for y in range(out_height))
    png = (b'\x89PNG\r\n\x1a\n' +
           _chunk(b'IHDR', struct.pack('>IIBBBBB', out_width, out_height, 8, 2, 0, 0, 0)) +
           _chunk(b'sRGB', b'\x00') + _chunk(b'IDAT', zlib.compress(raw, 9)) +
           _chunk(b'IEND', b''))
    return png, bytes(rgb)


def _verified_paths():
    paths = {}
    for suffix, expected in SOURCE_HASHES.items():
        path = ASSETS / 'maps' / SOURCE_NAME / f'{SOURCE_NAME}_{suffix}_2k.jpg'
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError(f'Lookout concrete source hash mismatch: {suffix}')
        paths[suffix] = path
    return paths


def _diffuse_derivative(path, factor=4):
    if factor not in (4,16):
        raise ValueError('Only verified integral area filters4 and16 are used')
    recipe=dict(RECIPE)
    recipe['version']='LOOKOUT_CONCRETE_LINEAR_AREA%d_V2'%factor
    recipe['output_size']=[2048//factor,2048//factor]
    recipe['filter']='Exact %dx%d equal-area average in linear Rec.709 RGB'%(factor,factor)
    recipe_hash = hashlib.sha256(_json(recipe).encode()).hexdigest()
    key = (SOURCE_HASHES['diff'], recipe_hash, bpy.app.version_string)
    cached = _DERIVATIVE_CACHE.get(key)
    if cached is None:
        # A separate byte-image datablock avoids changing an existing texture's
        # colour interpretation or relying on a previously converted buffer.
        source = bpy.data.images.load(str(path), check_existing=False)
        try:
            if list(source.size) != [2048, 2048] or source.is_float:
                raise RuntimeError('Expected the locked 2048x2048 byte JPEG diffuse')
            if source.colorspace_settings.name != 'sRGB':
                raise RuntimeError('The source byte JPEG must retain its sRGB interpretation')
            pixels = array('f', [0.0]) * len(source.pixels)
            source.pixels.foreach_get(pixels)
            png, rgb = _filter_png(pixels, 2048, 2048, source.channels,factor=factor)
            if sys.byteorder != 'little':
                pixels.byteswap()
            proof = {
                'recipe': recipe,
                'recipe_sha256': recipe_hash,
                'source_diffuse_sha256': SOURCE_HASHES['diff'],
                'decoded_source_f32le_sha256': hashlib.sha256(pixels.tobytes()).hexdigest(),
                'decoder': 'Blender ' + bpy.app.version_string + ' byte-image JPEG loader',
                'decoder_build_hash': bpy.app.build_hash.decode('ascii', errors='replace'),
                'filter_python_version': sys.version.split()[0],
                'png_zlib_version': zlib.ZLIB_RUNTIME_VERSION,
                'output_rgb8_top_down_sha256': hashlib.sha256(rgb).hexdigest(),
                'output_png_sha256': hashlib.sha256(png).hexdigest(),
                'output_png_bytes': len(png),
                'source_preserved': True,
            }
            cached = (png, proof)
            _DERIVATIVE_CACHE[key] = cached
        finally:
            bpy.data.images.remove(source, do_unlink=True)
    png, proof = cached
    directory = Path(tempfile.gettempdir()) / 'car_reference_derived_textures'
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / ('lookout_concrete_' + proof['output_png_sha256'] + '.png')
    if not output.exists() or hashlib.sha256(output.read_bytes()).hexdigest() != proof['output_png_sha256']:
        output.write_bytes(png)
    image = bpy.data.images.load(str(output), check_existing=True)
    image.name = 'V01 concrete diffuse %d linear-area-filtered'%(2048//factor)
    image.colorspace_settings.name = 'sRGB'
    if list(image.size) != recipe['output_size']:
        raise RuntimeError('Derived concrete diffuse did not decode at its locked derivative size')
    image.pack()
    if not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest() != proof['output_png_sha256']:
        raise RuntimeError('Derived lookout diffuse packed bytes differ from its generated PNG')
    image['derivative_recipe_json'] = _json(proof)
    image['asset_license'] = 'CC0-1.0'
    return image, proof


def apply_lookout_material(ground_object):
    """Assign one concrete material to the supplied mesh; return provenance."""
    if ground_object is None or ground_object.type != 'MESH':
        raise TypeError('apply_lookout_material requires the actual lookout ground mesh')
    paths = _verified_paths()
    diffuse, derivative = _diffuse_derivative(paths['diff'],factor=16)
    anchor = bpy.data.objects.get('World texture coordinates')
    if anchor is None:
        anchor = bpy.data.objects.new('World texture coordinates', None)
        bpy.context.scene.collection.objects.link(anchor)
    bpy.context.view_layer.update()
    if any(abs(anchor.matrix_world[row][col] - float(row == col)) > 1e-7
           for row in range(4) for col in range(4)):
        raise RuntimeError('Lookout texture anchor must remain at the world identity transform')

    material = bpy.data.materials.new('V01 lookout mottled concrete')
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Metallic'].default_value = 0
    shader.inputs['Coat Weight'].default_value = 0
    shader.inputs['Specular IOR Level'].default_value = .18
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    coords = nodes.new('ShaderNodeTexCoord'); coords.object = anchor
    scale = nodes.new('ShaderNodeVectorMath'); scale.operation = 'SCALE'
    scale.inputs[3].default_value = 1 / 3.8
    links.new(coords.outputs['Object'], scale.inputs[0])

    textures = {}
    for suffix in ('diff', 'rough', 'disp'):
        tex = nodes.new('ShaderNodeTexImage'); tex.label = 'Locked concrete ' + suffix
        tex.image = diffuse if suffix == 'diff' else bpy.data.images.load(str(paths[suffix]), check_existing=True)
        if suffix != 'diff':
            tex.image.colorspace_settings.name = 'Non-Color'
        tex.projection = 'BOX'; tex.projection_blend = .12
        tex.interpolation = 'Linear'; tex.extension = 'REPEAT'
        links.new(scale.outputs['Vector'], tex.inputs['Vector'])
        textures[suffix] = tex
    tint=nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=1;tint.inputs[2].default_value=(2.4,1.6,1.15,1)
    links.new(textures['diff'].outputs['Color'],tint.inputs[1])
    cap=nodes.new('ShaderNodeVectorMath');cap.operation='MINIMUM'
    cap.inputs[1].default_value=(.75,.65,.55)
    links.new(tint.outputs[0],cap.inputs[0]);links.new(cap.outputs[0],shader.inputs['Base Color'])
    # R06's unfiltered roughness/displacement retained fine gravel and its
    # grazing reflection dominated F101. Use the same broad licensed signal
    # for microstructure; the diffuse grade is bounded, not an exposure shift.
    rough=nodes.new('ShaderNodeMapRange');rough.clamp=True
    rough.inputs['From Min'].default_value=.02;rough.inputs['From Max'].default_value=.4
    rough.inputs['To Min'].default_value=.69;rough.inputs['To Max'].default_value=.75
    links.new(textures['diff'].outputs['Color'],rough.inputs['Value'])
    links.new(rough.outputs['Result'],shader.inputs['Roughness'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .07
    bump.inputs['Distance'].default_value = .0006
    links.new(textures['diff'].outputs['Color'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])

    if ground_object.data.users > 1:
        ground_object.data = ground_object.data.copy()
    ground_object.data.materials.clear()
    ground_object.data.materials.append(material)
    for polygon in ground_object.data.polygons:
        polygon.material_index = 0
    material['asset_source'] = 'https://polyhaven.com/a/concrete_floor_02'
    material['asset_license'] = 'CC0-1.0'
    proof = {
        'schema': 'LOOKOUT_MATERIAL_BROAD_DRY_WARM_CANDIDATE_V2',
        'status': 'CANDIDATE_PENDING_GITHUB_IMAGE_QA',
        'ground_object': ground_object.name,
        'material': material.name,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_hashes': SOURCE_HASHES,
        'derivative': derivative,
        'mapping': {'coordinates': 'World identity Empty / Object', 'tile_m': 3.8, 'projection': 'BOX'},
        'base_color': 'Licensed broad diffuse multiplied by2.4/1.6/1.15, capped at.75/.65/.55; exposure unchanged',
        'roughness': {'source': 'Same area-filtered broad licensed diffuse', 'range': [.69, .75]},
        'specular_ior_level':.18,
        'bump': {'strength': .07, 'distance_m': .0006,'source':'Broad filtered diffuse'},
        'previous_R06_status':'VISUAL_FAIL: fine neutral gray floor and excessive grazing reflection',
        'actual_evidence':'qa/V01_LOOKOUT_R06_ACTUAL_MATERIAL.json',
        'car_lights_exposure_changed': False,
        'slab_joints_added': False,
    }
    material['lookout_material_provenance_json'] = _json(proof)
    ground_object['lookout_material_provenance_json'] = _json(proof)
    bpy.context.scene['lookout_material_diagnostics_json'] = _json(proof)
    return proof
