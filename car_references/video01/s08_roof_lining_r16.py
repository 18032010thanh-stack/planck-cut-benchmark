"""S08-only physical headliner conformed beneath the licensed outer roof.

The earlier 32mm inset was an inferred cabin surface, and its front corners
extended beyond the roof footprint. This retains the same 145-vertex native
surface and material, moves its boundary inward, then places every vertex
10mm below the actual roof. The licensed exterior, camera, glass, header,
seats, wheel and all contact anchors are protected. This is an environment
candidate; it cannot grant visual or motion acceptance.
"""
from __future__ import annotations

from .s08_source_header_r15 import ASSET_SHA256, FRAME_RANGE, _mesh_hash

ORIGINAL_LINING_SHA256 = '327cc49ef3f98df97a0dd6df3cbfa38f2dc05c1f0977030215e13a530bdd16c8'
ROOF_INSET_M = .010
MIN_ROOF_CLEARANCE_M = .005
MAX_VERTEX_CHANGE_M = .045


def build_s08_roof_lining(frame, vehicle):
    if isinstance(frame, bool) or not isinstance(frame, int):
        raise ValueError('S08 lining frame must be an integer')
    if not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        return {'applied': False, 'frame': frame, 'scope': 'S08_ONLY'}
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from .body_normal_refinement import _select_source_body

    scene = bpy.context.scene
    root = vehicle['root']
    if vehicle.get('source_sha256') != ASSET_SHA256 or root.get('vehicle_state') != 'clean':
        raise RuntimeError('S08 lining requires the unchanged licensed clean E46')
    lining = scene.objects.get('V01_E46_DERIVED_ROOF_LINING')
    header = scene.objects.get('V01_INTERIOR_FRONT_HEADER')
    if (lining is None or header is None or lining.parent != root
            or header.parent != root or header.get('s08_source_roof_header_r15') is not True):
        raise RuntimeError('S08 lining requires the explicit measured-header environment')
    if lining.hide_render or lining.get('s08_source_roof_lining_r16'):
        raise RuntimeError('S08 lining is hidden or was already conformed')
    if _mesh_hash(lining.data) != ORIGINAL_LINING_SHA256:
        raise RuntimeError('S08 original lining geometry differs from its native evidence')
    if (max(abs(v) for v in lining.location) > 2e-6
            or max(abs(v-1.) for v in lining.scale) > 2e-6
            or max(abs(v) for v in lining.rotation_euler) > 2e-6):
        raise RuntimeError('S08 original lining registration changed')
    if any(o.name.startswith('V01_CABIN_') for o in root.children_recursive):
        raise RuntimeError('S19/S21 overhead geometry is not an S08 input')
    camera_before = scene.camera.matrix_world.copy()
    protected = {o.name: (o.matrix_world.copy(), _mesh_hash(o.data) if o.type == 'MESH' else None)
                 for o in root.children_recursive if o != lining}
    original_materials = tuple(lining.data.materials)
    original_faces = [tuple(p.vertices) for p in lining.data.polygons]
    original = [v.co.copy() for v in lining.data.vertices]
    if len(original) != 145:
        raise RuntimeError('S08 licensed-derived roof topology changed')

    body, body_selection = _select_source_body(vehicle['objects'])
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(deps)
    mesh = evaluated.to_mesh()
    inverse_root = root.matrix_world.inverted()
    try:
        mesh.calc_loop_triangles()
        roof = BVHTree.FromPolygons(
            [inverse_root @ (evaluated.matrix_world @ v.co) for v in mesh.vertices],
            [tuple(t.vertices) for t in mesh.loop_triangles], all_triangles=True)
    finally:
        evaluated.to_mesh_clear()

    def surface(point):
        hit, normal, index, distance = roof.ray_cast(
            point + Vector((0., 0., .5)), Vector((0., 0., -1.)), 1.)
        if hit is None or not 1.24 < hit.z < 1.41 or normal.z < .25:
            raise RuntimeError('S08 conformed lining has no actual licensed roof over its footprint')
        return hit

    centre_y = (min(p.y for p in original) + max(p.y for p in original)) / 2.
    new_points = []
    movements = []
    for old in original:
        point = Vector((old.x * .99, centre_y + (old.y-centre_y) * .98, old.z))
        point.z = surface(point).z - ROOF_INSET_M
        new_points.append(point)
        movements.append((point-old).length)
    if max(movements) > MAX_VERTEX_CHANGE_M:
        raise RuntimeError('S08 lining correction exceeds its bounded native derivation')

    # Check all vertices plus every triangle centroid and edge midpoint before
    # changing the existing mesh. A vertex-only check would miss a curved roof.
    checks = list(new_points)
    lining.data.calc_loop_triangles()
    for triangle in lining.data.loop_triangles:
        a, b, c = (new_points[i] for i in triangle.vertices)
        checks.extend(((a+b+c)/3., (a+b)/2., (b+c)/2., (c+a)/2.))
    gaps = [surface(point).z-point.z for point in checks]
    if min(gaps) < MIN_ROOF_CLEARANCE_M:
        raise RuntimeError('S08 lining would cross the unchanged licensed outer roof')
    for vertex, point in zip(lining.data.vertices, new_points):
        vertex.co = point
    lining.data.update()
    bpy.context.view_layer.update()
    if tuple(lining.data.materials) != original_materials or [tuple(p.vertices) for p in lining.data.polygons] != original_faces:
        raise RuntimeError('S08 lining changed original topology or opaque material')
    if scene.camera.matrix_world != camera_before:
        raise RuntimeError('S08 lining changed the camera')
    for name, (matrix, sha) in protected.items():
        obj = scene.objects[name]
        if obj.matrix_world != matrix or (sha is not None and _mesh_hash(obj.data) != sha):
            raise RuntimeError('S08 lining changed a protected native part: '+name)
    lining['s08_source_roof_lining_r16'] = True
    lining['derivation_r16'] = 'Original native lining topology and opacity, boundary inset1%X/2%Y, conformed10mm under measured licensed outer roof.'
    return {
        'schema': 'S08_LICENSED_ROOF_CONFORMED_LINING_R16', 'applied': True,
        'frame': frame, 'scope_frames': list(FRAME_RANGE), 'source_asset_sha256': ASSET_SHA256,
        'original_lining_sha256': ORIGINAL_LINING_SHA256, 'lining_sha256': _mesh_hash(lining.data),
        'vertices': len(new_points), 'roof_support_samples': len(checks),
        'target_roof_inset_m': ROOF_INSET_M, 'minimum_actual_roof_clearance_m': min(gaps),
        'maximum_actual_roof_clearance_m': max(gaps), 'maximum_vertex_change_m': max(movements),
        'original_opaque_material_and_topology_retained': True,
        'camera_licensed_exterior_glass_header_seats_wheel_contacts_unchanged': True,
        'new_object_count': 0, 'source_image_mask_or_texture_used': False,
        'environment_revision_changed': True, 'native_visual_pass': False,
        'native_motion_pass': False, 'whole_shot_acceptance': False,
    }
