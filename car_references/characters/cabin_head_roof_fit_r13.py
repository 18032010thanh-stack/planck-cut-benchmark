"""Rigid S08 head placement inside the unchanged native cabin roof.

The source head/hair/face curves stay exact. Only a physically protruding
head receives a car-local downward translation. Existing roof geometry must
hide the upper continuation while the observed eyes, nose and mouth remain
visible through the existing native thin-sheet glass. No mask or occluder
is added, and no hand/cuff/body group is moved.
"""
from __future__ import annotations

SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
MAX_TRANSLATION_M = .18
ROOF_CLEARANCE_M = .002


def fit_geometry(scene, drawing, spec):
    import bpy
    from mathutils import Vector, Matrix
    from bpy_extras.object_utils import world_to_camera_view
    from .native_candidate import _point, _world_canvas
    from .window_lean_art_r08 import _car_bvh, _geometry

    frame = spec.get('placement_evidence', {}).get('frame')
    if (not isinstance(frame, int) or not 150 <= frame <= 185
            or spec.get('source_sha256') != SOURCE_SHA256
            or spec.get('reference_frame') != 162
            or not spec.get('drawing_id', '').startswith('owner_s08_road_driver_hold')
            or spec.get('native_cabin_head_roof_fit_r13') is not True):
        raise ValueError('Native cabin head fit requires the exact late S08 source scope')
    if 'head' not in drawing.groups or 'face' not in drawing.groups:
        raise RuntimeError('S08 head fit requires the original separate head and face groups')
    head = drawing.groups['head']
    if drawing.groups['face'].parent != head:
        raise RuntimeError('S08 face must retain its original rigid head parenting')
    vehicle = scene.objects.get('V01_E46_ROOT')
    if vehicle is None:
        raise RuntimeError('S08 head fit has no original licensed cabin')
    placement = spec['measured_placement']
    origin = scene.camera.matrix_world.translation.copy()
    up = (vehicle.matrix_world.to_3x3() @ Vector((0., 0., 1.))).normalized()
    inverse_vehicle = vehicle.matrix_world.inverted()
    deps = bpy.context.evaluated_depsgraph_get()
    car, owners, polygon_ids, native_objects = _car_bvh(scene, vehicle)
    before = head.matrix_world.copy()
    untouched = {key: drawing.groups[key].matrix_world.copy()
                 for key in ('body', 'neck', 'wheel_arm', 'wheel_hand') if key in drawing.groups}
    crown_objects = [o for o in drawing.layers
                     if str(o.get('shape_label', '')).startswith('S08 cropped crown') and not o.hide_render]
    if not crown_objects:
        raise RuntimeError('S08 head fit lost its exact original crown curves')

    def canvas(p):
        uv = world_to_camera_view(scene, scene.camera, p)
        return [float(uv.x*540.), float((1.-uv.y)*960.)]

    def world_source(p, layer=0.):
        return _world_canvas(drawing, _point(p, placement), 'head', layer)

    crown = [world_source((314.+17.*i/16, 418.4), 24.2) for i in range(17)]
    face_points = {name: world_source(point) for name, point in
                   (('near_eye', (316., 443.)), ('far_eye', (327., 442.)),
                    ('nose', (322., 448.)), ('mouth', (322., 453.)))}

    # The renderer's existing glass uses a named, verified Fresnel/transparent
    # construction. It is transmissive geometry, not an opaque roof blocker.
    glass_materials = {}
    for obj in vehicle.children_recursive:
        if obj.type != 'MESH':
            continue
        ev = obj.evaluated_get(deps)
        for material in ev.data.materials:
            if material is None:
                continue
            glass_materials[material.name] = bool(
                material.get('optical_model') == 'Symmetric exact dielectric Fresnel plus unrefracted transmission through source thin sheet'
                and material.use_nodes
                and any(node.type == 'BSDF_TRANSPARENT' for node in material.node_tree.nodes))

    def trace(point):
        ray = point-origin
        direction = ray.normalized()
        full_distance = ray.length
        current = origin.copy()
        glass = []
        for _ in range(12):
            p, normal, index, distance = car.ray_cast(current, direction, (point-current).length+.00001)
            if p is None or (p-origin).length >= full_distance-.00005:
                return {'opaque_occlusion': False, 'transmissive_native_surfaces': glass}
            owner = owners[index]
            obj = scene.objects[owner].evaluated_get(deps)
            material_index = obj.data.polygons[polygon_ids[index]].material_index
            material = obj.data.materials[material_index] if material_index < len(obj.data.materials) else None
            if material is None or not glass_materials.get(material.name, False):
                return {'opaque_occlusion': True, 'native_object': owner,
                        'native_polygon': polygon_ids[index],
                        'surface_world_m': list(p), 'nearer_by_m': full_distance-(p-origin).length,
                        'transmissive_native_surfaces': glass}
            glass.append({'native_object': owner, 'material': material.name})
            current = p+direction*.00005
        raise RuntimeError('S08 face ray exceeded its bounded native glass traversal')

    roof_samples = []
    roof_owners = set()
    maximum_protrusion = -float('inf')
    for obj in crown_objects:
        vertices, faces, samples = _geometry(obj, deps)
        for vertex in vertices:
            roof, normal, index, distance = car.ray_cast(vertex+up, -up, 1.6)
            if roof is None:
                raise RuntimeError('S08 crown has no actual native roof above its cabin footprint')
            local = inverse_vehicle @ roof
            if not 1.25 < local.z < 1.45 or normal.dot(up) < .5:
                raise RuntimeError('S08 crown resolved to a non-roof vehicle surface')
            gap = (vertex-roof).dot(up)
            maximum_protrusion = max(maximum_protrusion, gap)
            roof_owners.add(owners[index])
            roof_samples.append((gap, obj.name, roof.copy(), owners[index], polygon_ids[index]))
    allowed_roof_occluders = roof_owners | {'V01_E46_DERIVED_ROOF_LINING', 'V01_INTERIOR_FRONT_HEADER'}
    baseline = {'schema': 'CAR_S08_NATIVE_ROOF_BOUND_RIGID_HEAD_POSE_R13', 'frame': frame,
                'source_sha256': SOURCE_SHA256, 'source_hair_head_and_face_paths_unchanged': True,
                'native_car_and_camera_unchanged': True, 'no_mask_or_extra_occluder_added': True,
                'native_roof_objects': sorted(roof_owners), 'native_car_meshes_checked': len(native_objects),
                'original_maximum_crown_protrusion_m': maximum_protrusion,
                'source_position_residual_explicit': True,
                'full_metric_head_torso_anatomy_claimed': False,
                'native_visual_pass': False, 'native_motion_pass': False}
    if maximum_protrusion <= 0.:
        return dict(baseline, head_adjustment_needed=False, rigid_translation_world_m=[0., 0., 0.],
                    rigid_translation_m=0., source_head_projection_unchanged=True,
                    other_actor_groups_unchanged=True)

    lower = maximum_protrusion + ROOF_CLEARANCE_M
    chosen = None
    for step in range(41):
        amount = lower+step*.001
        if amount > MAX_TRANSLATION_M:
            break
        delta = -up*amount
        crown_traces = [trace(p+delta) for p in crown]
        if not all(r['opaque_occlusion'] and r.get('native_object') in allowed_roof_occluders for r in crown_traces):
            continue
        face_traces = {name: trace(p+delta) for name, p in face_points.items()}
        if any(r['opaque_occlusion'] for r in face_traces.values()):
            continue
        chosen = amount, delta, crown_traces, face_traces
        break
    if chosen is None:
        raise RuntimeError('S08 needs a separately reviewed head registration: no bounded rigid roof/face solution')
    amount, delta, crown_traces, face_traces = chosen
    head.matrix_world = Matrix.Translation(delta) @ before
    head['native_cabin_head_roof_fit_r13'] = int(frame)
    bpy.context.view_layer.update()
    if any(max(abs(matrix[i][j]-drawing.groups[key].matrix_world[i][j]) for i in range(4) for j in range(4)) > 1e-8
           for key, matrix in untouched.items()):
        raise RuntimeError('S08 rigid head adjustment moved an existing body, neck, cuff or hand group')
    after_face = {name: world_source(point) for name, point in
                  (('near_eye', (316., 443.)), ('far_eye', (327., 442.)),
                   ('nose', (322., 448.)), ('mouth', (322., 453.)))}
    if any((after_face[name]-face_points[name]-delta).length > .000002 for name in face_points):
        raise RuntimeError('S08 head group did not retain one exact rigid translation')
    face_displacements = {name: {'source_canvas': canvas(face_points[name]), 'native_canvas': canvas(after_face[name]),
                                'world_m': list(after_face[name]), 'visible_native_ray': face_traces[name]}
                          for name in face_points}
    return dict(baseline, head_adjustment_needed=True, rigid_translation_world_m=list(delta),
                rigid_translation_m=amount, roof_clearance_target_m=ROOF_CLEARANCE_M,
                upper_crown_genuinely_occluded_by_existing_roof=True,
                crown_occlusion_witnesses=crown_traces, source_face_landmarks=face_displacements,
                source_head_projection_unchanged=False, other_actor_groups_unchanged=True,
                final_image_and_visible_neck_continuity_review_required=True)
