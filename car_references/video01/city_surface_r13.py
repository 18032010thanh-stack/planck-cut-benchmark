"""Shared city road texture contrast and complete native shadow casters.

The existing photo ramp reduced the measured texture contrast fivefold.
Restore its linear luminance variation with an explicit, bounded albedo
mapping. Two complete licensed palms occupy the owner sidewalk in every
city shot. No shadow card, camera mask, light change or reference raster.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

VERSION = 'V01_CITY_R13_METRIC_SURFACE_AND_NATIVE_CASTERS_01'
DIFFUSE_SHA256 = '882e8034e0cdce5127ddf7f58c6ad5652872f914eb35895e2b7d9a148184228f'
PALM_SHA256 = '28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
SOURCE_MEDIAN_LINEAR_LUMINANCE = 0.10595958617437265
MEDIAN_ALBEDO = (.215, .187, .175)
ALBEDO_LIMIT = .65
CASTERS = (
    {'id': 'midground', 'root': (4.5, -14., .14), 'height': 12., 'yaw': .7},
    {'id': 'foreground', 'root': (4.5, -3., .14), 'height': 11., 'yaw': .8},
)


def refine_road_material(material):
    """Call once immediately after location_city creates its road material."""
    import bpy
    from . import common as C
    if material.name != 'Sale pale weathered asphalt' or not material.use_nodes:
        raise RuntimeError('R13 city surface requires the identified original road material')
    if material.get('city_surface_r13'):
        raise RuntimeError('R13 city surface was already applied')
    path = C.ASSETS/'maps/damaged_concrete_floor_03/damaged_concrete_floor_03_diff_2k.jpg'
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != DIFFUSE_SHA256:
        raise RuntimeError('R13 city road photo source differs from the measured locked map')
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF')
    diffuse = [n for n in nodes if n.type == 'TEX_IMAGE' and n.image
               and Path(bpy.path.abspath(n.image.filepath)).name == path.name]
    if shader is None or len(diffuse) != 1 or len(shader.inputs['Base Color'].links) != 1:
        raise RuntimeError('Original city photo material graph differs')
    previous = shader.inputs['Base Color'].links[0].from_node
    if previous.type != 'VALTORGB':
        raise RuntimeError('Expected the measured original city recolour ramp')
    before = [(float(e.position), list(e.color)) for e in previous.color_ramp.elements]
    expected = ((.02, (.19, .19, .185, 1.)), (.4, (.37, .35, .32, 1.)))
    if len(before) != 2 or any(abs(a[0]-b[0]) > 1e-6 or
            max(abs(x-y) for x, y in zip(a[1], b[1])) > 1e-6
            for a, b in zip(before, expected)):
        raise RuntimeError('City road recolour ramp changed since its measured baseline')
    # Explicit Rec.709 weights avoid an undocumented implicit Color->Value
    # conversion. The image remains the original sRGB source; the shader
    # receives its scene-linear RGB through the native Image Texture node.
    separate = nodes.new('ShaderNodeSeparateColor'); separate.mode = 'RGB'
    separate.name = 'City R13 locked diffuse linear channels'
    links.new(diffuse[0].outputs['Color'], separate.inputs['Color'])
    weighted = []
    for channel, weight in zip(('Red', 'Green', 'Blue'), (.2126, .7152, .0722)):
        node = nodes.new('ShaderNodeMath'); node.operation = 'MULTIPLY'
        node.name = 'City R13 linear '+channel+' weight'; node.inputs[1].default_value = weight
        links.new(separate.outputs[channel], node.inputs[0]); weighted.append(node)
    first = nodes.new('ShaderNodeMath'); first.operation = 'ADD'
    links.new(weighted[0].outputs[0], first.inputs[0]); links.new(weighted[1].outputs[0], first.inputs[1])
    luminance = nodes.new('ShaderNodeMath'); luminance.operation = 'ADD'
    links.new(first.outputs[0], luminance.inputs[0]); links.new(weighted[2].outputs[0], luminance.inputs[1])
    normalize = nodes.new('ShaderNodeMath'); normalize.operation = 'DIVIDE'
    normalize.inputs[1].default_value = SOURCE_MEDIAN_LINEAR_LUMINANCE
    links.new(luminance.outputs[0], normalize.inputs[0])
    albedo = nodes.new('ShaderNodeVectorMath'); albedo.operation = 'SCALE'
    albedo.name = 'City R13 measured variation around mineral albedo'
    albedo.inputs[0].default_value = MEDIAN_ALBEDO
    links.new(normalize.outputs[0], albedo.inputs[3])
    cap = nodes.new('ShaderNodeVectorMath'); cap.operation = 'MINIMUM'
    cap.name = 'City R13 bounded diffuse reflectance'; cap.inputs[1].default_value = (ALBEDO_LIMIT,)*3
    links.new(albedo.outputs['Vector'], cap.inputs[0])
    for link in list(shader.inputs['Base Color'].links): links.remove(link)
    links.new(cap.outputs['Vector'], shader.inputs['Base Color'])
    material['city_surface_r13'] = VERSION
    record = {'schema': VERSION, 'material': material.name, 'source_diffuse_sha256': DIFFUSE_SHA256,
        'original_ramp_preserved_disconnected': before,
        'source_median_linear_rec709': SOURCE_MEDIAN_LINEAR_LUMINANCE,
        'median_albedo_linear_rgb': MEDIAN_ALBEDO, 'albedo_channel_limit': ALBEDO_LIMIT,
        'measured_texture_luminance_std_over_mean': .16860822257636493,
        'old_mapped_luminance_std_over_mean': .03376545177899809,
        'new_mapped_luminance_std_over_mean': .16859159003607793,
        'source_mapping_tile_m': 5.5, 'source_roughness_bump_and_coordinates_unchanged': True,
        'lights_camera_exposure_and_smoke_unchanged': True,
        'affected_shots': [19, 20, 21, 22, 23, 24],
        'status': 'CANDIDATE_REQUIRES_NATIVE_401_475_500_515_530_HOLDOUTS'}
    material['city_surface_r13_json'] = json.dumps(record, sort_keys=True)
    return record


def add_complete_shadow_palms():
    """Identical grounded world objects throughout S19--S24, never camera-only."""
    import bpy
    from mathutils import Vector
    from . import common as C
    entry = C._entry('nature-palm-kit')
    if entry['sha256'] != PALM_SHA256 or hashlib.sha256((C.REPO/entry['path']).read_bytes()).hexdigest() != PALM_SHA256:
        raise RuntimeError('R13 shadow casters require the locked original palm kit')
    walk = bpy.data.objects.get('Sale sidewalk slab')
    if walk is None or walk.type != 'MESH':
        raise RuntimeError('Original owner sidewalk is required for the two real palm roots')
    bpy.context.view_layer.update()
    corners = [walk.matrix_world@Vector(p) for p in walk.bound_box]
    low = [min(p[i] for p in corners) for i in range(3)]
    high = [max(p[i] for p in corners) for i in range(3)]
    records = []
    for spec in CASTERS:
        x, y, z = spec['root']
        if not (low[0]+.35 < x < high[0]-.35 and low[1]+.35 < y < high[1]-.35
                and abs(z-high[2]) < 1e-5):
            raise RuntimeError('R13 palm root is not supported inside the owner sidewalk')
        root = C.palm(spec['root'], height=spec['height'], yaw=spec['yaw'], variety='PWA')
        root.name = 'City R13 complete '+spec['id']+' shadow palm'
        root['city_surface_r13'] = VERSION
        bpy.context.view_layer.update()
        parts = [o for o in root.children if o.type == 'MESH']
        trunks = [o for o in parts if o.name.startswith('PWA_Trunk')]
        if len(trunks) != 1 or not parts or any(o.hide_render or not o.visible_shadow or not o.visible_camera for o in parts):
            raise RuntimeError('R13 palm must retain its complete visible native trunk/crown and shadows')
        trunk_points = [trunks[0].matrix_world@Vector(p) for p in trunks[0].bound_box]
        if min(p.x for p in trunk_points) <= 1.15+.25:
            raise RuntimeError('R13 palm trunk intrudes into the driving carriageway')
        records.append({'id': spec['id'], 'root_object': root.name,
            'root_world_m': spec['root'], 'native_height_m': spec['height'], 'yaw_rad': spec['yaw'],
            'source_sha256': PALM_SHA256, 'native_parts': [o.name for o in parts],
            'complete_native_tree_all_ray_visibility_enabled': True,
            'root_supported_on_original_sidewalk': True,
            'trunk_min_world_x_m': min(p.x for p in trunk_points),
            'source_crown_refinement_retained': True,
            'same_world_transform_all_city_frames': True,
            'shadow_extent_only_inferred_until_native_render': True})
    return records
