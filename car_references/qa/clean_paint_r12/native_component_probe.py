"""Same-render clean-paint diagnostics for native GitHub Blender 4.3.2.

This helper NEVER invokes a render operator. Prepare after scene/reopen and
before the existing beauty render; finish immediately after that render,
before title/appearance finishing. F181/F290 and the R13 F515 smoke witness
are eligible. F515 reuses the existing volume/direct/indirect/noisy passes
to diagnose gray wake appearance without changing production physics. Diagnostic
passes, light-group labels and sidecar compositor branches are temporary.
The production Composite, shaders, lights, world graph, camera and geometry
are preserved and fingerprinted. No reference pixels enter this module.

Exact pass names are verified against the pinned Cycles addon engine.py and
native sockets. The saved individual EXRs are scene-linear FLOAT32 / ZIP;
vector/coverage passes are packed into RGBA for ordinary FFmpeg decoding.
"""
from __future__ import annotations

from array import array
import hashlib
import json
import math
from pathlib import Path
import struct

SCHEMA = 'V01_R12_SAME_RENDER_CLEAN_PAINT_COMPONENT_PROBE_R01'
FRAMES = (181, 290, 515)
BLENDER_VERSION = (4, 3, 2)
NODE_PREFIX = 'R12 paint component probe | '
GROUPS = ('PROBE_WORLD', 'PROBE_SUN', 'PROBE_OTHER')
ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_PART = 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model'
ROOT = Path(__file__).resolve().parents[3]
SOURCE_FILES = (
    'car_references/video01/vehicle.py',
    'car_references/video01/common.py',
    'car_references/video01/body_normal_refinement.py',
    'car_references/video01/clean_coat_refinement.py',
    'car_references/video01/clean_front_fascia.py',
    'car_references/video01/front_intake_geometry.py',
    'car_references/video01/data/clean_front_intake_r12.json',
    'car_references/video01/sunset_sky.py',
    'car_references/video01/sunset_physical_sky_alignment.py',
    'car_references/video01/day_light_refinement.py',
    'car_references/video01/location_campus.py',
    'car_references/video01/departure_smoke_vdb.py',
    'car_references/video01/departure_smoke_eddies.py',
    'car_references/video01/departure_smoke_refinement.py',
)

# (stable sidecar stem, exact 4.3.2 compositor output, socket type).
# The Combined pass is exposed as Image by Render Layers.
PASS_SPECS = (
    ('combined_pre_compositor', 'Image', 'RGBA'),
    ('noisy_image', 'Noisy Image', 'RGBA'),
    ('denoising_normal_xyz', 'Denoising Normal', 'VECTOR'),
    ('denoising_albedo', 'Denoising Albedo', 'RGBA'),
    ('normal_xyz', 'Normal', 'VECTOR'),
    ('position_xyz', 'Position', 'VECTOR'),
    ('diffuse_direct', 'DiffDir', 'RGBA'),
    ('diffuse_indirect', 'DiffInd', 'RGBA'),
    ('diffuse_color', 'DiffCol', 'RGBA'),
    ('glossy_direct', 'GlossDir', 'RGBA'),
    ('glossy_indirect', 'GlossInd', 'RGBA'),
    ('glossy_color', 'GlossCol', 'RGBA'),
    ('transmission_direct', 'TransDir', 'RGBA'),
    ('transmission_indirect', 'TransInd', 'RGBA'),
    ('transmission_color', 'TransCol', 'RGBA'),
    ('volume_direct', 'VolumeDir', 'RGBA'),
    ('volume_indirect', 'VolumeInd', 'RGBA'),
    ('emission', 'Emit', 'RGBA'),
    ('environment_camera_background', 'Env', 'RGBA'),
    ('lightgroup_world', 'Combined_PROBE_WORLD', 'RGBA'),
    ('lightgroup_sun', 'Combined_PROBE_SUN', 'RGBA'),
    ('lightgroup_other', 'Combined_PROBE_OTHER', 'RGBA'),
    ('sample_count_fraction', 'Debug Sample Count', 'VALUE'),
)
LAYER_FLAGS = (
    'use_pass_normal', 'use_pass_position',
    'use_pass_diffuse_direct', 'use_pass_diffuse_indirect', 'use_pass_diffuse_color',
    'use_pass_glossy_direct', 'use_pass_glossy_indirect', 'use_pass_glossy_color',
    'use_pass_transmission_direct', 'use_pass_transmission_indirect', 'use_pass_transmission_color',
    'use_pass_emit', 'use_pass_environment',
    'use_pass_cryptomatte_material', 'use_pass_cryptomatte_accurate',
)
CYCLES_LAYER_FLAGS = (
    'denoising_store_passes', 'use_pass_volume_direct', 'use_pass_volume_indirect',
    'pass_debug_sample_count',
)
PRIMARY_SOURCES = (
    'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/blender/addon/engine.py',
    'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/blender/addon/properties.py',
    'https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/composite/nodes/node_composite_image.cc',
    'https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/composite/nodes/node_composite_file_output.cc',
    'https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_nodetree.cc',
    'https://docs.blender.org/api/4.3/bpy.types.Lightgroups.html',
    'https://docs.blender.org/api/4.3/bpy.types.Object.html',
    'https://docs.blender.org/api/4.3/bpy.types.World.html',
)


