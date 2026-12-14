"""R12 dirty-only primer/abrasion and unlit physical optic materials.

Call after refine_dirty_paint(vehicle), before rendering.  Source positions,
normals, topology, UVs, transforms, camera, illumination and exposure remain
unchanged.  Clean and bare-metal/repair vehicles return before any mutation.
The missing lower-corner trim and asymmetric panel displacement are separate
geometry defects and are deliberately not disguised by this material patch.

Source F195/F210/F217 and garage F226 support pale worn paint, readable silver
kidney bars, intact main-lamp lenses, unlit gray projectors and an empty fog
recess. Material parameters are a physically plausible candidate, not the
original author's recovered shader. Native195/210/226 is the first visual gate.
"""
from __future__ import annotations

from array import array
import hashlib
import json
from pathlib import Path


REVISION = 'V01_R13_DIRTY_MATERIAL_HIERARCHY_R01'
OPTICS_REVISION = 'V01_R12_DIRTY_MATERIALS_R02_BINDING'
STATUS = 'CANDIDATE_PENDING_NATIVE_F195_F210_F226_AND_MOTION_QA'
SOURCE_ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
DATA_SHA = '59b1e69095b3162bfbe4056df2fc33eeac28c68dcca81698cc92eab2a69f4c39'
BASE_REVISION = 'V01_DIRTY_PAINT_REGIONAL_SCRAPES_R03'
PARAMETERS = {
    'population_remap': [.45, .62],
    'fragments_thresholds': [.55, .615],
    'fragments_multiplier': .75,
    'lengthwise_scuff_thresholds': [.58, .65],
    'cross_scuff_thresholds': [.605, .68],
    'wear_colour_linear': [.39, .35, .29, 1.],
    'gray_primer_colour_linear': [.24, .245, .225, 1.],
    'core_gray_mix_maximum': .28,
    'artificial_view_coverage_multiplier': [1., 1.],
    'layer_order': ['surviving_red', 'thin_dust', 'lower_grime',
                    'pale_runoff', 'exposed_abrasion', 'hood_core', 'gray_scrape_band'],
    'r13_reason': 'Actual W F195/F210/F226 over-cover red with pale fine fragments. Restore sparse regional wear while keeping the fixed hood regions, view-independent coverage, source winding and optics.',
    'unchanged': ['red substrate', 'dust/runoff fields', 'all metre noise frequencies',
                  'authored hood-region boundaries', 'BRDF exposure/roughness/coat formulas',
                  'bump amplitude', 'outer headlamp thin-sheet Fresnel', 'all emission remains zero'],
}
OPTICS = {
    'kidney_bars': {'base': [.42, .43, .41, 1.], 'metallic': .80, 'roughness': .34,
                   'interpretation': 'weathered silver metal slats; original grille lattice retained'},
    'pale_main_backing': {'base': [.48, .49, .46, 1.], 'metallic': .05, 'roughness': .46,
                         'interpretation': 'pale painted backing behind the intact main lens'},
    'aged_main_reflector': {'base': [.40, .42, .42, 1.], 'metallic': .72, 'roughness': .34,
                           'interpretation': 'aged reflector metal; inherited zero-roughness mirror removed'},
    'aged_main_projector_frame': {'base': [.22, .24, .24, 1.], 'metallic': .65, 'roughness': .30,
                                 'interpretation': 'gray metal projector frame'},
    'aged_main_inner_frame': {'base': [.32, .34, .34, 1.], 'metallic': .65, 'roughness': .34,
                             'interpretation': 'weathered silver internal frame'},
    'unlit_neutral_annuli': {'base': [.31, .32, .30, 1.], 'metallic': 0., 'roughness': .55,
                           'interpretation': 'unlit neutral gray annuli, no amber emissive appearance'},
    'empty_fog_housing': {'base': [.006, .007, .006, 1.], 'metallic': 0., 'roughness': .88,
                         'interpretation': 'retained native hollow fog housing, dull dark interior'},
    'absent_fog_cover': {'transparent': True,
                         'interpretation': 'removed cover via all-ray transparent surface; no opaque lens cap'},
    'absent_fog_bulb': {'transparent': True,
                        'interpretation': 'removed fog bulb only; merged main bulb faces preserved'},
}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _flat(collection, field, code, width):
    values = array(code, [0])*(len(collection)*width)
    collection.foreach_get(field, values)
    return values.tobytes()


