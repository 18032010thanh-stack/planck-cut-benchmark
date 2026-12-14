"""Inactive fixed city-ground candidate for the R15 F515 native diagnostic.

One metric world recipe, no frame/camera argument and no changes to any car.
The near curb is preserved where observed. The farther street opens into the
observed oblique opposite curb. Small palms use fixed points inside their
existing source uncertainty, rather than forcing curb and plant rows parallel.
Known early hero/curb contact remains OPEN; this is not a full-motion adapter.
"""
from pathlib import Path
import hashlib
import json
import math

from . import city_street_junction_r13 as G

VERSION = 'V01_CITY_GROUND_REGISTRATION_R15_DIAGNOSTIC_01'
SCENE_KEY = 'city_ground_registration_r15_json'
GEOMETRY_UTILITY_SHA256 = 'c5062e2bb4b73dfbbf604d4252d98c31c91260417205727c3be6d74a605ab4fc'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PALM_SHA256 = '28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
ROAD_NAME = 'Sale road continuous surface'
NEAR_FACE = 1.05
FAR_INCOMING_FACE = -17.0
CURB_WIDTH = .20
WALK_Z = .14
NEAR_WALK_TOTAL = 4.30
FAR_WALK_TOTAL = 4.0
FAR_NORMAL = (.9774839681497564, .21100969648384876)
FAR_CONSTANT = -15.722897364177543
BRANCH_WIDTH = 13.8
WALL = {'x': -12.439893132769518, 'y_min': -175., 'y_max': -22.5,
        'width': .35, 'top_z': 2.65}
PALMS = (
    {'id': 'near', 'root': (-10.935111163593614, -29.384563955958015, .14), 'height': 4.3, 'yaw': .38},
    {'id': 'middle', 'root': (-7.80956201985564, -40.63440757185532, .14), 'height': 3.7, 'yaw': 1.12},
    {'id': 'far', 'root': (-4.9427035072691865, -53.61070578327622, .14), 'height': 3.9, 'yaw': -.40},
)
OWNER_PALMS = ((2., -22., .14), (2., -42., .14), (1.7, -62., .14))
MAST = {'old_root': (1., -25., 0.),
        'root': (1.3995190285975423, -14.729268688248657, .14),
        'old_height_m': 7.1, 'height_m': 6.572986856755641,
        'base_radius_m': .17,
        'foot_source_515_px': (38., 1083.), 'top_source_515_px': (28., 258.),
        'source_manual_bound_px': 10., 'holdout530_top_y_residual_px': 13.02921979213363}
MAST_PREFIXES = ('Sale street mast foot', 'Sale street mast upright',
                 'Sale street mast horizontal arm', 'Sale traffic signal',
                 'Sale signal circular lens')
SURFACE_PREFIXES = (
    'Sale road continuous surface', 'Sale sidewalk slab', 'Sale near curb',
    'Sale near concrete gutter', 'Sale opposite sidewalk', 'Sale opposite curb',
    'Sale sidewalk cross joint', 'Sale sidewalk longitudinal joint',
    'Sale double yellow lane line', 'Sale cross street',
    'City distance continuing roadway', 'City distance continuing sidewalk',
    'City distance continuing curb', 'City distance continuing faded lane stripe',
)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _smooth(t):
    t = min(1., max(0., t))
    return t*t*t*(10.+t*(-15.+6.*t))


def far_face(y):
    line = (FAR_CONSTANT-FAR_NORMAL[1]*y)/FAR_NORMAL[0]
    blend = _smooth((-y-8.)/10.)
    return FAR_INCOMING_FACE+(line-FAR_INCOMING_FACE)*blend


def near_face(y):
    line = (FAR_CONSTANT+BRANCH_WIDTH-FAR_NORMAL[1]*y)/FAR_NORMAL[0]
    blend = _smooth((-y-20.)/12.)
    return NEAR_FACE+(line-NEAR_FACE)*blend


def stripe_centre(y):
    line = (FAR_CONSTANT+5.5-FAR_NORMAL[1]*y)/FAR_NORMAL[0]
    return -6.98+(line+6.98)*_smooth((-y-20.)/12.)


def _strip(ys, left, right):
    return [[(left(a), a), (right(a), a), (right(b), b), (left(b), b)]
            for a, b in zip(ys, ys[1:])]