def _sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()


def _plain(value):
    if value is None or isinstance(value, (str, bool, int, float)): return value
    if isinstance(value, set): return sorted(value)
    try: return [_plain(v) for v in value]
    except TypeError: return str(value)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _matrix(matrix):
    return [list(row) for row in matrix]


def _rna_values(item, exclude=()):
    result={}
    for prop in item.bl_rna.properties:
        key=prop.identifier
        if key in exclude or prop.is_readonly or prop.type not in {'BOOLEAN','INT','FLOAT','STRING','ENUM'}:
            continue
        result[key]=_plain(getattr(item,key))
    return result


def _tree_payload(tree, active=None, skip_probe=False):
    if tree is None: return None
    active=set() if active is None else set(active)
    if tree.as_pointer() in active: return {'recursive_group':tree.name}
    active.add(tree.as_pointer())
    selected=[n for n in tree.nodes if not (skip_probe and n.name.startswith(NODE_PREFIX))]
    names={n.name for n in selected}; records=[]
    for n in selected:
        row={'name':n.name,'type':n.bl_idname,
            'properties':_rna_values(n,('location','width','width_hidden','height','select','parent')),
            'inputs':[(s.identifier,s.name,_plain(s.default_value)) for s in n.inputs
                      if hasattr(s,'default_value')]}
        if hasattr(n,'image') and n.image:
            row['image']=[n.image.name,n.image.filepath,n.image.colorspace_settings.name,n.image.alpha_mode]
        if hasattr(n,'color_ramp'):
            row['color_ramp']={'settings':_rna_values(n.color_ramp),
                'elements':[(e.position,list(e.color)) for e in n.color_ramp.elements]}
        if getattr(n,'node_tree',None):row['group']=_tree_payload(n.node_tree,active)
        records.append(row)
    links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                 for l in tree.links if l.from_node.name in names and l.to_node.name in names)
    return {'nodes':sorted(records,key=lambda r:r['name']),'links':links}


def _mesh_fingerprint(mesh):
    def values(collection,attribute,count,kind):
        data=array(kind,[0])*count;collection.foreach_get(attribute,data)
        return hashlib.sha256(data.tobytes()).hexdigest()
    normals=array('f',(v for n in mesh.corner_normals for v in n.vector))
    return {'counts':[len(mesh.vertices),len(mesh.polygons),len(mesh.loops)],
        'positions':values(mesh.vertices,'co',len(mesh.vertices)*3,'f'),
        'loops':values(mesh.loops,'vertex_index',len(mesh.loops),'i'),
        'normal':hashlib.sha256(normals.tobytes()).hexdigest(),
        'materials':values(mesh.polygons,'material_index',len(mesh.polygons),'i'),
        'uv':{u.name:values(u.data,'uv',len(u.data)*2,'f') for u in mesh.uv_layers}}


def _find_body(scene):
    candidates=[o for o in scene.objects if o.type=='MESH' and o.get('sourcePart')==SOURCE_PART
                and (len(o.data.vertices),len(o.data.polygons),len(o.data.loops))==(5889,8117,24351)]
    if len(candidates)!=1:raise RuntimeError('Probe requires exactly one locked original clean body')
    body=candidates[0]
    if any(len(p.vertices)!=3 for p in body.data.polygons):
        raise RuntimeError('Probe original body is no longer all source triangles')
    return body


def _scene_physics(scene, body):
    objects=[]; materials={}; lights=[]
    for o in scene.objects:
        objects.append({'name':o.name,'type':o.type,'data':o.data.name if o.data else None,
            'data_pointer':o.data.as_pointer() if o.data else None,'matrix':_matrix(o.matrix_world),
            'render_hidden':o.hide_render,'materials':[s.material.name if s.material else None for s in o.material_slots],
            'ray_visibility':{k:getattr(o,k,None) for k in ('visible_camera','visible_shadow','visible_diffuse',
                'visible_glossy','visible_transmission','visible_volume_scatter')},
            'modifiers':[(m.name,m.type,_rna_values(m)) for m in o.modifiers]})
        for slot in o.material_slots:
            m=slot.material
            if m and m.name not in materials:
                materials[m.name]={'properties':_rna_values(m),
                    'graph':_tree_payload(m.node_tree) if m.use_nodes else None}
        if o.type=='LIGHT':
            lights.append({'object':o.name,'data':_rna_values(o.data),
                           'graph':_tree_payload(o.data.node_tree) if o.data.use_nodes else None})
    cam=scene.camera
    return {'frame':[scene.frame_current,scene.frame_subframe],
        'objects':sorted(objects,key=lambda r:r['name']),'materials':materials,
        'lights':sorted(lights,key=lambda r:r['object']),
        'camera':{'object':cam.name,'matrix':_matrix(cam.matrix_world),'data':_rna_values(cam.data)},
        'world':{'name':scene.world.name,'color':list(scene.world.color),'graph':_tree_payload(scene.world.node_tree)},
        'view':_rna_values(scene.view_settings),'display':_rna_values(scene.display_settings),
        'render':_rna_values(scene.render,('filepath',)), 'image_format':_rna_values(scene.render.image_settings),
        'cycles':_rna_values(scene.cycles),'production_compositor':_tree_payload(scene.node_tree,skip_probe=True),
        'body_mesh':_mesh_fingerprint(body.data)}


