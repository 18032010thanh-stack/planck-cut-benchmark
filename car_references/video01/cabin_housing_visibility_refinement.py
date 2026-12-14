"""One fixed S19/S21 housing with a real, visible recessed front surface.

Actual G410/G456 and H466 establish a defect in the earlier authored
ellipsoid: its own opaque surface hides all 40 recess centroids from S21.
This candidate replaces that authored housing, seam, recess and support only.
The genuine E46, existing narrow roof pad, lining, inner rail trim, cameras,
materials, lights and contact locators remain intact.

The two apparent source dark marks are not a proven homologous 3D point.
This is a visibility/construction canary, not a camera/recess-position fit.
The same fixed geometry is used in both shots, without per-frame placement.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from . import cabin_overhead_refinement as O

SCHEMA = 'V01_R12_CABIN_HOUSING_VISIBILITY_CANDIDATE'
STATUS = 'VISIBILITY_CANARY_PENDING_NATIVE_410_456_HOLDOUT_466'
PREFIX = 'V01_CABIN_HOUSING_R12_'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
REPLACED_NAMES = tuple(O.PREFIX + suffix for suffix in (
    'ROUNDED_HOUSING', 'LOWER_RIM', 'DARK_RECESS', 'CURVED_SUPPORT'))

# Keep the previous fixed assembly's metric envelope and orientation. Its
# front is a shallow dome with a rounded shoulder, rather than an ellipsoid
# whose upper patch faces away from the lower S21 camera.
FRONT_Y_M = -.0190
FRONT_DOME_M = .0015
FACE_X_FACTOR = math.sqrt(1. - (FRONT_Y_M / (O.HOUSING_SIZE[1] / 2)) ** 2)
FACE_Z_FACTOR = FACE_X_FACTOR
# The previous recess was centred within 0.44mm of the long-axis midpoint.
# Retain that centre convention; the lower Z fits the physical front face.
# This is deliberately not a fit through two uncertain source dark marks.
RECESS_XZ_M = (0., .0205)
RECESS_OPENING_RADII_M = (.0048, .0058)
RECESS_FLOOR_RADII_FACTOR = .86
RECESS_DEPTH_M = .0008
SIDES = 64
FACE_RINGS = 8


def _face_y(x, z):
    a, _, c = (size / 2 for size in O.HOUSING_SIZE)
    r2 = (x / (a * FACE_X_FACTOR)) ** 2 + (z / (c * FACE_Z_FACTOR)) ** 2
    return FRONT_Y_M - FRONT_DOME_M * max(0., 1. - r2)


def housing_geometry():
    """Closed native solid, with one opening, cavity walls and dark floor.

    Returns car-local vertices, polygons, and each polygon's physical role.
    There is no face spanning the aperture and no decal over opaque geometry.
    """
    a, b, c = (size / 2 for size in O.HOUSING_SIZE)
    hx, hz = RECESS_XZ_M
    rx, rz = RECESS_OPENING_RADII_M
    vertices, faces, roles, loops = [], [], [], []

    def loop(points):
        ids = tuple(range(len(vertices), len(vertices) + len(points)))
        vertices.extend(O._housing_point(p) for p in points)
        loops.append(ids)
        return ids

    def connect(inner, outer, role, reverse=False):
        for i in range(SIDES):
            j = (i + 1) % SIDES
            face = (inner[i], outer[i], outer[j], inner[j])
            faces.append(tuple(reversed(face)) if reverse else face)
            roles.append(role)

    # Eight rings follow the shallow dome from the opening to its perimeter.
    for row in range(FACE_RINGS + 1):
        u = row / FACE_RINGS
        points = []
        for i in range(SIDES):
            t = math.tau * i / SIDES
            ix, iz = hx + rx * math.cos(t), hz + rz * math.sin(t)
            ox, oz = a * FACE_X_FACTOR * math.cos(t), c * FACE_Z_FACTOR * math.sin(t)
            x, z = ix * (1 - u) + ox * u, iz * (1 - u) + oz * u
            points.append((x, _face_y(x, z), z))
        loop(points)
        if row:
            connect(loops[-2], loops[-1], 'FRONT_DOME')

    # Keep the original ellipsoidal shoulder/back. Only the near side is
    # truncated into a physical face; the new solid stays inside the original
    # analytic metric envelope. That avoids making the already broad S21
    # silhouette larger just to expose a small feature.
    for y in (-.016, -.009, 0., .009, .018, b * .67, .030, .034):
        radius = math.sqrt(1. - (y / b) ** 2)
        loop([(a * radius * math.cos(math.tau * i / SIDES), y,
               c * radius * math.sin(math.tau * i / SIDES)) for i in range(SIDES)])
        connect(loops[-2], loops[-1], 'ROUNDED_SHOULDER')

    rear_center = len(vertices)
    vertices.append(O._housing_point((0., b, 0.)))
    for i in range(SIDES):
        faces.append((rear_center, loops[-1][(i + 1) % SIDES], loops[-1][i]))
        roles.append('REAR_CAP')

    floor_points = []
    for i in range(SIDES):
        t = math.tau * i / SIDES
        x = hx + rx * RECESS_FLOOR_RADII_FACTOR * math.cos(t)
        z = hz + rz * RECESS_FLOOR_RADII_FACTOR * math.sin(t)
        floor_points.append((x, _face_y(x, z) + RECESS_DEPTH_M, z))
    opening = loops[0]
    floor_loop = loop(floor_points)
    connect(floor_loop, opening, 'RECESS_WALL')
    floor_center = len(vertices)
    vertices.append(O._housing_point((hx, _face_y(hx, hz) + RECESS_DEPTH_M, hz)))
    for i in range(SIDES):
        faces.append((floor_center, floor_loop[i], floor_loop[(i + 1) % SIDES]))
        roles.append('RECESS_FLOOR')
    return vertices, faces, roles


def rim_geometry():
    # The rear portion retains the original ellipsoid, so this seam is the
    # exact existing geometry and material, not a larger replacement rim.
    return O.ring_geometry()


def support_roof_anchor():
    """An exact centreline point of the preserved source-derived roof pad."""
    target_x = .060
    points = [(x * .96, y + .010, z - .036) for x, y, z in O.SOURCE_ROOF_FRONT]
    for a, b in zip(points, points[1:]):
        if a[0] <= target_x <= b[0]:
            u = (target_x - a[0]) / (b[0] - a[0])
            return tuple(a[k] * (1 - u) + b[k] * u for k in range(3))
    raise RuntimeError('Support attachment is outside the source roof-pad span')


def support_points():
    # Retain the existing broad route and circular cross-section; change only
    # the roof attachment and its adjacent bend. The last endpoint remains
    # embedded in the fixed housing. No unsupported high source silhouette
    # is used to push this bracket through the genuine roof.
    anchor = support_roof_anchor()
    points = [anchor, (.100, -.270, 1.268), *O.SUPPORT_POINTS[2:]]
    result = [points[0]]
    for a, b in zip(points, points[1:]):
        result.extend((O._add(O._mul(a, .75), O._mul(b, .25)),
                       O._add(O._mul(a, .25), O._mul(b, .75))))
    result.append(points[-1])
    return result


def support_geometry():
    return O.tube_geometry(support_points(), .009, 12)


def fixed_geometry_digest():
    payload = {'housing': housing_geometry(), 'rim': rim_geometry(),
               'support': support_geometry()}
    return hashlib.sha256(json.dumps(payload, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def _camera_state(camera):
    return (tuple(v for row in camera.matrix_world for v in row),
            camera.data.type, camera.data.lens, camera.data.sensor_fit,
            camera.data.sensor_width, camera.data.sensor_height,
            camera.data.shift_x, camera.data.shift_y,
            camera.data.clip_start, camera.data.clip_end)


def _native_recess_visibility(scene, root, housing, roles):
    """Raycast the evaluated native scene meshes, excluding hidden replaces.

    Native object raycasts avoid Scene.ray_cast's viewport-vs-render hide
    ambiguity. All car child meshes that can render are tested, not merely
    the housing. Glass hits are reported as geometry, not inferred radiance.
    """
    import bpy
    depsgraph = bpy.context.evaluated_depsgraph_get()
    origin = scene.camera.matrix_world.translation.copy()
    visible = [obj for obj in root.children_recursive
               if obj.type == 'MESH' and not obj.hide_render]
    evaluated = [(obj, obj.evaluated_get(depsgraph)) for obj in visible]
    rows = []
    for polygon in housing.data.polygons:
        if roles[polygon.index] != 'RECESS_FLOOR':
            continue
        target = housing.matrix_world @ polygon.center
        delta = target - origin
        distance = delta.length
        direction = delta.normalized()
        first = None
        for obj, ev in evaluated:
            inverse = ev.matrix_world.inverted()
            local_origin = inverse @ origin
            local_direction = (inverse.to_3x3() @ direction).normalized()
            found, point, normal, face_index = ev.ray_cast(local_origin, local_direction)
            if not found:
                continue
            world_point = ev.matrix_world @ point
            hit_distance = (world_point - origin).length
            if hit_distance < scene.camera.data.clip_start or hit_distance > distance + .00002:
                continue
            if first is None or hit_distance < first['distance_m']:
                first = {'object': obj.name, 'polygon_index': int(face_index),
                         'distance_m': float(hit_distance),
                         'target_minus_hit_m': float(distance - hit_distance)}
        floor_visible = (first is not None and first['object'] == housing.name and
                         0 <= first['polygon_index'] < len(roles) and
                         roles[first['polygon_index']] == 'RECESS_FLOOR')
        rows.append({'target_floor_polygon': int(polygon.index),
                     'first_hit': first, 'floor_visible': floor_visible})
    count = sum(row['floor_visible'] for row in rows)
    # This guard asks only whether a physical floor can be seen. It does not
    # upgrade source registration, visual quality, or lighting into a PASS.
    if len(rows) != SIDES or count < SIDES // 4:
        raise RuntimeError('Native cabin recess is still materially occluded: '
                           + json.dumps({'visible': count, 'tested': len(rows)}))
    return {'method': 'Evaluated native object raycasts through render-visible car meshes',
            'tested_floor_polygons': len(rows), 'visible_floor_polygons': count,
            'minimum_visibility_guard': SIDES // 4,
            'witnesses': rows, 'visual_pass': False}


def _native_support_attachments(root, pad, housing, support):
    """Native overlap witnesses at both ends, never a floating locator."""
    import bpy
    from mathutils import Vector
    graph = bpy.context.evaluated_depsgraph_get()
    points = support_points()
    rows = []
    for label, end, inward, other in (
            ('ROOF_PAD', points[0], points[1], pad),
            ('HOUSING', points[-1], points[-2], housing)):
        # Two millimetres inside the bracket cap; test a shared physical
        # volume point in both solids, rather than equality of named empties.
        offset = (Vector(inward) - Vector(end)).normalized() * .002
        car_point = Vector(end) + offset
        world_point = root.matrix_world @ car_point
        witnesses = []
        for obj in (support, other):
            ev = obj.evaluated_get(graph)
            inverse = ev.matrix_world.inverted()
            origin = inverse @ world_point
            normal_matrix = ev.matrix_world.to_3x3().inverted().transposed()
            for sign in (-1., 1.):
                direction = (root.matrix_world.to_3x3() @ Vector((0., 0., sign))).normalized()
                local_direction = (inverse.to_3x3() @ direction).normalized()
                found, point, normal, index = ev.ray_cast(origin, local_direction)
                if not found:
                    raise RuntimeError('Native support attachment ray missed ' + obj.name)
                distance = (ev.matrix_world @ point - world_point).length
                outward = (normal_matrix @ normal).normalized().dot(direction)
                if not (.00005 < distance < .25 and outward > 1.e-5):
                    raise RuntimeError('Native bracket endpoint is not inside both attached solids')
                witnesses.append({'object': obj.name, 'ray_Z_sign': sign,
                                  'exit_polygon_index': int(index),
                                  'exit_distance_m': float(distance),
                                  'exit_outward_normal_dot_ray': float(outward)})
        rows.append({'end': label, 'shared_interior_point_car_m': list(car_point),
                     'native_exit_rays': witnesses})
    return {'method': 'Shared interior points with native outward exit rays through both closed solids',
            'endpoints': rows, 'mechanical_load_or_character_contact_pass': False}


def _native_geometry_match(obj, geometry):
    vertices, faces = geometry[:2]
    if len(vertices) != len(obj.data.vertices) or len(faces) != len(obj.data.polygons):
        raise RuntimeError('Native housing assembly topology count differs from its fixed generator')
    error = max(abs(a - b) for vertex, expected in zip(obj.data.vertices, vertices)
                for a, b in zip(vertex.co, expected))
    if error > 2.e-7 or any(tuple(poly.vertices) != tuple(face)
                           for poly, face in zip(obj.data.polygons, faces)):
        raise RuntimeError('Native housing assembly differs from its fixed pure geometry')
    return {'object': obj.name, 'vertices': len(vertices), 'polygons': len(faces),
            'maximum_native_float_position_error_m': error, 'polygon_indices_identical': True}


def refine_cabin_housing_visibility(frame, vehicle):
    """Run after the existing overhead and inner-trim hooks; S19/S21 only."""
    frame = int(frame)
    if not (393 <= frame <= 422 or 456 <= frame <= 474):
        return {'schema': SCHEMA, 'frame': frame, 'applied': False}
    import bpy
    from .body_normal_refinement import _mesh_fingerprints
    scene = bpy.context.scene
    root = vehicle['root']
    if vehicle.get('source_sha256') != SOURCE_SHA256 or root.get('vehicle_state') != 'clean':
        raise RuntimeError('Housing visibility requires the locked clean E46')
    old = [bpy.data.objects.get(name) for name in REPLACED_NAMES]
    pad = bpy.data.objects.get(O.PREFIX + 'NARROW_ROOF_EDGE_PAD')
    trim = bpy.data.objects.get('V01_E46_SOURCE_DERIVED_INNER_ROOF_RAILS')
    if any(obj is None or obj.parent != root for obj in old + [pad, trim]):
        raise RuntimeError('Run the verified G overhead and trim before housing visibility')
    if any(obj.name.startswith(PREFIX) for obj in scene.objects):
        raise RuntimeError('Housing visibility candidate was already built')
    if any(obj.hide_render for obj in old):
        raise RuntimeError('Existing housing visibility differs from the audited G baseline')
    baseline_geometry = [_native_geometry_match(obj, geometry) for obj, geometry in zip(old, (
        O.housing_geometry(), O.ring_geometry(), O.recess_geometry(),
        O.tube_geometry(O._smoothed_support_points(), .009, 12)))]
    bpy.context.view_layer.update()
    protected = list(root.children_recursive)
    geometry_before = O._geometry_hash(protected)
    meshes_before = {obj.name: _mesh_fingerprints(obj.data) for obj in protected if obj.type == 'MESH'}
    camera_before = _camera_state(scene.camera)
    lights_before = {obj.name: (tuple(v for row in obj.matrix_world for v in row),
                               obj.data.energy, tuple(obj.data.color))
                     for obj in scene.objects if obj.type == 'LIGHT'}
    visibility_before = {obj.name: bool(obj.hide_render) for obj in scene.objects}
    materials = [old[0].data.materials[0], old[2].data.materials[0]]
    if any(mat is None for mat in materials):
        raise RuntimeError('Audited housing/recess materials missing')

    vertices, faces, roles = housing_geometry()
    mesh = bpy.data.meshes.new(PREFIX + 'one closed housing mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for mat in materials:
        mesh.materials.append(mat)
    for polygon, role in zip(mesh.polygons, roles):
        polygon.material_index = int(role in ('RECESS_WALL', 'RECESS_FLOOR'))
        polygon.use_smooth = role not in ('REAR_CAP', 'RECESS_WALL', 'RECESS_FLOOR')
    housing = bpy.data.objects.new(PREFIX + 'CLOSED_HOUSING_WITH_RECESS', mesh)
    scene.collection.objects.link(housing)
    housing.parent = root
    housing.matrix_parent_inverse.identity()
    housing.matrix_basis.identity()

    def part(name, geometry, material):
        v, f = geometry
        data = bpy.data.meshes.new(PREFIX + name + ' mesh')
        data.from_pydata(v, [], f)
        data.update()
        data.materials.append(material)
        for polygon in data.polygons:
            polygon.use_smooth = True
        obj = bpy.data.objects.new(PREFIX + name, data)
        scene.collection.objects.link(obj)
        obj.parent = root
        obj.matrix_parent_inverse.identity()
        obj.matrix_basis.identity()
        return obj

    rim = part('REAR_SEAM', rim_geometry(), old[1].data.materials[0])
    support = part('PAD_ATTACHED_SUPPORT', support_geometry(), old[3].data.materials[0])
    for obj in (housing, rim, support):
        obj['revision'] = SCHEMA
        obj['scope'] = 'S19_S21_FIXED_OVERHEAD_VISIBILITY_CANDIDATE'
        obj['geometry_signature'] = fixed_geometry_digest()
        obj['quality_pass'] = False
        obj['source_feature_identity'] = 'Rounded housing and recess observed; exact homologous mark identity OPEN'
        obj['per_frame_geometry'] = False
        obj['reference_pixels_or_ai'] = False
    for obj in old:
        obj.hide_render = True
    bpy.context.view_layer.update()

    if geometry_before != O._geometry_hash(protected):
        raise RuntimeError('Housing candidate changed existing geometry or contact transforms')
    if any(meshes_before[obj.name] != _mesh_fingerprints(obj.data)
           for obj in protected if obj.type == 'MESH'):
        raise RuntimeError('Housing candidate changed protected topology/UV/material slots/normals flags')
    if camera_before != _camera_state(scene.camera):
        raise RuntimeError('Housing candidate changed the camera')
    lights_after = {obj.name: (tuple(v for row in obj.matrix_world for v in row),
                              obj.data.energy, tuple(obj.data.color))
                    for obj in scene.objects if obj.type == 'LIGHT'}
    if lights_before != lights_after:
        raise RuntimeError('Housing candidate changed physical lights')
    changed_visibility = sorted(name for name, state in visibility_before.items()
                                if bpy.data.objects[name].hide_render != state)
    if changed_visibility != sorted(REPLACED_NAMES):
        raise RuntimeError('Housing visibility mutation escaped the four authored objects')
    native_geometry = [_native_geometry_match(housing, (vertices, faces)),
                       _native_geometry_match(rim, rim_geometry()),
                       _native_geometry_match(support, support_geometry()),
                       _native_geometry_match(pad, O.pad_geometry())]
    native_visibility = _native_recess_visibility(scene, root, housing, roles)
    native_attachment = _native_support_attachments(root, pad, housing, support)
    proof = {'schema': SCHEMA, 'status': STATUS, 'applied': True, 'frame': frame,
             'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'fixed_geometry_sha256': fixed_geometry_digest(),
             'native_objects': [housing.name, rim.name, support.name],
             'hidden_existing_authored_objects': changed_visibility,
             'source_asset_sha256': SOURCE_SHA256,
             'housing_center_and_orientation_retained': True,
             'recess_depth_m': RECESS_DEPTH_M,
             'recess_aperture_size_m': [2 * x for x in RECESS_OPENING_RADII_M],
             'native_recess_visibility': native_visibility,
             'baseline_native_geometry_matches': baseline_geometry,
             'native_geometry_matches': native_geometry,
             'native_support_attachments': native_attachment,
             'support_pad_centerline_anchor_car_m': support_roof_anchor(),
             'support_radius_m': .009, 'existing_pad_radius_m': .0065,
             'protected_geometry_sha256_before': geometry_before,
             'protected_geometry_sha256_after': O._geometry_hash(protected),
             'original_geometry_topology_UV_material_slots_unchanged': True,
             'camera_lights_world_lining_trim_seat_wheel_contacts_unchanged': True,
             'existing_materials_reused_without_node_edits': True,
             'canaries': [410, 456], 'holdout': [466],
             'open_constraints': ['Source recess identities are not yet proven homologous.',
                 'Camera and projected recess position remain OPEN; no per-view fit is applied.',
                 'Housing/support appearance and silhouette require actual canaries.',
                 'Source micromotion/parallax is separate and not included in this fixed candidate.',
                 'Building seen through windshield is not an interior housing/roof fix.'],
             'local_Blender_executed': False, 'visual_pass': False, 'motion_pass': False}
    scene['cabin_housing_visibility_refinement_json'] = json.dumps(proof, sort_keys=True)
    return proof
