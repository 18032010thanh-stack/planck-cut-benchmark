"""Reanchor eight existing S08 palms and give the recalibrated bank solid land.

The old far-left palms/land retained stale world coordinates when the facade
positions were reauthored with the F camera. This isolated candidate preserves
all existing palm mesh, material, scale and yaw. Only eight rootXY positions
change. A closed land extension joins their foundations and the current left
facades to the old bank footprint, using its existing material.

All placement is fixed in world space. F166 is calibration, not a visual pass.
The known F181 background parallax mismatch remains open; no camera-following
geometry or per-frame correction is introduced.
"""
from pathlib import Path
import hashlib
import inspect
import json
import math

VERSION = 'V01_R13_S08_FIXED_LEFT_BANK_CANDIDATE_R01'
DATA_PATH = Path(__file__).with_name('data')/'sunset_left_bank_r13.json'
DATA_SHA256 = '63fa1abedcabb417104abea17bd40e366353418cc539c38eed1dff5530a408db'
BANK_OBJECT = 'S08 grounded recalibrated left bank'


def load_profile():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('Frozen S08 left-bank data changed without review')
    data = json.loads(raw)
    from . import sunset_camera_r13, location_sunset_context
    for module, key in ((sunset_camera_r13, 'camera_sha256'), (location_sunset_context, 'context_sha256')):
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() != data[key]:
            raise RuntimeError('S08 camera or facade authoring changed; bank needs joint re-audit')
    if (len(data['trees']) != 8 or {r['old_index'] for r in data['trees']} != set(range(8))
            or not data['world_static_for_whole_shot'] or data['bank']['top_z_m'] != -2.5):
        raise RuntimeError('Fixed eight-palm/ground contract changed')
    return data


