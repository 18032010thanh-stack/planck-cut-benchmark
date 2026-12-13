"""S16 hidden contact-guide correction on the verified native E46 surface.

Only the existing ``rear_panel_touch`` and ``beach_sit`` leaf Empty objects
are moved.  No render object, camera, light, material, topology, normal or UV
is created/edited.  The palm location is an exact native mesh point inside
the observed F309/F329 hand footprint; it is not final anatomical contact QA.
"""
from pathlib import Path
import hashlib
import json
import math
import struct


SCHEMA = 'V01_S16_NATIVE_SURFACE_CONTACT_CANDIDATE_R01'
STATUS = 'NATIVE_SURFACE_CANDIDATE_PENDING_CHARACTER_POSE_CONTACT_QA'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_MESH_INDEX = 4
SOURCE_PART = 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model'
SOURCE_TOPOLOGY = (5889, 8117, 24351)
SOURCE_TRIANGLE_INDEX = 5479
SOURCE_VERTEX_IDS = (4059, 4056, 4058)
SOURCE_TRIANGLE_CAR_M = (
    (.8174896240234375, 1.5004125833511353, .7172247767448425),
    (.8210800886154175, 1.2776317596435547, .7833309769630432),
    (.8764597773551941, 1.4171407222747803, .6471882462501526),
)
SOURCE_BARYCENTRIC = (.2541559292324084, .13756445028367106, .6082796204839206)
SOURCE_NORMAL_CAR = (.8425687694693786, .16564925043739978, .5124823846186177)
SEATED_ROOT_WORLD_M = (.49157066938840804, 1.6637610743652838, 0.)
EXPECTED_VEHICLE_ORIGIN_M = (-.9, 0., 0.)
SURFACE_MATCH_TOLERANCE_M = 2e-6
FRAME_RANGE = (293, 332)
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _unit(v):
    length = math.sqrt(sum(x*x for x in v))
    if length < 1e-12:
        raise RuntimeError('S16 surface frame is degenerate')
    return tuple(x/length for x in v)


def _surface_point(points=SOURCE_TRIANGLE_CAR_M):
    return tuple(sum(weight*point[k] for weight, point in zip(SOURCE_BARYCENTRIC, points))
                 for k in range(3))