def _geometry_proof(mesh):
    return {
        'vertices': len(mesh.vertices), 'faces': len(mesh.polygons), 'loops': len(mesh.loops),
        'positions_sha256': _sha(_flat(mesh.vertices, 'co', 'f', 3)),
        'topology_sha256': _sha(_flat(mesh.loops, 'vertex_index', 'i', 1)),
        'face_sizes_sha256': _sha(_flat(mesh.polygons, 'loop_total', 'i', 1)),
        'corner_normals_sha256': _sha(_flat(mesh.corner_normals, 'vector', 'f', 3)),
        'uv_layers': {layer.name: _sha(_flat(layer.data, 'uv', 'f', 2)) for layer in mesh.uv_layers},
        'smooth_flags_sha256': _sha(bytes(int(p.use_smooth) for p in mesh.polygons)),
    }


def _simple(value):
    if isinstance(value, (str, bool, int, float)) or value is None:
        return value
    if hasattr(value, 'name_full'):
        return {'data_block': value.name_full}
    try:
        return [_simple(v) for v in value]
    except TypeError:
        return str(value)


def _material_proof(material):
    tree = material.node_tree
    nodes = []
    if tree:
        for node in tree.nodes:
            nodes.append({'name': node.name, 'type': node.bl_idname,
                'inputs': [(s.identifier, _simple(s.default_value)) for s in node.inputs if hasattr(s, 'default_value')],
                'operation': getattr(node, 'operation', None),
                'blend_type': getattr(node, 'blend_type', None),
                'image': getattr(getattr(node, 'image', None), 'name_full', None),
                'object': getattr(getattr(node, 'object', None), 'name_full', None)})
        links = sorted((l.from_node.name, l.from_socket.identifier,
                        l.to_node.name, l.to_socket.identifier) for l in tree.links)
    else:
        links = []
    return _sha(json.dumps({'nodes': nodes, 'links': links,
        'diffuse_color': list(material.diffuse_color), 'use_nodes': material.use_nodes},
        sort_keys=True, separators=(',', ':')).encode())


def _socket(node, name):
    socket = node.inputs.get(name)
    if socket is None:
        raise RuntimeError('Pinned Blender 4.3.2 input missing: '+node.name+'/'+name)
    return socket


def _node(tree, name, kind):
    node = tree.nodes.get(name)
    if node is None or node.bl_idname != kind:
        raise RuntimeError('Expected R03 node missing or changed: '+name)
    return node


def _relink(tree, output, input_socket):
    for link in list(input_socket.links):
        tree.links.remove(link)
    tree.links.new(output, input_socket)


