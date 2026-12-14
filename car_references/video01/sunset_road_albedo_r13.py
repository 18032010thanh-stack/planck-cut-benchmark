"""S08-only original licensed road diffuse colour, pending native review.

K181's foreground road has nearly vertical native shading normals and an
already rough0.82..0.94 response. Its authored orange darkening ramp yields
mean diffuse-pass luminance0.0523. This one-factor candidate reconnects the
existing licensed diffuse texture directly to Base Color. It does not change
roughness, bump, texture coordinates, geometry, lights, sky or exposure.

The texture is an existing material prior, not a measured source-road albedo.
No gain or source-video raster is used. F166/F181 must decide appearance.
"""
from pathlib import Path
import hashlib
import math

VERSION = 'V01_R13_S08_ORIGINAL_LICENSED_ROAD_ALBEDO_CANDIDATE_R01'
FRAME_RANGE = (144, 185)
MATERIAL = 'S08 worn warm roadway'
OWNER = 'S08 static asphalt bridge deck'
TEXTURES = {
    'Image Texture': ('concrete_floor_02_diff_2k.jpg', 'sRGB',
        'b08a20dcb306d08ee7f4a05ec216b19b7fd37e95745998ec5f81ecedaac1f0e9'),
    'Image Texture.001': ('concrete_floor_02_rough_2k.jpg', 'Non-Color',
        'cb539b0f8fdc8c63241683e01c923eb040fa701ec4c60cff27b674294746ae67'),
    'Image Texture.002': ('concrete_floor_02_disp_2k.jpg', 'Non-Color',
        '42d7bc227614d6a12a7d0d4f009bd17db478965957b9b23b87daceaa10eb1d08'),
}


