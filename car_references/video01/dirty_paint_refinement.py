"""Dirty-only E46 paint: red gaps, sparse abrasion and a located hood film.

Observed source F195/F210/F225 contains broken pale flecks, short scuffs,
vertical door weathering, a dusty hood and surviving red paint. The preceding
2.7/m colour mask produced broad cream islands; actual C fine-grain paint then
still tinted almost every panel because several soft masks accumulated. R02 restored red gaps but produced a smooth blank oval. R03 uses fixed
vehicle-local contour envelopes, directional gray scrape structure and red
interruptions observed at source210 on the existing licensed hood.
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


REVISION = 'V01_DIRTY_PAINT_REGIONAL_SCRAPES_R03'
STATUS = 'CANDIDATE_PENDING_FULL_MOTION_BASELINE_AND_GITHUB_REGIONAL_QA'
SOURCE_FRAMES = (195, 210, 225)
PARAMETERS = {
    'coordinate_space': 'unit-scale vehicle root; metres; nose -Y, up +Z',
    'regional_boundaries_xy_m': {'pale_core': [[-0.167447418, -1.149588143], [-0.352522161, -1.369779997], [-0.320529192, -1.567620149], [-0.258869392, -1.721808257], [-0.087017867, -1.775689679], [0.169380956, -1.748459033], [0.238646027, -1.674341766], [0.14841435, -1.259900796], [-0.016139473, -1.15253871]], 'gray_scraped_near_band': [[-0.394826035, -1.33234096], [-0.582797276, -1.501870805], [-0.57282122, -1.652180037], [-0.534387213, -1.827909157], [-0.468591789, -1.962077833], [-0.384709487, -2.058204447], [-0.350132699, -1.998093035], [-0.359297, -1.484998273]], 'red_break_at_core_front': [[0.35005888, -1.710622712], [0.28372525, -1.675331405], [0.085163838, -1.732940171], [-0.110315899, -1.829877861], [-0.102017517, -1.86373197], [0.029718418, -1.839899375]]},
    'regional_boundary_provenance': 'Selected F210 observed contours mapped to existing dirty hood; world-local geometric envelopes, never raster source texture',
    'hood_region_edge_transition_m': [-.006,.009],
    'hood_region_boundary_noise_m': .032,
    'regional_status': 'Candidate before native moving-camera inspection; no visual pass',
    'base_red_linear': [[.28, .0045, .004], [.49, .014, .008]],
    'dust_colour_linear': [.39, .335, .255],
    'exposed_wear_colour_linear': [.38, .34, .27],
    'runoff_colour_linear': [.46, .39, .28],
    'hood_core_colour_linear': [.48, .43, .35],
    'hood_gray_primer_colour_linear': [.16, .16, .145],
    'lower_grime_colour_linear': [.13, .105, .07],
    'coarse_density_frequency_per_m': 5.5,
    'coarse_density_remap':[.42,.66,.0,1.],
    'fine_fragment_strength_multiplier':.72,
    'hood_directional_scrape_frequencies_per_m':[62.,9.,125.],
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
    'retired_hood_ellipse_distance_falloff':[.85,1.02],
    'hood_core_surface_height_gate_m':[.78,.86],
    'hood_core_incidence_remap': {'absolute_normal_dot_incoming':[.10,.30],
                                 'film_strength':[.22,1.]},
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
    population = g.remap(population, .42, .66, .0, 1., 'Unequal mark density, not a full-surface pale layer')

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
    fragments = mul(fragments,.72,'Reduce repeated bright flecks between observed scrape regions')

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
    colour = g.mix(wear, colour, (.38, .34, .27, 1.), 'Sparse muted abrasion over surviving red')
    grime=mul(lower,g.remap(population,0.,1.,.22,.60,'Uneven lower-panel grime'),'Ground-side dull grime')
    colour=g.mix(grime,colour,(.13,.105,.07,1.),'Muted dirty lower bumper without changing geometry')

    # R03 replaces the regular ellipse with selected source-contour envelopes
    # mapped onto this actual hood. The shader remains fixed in vehicle metres;
    # no source pixels, camera-projected image or per-frame colour switching.
    def region_mask(key, label, edge_scale=1.):
        points=PARAMETERS['regional_boundaries_xy_m'][key]
        signed=None
        for number,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
            ex,ey=b[0]-a[0],b[1]-a[1];length=math.hypot(ex,ey)
            if length<=1e-8:raise ValueError('Degenerate authored wear boundary')
            dx=g.math('SUBTRACT',split.outputs['X'],a[0],label+' edge X '+str(number))
            dy=g.math('SUBTRACT',split.outputs['Y'],a[1],label+' edge Y '+str(number))
            cross=g.math('SUBTRACT',mul(dy,ex/length,label+' cross Y '+str(number)),
                         mul(dx,ey/length,label+' cross X '+str(number)),label+' signed edge '+str(number))
            signed=cross if signed is None else g.math('MINIMUM',signed,cross,label+' inside edge '+str(number))
        breakup=g.noise(label+' uneven edge',(32.,21.,12.),2.)
        jitter=mul(g.math('SUBTRACT',breakup,.5,label+' centered edge grain'),
                   .032*edge_scale,label+' bounded metric edge breakup')
        return g.remap(add(signed,jitter,label+' ragged boundary'),-.006,.009,0.,1.,label+' finite surface region')

    upper=g.remap(split.outputs['Z'],.78,.86,0.,1.,'Core remains on upper hood')
    core=mul(region_mask('pale_core','Observed pale core'),upper,'Pale region attached to hood')
    red_break=region_mask('red_break_at_core_front','Observed red break',.70)
    core=mul(core,g.math('SUBTRACT',1.,mul(red_break,.94,'Strong red edge interruption'),
                        'Preserve selected red break'),'Broken pale region at nose')
    long_grain=g.noise('Hood directional primer scratches',(62.,9.,125.),2.5)
    pores=g.remap(long_grain,.565,.655,0.,.55,'Directional red interruptions inside pale paint')
    core=mul(core,mul(g.math('SUBTRACT',1.,pores,'Pale core with actual gaps'),.90,'Pale maximum'),
             'Worn pale region with long scrape interruptions')
    gray_streak=g.remap(long_grain,.47,.64,0.,.78,'Gray scrape structure inside the pale area')
    core_colour=g.mix(gray_streak,(.48,.43,.35,1.),(.16,.16,.145,1.),'Pale layer broken by gray primer streaks')
    geometry=g.node('ShaderNodeNewGeometry','Bounded hood-film view response')
    incidence=g.vector('DOT_PRODUCT',geometry.outputs['Normal'],geometry.outputs['Incoming'],
                       'Hood normal and incoming ray')
    incidence=g.math('ABSOLUTE',incidence,0.,'Absolute hood view incidence')
    directional=g.remap(incidence,.10,.30,.22,1.,'Low views retain more visible red beneath dust')
    core=mul(core,directional,'One fixed regional film across S09 S10 S11')
    colour=g.mix(core,colour,core_colour,'Observed pale core with internal scrape structure')
    gray=mul(region_mask('gray_scraped_near_band','Observed near gray scrape band'),
             g.remap(split.outputs['Z'],.72,.80,0.,1.,'Gray band restricted to hood'),
             'Near-side scraped hood region')
    scrape_porosity=g.remap(long_grain,.37,.65,.18,.92,'Long interrupted gray scrape density')
    gray=mul(gray,scrape_porosity,'Gray primer with surviving red intervals')
    colour=g.mix(gray,colour,(.16,.16,.145,1.),'Asymmetric gray abrasion band near the hood edge')

    shader = g.node('ShaderNodeBsdfPrincipled', 'Layered worn paint surface')
    g.links.new(colour, shader.inputs['Base Color'])
    exposure = maximum(maximum(maximum(wear,core,'Localized abrasion and hood-core exposure'),gray,'Gray primer exposure'),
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
            replacement.name = 'V01_DIRTY_REGIONAL_R03_' + source.name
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