def _paint_materials(scene):
    found={}
    for o in scene.objects:
        for slot in o.material_slots:
            m=slot.material
            if not m or m.get('v01_source_material',m.name)!='Car_Paint_-_All_Colors':continue
            if m.get('vehicle_component')=='mirror_housing':continue
            if not m.use_nodes:raise RuntimeError('Paint no longer has its reviewed native node graph')
            shaders=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
            if len(shaders)!=1:raise RuntimeError('Ambiguous clean-paint Principled graph')
            p=shaders[0]
            from car_references.video01.clean_coat_refinement import BASELINE, PROFILE, CANDIDATE
            expected = BASELINE
            if m.get('clean_coat_profile') is not None:
                raise RuntimeError('Legacy coat-only diagnostic material remains; rebuild the current paint profile')
            profile = m.get('clean_paint_profile')
            if profile is not None:
                if profile != PROFILE or m.get('clean_paint_helper_sha256') != _sha(ROOT/'car_references/video01/clean_coat_refinement.py'):
                    raise RuntimeError('Unknown or changed clean-paint diagnostic profile')
                expected = CANDIDATE
            for key,value in expected.items():
                socket=p.inputs.get(key)
                if socket is None or socket.is_linked:raise RuntimeError('Reviewed clean paint input changed: '+key)
                actual=_plain(socket.default_value)
                a=actual if isinstance(actual,list) else [actual]
                b=list(value) if isinstance(value,tuple) else [value]
                if len(a)!=len(b) or max(abs(x-y) for x,y in zip(a,b))>2e-6:
                    raise RuntimeError('Probe baseline clean BRDF changed: '+key)
            found[m.name]=m
    if not found:raise RuntimeError('No baseline clean paint material found')
    names=sorted(found)
    if any(not n or n.strip()!=n or any(c in n for c in ',<>\r\n\x00') or len(n.encode())>63 for n in names):
        raise RuntimeError('Paint names do not round-trip through Cryptomatte')
    return found