def surface_geometry():
    if _sha(G.__file__) != GEOMETRY_UTILITY_SHA256:
        raise RuntimeError('Fixed-ground closed-volume utility changed')
    ys = sorted(set([float(y) for y in range(-240, 331, 2)]+[-8., -18., -20., -32., 18.3, 22.5, 33.5, 37.7, 330.]))
    road, paint = [], []
    for a, b in zip(ys, ys[1:]):
        def cuts(y):
            c = stripe_centre(y)
            return (far_face(y), c-.1625, c-.0775, c+.0775, c+.1625, near_face(y))
        aa, bb = cuts(a), cuts(b)
        if any(x >= y for x, y in zip(aa, aa[1:])) or any(x >= y for x, y in zip(bb, bb[1:])):
            raise RuntimeError('Inferred fixed street/stripe cross section crosses itself')
        for i in range(5):
            road.append([(aa[i], a), (aa[i+1], a), (bb[i+1], b), (bb[i], b)])
            paint.append(1 if i in (1, 3) and not (22.5 <= a < 33.5) else 0)
        if 22.5 <= a < 33.5:
            for x0, x1 in ((-80., FAR_INCOMING_FACE), (NEAR_FACE, 80.)):
                road.append([(x0, a), (x1, a), (x1, b), (x0, b)])
                paint.append(0)
    result = {ROAD_NAME: G._closed_solid(road, 0., -.20)}
    result[ROAD_NAME]['top_material_indices'] = paint
    spans = [[y for y in ys if y <= 22.5], [y for y in ys if y >= 33.5]]
    for name, left, right, top, bottom in (
        ('Sale near curb', near_face, lambda y: near_face(y)+CURB_WIDTH, WALK_Z, -.035),
        ('Sale sidewalk slab', lambda y: near_face(y)+CURB_WIDTH, lambda y: near_face(y)+NEAR_WALK_TOTAL, WALK_Z, -.07),
        ('Sale opposite curb', lambda y: far_face(y)-CURB_WIDTH, far_face, WALK_Z, -.035),
        ('Sale opposite sidewalk', lambda y: far_face(y)-FAR_WALK_TOTAL, lambda y: far_face(y)-CURB_WIDTH, WALK_Z, -.07),
    ):
        polys = [p for interval in spans for p in _strip(interval, left, right)]
        result[name] = G._closed_solid(polys, top, bottom)
    horizontal = []
    for y0, y1 in ((18.3, 22.5), (33.5, 37.7)):
        for x0, x1 in ((-80., FAR_INCOMING_FACE-FAR_WALK_TOTAL), (NEAR_FACE+NEAR_WALK_TOTAL, 80.)):
            horizontal.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    result['Sale registered cross-street walks'] = G._closed_solid(horizontal, WALK_Z, -.07)
    parcel_spans = [[y for y in ys if y <= 18.3], [y for y in ys if y >= 37.7]]
    for name, left, right in (
        ('Sale registered west planted parcel', lambda y: -100., lambda y: far_face(y)-FAR_WALK_TOTAL),
        ('Sale registered east planted parcel', lambda y: near_face(y)+NEAR_WALK_TOTAL, lambda y: 140.),
    ):
        polys = [p for interval in parcel_spans for p in _strip(interval, left, right)]
        result[name] = G._closed_solid(polys, WALK_Z, -.20)
    return result


def highest_surface(xy, layout=None):
    """Highest structural support, so road beneath a curb cannot count."""
    layout = surface_geometry() if layout is None else layout
    found = [{'object': name, 'z_m': geometry['top_z_m']} for name, geometry in layout.items()
             if G.point_on_top(xy, geometry)]
    return sorted(found, key=lambda row: (-row['z_m'], row['object']))


def geometry_contract():
    layout = surface_geometry()
    return {'schema': VERSION, 'reference_sha256': REFERENCE_SHA256,
            'source_module_sha256': _sha(__file__), 'fixed_world_all_city_shots': True,
            'frame_or_camera_dependent_geometry': False, 'road_z_m': 0., 'walk_z_m': WALK_Z,
            'near_observed_road_face_x_m': NEAR_FACE, 'far_curb_normal_xy': FAR_NORMAL,
            'far_curb_line_constant_m': FAR_CONSTANT, 'inferred_far_branch_width_m': BRANCH_WIDTH,
            'palm_fixed_roots_and_inferred_canopy_heights': PALMS, 'constant_height_wall': WALL,
            'fixed_source_observed_mast': MAST,
            'surface_geometry_sha256': {n: g['geometry_sha256'] for n, g in layout.items()},
            'road_paint_is_flush_material_partition_not_raised_collision_plane': True,
            'traffic_or_hero_motion_changed': False, 'native_frame_scope': [515],
            'physical_clock_history_ready': False, 'early_hero_curb_conflict_open': True,
            'full_world_registration_pass': False, 'visual_pass': False, 'motion_pass': False}


