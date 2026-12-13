"""Verified USD1 scan material for the actual Video 1 money transition.

Both images are public-domain U.S. Government currency designs, scanned and
uploaded to Wikimedia Commons by ESEMES. Exact URLs, source history, copyright
evidence and file hashes are in assets/CURRENCY_SOURCE_RECORD.json. They are
independent photographs/scans, never pixels from either reference video.

Use a UV-mapped paper mesh with U along its long edge, V along its short edge.
Its positive-normal face shows the reverse ('ONE') by default, as observed in
F382-F402. Geometry Backfacing selects the actual obverse on the other side;
the back U coordinate is flipped so its text is not mirrored when viewed.
The function creates a material only; scene placement/animation remain in the
environment module. No Blender execution belongs on the local/cloud host.
"""
from pathlib import Path
import hashlib
import json

import bpy


ASSET_DIRECTORY = Path(__file__).resolve().parents[1] / 'assets' / 'maps' / 'currency'
NOTE_LENGTH_M = 6.14 * 0.0254
NOTE_HEIGHT_M = 2.61 * 0.0254
NOTE_ASPECT_RATIO = NOTE_LENGTH_M / NOTE_HEIGHT_M
DIMENSION_SOURCE = 'https://www.uscurrency.gov/denominations/1'
SOURCES = {
    'reverse': {
        'filename': 'currency_usd1_reverse_2009.jpg',
        'sha256': 'afaf28076de72a0fc90f0d7c6182686207dd7c7d0ca8701dc39a74a71f2311db',
        'bytes': 411880,
        'resolution': (1225, 523),
        'source_page': 'https://commons.wikimedia.org/wiki/File:US_one_dollar_bill,_reverse,_series_2009.jpg',
    },
    'obverse': {
        'filename': 'currency_usd1_obverse_2009.jpg',
        'sha256': '2f16ecf19b8c86c21512508de6e3bb5d96e47694f874c7e8e19201b61115e46a',
        'bytes': 217715,
        'resolution': (1216, 519),
        'source_page': 'https://commons.wikimedia.org/wiki/File:US_one_dollar_bill,_obverse,_series_2009.jpg',
    },
}


def _load_verified_image(side):
    record = SOURCES[side]
    path = ASSET_DIRECTORY / record['filename']
    if not path.is_file():
        raise FileNotFoundError('Prepare locked currency asset from manifest: ' + str(path))
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != record['bytes'] or digest != record['sha256']:
        raise ValueError('Currency source hash/size mismatch: ' + side)
    image = bpy.data.images.load(str(path), check_existing=True)
    if tuple(image.size) != record['resolution']:
        raise ValueError('Currency source dimensions differ from locked record: ' + side)
    image.colorspace_settings.name = 'sRGB'
    image['source_page'] = record['source_page']
    image['source_sha256'] = digest
    image['copyright_status'] = 'Public domain: PD-USGov-money; not CC0'
    image['source_credit'] = 'U.S. Government currency design; ESEMES scan; Wikimedia Commons crop history'
    return image


