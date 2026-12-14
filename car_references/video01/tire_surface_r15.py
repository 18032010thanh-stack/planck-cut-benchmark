"""Native tread shading on the existing licensed S24 tire geometry.

The pinned E46 tire-low material has no base-colour or normal texture. Dense
source582..622 shows a directional tread, so rigid yaw alone cannot restore
that missing surface. The derivative below adds an object-space chevron bump
to tire material slots only. Native mesh, dimensions, UVs, path, spin, ground
contact, light, camera and visibility are unchanged. No reference raster is
used. Bump is shading relief, not collision geometry or a larger tire.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct

VERSION = 'V01_S24_LICENSED_TIRE_SURFACE_R15_CANDIDATE'
DECLARATION = 's24_tread_r15_json'
ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
GROOVES_PER_REVOLUTION = 52
BUMP_DEPTH_M = .0018


def _value(value):
    if isinstance(value, (str, bool, int)) or value is None:
        return value
    if isinstance(value, float):
        return round(value, 8)
    try:
        return [round(float(v), 8) for v in value]
    except (TypeError, ValueError):
        return str(value)


def material_signature(material):
    """Stable RNA fingerprint of actual native shader inputs and links."""
    if material is None or not material.use_nodes:
        raise RuntimeError('A native node material is required')
    nodes = []
    for node in sorted(material.node_tree.nodes, key=lambda n: n.name):
        row = {'name': node.name, 'type': node.bl_idname,
               'inputs': [[s.identifier, _value(s.default_value)] for s in node.inputs
                          if hasattr(s, 'default_value')]}
        for key in ('operation', 'interpolation_type', 'clamp', 'invert', 'vector_type',
                    'convert_from', 'convert_to', 'data_type', 'noise_dimensions',
                    'noise_type', 'normalize', 'from_instancer', 'distribution',
                    'subsurface_method', 'blend_type', 'use_clamp', 'use_alpha'):
            if hasattr(node, key):
                row[key] = _value(getattr(node, key))
        if hasattr(node, 'object'):
            row['coordinate_object'] = node.object.name_full if node.object else None
        nodes.append(row)
    links = sorted((l.from_node.name, l.from_socket.identifier,
                    l.to_node.name, l.to_socket.identifier)
                   for l in material.node_tree.links)
    return hashlib.sha256(json.dumps({'nodes': nodes, 'links': links},
        sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def geometry_signature(mesh):
    """Retain positions, topology, loop normals, UVs and slot assignments."""
    h = hashlib.sha256()
    for v in mesh.vertices:
        h.update(struct.pack('<3f', *v.co))
    for p in mesh.polygons:
        h.update(struct.pack('<II', len(p.vertices), p.material_index))
        h.update(struct.pack('<' + 'I'*len(p.vertices), *p.vertices))
    for n in mesh.corner_normals:
        h.update(struct.pack('<3f', *n.vector))
    for layer in mesh.uv_layers:
        h.update(layer.name.encode())
        for uv in layer.data:
            h.update(struct.pack('<2f', *uv.uv))
    return h.hexdigest()


def _input(links, target, value):
    if isinstance(value, (int, float)):
        target.default_value = value
    else:
        links.new(value, target)


def _math(nodes, links, operation, a, b=None):
    node = nodes.new('ShaderNodeMath')
    node.operation = operation
    _input(links, node.inputs[0], a)
    if b is not None:
        _input(links, node.inputs[1], b)
    return node.outputs[0]


def _range(nodes, links, value, lo, hi, start, end):
    node = nodes.new('ShaderNodeMapRange')
    node.clamp = True
    node.interpolation_type = 'SMOOTHSTEP'
    links.new(value, node.inputs['Value'])
    for key, val in [('From Min', lo), ('From Max', hi),
                     ('To Min', start), ('To Max', end)]:
        node.inputs[key].default_value = val
    return node.outputs['Result']


def _make_material(source, radius, axial_center, half_width):
    mat = source.copy()
    mat.name = 'S24 licensed tire directional tread'
    mat['s24_tread_derivative_r15'] = VERSION
    mat['source_asset_sha256'] = ASSET_SHA256
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shaders = [n for n in nodes if n.type == 'BSDF_PRINCIPLED']
    if len(shaders) != 1:
        raise RuntimeError('Expected one retained tire Principled shader')
    shader = shaders[0]
    if shader.inputs['Normal'].is_linked or shader.inputs['Base Color'].is_linked:
        raise RuntimeError('Untextured native tire baseline changed; do not discard source shading')
    base = tuple(float(v) for v in shader.inputs['Base Color'].default_value)
    coords = nodes.new('ShaderNodeTexCoord')
    separate = nodes.new('ShaderNodeSeparateXYZ')
    links.new(coords.outputs['Object'], separate.inputs[0])
    x, y, z = [separate.outputs[k] for k in ('X', 'Y', 'Z')]
    axial = _math(nodes, links, 'ABSOLUTE', _math(nodes, links, 'SUBTRACT', x, axial_center))
    theta = _math(nodes, links, 'ARCTAN2', z, y)
    phase = _math(nodes, links, 'SUBTRACT',
        _math(nodes, links, 'MULTIPLY', theta, GROOVES_PER_REVOLUTION / (2*math.pi)),
        _math(nodes, links, 'MULTIPLY', axial, 36.))
    fraction = _math(nodes, links, 'FRACT', phase)
    periodic_distance = _math(nodes, links, 'SUBTRACT', .5,
        _math(nodes, links, 'ABSOLUTE', _math(nodes, links, 'SUBTRACT', fraction, .5)))
    diagonal = _range(nodes, links, periodic_distance, .035, .095, 1., 0.)
    diagonal = _math(nodes, links, 'MULTIPLY', diagonal,
        _range(nodes, links, axial, .006, .012, 0., 1.))
    channel_a = _range(nodes, links,
        _math(nodes, links, 'ABSOLUTE', _math(nodes, links, 'SUBTRACT', axial, half_width*.30)),
        .0010, .0026, 1., 0.)
    channel_b = _range(nodes, links,
        _math(nodes, links, 'ABSOLUTE', _math(nodes, links, 'SUBTRACT', axial, half_width*.73)),
        .0010, .0024, 1., 0.)
    groove = _math(nodes, links, 'MAXIMUM', diagonal,
        _math(nodes, links, 'MAXIMUM', channel_a, channel_b))
    radial = _math(nodes, links, 'SQRT', _math(nodes, links, 'ADD',
        _math(nodes, links, 'MULTIPLY', y, y), _math(nodes, links, 'MULTIPLY', z, z)))
    mask = _math(nodes, links, 'MULTIPLY',
        _range(nodes, links, radial, radius-.025, radius-.010, 0., 1.),
        _range(nodes, links, axial, half_width*.82, half_width*1.02, 1., 0.))
    relief = _math(nodes, links, 'MULTIPLY', groove, mask)
    height = _math(nodes, links, 'SUBTRACT', 1., relief)
    bump = nodes.new('ShaderNodeBump')
    bump.name = 'S24 1.8mm authored tread relief'
    bump.inputs['Strength'].default_value = 1.
    bump.inputs['Distance'].default_value = BUMP_DEPTH_M
    links.new(height, bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    factor = _math(nodes, links, 'SUBTRACT', 1., _math(nodes, links, 'MULTIPLY', relief, .24))
    rgb = nodes.new('ShaderNodeCombineRGB')
    for channel, v in zip(('R', 'G', 'B'), base[:3]):
        links.new(_math(nodes, links, 'MULTIPLY', factor, v), rgb.inputs[channel])
    links.new(rgb.outputs[0], shader.inputs['Base Color'])
    return mat


def apply_to_piece(piece):
    """Only the two source-derived detached wheels are eligible."""
    if piece.name not in ('V01_CRASH_wheel_foreground', 'V01_CRASH_wheel_airborne'):
        raise RuntimeError('Tread derivative is scoped to the existing two S24 wheels')
    witnesses = []
    for obj in piece.children:
        if obj.type != 'MESH':
            continue
        if obj.get(DECLARATION) or obj.get('asset_source_sha256') != ASSET_SHA256:
            raise RuntimeError('Tire derivative requires one unchanged licensed source fragment')
        before = geometry_signature(obj.data)
        materials = []
        for index, slot in enumerate(obj.material_slots):
            source = slot.material
            if source is None or source.get('v01_source_material', source.name) != 'tire-low':
                continue
            ids = {vi for p in obj.data.polygons if p.material_index == index for vi in p.vertices}
            if not ids:
                continue
            points = [obj.data.vertices[i].co for i in ids]
            radius = max(math.hypot(p.y, p.z) for p in points)
            band = [p.x for p in points if math.hypot(p.y, p.z) > radius-.012]
            if not band or not .30 < radius < .34:
                raise RuntimeError('Original tire radial band no longer matches the native source')
            axial_center, half_width = (max(band)+min(band))*.5, (max(band)-min(band))*.5
            if not .08 < half_width < .15:
                raise RuntimeError('Original tire tread width changed')
            mat = _make_material(source, radius, axial_center, half_width)
            obj.data.materials[index] = mat
            materials.append({'slot': index, 'material': mat.name,
                'source_material': source.name, 'radius_m': radius,
                'tread_axial_center_m': axial_center, 'tread_half_width_m': half_width,
                'material_signature': material_signature(mat)})
        if not materials:
            raise RuntimeError('No original tire-low surface in the detached wheel')
        if geometry_signature(obj.data) != before:
            raise RuntimeError('Tread shading unexpectedly changed original geometry, normals or UVs')
        witness = {'schema': VERSION, 'object': obj.name, 'piece': piece.name,
            'asset_sha256': ASSET_SHA256, 'geometry_signature': before,
            'materials': materials, 'source_pixels_used': False,
            'geometry_scale_pose_spin_support_unchanged': True,
            'grooves_per_revolution': GROOVES_PER_REVOLUTION,
            'bump_depth_m': BUMP_DEPTH_M, 'collision_geometry_modified': False,
            'native_visual_pass': False, 'motion_pass': False}
        obj[DECLARATION] = json.dumps(witness, sort_keys=True, allow_nan=False)
        witnesses.append(witness)
    return witnesses


def verify_scene(scene, required=False):
    """Verify actual shader/mesh persistence after native save and reopen."""
    objects = [obj for obj in scene.objects if obj.get(DECLARATION)]
    if required and len(objects) != 2:
        raise RuntimeError('Expected exactly two original S24 tire derivatives')
    records = []
    for obj in sorted(objects, key=lambda ob: ob.name):
        witness = json.loads(obj[DECLARATION])
        if obj.type != 'MESH' or geometry_signature(obj.data) != witness['geometry_signature']:
            raise RuntimeError('S24 tire geometry changed after construction/save')
        for item in witness['materials']:
            mat = obj.material_slots[item['slot']].material
            if mat.name != item['material'] or material_signature(mat) != item['material_signature']:
                raise RuntimeError('S24 tire shader changed after construction/save')
        records.append(witness)
    return {'schema': VERSION, 'checked_objects': records,
            'native_visual_pass': False, 'motion_pass': False}
