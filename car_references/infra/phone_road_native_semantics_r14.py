"""Read-only native E46 correspondences for the S07 -> S08 editor.

The eight IDs are physical mesh landmarks, never source-film coordinates.
S07 first projects them through the actual same-frame auxiliary camera, then
through the actual screen's loop-UV affine plane and the restored main camera.
S08 uses its actual main camera directly. No scene state is assigned, no
image pixels are read, and no Blender render is requested by this helper.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np


SCHEMA = 'V01_S07_S08_NATIVE_MESH_SEMANTICS_R14'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
GLASS_SOURCE_PART = 'Object_129/glass-side-front_64/GLTF_SceneRootNode/root/Sketchfab_model'
# Exact glTF mesh 18 / POSITION accessor coordinates, converted Y-up -> Z-up.
# Window removal reindexes native vertices, so the old indices identify the
# licensed source only. Native points are found and read again at capture.
WINDSCREEN = (
    ('windscreen_upper_driver', 136, (.5134908556938171, -.2289530336856842, 1.2755894660949707)),
    ('windscreen_upper_passenger', 163, (-.5134907364845276, -.2289530336856842, 1.2755894660949707)),
)
LANDMARK_IDS = tuple(sorted((
    'halo_outer_driver', 'halo_outer_passenger',
    'halo_inner_driver', 'halo_inner_passenger',
    'fog_diffuser_driver', 'fog_diffuser_passenger',
    'windscreen_upper_driver', 'windscreen_upper_passenger',
)))


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _finite(value, shape, label):
    result = np.asarray(value, dtype=np.float64)
    if result.shape != shape or not np.isfinite(result).all():
        raise RuntimeError('Invalid finite native ' + label)
    return result


def affine_uv_plane(uv, points):
    """Solve UV -> world metres using every actual polygon loop, read-only.

    The solve verifies the whole surface, rather than assuming design bounds
    or fitting only three corners of a potentially warped screen.
    """
    uv, points = np.asarray(uv, dtype=np.float64), np.asarray(points, dtype=np.float64)
    if (uv.ndim != 2 or uv.shape[1] != 2 or points.shape != (len(uv), 3)
            or len(uv) < 3 or not np.isfinite(uv).all() or not np.isfinite(points).all()):
        raise RuntimeError('Native screen loops must have finite UV and world coordinates')
    design = np.c_[uv, np.ones(len(uv))]
    if np.linalg.matrix_rank(design) != 3 or np.linalg.cond(design) > 1.e5:
        raise RuntimeError('Native screen UV does not span a stable affine plane')
    coefficients = np.linalg.lstsq(design, points, rcond=None)[0]
    residual = np.linalg.norm(design @ coefficients-points, axis=1)
    lengths = np.linalg.norm(coefficients[:2], axis=1)
    area = float(np.linalg.norm(np.cross(*coefficients[:2])))
    if min(lengths) < 1.e-6 or area < 1.e-10 or float(residual.max()) > 2.e-6:
        raise RuntimeError('Native screen is not one nondegenerate affine UV plane')
    return coefficients, {
        'loop_count': len(uv), 'uv_min': uv.min(0).tolist(), 'uv_max': uv.max(0).tolist(),
        'matrix_uv1_to_world_m': coefficients.tolist(),
        'all_loop_max_residual_m': float(residual.max()),
        'uv_unit_edge_lengths_m': lengths.tolist(), 'uv_unit_parallelogram_area_m2': area,
    }


def _components(vertex_count, polygons):
    adjacent = [set() for _ in range(vertex_count)]
    for polygon in polygons:
        for a, b in zip(polygon, polygon[1:]+polygon[:1]):
            adjacent[a].add(b); adjacent[b].add(a)
    seen, result = set(), []
    for start in range(vertex_count):
        if start in seen:
            continue
        stack, members = [start], []
        seen.add(start)
        while stack:
            index = stack.pop(); members.append(index)
            other = adjacent[index]-seen
            seen.update(other); stack.extend(other)
        result.append(sorted(members))
    return result


def _triangle_centroid(points, triangles):
    points, triangles = np.asarray(points, float), np.asarray(triangles, int)
    if triangles.ndim != 2 or triangles.shape[1] != 3 or not len(triangles):
        raise RuntimeError('Native fog diffuser must retain actual triangles')
    v = points[triangles]
    areas = .5*np.linalg.norm(np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0]), axis=1)
    if not np.isfinite(areas).all() or float(areas.sum()) <= 1.e-8:
        raise RuntimeError('Native fog diffuser has no finite surface area')
    return np.average(v.mean(1), axis=0, weights=areas), float(areas.sum())


def _descends_from(obj, root):
    parent = obj.parent
    while parent is not None:
        if parent == root:
            return True
        parent = parent.parent
    return False


def _one(values, label):
    values = list(values)
    if len(values) != 1:
        raise RuntimeError('Missing or ambiguous native ' + label)
    return values[0]


def _mesh_state(obj):
    mesh = obj.data
    return {'object': obj.name, 'mesh': mesh.name,
        'vertices': [list(v.co) for v in mesh.vertices],
        'polygons': [list(p.vertices) for p in mesh.polygons],
        'uv': [(layer.name, [list(row.uv) for row in layer.data]) for layer in mesh.uv_layers],
        'materials': [m.name if m else None for m in mesh.materials],
        'material_indices': [p.material_index for p in mesh.polygons]}


def _native_points(scene):
    """Read current actual mesh vertices and complete parent world matrices."""
    root = _one((ob for ob in scene.objects if ob.get('asset_source_sha256') == SOURCE_SHA256
                 and ob.get('vehicle_state') == 'clean'), 'clean licensed E46 root')
    owned = [ob for ob in scene.objects if ob.type == 'MESH' and _descends_from(ob, root)]
    halo = _one((ob for ob in owned if ob.name.startswith('V01 CLEAN SOURCE-ALIGNED WARM HALOS')),
                'source-aligned halo mesh')
    fog = _one((ob for ob in owned if ob.get('object_id') == 'e46_fog_inner_diffuser_r13'),
               'licensed fog inner diffuser')
    if fog.get('source_asset_sha256') != SOURCE_SHA256:
        raise RuntimeError('Native fog derivative is not bound to the same licensed E46 asset')
    glass = _one((ob for ob in owned if ob.get('sourcePart') == GLASS_SOURCE_PART),
                 'original front-glass owner')
    objects = [halo, fog, glass]
    if any(ob.hide_render or any(mod.show_render for mod in ob.modifiers) for ob in objects):
        raise RuntimeError('Semantic source geometry is hidden or changed by an unevaluated modifier')
    to_car = {ob.name: root.matrix_world.inverted() @ ob.matrix_world for ob in objects}
    points = {ob.name: np.array([list(to_car[ob.name] @ v.co) for v in ob.data.vertices])
              for ob in objects}
    rows = []

    def add(identity, obj, local, kind, detail):
        from mathutils import Vector
        world = obj.matrix_world @ Vector(tuple(float(v) for v in local))
        car = root.matrix_world.inverted() @ world
        rows.append({'id': identity, 'world_m': list(world), 'car_local_m': list(car),
                     'owner': obj.name, 'mesh': obj.data.name,
                     'owner_world_matrix': [list(row) for row in obj.matrix_world],
                     'definition': kind, **detail})

    # Each actual primary annulus has two complete 96-point rings. The two
    # additional inner projector rings are separate smaller components.
    mesh = halo.data
    polygons = [list(p.vertices) for p in mesh.polygons]
    groups = _components(len(mesh.vertices), polygons)
    if len(groups) != 6 or any(len(group) != 192 for group in groups):
        raise RuntimeError('Actual source-aligned halo topology differs from six 96-segment annuli')
    records = json.loads(root['vehicle_diagnostics_json'])['clean_front_optics']['thin_source_aligned_annuli']
    if len(records) != 6:
        raise RuntimeError('Native halo provenance differs from actual annuli')
    for group in groups:
        local = np.array([list(mesh.vertices[i].co) for i in group])
        car = points[halo.name][group]
        centre = car.mean(0)
        radii = np.linalg.norm(car-centre, axis=1)
        radius = float(np.mean(radii))
        if radius < .04:
            continue
        outer = abs(centre[0]) > .52
        identity = 'halo_'+('outer_' if outer else 'inner_')+('driver' if centre[0] > 0 else 'passenger')
        expected_radius = .0505 if outer else .0485
        matching = [r for r in records if abs(float(r['radius'])-expected_radius) < 1.e-7
                    and math.dist(r['source_center'], centre) < .001]
        record = _one(matching, identity+' provenance')
        expected = np.asarray(record['source_center'])+.0003*np.asarray(record['source_plane_normal'])
        if abs(radius-expected_radius) > 2.5e-5 or np.linalg.norm(centre-expected) > 2.5e-5:
            raise RuntimeError('Actual primary halo moved from its recorded source-centred annulus')
        add(identity, halo, local.mean(0), 'MEAN_OF_ACTUAL_COMPLETE_PRIMARY_ANNULUS_VERTICES',
            {'vertex_indices': group, 'mean_radius_car_m': radius,
             'licensed_source_center_car_m': record['source_center'],
             'native_surface_clearance_m': .0003})

    mesh = fog.data
    if (len(mesh.vertices), len(mesh.polygons)) != (71, 109):
        raise RuntimeError('Native fog diffuser lost its licensed 71-vertex / 109-face surface')
    local = np.array([list(v.co) for v in mesh.vertices])
    car = points[fog.name]
    for sign, side in ((1., 'driver'), (-1., 'passenger')):
        face_ids = [p.index for p in mesh.polygons if all(sign*car[i, 0] > .5 for i in p.vertices)]
        triangles = [list(mesh.polygons[i].vertices) for i in face_ids]
        centre, area = _triangle_centroid(local, triangles)
        add('fog_diffuser_'+side, fog, centre, 'AREA_WEIGHTED_CENTROID_OF_ACTUAL_DIFFUSER_TRIANGLES',
            {'polygon_indices': face_ids, 'surface_area_object_m2': area,
             'source_asset_sha256': fog.get('source_asset_sha256'),
             'inner_surface_construction_is_inferred': True})
    if sum(len(row['polygon_indices']) for row in rows if row['id'].startswith('fog_')) != len(mesh.polygons):
        raise RuntimeError('A native fog triangle spans or lies outside the two original lamp sides')

    for identity, old_index, source_point in WINDSCREEN:
        distances = np.linalg.norm(points[glass.name]-np.asarray(source_point), axis=1)
        matches = np.flatnonzero(distances <= 2.5e-5)
        index = int(_one(matches, identity+' retained source vertex'))
        add(identity, glass, glass.data.vertices[index].co, 'ACTUAL_RETAINED_ORIGINAL_WINDSCREEN_VERTEX',
            {'native_vertex_index': index, 'source_glTF_mesh_index': 18,
             'source_glTF_vertex_index': old_index, 'source_car_m': list(source_point),
             'native_source_coordinate_error_m': float(distances[index]),
             'native_index_may_differ_after_driver_window_removal': True})
    if tuple(sorted(row['id'] for row in rows)) != LANDMARK_IDS:
        raise RuntimeError('Native semantic IDs differ from the complete eight-landmark contract')
    return sorted(rows, key=lambda row: row['id']), root, objects


def _camera_record(camera, scene):
    if camera is None or camera.type != 'CAMERA' or camera.data.type != 'PERSP':
        raise RuntimeError('Native semantics requires an actual perspective camera')
    data = camera.data
    return {'object': camera.name, 'world_matrix': [list(row) for row in camera.matrix_world],
        'type': data.type, 'lens_mm': float(data.lens), 'sensor_fit': data.sensor_fit,
        'sensor_width_mm': float(data.sensor_width), 'sensor_height_mm': float(data.sensor_height),
        'shift': [float(data.shift_x), float(data.shift_y)],
        'clip_range_m': [float(data.clip_start), float(data.clip_end)],
        'view_frame_local': [list(v) for v in data.view_frame(scene=scene)]}


def _scene_snapshot(scene, objects):
    import bpy
    return _sha({'camera': scene.camera.name if scene.camera else None,
        'frame': [scene.frame_current, float(scene.frame_subframe)],
        'render': [scene.render.resolution_x, scene.render.resolution_y,
                   scene.render.resolution_percentage, scene.render.pixel_aspect_x,
                   scene.render.pixel_aspect_y, scene.render.use_border,
                   scene.render.use_crop_to_border, scene.render.use_motion_blur,
                   scene.render.motion_blur_shutter],
        'objects': sorted((ob.name, ob.type, ob.parent.name if ob.parent else None,
            [float(v) for row in ob.matrix_world for v in row], bool(ob.hide_render),
            bool(ob.hide_viewport)) for ob in scene.objects),
        'resources': {name: [(x.name, x.as_pointer()) for x in getattr(bpy.data, name)]
                      for name in ('images', 'meshes', 'materials', 'objects', 'worlds', 'cameras')},
        'cameras': [_camera_record(ob, scene) for ob in scene.objects if ob.type == 'CAMERA'],
        'semantic_meshes': [_mesh_state(ob) for ob in objects]})


def _screen_mapping(scene, frame):
    import bpy
    image = bpy.data.images.get(scene.get('auxiliary_image', ''))
    if (scene.get('auxiliary_origin') != 'OWN_GITHUB_BLENDER_RENDER'
            or scene.get('auxiliary_source_frame_zero_based') != frame
            or image is None or list(image.size) != [360, 640]
            or not image.is_float or image.colorspace_settings.name != 'Linear Rec.709'
            or image.get('source_frame_zero_based') != frame
            or image.get('source_exr_sha256') != scene.get('auxiliary_exr_sha256')
            or not image.packed_file):
        raise RuntimeError('S07 semantic projection must follow its completed same-frame native auxiliary pass')
    packed_sha = hashlib.sha256(image.packed_file.data).hexdigest()
    if packed_sha != scene.get('auxiliary_exr_sha256'):
        raise RuntimeError('S07 actual packed auxiliary image does not match its completed native receipt')
    matches = []
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        for material in ob.data.materials:
            if material and material.use_nodes:
                for node in material.node_tree.nodes:
                    if node.type == 'TEX_IMAGE' and node.image == image:
                        matches.append((ob, material, node))
    screen, material, texture = _one(matches, 'same-frame capture screen material')
    if any(mod.show_render for mod in screen.modifiers) or screen.hide_render:
        raise RuntimeError('Native phone screen is hidden or has an unevaluated geometry modifier')
    if len(screen.data.materials) != 1 or any(p.material_index != 0 for p in screen.data.polygons):
        raise RuntimeError('Native screen capture no longer owns the full single-material surface')
    inputs = list(texture.inputs['Vector'].links)
    if (len(inputs) != 1 or inputs[0].from_node.type != 'UVMAP'
            or inputs[0].from_socket.name != 'UV' or texture.projection != 'FLAT'):
        raise RuntimeError('Native screen requires actual direct loop UV, without a hidden image mapping transform')
    uv_name = inputs[0].from_node.uv_map
    uv_layer = screen.data.uv_layers.get(uv_name)
    if uv_layer is None or len(uv_layer.data) != len(screen.data.loops):
        raise RuntimeError('Native screen texture does not name its complete loop-UV layer')
    uv, points = [], []
    for loop in screen.data.loops:
        uv.append(list(uv_layer.data[loop.index].uv))
        points.append(list(screen.matrix_world @ screen.data.vertices[loop.vertex_index].co))
    coefficients, proof = affine_uv_plane(uv, points)
    proof.update({'screen_object': screen.name, 'screen_mesh': screen.data.name,
        'screen_world_matrix': [list(row) for row in screen.matrix_world],
        'uv_layer': uv_name, 'material': material.name, 'texture': texture.name,
        'image': image.name, 'auxiliary_exr_sha256': image['source_exr_sha256'],
        'packed_native_exr_sha256_verified': packed_sha,
        'auxiliary_image_size': list(image.size), 'pixels_read': False,
        'uv_origin': 'ACTUAL_NATIVE_LOOP_UV; Blender normalized camera x/y is bottom-left',
        'reference_bounds_or_source_pixels_used': False})
    return coefficients, proof, screen


def _screen_contains_uv(screen, uv_name, point):
    """Verify the projected sample lies on a real UV triangle of the glass."""
    layer = screen.data.uv_layers[uv_name]
    q = np.asarray(point, dtype=np.float64)
    for face in screen.data.polygons:
        corners = np.array([list(layer.data[i].uv) for i in face.loop_indices])
        if len(corners) != 3:
            raise RuntimeError('Native phone screen must retain its original triangulation')
        a, b, c = corners
        basis = np.column_stack((b-a, c-a))
        if abs(np.linalg.det(basis)) < 1.e-14:
            continue
        u, v = np.linalg.solve(basis, q-a)
        if min(u, v, 1.-u-v) >= -1.e-6:
            return True
    return False


def capture(scene, metadata, frame):
    """Return JSON-safe native observations without assigning scene state."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    if type(frame) is not int or metadata.get('frame') != frame or scene.get('reference_frame') != frame:
        raise RuntimeError('Native semantics requires matching integral absolute frame metadata')
    shot = metadata.get('shot_id')
    if shot not in ('V01_S07', 'V01_S08') or scene.get('shot_id') != shot:
        raise RuntimeError('Native semantics is restricted to the actual S07/S08 component identities')
    if scene.frame_current != frame or abs(scene.frame_subframe) > 1.e-8:
        raise RuntimeError('Native semantics must use the central absolute frame, without advancing animation')
    render = scene.render
    if (abs(render.resolution_x/render.resolution_y-9./16.) > 1.e-8
            or abs(render.pixel_aspect_x-1.)+abs(render.pixel_aspect_y-1.) > 1.e-7
            or render.use_border or render.use_crop_to_border):
        raise RuntimeError('Native image gate must be complete square-pixel 9:16 for both camera passes')
    main = scene.camera
    main_camera = _camera_record(main, scene)
    rows, root, objects = _native_points(scene)
    auxiliary, mapping, screen_proof = None, None, None
    if shot == 'V01_S07':
        auxiliary = scene.objects.get(scene.get('auxiliary_camera', ''))
        if auxiliary is None or auxiliary == main:
            raise RuntimeError('S07 requires the restored main camera and its distinct actual auxiliary camera')
        auxiliary_camera = _camera_record(auxiliary, scene)
        mapping, screen_proof, screen = _screen_mapping(scene, frame)
        objects.append(screen)
    else:
        auxiliary_camera = None
    before = _scene_snapshot(scene, objects)
    for row in rows:
        world = Vector(tuple(row['world_m']))
        if auxiliary is not None:
            uvz = world_to_camera_view(scene, auxiliary, world)
            _finite(uvz, (3,), 'auxiliary projection')
            if uvz.z <= 0 or not 0. <= uvz.x <= 1. or not 0. <= uvz.y <= 1.:
                raise RuntimeError('S07 landmark lies outside the native capture image or behind its camera')
            if not _screen_contains_uv(screen, screen_proof['uv_layer'], (uvz.x, uvz.y)):
                raise RuntimeError('S07 projected landmark falls outside the actual native screen surface')
            screen_world = np.array((uvz.x, uvz.y, 1.)) @ mapping
            row['auxiliary_uv_and_depth_m'] = list(uvz)
            row['screen_world_m'] = screen_world.tolist()
            world = Vector(tuple(float(v) for v in screen_world))
        projected = world_to_camera_view(scene, main, world)
        _finite(projected, (3,), 'main-camera projection')
        if projected.z <= 0:
            raise RuntimeError('Native semantic landmark lies behind the main camera')
        row['main_uv_and_depth_m'] = list(projected)
        row['pixel1080'] = [float(projected.x)*1080., (1.-float(projected.y))*1920.]
    pixels = np.array([row['pixel1080'] for row in rows])
    rank = int(np.linalg.matrix_rank(np.c_[np.ones(len(pixels)), pixels]))
    distances = np.linalg.norm(pixels[:, None]-pixels[None, :], axis=2)+np.eye(len(pixels))*1.e9
    if rank != 3 or float(distances.min()) <= 1.:
        raise RuntimeError('Native car landmark geometry is degenerate or collapses in projection')
    after = _scene_snapshot(scene, objects)
    if before != after:
        raise RuntimeError('Read-only semantic capture changed native scene state')
    return {'schema': SCHEMA, 'shot': shot, 'frame_zero_based': frame,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_asset_sha256': SOURCE_SHA256, 'landmarks': rows,
        'source_asset_license': 'CC-BY-4.0', 'source_asset_author': 'Marcio Meireles / MMC Works',
        'landmark_ids': list(LANDMARK_IDS), 'coordinate_gate': [1080, 1920],
        'native_render_size': [render.resolution_x, render.resolution_y],
        'native_resolution_percentage': render.resolution_percentage,
        'main_camera': main_camera, 'auxiliary_camera': auxiliary_camera,
        'screen_mapping': screen_proof,
        'vehicle_root': root.name, 'vehicle_root_world_matrix': [list(row) for row in root.matrix_world],
        'affine_rank_2d': rank, 'minimum_pair_separation_px1080': float(distances.min()),
        'scene_state_sha256_before': before, 'scene_state_sha256_after': after,
        'semantic_mesh_sha256': {ob.name: _sha(_mesh_state(ob)) for ob in objects},
        'scene_mutated': False, 'reference_pixels_used': False, 'image_pixels_read': False,
        'geometry_visibility_or_character_occlusion_pass': False,
        'landmark_motion_blur_basis': 'Central native frame; this helper does not change or integrate the scene shutter',
        'status': 'ACTUAL_NATIVE_GEOMETRY_OBSERVATIONS_NOT_VISUAL_OR_MOTION_ACCEPTANCE'}
