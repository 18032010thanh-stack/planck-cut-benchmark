"""Dirty-only E46 paint: red gaps, sparse abrasion and a located hood film.

Observed source F195/F210/F225 contains broken pale flecks, short scuffs,
vertical door weathering, a dusty hood and surviving red paint. The preceding
2.7/m colour mask produced broad cream islands; actual C fine-grain paint then
still tinted almost every panel because several soft masks accumulated. R02
preserves true zero-wear regions, separates narrow vertical runoff, and fits
the particular pale hood area to source210 rays on the existing licensed hood.
The source hood is less pale in low views195/225, so its bounded directional
film is an appearance hypothesis, not a claim about the author's material.
Only copied dirty paint materials change; mesh, UV, normals, clean/repair
paint, glass, existing damage and physical scene lighting are untouched.

All texture coordinates are the existing unit-scale vehicle root, in metres.
No image, reference pixels, camera projection or new asset is used. Build and
render this candidate only on GitHub; import/compile locally is not visual QA.
"""
from __future__ import annotations

from array import array
import hashlib
import json
import math


REVISION = 'V01_DIRTY_PAINT_RED_GAPS_LOCAL_HOOD_R02'
STATUS = 'CANDIDATE_PENDING_GITHUB_F195_F210_F225_VISUAL_QA'
SOURCE_FRAMES = (195, 210, 225)
PARAMETERS = {
    'coordinate_space': 'unit-scale vehicle root; metres; nose -Y, up +Z',
    'base_red_linear': [[.28, .0045, .004], [.49, .014, .008]],
    'dust_colour_linear': [.39, .335, .255],
    'exposed_wear_colour_linear': [.50, .42, .30],
    'runoff_colour_linear': [.46, .39, .28],
    'hood_core_colour_linear': [.52, .34, .24],
    'coarse_density_frequency_per_m': 5.5,
    'chip_cluster_frequency_per_m': 28.,
    'fine_abrasion_frequency_per_m': 135.,
    'lengthwise_scuff_frequencies_per_m': [115., 14., 155.],
    'cross_scuff_frequencies_per_m': [185., 34., 155.],
    'cross_scuff_xy_rotation_degrees': 32.,
    'runoff_frequencies_per_m': [65., 42., 2.6],
    'lower_body_weight_z_m': [.24, .89],
    'hood_dust_center_m': [0., -1.43, .93],
    'hood_dust_inverse_radii_per_m': [1.35, 1.35, 5.0],
    'background_dust_weights': {'residual':.018,'wide_hood':.04,'lower_body':.055},
    'abrasion_field_thresholds': [.565,.615],
    'lower_body_abrasion_field_bias': .055,
    'lengthwise_scuff_thresholds': [.59,.65],
    'cross_scuff_thresholds': [.61,.67],
    'runoff_thresholds': [.59,.65],
    'hood_core_center_xy_m': [-.06492553,-1.47444074],
    'hood_core_radii_xy_m': [.27997009,.36570403],
    'hood_core_yaw_degrees':25.05765286,
    'hood_core_distance_falloff':[.85,1.02],
    'hood_core_surface_height_gate_m':[.78,.86],
    'hood_core_incidence_remap': {'absolute_normal_dot_incoming':[.10,.30],
                                 'film_strength':[.40,1.]},
    'hood_core_directional_cause':'Inferred dust/reflection combination; one material in all three shots, no frame switch',
    'bump_distance_m': .00010,
    'bump_strength': .16,
    'scale_note': 'Frequencies describe field cells, not a measured original texture or exact scratch widths.',
}


def _mesh_fingerprint(mesh):
    """Native runtime proof that positions/topology/UVs remain unchanged."""
    geometry = hashlib.sha256()
    positions = array('f', [0.]) * (len(mesh.vertices) * 3)
    mesh.vertices.foreach_get('co', positions)
    geometry.update(positions.tobytes())
    corners = array('i', [0]) * len(mesh.loops)
    mesh.loops.foreach_get('vertex_index', corners)
    geometry.update(corners.tobytes())
    sizes = array('i', [0]) * len(mesh.polygons)
    mesh.polygons.foreach_get('loop_total', sizes)
    geometry.update(sizes.tobytes())
    uv = hashlib.sha256()
    for layer in mesh.uv_layers:
        uv.update(layer.name.encode('utf8'))
        values = array('f', [0.]) * (len(layer.data) * 2)
        layer.data.foreach_get('uv', values)
        uv.update(values.tobytes())
    return {'geometry_sha256': geometry.hexdigest(), 'uv_sha256': uv.hexdigest(),
            'vertices': len(mesh.vertices), 'faces': len(mesh.polygons),
            'uv_layers': len(mesh.uv_layers)}