def _paint_copy(source):
    if source.get('dirty_paint_refinement_revision') != BASE_REVISION:
        raise RuntimeError('R12 dirty material must follow the exact R03 paint graph')
    material = source.copy()
    material.name = 'V01_R12_DIRTY_PRIMER_' + source.name
    tree = material.node_tree
    changes = []
    def set_input(name, kind, socket, value):
        node = _node(tree, name, kind)
        target = node.inputs[socket] if isinstance(socket, int) else _socket(node, socket)
        if target.is_linked:
            raise RuntimeError('Unexpected linked candidate parameter: '+name+'/'+str(socket))
        before = _simple(target.default_value)
        target.default_value = value
        changes.append({'node': name, 'socket': socket, 'before': before, 'after': _simple(target.default_value)})
    def range_input(name, low, high):
        set_input(name, 'ShaderNodeMapRange', 'From Min', low)
        set_input(name, 'ShaderNodeMapRange', 'From Max', high)
    range_input('Unequal mark density, not a full-surface pale layer', *PARAMETERS['population_remap'])
    range_input('Sparse fragments with true zero-wear paint regions', *PARAMETERS['fragments_thresholds'])
    set_input('Reduce repeated bright flecks between observed scrape regions', 'ShaderNodeMath', 1,
              PARAMETERS['fragments_multiplier'])
    range_input('Sparse broken lengthwise marks', *PARAMETERS['lengthwise_scuff_thresholds'])
    range_input('Sparse second nonparallel scuff family', *PARAMETERS['cross_scuff_thresholds'])
    set_input('Sparse muted abrasion over surviving red', 'ShaderNodeMixRGB', 2, PARAMETERS['wear_colour_linear'])
    set_input('Gray scrape structure inside the pale area', 'ShaderNodeMapRange', 'To Max', PARAMETERS['core_gray_mix_maximum'])
    set_input('Pale layer broken by gray primer streaks', 'ShaderNodeMixRGB', 2, PARAMETERS['gray_primer_colour_linear'])
    set_input('Asymmetric gray abrasion band near the hood edge', 'ShaderNodeMixRGB', 2, PARAMETERS['gray_primer_colour_linear'])
    for socket,value in zip(('To Min','To Max'), PARAMETERS['artificial_view_coverage_multiplier']):
        set_input('Low views retain more visible red beneath dust', 'ShaderNodeMapRange', socket, value)
    # The previous graph put a brown grime veil after pale exposed abrasion.
    # A scrape through that film now exposes the pale material underneath it.
    dust = _node(tree, 'Dust over retained red, not white paint', 'ShaderNodeMixRGB')
    grime = _node(tree, 'Muted dirty lower bumper without changing geometry', 'ShaderNodeMixRGB')
    runoff = _node(tree, 'Pale narrow runoff with clear red intervals', 'ShaderNodeMixRGB')
    wear = _node(tree, 'Sparse muted abrasion over surviving red', 'ShaderNodeMixRGB')
    core = _node(tree, 'Observed pale core with internal scrape structure', 'ShaderNodeMixRGB')
    _relink(tree, dust.outputs['Color'], grime.inputs[1])
    _relink(tree, grime.outputs['Color'], runoff.inputs[1])
    _relink(tree, wear.outputs['Color'], core.inputs[1])
    # Keep every existing field frequency and every region in vehicle metres.
    material['dirty_state_material_revision'] = REVISION
    material['dirty_state_material_scope'] = 'dirty only; copied R03 graph; material coverage is view independent'
    return material, changes


def _optic_copy(source, role):
    material = source.copy()
    material.name = 'V01_R12_DIRTY_' + role.upper()
    material.use_nodes = True
    tree = material.node_tree
    values = OPTICS[role]
    if values.get('transparent'):
        tree.nodes.clear()
        shader = tree.nodes.new('ShaderNodeBsdfTransparent')
        shader.inputs['Color'].default_value = (1.,1.,1.,1.)
        out = tree.nodes.new('ShaderNodeOutputMaterial')
        tree.links.new(shader.outputs['BSDF'], out.inputs['Surface'])
    else:
        candidates = [node for node in tree.nodes if node.bl_idname == 'ShaderNodeBsdfPrincipled']
        if len(candidates) != 1:
            raise RuntimeError('Native dirty-optic source must have one known Principled shader')
        shader = candidates[0]
        for name,value in {'Base Color':values['base'], 'Metallic':values['metallic'],
                'Roughness':values['roughness'], 'Coat Weight':0., 'Emission Strength':0.,
                'Transmission Weight':0., 'Alpha':1.}.items():
            socket = _socket(shader, name)
            for link in list(socket.links):
                tree.links.remove(link)
            socket.default_value = value
        material.diffuse_color = values['base']
    # R13 changes body wear only. Preserve the exact optic revision consumed
    # by the already verified kidney-winding save/reopen contract.
    material['dirty_state_material_revision'] = OPTICS_REVISION
    material['dirty_optic_role'] = role
    material['dirty_optic_inference'] = values['interpretation']
    material['emission_enabled'] = False
    return material