def verify_locked_source_triangle(asset_path=None):
    """Read only the locked GLB primitive/accessors; callable without Blender."""
    path = Path(asset_path) if asset_path else Path(__file__).resolve().parents[1]/'assets'/'road-bmw-m3-e46.glb'
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != SOURCE_SHA256:
        raise RuntimeError('S16 contact requires the locked original E46 source')
    if struct.unpack_from('<4sII', blob, 0) != (b'glTF', 2, len(blob)):
        raise RuntimeError('S16 source GLB container differs from its audited layout')
    json_length, json_kind = struct.unpack_from('<II', blob, 12)
    if json_kind != 0x4e4f534a:
        raise RuntimeError('S16 GLB JSON chunk is missing')
    data = json.loads(blob[20:20+json_length])
    offset = 20+json_length
    binary_length, binary_kind = struct.unpack_from('<II', blob, offset)
    if binary_kind != 0x004e4942:
        raise RuntimeError('S16 GLB binary chunk is missing')
    binary = memoryview(blob)[offset+8:offset+8+binary_length]
    primitive = data['meshes'][SOURCE_MESH_INDEX]['primitives'][0]
    position_index = primitive['attributes']['POSITION']
    position = data['accessors'][position_index]
    indices = data['accessors'][primitive['indices']]
    if (position['count'], indices['count']//3, indices['count']) != SOURCE_TOPOLOGY:
        raise RuntimeError('S16 original paintbody source topology changed')

    def accessor_row(accessor_index, row, components):
        accessor = data['accessors'][accessor_index]
        view = data['bufferViews'][accessor['bufferView']]
        formats = {5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
        fmt, size = formats[accessor['componentType']]
        at = (view.get('byteOffset', 0)+accessor.get('byteOffset', 0)
              +row*view.get('byteStride', size*components))
        return struct.unpack_from('<'+fmt*components, binary, at)

    ids = tuple(int(accessor_row(primitive['indices'], SOURCE_TRIANGLE_INDEX*3+i, 1)[0])
                for i in range(3))
    if ids != SOURCE_VERTEX_IDS:
        raise RuntimeError('S16 source triangle 5479 no longer has its exact original indices')
    points = []
    for vertex_id in ids:
        x, y, z = accessor_row(position_index, vertex_id, 3)
        points.append((x, -z, y))  # glTF +Y up -> native car +Z up, nose -Y.
    if max(abs(a-b) for point, expected in zip(points, SOURCE_TRIANGLE_CAR_M)
           for a, b in zip(point, expected)) > 1e-10:
        raise RuntimeError('S16 source rear-quarter coordinates changed')
    normal = _unit(_cross(_sub(points[1], points[0]), _sub(points[2], points[0])))
    if normal[0] < 0:
        normal = tuple(-x for x in normal)
    if max(abs(a-b) for a, b in zip(normal, SOURCE_NORMAL_CAR)) > 1e-10:
        raise RuntimeError('S16 original outward surface normal changed')
    if abs(sum(SOURCE_BARYCENTRIC)-1.) > 1e-12 or min(SOURCE_BARYCENTRIC) <= 0:
        raise RuntimeError('S16 contact must remain strictly inside its source triangle')
    return {'source_sha256': SOURCE_SHA256, 'mesh_index': SOURCE_MESH_INDEX,
            'source_topology': list(SOURCE_TOPOLOGY), 'triangle_index': SOURCE_TRIANGLE_INDEX,
            'vertex_ids': list(ids), 'source_points_car_local_m': [list(p) for p in points],
            'barycentric': list(SOURCE_BARYCENTRIC), 'position_car_local_m': list(_surface_point(points)),
            'normal_car_local': list(normal)}


def match_native_triangle(car_points, polygons):
    """Match real positions and topology, not a mutable Blender polygon index."""
    if len(car_points) != SOURCE_TOPOLOGY[0] or len(polygons) != SOURCE_TOPOLOGY[1]:
        raise RuntimeError('S16 native body topology is not the original paintbody')
    candidates = []
    for source_point in SOURCE_TRIANGLE_CAR_M:
        ids = {i for i, point in enumerate(car_points)
               if max(abs(a-b) for a, b in zip(point, source_point)) <= SURFACE_MATCH_TOLERANCE_M}
        if not ids:
            raise RuntimeError('S16 selected native rear-quarter source point is missing or moved')
        candidates.append(ids)
    found = []
    for index, polygon in enumerate(polygons):
        if len(polygon) != 3:
            raise RuntimeError('S16 native paintbody is no longer triangulated')
        order = []
        for ids in candidates:
            matches = [int(i) for i in polygon if i in ids]
            if len(matches) != 1:
                break
            order.append(matches[0])
        if len(order) == 3 and len(set(order)) == 3:
            found.append((index, order))
    if len(found) != 1:
        raise RuntimeError('S16 source-point triangle match is absent or ambiguous')
    index, ids = found[0]
    points = [car_points[i] for i in ids]
    max_error = max(abs(a-b) for point, expected in zip(points, SOURCE_TRIANGLE_CAR_M)
                    for a, b in zip(point, expected))
    normal = _unit(_cross(_sub(points[1], points[0]), _sub(points[2], points[0])))
    if normal[0] < 0:
        normal = tuple(-x for x in normal)
    if max(abs(a-b) for a, b in zip(normal, SOURCE_NORMAL_CAR)) > 2e-5:
        raise RuntimeError('S16 matched native rear-quarter plane changed')
    return {'native_polygon_index': int(index), 'native_vertex_ids_in_source_order': ids,
            'native_points_car_local_m': [list(p) for p in points],
            'source_position_max_error_m': max_error,
            'position_car_local_m': list(_surface_point(points)),
            'normal_car_local': list(normal),
            'tangent_car_local': list(_unit(_sub(points[1], points[0])))}


def refine_s16_contacts(frame, vehicle, anchors):
    """Move only two existing hidden Empty guides; return JSON-safe evidence.

    Call after environment.py has created its ``extras`` locators, before
    ``_export_interactions`` and ``build_interaction_registry``.  The two
    dictionary entries and object IDs remain the same.  Root integration may
    read ``contacts`` to expose the exact surface normal/object/polygon IDs.
    """
    frame = int(frame)
    if not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        return {'schema': SCHEMA, 'applied': False, 'frame': frame,
                'reason': 'Only S16 frame293..332 is in scope'}

    import bpy
    from mathutils import Vector
    from .body_normal_refinement import _select_source_body, _mesh_fingerprints

    if vehicle.get('source_sha256') != SOURCE_SHA256 or vehicle['root'].get('vehicle_state') != 'clean':
        raise RuntimeError('S16 contact requires the verified clean E46')
    root = vehicle['root']
    ids = ('rear_panel_touch', 'beach_sit')
    if any(key not in anchors for key in ids):
        raise RuntimeError('Create both S16 canonical locators before contact refinement')
    targets = [anchors[key] for key in ids]
    for key, obj in zip(ids, targets):
        if (obj.type != 'EMPTY' or obj.data is not None or not obj.hide_render
                or obj.parent is not None or len(obj.children) or len(obj.constraints)):
            raise RuntimeError('S16 correction may move only the existing hidden world-space leaf Empty: '+key)
    bpy.context.view_layer.update()
    if (max(abs(float(root.matrix_world[i][3])-EXPECTED_VEHICLE_ORIGIN_M[i]) for i in range(3)) > 1e-6
            or max(abs(float(root.matrix_world[i][j])-(1. if i == j else 0.))
                   for i in range(3) for j in range(3)) > 1e-6):
        raise RuntimeError('S16 car/camera calibration must be reviewed after vehicle transform changes')

    source = verify_locked_source_triangle()
    body, selection = _select_source_body(vehicle['objects'])
    if body.get('sourcePart') != SOURCE_PART:
        raise RuntimeError('S16 triangle must be on original paintbody, not a derived roof copy')
    car_matrix = root.matrix_world.inverted() @ body.matrix_world
    car_points = [tuple(car_matrix @ vert.co) for vert in body.data.vertices]
    native = match_native_triangle(car_points, [tuple(p.vertices) for p in body.data.polygons])
    surface_world = root.matrix_world @ Vector(native['position_car_local_m'])
    normal_world = (root.matrix_world.to_3x3().inverted().transposed()
                    @ Vector(native['normal_car_local'])).normalized()
    tangent_world = (root.matrix_world.to_3x3() @ Vector(native['tangent_car_local'])).normalized()
    body_before = _mesh_fingerprints(body.data)
    object_names_before = sorted(obj.name for obj in bpy.context.scene.objects)
    protected = {obj.name: (obj.type, obj.data.as_pointer() if obj.data else None,
                            tuple(value for row in obj.matrix_world for value in row), bool(obj.hide_render))
                 for obj in bpy.context.scene.objects if obj not in targets}
    before = {key: list(obj.matrix_world.translation) for key, obj in zip(ids, targets)}

    contact, seated = targets
    contact.location = surface_world
    seated.location = SEATED_ROOT_WORLD_M
    for obj in targets:
        obj['status'] = STATUS
        obj['calibration_status'] = STATUS
        obj['reference_frame_start'] = FRAME_RANGE[0]
        obj['reference_frame_end'] = FRAME_RANGE[1]
        obj['source_frame_zero_based'] = 329
        obj['coordinate_space'] = 'world'
    contact['interaction_role'] = 'Exact native outer rear-quarter surface inside observed screen-right palm footprint; anatomical hand/pose unapproved'
    contact['contact_inference'] = 'F309/F329 palm footprint; selected source-triangle point is exact, hand articulation/contact timing remain candidate'
    contact['basis'] = 'NATIVE_OUTER_PANEL_TRIANGLE; Empty basis is unchanged, explicit surface normal is separate'
    contact['surface_object_id'] = body.name
    contact['surface_polygon_index'] = native['native_polygon_index']
    contact['source_triangle_index'] = SOURCE_TRIANGLE_INDEX
    contact['surface_normal_world'] = list(normal_world)
    contact['surface_tangent_world'] = list(tangent_world)
    contact['surface_point_car_local_m'] = native['position_car_local_m']
    contact['source_barycentric'] = list(SOURCE_BARYCENTRIC)
    seated['interaction_role'] = 'Ground seated-root candidate from observed body-base pixel260,1460; not an anatomical hip or sole'
    seated['contact_inference'] = 'Source body-base backprojection onto native horizontal floorZ0; pelvis/legs/hand reach require pose QA'
    seated['basis'] = 'OBSERVED_SCREEN_BODY_BASE_ON_NATIVE_GROUND_Z0'
    seated['surface_normal_world'] = [0., 0., 1.]
    seated['surface_tangent_world'] = [1., 0., 0.]
    bpy.context.view_layer.update()

    if sorted(obj.name for obj in bpy.context.scene.objects) != object_names_before:
        raise RuntimeError('S16 locator-only helper changed scene objects')
    for name, expected in protected.items():
        obj = bpy.context.scene.objects[name]
        actual = (obj.type, obj.data.as_pointer() if obj.data else None,
                  tuple(value for row in obj.matrix_world for value in row), bool(obj.hide_render))
        if actual != expected:
            raise RuntimeError('S16 locator correction altered a protected scene object: '+name)
    if _mesh_fingerprints(body.data) != body_before:
        raise RuntimeError('S16 locator correction altered body geometry/UV/material assignments')
    if anchors['rear_panel_touch'] is not contact or anchors['beach_sit'] is not seated:
        raise RuntimeError('S16 canonical locator aliases were replaced')

    contacts = {
        'rear_panel_touch': {
            'object_id': contact.name, 'surface_object_id': body.name,
            'surface_polygon_index': native['native_polygon_index'],
            'source_triangle_index': SOURCE_TRIANGLE_INDEX,
            'source_barycentric': list(SOURCE_BARYCENTRIC),
            'world_xyz_m': list(contact.matrix_world.translation),
            'car_local_xyz_m': native['position_car_local_m'],
            'normal_world': list(normal_world), 'normal_car_local': native['normal_car_local'],
            'tangent_world': list(tangent_world),
            'surface_normal_basis': 'EXACT_NATIVE_SOURCE_TRIANGLE_INTERIOR',
            'reference_footprint_point_px': [574., 1044.],
            'status': STATUS,
        },
        'beach_sit': {
            'object_id': seated.name, 'world_xyz_m': list(seated.matrix_world.translation),
            'normal_world': [0., 0., 1.], 'tangent_world': [1., 0., 0.],
            'surface_normal_basis': 'NATIVE_HORIZONTAL_GROUND_Z0',
            'reference_body_base_px': [260., 1460.],
            'status': 'GROUND_ROOT_CANDIDATE_PENDING_CHARACTER_POSE_QA',
        },
    }
    return {
        'schema': SCHEMA, 'applied': True, 'frame': frame, 'frame_range': list(FRAME_RANGE),
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'reference_sha256': REFERENCE_SHA256, 'reference_frames': [309, 329],
        'locked_source_proof': source, 'native_body_selection': selection,
        'native_triangle_match': native, 'contacts': contacts,
        'previous_world_positions_m': before,
        'canonical_aliases_and_object_ids_preserved': True,
        'protected_scene_object_count': len(protected),
        'all_render_object_data_ids_transforms_visibility_unchanged': True,
        'body_geometry_topology_uv_material_fingerprints_unchanged': True,
        'body_fingerprints': body_before,
        'render_objects_created': 0, 'character_artwork_created': False,
        'camera_lighting_material_geometry_edits': False,
        'limits': ['Native source-surface match is not character-contact or visual approval.',
                   'Footprint selection and seated-root depth are source-constrained candidates; no anatomical handedness is asserted.',
                   'Small observed hand pose variation309..329 remains for character integration.'],
        'status': STATUS,
    }
