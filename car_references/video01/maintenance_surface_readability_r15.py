"""Bounded S09-S12 material/transport candidates after the actual M review.

The dirty candidate changes six mineral-layer RGB constants to equal-channel
gray at unchanged linear luminance. Red paint, brown lower grime, masks,
frequencies, BRDF, geometry, camera and light remain unchanged.

The separate garage candidate redistributes 18 W of the existing 90 W broad
diffuse-return proxy to a fixed upward floor-return area. Total proxy power,
color and all practicals remain unchanged. This is an explicit low-bounce
approximation, not recovered original photometry or a new visible luminaire.
Both candidates require GitHub Blender canaries and affected continuous shots.
"""
from __future__ import annotations

from array import array
import hashlib
import json
import math
from pathlib import Path

REVISION = 'V01_R15_MAINTENANCE_SURFACE_READABILITY_R01'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
MATERIAL_REVISION = 'V01_R13_DIRTY_MATERIAL_HIERARCHY_R01'
LUMINANCE_WEIGHTS = (.2126, .7152, .0722)
PIGMENT_INPUTS = (
    ('Dust over retained red, not white paint', 2, (.39, .335, .255, 1.)),
    ('Pale narrow runoff with clear red intervals', 2, (.46, .39, .28, 1.)),
    ('Sparse muted abrasion over surviving red', 2, (.39, .35, .29, 1.)),
    ('Pale layer broken by gray primer streaks', 1, (.48, .43, .35, 1.)),
    ('Pale layer broken by gray primer streaks', 2, (.24, .245, .225, 1.)),
    ('Asymmetric gray abrasion band near the hood edge', 2, (.24, .245, .225, 1.)),
)
FLOOR_RETURN = {
    'location_world_m': (-2.3, -2.0, .012),
    'dimensions_m': (2.8, 2.2),
    'normal_world': (0., 0., 1.),
    'budget_before_w': 90.,
    'upward_fraction': .20,
    'downward_after_w': 72.,
    'upward_w': 18.,
}


def neutral_pigment(rgba):
    """Equal channels with the exact declared linear luminance and alpha."""
    values = tuple(float(v) for v in rgba)
    if len(values) != 4 or not all(math.isfinite(v) and 0 <= v <= 1 for v in values):
        raise ValueError('Expected bounded finite linear RGBA')
    luminance = sum(v*w for v, w in zip(values[:3], LUMINANCE_WEIGHTS))
    return (luminance, luminance, luminance, values[3])


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _matrix(obj):
    return tuple(float(v) for row in obj.matrix_world for v in row)


def _positions_topology(mesh):
    positions = array('f', [0.])*(3*len(mesh.vertices))
    indices = array('i', [0])*len(mesh.loops)
    mesh.vertices.foreach_get('co', positions)
    mesh.loops.foreach_get('vertex_index', indices)
    return (len(mesh.vertices), len(mesh.polygons), len(mesh.loops),
            _sha(positions.tobytes()+indices.tobytes()))


def _scene_guard(scene):
    """Snapshot existing native geometry, poses, visibility and camera."""
    objects = {}
    for obj in scene.objects:
        objects[obj.name] = (_matrix(obj), obj.hide_render, obj.hide_viewport,
            _positions_topology(obj.data) if obj.type == 'MESH' else None)
    camera = scene.camera
    camera_state = None if camera is None else (
        _matrix(camera), camera.data.lens, camera.data.shift_x, camera.data.shift_y)
    view = scene.view_settings
    return {'objects': objects, 'camera': camera_state,
            'view': (view.view_transform, view.look, view.exposure, view.gamma)}


def _check_existing_scene(before, scene, added_names=()):
    after = _scene_guard(scene)
    for name in added_names:
        if name not in after['objects']:
            raise RuntimeError('Expected R15 object missing: '+name)
        del after['objects'][name]
    if before != after:
        raise RuntimeError('R15 material/return candidate altered existing geometry, pose, camera, visibility or exposure')


