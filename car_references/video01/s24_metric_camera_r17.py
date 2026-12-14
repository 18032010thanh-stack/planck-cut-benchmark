"""Inactive S24 absolute-camera/ground research canary, F606/614/622 only.

The common city remains fixed.  A single declared camera solve retains the
R12 lens track and pitch.  The unchanged licensed foreground wheel follows a
late straight rolling interval on evaluated road triangles.  Only the seller
depth guide and retained cash receive a grounded uniform similarity, +5.2637%
in metric scale; the authored actor must be built afterwards at that depth.

This is not a production camera: far-context holdouts still disagree.  It is
deliberately not called by environment.py, crash_debris.py, or a request.
Native execution, including contact probes, is restricted to GitHub Blender.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from copy import deepcopy
from pathlib import Path

SCHEMA = 'V01_S24_FIXED_WORLD_METRIC_CAMERA_R17_RESEARCH_CANARY'
DECLARATION = 's24_metric_camera_r17_json'
ALLOWED_FRAMES = (606, 614, 622)
OLD_CAMERA = (2.1, -3.55, 1.59)
NEW_CAMERA = (1.6886206854676145, -3.55, 1.6663231436284245)
YAW_DELTA = -0.02795070336291134
STAND_PLANE_Z = .14
SELLER_SIMILARITY = (NEW_CAMERA[2]-STAND_PLANE_Z)/(OLD_CAMERA[2]-STAND_PLANE_Z)
WHEEL_XY_606 = (.5967547107344835, 5.774261210526848)
WHEEL_XY_622 = (.44656772693360547, 9.03733885446046)
WHEEL_RADIUS_M = .320331991
WHEEL_SPIN_606 = -18.6507625579834
WHEEL_GEOMETRY_PIN = '034e07eb5f270d9f8854467fd2dadfe2c4e749bc11565442c716db8f0a9ad1de'
CONTACT_CLEARANCE_M = .000025
MESH_MATRIX_ENTRY_LIMIT = 2e-6
SURFACES = ('Sale road continuous surface', 'Sale near curb',
            'Sale near concrete gutter', 'Sale sidewalk slab')
CAMERA_PIN = 'd2668b8567f77440d8b246f778d1dac396dbbed97d6fd75df83be4490caca647'
QA_PINS = {
    'PREDECLARED_METRIC_CAMERA_SOLVE.json': 'f59d05f3b2395f5528ed8fd32c3981c2d9c81d130cbe56ae69e08a42bf0c97cd',
    'METRIC_CAMERA_SOLVE_RESULT.json': '2d5cbf625a49d4cfb0ef5adc7a4a9428e193c3325d7ba2729e7633ef6c431602',
    'CONTEXT_AND_SUPPORT_HOLDOUT.json': 'aacd3854b2cb56deb733a84e1bbadc3ca9dc064ec31836b5d93c3476d5ecf353',
}


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def _matrix(obj):
    return [[float(v) for v in row] for row in obj.matrix_world]


def _matrix_error(a, b):
    return max(abs(float(x)-float(y)) for ra, rb in zip(a, b) for x, y in zip(ra, rb))


def _runtime():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('R17 native camera/contact research executes in GitHub Blender only')


def verify_provenance():
    """Pure file verification; no Blender execution or source raster required."""
    root = Path(__file__).resolve().parents[1]
    paths = {str(root/'video01/reaction_context_refinement.py'): CAMERA_PIN}
    paths.update({str(root/'qa/s24_ground_camera_r17'/name): digest
                  for name, digest in QA_PINS.items()})
    checked = {}
    for name, expected in paths.items():
        actual = hashlib.sha256(Path(name).read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError('R17 declared camera solve/provenance changed: '+name)
        checked[str(Path(name).relative_to(root))] = actual
    return checked


def late_wheel_pose(frame):
    """One late interval, not an inferred pre-606 landing or crash force."""
    frame = float(frame)
    if not math.isfinite(frame) or not 606 <= frame <= 622:
        raise ValueError('R17 metric route is declared only for F606..622')
    phase = (frame-606.)/16.
    delta = tuple(b-a for a, b in zip(WHEEL_XY_606, WHEEL_XY_622))
    distance = math.hypot(*delta)
    return {'world_xy_m': [a+phase*d for a, d in zip(WHEEL_XY_606, delta)],
            'rotation_xyz_radians': [WHEEL_SPIN_606-phase*distance/WHEEL_RADIUS_M,
                                      0., math.atan2(-delta[0], delta[1])],
            'nominal_source_radius_m': WHEEL_RADIUS_M,
            'distance_from_606_m': phase*distance,
            'speed_m_s': distance*24./16.,
            'vertical_pose': 'ACTUAL_EVALUATED_ROAD_SUPPORT_NOT_HARDCODED_Z',
            'unfitted_holdout': frame == 614.}


def _camera_state(camera):
    return {'matrix_world': _matrix(camera), 'lens_mm': float(camera.data.lens),
            'sensor': [camera.data.sensor_fit, float(camera.data.sensor_width),
                       float(camera.data.sensor_height)],
            'shift': [float(camera.data.shift_x), float(camera.data.shift_y)],
            'dof': [bool(camera.data.dof.use_dof), float(camera.data.dof.focus_distance),
                    float(camera.data.dof.aperture_fstop)]}


def _mesh_states(objects):
    from .tire_surface_r15 import geometry_signature, material_signature
    states = {}
    for obj in sorted(objects, key=lambda o: o.name):
        if obj.type != 'MESH':
            continue
        if (obj.parent is None or obj.parent_type != 'OBJECT' or obj.parent_bone
                or len(obj.constraints)):
            raise RuntimeError('R17 mesh proof requires unconstrained object parenting: '+obj.name)
        materials = []
        for slot in obj.material_slots:
            mat = slot.material
            materials.append(None if mat is None else {
                'name': mat.name,
                'signature': material_signature(mat) if mat.use_nodes else
                    _sha({'diffuse_color': list(mat.diffuse_color),
                          'roughness': mat.roughness, 'metallic': mat.metallic})})
        states[obj.name] = {'geometry_uv_normals_slots_sha256': geometry_signature(obj.data),
                            'materials': materials,
                            'authored_transform': {
                                'parent': obj.parent.name, 'parent_type': obj.parent_type,
                                'parent_bone': obj.parent_bone, 'constraint_count': len(obj.constraints),
                                'matrix_basis': [list(row) for row in obj.matrix_basis],
                                'matrix_parent_inverse': [list(row) for row in obj.matrix_parent_inverse]},
                            'derived_transform': {
                                'matrix_local': [list(row) for row in obj.matrix_local],
                                'matrix_world': _matrix(obj),
                                'parent_world': _matrix(obj.parent)}}
    return states


def _matrix_product(a, b):
    return [[sum(float(a[i][k])*float(b[k][j]) for k in range(4))
             for j in range(4)] for i in range(4)]


def _require_mesh_states(before, after, phase):
    """Keep authored data exact; admit derived rounding only with native evidence.

    Blender4.3.2 computes matrix_local with a float inverse(parent_world) times
    object_world. Moving a parent can change those derived last bits without
    changing child transforms. This guard still rejects an unproven difference:
    both actual worlds and derived locals must independently match the exact
    authored basis/parent-inverse composition within the existing matrix bound.
    """
    exact_keys = ('geometry_uv_normals_slots_sha256', 'materials', 'authored_transform')
    report = {'schema': 'R17_EXACT_AUTHORED_MESH_BOUNDED_DERIVED_MATRIX_GUARD_R01',
              'phase': phase, 'matrix_entry_limit': MESH_MATRIX_ENTRY_LIMIT,
              'immutable_fields_exact': False, 'native_transform_equations_pass': False,
              'mesh_checks': {}, 'failures': []}
    if set(before) != set(after):
        report['failures'].append({'mesh_roster': {'before': sorted(before), 'after': sorted(after)}})
    for name in sorted(set(before) & set(after)):
        old, new = before[name], after[name]
        changed = [key for key in exact_keys if old.get(key) != new.get(key)]
        row = {'immutable_fields_changed': changed, 'matrix_local_changed_entries': []}
        report['mesh_checks'][name] = row
        if changed:
            report['failures'].append({'object': name, 'immutable_fields_changed': changed})
        for label, state in (('before', old), ('after', new)):
            authored = state['authored_transform']; observed = state['derived_transform']
            matrices = [authored['matrix_basis'], authored['matrix_parent_inverse'],
                        observed['matrix_local'], observed['matrix_world'], observed['parent_world']]
            if any(len(m) != 4 or any(len(r) != 4 or any(not math.isfinite(float(v)) for v in r)
                                    for r in m) for m in matrices):
                report['failures'].append({'object': name, 'phase': label, 'invalid_matrix': True})
                continue
            if (authored['parent_type'] != 'OBJECT' or authored['parent_bone']
                    or authored['constraint_count'] != 0 or not authored['parent']):
                report['failures'].append({'object': name, 'phase': label, 'unsupported_parenting': True})
            local = _matrix_product(authored['matrix_parent_inverse'], authored['matrix_basis'])
            world = _matrix_product(observed['parent_world'], local)
            local_error = _matrix_error(observed['matrix_local'], local)
            world_error = _matrix_error(observed['matrix_world'], world)
            row[label+'_local_authored_composition_error'] = local_error
            row[label+'_world_authored_composition_error'] = world_error
            if max(local_error, world_error) > MESH_MATRIX_ENTRY_LIMIT:
                report['failures'].append({'object': name, 'phase': label,
                    'local_composition_error': local_error, 'world_composition_error': world_error})
        old_local = old['derived_transform']['matrix_local']
        new_local = new['derived_transform']['matrix_local']
        if (len(old_local) == len(new_local) == 4
                and all(len(r) == 4 for r in old_local+new_local)):
            for i in range(4):
                for j in range(4):
                    a, b = float(old_local[i][j]), float(new_local[i][j])
                    if math.isfinite(a) and math.isfinite(b) and a != b:
                        row['matrix_local_changed_entries'].append(
                            {'row': i, 'column': j, 'before': a, 'after': b, 'absolute_delta': abs(a-b)})
            maximum = max((e['absolute_delta'] for e in row['matrix_local_changed_entries']), default=0.)
            row['maximum_matrix_local_delta'] = maximum
            if maximum > MESH_MATRIX_ENTRY_LIMIT:
                report['failures'].append({'object': name, 'matrix_local_delta': maximum})
    if report['failures']:
        report['status'] = 'FAIL_UNPROVEN_MESH_OR_TRANSFORM_CHANGE'
        print('R17_MESH_GUARD '+json.dumps(report, sort_keys=True), flush=True)
        raise RuntimeError('R17 mesh preservation failed: '+json.dumps(report['failures'], sort_keys=True))
    report['immutable_fields_exact'] = True
    report['native_transform_equations_pass'] = True
    report['status'] = 'PASS_EXACT_AUTHORED_DATA_AND_PROVEN_BOUNDED_DERIVED_ROUNDOFF'
    print('R17_MESH_GUARD '+json.dumps(report, sort_keys=True), flush=True)
    return report


def _world_vertices(scene, piece):
    import bpy
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in piece.children_recursive:
        if obj.type != 'MESH':
            continue
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        try:
            points.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
        finally:
            evaluated.to_mesh_clear()
    if not points:
        raise RuntimeError('R17 requires the complete evaluated licensed foreground wheel')
    return points


def _ground(scene):
    """Use current native triangles; permit the fixed-union sidewalk trim.

    The current fingerprint is saved in this scene and must persist on reopen.
    It is not pinned to the earlier overlapping sidewalk mesh.  No ground or
    material is changed here, and a contact probe cannot certify image quality.
    """
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    vertices, faces, owners = [], [], []
    for name in SURFACES:
        obj = scene.objects.get(name)
        if obj is None or obj.type != 'MESH' or obj.hide_render:
            raise RuntimeError('Missing visible native support surface: '+name)
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        try:
            offset = len(vertices)
            vertices.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
            for poly in mesh.polygons:
                faces.append(tuple(offset+i for i in poly.vertices))
                owners.append(name)
        finally:
            evaluated.to_mesh_clear()
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False)
    top = max(v.z for v in vertices)+2.
    bottom = min(v.z for v in vertices)-2.

    def ray(x, y):
        hit, normal, index, _ = tree.ray_cast(Vector((x, y, top)), Vector((0, 0, -1)), top-bottom)
        if hit is None or normal.z < .15:
            raise RuntimeError('No upward native pavement under R17 contact sample')
        return float(hit.z), owners[index]

    return {'ray': ray,
            'sha256': _sha({'vertices': [list(v) for v in vertices],
                           'faces': faces, 'owners': owners}),
            'surface_names': list(SURFACES)}


def _wheel_contact(scene, piece, ground):
    points = _world_vertices(scene, piece)
    gaps, surfaces = [], set()
    for point in points:
        height, owner = ground['ray'](point.x, point.y)
        gaps.append(float(point.z-height))
        surfaces.add(owner)
    if surfaces != {'Sale road continuous surface'} or max(p.x for p in points) >= .75:
        raise RuntimeError('R17 late wheel is not wholly on the declared true-road region')
    minimum = min(gaps)
    if not -2e-6 <= minimum <= .001:
        raise RuntimeError('R17 evaluated wheel floats or penetrates actual native road')
    return {'evaluated_vertex_count': len(points),
            'minimum_surface_gap_m': minimum,
            'minimum_geometry_world_z_m': min(float(p.z) for p in points),
            'maximum_wheel_world_x_m': max(float(p.x) for p in points),
            'penetrating_vertex_count_over_2mm': sum(g < -.002 for g in gaps),
            'support_surface_names': sorted(surfaces),
            'contact_candidate': True,
            'shadow_contact_visual_pass': False,
            'source_motion_pass': False}


def _project(scene, camera, point):
    from bpy_extras.object_utils import world_to_camera_view
    uv = world_to_camera_view(scene, camera, point)
    return [float(uv.x*1080.), float((1.-uv.y)*1920.)]


def _interaction_records(scene, result, changed_names):
    from .interaction_registry import build_interaction_registry
    for row in result.get('interactions', []):
        obj = scene.objects.get(row.get('object_id', ''))
        if obj is None or obj.name not in changed_names:
            continue
        row['matrix_world'] = _matrix(obj)
        row['matrix_local'] = [list(r) for r in obj.matrix_local]
        row['world_position'] = list(obj.matrix_world.translation)
        row['r17_research_registration'] = SCHEMA
    scene['interaction_manifest'] = json.dumps(result.get('interactions', []), sort_keys=True)
    result['interaction_registry'] = build_interaction_registry(result, scene)
    scene['interaction_registry_manifest'] = json.dumps(result['interaction_registry'], sort_keys=True)


def apply_canary(scene, result, frame):
    """Apply after environment+cash, before any method/production actor build.

    The request/driver must additionally require env_canary, save_blend, and no
    transition/shot override.  There is no ordinary production activation.
    """
    _runtime()
    if int(frame) != frame or int(frame) not in ALLOWED_FRAMES:
        raise ValueError('R17 native canary is restricted to F606/614/622')
    frame = int(frame)
    if result.get('shot_id') != 'V01_S24' or int(result.get('frame', frame)) != frame:
        raise ValueError('R17 requires the same-frame ordinary V01 S24 environment')
    if scene.get(DECLARATION) or result.get('character_method_canary') or result.get('actor_content_included'):
        raise RuntimeError('Apply R17 exactly once, before building any authored actor')
    if any(obj.get('actor_content_included') or obj.get('canary_receipt_json') for obj in scene.objects):
        raise RuntimeError('R17 must precede native actor construction')
    provenance = verify_provenance()
    import bpy
    from mathutils import Matrix, Vector, Euler
    from .reaction_context_refinement import camera_pose
    bpy.context.view_layer.update()
    camera = scene.camera
    old_camera = _camera_state(camera)
    expected = camera_pose(frame)
    if camera.parent or max(abs(a-b) for a, b in zip(camera.location, OLD_CAMERA)) > 2e-6:
        raise RuntimeError('R17 inherited camera location changed')
    direction = (Vector(expected['target'])-Vector(expected['location'])).normalized()
    actual_direction = camera.matrix_world.to_3x3() @ Vector((0., 0., -1.))
    if (actual_direction-direction).length > 2e-6 or abs(camera.data.lens-expected['lens']) > 1e-4:
        raise RuntimeError('R17 inherited camera rotation/lens no longer matches the declared solve')
    if camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > 1e-6:
        raise RuntimeError('R17 requires the frozen portrait optical sensor')
    if max(abs(camera.data.shift_x), abs(camera.data.shift_y)) > 1e-8:
        raise RuntimeError('R17 does not admit image-shift compensation')
    stands = [o for o in scene.objects if o.get('interaction_id') == 'seller_reaction_stand']
    cash = scene.objects.get('V01_S24_SELLER_CASH_ROOT')
    piece = scene.objects.get('V01_CRASH_wheel_foreground')
    anchor = scene.objects.get('V01_CRASH_ANCHOR_wheel_foreground')
    if len(stands) != 1 or cash is None or piece is None or anchor is None:
        raise RuntimeError('R17 requires the original seller guide, retained cash, wheel and anchor')
    stand = stands[0]
    if abs(stand.matrix_world.translation.z-STAND_PLANE_Z) > 2e-6:
        raise RuntimeError('Seller guide support plane changed; do not reuse the metric similarity')
    if max(abs(float(v)-1.) for v in piece.matrix_world.to_scale()) > 2e-6:
        raise RuntimeError('R17 does not permit a scaled wheel')
    wheel_family = [piece, *piece.children_recursive]
    cash_family = [cash, *cash.children_recursive]
    original_meshes = _mesh_states(wheel_family+cash_family)
    wheel_meshes = [o for o in wheel_family if o.type == 'MESH']
    if (len(wheel_meshes) != 1 or wheel_meshes[0].name != 'V01_CRASH_wheel_foreground_source'
            or original_meshes[wheel_meshes[0].name]['geometry_uv_normals_slots_sha256'] != WHEEL_GEOMETRY_PIN):
        raise RuntimeError('R17 metric calibration requires the exact AC licensed foreground wheel geometry')
    excluded = {o.name for o in [camera, stand, anchor, *camera.children_recursive,
                                 *wheel_family, *cash_family]}
    protected = {o.name: _matrix(o) for o in scene.objects if o.name not in excluded}
    camera_children = {o.name: [list(r) for r in o.matrix_local] for o in camera.children_recursive}
    samples = [(stand.name, stand.name, Vector((0., 0., 0.)))]
    for obj in cash_family:
        if obj.type == 'MESH':
            samples.extend((obj.name+':bbox'+str(i), obj.name, Vector(p))
                           for i, p in enumerate(obj.bound_box))
        elif obj.get('interaction_id') or obj.get('object_id'):
            samples.append((obj.name, obj.name, Vector((0., 0., 0.))))
    image_before = {name: _project(scene, camera, scene.objects[obj_name].matrix_world @ p)
                    for name, obj_name, p in samples}
    stand_before, cash_before = _matrix(stand), _matrix(cash)
    wheel_before = _matrix(piece)
    inherited_cash = json.loads(cash.get('seller_cash_diagnostics_json', '{}'))
    inherited_camera_contract = result.get('reaction_camera_refinement')
    ground = _ground(scene)

    yaw = Matrix.Rotation(YAW_DELTA, 4, 'Z')
    rigid_camera = Matrix.Translation(Vector(NEW_CAMERA)) @ yaw @ Matrix.Translation(-Vector(OLD_CAMERA))
    similarity = (Matrix.Translation(Vector(NEW_CAMERA)) @ yaw @
                  Matrix.Scale(SELLER_SIMILARITY, 4) @ Matrix.Translation(-Vector(OLD_CAMERA)))
    camera.matrix_world = rigid_camera @ camera.matrix_world
    stand.matrix_world = similarity @ stand.matrix_world
    cash.matrix_world = similarity @ cash.matrix_world
    route = late_wheel_pose(frame)
    piece.matrix_world = (Matrix.Translation(Vector((*route['world_xy_m'], 0.))) @
                          Euler(route['rotation_xyz_radians'], 'XYZ').to_matrix().to_4x4())
    bpy.context.view_layer.update()
    zero_points = _world_vertices(scene, piece)
    support_shift = max(ground['ray'](p.x, p.y)[0]-p.z for p in zero_points)+CONTACT_CLEARANCE_M
    world = piece.matrix_world.copy()
    world.translation.z += support_shift
    piece.matrix_world = world
    world_anchor = anchor.matrix_world.copy()
    world_anchor.translation = world.translation
    anchor.matrix_world = world_anchor
    bpy.context.view_layer.update()

    new_meshes = _mesh_states(wheel_family+cash_family)
    mesh_preservation = _require_mesh_states(original_meshes, new_meshes, 'before_after_parent_placement')
    if any(name not in scene.objects or _matrix_error(matrix, _matrix(scene.objects[name])) > 2e-6
           for name, matrix in protected.items()):
        raise RuntimeError('R17 moved common world, other debris or lights')
    if any(_matrix_error(matrix, [list(r) for r in scene.objects[name].matrix_local]) > 2e-6
           for name, matrix in camera_children.items()):
        raise RuntimeError('R17 double-transformed an existing camera-parented overlay')
    image_after = {name: _project(scene, camera, scene.objects[obj_name].matrix_world @ p)
                   for name, obj_name, p in samples}
    projection_error = max(math.dist(image_before[name], image_after[name]) for name in image_before)
    if projection_error > .025:
        raise RuntimeError('Grounded seller/cash similarity lost source screen registration')
    stand_height, stand_surface = ground['ray'](stand.matrix_world.translation.x, stand.matrix_world.translation.y)
    guide_gap = float(stand.matrix_world.translation.z-stand_height)
    if abs(guide_gap) > .0001:
        raise RuntimeError('R17 seller guide no longer lies on the actual sidewalk')
    contact = _wheel_contact(scene, piece, ground)
    camera_after = _camera_state(camera)
    if {k:v for k,v in old_camera.items() if k != 'matrix_world'} != {
            k:v for k,v in camera_after.items() if k != 'matrix_world'}:
        raise RuntimeError('R17 changed lens, sensor, image shift or depth of field')
    changed_names = {o.name for o in [stand, anchor, *cash_family, *wheel_family]}
    debris = result.get('crash_debris', {})
    wheel_record = debris.get('pieces', {}).get('wheel_foreground')
    if wheel_record is None:
        raise RuntimeError('Missing inherited crash-debris receipt')
    inherited_wheel = dict(wheel_record)
    wheel_record.pop('height_guard_adjustment', None)
    wheel_record.update({'position': list(piece.location),
        'rotation_xyz_radians': list(piece.rotation_euler),
        'minimum_geometry_world_z': contact['minimum_geometry_world_z_m'],
        'ground_world_z': 0., 'support_surface': 'actual_native_road_triangles',
        'minimum_surface_clearance': contact['minimum_surface_gap_m'],
        'required_center_world_z': float(piece.matrix_world.translation.z-CONTACT_CLEARANCE_M),
        'r17_research_late_route': route})
    from .crash_debris import _front_plate_ray_evidence
    debris['front_plate_occlusion'] = _front_plate_ray_evidence(
        scene.objects['V01_CRASH_front_assembly'], scene.objects['V01_CRASH_plate'], camera)
    scene.objects['V01_CRASH_DEBRIS_ROOT']['debris_diagnostics_json'] = json.dumps(debris, sort_keys=True)
    cash_diagnostics = deepcopy(inherited_cash)
    cash_diagnostics.update({'r17_inherited_construction': inherited_cash,
        'r17_grounded_uniform_similarity': SELLER_SIMILARITY,
        'r17_metric_scale_change_percent': 100.*(SELLER_SIMILARITY-1.),
        'world_pose': list(cash.matrix_world.translation),
        'obverse_normal_world': list(cash.matrix_world.to_quaternion() @ Vector((0., 1., 0.))),
        'uniform_editorial_scene_scale': inherited_cash.get('uniform_editorial_scene_scale', 1.)*SELLER_SIMILARITY,
        'source_geometry_uv_and_materials_reused': True,
        'metric_body_support_validated': False, 'whole_hand_collision_pass': False})
    for obj in cash_family:
        semantic = obj.get('interaction_id') or obj.get('object_id')
        if semantic == 'seller_cash_grip_left':
            cash_diagnostics['cash_pinch_world_m'] = list(obj.matrix_world.translation)
            pinch_image = _project(scene, camera, obj.matrix_world.translation)
            cash_diagnostics['pinch_projection_error_canvas_px'] = math.dist(
                [v/2. for v in pinch_image], cash_diagnostics['cash_pinch_canvas_540x960'])
    for name, row in cash_diagnostics.get('anchors', {}).items():
        matches = [o for o in cash_family if o.get('interaction_id') == name or o.get('object_id') == name]
        if len(matches) == 1:
            row['position_world'] = list(matches[0].matrix_world.translation)
            row['matrix_world'] = _matrix(matches[0])
    cash_diagnostics['surface_clearance_behind_fingers_m'] = None
    cash_diagnostics['r17_nominal_clearance_after_actor_rebuild_m'] = .0015*SELLER_SIMILARITY+.00003*(1.-SELLER_SIMILARITY)
    cash_diagnostics['r17_contact_clearance_note'] = 'Rebuilt authored actor must remeasure actual cash-to-hand depth; original 1.5mm was uniformly scaled.'
    cash['seller_cash_diagnostics_json'] = json.dumps(cash_diagnostics, sort_keys=True)
    result['seller_cash_bundle'] = cash_diagnostics
    result['camera'] = {'location': list(camera.location), 'rotation_euler': list(camera.rotation_euler),
        'rotation_mode': camera.rotation_mode,
        'rotation_quaternion': list(camera.rotation_quaternion) if camera.rotation_mode == 'QUATERNION' else None,
        'lens_mm': camera.data.lens, 'sensor_fit': camera.data.sensor_fit,
        'sensor_height_mm': camera.data.sensor_height,
        'shift_x': camera.data.shift_x, 'shift_y': camera.data.shift_y,
        'local_optical_axis_roll_radians': 0., 'calibration': 'R17_RESEARCH_CONTEXT_NOT_ACCEPTED'}
    result['reaction_camera_refinement'] = {'schema': SCHEMA, 'frame_zero_based': frame,
        'quality_pass': False, 'pose': result['camera'], 'fixed_shared_world': True,
        'inherited_relative_zoom_retained': True}
    _interaction_records(scene, result, changed_names)
    state = {'schema': SCHEMA, 'frame_zero_based': frame, 'provenance': provenance,
        'activation': 'EXPLICIT_CANARY_ONLY_NOT_PRODUCTION', 'source_motion_pass': False,
        'native_visual_pass': False, 'whole_environment_pass': False,
        'camera_before': old_camera, 'camera_after': camera_after,
        'inherited_camera_contract': inherited_camera_contract,
        'camera_yaw_delta_radians': YAW_DELTA, 'camera_parented_overlay_local_transforms_unchanged': True,
        'seller_cash': {'uniform_similarity': SELLER_SIMILARITY,
            'metric_scale_change_percent': 100.*(SELLER_SIMILARITY-1.),
            'original_mesh_proportions_unchanged': True,
            'maximum_registration_error_1080px': projection_error,
            'stand_before': stand_before, 'stand_after': _matrix(stand),
            'cash_before': cash_before, 'cash_after': _matrix(cash),
            'stand_object': stand.name, 'cash_object': cash.name,
            'guide_gap_m': guide_gap, 'guide_support_surface': stand_surface,
            'feet_visible': False, 'metric_skeleton_or_foot_contact_pass': False,
            'actor_build_order': 'BUILD_AFTER_THIS_HELPER_WITH_UPDATED_STAND_AND_CAMERA'},
        'wheel': {'object': piece.name, 'anchor': anchor.name, 'before': wheel_before,
            'after': _matrix(piece), 'anchor_after': _matrix(anchor), 'route': route,
            'calibrated_geometry_uv_normals_slots_sha256': WHEEL_GEOMETRY_PIN,
            'uniform_scale_change': 0., 'evaluated_contact': contact,
            'inherited_piece_record': inherited_wheel},
        'native_ground_sha256': ground['sha256'], 'ground_objects': list(SURFACES),
        'preserved_meshes': new_meshes, 'mesh_preservation_receipt': mesh_preservation,
        'protected_world_matrices': protected,
        'context_holdout_status': 'FAIL_BACKGROUND_CONTEXT_STILL_SHIFTS_DO_NOT_PROMOTE',
        'limits': ['F614 is an unfitted wheel holdout; F606 and F622 supplied metric wheel observations.',
                   'Absolute curb-edge height semantics and hazy tire silhouette retain uncertainty.',
                   'Late rolling route is not a recovered crash force or a pre-606 landing event.',
                   'Signal/mast context shifts remain visible; common world and other debris are not moved to hide them.',
                   'Seller/cash metric size increases 5.263665%; authored 2D proportions remain unchanged.',
                   'Guide support is measured; invisible feet and a metric skeleton remain unvalidated.',
                   'Actual native contact shadows, curb strip and temporal appearance await image review.']}
    state['state_sha256'] = _sha(state)
    scene[DECLARATION] = json.dumps(state, sort_keys=True, separators=(',', ':'), allow_nan=False)
    scene['pose_diagnostic_only'] = True
    result['s24_metric_camera_r17'] = state
    result['pose_diagnostic_only'] = True
    result.setdefault('pending_quality_items', []).append('r17_research_camera_context_wheel_shadow_and_seller_cash_metric_review')
    result['s24_metric_camera_r17_before_save'] = verify_scene(scene, required=True)
    return state


def verify_scene(scene, required=False):
    """Re-run unchanged native geometry, matrices and actual-road rays on reopen."""
    _runtime()
    if not scene.get(DECLARATION):
        if required:
            raise RuntimeError('Missing saved R17 camera/contact declaration')
        return None
    import bpy
    bpy.context.view_layer.update()
    state = json.loads(scene[DECLARATION])
    expected = state.pop('state_sha256')
    if state.get('schema') != SCHEMA or _sha(state) != expected:
        raise RuntimeError('R17 native declaration changed or is unbound')
    if verify_provenance() != state['provenance']:
        raise RuntimeError('R17 source solve changed after scene save')
    camera_state = _camera_state(scene.camera)
    if _matrix_error(camera_state['matrix_world'], state['camera_after']['matrix_world']) > 3e-6:
        raise RuntimeError('R17 camera pose changed after save/reopen')
    if {k:v for k,v in camera_state.items() if k != 'matrix_world'} != {
            k:v for k,v in state['camera_after'].items() if k != 'matrix_world'}:
        raise RuntimeError('R17 optical state changed after save/reopen')
    registered = state['seller_cash']
    checks = [(registered['stand_object'], registered['stand_after']),
              (registered['cash_object'], registered['cash_after']),
              (state['wheel']['object'], state['wheel']['after']),
              (state['wheel']['anchor'], state['wheel']['anchor_after'])]
    checks.extend(state['protected_world_matrices'].items())
    for name, matrix in checks:
        obj = scene.objects.get(name)
        if obj is None or _matrix_error(_matrix(obj), matrix) > 3e-6:
            raise RuntimeError('R17 saved registered/protected object changed: '+name)
    meshes = [scene.objects.get(name) for name in state['preserved_meshes']]
    if any(obj is None for obj in meshes):
        raise RuntimeError('R17 original wheel/cash mesh is missing')
    _require_mesh_states(state['preserved_meshes'], _mesh_states(meshes), 'actual_saved_scene_verification')
    ground = _ground(scene)
    if ground['sha256'] != state['native_ground_sha256']:
        raise RuntimeError('Actual native ground changed between R17 placement and reopen')
    contact = _wheel_contact(scene, scene.objects[state['wheel']['object']], ground)
    stand = scene.objects[registered['stand_object']]
    height, owner = ground['ray'](stand.matrix_world.translation.x, stand.matrix_world.translation.y)
    gap = float(stand.matrix_world.translation.z-height)
    if abs(gap) > .0001 or owner != registered['guide_support_surface']:
        raise RuntimeError('R17 seller depth guide lost its actual sidewalk support')
    return {'schema': SCHEMA, 'state_sha256': expected,
            'frame_zero_based': state['frame_zero_based'],
            'native_ground_sha256': ground['sha256'],
            'unchanged_original_meshes': sorted(state['preserved_meshes']),
            'protected_world_object_count': len(state['protected_world_matrices']),
            'native_wheel_contact': contact, 'seller_guide_gap_m': gap,
            'seller_cash_metric_scale_change_percent': registered['metric_scale_change_percent'],
            'native_visual_pass': False, 'source_motion_pass': False,
            'whole_environment_pass': False, 'actor_anatomy_or_foot_support_pass': False}