def refine_sunset_left_bank(location_data, frame):
    """Call only for completed shot8, passing its existing location_data."""
    if not math.isfinite(float(frame)):
        raise ValueError('S08 bank frame must be finite')
    if not 144 <= float(frame) <= 185:
        return {'schema': VERSION, 'applied': False, 'frame': float(frame),
                'scene_mutated': False, 'reason': 'Only S08 is in scope'}
    data = load_profile()
    import bpy
    from mathutils import Vector
    from . import common as C
    from . import sunset_camera_r13 as CAMERA
    from .clean_reflection_environment_refinement import _close, _graph_record
    from .sunset_physical_sky_alignment import _node_record, _object_snapshot
    if hashlib.sha256(inspect.getsource(C.palm).encode()).hexdigest() != data['common_palm_function_sha256']:
        raise RuntimeError('The reviewed palm import/pivot/scale mechanism changed')
    asset = C.REPO/C._entry('nature-palm-kit')['path']
    if hashlib.sha256(asset.read_bytes()).hexdigest() != data['licensed_palm_sha256']:
        raise RuntimeError('Locked source palm geometry changed')
    scene = bpy.context.scene
    root = location_data.get('s08_context_root')
    if (root is None or root.name != 'V01 S08 fixed boulevard context' or root.parent
            or bpy.data.objects.get(BANK_OBJECT)):
        raise RuntimeError('Left bank requires one fresh fixed S08 context root')
    expected_location, expected_yaw = CAMERA.world_root_pose()
    if (not _close(root.location, expected_location) or not _close(root.rotation_euler, (0.,0.,expected_yaw))
            or not _close(root.scale, (1.,1.,1.))):
        raise RuntimeError('S08 world root differs from the frozen bank calibration')
    bank = bpy.data.objects.get(data['bank']['replaced_object'])
    bank_size = (tuple(max(v.co[i] for v in bank.data.vertices)-min(v.co[i] for v in bank.data.vertices)
                       for i in range(3)) if bank and bank.type == 'MESH' else ())
    if (not bank or bank.type != 'MESH' or bank.parent != root or bank.hide_render
            or not _close(bank.location, (-137.,430.,-2.63), 3e-5)
            or not _close(bank_size, (190.,360.,.25), 3e-5)
            or not _close(bank.scale, (1.,1.,1.)) or not _close(bank.rotation_euler,(0.,0.,0.))
            or len(bank.material_slots) != 1
            or bank.material_slots[0].material.name != data['bank']['reused_material']):
        raise RuntimeError('Original thin far-bank rectangle changed from native K')
    shore = bank.material_slots[0].material
    p = shore.node_tree.nodes.get('Principled BSDF')
    if (not p or p.inputs['Base Color'].is_linked
            or not _close(p.inputs['Base Color'].default_value, (.46,.42,.30,1.))
            or not _close(p.inputs['Roughness'].default_value, .91)):
        raise RuntimeError('Existing bank paving material changed')
    bpy.context.view_layer.update()
    selected = []; descendants = set()
    for record in data['trees']:
        matches = [o for o in root.children if o.type == 'EMPTY'
            and o.name.startswith('V01 palm '+record['variety'])
            and _close(o.location, record['old_local_location'], 3e-5)]
        if len(matches) != 1:
            raise RuntimeError('Expected one existing far-left palm at each old fixed location')
        tree = matches[0]
        if (not _close(tree.rotation_euler, (0.,0.,record['yaw_rad_unchanged']))
                or not _close(tree.scale, (record['uniform_scale_unchanged'],)*3)
                or tree.hide_render):
            raise RuntimeError('Palm yaw, height or visibility differs from the reviewed source')
        children = tuple(tree.children_recursive)
        if (len(children) != 2 or any(o.type != 'MESH' for o in children)
                or not any(o.name.startswith(record['variety']+'_Foliage') for o in children)
                or not any(o.name.startswith(record['variety']+'_Trunk') for o in children)):
            raise RuntimeError('Palm assembly must retain its two exact source mesh parts')
        selected.append((tree, record, children)); descendants.update(children)
    if len({tree for tree, _, _ in selected}) != 8:
        raise RuntimeError('A palm root cannot satisfy two independent old positions')
    # Every object except these eight roots, their descendants and the replaced
    # land rectangle must remain exact. Mesh/material data are never edited.
    allowed = {bank, *(tree for tree, _, _ in selected), *descendants}
    protected_objects = {k:v for k,v in _object_snapshot(scene).items()
        if k not in {o.as_pointer() for o in allowed}}
    tree_local = {o.as_pointer(): (tuple(v for row in o.matrix_basis for v in row),
        o.data.as_pointer(), tuple(s.material.as_pointer() for s in o.material_slots),o.hide_render)
        for o in descendants}
    tree_rot_scale = {tree.as_pointer(): (tuple(tree.rotation_euler),tuple(tree.scale)) for tree,_,_ in selected}
    materials_before = [(m.name,_graph_record(m.node_tree,_node_record)) for m in bpy.data.materials]
    world_before = _graph_record(scene.world.node_tree,_node_record)
    compositor_before = _graph_record(scene.node_tree,_node_record)
    images_before = tuple(i.as_pointer() for i in bpy.data.images)
    meshes_before = set(m.as_pointer() for m in bpy.data.meshes)
    lights_before = [(l.name,l.type,l.energy,tuple(l.color)) for l in bpy.data.lights]
    view_before = (scene.view_settings.view_transform,scene.view_settings.look,
                   scene.view_settings.exposure,scene.view_settings.gamma)
    for tree,record,_ in selected:
        tree.location = record['new_local_location']
    mesh = bpy.data.meshes.new(BANK_OBJECT+' mesh')
    mesh.from_pydata(data['bank']['vertices'],[],data['bank']['faces'])
    mesh.materials.append(shore);mesh.update()
    replacement = bpy.data.objects.new(BANK_OBJECT,mesh)
    scene.collection.objects.link(replacement);replacement.parent = root
    replacement.matrix_parent_inverse.identity()
    replacement['reference_role'] = 'Fixed inferred land supports reanchored left-bank palms and facade foundations'
    replacement['source_pixels_used'] = False
    bank.hide_render = True
    bpy.context.view_layer.update()
    now = _object_snapshot(scene)
    if any(now.get(k) != v for k,v in protected_objects.items()):
        raise RuntimeError('Left-bank change moved or altered protected scene objects')
    if ({o.as_pointer():(tuple(v for row in o.matrix_basis for v in row),o.data.as_pointer(),
            tuple(s.material.as_pointer() for s in o.material_slots),o.hide_render) for o in descendants} != tree_local
            or {t.as_pointer():(tuple(t.rotation_euler),tuple(t.scale))for t,_,_ in selected} != tree_rot_scale
            or [(m.name,_graph_record(m.node_tree,_node_record))for m in bpy.data.materials] != materials_before
            or _graph_record(scene.world.node_tree,_node_record) != world_before
            or _graph_record(scene.node_tree,_node_record) != compositor_before
            or tuple(i.as_pointer()for i in bpy.data.images) != images_before
            or set(m.as_pointer()for m in bpy.data.meshes) != meshes_before|{mesh.as_pointer()}
            or [(l.name,l.type,l.energy,tuple(l.color))for l in bpy.data.lights] != lights_before
            or (scene.view_settings.view_transform,scene.view_settings.look,
                scene.view_settings.exposure,scene.view_settings.gamma) != view_before):
        raise RuntimeError('Bank refinement changed protected source meshes/materials/lighting')
    contacts = []
    for tree,record,children in selected:
        if not _close(tree.location,record['new_local_location'],3e-5):
            raise RuntimeError('Native root translation differs from the fixed candidate')
        trunk = next(o for o in children if o.name.startswith(record['variety']+'_Trunk'))
        lowest = min((trunk.matrix_world@Vector(vertex.co)).z for vertex in trunk.data.vertices)
        gap = lowest-data['bank']['top_z_m']
        if abs(gap)>3e-5:
            raise RuntimeError('Native source trunk does not contact the inferred bank plane')
        contacts.append({'root_name':tree.name,'new_road_local_location':list(tree.location),
            'native_lowest_trunk_world_z':lowest,'bank_top_world_z':data['bank']['top_z_m'],
            'contact_gap_m':gap,'scale_yaw_source_mesh_material_unchanged':True})
    return {'schema':VERSION,'applied':True,'frame':float(frame),'shot':8,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'data_sha256':DATA_SHA256,'locked_palm_sha256':data['licensed_palm_sha256'],
        'asset_source':'https://3d.freegameui.net/en/models/nature-palm-kit','asset_license':'CC0-1.0',
        'existing_palm_roots_repositioned':8,'new_palm_count':0,'native_contacts':contacts,
        'new_land_object':replacement.name,'new_land_closed_volume_m3':data['bank']['positive_volume_m3'],
        'old_thin_bank_retained_hidden':bank.name,'new_mesh_count':1,'new_material_image_count':0,
        'baseline_context_receipt_superseded_for_eight_far_left_roots_and_bank':True,
        'world_geometry_frame_independent':True,'camera_materials_lights_sky_road_unchanged':True,
        'reference_raster_or_AI_used':False,'status':'CANDIDATE_PENDING_NATIVE_F156_F166_F181_AND_MOTION',
        'visual_pass':False,'motion_pass':False,
        'limits':['F166 crown groups are calibration observations; exact tree identities are inferred.',
            'Known F181 camera/world parallax remains open and is not repaired by camera-following geometry.',
            'Bank shape/elevation are physically grounded inferences, not recovered source terrain.',
            'Alpha-card bounds do not establish visible foliage silhouette; native light/occlusion review is required.']}