def _hood_readback(scene, body):
    import bpy
    from mathutils import Vector
    # Blender may suffix an ID name across independent builds. Resolve the
    # actual audited body's owner, not a display-name lookup in global data.
    owners=[]; ancestor=body
    while ancestor is not None:
        if ancestor.get('asset_source_sha256')==ASSET_SHA256:
            owners.append(ancestor)
        ancestor=ancestor.parent
    if len(owners)!=1:
        raise RuntimeError('Missing or ambiguous source-tagged vehicle owner for native normal metadata')
    root=owners[0]
    if scene.objects.get(root.name)!=root or root.get('vehicle_state')!='clean':
        raise RuntimeError('Actual clean body owner is not in the audited scene')
    mesh=body.data; to_car=root.matrix_world.inverted()@body.matrix_world
    car=[to_car@v.co for v in mesh.vertices]; adjacency=[set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;adjacency[a].add(b);adjacency[b].add(a)
    seen=set();hood=None
    for start in range(len(mesh.vertices)):
        if start in seen:continue
        seen.add(start);stack=[start];ids=[]
        while stack:
            i=stack.pop();ids.append(i)
            for j in adjacency[i]:
                if j not in seen:seen.add(j);stack.append(j)
        if len(ids)!=531:continue
        lo=[min(car[i][k] for i in ids) for k in range(3)]
        hi=[max(car[i][k] for i in ids) for k in range(3)]
        if lo[0]<-.6 and hi[0]>.6 and lo[1]<-2.1 and -1<hi[1]<-.7 and lo[2]>.49 and hi[2]<1.03:
            if hood is not None:raise RuntimeError('Ambiguous original hood')
            hood=set(ids)
    if hood is None:raise RuntimeError('Native source hood no longer matches its audited component')
    faces=[p.index for p in mesh.polygons if all(i in hood for i in p.vertices)]
    if len(faces)!=693:raise RuntimeError('Native hood topology changed')
    depsgraph=bpy.context.evaluated_depsgraph_get(); evaluated=body.evaluated_get(depsgraph)
    result=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=depsgraph)
    try:
        attr=result.attributes.get('r12_body_source_face')
        if attr:
            source_ids=[int(v.value) for v in attr.data]
        elif not body.modifiers and len(result.polygons)==8117:
            source_ids=list(range(8117))
        else:raise RuntimeError('No trustworthy evaluated-to-source face identity for paint probe')
        if len(set(source_ids))!=len(source_ids):raise RuntimeError('Duplicate evaluated source face IDs')
        mapping={fi:i for i,fi in enumerate(source_ids)}
        if any(i not in mapping for i in faces+[5479]):raise RuntimeError('Hood or protected source contact was removed')
        normal_matrix=body.matrix_world.to_3x3().inverted().transposed()
        rows=[];max_error=0.
        for fi in faces+[5479]:
            src=mesh.polygons[fi];poly=result.polygons[mapping[fi]]
            if tuple(src.vertices)!=tuple(poly.vertices):raise RuntimeError('Evaluated source face topology changed')
            if any((result.vertices[i].co-mesh.vertices[i].co).length>1e-7 for i in src.vertices):
                raise RuntimeError('Probe evaluated source geometry moved')
            normals=[Vector(result.corner_normals[li].vector) for li in poly.loop_indices]
            for a,li in zip(normals,src.loop_indices):
                max_error=max(max_error,(a-Vector(mesh.corner_normals[li].vector)).length)
            rows.append({'source_face':fi,'evaluated_face':poly.index,'vertices':list(poly.vertices),
                'positions_car_m':[list(car[i]) for i in poly.vertices],
                'positions_world_m':[list(body.matrix_world@result.vertices[i].co) for i in poly.vertices],
                'geometric_normal_world':list((normal_matrix@poly.normal).normalized()),
                'corner_shading_normals_world':[list((normal_matrix@n).normalized()) for n in normals]})
        if max_error>.001:raise RuntimeError('Evaluated hood/contact normals exceed existing K tolerance')
        return {'source_body':body.name,'vehicle_root':root.name,
            'vehicle_root_resolution':'UNIQUE_SOURCE_TAGGED_ANCESTOR_OF_ACTUAL_BODY',
            'source_counts':[5889,8117,24351],
            'evaluated_counts':[len(result.vertices),len(result.polygons),len(result.loops)],
            'hood_vertices':531,'hood_faces':693,'protected_contact_face':5479,
            'object_to_world':_matrix(body.matrix_world),'root_to_world':_matrix(root.matrix_world),
            'source_to_evaluated_normal_max_vector_error':max_error,'native_faces':rows}
    finally:evaluated.to_mesh_clear()


def _expected_file(directory,stem,frame):
    return Path(directory)/(stem+'_%04d.exr'%frame)


def _socket(node,name,kind):
    matches=[s for s in node.outputs if s.name==name]
    if (len(matches)!=1 or matches[0].type!=kind or not matches[0].enabled
            or getattr(matches[0],'is_unavailable',False)):
        raise RuntimeError('Missing/wrong Blender 4.3.2 output '+name+'; actual='+
                           repr([(s.name,s.type,s.enabled) for s in node.outputs]))
    return matches[0]


def _pack_rgba(nodes,links,socket,stem):
    if socket.type=='RGBA':return socket
    if socket.type not in ('VALUE','VECTOR'):raise RuntimeError('Unexpected diagnostic socket type')
    adapter=nodes.new('CompositorNodeMixRGB');adapter.name=NODE_PREFIX+'raw RGBA '+stem
    adapter.blend_type='MIX';adapter.use_clamp=False
    adapter.inputs[0].default_value=0.;adapter.inputs[2].default_value=(0,0,0,0)
    links.new(socket,adapter.inputs[1])
    return adapter.outputs['Image']