def _native_mesh(scene, name, geometry, materials):
    import bpy
    mesh = bpy.data.meshes.new(name+' registered ground mesh')
    mesh.from_pydata(geometry['vertices'], [], geometry['faces'])
    mesh.update()
    for material in materials:
        mesh.materials.append(material)
    for i, index in enumerate(geometry.get('top_material_indices', [])):
        mesh.polygons[i].material_index = index
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj['city_ground_registration_r15'] = VERSION
    obj['pure_geometry_sha256'] = geometry['geometry_sha256']
    if (len(mesh.vertices) != len(geometry['vertices']) or
            [tuple(p.vertices) for p in mesh.polygons] != geometry['faces'] or
            max(abs(a-b) for v, p in zip(mesh.vertices, geometry['vertices']) for a, b in zip(v.co, p)) > 3e-5):
        raise RuntimeError('Native registered ground differs from the pure closed volume')
    return obj


def validate_scope(result, diagnostic_only):
    from . import departure_joint_native_r15 as B
    declaration = result.get('s23_joint_diagnostic_build', {})
    if (diagnostic_only is not True or result.get('frame') != 515 or result.get('shot_id') != 'V01_S23'
            or declaration.get('enabled') is not True
            or declaration.get('schema') != B.BUILD_SCHEMA or declaration.get('frame_zero_based') != 515
            or tuple(declaration.get('excluded_builders', ())) != B.EXCLUDED
            or declaration.get('production_history_guard_unchanged') is not True
            or declaration.get('production_motion_callback_supplied') is not False
            or declaration.get('native_static_candidate_only') is not True
            or result.get('s23_physical_clock_diagnostic_build')):
        raise RuntimeError('Ground candidate currently requires the explicit F515 joint static diagnostic; history is not approved')


