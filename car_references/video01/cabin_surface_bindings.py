"""Read-only, native seat/rim/sill surface evidence for later 2D actors.

These records distinguish a geometric surface from a provisional actor locator.
No locator or render object is moved. A nearest surface is not automatically a
valid anatomical contact: pose, hand wrap, load and temporal contact stay open.
The source mesh is sampled after the environment has finished its transforms.
"""
from __future__ import annotations
import math

REVISION = 'V01_R12_NATIVE_CABIN_SURFACE_CANDIDATES'
CABIN_SHOTS = (1, 2, 8, 13, 14, 19, 20, 21, 22, 23)
STATUS = 'NATIVE_SURFACE_BOUND_ACTOR_CONTACT_UNAPPROVED'


def _sub(a, b): return tuple(x-y for x, y in zip(a, b))
def _dot(a, b): return sum(x*y for x, y in zip(a, b))
def _cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _length(v): return math.sqrt(_dot(v, v))
def _unit(v):
    n = _length(v)
    return tuple(x/n for x in v) if n > 1.e-12 else None
def _weighted(points, weights):
    return tuple(sum(w*p[k] for w, p in zip(weights, points)) for k in range(3))


def closest_triangle_point(point, triangle):
    """Exact closest point/barycentrics, including triangle edge regions.

    Pure arithmetic permits a source-GLB check without a local Blender render.
    Degenerate faces are excluded by the native/source collectors.
    """
    a, b, c = triangle
    ab, ac, ap = _sub(b, a), _sub(c, a), _sub(point, a)
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    if d1 <= 0 and d2 <= 0: return a, (1., 0., 0.)
    bp = _sub(point, b); d3, d4 = _dot(ab, bp), _dot(ac, bp)
    if d3 >= 0 and d4 <= d3: return b, (0., 1., 0.)
    vc = d1*d4-d3*d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1/(d1-d3); weights = (1-v, v, 0.)
        return _weighted(triangle, weights), weights
    cp = _sub(point, c); d5, d6 = _dot(ab, cp), _dot(ac, cp)
    if d6 >= 0 and d5 <= d6: return c, (0., 0., 1.)
    vb = d5*d2-d1*d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2/(d2-d6); weights = (1-w, 0., w)
        return _weighted(triangle, weights), weights
    va = d3*d6-d5*d4
    if va <= 0 and d4-d3 >= 0 and d5-d6 >= 0:
        w = (d4-d3)/((d4-d3)+(d5-d6)); weights = (0., 1-w, w)
        return _weighted(triangle, weights), weights
    total = va+vb+vc
    if abs(total) < 1.e-18: raise ValueError('Degenerate cabin surface triangle')
    v, w = vb/total, vc/total; weights = (1-v-w, v, w)
    return _weighted(triangle, weights), weights


def select_contact(triangles, target, bounds=None, free_direction=None, minimum_alignment=0.):
    """Select native triangles within a declared physical component region.

    Normal orientation is reported separately from original face winding. It
    is chosen toward the declared free space, without modifying that winding.
    """
    selected = None
    for row in triangles:
        triangle = row['points_car_local_m']
        normal = _unit(_cross(_sub(triangle[1], triangle[0]), _sub(triangle[2], triangle[0])))
        if normal is None: continue
        if free_direction is not None and abs(_dot(normal, free_direction)) < minimum_alignment: continue
        point, weights = closest_triangle_point(target, triangle)
        if bounds and not all(lo <= p <= hi for p, (lo, hi) in zip(point, bounds)): continue
        distance = _length(_sub(target, point))
        if selected is not None and distance >= selected['locator_to_surface_distance_m']: continue
        oriented = normal
        if free_direction is not None and _dot(oriented, free_direction) < 0:
            oriented = tuple(-x for x in normal)
        # Longest triangle edge supplies a stable tangent in the same plane.
        edges = (_sub(triangle[1], triangle[0]), _sub(triangle[2], triangle[1]), _sub(triangle[0], triangle[2]))
        tangent = _unit(max(edges, key=_length))
        selected = dict(row, position_car_local_m=list(point), barycentric=list(weights),
                        source_winding_normal_car_local=list(normal), normal_car_local=list(oriented),
                        tangent_car_local=list(tangent), locator_to_surface_distance_m=distance,
                        normal_orientation='TOWARD_DECLARED_FREE_SPACE_WITHOUT_EDITING_NATIVE_WINDING'
                        if free_direction is not None else 'NATIVE_TRIANGLE_WINDING')
    return selected