class _Graph:
    def __init__(self, material, root):
        material.use_nodes = True
        self.nodes = material.node_tree.nodes
        self.links = material.node_tree.links
        self.nodes.clear()
        tex = self.node('ShaderNodeTexCoord', 'Vehicle-local metre coordinates')
        tex.object = root
        self.coordinates = tex.outputs['Object']

    def node(self, kind, name):
        node = self.nodes.new(kind)
        node.name = name
        node.label = name
        return node

    def connect(self, value, socket):
        if isinstance(value, (float, int, tuple, list)):
            socket.default_value = value
        else:
            self.links.new(value, socket)

    def math(self, operation, a, b, name):
        node = self.node('ShaderNodeMath', name)
        node.operation = operation
        self.connect(a, node.inputs[0])
        self.connect(b, node.inputs[1])
        return node.outputs[0]

    def remap(self, value, low, high, start, end, name):
        node = self.node('ShaderNodeMapRange', name)
        node.clamp = True
        node.interpolation_type = 'SMOOTHSTEP'
        self.connect(value, node.inputs['Value'])
        for key, number in [('From Min', low), ('From Max', high),
                            ('To Min', start), ('To Max', end)]:
            node.inputs[key].default_value = number
        return node.outputs['Result']

    def vector(self, operation, a, b, name):
        node = self.node('ShaderNodeVectorMath', name)
        node.operation = operation
        self.connect(a, node.inputs[0])
        self.connect(b, node.inputs[1])
        return node.outputs['Value' if operation in {'LENGTH', 'DOT_PRODUCT'} else 'Vector']

    def noise(self, name, frequencies, detail=2., coordinates=None):
        vector = self.vector('MULTIPLY', self.coordinates if coordinates is None else coordinates,
                             frequencies, name + ' metre frequencies')
        node = self.node('ShaderNodeTexNoise', name)
        node.noise_dimensions = '3D'
        node.noise_type = 'FBM'
        node.normalize = True
        node.inputs['Scale'].default_value = 1.
        node.inputs['Detail'].default_value = detail
        node.inputs['Roughness'].default_value = .68
        node.inputs['Lacunarity'].default_value = 2.
        node.inputs['Distortion'].default_value = 0.
        self.links.new(vector, node.inputs['Vector'])
        return node.outputs['Fac']

    def mix(self, factor, a, b, name):
        node = self.node('ShaderNodeMixRGB', name)
        node.blend_type = 'MIX'
        self.connect(factor, node.inputs[0])
        self.connect(a, node.inputs[1])
        self.connect(b, node.inputs[2])
        return node.outputs['Color']