def refine_dirty_mineral_pigments(vehicle):
    """Apply after the R13 dirty material helper; exact no-op for other states."""
    root = vehicle['root']
    if root.get('vehicle_state') != 'dirty':
        return {'schema': REVISION, 'applied': False, 'reason': 'Only dirty mineral layers'}
    previous = root.get('r15_dirty_mineral_pigments_json')
    if previous:
        return json.loads(previous)
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('R15 pigments require the locked licensed E46')
    import bpy
    from .dirty_state_material_refinement import _material_proof, _geometry_proof
    matches = [(obj, i, slot.material) for obj in vehicle.get('objects', ())
               if obj.type == 'MESH' for i, slot in enumerate(obj.material_slots)
               if slot.material and slot.material.get('dirty_state_material_revision') == MATERIAL_REVISION]
    if len(matches) != 1:
        raise RuntimeError('Expected exactly one R13 dirty body material')
    obj, index, source = matches[0]
    bpy.context.view_layer.update()
    before = _scene_guard(bpy.context.scene)
    geometry_before = _geometry_proof(obj.data)
    original_material_proof = _material_proof(source)
    counts = (len(bpy.data.objects), len(bpy.data.lights), len(bpy.data.images), len(bpy.data.materials))
    material = source.copy()
    material.name = 'V01_R15_NEUTRAL_MINERAL_' + source.name
    changes = []
    for name, socket_index, expected in PIGMENT_INPUTS:
        node = material.node_tree.nodes.get(name)
        if node is None or node.bl_idname != 'ShaderNodeMixRGB':
            raise RuntimeError('Pinned dirty pigment node is missing: '+name)
        socket = node.inputs[socket_index]
        old = tuple(float(v) for v in socket.default_value)
        if socket.is_linked or any(abs(a-b) > 2e-7 for a, b in zip(old, expected)):
            raise RuntimeError('Pinned dirty pigment constant changed: '+name)
        new = neutral_pigment(old)
        socket.default_value = new
        actual = tuple(float(v) for v in socket.default_value)
        old_y = sum(a*w for a, w in zip(old, LUMINANCE_WEIGHTS))
        new_y = sum(a*w for a, w in zip(actual, LUMINANCE_WEIGHTS))
        if abs(new_y-old_y) > 3e-8:
            raise RuntimeError('Native pigment storage changed linear luminance')
        changes.append({'node': name, 'socket_index': socket_index,
                        'before_linear_rgba': old, 'after_linear_rgba': actual,
                        'linear_luminance_error': new_y-old_y})
    obj.material_slots[index].link = 'OBJECT'
    obj.material_slots[index].material = material
    material['r15_mineral_pigment_revision'] = REVISION
    if _material_proof(source) != original_material_proof or _geometry_proof(obj.data) != geometry_before:
        raise RuntimeError('R15 pigment copy changed its source or native geometry/normals/UVs')
    if (len(bpy.data.objects), len(bpy.data.lights), len(bpy.data.images), len(bpy.data.materials)) != (*counts[:3], counts[3]+1):
        raise RuntimeError('R15 pigment candidate added unexpected data')
    _check_existing_scene(before, bpy.context.scene)
    receipt = {'schema': REVISION, 'applied': True, 'operation': 'DIRTY_MINERAL_CHROMA_ONLY',
        'module_sha256': _sha(Path(__file__).read_bytes()), 'source_asset_sha256': SOURCE_SHA256,
        'evidence_run': '49241113801', 'evidence_frames': [195,210,225],
        'declared_linear_luminance_weights': LUMINANCE_WEIGHTS, 'changes': changes,
        'unchanged': ['red substrate', 'brown lower grime', 'all field masks and scales',
                      'hood regions', 'BRDF', 'optics', 'geometry', 'normals', 'UVs',
                      'camera', 'light', 'exposure', 'frame and wheel timing'],
        'new_materials': 1, 'new_geometry_objects': 0, 'new_images': 0,
        'inference': 'Neutral mineral abrasion under the already warm illuminant; not a recovered original shader.',
        'status': 'CANDIDATE_PENDING_NATIVE_F195_F210_F225_AND_CONTINUOUS_REVIEW',
        'visual_pass': False, 'motion_pass': False}
    root['r15_dirty_mineral_pigments_json'] = json.dumps(receipt, sort_keys=True)
    vehicle.setdefault('diagnostics', {})['r15_dirty_mineral_pigments'] = receipt
    return receipt


