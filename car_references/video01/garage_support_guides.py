"""S11 fixed floor-silhouette guides, with real native floor ray contacts.

Only three hidden, unparented world-space Empty objects are added. These are
observed outline supports, not joint centres, ankles, pressure centres or a
finished kneeling pose. The legacy repair_kneel guide is deliberately retained.
No camera, vehicle, floor, material, light, tool or actor artwork is changed.
Native construction/contacts and final A/A+B anatomy remain GitHub QA gates.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_R12_S11_FIXED_NATIVE_FLOOR_SUPPORT_GUIDES_R01'
STATUS = 'CANDIDATE_NATIVE_FLOOR_BINDING_AND_ANATOMICAL_SUPPORT_QA_PENDING'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
FRAME_RANGE = (219, 232)
SOURCE_ANCHOR_FRAME = 226
FLOOR_NAME = 'Garage floor'
MEASUREMENT_UNCERTAINTY_PX1080 = 4.
SURFACE_TOLERANCE_M = 2.e-5
GUIDES = (
    ('owner_s11_knee_floor', (-1.626344259282242, -1.758882886509948, 0.), (443., 1323.),
     'Bottom outline of the kneeling knee region; not the anatomical knee joint centre',
     'Kneeling limb inferred from outline; physical left/right assignment remains open'),
    ('owner_s11_rear_toe_floor', (-2.1003464637270204, -1.3517024688138406, 0.), (236., 1324.),
     'Visible trailing shoe-tip outline at floor; not toe joint, ankle or heel',
     'Trailing toe support is plausible; exact sole contact patch and ankle angle remain open'),
    ('owner_s11_front_sole_floor', (-1.1470707992526585, -1.7726493680111854, 0.), (563., 1297.),
     'Visible outer corner of forward shoe sole; not ankle, sole centre or pressure centre',
     'Forward support shoe inferred behind raised leg; hidden sole extent and limb side remain open'),
)


def support_guides():
    """JSON-safe fixed support hypotheses; no Blender dependency."""
    return {name: {'world_m': tuple(point), 'observed_source_pixel1080': tuple(pixel),
                   'role': role, 'anatomical_inference': inference,
                   'frame_range': FRAME_RANGE, 'source_frame_zero_based': SOURCE_ANCHOR_FRAME,
                   'measurement_uncertainty_px1080': MEASUREMENT_UNCERTAINTY_PX1080,
                   'joint_centre': False, 'anatomical_side_assigned': False,
                   'centre_of_pressure': False, 'world_static': True}
            for name, point, pixel, role, inference in GUIDES}


def _mesh_signature(mesh):
    data = {'vertices': [list(vertex.co) for vertex in mesh.vertices],
            'polygons': [list(polygon.vertices) for polygon in mesh.polygons],
            'materials': [material.name if material else None for material in mesh.materials]}
    return hashlib.sha256(json.dumps(data, separators=(',', ':')).encode()).hexdigest()


def _camera_contract(camera, frame):
    from mathutils import Vector
    from .garage_camera_motion import camera_pose
    spec = camera_pose(frame)
    forward = (Vector(spec['target'])-Vector(spec['location'])).normalized()
    right = forward.cross(Vector((0., 0., 1.))).normalized()
    up = right.cross(forward)
    a = spec['roll']; rr = right*math.cos(a)+up*math.sin(a); uu = up*math.cos(a)-right*math.sin(a)
    expected = ((rr.x, uu.x, -forward.x, spec['location'][0]),
                (rr.y, uu.y, -forward.y, spec['location'][1]),
                (rr.z, uu.z, -forward.z, spec['location'][2]), (0., 0., 0., 1.))
    matrix_error = max(abs(camera.matrix_world[r][c]-expected[r][c]) for r in range(4) for c in range(4))
    if (camera.type != 'CAMERA' or matrix_error > 1.e-5 or camera.data.type != 'PERSP'
            or abs(camera.data.lens-spec['lens']) > 1.e-5 or camera.data.sensor_fit != 'VERTICAL'
            or abs(camera.data.sensor_height-36.) > 1.e-6
            or abs(camera.data.shift_x) > 1.e-7 or abs(camera.data.shift_y-spec['shift_y']) > 1.e-7):
        raise RuntimeError('S11 support projection requires the existing measured garage camera')
    return {'schema': spec['schema'], 'frame': frame, 'maximum_world_matrix_error': matrix_error,
            'lens_mm': camera.data.lens, 'sensor_height_mm': camera.data.sensor_height,
            'camera_changed': False}


def build_s11_ground_support_guides(frame):
    """After existing S11 world/camera/guides, before interaction export.

    Returns ``anchors`` and JSON-safe ``diagnostics``. Root integration may
    merge the three anchors into extras. Never replace repair_kneel with one
    of these points, their centroid, or an inferred skeletal joint.
    """
    if int(frame) != frame:
        raise ValueError('S11 floor supports require an integer absolute frame')
    frame = int(frame)
    if not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        return {'anchors': {}, 'diagnostics': {'schema': SCHEMA, 'applied': False, 'frame': frame,
                'reason': 'S11 frame219–232 only'}}
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    scene = bpy.context.scene
    if scene.get('shot_id') != 'V01_S11' or int(scene.frame_current) != frame:
        raise RuntimeError('S11 support helper requires the matching native scene/frame')
    if scene.get('s11_ground_support_guides_json'):
        raise RuntimeError('S11 support helpers may be added only once in a fresh scene')
    floor = scene.objects.get(FLOOR_NAME)
    if floor is None or floor.type != 'MESH' or floor.hide_render or not floor.data.polygons:
        raise RuntimeError('Visible native Garage floor mesh must exist before support binding')
    if any(modifier.show_render for modifier in floor.modifiers):
        raise RuntimeError('Garage floor acquired a modifier; re-audit its evaluated support surface')
    if scene.camera is None:
        raise RuntimeError('Create the native S11 camera before ground support guides')
    bpy.context.view_layer.update()
    camera_receipt = _camera_contract(scene.camera, frame)
    names = ['V01_S11_SUPPORT_'+name for name, *_ in GUIDES]
    if any(bpy.data.objects.get(name) is not None for name in names):
        raise RuntimeError('Duplicate S11 floor guide objects')
    protected = {obj.name: (obj.type, obj.data.as_pointer() if obj.data else None,
                            tuple(value for row in obj.matrix_world for value in row), bool(obj.hide_render))
                 for obj in scene.objects}
    floor_signature = _mesh_signature(floor.data)
    vertices = [floor.matrix_world@vertex.co for vertex in floor.data.vertices]
    polygons = [tuple(polygon.vertices) for polygon in floor.data.polygons]
    tree = BVHTree.FromPolygons(vertices, polygons)
    bindings = {}
    for name, guide in support_guides().items():
        expected = Vector(guide['world_m']); origin = expected+Vector((0., 0., .25))
        point, normal, index, distance = tree.ray_cast(origin, Vector((0., 0., -1.)), .50)
        if point is None or index is None:
            raise RuntimeError('S11 support ray missed the real Garage floor: '+name)
        normal.normalize()
        if (point-expected).length > SURFACE_TOLERANCE_M or normal.z < 1.-1.e-5:
            raise RuntimeError('S11 support is no longer on its observed horizontal floor: '+name)
        ids = polygons[index]
        edge = max((vertices[b]-vertices[a] for a, b in zip(ids, ids[1:]+ids[:1])), key=lambda v: v.length)
        tangent = (edge-normal*edge.dot(normal)).normalized()
        if tangent.x < 0: tangent.negate()
        if abs(tangent.dot(normal)) > 1.e-6:
            raise RuntimeError('Native garage support tangent is not in its hit polygon')
        bindings[name] = {**guide, 'world_m': list(point), 'source_hypothesis_world_m': list(expected),
                          'normal_world': list(normal), 'tangent_world': list(tangent),
                          'surface_object_id': floor.name, 'surface_polygon_index': int(index),
                          'surface_vertex_indices': list(ids),
                          'surface_polygon_world_m': [list(vertices[i]) for i in ids],
                          'surface_normal_basis': 'ACTUAL_NATIVE_GARAGE_FLOOR_POLYGON_RAY_HIT',
                          'tangent_role': 'Native floor edge direction, not shoe or actor facing',
                          'ray_origin_world_m': list(origin), 'ray_direction_world': [0., 0., -1.],
                          'ray_distance_m': float(distance), 'surface_gap_m': float((point-expected).length),
                          'native_surface_hit': True, 'anatomical_contact_pass': False}
    anchors = {}
    for name, record in bindings.items():
        obj = bpy.data.objects.new('V01_S11_SUPPORT_'+name, None)
        scene.collection.objects.link(obj); obj.location = record['world_m']
        obj.empty_display_type = 'PLAIN_AXES'; obj.empty_display_size = .035; obj.hide_render = True
        obj['object_id'] = name; obj['interaction_id'] = name; obj['shot_id'] = 'V01_S11'
        obj['reference_frame_start'] = FRAME_RANGE[0]; obj['reference_frame_end'] = FRAME_RANGE[1]
        obj['coordinate_system'] = 'WORLD_Z_UP_METRES'; obj['coordinate_space'] = 'world'
        obj['role'] = record['role']; obj['contact_inference'] = record['anatomical_inference']
        obj['source_frame_zero_based'] = SOURCE_ANCHOR_FRAME
        obj['source_pixel1080'] = list(record['observed_source_pixel1080'])
        obj['measurement_uncertainty_px1080'] = MEASUREMENT_UNCERTAINTY_PX1080
        obj['status'] = STATUS; obj['calibration_status'] = STATUS
        obj['surface_object_id'] = floor.name; obj['surface_polygon_index'] = record['surface_polygon_index']
        obj['surface_normal_world'] = record['normal_world']; obj['surface_tangent_world'] = record['tangent_world']
        obj['surface_normal_basis'] = record['surface_normal_basis']
        obj['basis'] = 'World-aligned Empty; explicit native floor normal/tangent are separate'
        obj['not_joint_center'] = True; obj['anatomical_side_assigned'] = False; obj['quality_pass'] = False
        anchors[name] = obj
    bpy.context.view_layer.update()
    for name, expected in protected.items():
        obj = scene.objects.get(name)
        actual = None if obj is None else (obj.type, obj.data.as_pointer() if obj.data else None,
                  tuple(value for row in obj.matrix_world for value in row), bool(obj.hide_render))
        if actual != expected:
            raise RuntimeError('Ground-guide helper changed an existing native object: '+name)
    if set(obj.name for obj in scene.objects)-set(protected) != set(names) or _mesh_signature(floor.data) != floor_signature:
        raise RuntimeError('Ground-guide helper changed more than its three hidden Empty objects')
    result = {'schema': SCHEMA, 'applied': True, 'frame': frame, 'frame_range': FRAME_RANGE,
              'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'reference_sha256': REFERENCE_SHA256, 'source_anchor_frame': SOURCE_ANCHOR_FRAME,
              'contacts': bindings, 'camera_contract': camera_receipt,
              'floor_mesh_sha256_before_and_after': floor_signature,
              'floor_world_bounds_m': [[min(v[i] for v in vertices) for i in range(3)],
                                      [max(v[i] for v in vertices) for i in range(3)]],
              'added_hidden_world_empties': names, 'existing_objects_unchanged': True,
              'legacy_repair_kneel_unchanged': True, 'actor_artwork_added': False,
              'status': STATUS, 'quality_pass': False,
              'limits': ['These are floor silhouette witnesses, not a solved skeleton or pressure distribution.',
                         'Floor mapping assumes source contact on Z0; actual native hit does not prove source anatomical identity.',
                         'Hip, ankle, toe articulation, limb side, hand wrap and final A/A+B weight require later pose QA.']}
    scene['s11_ground_support_guides_json'] = json.dumps(result, sort_keys=True)
    return {'anchors': anchors, 'diagnostics': result}