def build_banknote_material(name='V01 verified grayscale USD1 paper', reverse_on_front=True):
    """Return an opaque, rough two-sided paper material with verified scans.

    Geometry uses NOTE_ASPECT_RATIO (6.14/2.61); avoid deriving paper dimensions
    from the slightly different photographic crop ratios. Both original JPEGs
    remain unchanged. Grayscale and restrained paper reflectance are processed
    in the Blender material. No emission, metallic coating or alpha cutout.
    """
    images = {side: _load_verified_image(side) for side in SOURCES}
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = False
    material.diffuse_color = (.68, .68, .68, 1)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()

    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (940, 0)
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.name = 'Rough uncoated banknote paper'
    shader.location = (660, 0)
    for socket, value in [('Metallic', 0.0), ('Roughness', .78),
                          ('IOR', 1.45), ('Specular IOR Level', .18),
                          ('Coat Weight', 0.0), ('Transmission Weight', 0.0),
                          ('Emission Strength', 0.0), ('Alpha', 1.0)]:
        if shader.inputs.get(socket):
            shader.inputs[socket].default_value = value
    links.new(shader.outputs['BSDF'], output.inputs['Surface'])

    uv = nodes.new('ShaderNodeTexCoord')
    uv.location = (-1100, 0)
    mirror = nodes.new('ShaderNodeVectorMath')
    mirror.name = 'Back face horizontal UV flip'
    mirror.operation = 'MULTIPLY'
    mirror.inputs[1].default_value = (-1, 1, 1)
    mirror.location = (-900, -140)
    links.new(uv.outputs['UV'], mirror.inputs[0])
    offset = nodes.new('ShaderNodeVectorMath')
    offset.operation = 'ADD'
    offset.inputs[1].default_value = (1, 0, 0)
    offset.location = (-710, -140)
    links.new(mirror.outputs['Vector'], offset.inputs[0])

    front_side, back_side = ('reverse','obverse') if reverse_on_front else ('obverse','reverse')
    texture_nodes = []
    for side, coordinate, y in [(front_side, uv.outputs['UV'], 180),
                                 (back_side, offset.outputs['Vector'], -120)]:
        texture = nodes.new('ShaderNodeTexImage')
        texture.name = 'Verified USD1 ' + side
        texture.label = 'PD-USGov-money / ' + side
        texture.image = images[side]
        texture.interpolation = 'Linear'
        texture.extension = 'EXTEND'
        texture.location = (-460, y)
        links.new(coordinate, texture.inputs['Vector'])
        texture_nodes.append(texture)

    geometry = nodes.new('ShaderNodeNewGeometry')
    geometry.location = (-440, 440)
    sides = nodes.new('ShaderNodeMixRGB')
    sides.name = 'Actual front and back engraving'
    sides.blend_type = 'MIX'
    sides.location = (-160, 120)
    links.new(geometry.outputs['Backfacing'], sides.inputs[0])
    links.new(texture_nodes[0].outputs['Color'], sides.inputs[1])
    links.new(texture_nodes[1].outputs['Color'], sides.inputs[2])
    monochrome = nodes.new('ShaderNodeRGBToBW')
    monochrome.name = 'Reference monochrome currency treatment'
    monochrome.location = (70, 120)
    links.new(sides.outputs['Color'], monochrome.inputs['Color'])
    reflectance = nodes.new('ShaderNodeMapRange')
    reflectance.name = 'Physical ink and paper reflectance'
    reflectance.location = (290, 120)
    reflectance.clamp = True
    reflectance.inputs['From Min'].default_value = 0.0
    reflectance.inputs['From Max'].default_value = 1.0
    reflectance.inputs['To Min'].default_value = .012
    reflectance.inputs['To Max'].default_value = .86
    links.new(monochrome.outputs['Val'], reflectance.inputs['Value'])
    links.new(reflectance.outputs['Result'], shader.inputs['Base Color'])

    # Only microscopic paper relief is procedural; all visible engraving is
    # the verified source scan. Aspect-correct UV scale keeps fibers isotropic.
    fiber_scale = nodes.new('ShaderNodeVectorMath')
    fiber_scale.operation = 'MULTIPLY'
    fiber_scale.inputs[1].default_value = (NOTE_ASPECT_RATIO, 1, 1)
    fiber_scale.location = (-700, -450)
    links.new(uv.outputs['UV'], fiber_scale.inputs[0])
    fibers = nodes.new('ShaderNodeTexNoise')
    fibers.name = 'Microscopic paper fibers'
    fibers.location = (-420, -450)
    fibers.inputs['Scale'].default_value = 350.0
    fibers.inputs['Detail'].default_value = 2.0
    fibers.inputs['Roughness'].default_value = .65
    links.new(fiber_scale.outputs['Vector'], fibers.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (390, -180)
    bump.inputs['Strength'].default_value = .12
    bump.inputs['Distance'].default_value = .000008
    links.new(fibers.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])

    material['provenance'] = 'Verified ESEMES/Wikimedia scans of public-domain U.S. Government currency; no reference-video pixels'
    material['copyright_status'] = 'PD-USGov-money; not CC0'
    material['source_record'] = 'car_references/assets/CURRENCY_SOURCE_RECORD.json'
    material['source_sha256_json'] = json.dumps({side: SOURCES[side]['sha256'] for side in SOURCES})
    material['front_face_image'] = front_side
    material['back_face_image'] = back_side
    material['backface_uv'] = 'U = 1 - U, V unchanged; readable from the back'
    material['note_aspect_ratio'] = NOTE_ASPECT_RATIO
    material['note_length_m'] = NOTE_LENGTH_M
    material['note_height_m'] = NOTE_HEIGHT_M
    material['dimension_source'] = DIMENSION_SOURCE
    material['quality_status'] = 'MATERIAL_IMPLEMENTED_PENDING_GITHUB_FRAME_AND_FLIP_QA'
    return material