def _restore(probe):
    import bpy
    runtime=probe['_runtime']
    if runtime.get('restored'):return
    scene,layer=runtime['scene'],runtime['layer']
    for node in list(scene.node_tree.nodes):
        if node.name.startswith(NODE_PREFIX):scene.node_tree.nodes.remove(node)
    for obj,value in runtime['object_groups']:obj.lightgroup=value
    scene.world.lightgroup=runtime['world_group']
    for key,value in runtime['layer_flags'].items():setattr(layer,key,value)
    for key,value in runtime['cycles_layer_flags'].items():setattr(layer.cycles,key,value)
    layer.pass_cryptomatte_depth=runtime['crypto_depth']
    # Blender 4.3.2 Lightgroups exposes add(), not collection.remove().
    # Use its documented removal operator under the exact scene/layer context.
    with bpy.context.temp_override(scene=scene,view_layer=layer):
        for name in reversed(runtime['created_groups']):
            names=[g.name for g in layer.lightgroups]
            if name in names:
                layer.active_lightgroup_index=names.index(name)
                if bpy.ops.scene.view_layer_remove_lightgroup()!= {'FINISHED'}:
                    raise RuntimeError('Could not restore diagnostic light groups')
    layer.active_lightgroup_index=runtime['active_lightgroup_index']
    layer.update_render_passes();layer.update()
    if ([g.name for g in layer.lightgroups]!=runtime['existing_groups']
            or scene.world.lightgroup!=runtime['world_group']
            or any(obj.lightgroup!=value for obj,value in runtime['object_groups'])
            or any(getattr(layer,key)!=value for key,value in runtime['layer_flags'].items())
            or any(getattr(layer.cycles,key)!=value for key,value in runtime['cycles_layer_flags'].items())
            or layer.pass_cryptomatte_depth!=runtime['crypto_depth']
            or layer.active_lightgroup_index!=runtime['active_lightgroup_index']):
        raise RuntimeError('Original pass/light-group state was not restored exactly')
    if _digest(_scene_physics(scene,runtime['body']))!=runtime['physics_sha256']:
        raise RuntimeError('Paint probe did not preserve production scene physics')
    runtime['restored']=True


def cancel_clean_paint_component_probe(probe, reason='BUILD_ONLY_API_VALIDATION_NO_RENDER'):
    """Explicit cleanup for a native build-only check; never claims pass files."""
    if not probe.get('applied'):return {k:v for k,v in probe.items() if k!='_runtime'}
    _restore(probe)
    return {**probe['preparation_receipt'],'status':str(reason),
            'render_capture_completed':False,'temporary_diagnostics_restored':True}


def _output_file_slot(sink, index, stem):
    """Return slot RNA, not file_slots.new's NodeSocket return value.

    Blender 4.3.2 iterates file_slots over input sockets but exposes each
    socket's storage as NodeOutputFileSlotFile.  new() returns the socket
    itself.  Parallel collection indexing is the native ownership mapping.
    """
    if len(sink.file_slots) != max(1,index) or len(sink.inputs) != max(1,index):
        raise RuntimeError('Diagnostic output slot/socket collections are not in the expected order')
    if index:
        created_socket = sink.file_slots.new(stem)
        if created_socket != sink.inputs[index]:
            raise RuntimeError('New diagnostic output socket was not appended at its expected index')
    if len(sink.file_slots) != index+1 or len(sink.inputs) != index+1:
        raise RuntimeError('Diagnostic output file slot/socket counts differ')
    slot = sink.file_slots[index]
    if slot.bl_rna.identifier != 'NodeOutputFileSlotFile' or sink.inputs[index].type != 'RGBA':
        raise RuntimeError('Unexpected Blender 4.3.2 File Output slot/socket RNA')
    slot.path=stem+'_';slot.use_node_format=True;slot.save_as_render=False
    if slot.path != stem+'_' or not slot.use_node_format or slot.save_as_render:
        raise RuntimeError('Diagnostic output slot path/format did not round-trip')
    return slot