def _optics(vehicle, data, original_materials, contracts):
    from .dirty_source_binding import bind_mesh_triangles
    records = []
    for row in data['objects']:
        objects = [obj for obj in vehicle.get('objects', ()) if obj.type == 'MESH'
                   and obj.get('sourcePart') == row['source_part']]
        if len(objects) != 1:
            raise RuntimeError('Expected exactly one native dirty-optic source: '+row['source_part'])
        obj = objects[0]
        before = _geometry_proof(obj.data)
        if (before['vertices'], before['faces'], before['loops']) != (row['vertices'], row['native_triangles'], row['native_loops']):
            raise RuntimeError('Dirty-optic source vertex/triangle/loop count changed')
        raw_to_native,binding_proof=bind_mesh_triangles(obj.data,contracts[row['source_part']])
        previous = [p.material_index for p in obj.data.polygons]
        old_slots = [slot.material for slot in obj.material_slots]
        selected = set()
        copies = []
        # A mesh may have another scene instance. Face material indices need
        # private ownership; copying the datablock must preserve every value.
        copied_mesh = obj.data.users > 1
        if copied_mesh:
            obj.data = obj.data.copy()
            if _geometry_proof(obj.data) != before:
                raise RuntimeError('Private material-face ownership changed native geometry')
        for role,selection in row['roles'].items():
            raw_faces = selection['faces']
            faces = [raw_to_native[i] for i in raw_faces]
            if len(set(faces)) != len(raw_faces):
                raise RuntimeError('Dirty-optic selected source role contains an unreviewed duplicate')
            if not faces or selected.intersection(faces):
                raise RuntimeError('Overlapping or empty dirty-optic physical roles')
            selected.update(faces)
            source_indices = {previous[index] for index in faces}
            if len(source_indices) != 1:
                raise RuntimeError('Dirty-optic island acquired multiple unexpected source materials')
            source = old_slots[next(iter(source_indices))]
            if source is None:
                raise RuntimeError('Dirty-optic source material absent')
            original_materials.setdefault(source, _material_proof(source))
            copy = _optic_copy(source, role)
            slot = len(obj.data.materials)
            obj.data.materials.append(copy)
            obj.material_slots[slot].link = 'OBJECT'
            obj.material_slots[slot].material = copy
            for index in faces:
                obj.data.polygons[index].material_index = slot
            copies.append({'role':role,'faces':len(faces),'source_material':source.name,
                           'replacement_material':copy.name,'parameters':OPTICS[role],
                           'source_raw_face_ids_sha256':_sha(array('i',raw_faces).tobytes()),
                           'bound_native_face_ids_sha256':_sha(array('i',faces).tobytes())})
        after = _geometry_proof(obj.data)
        if after != before:
            raise RuntimeError('Dirty optic material assignment changed source geometry/normal/UV data')
        if any(p.material_index != previous[p.index] for p in obj.data.polygons if p.index not in selected):
            raise RuntimeError('Dirty optic patch changed an unselected main/fender/cowl face')
        if any(slot.material != old_slots[i] for i,slot in enumerate(obj.material_slots) if i < len(old_slots)):
            raise RuntimeError('Dirty optic patch changed an original material slot')
        records.append({'object':obj.name,'source_part':row['source_part'],'geometry_proof':after,
                        'private_mesh_copy':copied_mesh,'unchanged_faces':len(previous)-len(selected),
                        'selected_faces':len(selected),'material_assignments':copies,
                        'complete_source_triangle_binding':binding_proof})
    return records