def refine_sunset_road_albedo(frame):
    """Call only for the completed S08 component; no shared builder changes."""
    if not math.isfinite(float(frame)):
        raise ValueError('S08 road frame must be finite')
    if not FRAME_RANGE[0] <= float(frame) <= FRAME_RANGE[1]:
        return {'schema': VERSION, 'frame': float(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only S08 road is in scope'}
    import bpy
    from .clean_reflection_environment_refinement import _close, _only_link, _links_record, _graph_record
    from .sunset_physical_sky_alignment import _node_record, _object_snapshot
    scene = bpy.context.scene
    material = bpy.data.materials.get(MATERIAL)
    owner = bpy.data.objects.get(OWNER)
    if (not material or not material.use_nodes or not owner or owner.type != 'MESH'
            or len(owner.material_slots) != 1 or owner.material_slots[0].material != material):
        raise RuntimeError('S08 road requires its one exact native deck material')
    owners = [(ob.name, i) for ob in bpy.data.objects for i, slot in enumerate(ob.material_slots)
              if slot.material == material]
    if owners != [(OWNER, 0)]:
        raise RuntimeError('Road albedo must not affect any other object or material slot')
    nodes, links = material.node_tree.nodes, material.node_tree.links
    p = nodes.get('Principled BSDF'); ramp = nodes.get('Color Ramp')
    coordinate = nodes.get('Texture Coordinate'); mapping = nodes.get('Vector Math')
    bump = nodes.get('Bump'); roughness = nodes.get('Map Range')
    if (not p or p.type != 'BSDF_PRINCIPLED' or not ramp or ramp.type != 'VALTORGB'
            or _only_link(p.inputs['Base Color'], 'VALTORGB').from_node != ramp
            or ramp.color_ramp.interpolation != 'LINEAR'
            or len(ramp.color_ramp.elements) != 2):
        raise RuntimeError('The reviewed S08 dark-colour ramp is missing or already replaced')
    for element, (z, rgb) in zip(ramp.color_ramp.elements,
            ((.02, (.040, .018, .007, 1.)), (.4, (.235, .105, .043, 1.)))):
        if not _close(element.position, z) or not _close(element.color, rgb):
            raise RuntimeError('S08 road ramp changed from actual K181')
    if (not coordinate or coordinate.type != 'TEX_COORD' or not coordinate.object
            or coordinate.object.name != 'World texture coordinates'
            or not mapping or mapping.type != 'VECT_MATH' or mapping.operation != 'SCALE'
            or not _close(mapping.inputs[3].default_value, 1./3.8)
            or _only_link(mapping.inputs[0]).from_socket != coordinate.outputs['Object']):
        raise RuntimeError('Existing road texture-coordinate object or3.8m mapping changed')
    texture_records = []
    for name, (filename, colourspace, digest) in TEXTURES.items():
        node = nodes.get(name)
        if (not node or node.type != 'TEX_IMAGE' or not node.image
                or Path(node.image.filepath).name != filename
                or node.image.colorspace_settings.name != colourspace
                or node.projection != 'BOX' or not _close(node.projection_blend, .12)
                or node.interpolation != 'Linear' or node.extension != 'REPEAT'
                or _only_link(node.inputs['Vector']).from_socket != mapping.outputs['Vector']):
            raise RuntimeError('Licensed road texture path, sampling or colourspace changed')
        actual = hashlib.sha256(Path(bpy.path.abspath(node.image.filepath)).read_bytes()).hexdigest()
        if actual != digest:
            raise RuntimeError('Locked road texture bytes changed: '+filename)
        texture_records.append({'filename': filename, 'sha256': actual,
                                'colourspace': colourspace, 'projection': 'BOX'})
    if (_only_link(ramp.inputs[0]).from_socket != nodes['Image Texture'].outputs['Color']
            or not roughness or roughness.type != 'MAP_RANGE'
            or roughness.interpolation_type != 'LINEAR' or not roughness.clamp
            or not _close([roughness.inputs[k].default_value for k in
                ('From Min', 'From Max', 'To Min', 'To Max')], (0., 1., .82, .94))
            or _only_link(roughness.inputs['Value']).from_socket != nodes['Image Texture.001'].outputs['Color']
            or _only_link(p.inputs['Roughness']).from_node != roughness
            or not bump or bump.type != 'BUMP' or bump.invert
            or not _close((bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value), (.35, .008))
            or _only_link(bump.inputs['Height']).from_socket != nodes['Image Texture.002'].outputs['Color']
            or _only_link(p.inputs['Normal']).from_node != bump):
        raise RuntimeError('Road roughness, bump or original texture link changed')
    for name, value in (('Metallic', 0.), ('IOR', 1.5), ('Specular IOR Level', .5),
                        ('Coat Weight', 0.), ('Transmission Weight', 0.), ('Emission Strength', 0.)):
        if p.inputs[name].is_linked or not _close(p.inputs[name].default_value, value):
            raise RuntimeError('Road physical shader changed at '+name)
    old_nodes = list(nodes); old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links, old_nodes)
    old_link = _only_link(p.inputs['Base Color'])
    removed = (old_link.from_node.name, old_link.from_socket.identifier,
               old_link.to_node.name, old_link.to_socket.identifier)
    added = ('Image Texture', nodes['Image Texture'].outputs['Color'].identifier,
             p.name, p.inputs['Base Color'].identifier)
    objects_before = _object_snapshot(scene)
    other_materials = [(m.name, _graph_record(m.node_tree, _node_record))
                       for m in bpy.data.materials if m != material]
    world_before = _graph_record(scene.world.node_tree, _node_record)
    compositor_before = _graph_record(scene.node_tree, _node_record)
    resources_before = (tuple(x.as_pointer() for x in bpy.data.images),
        tuple(x.as_pointer() for x in bpy.data.materials), tuple(x.as_pointer() for x in bpy.data.meshes))
    lights_before = [(l.name, l.type, l.energy, tuple(l.color)) for l in bpy.data.lights]
    view_before = (scene.view_settings.view_transform, scene.view_settings.look,
                   scene.view_settings.exposure, scene.view_settings.gamma)
    links.new(nodes['Image Texture'].outputs['Color'], p.inputs['Base Color'])
    expected = list(old_links); expected.remove(removed); expected.append(added); expected.sort()
    if ([_node_record(n) for n in old_nodes] != old_records or len(nodes) != len(old_nodes)
            or _links_record(links, old_nodes) != expected
            or _object_snapshot(scene) != objects_before
            or [(m.name, _graph_record(m.node_tree, _node_record)) for m in bpy.data.materials if m != material] != other_materials
            or _graph_record(scene.world.node_tree, _node_record) != world_before
            or _graph_record(scene.node_tree, _node_record) != compositor_before
            or (tuple(x.as_pointer() for x in bpy.data.images), tuple(x.as_pointer() for x in bpy.data.materials),
                tuple(x.as_pointer() for x in bpy.data.meshes)) != resources_before
            or [(l.name, l.type, l.energy, tuple(l.color)) for l in bpy.data.lights] != lights_before
            or (scene.view_settings.view_transform, scene.view_settings.look,
                scene.view_settings.exposure, scene.view_settings.gamma) != view_before):
        raise RuntimeError('Road albedo candidate altered protected scene state')
    return {'schema': VERSION, 'applied': True, 'frame': float(frame), 'shot': 8,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'material': MATERIAL, 'exclusive_owner': OWNER, 'locked_textures': texture_records,
        'existing_asset_source': 'https://polyhaven.com/a/concrete_floor_02',
        'existing_asset_license': 'CC0-1.0',
        'removed_link': removed, 'added_link': added,
        'only_change': 'Original licensed diffuse Color directly supplies Base Color; authored dark ramp is bypassed.',
        'roughness_bump_mapping_geometry_lights_sky_camera_exposure_preserved': True,
        'new_nodes_images_meshes_materials': 0, 'radiance_or_albedo_gain': False,
        'original_video_raster_or_AI_used': False,
        'status': 'ONE_FACTOR_CANDIDATE_PENDING_NATIVE_F166_F181',
        'visual_pass': False, 'motion_pass': False,
        'limits': ['The licensed texture is a material prior, not a calibrated measurement of the source road.',
            'Native diffuse/glossy energy and interreflection may change; frozen AOV relighting is not a predicted final image.',
            'Original texture colour/detail and source road warmth/brightness must be checked on actual native frames.',
            'Only the S08 deck changes; neighbouring ground, markings, walkway and other shots retain their materials.']}