def apply_city_ground_candidate(scene, result, *, diagnostic_only):
    """After normal city/facade build; BEFORE the unchanged R15 static adapter."""
    validate_scope(result, diagnostic_only)
    import bpy
    from mathutils import Matrix
    from . import common as C
    from .departure_joint_native_r15 import _capture, _subtree
    if scene.get(SCENE_KEY):
        raise RuntimeError('Fixed ground candidate was already installed')
    layout = surface_geometry()
    required = ('Sale pale weathered asphalt', 'Sale faded yellow road paint', 'Sale pinkish concrete walk',
                'Sale light beige curb', 'Sale garden dark grass base')
    materials = {n: bpy.data.materials.get(n) for n in required}
    if any(m is None for m in materials.values()):
        raise RuntimeError('Fixed ground requires the exact current city materials')
    retired = [o for o in scene.objects if o.type == 'MESH' and any(
        o.name == prefix or o.name.startswith(prefix+'.') for prefix in SURFACE_PREFIXES)]
    if not {'Sale road continuous surface', 'Sale sidewalk slab', 'Sale near curb', 'Sale opposite sidewalk', 'Sale opposite curb'}.issubset({o.name for o in retired}):
        raise RuntimeError('Expected complete old city surfaces before replacing them')
    wall = scene.objects.get('Sale departure white boundary wall')
    if wall is None or wall.type != 'MESH':
        raise RuntimeError('Fixed boundary wall source is missing')
    relocated = []
    for position in OWNER_PALMS:
        roots = [o for o in scene.objects if o.type == 'EMPTY' and o.name.startswith('V01 palm PWA')
                 and max(abs(float(a)-b) for a, b in zip(o.location, position)) < 1e-5]
        if len(roots) != 1:
            raise RuntimeError('Expected one exact existing owner-side palm at '+repr(position))
        root = roots[0]
        low, high = near_face(position[1])+CURB_WIDTH, near_face(position[1])+NEAR_WALK_TOTAL
        if not low+.35 <= position[0] <= high-.35:
            relocated.append((root, (near_face(position[1])+1.35, position[1], WALK_Z)))
    mast = [o for o in scene.objects if o.type == 'MESH' and any(
        o.name == p or o.name.startswith(p+'.') for p in MAST_PREFIXES)
        and abs(float(o.location.y)-MAST['old_root'][1]) <= .133]
    if len(mast) != 7 or any(o.parent is not None for o in mast):
        raise RuntimeError('Expected the exact seven independent parts of the old source street mast')
    changed = set(retired+[wall]+mast)
    for root, _ in relocated:
        changed.update(_subtree(root))
    preserved = _capture([o for o in scene.objects if o not in changed])
    old_surfaces = _capture(retired)
    old_wall = _capture([wall])
    old_mast = _capture(mast)
    for obj in retired:
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    created = []
    for name, geometry in layout.items():
        if name == ROAD_NAME:
            mats = [materials[required[0]], materials[required[1]]]
        else:
            key = required[3] if 'curb' in name else required[4] if 'parcel' in name else required[2]
            mats = [materials[key]]
        created.append(_native_mesh(scene, name, geometry, mats))
    wall.location = (WALL['x'], (WALL['y_min']+WALL['y_max'])/2, WALL['top_z']/2)
    wall.dimensions = (WALL['width'], WALL['y_max']-WALL['y_min'], WALL['top_z'])
    records = []
    for root, position in relocated:
        records.append({'object': root.name, 'before': list(root.location), 'after': list(position)})
        root.location = position
    transform = (Matrix.Translation(MAST['root']) @
                 Matrix.Diagonal((1., 1., MAST['height_m']/MAST['old_height_m'], 1.)) @
                 Matrix.Translation(tuple(-v for v in MAST['old_root'])))
    for obj in mast:
        obj.matrix_world = transform @ obj.matrix_world
    entry = C._entry('nature-palm-kit')
    if entry['sha256'] != PALM_SHA256 or _sha(C.REPO/entry['path']) != PALM_SHA256:
        raise RuntimeError('Registered source palms require the exact licensed kit')
    palms = []
    for spec in PALMS:
        support = highest_surface(spec['root'][:2], layout)
        if not support or support[0]['object'] != 'Sale opposite sidewalk' or support[0]['z_m'] != WALK_Z:
            raise RuntimeError('Registered palm root lacks actual sidewalk support')
        root = C.palm(spec['root'], height=spec['height'], yaw=spec['yaw'], variety='PWA')
        root.name = 'Sale R15 measured '+spec['id']+' sidewalk palm'
        palms.extend(_subtree(root))
    bpy.context.view_layer.update()
    if preserved != _capture([scene.objects[name] for name in preserved]):
        raise RuntimeError('Ground candidate altered an unowned object or licensed vehicle')
    owned = set(created+[wall]+palms+mast)
    for root, _ in relocated:
        owned.update(_subtree(root))
    receipt = geometry_contract()
    receipt.update(retired_actual_surfaces=old_surfaces, previous_boundary_wall=old_wall,
                   previous_source_mast=old_mast,
                   fixed_owner_palm_relocations=records, preserved_object_count=len(preserved),
                   native_owned_witness=_capture(owned), native_ground_objects=list(layout),
                   actual_source_palm_sha256=PALM_SHA256, native_static_candidate_only=True,
                   upper_facade_registration='PREVIOUS_CANDIDATE_PRESERVED_NOT_ACCEPTED')
    result['city_ground_registration_r15'] = receipt
    result['pose_diagnostic_only'] = True
    scene[SCENE_KEY] = json.dumps(receipt, sort_keys=True)
    return receipt