def _build_material(material, root):
    g = _Graph(material, root)
    add = lambda a, b, name: g.math('ADD', a, b, name)
    mul = lambda a, b, name: g.math('MULTIPLY', a, b, name)
    maximum = lambda a, b, name: g.math('MAXIMUM', a, b, name)
    split = g.node('ShaderNodeSeparateXYZ', 'Vehicle position in metres')
    g.links.new(g.coordinates, split.inputs[0])
    lower = g.remap(split.outputs['Z'], .24, .89, 1., 0., 'Heavier lower-body exposure')
    side = g.remap(g.math('ABSOLUTE', split.outputs['X'], 0., 'Distance from car centre'),
                   .66, .78, 0., 1., 'Door and fender side weighting')

    # Broad fields modulate density and paint colour, never form cream islands.
    broad = g.noise('Subtle surviving paint variation', (2.4, 1.4, 2.4), 2.)
    red = g.mix(g.remap(broad, .22, .78, 0., 1., 'Red paint value variation'),
                (.28, .0045, .004, 1.), (.49, .014, .008, 1.),
                'Surviving deep red paint')
    population = g.noise('Irregular abrasion population', (5.5, 5.5, 5.5), 2.5)
    population = g.remap(population, .37, .65, .20, 1., 'Unequal mark density, not a full-surface pale layer')

    # A continuous dust film belongs to the observed hood; smaller dust remains
    # on lower sides. Its millimetre variation cannot erase the red substrate.
    offset = g.vector('SUBTRACT', g.coordinates, (0., -1.43, .93), 'Hood dust location')
    extent = g.vector('MULTIPLY', offset, (1.35, 1.35, 5.0), 'Actual hood dust region')
    distance = g.vector('LENGTH', extent, (0., 0., 0.), 'Distance across hood film')
    hood = g.remap(distance, .20, 1.12, 1., 0., 'Soft hood dust region')
    film_grain = g.noise('Uneven fine dust film', (64., 64., 64.), 2.)
    film_variation = g.remap(film_grain, .25, .75, .72, 1., 'Thin dust porosity')
    dust = add(.018, add(mul(hood, .04, 'Weak broad hood dust veil'),
                         mul(lower, .055, 'Thin lower body dust veil'), 'Regional dust'), 'Small residual dust')
    dust = mul(dust, film_variation, 'Dust film with small voids')
    colour = g.mix(dust, red, (.39, .335, .255, 1.), 'Dust over retained red, not white paint')

    # Two scales define ragged chips: centimetre groups broken by millimetre
    # holes. Finer structure explicitly affects colour, not bump alone.
    cluster = g.noise('Centimetre irregular abrasion fragments', (28., 28., 28.), 2.5)
    fine = g.noise('Millimetre broken abrasion edges', (135., 135., 135.), 2.)
    abrasion_field = add(mul(cluster, .38, 'Abrasion clusters'),
                         mul(fine, .62, 'Fine chipped breakup'), 'Ragged fragment field')
    abrasion_field = add(abrasion_field, mul(lower, .055, 'Bounded lower abrasion bias'),
                         'Worn lower panels with red interruptions')
    fragments = g.remap(abrasion_field, .565, .615, 0., .96, 'Sparse fragments with true zero-wear paint regions')
    fragments = mul(fragments, population, 'Localized rough abrasion coverage')

    # The source has short directional scuffs, not an isotropic grain coating.
    # These fields are long along Y, with a second weaker family rotated in XY.
    long_field = g.noise('Short lengthwise scuffs', (115., 14., 155.), 2.)
    scuff_a = g.remap(long_field, .59, .65, 0., .78, 'Sparse broken lengthwise marks')
    angle = math.radians(32.)
    combine = g.node('ShaderNodeCombineXYZ', 'Second scuff direction rotated 32 degrees')
    rx = add(mul(split.outputs['X'], math.cos(angle), 'Rotated scuff X cosine'),
             mul(split.outputs['Y'], -math.sin(angle), 'Rotated scuff X sine'), 'Rotated scuff X')
    ry = add(mul(split.outputs['X'], math.sin(angle), 'Rotated scuff Y sine'),
             mul(split.outputs['Y'], math.cos(angle), 'Rotated scuff Y cosine'), 'Rotated scuff Y')
    g.links.new(rx, combine.inputs['X']); g.links.new(ry, combine.inputs['Y'])
    g.links.new(split.outputs['Z'], combine.inputs['Z'])
    cross_field = g.noise('Sparse crossing fine scuffs', (185., 34., 155.), 2., combine.outputs[0])
    scuff_b = g.remap(cross_field, .61, .67, 0., .60, 'Sparse second nonparallel scuff family')
    scuffs = maximum(scuff_a, scuff_b, 'Unequal crossing scuff families')
    scuffs = mul(scuffs, population, 'Scuff groups with clear paint between them')
    wear = maximum(fragments, scuffs, 'Abrasion and scuffs preserve gaps in red')

    # The doors carry long sparse downward runoff, separate from short scuffs.
    runoff_field = g.noise('Vertical door runoff', (65., 42., 2.6), 2.)
    runoff = g.remap(runoff_field, .59, .65, 0., .90, 'Narrow high-contrast vertical weathering streaks')
    runoff = mul(runoff, side, 'Runoff restricted to side panels')
    runoff = mul(runoff, add(.85, mul(lower, .15, 'Slightly stronger low runoff'), 'Runoff vertical extent'),
                 'Broken downward door grime')
    colour = g.mix(runoff, colour, (.46, .39, .28, 1.), 'Pale narrow runoff with clear red intervals')
    colour = g.mix(wear, colour, (.50, .42, .30, 1.), 'Sparse pale abrasion over surviving red')

    # Actual F210 cream-core boundary rays map to X[-.35,+.24], Y[-1.15,-1.78]
    # on this hood. This fixed local ellipse replaces the all-hood opaque haze.
    # Fine noise only chips its edge; it does not choose unrelated large blobs.
    cx,cy=PARAMETERS['hood_core_center_xy_m']
    angle=math.radians(PARAMETERS['hood_core_yaw_degrees'])
    dx=g.math('SUBTRACT',split.outputs['X'],cx,'Hood core local X')
    dy=g.math('SUBTRACT',split.outputs['Y'],cy,'Hood core local Y')
    hx=add(mul(dx,math.cos(angle),'Hood patch axis X cosine'),
           mul(dy,math.sin(angle),'Hood patch axis X sine'),'Hood patch short axis')
    hy=add(mul(dx,-math.sin(angle),'Hood patch axis Y sine'),
           mul(dy,math.cos(angle),'Hood patch axis Y cosine'),'Hood patch long axis')
    hx=g.math('DIVIDE',hx,.27997009,'Hood core short radius')
    hy=g.math('DIVIDE',hy,.36570403,'Hood core long radius')
    radius=g.math('SQRT',add(mul(hx,hx,'Hood short radius squared'),
                            mul(hy,hy,'Hood long radius squared'),'Hood ellipse radius squared'),0.,'Hood ellipse radius')
    boundary_noise=g.noise('Fine irregular hood-core boundary',(48.,48.,22.),2.)
    boundary=add(mul(g.math('SUBTRACT',boundary_noise,.5,'Centered hood-edge grain'),.12,'Small hood-edge breakup'),
                 mul(g.math('SUBTRACT',fine,.5,'Centered fine hood grain'),.045,'Millimetre hood-edge breakup'),
                 'Bounded nonuniform core edge')
    core=g.remap(add(radius,boundary,'Located hood-core edge'),.85,1.02,1.,0.,'Specific pale hood island')
    core=mul(core,g.remap(split.outputs['Z'],.78,.86,0.,1.,'Core stays on upper hood surface'),
             'Upper hood core, never bumper or door')
    pores=g.remap(fine,.56,.64,0.,.12,'Small red/gray interruptions within the hood film')
    core=mul(core,mul(g.math('SUBTRACT',1.,pores,'Core porosity'),.94,'Core film maximum'),
             'Pale core with fine broken paint')
    geometry=g.node('ShaderNodeNewGeometry','Hood-film view incidence, not camera projection')
    incidence=g.vector('DOT_PRODUCT',geometry.outputs['Normal'],geometry.outputs['Incoming'],
                       'Hood normal and incoming ray')
    incidence=g.math('ABSOLUTE',incidence,0.,'Absolute hood view incidence')
    directional=g.remap(incidence,.10,.30,.40,1.,'Low views retain more red beneath located film')
    core=mul(core,directional,'One directional hood film across S09 S10 S11')
    colour=g.mix(core,colour,(.52,.34,.24,1.),'Observed localized warm cream hood area')

    shader = g.node('ShaderNodeBsdfPrincipled', 'Layered worn paint surface')
    g.links.new(colour, shader.inputs['Base Color'])
    exposure = maximum(maximum(wear,core,'Localized abrasion and hood-core exposure'),
                        maximum(dust, runoff, 'Dust and runoff exposure'),
                        'Overall worn surface exposure')
    g.links.new(g.remap(exposure, 0., 1., .16, .015, 'Metallic paint lost under dirt'),
                shader.inputs['Metallic'])
    roughness = g.remap(exposure, 0., 1., .38, .82, 'Rough dust and abrasion over aged paint')
    g.links.new(roughness, shader.inputs['Roughness'])
    g.links.new(g.remap(exposure, 0., 1., .16, .015, 'Reduced clear coat on abrasion'),
                shader.inputs['Coat Weight'])
    shader.inputs['Coat Roughness'].default_value = .30
    bump = g.node('ShaderNodeBump', 'Submillimetre wear relief only')
    bump.inputs['Distance'].default_value = .00010
    bump.inputs['Strength'].default_value = .16
    height = add(mul(fine, .35, 'Small dust relief'), mul(wear, .65, 'Shallow abrasion relief'),
                 'Surface wear height without silhouette change')
    g.links.new(height, bump.inputs['Height'])
    g.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    out = g.node('ShaderNodeOutputMaterial', 'Dirty paint surface only')
    g.links.new(shader.outputs['BSDF'], out.inputs['Surface'])
    material.diffuse_color = (.40, .035, .020, 1.)
    material['dirty_paint_refinement_revision'] = REVISION
    material['dirty_paint_refinement_json'] = json.dumps({
        'status': STATUS, 'parameters': PARAMETERS,
        'reference_frames': SOURCE_FRAMES, 'node_count': len(g.nodes),
        'reference_images_used': False, 'displacement_connected': False,
    }, sort_keys=True)
    return {'node_count': len(g.nodes),
            'noise_nodes': len([node for node in g.nodes if node.type == 'TEX_NOISE'])}


