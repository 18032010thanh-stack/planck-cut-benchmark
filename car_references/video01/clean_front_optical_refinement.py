"""Clean E46 optical-surface candidate; no geometry or camera correction.

The supplied asset already has two fog covers, two real fog-bulb envelopes,
reflector cups, projector surfaces and surrounding black housings. Earlier
clean-state shading made the covers opaque emitters and made the actual
projector surfaces dark chrome. This helper separates those material roles
on the original licensed triangles. It adds no mesh, light or image and no
camera/frame-driven parameter. Ordinary physical Fresnel view dependence
is retained.

Native canaries F36/F181/F290, with F52 as a held-out view, are mandatory.
This candidate does not resolve the intake or absolute-camera discrepancies.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import struct


SCHEMA = 'V01_R12_CLEAN_FRONT_OPTICAL_SURFACES_V1'
STATUS = 'CANDIDATE_PENDING_NATIVE_F36_F181_F290_AND_HOLDOUT_F52'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_AUTHOR = 'Marcio Meireles / MMC Works'
SOURCE_URL = 'https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497'
SOURCE_COORDINATE_LIMIT_M = 0.000025
ASSET_PATH = Path(__file__).resolve().parents[1] / 'assets' / 'road-bmw-m3-e46.glb'

# These are native triangle IDs, not a mask painted onto a frame. Every
# selected native triangle and every source coordinate is checked again
# before assigning a new material. Other parts merged into each glTF mesh
# are explicitly outside the selection.
ROLE_SPECS = (
    {'role': 'fog_cover', 'mesh_index': 6, 'source_token': '/fog-light-cover_',
     'counts': (71, 109), 'face_range': (0, 109), 'material': 'fog_sheet',
     'expected_old_material_prefix': 'V01 opaque warm fog lamp disk'},
    {'role': 'fog_bulb_envelope', 'mesh_index': 22,
     'source_token': '/headlight-bulb-indicator_',
     'counts': (187, 334), 'face_range': (233, 334), 'material': 'fog_bulb',
     'expected_old_source_material': 'Headlamp_bulb'},
    {'role': 'inner_headlamp_reflector', 'mesh_index': 5,
     'source_token': '/fog-light-bg_', 'counts': (824, 572),
     'face_range': (330, 572), 'material': 'reflector',
     'expected_old_material_prefix': 'V01 clean dark headlamp bowls'},
    {'role': 'outer_headlamp_projector_surface', 'mesh_index': 7,
     'source_token': '/fog-light-frame_', 'counts': (1058, 1927),
     'face_range': (1145, 1415), 'material': 'reflector',
     'expected_old_material_prefix': 'V01 clean black chrome lamp frame'},
)

# The grey metallic value comes from the asset's Headlight_Metal material.
# Roughness and bulb radiance are bounded physical priors for a first native
# canary, not values measured from reference pixels or an appearance pass.
MATERIAL_SPEC = {
    'fog_sheet': {
        'model': 'Existing symmetric air / thin sheet / air Fresnel helper',
        'ior': 1.45, 'transmission_tint': (0.995, 0.993, 0.985, 1.0),
        'cover_emission_strength': 0.0,
    },
    'fog_bulb': {
        'base_color': (0.25, 0.21, 0.12, 1.0), 'metallic': 0.0,
        'roughness': 0.15, 'emission_color': (1.0, 0.80, 0.35, 1.0),
        'emission_strength': 5.0,
    },
    'reflector': {
        'base_color': (0.38, 0.38, 0.38, 1.0), 'metallic': 1.0,
        'roughness': 0.18, 'emission_strength': 0.0,
    },
}


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
                                    allow_nan=False).encode('utf-8')).hexdigest()


@lru_cache(maxsize=1)
def source_role_inventory():
    """Decode only the four locked source meshes; safe to call without bpy."""
    blob = ASSET_PATH.read_bytes()
    if hashlib.sha256(blob).hexdigest() != SOURCE_SHA256:
        raise RuntimeError('Front optics requires the locked licensed E46 asset')
    magic, version, length = struct.unpack_from('<III', blob)
    if magic != 0x46546C67 or version != 2 or length != len(blob):
        raise RuntimeError('Invalid locked glTF container')
    json_size, json_type = struct.unpack_from('<II', blob, 12)
    if json_type != 0x4E4F534A:
        raise RuntimeError('Missing glTF JSON chunk')
    gltf = json.loads(blob[20:20+json_size])
    binary_size, binary_type = struct.unpack_from('<II', blob, 20+json_size)
    if binary_type != 0x004E4942:
        raise RuntimeError('Missing glTF binary chunk')
    binary = memoryview(blob)[28+json_size:28+json_size+binary_size]

    def accessor(index):
        row = gltf['accessors'][index]
        view = gltf['bufferViews'][row['bufferView']]
        code, width = {5126: ('f', 4), 5125: ('I', 4), 5123: ('H', 2)}[
            row['componentType']]
        channels = {'SCALAR': 1, 'VEC3': 3}[row['type']]
        offset = view.get('byteOffset', 0)+row.get('byteOffset', 0)
        stride = view.get('byteStride', width*channels)
        return [struct.unpack_from('<'+code*channels, binary, offset+i*stride)
                for i in range(row['count'])]

    result = []
    for spec in ROLE_SPECS:
        primitive = gltf['meshes'][spec['mesh_index']]['primitives'][0]
        # glTF Y-up to the existing native Blender car coordinates.
        points = [(float(x), -float(z), float(y))
                  for x, y, z in accessor(primitive['attributes']['POSITION'])]
        flat = [int(row[0]) for row in accessor(primitive['indices'])]
        triangles = [tuple(flat[i:i+3]) for i in range(0, len(flat), 3)]
        if (len(points), len(triangles)) != spec['counts']:
            raise RuntimeError('Front optical source topology changed')
        first, stop = spec['face_range']
        ids = list(range(first, stop))
        chosen_vertices = sorted({i for fi in ids for i in triangles[fi]})
        chosen = [points[i] for i in chosen_vertices]
        bounds = [[min(point[k] for point in chosen) for k in range(3)],
                  [max(point[k] for point in chosen) for k in range(3)]]
        if any(len(set(triangles[fi])) != 3 for fi in ids):
            raise RuntimeError('Degenerate selected source triangle')
        if spec['role'].startswith('fog_'):
            if not (bounds[1][2] < .40 and bounds[1][1] < -1.90):
                raise RuntimeError('Fog selection contains an unrelated upper lamp')
        elif not (bounds[0][2] > .57 and bounds[1][2] < .70
                  and bounds[1][1] < -1.85):
            raise RuntimeError('Headlamp selection includes the rear tube or housing')
        result.append({**spec, 'points': points, 'triangles': triangles,
                       'face_ids': ids, 'selected_vertices': chosen_vertices,
                       'selected_bounds_car_m': bounds,
                       'selected_triangle_positions_sha256': _digest(
                           [[points[i] for i in triangles[fi]] for fi in ids])})
    return tuple(result)


def _plain(value):
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if hasattr(value, 'name'):
        return {'datablock': value.name, 'class': type(value).__name__}
    try:
        return [_plain(item) for item in value]
    except TypeError:
        return str(value)


def _node_graph_signature(tree):
    if tree is None:
        return None
    rows = []
    semantic_properties = (
        'operation', 'blend_type', 'data_type', 'interpolation', 'projection',
        'extension', 'distribution', 'subsurface_method', 'attribute_name',
        'from_instancer', 'clamp_factor', 'clamp_result', 'vector_type',
        'image', 'node_tree', 'sky_type', 'sun_elevation', 'sun_rotation',
        'sun_intensity', 'sun_disc', 'air_density', 'dust_density',
        'ozone_density', 'altitude', 'turbidity', 'ground_albedo',
    )
    for node in tree.nodes:
        properties = {}
        for key in semantic_properties:
            if hasattr(node, key):
                properties[key] = _plain(getattr(node, key))
        rows.append({'name': node.name, 'type': node.bl_idname,
                     'mute': bool(node.mute), 'properties': properties,
                     'inputs': [(socket.identifier,
                                 _plain(socket.default_value)
                                 if hasattr(socket, 'default_value') else None)
                                for socket in node.inputs]})
    links = sorted((link.from_node.name, link.from_socket.identifier,
                    link.to_node.name, link.to_socket.identifier)
                   for link in tree.links)
    return _digest({'nodes': sorted(rows, key=lambda row: row['name']), 'links': links})


def _mesh_invariant(mesh):
    from .body_normal_refinement import _mesh_fingerprints
    result = _mesh_fingerprints(mesh)
    result.pop('material_slots_and_assignments_sha256')
    result['corner_normals_sha256'] = hashlib.sha256(b''.join(
        struct.pack('<3f', *normal.vector) for normal in mesh.corner_normals)).hexdigest()
    result['sharp_edges_sha256'] = hashlib.sha256(bytes(
        int(edge.use_edge_sharp) for edge in mesh.edges)).hexdigest()
    return result


def _object_state(scene):
    return _digest(sorted((obj.name, obj.type, obj.data.name if obj.data else None,
                           obj.parent.name if obj.parent else None,
                           tuple(float(v) for row in obj.matrix_world for v in row),
                           bool(obj.hide_render), bool(obj.hide_viewport),
                           tuple((mod.name, mod.type, bool(mod.show_render),
                                  bool(mod.show_viewport)) for mod in obj.modifiers))
                          for obj in scene.objects))


def _scene_optical_state(scene):
    camera = scene.camera
    camera_state = None if camera is None else {
        'object': camera.name,
        'matrix': [float(v) for row in camera.matrix_world for v in row],
        'lens': float(camera.data.lens), 'sensor_fit': camera.data.sensor_fit,
        'sensor_width': float(camera.data.sensor_width),
        'sensor_height': float(camera.data.sensor_height),
        'shift': (float(camera.data.shift_x), float(camera.data.shift_y)),
        'clip': (float(camera.data.clip_start), float(camera.data.clip_end)),
    }
    lights = []
    for obj in scene.objects:
        if obj.type == 'LIGHT':
            lights.append({'object': obj.name, 'type': obj.data.type,
                           'energy': float(obj.data.energy),
                           'color': tuple(obj.data.color),
                           'angle': float(getattr(obj.data, 'angle', 0.)),
                           'graph': _node_graph_signature(obj.data.node_tree)})
    world = scene.world
    return _digest({'camera': camera_state, 'lights': lights,
                    'world': None if world is None else {
                        'name': world.name, 'color': tuple(world.color),
                        'graph': _node_graph_signature(world.node_tree)}})


def _new_materials():
    import bpy
    from .vehicle import _thin_glass, _set

    def make(name):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material['asset_license'] = 'CC-BY-4.0'
        material['source_author'] = SOURCE_AUTHOR
        material['source_url'] = SOURCE_URL
        material['source_asset_sha256'] = SOURCE_SHA256
        material['derivation'] = SCHEMA
        return material

    sheet = make('V01 R12 native fog cover clear thin sheet')
    _thin_glass(sheet, MATERIAL_SPEC['fog_sheet']['transmission_tint'])
    sheet['vehicle_component'] = 'fog_cover'
    sheet['no_emission_on_cover'] = True
    bulb = make('V01 R12 native fog bulb warm emission')
    reflector = make('V01 R12 native headlamp reflector metal')
    for material, key in ((bulb, 'fog_bulb'), (reflector, 'reflector')):
        spec = MATERIAL_SPEC[key]
        _set(material, 'Base Color', spec['base_color'], unlink=True)
        _set(material, 'Metallic', spec['metallic'], unlink=True)
        _set(material, 'Roughness', spec['roughness'], unlink=True)
        _set(material, 'Emission Strength', spec['emission_strength'], unlink=True)
        _set(material, 'Alpha', 1., unlink=True)
        _set(material, 'Transmission Weight', 0., unlink=True)
        if 'emission_color' in spec:
            _set(material, 'Emission Color', spec['emission_color'], unlink=True)
        material['vehicle_component'] = key
    bulb['emission_geometry'] = 'Existing licensed low fog-bulb envelopes only'
    reflector['base_color_provenance'] = 'Locked glTF Headlight_Metal baseColorFactor .38'
    reflector['roughness_provenance'] = 'Physical prior .18; native appearance validation pending'
    return {'fog_sheet': sheet, 'fog_bulb': bulb, 'reflector': reflector}


def refine_clean_front_optics(vehicle):
    """Material-only clean-state refinement after native build_vehicle.

    Root integration may run this after the existing front geometry helper.
    Dirty/repair vehicles are exact no-ops. The function has no frame or
    camera argument and supplies no alternate projection or geometry.
    """
    root = vehicle['root']
    state = root.get('vehicle_state')
    if state != 'clean':
        return {'schema': SCHEMA, 'state': state, 'status': 'SKIPPED_NON_CLEAN',
                'vehicle_mutated': False}
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Front optical refinement requires the locked E46 source')
    module_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    diagnostics = vehicle.setdefault('diagnostics', {})
    existing = diagnostics.get('clean_front_optical_refinement')
    if existing:
        if existing.get('module_sha256') != module_sha:
            raise RuntimeError('Rebuild before changing the clean optical candidate')
        return existing

    import bpy
    from .body_normal_refinement import _select_source_body, _mesh_fingerprints
    from .vehicle import refresh_vehicle_diagnostics, _source_material_name

    scene = bpy.context.scene
    scene_before = _object_state(scene)
    optics_before = _scene_optical_state(scene)
    original_materials = {material for obj in vehicle['objects']
                          if obj.type == 'MESH' for material in obj.data.materials
                          if material is not None}
    graphs_before = {material: _node_graph_signature(material.node_tree)
                     for material in original_materials}
    body, _ = _select_source_body(vehicle['objects'])
    body_before = _mesh_fingerprints(body.data)
    prepared = []
    for source in source_role_inventory():
        matches = [obj for obj in vehicle['objects'] if obj.type == 'MESH'
                   and source['source_token'] in obj.get('sourcePart', '')]
        if len(matches) != 1:
            raise RuntimeError('Missing or ambiguous native optical part: '+source['role'])
        obj = matches[0]
        mesh = obj.data
        if (len(mesh.vertices), len(mesh.polygons)) != source['counts']:
            raise RuntimeError('Native optical topology differs from the locked source: '+source['role'])
        if obj.modifiers:
            raise RuntimeError('Optical material-only scope has an unaudited mesh modifier')
        to_car = root.matrix_world.inverted() @ obj.matrix_world
        maximum = max(math.dist(tuple(to_car @ vertex.co), expected)
                      for vertex, expected in zip(mesh.vertices, source['points']))
        if maximum > SOURCE_COORDINATE_LIMIT_M:
            raise RuntimeError('Native optical source moved: '+source['role'])
        if any(tuple(poly.vertices) != expected
               for poly, expected in zip(mesh.polygons, source['triangles'])):
            raise RuntimeError('Native optical triangle identity changed: '+source['role'])
        for fi in source['face_ids']:
            old = mesh.materials[mesh.polygons[fi].material_index]
            if old is None:
                raise RuntimeError('Selected native optical face has no original material')
            prefix = source.get('expected_old_material_prefix')
            original = source.get('expected_old_source_material')
            if ((prefix and not old.name.startswith(prefix)) or
                    (original and _source_material_name(old) != original)):
                raise RuntimeError('Native optical material role changed before refinement: '+source['role'])
        prepared.append({'source': source, 'obj': obj,
                         'before': _mesh_invariant(mesh),
                         'slots': tuple(mesh.materials),
                         'assignments': tuple(poly.material_index for poly in mesh.polygons),
                         'source_error_m': maximum})

    materials = _new_materials()
    records = []
    for row in prepared:
        source, obj = row['source'], row['obj']
        mesh = obj.data
        material = materials[source['material']]
        slot = len(mesh.materials)
        mesh.materials.append(material)
        selected = set(source['face_ids'])
        for fi in selected:
            mesh.polygons[fi].material_index = slot
        mesh.update()
        after = _mesh_invariant(mesh)
        if after != row['before']:
            raise RuntimeError('Optical shading changed native geometry/UV/normals')
        if tuple(mesh.materials)[:slot] != row['slots']:
            raise RuntimeError('Optical shading replaced an original material slot')
        if any(poly.material_index != (slot if fi in selected else row['assignments'][fi])
               for fi, poly in enumerate(mesh.polygons)):
            raise RuntimeError('Optical shading escaped its exact native face scope')
        old_counts = {}
        for fi in selected:
            old = row['slots'][row['assignments'][fi]]
            name = old.name if old is not None else '<empty>'
            old_counts[name] = old_counts.get(name, 0)+1
        record = {'role': source['role'], 'native_object': obj.name,
                  'source_mesh_index': source['mesh_index'],
                  'source_part': obj.get('sourcePart', ''),
                  'source_counts': list(source['counts']),
                  'selected_native_face_count': len(selected),
                  'selected_native_face_range_half_open': list(source['face_range']),
                  'source_coordinate_max_error_m': row['source_error_m'],
                  'selected_bounds_car_m': source['selected_bounds_car_m'],
                  'selected_triangle_positions_sha256': source['selected_triangle_positions_sha256'],
                  'before_material_face_counts': old_counts,
                  'new_material': material.name,
                  'new_material_graph_sha256': _node_graph_signature(material.node_tree),
                  'geometry_uv_normals_and_smoothing_preserved': True,
                  'native_geometry_fingerprints': after,
                  'unselected_faces_and_original_material_slots_preserved': True}
        obj['clean_front_optical_surface_json'] = json.dumps(record, sort_keys=True)
        records.append(record)

    if _mesh_fingerprints(body.data) != body_before:
        raise RuntimeError('Front optics changed the painted source body')
    if any(_node_graph_signature(material.node_tree) != signature
           for material, signature in graphs_before.items()):
        raise RuntimeError('Front optics changed an existing material graph')
    if _object_state(scene) != scene_before or _scene_optical_state(scene) != optics_before:
        raise RuntimeError('Front optics changed a transform, object, camera, light or world')
    # refresh_vehicle_diagnostics updates wheel records, not the builder's
    # earlier optical-material snapshot. Preserve that history but make its
    # timing explicit, and publish the current native assignments separately.
    effective_counts = {}
    for row in prepared:
        obj = row['obj']
        for poly in obj.data.polygons:
            material = obj.data.materials[poly.material_index]
            key = obj.name+':'+(material.name if material else '<empty>')
            effective_counts[key] = effective_counts.get(key, 0)+1
    legacy = diagnostics.get('clean_front_optics')
    if isinstance(legacy, dict):
        legacy['material_snapshot_status'] = 'HISTORICAL_BEFORE_R12_OPTICAL_SURFACE_REFINEMENT'
        legacy['material_snapshot_superseded_by'] = 'clean_front_optical_refinement'
        legacy['source_surface_material_faces_are_historical'] = True
        legacy['fog_disk_alpha_is_historical_build_value'] = True
        legacy['effective_fog_cover_model'] = 'Symmetric non-emitting thin sheet over native fog bulb'
        legacy['effective_fog_cover_material'] = materials['fog_sheet'].name
        legacy['geometry_and_source_aligned_halo_records_remain_current'] = True
    sheet = materials['fog_sheet']
    sheet_record = {
        'material': sheet.name, 'optical_model': sheet.get('optical_model'),
        'front_ior': sheet.get('thin_sheet_front_ior'),
        'back_ior': sheet.get('thin_sheet_back_ior'),
        'backface_compensation': sheet.get('fresnel_backface_compensation'),
        'vehicle_component': 'fog_cover', 'recorded_by': SCHEMA,
        'positions_and_cameras_preserved': True,
        'tint_and_roughness_are_new_candidate_recipe': True,
        'cover_emission_strength': 0.,
    }
    sheets = diagnostics.setdefault('thin_sheet_fresnel', [])
    if any(row.get('material') == sheet.name for row in sheets):
        raise RuntimeError('Duplicate new fog-sheet material receipt')
    sheets.append(sheet_record)
    record = {'schema': SCHEMA, 'status': STATUS, 'state': state,
              'module_sha256': module_sha, 'source_asset_sha256': SOURCE_SHA256,
              'source_author': SOURCE_AUTHOR, 'source_license': 'CC-BY-4.0',
              'source_url': SOURCE_URL,
              'material_spec': MATERIAL_SPEC, 'roles': records,
              'effective_native_material_face_counts_on_four_scoped_meshes': effective_counts,
              'effective_fog_cover_model': sheet_record,
              'legacy_optical_material_snapshot_marked_historical': isinstance(legacy, dict),
              'thin_sheet_fresnel_inventory_updated': True,
              'new_materials': len(materials), 'new_objects': 0, 'new_lights': 0,
              'geometry_changed': False,
              'parameter_drivers_from_frame_or_camera': False,
              'ordinary_physical_fresnel_view_dependence_retained': True,
              'native_positions_topology_uv_normals_unchanged': True,
              'existing_material_graphs_unchanged': True,
              'body_paint_mesh_and_assignments_unchanged': True,
              'object_transforms_camera_sun_and_world_unchanged': True,
              'source_fog_reflector_faces_0_to_169_unchanged': True,
              'upper_indicator_and_headlamp_bulb_faces_0_to_232_unchanged': True,
              'headlamp_cover_and_source_aligned_halos_unchanged': True,
              'native_guard_status': 'PASSED_IN_THIS_NATIVE_BUILD',
              'visual_pass': False, 'motion_pass': False,
              'required_native_canaries': [36, 181, 290], 'held_out_view': 52,
              'limitations': [
                  'Reference bright fog core is not a verified physical lens outline.',
                  'Fog bulb radiance and reflector roughness need actual native review.',
                  'Existing transparent thin-sheet approximation is reused; no thick-lens refraction is claimed.',
                  'Intake, splitter and absolute camera residuals remain open.',
              ]}
    diagnostics['clean_front_optical_refinement'] = record
    root['clean_front_optical_refinement_json'] = json.dumps(record, sort_keys=True)
    refresh_vehicle_diagnostics(vehicle)
    return record