def _native_triangles(objects, root, depsgraph):
    """Read evaluated triangles; free temporary meshes immediately."""
    root_inverse = root.matrix_world.inverted()
    rows = []
    for ob in objects:
        if ob.type != 'MESH' or ob.hide_render: continue
        evaluated = ob.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            transform = root_inverse @ evaluated.matrix_world
            points = [tuple(transform @ v.co) for v in mesh.vertices]
            mesh.calc_loop_triangles()
            for tri in mesh.loop_triangles:
                triangle = [points[i] for i in tri.vertices]
                if _length(_cross(_sub(triangle[1], triangle[0]), _sub(triangle[2], triangle[0]))) < 1.e-12: continue
                rows.append({'surface_object_id':ob.name, 'source_part':str(ob.get('sourcePart', '')),
                             'evaluated_polygon_index':int(tri.polygon_index),
                             'evaluated_loop_triangle_index':int(tri.index),
                             'evaluated_vertex_ids':list(tri.vertices), 'points_car_local_m':triangle})
        finally:
            evaluated.to_mesh_clear()
    return rows


def build_cabin_surface_bindings(scene, records, shot, frame):
    """Return contact candidates only; never silently rewrite actor anchors."""
    result = {'revision':REVISION, 'frame':int(frame), 'shot':int(shot), 'status':STATUS,
              'applied':False, 'geometry_camera_materials_unchanged':True, 'contacts':[],
              'unresolved':['Character hip/torso/head envelope, hand wrap, anatomical side assignment, '
                            'gaze, weight and temporal contact require source pose validation.']}
    if shot not in CABIN_SHOTS or scene is None: return result
    root = scene.objects.get('V01_E46_ROOT')
    if root is None:
        result['unresolved'].append('Native vehicle root is missing.'); return result
    import bpy
    from mathutils import Vector
    depsgraph = bpy.context.evaluated_depsgraph_get()
    children = list(root.children_recursive)
    interior = [ob for ob in children if '/door-interior_' in str(ob.get('sourcePart', ''))]
    rim = [ob for ob in children if '/steering-wheel-rim_' in str(ob.get('sourcePart', ''))]
    sill = [ob for ob in children if any(tag in str(ob.get('sourcePart', ''))
            for tag in ('/door_4/', '/door-interior_', '/glass-side-internal-trim_', '/hood-plastic-trim_'))]
    sets = {'interior':_native_triangles(interior, root, depsgraph),
            'rim':_native_triangles(rim, root, depsgraph),
            'sill':_native_triangles(sill, root, depsgraph)}
    root_inverse = root.matrix_world.inverted()
    normal_matrix = root.matrix_world.to_3x3().inverted().transposed()
    probes = [
        ('driver_cushion', 'driver_seat', 'interior', (.345,.08,.46), ((.10,.62),(-.12,.30),(.32,.58)), (0,0,1), .55),
        ('driver_back', 'driver_seat', 'interior', (.345,.28,.75), ((.10,.62),(.08,.52),(.58,.95)), (0,-1,0), .40),
        ('passenger_cushion', 'passenger_seat', 'interior', (-.345,.08,.46), ((-.62,-.10),(-.12,.30),(.32,.58)), (0,0,1), .55),
        ('passenger_back', 'passenger_seat', 'interior', (-.345,.28,.75), ((-.62,-.10),(.08,.52),(.58,.95)), (0,-1,0), .40),
        ('steering_rim_positive_x', 'hand_left', 'rim', (.505,-.452,.945), None, None, 0.),
        ('steering_rim_negative_x', 'hand_right', 'rim', (.185,-.452,.945), None, None, 0.),
        ('driver_sill_forearm', 'buyer_elbow_sill', 'sill', (.83,-.10,.84), ((.65,.90),(-.65,.55),(.72,.98)), (0,0,1), .25),
    ]
    for name, anchor, group, target, bounds, direction, alignment in probes:
        row = records.get(anchor)
        anchor_position = None
        if row and row.get('world_xyz_m') is not None:
            anchor_position = tuple(root_inverse @ Vector(row['world_xyz_m']))
            if group in ('rim','sill'): target = anchor_position
        contact = select_contact(sets[group], target, bounds, direction, alignment)
        if contact is None:
            result['unresolved'].append(name+': no native component triangle passed the declared region.'); continue
        point = Vector(contact['position_car_local_m'])
        contact.update(contact_id=name, related_locator_id=anchor, status=STATUS,
                       query_point_car_local_m=list(target),
                       locator_car_local_m=list(anchor_position) if anchor_position else None,
                       position_world_m=list(root.matrix_world @ point),
                       normal_world=list((normal_matrix @ Vector(contact['normal_car_local'])).normalized()),
                       tangent_world=list((root.matrix_world.to_3x3() @ Vector(contact['tangent_car_local'])).normalized()),
                       anatomy_assignment='UNRESOLVED; positive/negative X are vehicle coordinates')
        if anchor_position is not None:
            contact['actual_locator_surface_gap_m'] = _length(_sub(anchor_position, point))
        result['contacts'].append(contact)
    result['native_triangle_counts'] = {key:len(value) for key,value in sets.items()}
    result['applied'] = True
    result['method'] = 'Evaluated native triangle closest point inside bounded physical component; '
    result['method'] += 'barycentrics, winding, oriented normal and tangent exported without moving locators.'
    return result