def refine_dirty_paint(vehicle):
    """Copy/refine only this vehicle's dirty body materials; return QA receipt."""
    root = vehicle['root']
    state = root.get('vehicle_state')
    if state != 'dirty':
        return {'applied': False, 'state': state, 'reason': 'Only the dirty state is in scope'}
    previous = root.get('dirty_paint_refinement_json')
    if previous:
        record = json.loads(previous)
        if record.get('revision') == REVISION:
            return record
        raise RuntimeError('A different dirty-paint refinement is already attached')
    if any(abs(float(value) - 1.) > 1e-6 for value in root.scale):
        raise RuntimeError('Dirty-paint metre frequencies require the unit-scale E46 root')

    targets = []
    for obj in vehicle.get('objects', ()):
        if obj.type != 'MESH':
            continue
        for index, slot in enumerate(obj.material_slots):
            material = slot.material
            name = material.get('v01_source_material', material.name) if material else ''
            if name.startswith('Car_Paint_-_All_Colors') and 'Calipers' not in name:
                targets.append((obj, index, material))
    if not targets:
        raise RuntimeError('No proven source E46 body-paint material found on dirty vehicle')
    meshes = {obj.data.name: obj.data for obj, _, _ in targets}
    before = {name: _mesh_fingerprint(mesh) for name, mesh in meshes.items()}
    replacements = {}
    records = []
    for obj, index, source in targets:
        if source not in replacements:
            replacement = source.copy()
            replacement.name = 'V01_DIRTY_RED_GAPS_R02_' + source.name
            graph = _build_material(replacement, root)
            replacements[source] = replacement
            records.append({'original_material': source.name,
                            'replacement_material': replacement.name,
                            'source_material': source.get('v01_source_material', source.name),
                            'original_graph_preserved': True, **graph})
        # Object-level slots avoid altering other instances sharing source mesh.
        obj.material_slots[index].link = 'OBJECT'
        obj.material_slots[index].material = replacements[source]
    after = {name: _mesh_fingerprint(mesh) for name, mesh in meshes.items()}
    if before != after:
        raise RuntimeError('Dirty material refinement unexpectedly changed geometry or UV data')
    receipt = {'applied': True, 'revision': REVISION, 'status': STATUS,
               'state': state, 'reference_frames': list(SOURCE_FRAMES),
               'source_asset_sha256': vehicle.get('source_sha256'),
               'coordinate_object': root.name, 'parameters': PARAMETERS,
               'material_records': records, 'changed_object_slots': len(targets),
               'mesh_geometry_and_uv_unchanged': True, 'mesh_proofs': after,
               'material_link_mode': 'OBJECT', 'new_geometry': 0,
               'reference_pixels_used_as_texture': False,
               'clean_and_repair_materials_changed': False}
    root['dirty_paint_refinement_json'] = json.dumps(receipt, sort_keys=True)
    vehicle.setdefault('diagnostics', {})['dirty_paint_refinement'] = receipt
    return receipt
