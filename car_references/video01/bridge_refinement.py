"""Bounded S13 deck and tire-wake correction from actual GitHub evidence.

The visible licensed asphalt is above the earlier custom deck, so changing
that lower deck could not change the image. The R06B plume instead exposed a
single rising cone: old puffs detached from the road and shared one centre
track. The revised smoke uses two actual historical tire contacts, delayed
onset and low expanding lobes. Geometry, UVs, camera and vehicle motion are
not replaced by pictures.
All shader/placement values remain candidates until the real F249..261 render.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct


VERSION = 'S13_VISIBLE_DECK_ADVECTED_PLUME_V1'
SMOKE_VERSION = 'S13_MAX_FIELD_REAR_WAKE_FRONT_SKID_WISPS_R12A'
BRIDGE_SHA256 = '89f0bd14562a4137fba62f0f9cd75053eb4f71bf036635d09430a75bd2227285'
DECK_LINEAR_MULTIPLIER = (.18, .16, .13)
RECIPE = {
    'status': 'CANDIDATE_PENDING_NATIVE_F249_F253_F258_F261_QA',
    'actual_basis': 'R06 run49139974291 attempt1, source97bc8f4cb307b4e305076a850ddb0c1ee5f7125d, F258',
    'deck_root_cause': 'Licensed deck_asphalt is at worldZ about-.0000555, above the custom deck top-.002; its light source image remained visible.',
    'smoke_root_cause': 'R06B used one axle-centre track, rapid exponential rise and similarly shaped dense puffs. This made a tapered airborne jet; source254..261 instead shows a low broad irregular wake touching the road.',
    'wind_metres_per_phase': [-.25, -.45, 0.],
    'vertical_rise_metres': '.18+.45*smooth(age_phase/.40), with bounded per-lobe height variation and a world-floor density cutoff',
    'smoke_onset': 'Births before phase.25 are suppressed; first small visible source wisps are254, strong growth255..258. Tiny254-ward precursors are candidates.',
    'tracks': 'Both actual rear-tire floor contacts supplied by the authoritative car pose callback; no frozen emitter and no re-created vehicle path.',
    'shot_phase_seconds': .5,
    'optical_depth_model': 'Age-dependent candidate centre-ray optical depth, normalized by puff depth and the approximate mean radial/noise profile; no emission shader.',
    'surface_illumination': 'Existing bridge/car lighting unchanged; one additional area light contributes only to volume scatter in pinned Cycles4.3.2.',
    'production_inference': 'Advection, density and fill position are reconstruction choices; the source author method is not observed.',
}


def _source_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _mesh_uv_signature(obj):
    h = hashlib.sha256()
    for row in obj.matrix_world:
        h.update(struct.pack('<4f', *row))
    for vertex in obj.data.vertices:
        h.update(struct.pack('<3f', *vertex.co))
    for face in obj.data.polygons:
        h.update(struct.pack('<II', len(face.vertices), face.material_index))
        h.update(struct.pack('<'+'I'*len(face.vertices), *face.vertices))
    for layer in obj.data.uv_layers:
        h.update(layer.name.encode()+b'\0')
        for sample in layer.data:h.update(struct.pack('<2f', *sample.uv))
    return h.hexdigest()


def _insert_input(nodes, links, destination, node, input_socket):
    if destination.is_linked:
        original = destination.links[0].from_socket
        for link in list(destination.links):links.remove(link)
        links.new(original, input_socket)
    else:
        input_socket.default_value = destination.default_value
    links.new(node.outputs[0], destination)


def refine_bridge_deck(objects=None):
    """Override only actual licensed asphalt slots after common.bridge()."""
    import bpy
    source_path = Path(__file__).resolve().parents[1]/'assets/steel-truss-bridge.glb'
    if hashlib.sha256(source_path.read_bytes()).hexdigest()!=BRIDGE_SHA256:
        raise RuntimeError('Bridge refinement requires the locked licensed bridge')
    bpy.context.view_layer.update()
    objects = list(bpy.context.scene.objects if objects is None else objects)
    records = []
    for obj in objects:
        if obj.type!='MESH' or obj.get('asset_id')!='steel-truss-bridge':continue
        if obj.get('bridge_deck_refinement_json'):
            records.extend(json.loads(obj['bridge_deck_refinement_json']));continue
        before = _mesh_uv_signature(obj);object_records=[]
        for slot_index, slot in enumerate(obj.material_slots):
            source = slot.material
            if source is None or 'deck_asphalt' not in source.name.lower():continue
            selected = [p for p in obj.data.polygons if p.material_index==slot_index]
            if not selected:continue
            material = source.copy();material.name='Bridge actual asphalt source-derived dark finish'
            if not material.use_nodes:raise RuntimeError('Locked asphalt must have its imported nodes')
            nodes, links = material.node_tree.nodes, material.node_tree.links
            shader = next((n for n in nodes if n.bl_idname=='ShaderNodeBsdfPrincipled'),None)
            if shader is None:raise RuntimeError('Locked asphalt Principled shader missing')
            tint = nodes.new('ShaderNodeMixRGB');tint.name='Actual source deck linear albedo correction'
            tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
            tint.inputs[2].default_value=(*DECK_LINEAR_MULTIPLIER,1.)
            _insert_input(nodes,links,shader.inputs['Base Color'],tint,tint.inputs[1])
            low=nodes.new('ShaderNodeMath');low.operation='MAXIMUM';low.inputs[1].default_value=.55
            _insert_input(nodes,links,shader.inputs['Roughness'],low,low.inputs[0])
            high=nodes.new('ShaderNodeMath');high.operation='MINIMUM';high.inputs[1].default_value=.72
            _insert_input(nodes,links,shader.inputs['Roughness'],high,high.inputs[0])
            normal_nodes=[]
            for node in nodes:
                if node.bl_idname=='ShaderNodeNormalMap':
                    node.inputs['Strength'].default_value=.25;normal_nodes.append(node.name)
            # Object slot overrides leave source mesh slots, image datablocks,
            # UVs and the actual tire-contact surface in their original state.
            slot.link='OBJECT';slot.material=material
            material['bridge_refinement']=VERSION
            ids={i for face in selected for i in face.vertices}
            zs=[float((obj.matrix_world@obj.data.vertices[i].co).z) for i in ids]
            images=[]
            for node in nodes:
                if node.bl_idname!='ShaderNodeTexImage' or node.image is None:continue
                im=node.image
                images.append({'name':im.name,'size':list(im.size),'colorspace':im.colorspace_settings.name,
                               'packed_sha256':hashlib.sha256(bytes(im.packed_file.data)).hexdigest() if im.packed_file else None})
            object_records.append({'object_id':obj.name,'slot':slot_index,'original_material':source.name,
                'derived_material':material.name,'material_link':'OBJECT','visible_asphalt_faces':len(selected),
                'asphalt_world_z_bounds':zs and [min(zs),max(zs)],
                'linear_rgb_multiplier':list(DECK_LINEAR_MULTIPLIER),'roughness_clamp':[.55,.72],
                'normal_strength':.25,'normal_nodes':normal_nodes,'source_images_retained':images,
                'geometry_uv_transform_sha256':before,'geometry_uv_transform_unchanged':True})
        if _mesh_uv_signature(obj)!=before:
            raise RuntimeError('Asphalt material override changed bridge geometry, UV or contact transform')
        if object_records:
            obj['bridge_deck_refinement_json']=json.dumps(object_records,sort_keys=True)
            records.extend(object_records)
    if not records:raise RuntimeError('No actually visible licensed deck_asphalt faces found')
    proof={'schema':VERSION,'status':RECIPE['status'],'source_bridge_sha256':BRIDGE_SHA256,
           'module_sha256':_source_hash(),'root_cause':RECIPE['deck_root_cause'],
           'actual_material_slots':records,'global_exposure_changed':False,'geometry_changed':False}
    bpy.context.scene['bridge_deck_refinement_json']=json.dumps(proof,sort_keys=True)
    return proof


def _smooth(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)


def puff_state(birth_phase, progress, emitter_at_birth, index, track_index=0):
    """A low expanding lobe from a real tire birth, without simulation state."""
    age=progress-birth_phase
    if age<0 or age>1.20:raise ValueError('Refinement requires an active native historical puff')
    x,y,z=map(float,emitter_at_birth)
    growth=_smooth(age/.40)
    seed=index*2.399963+track_index*1.371
    # Young smoke hugs the contact. Old lobes broaden at nearly the same
    # height instead of being arranged on a rising line toward the frame edge.
    location=(x-.25*age+.24*math.sin(seed+.7*age)*growth,
              y-.45*age+.28*math.sin(index*1.71+track_index*2.17+.8*age)*growth,
              z+.18+.45*growth+.075*math.sin(index*2.17+track_index*1.31)*growth)
    vx=.94+.14*math.sin(seed+.2)
    vy=.97+.13*math.sin(seed+1.7)
    vz=.96+.10*math.sin(seed+3.2)
    scale=((.32+1.05*growth)*vx,(.38+1.25*growth)*vy,(.20+1.10*growth)*vz)
    fade_in=_smooth(age/.12);fade_out=1-_smooth((age-.85)/.35)
    emission_strength=(.86+.14*math.sin(index*1.41+track_index*.7))
    optical_depth=.50*emission_strength*fade_in*fade_out/(1+.35*age)
    # Lower mean profile includes the newly sparse noise structure. This is
    # an explicit candidate extinction estimate, not measured screen opacity.
    density=optical_depth/(2*scale[0]*.30)
    return {'birth_phase':float(birth_phase),'age_phase':age,
            'track_index':int(track_index),'emission_enabled':birth_phase>=.25,
            'emitter_birth_world':list(emitter_at_birth),'world_location':list(location),
            'volume_scale':list(scale),'target_center_optical_depth_candidate':optical_depth,
            'density_coefficient_before_radial_noise':density,
            'approximate_profile_integral_factor':.30,'lowest_bounding_z':location[2]-scale[2],
            'world_floor_density_cutoff_z':[.015,.085],
            'outer_generated_radius_fade':[.34,.46],
            'shape_rotation_z':.28*math.sin(seed+.3*age),
            'growth_phase':growth}


def _plume_material(obj, state, index):
    import bpy
    material=bpy.data.materials.new('Bridge low broken tire wake');material.use_nodes=True
    nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial');volume=nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value=(.88,.865,.82,1.)
    volume.inputs['Anisotropy'].default_value=.10
    coordinates=nodes.new('ShaderNodeTexCoord')
    distance=nodes.new('ShaderNodeVectorMath');distance.operation='DISTANCE'
    distance.inputs[1].default_value=(.5,.5,.5);links.new(coordinates.outputs['Generated'],distance.inputs[0])
    offset=nodes.new('ShaderNodeVectorMath');offset.operation='ADD'
    age=state['age_phase']
    track=state['track_index']
    offset.inputs[1].default_value=(index*.371+track*1.17+age*.17,
                                   index*.127-track*.83-age*.12,index*.233+track*.41+age*.09)
    links.new(coordinates.outputs['Generated'],offset.inputs[0])
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.8
    noise.inputs['Detail'].default_value=3.;noise.inputs['Roughness'].default_value=.67
    links.new(offset.outputs['Vector'],noise.inputs['Vector'])
    zero=nodes.new('ShaderNodeMath');zero.operation='SUBTRACT';zero.inputs[1].default_value=.5
    links.new(noise.outputs['Fac'],zero.inputs[0])
    warp=nodes.new('ShaderNodeMath');warp.operation='MULTIPLY';warp.inputs[1].default_value=.20
    links.new(zero.outputs[0],warp.inputs[0])
    warped_distance=nodes.new('ShaderNodeMath');warped_distance.operation='ADD'
    links.new(distance.outputs['Value'],warped_distance.inputs[0]);links.new(warp.outputs[0],warped_distance.inputs[1])
    edge=nodes.new('ShaderNodeMapRange');edge.clamp=True
    edge.inputs['From Min'].default_value=.015;edge.inputs['From Max'].default_value=.52
    edge.inputs['To Min'].default_value=1.;edge.inputs['To Max'].default_value=0.
    links.new(warped_distance.outputs[0],edge.inputs[0])
    structure=nodes.new('ShaderNodeMapRange');structure.clamp=True
    structure.inputs['From Min'].default_value=.28;structure.inputs['From Max'].default_value=.72
    structure.inputs['To Min'].default_value=0.;structure.inputs['To Max'].default_value=1.12
    links.new(noise.outputs['Fac'],structure.inputs[0])
    shape=nodes.new('ShaderNodeMath');shape.operation='MULTIPLY'
    links.new(edge.outputs[0],shape.inputs[0]);links.new(structure.outputs[0],shape.inputs[1])
    # The density reaches zero before the low-poly volume container ends;
    # warped noise must not expose flat facets on the enclosing icosphere.
    outer=nodes.new('ShaderNodeMapRange');outer.clamp=True
    outer.inputs['From Min'].default_value=.34;outer.inputs['From Max'].default_value=.46
    outer.inputs['To Min'].default_value=1.;outer.inputs['To Max'].default_value=0.
    links.new(distance.outputs['Value'],outer.inputs[0])
    bounded_shape=nodes.new('ShaderNodeMath');bounded_shape.operation='MULTIPLY'
    links.new(shape.outputs[0],bounded_shape.inputs[0]);links.new(outer.outputs[0],bounded_shape.inputs[1])
    density=nodes.new('ShaderNodeMath');density.operation='MULTIPLY';density.name='Physical puff extinction coefficient'
    density.inputs[1].default_value=state['density_coefficient_before_radial_noise']
    links.new(bounded_shape.outputs[0],density.inputs[0])
    # Broad clouds overlap the deck geometrically but contain no density
    # below it. This allows a ground-contact envelope without losing half of
    # the extinction to invisible subterranean volume or lifting the cloud.
    geometry=nodes.new('ShaderNodeNewGeometry');split=nodes.new('ShaderNodeSeparateXYZ')
    links.new(geometry.outputs['Position'],split.inputs[0])
    floor=nodes.new('ShaderNodeMapRange');floor.clamp=True
    floor.inputs['From Min'].default_value=.015;floor.inputs['From Max'].default_value=.085
    floor.inputs['To Min'].default_value=0.;floor.inputs['To Max'].default_value=1.
    links.new(split.outputs['Z'],floor.inputs[0])
    above_floor=nodes.new('ShaderNodeMath');above_floor.operation='MULTIPLY'
    links.new(density.outputs[0],above_floor.inputs[0]);links.new(floor.outputs[0],above_floor.inputs[1])
    links.new(above_floor.outputs[0],volume.inputs['Density'])
    links.new(volume.outputs['Volume'],output.inputs['Volume'])
    obj.data.materials.clear();obj.data.materials.append(material)
    return material


def _scatter_fill():
    import bpy
    from . import common
    name='Bridge warm scatter-only plume fill'
    light=bpy.data.objects.get(name)
    if light is None:
        light=common.area_light(name,(1.8,2.3,4.2),(-.8,1.2,1.),450.,5.,(1.,.88,.70),5.)
    # Pinned Cycles4.3.2 light.cpp maps these object ray flags to the actual
    # light diffuse/glossy/transmission/scatter visibility. Light.volume_factor
    # alone is deliberately not relied upon for the pinned Cycles renderer.
    light.visible_camera=False;light.visible_diffuse=False;light.visible_glossy=False
    light.visible_transmission=False;light.visible_volume_scatter=True
    light['bridge_refinement']=VERSION
    return {'object_id':light.name,'world_location':list(light.location),'energy_watts':light.data.energy,
            'color_linear':list(light.data.color),'size_m':[light.data.size,light.data.size_y],
            'visible_camera':light.visible_camera,'visible_diffuse':light.visible_diffuse,
            'visible_glossy':light.visible_glossy,'visible_transmission':light.visible_transmission,
            'visible_volume_scatter':light.visible_volume_scatter,
            'api_basis':'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/blender/light.cpp'}


def wake_states(progress, tire_emitters_at_phase, front_emitter_at_phase):
    """Finite world lobes, with separately bounded rear wake/front skid veil.

    R07 births remain anchored to the real tire history. A MAX density envelope
    replaces optical-depth addition between overlapping local containers.
    The extra thin near-front stream follows the sliding front contact seen at
    F254--F256. It is not a camera volume or an invented rear plume displacement.
    """
    progress = float(progress)
    if not math.isfinite(progress) or not 0. <= progress <= 1.:
        raise ValueError('S13 smoke progress must be finite and in0..1')
    if not callable(tire_emitters_at_phase) or not callable(front_emitter_at_phase):
        raise TypeError('S13 wake requires actual rear and near-front tire histories')
    records = []
    for index in range(24):
        birth = -.16+index*.043
        if birth < .25 or birth > progress:
            continue
        age = progress-birth
        emitters = tire_emitters_at_phase(birth)
        if set(emitters) != {'driver_rear','passenger_rear'}:
            raise ValueError('S13 rear history must contain the two physical rear tires')
        for track, side in enumerate(('driver_rear','passenger_rear')):
            state = puff_state(birth,progress,emitters[side],index,track)
            # Preserve the tested low envelope and road contact, but strengthen
            # a single lobe under MAX composition instead of summing14 copies.
            growth = state['growth_phase']; seed = index*2.399963+track*1.371
            radii = tuple(.92*v for v in state['volume_scale'])
            amplitude = (.88+.12*math.sin(index*1.41+track*.7))
            tau = 1.38*amplitude*_smooth(age/.14)*(1.-_smooth((age-.85)/.35))
            # Compact (1-r²)² has centre-line integral16/15 times radius.
            density = tau/((16./15.)*radii[0])
            records.append({'birth_phase':birth,'age_phase':age,'birth_index':index,
                'track_index':track,'stream':side,'emitter_birth_world':list(emitters[side]),
                'world_location':state['world_location'],'growth_phase':growth,
                'kind':'rear_wake','radii_m':radii,'density_m_inverse':density,
                'target_lobe_center_tau_before_world_noise':tau,
                'world_floor_density_cutoff_z':[.015,.085],
                'ellipsoid_axes':'fixed world XYZ; shared world noise provides irregular detail',
                'aggregate':'MAXIMUM_NOT_SUM','noise_zero_gaps':True})
        # Every second stable slot is enough for a thin near-side skid veil.
        # No stream is created for a virtual axle centre or a screen position.
        if index%2:
            continue
        ex,ey,ez = map(float,front_emitter_at_phase(birth))
        growth = _smooth(age/.32); seed = index*2.399963+4.17
        location = (ex+.55*age+.11*math.sin(seed)*growth,
                    ey-.35*age+.12*math.sin(seed+1.3)*growth,
                    ez+.13+.64*growth+.045*math.sin(seed+2.1)*growth)
        radii = ((.20+.85*growth)*(.94+.08*math.sin(seed)),
                 (.26+.72*growth)*(.96+.07*math.sin(seed+1.1)),
                 (.20+.86*growth)*(.96+.06*math.sin(seed+2.4)))
        tau = .68*_smooth(age/.13)*(1.-_smooth((age-.72)/.42))
        records.append({'birth_phase':birth,'age_phase':age,'birth_index':index,
            'stream':'driver_front','kind':'front_skid_wisp','track_index':2,
            'emitter_birth_world':[ex,ey,ez],'world_location':location,
            'radii_m':radii,'density_m_inverse':tau/((16./15.)*radii[0]),
            'target_lobe_center_tau_before_world_noise':tau,
            'aggregate':'MAXIMUM_NOT_SUM','noise_zero_gaps':True,
            'ellipsoid_axes':'fixed world XYZ; shared world noise provides irregular detail',
            'world_floor_density_cutoff_z':[.015,.085],
            'source_basis':'Weak near-front/side wisp254; haze crosses cabin255..261',
            'inference':'A sliding-contact plume; not a claim of front driven-wheel burnout'})
    return records


def _max_field_material(records, progress):
    """One native volume: finite ellipsoids share advected world-scale detail."""
    import bpy
    material = bpy.data.materials.new('S13 one continuous max-envelope tire cloud')
    material.use_nodes = True
    nodes,links = material.node_tree.nodes,material.node_tree.links
    nodes.clear()
    def node(kind,name):
        out=nodes.new(kind);out.name=name;out.label=name;return out
    def math_node(operation,a,b,name):
        out=node('ShaderNodeMath',name);out.operation=operation
        for value,socket in ((a,out.inputs[0]),(b,out.inputs[1])):
            if isinstance(value,(int,float)):socket.default_value=value
            else:links.new(value,socket)
        return out.outputs[0]
    geometry=node('ShaderNodeNewGeometry','Actual world position inside smoke')
    world=geometry.outputs['Position'];maximum=None
    for number,state in enumerate(records):
        tag='%02d %s'%(state['birth_index'],state['stream'])
        delta=node('ShaderNodeVectorMath',tag+' distance from finite historical centre')
        delta.operation='SUBTRACT';links.new(world,delta.inputs[0])
        delta.inputs[1].default_value=state['world_location']
        # Anisotropy stays world aligned, with no stretching camera-facing card.
        metric=node('ShaderNodeVectorMath',tag+' physical ellipsoid radii')
        metric.operation='MULTIPLY';links.new(delta.outputs['Vector'],metric.inputs[0])
        metric.inputs[1].default_value=tuple(1./r for r in state['radii_m'])
        squared=node('ShaderNodeVectorMath',tag+' squared metric radius')
        squared.operation='DOT_PRODUCT'
        links.new(metric.outputs['Vector'],squared.inputs[0]);links.new(metric.outputs['Vector'],squared.inputs[1])
        support=node('ShaderNodeMapRange',tag+' smooth finite density support')
        support.clamp=True
        support.inputs['From Min'].default_value=0.;support.inputs['From Max'].default_value=1.
        support.inputs['To Min'].default_value=1.;support.inputs['To Max'].default_value=0.
        links.new(squared.outputs['Value'],support.inputs['Value'])
        shape=math_node('MULTIPLY',support.outputs['Result'],support.outputs['Result'],tag+' continuous edge derivative')
        density=math_node('MULTIPLY',shape,state['density_m_inverse'],tag+' finite lobe extinction')
        maximum=density if maximum is None else math_node('MAXIMUM',maximum,density,'Maximum envelope after '+tag)
    advected=node('ShaderNodeVectorMath','Shared world turbulence advection')
    advected.operation='ADD';links.new(world,advected.inputs[0])
    advected.inputs[1].default_value=(-.28*progress,.34*progress,-.18*progress)
    noise=node('ShaderNodeTexNoise','Shared metre-scale broken cloud field')
    noise.noise_dimensions='3D';noise.inputs['Scale'].default_value=1.85
    noise.inputs['Detail'].default_value=3.;noise.inputs['Roughness'].default_value=.67
    links.new(advected.outputs['Vector'],noise.inputs['Vector'])
    gaps=node('ShaderNodeMapRange','Broad low-density openings without an extinction cutoff')
    gaps.clamp=True;gaps.interpolation_type='SMOOTHSTEP'
    gaps.inputs['From Min'].default_value=.26;gaps.inputs['From Max'].default_value=.66
    gaps.inputs['To Min'].default_value=0.;gaps.inputs['To Max'].default_value=1.45
    links.new(noise.outputs['Fac'],gaps.inputs['Value'])
    detail=node('ShaderNodeTexNoise','Shared small soft turbulent detail')
    detail.noise_dimensions='3D';detail.inputs['Scale'].default_value=5.2
    detail.inputs['Detail'].default_value=2.;detail.inputs['Roughness'].default_value=.62
    links.new(advected.outputs['Vector'],detail.inputs['Vector'])
    fine=math_node('ADD',math_node('MULTIPLY',detail.outputs['Fac'],.65,'Small soft detail range'),.35,'Soft detail never replaces broad gaps')
    density=math_node('MULTIPLY',maximum,gaps.outputs['Result'],'Finite density with true broad openings')
    density=math_node('MULTIPLY',density,fine,'Continuous multiscale cloud detail')
    split=node('ShaderNodeSeparateXYZ','Actual cloud world height');links.new(world,split.inputs[0])
    floor=node('ShaderNodeMapRange','Inherited density cutoff at real road')
    floor.clamp=True;floor.interpolation_type='SMOOTHSTEP'
    floor.inputs['From Min'].default_value=.015;floor.inputs['From Max'].default_value=.085
    floor.inputs['To Min'].default_value=0.;floor.inputs['To Max'].default_value=1.
    links.new(split.outputs['Z'],floor.inputs['Value'])
    density=math_node('MULTIPLY',density,floor.outputs['Result'],'No subterranean smoke density')
    volume=node('ShaderNodeVolumePrincipled','Physical non-emissive S13 tire cloud')
    volume.inputs['Color'].default_value=(.88,.865,.82,1.)
    volume.inputs['Anisotropy'].default_value=.10
    links.new(density,volume.inputs['Density'])
    output=node('ShaderNodeOutputMaterial','One native volume output')
    links.new(volume.outputs['Volume'],output.inputs['Volume'])
    return material,len(nodes)


def refine_bridge_smoke(puffs, progress, origin_at_phase, camera=None,
                        tire_emitters_at_phase=None, front_emitter_at_phase=None):
    """Replace the old additive containers with one world MAX field, S13 only."""
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    if not callable(origin_at_phase):raise TypeError('Bridge plume needs its historical centre emitter')
    records=wake_states(progress,tire_emitters_at_phase,front_emitter_at_phase)
    puffs=sorted(list(puffs),key=lambda obj:float(obj.get('birth_phase',0.)))
    suppressed=[]
    for obj in puffs:
        if obj.type!='MESH' or 'birth_phase' not in obj:raise RuntimeError('Unexpected non-puff bridge object')
        obj.hide_render=True;obj['bridge_refinement']=SMOKE_VERSION
        suppressed.append({'object_id':obj.name,'birth_phase':float(obj['birth_phase']),
            'reason':'Replaced additive local volume by one finite world density field'})
    domain=None;node_count=0
    if records:
        lo=[min(r['world_location'][k]-r['radii_m'][k] for r in records)-.03 for k in range(3)]
        hi=[max(r['world_location'][k]+r['radii_m'][k] for r in records)+.03 for k in range(3)]
        lo[2]=.005
        bpy.ops.mesh.primitive_cube_add(size=1.,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
        domain=bpy.context.object;domain.name='S13 physical max-envelope tire smoke domain'
        domain.scale=tuple(b-a for a,b in zip(lo,hi))
        material,node_count=_max_field_material(records,float(progress))
        domain.data.materials.append(material)
        domain['bridge_refinement']=SMOKE_VERSION
        domain['density_coordinates']='absolute world metres, not Generated bounds'
    fill=_scatter_fill()if records else {'enabled':False,'reason':'Before smoke onset'}
    bpy.context.view_layer.update()
    if camera:
        for record in records:
            uv=world_to_camera_view(bpy.context.scene,camera,Vector(record['world_location']))
            record['projected_centre_uv_top']=[float(uv.x),float(1-uv.y)]
    proof={'schema':SMOKE_VERSION,'status':'CANDIDATE_PENDING_NATIVE_F253_F256_F258_AND_ALL13_MOTION',
           'module_sha256':_source_hash(), 'inherited_recipe':RECIPE,
           'progress':float(progress),'historical_birth_positions_preserved':True,
           'legacy_radius_and_strength_multipliers_replaced':True,'frame_independent':True,
           'legacy_containers_suppressed':suppressed,'active_tire_tracks':['driver_rear','passenger_rear','driver_front'],
           'density_aggregation':'MAXIMUM envelope, one native volume; no additive puff blanket',
           'front_wisp_basis':'Observed weak near-front/side254, cabin-crossing veil255..261; sliding tire inference',
           'front_wisp_limit':'This does not repair the independent8m area-light windshield reflection',
           'noise_basis':'Shared absolute-world multiscale noise with soft broad zero-density openings',
           'active_lobe_count':len(records),'visible_volume_objects':1 if domain else 0,
           'shader_node_count':node_count,'floor_car_camera_unchanged_by_smoke':True,
           'puffs':records,'scatter_fill':fill,'visual_pass':False,'motion_pass':False}
    bpy.context.scene['bridge_smoke_refinement_json']=json.dumps(proof,sort_keys=True,allow_nan=False)
    return proof