def refine_dirty_state_materials(vehicle):
    """Return a native receipt; early return makes clean/repair an exact no-op."""
    root = vehicle['root']
    state = root.get('vehicle_state')
    if state != 'dirty':
        return {'applied':False,'revision':REVISION,'state':state,'reason':'Only dirty materials are in scope'}
    previous = root.get('dirty_state_material_r12_json')
    if previous:
        receipt = json.loads(previous)
        if receipt.get('revision') == REVISION:
            return receipt
        raise RuntimeError('A different dirty-state material candidate is already attached')
    if vehicle.get('source_sha256') != SOURCE_ASSET_SHA:
        raise RuntimeError('Dirty-state material source asset mismatch')
    if any(abs(float(v)-1.) > 1e-6 for v in root.scale):
        raise RuntimeError('Dirty material metre coordinates require unchanged unit root scale')
    path = Path(__file__).with_name('dirty_state_material_data.json')
    raw = path.read_bytes()
    if _sha(raw) != DATA_SHA:
        raise RuntimeError('Dirty physical optic selection manifest changed')
    data = json.loads(raw)
    if data['source_asset_sha256'] != SOURCE_ASSET_SHA:
        raise RuntimeError('Dirty-optic source manifest does not match the imported car')
    from .dirty_source_binding import source_mesh_contracts, bind_mesh_triangles
    body_data=data['paint_body_contract']
    contracts=source_mesh_contracts([row['source_part'] for row in data['objects']]+[body_data['source_part']])
    for row in data['objects']:
        contract=contracts[row['source_part']]
        if (contract['vertices'],contract['raw_triangles'],contract['native_triangles']) != (row['vertices'],row['triangles'],row['native_triangles']):
            raise RuntimeError('Dirty optic raw/native source contract differs from its pinned manifest')
        if contract['raw_topology_i32_sha256']!=row['topology_i32_sha256'] or contract['unique_topology_sha256']!=row['unique_source_topology_sha256'] or contract['duplicates']!=row['source_duplicate_pairs']:
            raise RuntimeError('Dirty optic exact source topology/duplicate identities changed')
    body_contract=contracts[body_data['source_part']]
    if (body_contract['vertices'],body_contract['raw_triangles'],body_contract['native_triangles'])!=(5889,8117,8117) or body_contract['duplicates'] or body_contract['unique_topology_sha256']!=body_data['unique_source_topology_sha256']:
        raise RuntimeError('Dirty body complete unique source topology changed')
    root_pose = tuple(float(v) for row in root.matrix_world for v in row)
    objects = [obj for obj in vehicle.get('objects', ()) if obj.type == 'MESH']
    transforms = {obj.name: tuple(float(v) for row in obj.matrix_world for v in row) for obj in objects}
    visibility = {obj.name: (obj.hide_render, obj.hide_viewport) for obj in objects}
    original_materials = {}
    paint_records = []
    for obj in objects:
        for index,slot in enumerate(obj.material_slots):
            source = slot.material
            if source is None or source.get('dirty_paint_refinement_revision') != BASE_REVISION:
                continue
            before = _geometry_proof(obj.data)
            if (before['vertices'],before['faces'],before['loops']) != (5889,8117,24351):
                raise RuntimeError('Dirty body native source counts changed before material refinement')
            if obj.get('sourcePart')!=body_data['source_part']:
                raise RuntimeError('Dirty body source identity differs from the locked painted shell')
            _,body_binding=bind_mesh_triangles(obj.data,body_contract)
            original_materials.setdefault(source, _material_proof(source))
            copy,changes = _paint_copy(source)
            obj.material_slots[index].link = 'OBJECT'
            obj.material_slots[index].material = copy
            after = _geometry_proof(obj.data)
            if before != after:
                raise RuntimeError('Dirty paint material copy changed native geometry/normal/UV data')
            paint_records.append({'object':obj.name,'slot':index,'original_material':source.name,
                                  'replacement_material':copy.name,'geometry_proof':after,'changes':changes,
                                  'complete_source_triangle_binding':body_binding})
    if len(paint_records) != 1:
        raise RuntimeError('Expected exactly one native E46 dirty body-paint object slot')
    optic_records = _optics(vehicle, data, original_materials,contracts)
    if any(_material_proof(mat) != proof for mat,proof in original_materials.items()):
        raise RuntimeError('Dirty material copy modified an original shared material graph')
    if tuple(float(v) for row in root.matrix_world for v in row) != root_pose:
        raise RuntimeError('Dirty material refinement changed the car root pose')
    if any(tuple(float(v) for row in obj.matrix_world for v in row) != transforms[obj.name] for obj in objects):
        raise RuntimeError('Dirty material refinement changed a source object transform')
    if any((obj.hide_render,obj.hide_viewport) != visibility[obj.name] for obj in objects):
        raise RuntimeError('Dirty material refinement changed a source visibility flag')
    receipt = {'applied':True,'revision':REVISION,'optics_revision':OPTICS_REVISION,'status':STATUS,'state':state,
        'source_asset_sha256':SOURCE_ASSET_SHA,'selection_manifest_sha256':DATA_SHA,
        'binding_revision':data['binding_revision'],
        'source_reference_frames':[195,210,217,226],'required_canaries':[195,210,226],
        'parameters':PARAMETERS,'paint':paint_records,'optics':optic_records,
        'original_material_graphs_unchanged':{m.name:proof for m,proof in original_materials.items()},
        'positions_topology_uv_normals_transforms_unchanged':True,
        'existing_visibility_flags_unchanged':True,'new_geometry_objects':0,
        'fog_surface_removal':'All-ray transparent copies on109 cover+101 bulb triangles; native hollow housing remains',
        'known_unresolved':['asymmetric hood/bumper damage field','missing lower-corner trim geometry',
                            'kidney bar source winding under separate audit; not corrected here'],
        'clean_repair_world_camera_exposure_changed':False,'reference_pixels_used':False,
        'visual_pass':False}
    root['dirty_state_material_r12_json'] = json.dumps(receipt,sort_keys=True)
    vehicle.setdefault('diagnostics',{})['dirty_state_material_r12'] = receipt
    return receipt