def redistribute_garage_floor_return(frame, shot):
    """Call after reconcile_garage_emitters; fixed world footprint, no camera fit."""
    frame, shot = int(frame), int(shot)
    if shot not in (11, 12) or not 219 <= frame <= 246:
        return {'schema': REVISION, 'applied': False, 'reason': 'Outside S11/S12'}
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    previous = scene.get('r15_garage_floor_return_json')
    if previous:
        old_receipt = json.loads(previous)
        old_light = scene.objects.get(old_receipt.get('new_return_light', ''))
        if old_light is None:
            # clear_scene removes objects but keeps Scene custom properties.
            # Own only this helper's stale receipt during an independent rebuild.
            del scene['r15_garage_floor_return_json']
        elif old_receipt.get('frame_zero_based') == frame and old_receipt.get('shot') == shot:
            return old_receipt
        else:
            raise RuntimeError('Rebuild the garage before applying R15 to another frame')
    if not scene.get('garage_emitter_contribution_json'):
        raise RuntimeError('R15 floor return must follow the existing emitter reconciliation')
    original = scene.objects.get('Garage reference soft reflected practical')
    floor = scene.objects.get('Garage floor')
    if original is None or original.type != 'LIGHT' or original.data.type != 'AREA' or floor is None:
        raise RuntimeError('R15 garage return identities changed')
    if (abs(original.data.energy-FLOOR_RETURN['budget_before_w']) > 1e-5
            or not original.visible_diffuse or original.visible_glossy or original.visible_transmission):
        raise RuntimeError('R15 requires the reconciled 90 W diffuse-only return proxy')
    bpy.context.view_layer.update()
    floor_points = [floor.matrix_world@Vector(corner) for corner in floor.bound_box]
    lo = [min(p[i] for p in floor_points) for i in range(3)]
    hi = [max(p[i] for p in floor_points) for i in range(3)]
    x, y, z = FLOOR_RETURN['location_world_m']
    width, depth = FLOOR_RETURN['dimensions_m']
    if not (abs(hi[2]) < 1e-6 and z > hi[2]
            and lo[0] < x-width/2 < x+width/2 < hi[0]
            and lo[1] < y-depth/2 < y+depth/2 < hi[1]):
        raise RuntimeError('R15 return footprint must remain above and inside the unchanged floor')
    before = _scene_guard(scene)
    counts = (len(bpy.data.objects), len(bpy.data.lights), len(bpy.data.images), len(bpy.data.materials))
    color_before = tuple(original.data.color)
    data = bpy.data.lights.new('Garage reference floor return redistribution R15', 'AREA')
    data.energy = FLOOR_RETURN['upward_w']
    data.color = color_before
    data.shape = 'RECTANGLE'; data.size = width; data.size_y = depth
    return_light = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(return_light)
    return_light.location = (x, y, z)
    return_light.rotation_euler = (math.pi, 0., 0.)
    return_light.visible_diffuse = True
    return_light.visible_glossy = False
    return_light.visible_transmission = False
    return_light['r15_return_role'] = 'world-fixed diffuse floor-return approximation'
    original.data.energy = FLOOR_RETURN['downward_after_w']
    if abs(original.data.energy+data.energy-FLOOR_RETURN['budget_before_w']) > 1e-6:
        raise RuntimeError('R15 garage proxy radiant-power budget changed')
    if tuple(original.data.color) != color_before or tuple(data.color) != color_before:
        raise RuntimeError('R15 garage proxy color changed')
    if (len(bpy.data.objects), len(bpy.data.lights), len(bpy.data.images), len(bpy.data.materials)) != (counts[0]+1, counts[1]+1, counts[2], counts[3]):
        raise RuntimeError('R15 floor return added unexpected data')
    bpy.context.view_layer.update()
    normal = return_light.matrix_world.to_quaternion()@Vector((0.,0.,-1.))
    if (normal-Vector(FLOOR_RETURN['normal_world'])).length > 1e-6 or return_light.parent is not None:
        raise RuntimeError('R15 return light is not fixed upward in world space')
    _check_existing_scene(before, scene, (return_light.name,))
    receipt = {'schema': REVISION, 'applied': True, 'operation': 'GARAGE_RETURN_POWER_REDISTRIBUTION',
        'module_sha256': _sha(Path(__file__).read_bytes()), 'frame_zero_based': frame, 'shot': shot,
        'evidence_run': '49241113801', 'evidence_frames': [225,235,241,246],
        'parameters': FLOOR_RETURN, 'color_preserved': color_before, 'floor_bounds_world_m': [lo,hi],
        'old_proxy': original.name, 'new_return_light': return_light.name,
        'new_light_geometry_objects': 0, 'new_area_lights': 1, 'new_images': 0,
        'proxy_total_radiant_power_w': original.data.energy+data.energy,
        'unchanged': ['all practicals and window', 'light color', 'floor material and geometry',
                      'vehicle materials and geometry', 'all existing world transforms',
                      'camera', 'exposure', 'wheel path and frame timing'],
        'transport_limit': 'Diffuse-only analytic return approximations; redistributed 18 W is inferred, not measured original radiance. No surface emission or camera-linked light is introduced.',
        'status': 'CANDIDATE_PENDING_NATIVE_F225_F235_F241_AND_CONTINUOUS_REVIEW',
        'visual_pass': False, 'motion_pass': False}
    scene['r15_garage_floor_return_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