def prepare_clean_paint_component_probe(frame, output_dir):
    """Return transient runtime state; only finish()/cancel() is JSON-safe.

    output_dir is the job artifact root. Files go beneath
    receipts/paint_components/F######. Existing files are never overwritten.
    The existing render filepath is not changed and no render is invoked.
    """
    if isinstance(frame,bool) or not isinstance(frame,int):raise ValueError('Probe needs an integer reference frame')
    if frame not in FRAMES:
        return {'schema':SCHEMA,'applied':False,'frame':frame,'reason':'Outside F181/F290/F515','scene_mutated':False}
    import bpy
    if tuple(bpy.app.version)!=BLENDER_VERSION:raise RuntimeError('Probe is pinned to Blender 4.3.2')
    scene=bpy.context.scene;layer=bpy.context.view_layer
    if (scene.frame_current!=frame or scene.frame_subframe!=0 or not scene.camera or not scene.world
            or scene.render.engine!='CYCLES' or not scene.use_nodes or not scene.render.use_compositing
            or scene.render.use_border or scene.render.use_multiview):
        raise RuntimeError('Probe requires the exact full-frame, mono, completed Cycles beauty scene')
    if not scene.cycles.use_denoising or not layer.cycles.use_denoising:
        raise RuntimeError('Noisy Image requires the existing scene/layer denoising to remain enabled')
    if scene.view_layers.get(layer.name)!=layer:raise RuntimeError('Active view layer belongs to another scene')
    if layer.material_override or getattr(layer,'world_override',None):
        raise RuntimeError('Probe requires the actual scene world/materials, without layer overrides')
    if any(n.name.startswith(NODE_PREFIX) for n in scene.node_tree.nodes):raise RuntimeError('Probe is already prepared')
    if any(g.name in GROUPS for g in layer.lightgroups):raise RuntimeError('Diagnostic light-group name collision')
    for key in LAYER_FLAGS:
        if not hasattr(layer,key):raise RuntimeError('Missing pinned ViewLayer property '+key)
    for key in CYCLES_LAYER_FLAGS:
        if not hasattr(layer.cycles,key):raise RuntimeError('Missing pinned Cycles layer property '+key)
    body=_find_body(scene);paint=_paint_materials(scene)
    asset=ROOT/'car_references/assets/road-bmw-m3-e46.glb'
    if _sha(asset)!=ASSET_SHA256:raise RuntimeError('Probe source car checksum changed')
    directory=Path(output_dir).resolve()/'receipts'/'paint_components'/('F%06d'%frame)
    stems=[x[0] for x in PASS_SPECS]+['glare_input','glare_output','paint_coverage']
    expected={stem:_expected_file(directory,stem,frame) for stem in stems}
    if directory.exists() and any(directory.iterdir()):
        raise RuntimeError('Diagnostic output already exists; use a fresh attempt directory')
    physics=_scene_physics(scene,body);physics_hash=_digest(physics)
    runtime={'scene':scene,'layer':layer,'body':body,'physics_sha256':physics_hash,
        'object_groups':[(o,o.lightgroup) for o in scene.objects], 'world_group':scene.world.lightgroup,
        'layer_flags':{k:getattr(layer,k) for k in LAYER_FLAGS},
        'cycles_layer_flags':{k:getattr(layer.cycles,k) for k in CYCLES_LAYER_FLAGS},
        'crypto_depth':layer.pass_cryptomatte_depth,'active_lightgroup_index':layer.active_lightgroup_index,
        'existing_groups':[g.name for g in layer.lightgroups],'created_groups':[],'restored':False,
        'directory':directory,'expected':expected}
    probe={'schema':SCHEMA,'applied':True,'frame':frame,'_runtime':runtime}
    try:
        suns=[o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN']
        if len(suns)!=1:raise RuntimeError('Expected one actual SUN for light-group attribution')
        for name in GROUPS:
            group=layer.lightgroups.add(name=name)
            runtime['created_groups'].append(group.name)
            if group.name!=name:raise RuntimeError('Native light-group name did not round-trip')
        for obj in scene.objects:obj.lightgroup='PROBE_SUN' if obj==suns[0] else 'PROBE_OTHER'
        scene.world.lightgroup='PROBE_WORLD'
        for key in LAYER_FLAGS:setattr(layer,key,True)
        for key in CYCLES_LAYER_FLAGS:setattr(layer.cycles,key,True)
        layer.pass_cryptomatte_depth=max(6,layer.pass_cryptomatte_depth)
        layer.update_render_passes();layer.update()
        nodes,links=scene.node_tree.nodes,scene.node_tree.links
        glare=[n for n in nodes if n.type=='GLARE' and not n.mute]
        if len(glare)!=1 or len(glare[0].inputs['Image'].links)!=1:
            raise RuntimeError('Expected one existing connected production glare node')
        glare=glare[0]
        source=nodes.new('CompositorNodeRLayers');source.name=NODE_PREFIX+'render layers'
        source.scene=scene;source.layer=layer.name
        layer.update_render_passes();layer.update()
        outputs={stem:_socket(source,name,kind) for stem,name,kind in PASS_SPECS}
        outputs['glare_input']=glare.inputs['Image'].links[0].from_socket
        outputs['glare_output']=_socket(glare,'Image','RGBA')
        mask=nodes.new('CompositorNodeCryptomatteV2');mask.name=NODE_PREFIX+'actual clean paint coverage'
        mask.source='RENDER';mask.scene=scene;mask.layer_name=layer.name+'.CryptoMaterial'
        if mask.layer_name!=layer.name+'.CryptoMaterial':raise RuntimeError('Wrong native Cryptomatte material layer')
        mask.matte_id=','.join(sorted(paint))
        if [e.name for e in mask.entries]!=sorted(paint):raise RuntimeError('Paint Cryptomatte IDs did not round-trip')
        links.new(_socket(source,'Image','RGBA'),mask.inputs['Image'])
        outputs['paint_coverage']=_socket(mask,'Matte','VALUE')
        sink=nodes.new('CompositorNodeOutputFile');sink.name=NODE_PREFIX+'scene-linear FLOAT32 sidecars'
        sink.base_path=str(directory);sink.format.file_format='OPEN_EXR'
        sink.format.color_mode='RGBA';sink.format.color_depth='32';sink.format.exr_codec='ZIP'
        sink.save_as_render=False;sink.format.color_management='OVERRIDE'
        sink.format.linear_colorspace_settings.name='Linear Rec.709'
        if sink.format.linear_colorspace_settings.name!='Linear Rec.709':raise RuntimeError('Diagnostic EXR color space changed')
        capture=[]
        for i,(stem,socket) in enumerate(outputs.items()):
            slot=_output_file_slot(sink,i,stem)
            rgba=_pack_rgba(nodes,links,socket,stem);links.new(rgba,sink.inputs[i])
            capture.append({'stem':stem,'file':str(expected[stem].relative_to(Path(output_dir).resolve())),
                'source_node':socket.node.name,'source_socket':socket.name,'source_type':socket.type,
                'file_slot_rna':slot.bl_rna.identifier,'input_socket_index':i,'file_slot_path':slot.path,
                'vector_or_value_packed_to_RGBA':socket.type!='RGBA'})
        layer.update()
        if _digest(_scene_physics(scene,body))!=physics_hash:
            raise RuntimeError('Probe preparation changed production scene physics')
        hood=_hood_readback(scene,body)
        if _digest(_scene_physics(scene,body))!=physics_hash:
            raise RuntimeError('Native readback changed production scene physics')
        directory.mkdir(parents=True,exist_ok=True)
        (directory/'native_hood_normals_and_contact.json').write_text(json.dumps(hood,indent=2,allow_nan=False)+'\n')
        (directory/'production_scene_fingerprint_payload.json').write_text(json.dumps(physics,indent=2,allow_nan=False)+'\n')
        material_dump={name:_tree_payload(m.node_tree) for name,m in paint.items()}
        (directory/'native_clean_paint_graph.json').write_text(json.dumps(material_dump,indent=2,allow_nan=False)+'\n')
        width=scene.render.resolution_x*scene.render.resolution_percentage//100
        height=scene.render.resolution_y*scene.render.resolution_percentage//100
        preparation={'schema':SCHEMA,'applied':True,'frame':frame,'blender_version':list(bpy.app.version),
            'module_sha256':_sha(Path(__file__)),'source_asset_sha256':ASSET_SHA256,
            'source_file_sha256':{name:_sha(ROOT/name) if (ROOT/name).is_file() else None for name in SOURCE_FILES},
            'S08_alignment_receipt_present':bool(scene.get('sunset_physical_sky_alignment_json')),
            'primary_sources':list(PRIMARY_SOURCES),'dimensions':[width,height],
            'samples_max':scene.cycles.samples,'cycles_seed':scene.cycles.seed,
            'view_layer_samples_override':layer.samples,
            'motion_blur_preserved':scene.render.use_motion_blur,
            'view_layer':layer.name,'production_scene_fingerprint_sha256':physics_hash,
            'render_layer_socket_inventory':[(s.name,s.type,s.enabled) for s in source.outputs],
            'paint_material_names':sorted(paint),
            'paint_profiles':{name:{'profile':m.get('clean_paint_profile','R12_BASELINE_COAT_048'),
                'helper_sha256':m.get('clean_paint_helper_sha256')} for name,m in paint.items()},
            'paint_cryptomatte_hash_bits':{e.name:struct.pack('>f',e.encoded_hash).hex() for e in mask.entries},
            'cryptomatte_depth':layer.pass_cryptomatte_depth,'cryptomatte_accurate':layer.use_pass_cryptomatte_accurate,
            'lightgroup_assignment':{'world':scene.world.name,'SUN':suns[0].name,
                'other_objects':sorted(o.name for o in scene.objects if o!=suns[0])},
            'capture_files':capture,'format':'OPEN_EXR_RGBA_FLOAT32_ZIP_SCENE_LINEAR_REC709_NO_VIEW_TRANSFORM',
            'production_Composite_preserved':True,'additional_render_calls':0,
            'status':'PREPARED_AWAITING_EXISTING_GITHUB_BEAUTY_RENDER_NOT_VISUAL_PASS',
            'limits':['Glossy aggregates base and coat; it is not a coat-only AOV.',
                'Environment is visible background; WORLD lightgroup measures its initiated lighting transport.',
                'Lightgroup and BSDF passes are separate marginal decompositions.',
                'Noisy per-lobe passes should be compared to Noisy Image, not assumed equal to denoised Combined.',
                'EXR full pixel decoding is a downstream artifact verification step.']}
        (directory/'preparation.json').write_text(json.dumps(preparation,indent=2,allow_nan=False)+'\n')
        probe['preparation_receipt']=preparation
        return probe
    except Exception:
        _restore(probe)
        raise


def read_exr_header(path):
    """Inspect native EXR channel precision/windows with stdlib, not a decoder."""
    def cstring(stream):
        data=bytearray()
        while True:
            c=stream.read(1)
            if not c:raise ValueError('Truncated EXR string')
            if c==b'\0':return data.decode('ascii')
            data.extend(c)
            if len(data)>1024:raise ValueError('Unexpected EXR header string length')
    with Path(path).open('rb') as stream:
        initial=stream.read(8)
        if len(initial)!=8:raise ValueError('Truncated EXR header')
        magic,version=struct.unpack('<II',initial)
        if magic!=20000630 or version&255!=2:raise ValueError('Unexpected EXR signature/version')
        # Long-name flag 0x400 is legal and does not change the flat pixel layout.
        if version&0x1a00:raise ValueError('Expected a single flat scanline EXR, not tiled/deep/multipart')
        attributes={}
        while True:
            name=cstring(stream)
            if not name:break
            kind=cstring(stream);size_bytes=stream.read(4)
            if len(size_bytes)!=4:raise ValueError('Truncated EXR attribute size')
            size=struct.unpack('<I',size_bytes)[0]
            if size>1024*1024:raise ValueError('Oversized EXR header attribute')
            value=stream.read(size)
            if len(value)!=size:raise ValueError('Truncated EXR header attribute')
            attributes[name]=(kind,value)
        header_end=stream.tell()
    import io
    if 'channels' not in attributes or attributes['channels'][0]!='chlist':raise ValueError('Missing EXR channel list')
    channels={};channel_data=io.BytesIO(attributes['channels'][1])
    while True:
        name=cstring(channel_data)
        if not name:break
        record=channel_data.read(16)
        if len(record)!=16:raise ValueError('Truncated EXR channel record')
        pixel_type,linear,xsampling,ysampling=struct.unpack('<iB3xii',record)
        channels[name]={'pixel_type':pixel_type,'p_linear':linear,'sampling':[xsampling,ysampling]}
    def window(name):
        kind,value=attributes.get(name,(None,None))
        if kind!='box2i' or len(value)!=16:raise ValueError('Missing EXR '+name)
        return list(struct.unpack('<4i',value))
    data=window('dataWindow');display=window('displayWindow')
    compression=attributes.get('compression',(None,b''))[1]
    if len(compression)!=1:raise ValueError('Missing EXR compression')
    return {'version':version,'channels':channels,'data_window':data,'display_window':display,
            'dimensions':[data[2]-data[0]+1,data[3]-data[1]+1],
            'compression_code':compression[0],'header_bytes':header_end}


def validate_capture_exr_header(header, dimensions):
    """Precision/domain gate shared by native finish and pure schema QA."""
    if (header['dimensions']!=list(dimensions) or header['data_window']!=header['display_window']
            or header['data_window'][:2]!=[0,0] or header['compression_code']!=3
            or set(header['channels'])!={'R','G','B','A'}
            or any(c['pixel_type']!=2 or c['sampling']!=[1,1] for c in header['channels'].values())):
        raise ValueError('Expected full-frame RGBA/FLOAT32/ZIP diagnostic EXR')


def finish_clean_paint_component_probe(probe):
    """Verify same-render EXR sidecars, restore temporary state, return JSON."""
    if not probe.get('applied'):return {k:v for k,v in probe.items() if k!='_runtime'}
    runtime=probe['_runtime'];directory=runtime['directory']
    if runtime.get('restored'):raise RuntimeError('Probe already finished/cancelled')
    try:
        prepared=probe['preparation_receipt']
        if (_sha(Path(__file__))!=prepared['module_sha256']
                or _sha(ROOT/'car_references/assets/road-bmw-m3-e46.glb')!=ASSET_SHA256
                or any((_sha(ROOT/name) if (ROOT/name).is_file() else None)!=value
                       for name,value in prepared['source_file_sha256'].items())):
            raise RuntimeError('Source files changed after native component-probe preparation')
        if _digest(_scene_physics(runtime['scene'],runtime['body']))!=runtime['physics_sha256']:
            raise RuntimeError('Production scene physics changed during diagnostic capture')
        files=[];dimensions=probe['preparation_receipt']['dimensions']
        for stem,path in runtime['expected'].items():
            if not path.is_file():raise FileNotFoundError('Missing native diagnostic EXR: '+str(path))
            header=read_exr_header(path)
            validate_capture_exr_header(header,dimensions)
            if path.stat().st_size<=header['header_bytes']:
                raise RuntimeError('Diagnostic EXR has no pixel payload: '+str(path))
            files.append({'stem':stem,'file':path.name,'bytes':path.stat().st_size,'sha256':_sha(path),'header':header})
        for path in (directory/'native_hood_normals_and_contact.json',
                     directory/'production_scene_fingerprint_payload.json',
                     directory/'native_clean_paint_graph.json',directory/'preparation.json'):
            files.append({'file':path.name,'bytes':path.stat().st_size,'sha256':_sha(path)})
    finally:
        _restore(probe)
    receipt={**probe['preparation_receipt'],'status':'CAPTURED_NATIVE_COMPONENT_DATA_NOT_VISUAL_PASS',
        'render_capture_completed':True,'temporary_diagnostics_restored':True,
        'production_scene_fingerprint_after_restore':_digest(_scene_physics(runtime['scene'],runtime['body'])),
        'files':files,'full_EXR_pixel_decode_status':'PENDING_DOWNSTREAM_FFMPEG_DECODE',
        'additional_render_calls':0}
    (directory/'component_probe_receipt.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n')
    return receipt