def verify_city_ground_candidate(scene):
    """Read-only actual ground persistence and highest-surface tire witness."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from .departure_joint_native_r15 import SCENE_KEY as POSE_KEY, _mesh_digest, _matrix, _subtree, verify_s23_joint_candidate
    if not scene.get(SCENE_KEY) or not scene.get(POSE_KEY):
        raise RuntimeError('Registered ground and actual R15 joint pose receipts are both required')
    receipt, pose = json.loads(scene[SCENE_KEY]), json.loads(scene[POSE_KEY])
    if receipt.get('schema') != VERSION or receipt.get('source_module_sha256') != _sha(__file__) or pose.get('frame_zero_based') != 515:
        raise RuntimeError('Registered ground source/frame provenance changed')
    pose_persistence = verify_s23_joint_candidate(scene, 515)
    for name, row in receipt['native_owned_witness'].items():
        obj = scene.objects.get(name)
        if (obj is None or obj.type != row['type'] or _mesh_digest(obj) != row['mesh_sha256']
                or max(abs(a-b) for a, b in zip(_matrix(obj), row['matrix_world'])) > 3e-5
                or (obj.parent.name if obj.parent else None) != row['parent']):
            raise RuntimeError('Registered ground/plant/wall changed after native build: '+name)
    trees = {}
    for name in receipt['native_ground_objects']:
        obj = scene.objects.get(name)
        trees[name] = BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
            [tuple(p.vertices) for p in obj.data.polygons], all_triangles=False)
    rows = []
    groups = pose['native_current_road_measurement']['wheel_records']
    expected = {'front_left', 'front_right', 'rear_left', 'rear_right'}
    if set(groups) != {'ego', 'van', 'yaris'} or any(set(wheels) != expected for wheels in groups.values()):
        raise RuntimeError('Highest-support proof requires all three actual cars and their exact four wheel IDs')
    def hits_at(x, y):
        hits = []
        for ground, tree in trees.items():
            hit, normal, index, _ = tree.ray_cast(Vector((x, y, 1.)), Vector((0, 0, -1)), 2.)
            if hit is not None:
                hits.append({'object': ground, 'z_m': float(hit.z), 'normal_z': float(normal.z), 'polygon': int(index)})
        return sorted(hits, key=lambda row: -row['z_m'])
    for kind, wheels in groups.items():
        for name, wheel in wheels.items():
            pivot = scene.objects.get(wheel['pivot'])
            if pivot is None:
                raise RuntimeError('Registered current wheel binding missing')
            hub = pivot.matrix_world.translation
            hits = hits_at(hub.x, hub.y)
            if not hits or hits[0]['object'] != ROAD_NAME or abs(hits[0]['z_m']) > 2e-5 or hits[0]['normal_z'] < .9999:
                raise RuntimeError('A higher curb/slab or absent road invalidates current tire support: '+kind+'/'+name)
            if not wheel.get('native_support_pass'):
                raise RuntimeError('Current actual wheel has no grounded tire support: '+kind+'/'+name)
            low_points = [o.matrix_world@v.co for o in _subtree(pivot) if o.type == 'MESH'
                          for v in o.data.vertices if (o.matrix_world@v.co).z <= WALK_Z+.001]
            if not low_points:
                raise RuntimeError('Current native wheel lacks measurable low geometry')
            for point in low_points:
                highest = hits_at(point.x, point.y)
                if (not highest or highest[0]['object'] != ROAD_NAME or abs(highest[0]['z_m']) > 2e-5
                        or point.z < highest[0]['z_m']-.007):
                    raise RuntimeError('Actual low wheel geometry reaches a curb/slab or lacks real road: '+
                                       repr((kind, name, tuple(point), highest[:1])))
            rows.append({'kind': kind, 'wheel': name, 'hub_world_m': list(hub), 'structural_hits_highest_first': hits,
                         'actual_low_wheel_vertices_checked': len(low_points), 'actual_low_wheel_highest_road_pass': True})
    if len(rows) != 12:
        raise RuntimeError('Incomplete actual twelve-wheel highest-surface proof')
    fixtures = []
    for spec in PALMS:
        root = scene.objects.get('Sale R15 measured '+spec['id']+' sidewalk palm')
        if root is None:
            raise RuntimeError('Actual registered source palm root is missing')
        point = root.matrix_world.translation
        hits = hits_at(point.x, point.y)
        if not hits or hits[0]['object'] != 'Sale opposite sidewalk' or abs(hits[0]['z_m']-point.z) > 2e-5:
            raise RuntimeError('Actual source palm has no highest sidewalk support')
        fixtures.append({'object': root.name, 'root_world_m': list(point), 'structural_hits_highest_first': hits})
    feet = [scene.objects[name] for name in receipt['previous_source_mast'] if name.startswith('Sale street mast foot')]
    if len(feet) != 1:
        raise RuntimeError('Actual source mast foot identity changed')
    foot = feet[0]
    points = [foot.matrix_world@v.co for v in foot.data.vertices]
    low = min(p.z for p in points)
    bottom = [p for p in points if p.z <= low+1e-5]
    for point in bottom:
        hits = hits_at(point.x, point.y)
        if not hits or hits[0]['object'] not in ('Sale near curb', 'Sale sidewalk slab') or abs(hits[0]['z_m']-point.z) > 2e-5:
            raise RuntimeError('Actual registered mast foot lacks full curb/walk support')
    fixtures.append({'object': foot.name, 'actual_base_vertices_checked': len(bottom), 'minimum_z_m': float(low),
                     'actual_base_supported_on_curb_or_walk': True})
    return {'schema': VERSION, 'frame_zero_based': 515, 'actual_native_ground_persistence_pass': True,
            'actual_current_12_hubs_highest_structural_surface_pass': True,
            'actual_current_low_wheel_vertices_highest_road_pass': True, 'rows': rows, 'actual_fixture_support': fixtures,
            'frozen_joint_pose_persistence': pose_persistence,
            'early_hero_curb_overlap_not_resolved_by_this_static_test': True,
            'full_world_registration_pass': False, 'visual_pass': False, 'motion_pass': False}
