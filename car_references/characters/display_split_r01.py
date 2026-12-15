"""Two native display passes with separate method and gated production scope.

The source palette and its .75/255 numeric tolerance are unchanged. Actors
are constructed under a temporary Standard view; the saved source scene
retains AgX. The environment pass changes only actor camera-ray visibility.
The actor pass uses the same camera/geometry with native opaque holdouts.
The production builder retains its existing environment gate. This module
cannot create that gate, activate an environment job, or accept visual QA.
S10 and the explicit fifteen S22 frames use the separately checked native
unrefracted thin-sheet method. All other scopes retain opaque-only transport.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import time
import zlib

FRAMES = frozenset((226, 241, 285))
SHOTS = {226: 'V01_S11', 241: 'V01_S12', 285: 'V01_S15'}
PRODUCTION_SHOTS = {frame: shot for shot, start, end in (
    ('V01_S10', 204, 217), ('V01_S11', 219, 232),
    ('V01_S12', 234, 246), ('V01_S15', 279, 290), ('V01_S16', 293, 332),
    ('V01_S22', 475, 489))
    for frame in range(start, end + 1)}
# S16 eligibility is explicit for its complete shot. Recovery requests keep
# every earlier valid beauty and select only missing/unrendered frames;
# every requested frame still needs its own native strict occlusion proof.
# Only S22's fifteen observed earring-palette failures use this extension.
# Existing calibrated native frames490–498 retain their original producer.
PRODUCTION_FRAMES = frozenset(PRODUCTION_SHOTS)
METHOD_SCOPE = 'EXACT_METHOD_STILL'
PRODUCTION_SCOPE = 'VERIFIED_GATE_PRODUCTION_ACTOR'
SCALAR_ALPHA_FRAMES = frozenset((*range(204,218), *range(475,490)))
PROPERTY = 'car_character_native_display_split_r01'
SCHEMA = 'CAR_CHARACTER_NATIVE_DISPLAY_SPLIT_R01'
RAY_FLAGS = ('visible_camera', 'visible_diffuse', 'visible_glossy',
             'visible_transmission', 'visible_volume_scatter', 'visible_shadow')
RENDERABLE = frozenset(('MESH', 'CURVE', 'SURFACE', 'FONT', 'META', 'VOLUME', 'CURVES', 'POINTCLOUD'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def view_state(scene):
    return {'view_transform': scene.view_settings.view_transform,
            'look': scene.view_settings.look, 'exposure': float(scene.view_settings.exposure),
            'gamma': float(scene.view_settings.gamma),
            'use_curve_mapping': bool(scene.view_settings.use_curve_mapping),
            'display_device': scene.display_settings.display_device}


def set_view(scene, values):
    scene.display_settings.display_device = values['display_device']
    for key in ('view_transform', 'look', 'exposure', 'gamma', 'use_curve_mapping'):
        setattr(scene.view_settings, key, values[key])


STANDARD = {'view_transform': 'Standard', 'look': 'None', 'exposure': 0.0,
            'gamma': 1.0, 'use_curve_mapping': False, 'display_device': 'sRGB'}
FINISHING = ('Saved AgX scene requires display_split_r01 native AgX environment '
    'with actor camera visibility disabled, then native Standard actor with actual opaque scene holdouts; '
    'compose unassociated PNG alpha in display-linear sRGB, then existing title/dialogue finishing. '
    'Method or verified-gate production scope is declared separately; no visual acceptance is implied.')


def build_method_under_standard(scene, result, frame, builder):
    """Use the existing genuine-GitHub builder/calibrator under an explicit view."""
    if frame not in FRAMES or result.get('shot_id') != SHOTS[frame]:
        raise ValueError('Display split is limited to the exact F226/S11, F241/S12 and F285/S15 method stills')
    if result.get('character_activation') or result.get('character_production'):
        raise ValueError('Display split cannot activate production actors')
    return _build_under_standard(scene, result, frame, builder, METHOD_SCOPE)


def production_activation(activation):
    """Require the concrete identity already verified by the existing host gate."""
    from car_references.infra.character_activation import MODE, REFERENCE_SHA256
    if (not isinstance(activation, dict) or activation.get('mode') != MODE
            or activation.get('environment_gate') != 'PASS' or not activation.get('environment_gate_id')
            or activation.get('reference_sha256') != REFERENCE_SHA256
            or len(activation.get('environment_gate_sha256', '')) != 64
            or not activation.get('environment_gate_file')
            or not isinstance(activation.get('validated_environment_dependencies'), int)
            or activation['validated_environment_dependencies'] <= 0
            or activation.get('acceptance_origin') != 'RECORDED_ACTUAL_REVIEW_NOT_INFERRED_FROM_RENDER_SUCCESS'):
        raise ValueError('Production display split requires the existing verified environment activation identity')
    return dict(activation)


def build_production_under_standard(scene, result, frame, builder):
    """Wrap the original gated builder only for the explicit frame/shot scope."""
    if frame not in PRODUCTION_FRAMES or result.get('shot_id') != PRODUCTION_SHOTS[frame]:
        raise ValueError('Production display split is outside its explicit source-visible frame/shot scope')
    production_activation(result.get('character_activation'))
    if result.get('pose_diagnostic_only') or result.get('character_method_canary'):
        raise ValueError('A diagnostic actor cannot enter production display split')
    _build_under_standard(scene, result, frame, builder, PRODUCTION_SCOPE)
    return result['character_production']


def _actor_gate_id(obj):
    """Use the original native actor root tag; do not invent per-curve gates."""
    current = obj
    while current is not None:
        if current.get('character_activation_gate_id'):
            return current['character_activation_gate_id']
        current = current.parent
    return None


def _build_under_standard(scene, result, frame, builder, scope):
    production = scope == PRODUCTION_SCOPE
    activation = production_activation(result.get('character_activation')) if production else None
    original = view_state(scene)
    if (original['view_transform'] != 'AgX' or original['display_device'] != 'sRGB'
            or original['exposure'] != 0.0 or original['gamma'] != 1.0 or original['use_curve_mapping']):
        raise ValueError('This bounded display split requires the unchanged zero-exposure AgX environment')
    existing = set(scene.objects.keys())
    try:
        set_view(scene, STANDARD)
        builder(scene, result, frame)
    finally:
        set_view(scene, original)
    if view_state(scene) != original:
        raise RuntimeError('Temporary actor view did not restore the original AgX scene')
    actors = [obj for obj in scene.objects if obj.name not in existing and obj.type in RENDERABLE]
    if not actors or any(obj.get('actor_content_included') is not True for obj in actors):
        raise RuntimeError('Every new rendered object must be an explicitly labelled native actor')
    if production:
        from car_references.infra.character_activation import verify_frame_actor_record
        actor_record = result.get('character_production')
        verify_frame_actor_record(actor_record, activation, frame)
        if (result.get('pose_diagnostic_only') or scene.get('pose_diagnostic_only')
                or any(obj.get('pose_diagnostic_only') or _actor_gate_id(obj) != activation['environment_gate_id'] for obj in actors)):
            raise RuntimeError('Production native objects do not belong to their verified actor root')
        receipts = actor_record['actors']
        if any(row.get('environment_gate_id') != activation['environment_gate_id'] or row.get('pose_diagnostic_only') for row in receipts):
            raise RuntimeError('Production actor palette receipt belongs to a different scope or gate')
    else:
        if result.get('pose_diagnostic_only') is not True or any(obj.get('pose_diagnostic_only') is not True for obj in actors):
            raise RuntimeError('Method native actors lost their explicit diagnostic labels')
        receipts = result['character_method_canary']['actors']
    from .palette_inverse_solver_r03 import TOLERANCE_8BIT
    if TOLERANCE_8BIT != .75:
        raise RuntimeError('The source palette numeric tolerance changed')
    palette = []
    for actor in receipts:
        calibration = actor['display_palette_calibration']
        expected = {k: STANDARD[k] for k in ('view_transform', 'look', 'exposure', 'gamma', 'display_device')}
        if (calibration['view'] != expected or calibration['maximum_permitted_channel_error_8bit'] != .75
                or calibration['all_roles_within_numeric_tolerance'] is not True
                or any(row['max_channel_error_8bit'] > .75 for row in calibration['colors'].values())):
            raise RuntimeError('Standard native palette roundtrip did not meet the original .75/255 bound')
        palette.append({'actor_id': actor['actor_id'], 'signature': calibration['signature'],
                        'colors': calibration['colors'], 'maximum_permitted_channel_error_8bit': .75})
    declaration = {'schema': SCHEMA, 'frame': frame, 'shot_id': result['shot_id'],
        'scope': scope, 'consumed_environment_activation': activation,
        'module_sha256': sha(__file__), 'actor_objects': sorted(obj.name for obj in actors),
        'environment_view': original, 'actor_view': dict(STANDARD),
        'temporary_build_view_restored': True, 'original_palette_targets_unchanged': True,
        'native_palette_roundtrips': palette, 'pose_diagnostic_only': not production,
        'snapshot_finishing': FINISHING,
        'production_actors': production, 'environment_gate_pass': False, 'final_video_pass': False,
        'transmission_supported': False, 'full_sequence_pass': False}
    finishing = FINISHING
    if production and frame in SCALAR_ALPHA_FRAMES:
        from . import display_alpha_layers_r01 as alpha
        declaration.update(native_optical_method=alpha.method_for_frame(frame), transmission_supported=True,
                           native_alpha_layer_helper_sha256=sha(alpha.__file__),
                           snapshot_finishing=alpha.FINISHING)
        finishing = alpha.FINISHING
    scene[PROPERTY] = json.dumps(declaration, sort_keys=True)
    scene['native_snapshot_finishing'] = finishing
    result['character_display_split'] = declaration
    return declaration


def native_state(scene):
    """Record all state this operation touches plus camera, geometry and shutter."""
    import bpy
    bpy.context.view_layer.update()
    camera = scene.camera
    objects = []
    for obj in sorted(scene.objects, key=lambda item: item.name):
        geometry = None
        material_indices = None
        if obj.type == 'MESH':
            import array
            vertices = array.array('f', [0.0]) * (3 * len(obj.data.vertices))
            obj.data.vertices.foreach_get('co', vertices)
            loops = array.array('i', [0]) * len(obj.data.loops)
            obj.data.loops.foreach_get('vertex_index', loops)
            geometry = hashlib.sha256(vertices.tobytes() + loops.tobytes()).hexdigest()
            indices = array.array('i', [0]) * len(obj.data.polygons)
            obj.data.polygons.foreach_get('material_index', indices)
            material_indices = hashlib.sha256(indices.tobytes()).hexdigest()
        elif obj.type == 'CURVE':
            geometry = canonical([[{'co': list(p.co), 'left': list(p.handle_left), 'right': list(p.handle_right)}
                for p in spline.bezier_points] + [{'co': list(p.co)} for p in spline.points] for spline in obj.data.splines])
        objects.append({'name': obj.name, 'type': obj.type,
            'matrix_world': [float(v) for row in obj.matrix_world for v in row],
            'geometry_sha256': geometry, 'data': obj.data.name if obj.data else None,
            'polygon_material_indices_sha256': material_indices,
            'hide_render': bool(obj.hide_render), 'is_holdout': bool(obj.is_holdout),
            'ray_flags': {key: bool(getattr(obj, key)) for key in RAY_FLAGS},
            'materials': [{'link': slot.link, 'name': slot.material.name if slot.material else None} for slot in obj.material_slots]})
    return {'frame': scene.frame_current, 'subframe': scene.frame_subframe, 'objects': objects,
        'view': view_state(scene), 'world': scene.world.name if scene.world else None,
        'camera': {'name': camera.name, 'matrix_world': [float(v) for row in camera.matrix_world for v in row],
            'type': camera.data.type, 'lens': camera.data.lens, 'ortho_scale': camera.data.ortho_scale,
            'shift': [camera.data.shift_x, camera.data.shift_y],
            'clip': [camera.data.clip_start, camera.data.clip_end],
            'dof': {'enabled': camera.data.dof.use_dof, 'focus_distance': camera.data.dof.focus_distance,
                'focus_object': camera.data.dof.focus_object.name if camera.data.dof.focus_object else None,
                'fstop': camera.data.dof.aperture_fstop, 'blades': camera.data.dof.aperture_blades,
                'rotation': camera.data.dof.aperture_rotation, 'ratio': camera.data.dof.aperture_ratio}},
        'render': {'engine': scene.render.engine, 'device': scene.cycles.device, 'samples': scene.cycles.samples,
            'seed': scene.cycles.seed, 'resolution': [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage],
            'motion_blur': [scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.render.motion_blur_position],
            'filepath': scene.render.filepath, 'film_transparent': scene.render.film_transparent,
            'use_compositing': scene.render.use_compositing, 'use_sequencer': scene.render.use_sequencer,
            'format': scene.render.image_settings.file_format, 'mode': scene.render.image_settings.color_mode,
            'depth': scene.render.image_settings.color_depth, 'color_management': scene.render.image_settings.color_management}}


def opaque_material(material):
    """Conservative opacity proof; unproved glass/alpha/volume is separate."""
    if material is None:
        return True
    if not material.use_nodes:
        return material.diffuse_color[3] == 1.0
    outputs = [node for node in material.node_tree.nodes if node.bl_idname == 'ShaderNodeOutputMaterial' and node.is_active_output]
    if len(outputs) != 1 or outputs[0].inputs['Volume'].is_linked:
        return False
    def shader(socket, active=()):
        if not socket.is_linked:
            return False
        node = socket.links[0].from_node
        if node.as_pointer() in active:
            return False
        active = active + (node.as_pointer(),)
        if node.bl_idname == 'ShaderNodeBsdfPrincipled':
            alpha, transmission = node.inputs['Alpha'], node.inputs['Transmission Weight']
            return not alpha.is_linked and alpha.default_value == 1.0 and not transmission.is_linked and transmission.default_value == 0.0
        if node.bl_idname in {'ShaderNodeEmission', 'ShaderNodeBsdfDiffuse', 'ShaderNodeBsdfGlossy',
                'ShaderNodeBsdfAnisotropic', 'ShaderNodeBsdfToon', 'ShaderNodeBsdfVelvet', 'ShaderNodeHoldout'}:
            return True
        if node.bl_idname == 'ShaderNodeMixShader':
            factor = node.inputs[0]
            if not factor.is_linked and factor.default_value in (0.0, 1.0):
                return shader(node.inputs[1 if factor.default_value == 0.0 else 2], active)
            return shader(node.inputs[1], active) and shader(node.inputs[2], active)
        if node.bl_idname == 'ShaderNodeAddShader':
            return shader(node.inputs[0], active) and shader(node.inputs[1], active)
        return False
    return shader(outputs[0].inputs['Surface'])


def projected_bounds(scene, objects, material_indices=None):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    points = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        if material_indices is not None and obj.type == 'MESH':
            mesh = evaluated.to_mesh()
            try:
                selected = {index for polygon in mesh.polygons if polygon.material_index in material_indices for index in polygon.vertices}
                local = [mesh.vertices[index].co.copy() for index in selected]
            finally:
                evaluated.to_mesh_clear()
        else:
            local = [Vector(value) for value in evaluated.bound_box]
        points.extend(world_to_camera_view(scene, scene.camera, obj.matrix_world @ value) for value in local)
    if not points:
        return None
    return {'left': min(p.x for p in points), 'right': max(p.x for p in points),
            'bottom': min(p.y for p in points), 'top': max(p.y for p in points),
            'near': min(p.z for p in points), 'far': max(p.z for p in points)}


def unsupported_can_occlude(bounds, actor_bounds):
    if bounds is None:
        return False
    margin = .01
    return (bounds['far'] > 0 and bounds['near'] <= actor_bounds['far']
        and bounds['right'] + margin >= actor_bounds['left'] and bounds['left'] - margin <= actor_bounds['right']
        and bounds['top'] + margin >= actor_bounds['bottom'] and bounds['bottom'] - margin <= actor_bounds['top'])


def _projection_bounds(points):
    """Bounds of a positive-depth convex envelope, including its interior."""
    if not points or any(not math.isfinite(v) for point in points for v in point):
        raise RuntimeError('No transmission contract for empty/non-finite projected geometry')
    return {'left': min(p[0] for p in points), 'right': max(p[0] for p in points),
            'bottom': min(p[1] for p in points), 'top': max(p[1] for p in points),
            'near': min(p[2] for p in points), 'far': max(p[2] for p in points)}


def _projection_geometry_guard(obj):
    # A viewport tessellation is not evidence for a render-only modifier,
    # displacement, particle or instance. These cases remain unadmitted.
    if (any(mod.show_render or mod.show_viewport for mod in obj.modifiers)
            or obj.particle_systems or obj.instance_type != 'NONE'):
        raise RuntimeError('No transmission contract for modified/instanced geometry: ' + obj.name)
    for slot in obj.material_slots:
        material = slot.material
        if material and material.use_nodes and any(
                node.bl_idname == 'ShaderNodeOutputMaterial'
                and (node.inputs['Displacement'].is_linked or node.inputs['Volume'].is_linked)
                for node in material.node_tree.nodes):
            raise RuntimeError('No transmission contract for displaced/volume geometry: ' + obj.name)


def actor_projection_envelope(scene, actors):
    """Conservative native surface support; never a viewport sample grid.

    A Bezier lies inside its control hull at every tessellation resolution.
    Adding a cube of the round stroke radius to every control point bounds
    the entire swept stroke. This also avoids projecting empty corners of
    an oblique object's local bounding box. Only the simple, unmodified
    native curve/mesh geometry proved below is admitted.
    """
    import bpy
    from itertools import product
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    if (scene.camera.data.type not in {'PERSP', 'ORTHO'} or scene.camera.data.dof.use_dof
            or scene.render.use_motion_blur):
        raise RuntimeError('No transmission contract for non-pinhole or motion-blurred projection')
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for instance in depsgraph.object_instances:
        if not instance.is_instance:
            continue
        # Blender exposes a curve/font's own tessellated mesh as an instance.
        # It is the same native object only when all original identities and
        # the transform agree; actual duplicated/collection instances fail.
        parent = instance.parent
        if (parent is None or instance.instance_object is None
                or instance.object.original != parent.original
                or instance.instance_object.original != parent.original
                or instance.matrix_world != parent.matrix_world
                or parent.original.instance_type != 'NONE'):
            raise RuntimeError('No transmission contract for dependency-graph instances')
    points, rows = [], []
    for obj in actors:
        _projection_geometry_guard(obj)
        evaluated = obj.evaluated_get(depsgraph)
        local = []
        if obj.type == 'CURVE':
            curve = evaluated.data
            if (curve.bevel_mode != 'ROUND' or curve.bevel_object or curve.taper_object
                    or curve.offset != 0 or curve.extrude != 0 or curve.shape_keys
                    or curve.bevel_factor_start != 0 or curve.bevel_factor_end != 1
                    or not curve.splines or any(spline.type != 'BEZIER' for spline in curve.splines)):
                raise RuntimeError('No transmission contract for unproved curve profile: ' + obj.name)
            radii = [point.radius for spline in curve.splines for point in spline.bezier_points]
            if not radii or min(radii) < 0 or len(set(radii)) != 1:
                raise RuntimeError('No transmission contract for varying curve radius: ' + obj.name)
            radius = curve.bevel_depth * radii[0]
            for spline in curve.splines:
                for point in spline.bezier_points:
                    for control in (point.co, point.handle_left, point.handle_right):
                        local.extend(control + Vector(delta) for delta in product((-radius, radius), repeat=3))
            method = 'BEZIER_CONTROL_HULL_PLUS_ROUND_BEVEL_CUBE'
        elif obj.type == 'MESH':
            mesh = evaluated.to_mesh()
            try:
                local = [vertex.co.copy() for vertex in mesh.vertices]
            finally:
                evaluated.to_mesh_clear()
            method = 'UNMODIFIED_EVALUATED_MESH_VERTEX_HULL'
        else:
            raise RuntimeError('No transmission contract for actor geometry type: ' + obj.type)
        world = [evaluated.matrix_world @ point for point in local]
        projected = [tuple(world_to_camera_view(scene, scene.camera, point)) for point in world]
        bounds = _projection_bounds(projected)
        if bounds['near'] <= scene.camera.data.clip_start + 1e-5:
            raise RuntimeError('No transmission contract for actor crossing the camera near plane: ' + obj.name)
        points.extend(projected)
        row = {'object': obj.name, 'method': method, 'control_envelope_points': len(projected),
               'projected_envelope_sha256': canonical(projected), 'bounds': bounds}
        # Every control/bevel point is inside this slab, hence so is the
        # entire native curve at every render tessellation. For a pinhole
        # camera on its near side, a triangle wholly beyond its far side
        # cannot appear in front of any part of this actor. The axis is the
        # curve's transformed local Z; no fitted/sampled surface is used.
        if obj.type == 'CURVE' and scene.camera.data.type == 'PERSP':
            normal = evaluated.matrix_world.inverted().transposed().to_3x3() @ Vector((0, 0, 1))
            normal.normalize()
            camera = scene.camera.matrix_world.translation
            if normal.dot(camera - world[0]) < 0:
                normal.negate()
            offsets = [normal.dot(point) for point in world]
            camera_offset = normal.dot(camera)
            if camera_offset > max(offsets) + 1e-5:
                row['camera_facing_support_plane'] = {
                    'normal_world': list(normal), 'far_offset_m': min(offsets),
                    'near_offset_m': max(offsets), 'camera_offset_m': camera_offset,
                    'world_control_envelope_sha256': canonical([list(point) for point in world]),
                    'method': 'ALL_BEZIER_CONTROL_AND_BEVEL_CUBE_POINTS_BETWEEN_SUPPORT_PLANES'}
        rows.append(row)
    return _projection_bounds(points), rows


def triangle_separation(bounds, actor_bounds):
    """A sufficient continuous separation proof, with the original .01 UV margin."""
    if bounds['near'] > actor_bounds['far'] + 1e-5:
        return 'STRICTLY_BEHIND_ACTOR_ENVELOPE'
    margin = .01
    if (bounds['right'] + margin < actor_bounds['left'] or bounds['left'] - margin > actor_bounds['right']
            or bounds['top'] + margin < actor_bounds['bottom'] or bounds['bottom'] - margin > actor_bounds['top']):
        return 'OUTSIDE_ACTOR_SCREEN_ENVELOPE'
    return None


def per_actor_separation(bounds, world_vertices, actor_rows):
    """Prove one triangle outside/behind every complete actor envelope.

    A camera ray starts on the near side of each admitted support slab.
    If all triangle vertices lie beyond its far side, linearity places the
    entire triangle there. The ray therefore meets any actor surface first.
    This retains the same metric margin and does not admit transmission.
    """
    if not actor_rows:
        return None
    reasons = []
    for actor in actor_rows:
        reason = triangle_separation(bounds, actor['bounds'])
        if reason is None:
            plane = actor.get('camera_facing_support_plane')
            if plane:
                far = plane['far_offset_m']
                offsets = [sum(a*b for a, b in zip(plane['normal_world'], point)) for point in world_vertices]
                if (plane['camera_offset_m'] > plane['near_offset_m'] + 1e-5
                        and all(math.isfinite(value) for value in offsets)
                        and max(offsets) < far - 1e-5):
                    reason = 'STRICTLY_BEHIND_CAMERA_FACING_ACTOR_SUPPORT_PLANE'
        if reason is None:
            return None
        reasons.append({'actor': actor['object'], 'separation': reason})
    return reasons


def unsupported_triangle_proof(scene, obj, material_indices, actor_bounds, actor_rows=None):
    """Every unsupported material triangle must be behind or outside the actor.

    Positive camera depth makes perspective projection of a triangle a
    convex triangle; its screen and depth extrema occur at vertices. No
    finite ray sampling, object-name exception, or transparency assumption
    is used. An unresolved envelope intersection remains a rejection.
    """
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    if 475 <= scene.frame_current <= 489:
        import sys
        from .display_alpha_layers_r01 import unsupported_triangle_proof as native_projection
        return native_projection(scene, obj, material_indices, actor_bounds,
                                 sys.modules[__name__], actor_rows)
    _projection_geometry_guard(obj)
    if obj.type != 'MESH':
        raise RuntimeError('No transmission contract for unsupported non-mesh material: ' + obj.name)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        world = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        points = [tuple(world_to_camera_view(scene, scene.camera, point)) for point in world]
        counts = {'STRICTLY_BEHIND_ACTOR_ENVELOPE': 0, 'OUTSIDE_ACTOR_SCREEN_ENVELOPE': 0,
                  'SEPARATED_FROM_EVERY_ACTOR_CONTROL_ENVELOPE': 0}
        refined_pairs = {}
        selected, witnesses = [], []
        for triangle in mesh.loop_triangles:
            if triangle.material_index not in material_indices:
                continue
            vertices = [points[index] for index in triangle.vertices]
            bounds = _projection_bounds(vertices)
            selected.append([triangle.index, triangle.material_index, vertices])
            separation = None if bounds['near'] <= scene.camera.data.clip_start + 1e-5 else triangle_separation(bounds, actor_bounds)
            if separation is None and bounds['near'] > scene.camera.data.clip_start + 1e-5:
                reasons = per_actor_separation(bounds, [world[index] for index in triangle.vertices], actor_rows)
                if reasons is not None:
                    separation = 'SEPARATED_FROM_EVERY_ACTOR_CONTROL_ENVELOPE'
                    for reason in reasons:
                        key = reason['separation']
                        refined_pairs[key] = refined_pairs.get(key, 0) + 1
            if separation is None:
                witnesses.append({'triangle_index': triangle.index, 'material_index': triangle.material_index,
                                  'projected_vertices': vertices, 'bounds': bounds})
            else:
                counts[separation] += 1
        return {'method': 'ALL_UNSUPPORTED_RENDER_TRIANGLES_VS_CONSERVATIVE_ACTOR_ENVELOPE',
                'selected_triangles': len(selected), 'selected_projected_geometry_sha256': canonical(selected),
                'screen_margin': .01, 'depth_margin': 1e-5, 'separation_counts': counts,
                'refined_actor_count': len(actor_rows or []), 'refined_pair_separation_counts': refined_pairs,
                'unresolved_triangles': len(witnesses), 'first_unresolved_triangles': witnesses[:8],
                'proven_no_foreground_overlap': not witnesses}
    finally:
        evaluated.to_mesh_clear()


def transmission_preflight(scene, actors, environment_objects, evidence_path=None):
    """Read-only bounded admission; persist failed proofs as well as successful ones."""
    report = {'schema': 'CAR_NATIVE_DISPLAY_SPLIT_OCCLUSION_PROOF_R01', 'module_sha256': sha(__file__),
              'frame': scene.frame_current, 'transmission_supported': False, 'status': 'IN_PROGRESS',
              'unsupported_materials': []}
    classifications = {}
    try:
        bounds, actor_rows = actor_projection_envelope(scene, actors)
        report.update(actor_bounds=bounds, actor_envelopes=actor_rows,
                      static_projection={'camera_type': scene.camera.data.type, 'dof': False, 'motion_blur': False})
        for obj in environment_objects:
            flags = [opaque_material(slot.material) for slot in obj.material_slots]
            bad = {index for index, opaque in enumerate(flags) if not opaque}
            if obj.type in {'VOLUME', 'CURVES', 'POINTCLOUD'}:
                bad = set(range(max(1, len(flags))))
            classifications[obj.name] = flags
            if bad:
                row = {'object': obj.name, 'material_indices': sorted(bad),
                       'materials': [slot.material.name if slot.material else None for slot in obj.material_slots],
                       'coarse_projected_bounds': projected_bounds(scene, [obj], bad)}
                report['unsupported_materials'].append(row)
                proof = unsupported_triangle_proof(scene, obj, bad, bounds, actor_rows)
                row.update(proof=proof, could_occlude_actor=not proof['proven_no_foreground_overlap'])
                if row['could_occlude_actor']:
                    raise RuntimeError('No transmission contract for potential foreground material: ' + obj.name)
        report['status'] = 'ALL_UNSUPPORTED_SURFACES_PROVED_OUTSIDE_OR_BEHIND_ACTOR'
        return classifications, report
    except Exception as error:
        report.update(status='REJECTED_BEFORE_NATIVE_BEAUTY', error=str(error))
        raise
    finally:
        if evidence_path is not None:
            Path(evidence_path).write_text(json.dumps(report, indent=2) + '\n')


def read_native_png(path):
    """Read native PNG's unassociated encoded channels, never premultiply twice."""
    import bpy
    import numpy as np
    data = Path(path).read_bytes()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('Expected actual native PNG')
    width, height, bits, kind, _, _, interlace = struct.unpack('>IIBBBBB', data[16:29])
    if bits not in (8, 16) or kind not in (2, 6) or interlace:
        raise ValueError('Unsupported native PNG channel representation')
    image = bpy.data.images.load(str(Path(path).resolve()), check_existing=False)
    try:
        image.colorspace_settings.name = 'Non-Color'
        image.alpha_mode = 'CHANNEL_PACKED'
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        return pixels.reshape((height, width, 4))[::-1].copy()
    finally:
        bpy.data.images.remove(image)


def display_linear_over(environment, actor):
    import numpy as np
    if environment.shape != actor.shape or environment.shape[-1] != 4:
        raise ValueError('Native pass dimensions differ')
    if not np.isfinite(environment).all() or not np.isfinite(actor).all():
        raise ValueError('Non-finite native composite input')
    if (environment[..., 3] < .99999).any():
        raise ValueError('This bounded split requires an opaque environment pass')
    alpha = actor[..., 3:4]
    if (alpha < 0).any() or (alpha > 1).any():
        raise ValueError('Invalid native actor alpha')
    def linear(values):
        return np.where(values <= .04045, values / 12.92, ((values + .055) / 1.055) ** 2.4)
    blended = linear(actor[..., :3]) * alpha + linear(environment[..., :3]) * (1.0 - alpha)
    rgb = np.where(blended <= .0031308, blended * 12.92, 1.055 * np.power(blended, 1.0 / 2.4) - .055)
    # Preserve exact zero-coverage environment channels before final quantization.
    rgb = np.where(alpha == 0, environment[..., :3], rgb)
    return np.concatenate((np.clip(rgb, 0, 1), np.ones_like(alpha)), axis=2)


def write_display_png(path, values, depth='8', mode='RGB'):
    import numpy as np
    if depth not in ('8', '16') or mode not in ('RGB', 'RGBA'):
        raise ValueError('Unsupported output PNG profile')
    bits, channels = int(depth), 3 if mode == 'RGB' else 4
    maximum = 255 if bits == 8 else 65535
    data = np.rint(np.clip(values[..., :channels], 0, 1) * maximum).astype(np.uint8 if bits == 8 else '>u2')
    height, width = data.shape[:2]
    raw = b''.join(b'\0' + row.tobytes() for row in data)
    def chunk(name, payload):
        return struct.pack('>I', len(payload)) + name + payload + struct.pack('>I', zlib.crc32(name + payload) & 0xffffffff)
    encoded = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, bits, 2 if channels == 3 else 6, 0, 0, 0))
    encoded += chunk(b'sRGB', b'\0') + chunk(b'gAMA', struct.pack('>I', 45455)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    Path(path).write_bytes(encoded)


def render_native_split(scene, frame, png, output, snapshot, activation=None):
    """Produce two native passes, restore exact state, then compose their pixels."""
    import bpy
    import numpy as np
    declaration = json.loads(scene.get(PROPERTY, '{}'))
    if (declaration.get('schema') != SCHEMA or declaration.get('frame') != frame
            or declaration.get('module_sha256') != sha(__file__) or scene.frame_current != frame):
        raise ValueError('Native display split lacks its exact frame/source declaration')
    production = declaration.get('scope') == PRODUCTION_SCOPE
    if production:
        from car_references.infra.character_activation import ACTOR_STAGES, verify_frame_actor_record
        activation = production_activation(activation)
        if (os.environ.get('GITHUB_ACTIONS') != 'true' or frame not in PRODUCTION_FRAMES
                or declaration.get('shot_id') != PRODUCTION_SHOTS[frame]
                or declaration.get('consumed_environment_activation') != activation
                or declaration.get('production_actors') is not True
                or declaration.get('pose_diagnostic_only') is not False or scene.get('pose_diagnostic_only')
                or scene.get('car_reference_stage') not in ACTOR_STAGES):
            raise ValueError('Production split differs from the verified frame/stage/activation scope')
        verify_frame_actor_record(json.loads(scene.get('character_production_json', '{}')), activation, frame)
    elif (declaration.get('scope') != METHOD_SCOPE or frame not in FRAMES
            or declaration.get('shot_id') != SHOTS[frame] or activation is not None
            or declaration.get('consumed_environment_activation') is not None
            or declaration.get('production_actors') is not False or declaration.get('pose_diagnostic_only') is not True
            or scene.get('pose_diagnostic_only') is not True or scene.get('car_reference_stage') != 'env_canary'):
        raise ValueError('Method split differs from its explicit diagnostic frame/stage scope')
    if (not snapshot or snapshot.get('status') not in {'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF',
            'PACKED_AND_BUNDLED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF'}):
        raise ValueError('Both passes require the actual original saved/reopened scene')
    saved = Path(output) / 'scenes' / snapshot['file']
    if not saved.is_file() or sha(saved) != snapshot['sha256'] or Path(bpy.data.filepath).resolve() != saved.resolve():
        raise ValueError('Original saved scene identity differs before two-pass rendering')
    actors = [scene.objects.get(name) for name in declaration['actor_objects']]
    if not actors or any(obj is None or obj.get('actor_content_included') is not True for obj in actors):
        raise ValueError('Reopened native actors differ from the declared set')
    if production:
        if any(obj.get('pose_diagnostic_only') or _actor_gate_id(obj) != activation['environment_gate_id'] for obj in actors):
            raise ValueError('Reopened production actor root differs from its original verified gate')
    elif any(obj.get('pose_diagnostic_only') is not True for obj in actors):
        raise ValueError('Reopened method actors lost their diagnostic labels')
    before = native_state(scene)
    if before['view'] != declaration['environment_view'] or scene.render.engine != 'CYCLES':
        raise ValueError('Native environment display/cycles state changed')
    directory = Path(output) / 'receipts' / 'display_split' / ('F%06d' % frame)
    directory.mkdir(parents=True, exist_ok=True)
    if production and frame in SCALAR_ALPHA_FRAMES:
        import sys
        from . import display_alpha_layers_r01 as alpha
        return alpha.render_production(scene, frame, png, output, snapshot, activation,
                                       declaration, sys.modules[__name__])
    original_data_materials = {}
    original_slots = {}
    temporary_materials = []
    environment = directory / 'environment_agx.png'
    actor = directory / 'actor_standard_rgba.png'
    render_seconds = []
    environment_objects = [obj for obj in scene.objects if obj not in actors and obj.type in RENDERABLE and not obj.hide_render]
    (directory / 'state.before.json').write_text(json.dumps(before, indent=2) + '\n')
    preflight_path = directory / 'preflight.json'
    classifications, preflight = transmission_preflight(scene, actors, environment_objects, preflight_path)
    if native_state(scene) != before:
        raise RuntimeError('Read-only transmission preflight changed native scene state')
    unsupported = preflight['unsupported_materials']
    holdout_slots = 0
    after = None
    try:
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.image_settings.color_depth = '16'
        scene.render.image_settings.color_management = 'FOLLOW_SCENE'
        for obj in actors:
            obj.visible_camera = False
        scene.render.filepath = str(environment)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        render_seconds.append(time.monotonic() - started)
        for obj in actors:
            original = next(row for row in before['objects'] if row['name'] == obj.name)
            if any(bool(getattr(obj, key)) != original['ray_flags'][key] for key in RAY_FLAGS if key != 'visible_camera'):
                raise RuntimeError('Environment pass altered an actor shadow/reflection flag')
            obj.visible_camera = original['ray_flags']['visible_camera']

        set_view(scene, STANDARD)
        scene.render.film_transparent = True
        scene.render.use_compositing = False
        scene.render.use_sequencer = False
        holdout = bpy.data.materials.new('CAR temporary native opaque holdout')
        transparent = bpy.data.materials.new('CAR temporary out-of-scope background transparency')
        temporary_materials.extend([holdout, transparent])
        for material, shader in ((holdout, 'ShaderNodeHoldout'), (transparent, 'ShaderNodeBsdfTransparent')):
            material.use_nodes = True
            material.node_tree.nodes.clear()
            node = material.node_tree.nodes.new(shader)
            surface = material.node_tree.nodes.new('ShaderNodeOutputMaterial')
            material.node_tree.links.new(node.outputs[0], surface.inputs['Surface'])
        for obj in environment_objects:
            if not hasattr(obj.data, 'materials'):
                obj.visible_camera = False
                continue
            if obj.data.as_pointer() not in original_data_materials:
                original_data_materials[obj.data.as_pointer()] = (obj.data, list(obj.data.materials))
            original_slots[obj.name] = [(slot.link, slot.material) for slot in obj.material_slots]
        for obj in environment_objects:
            if not hasattr(obj.data, 'materials'):
                continue
            flags = classifications[obj.name]
            if not flags:
                obj.data.materials.append(holdout)
                holdout_slots += 1
            else:
                for index, opaque in enumerate(flags):
                    obj.material_slots[index].link = 'OBJECT'
                    obj.material_slots[index].material = holdout if opaque else transparent
                    holdout_slots += int(opaque)
        scene.render.filepath = str(actor)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        render_seconds.append(time.monotonic() - started)
    finally:
        for data, materials in original_data_materials.values():
            # Existing data slots were never changed: only per-object links
            # and overrides were used. Clearing an existing material list can
            # reset face indices and corrupt every object sharing that mesh.
            # Only the originally empty list received a temporary data slot.
            if not materials:
                data.materials.clear()
            elif list(data.materials) != materials:
                raise RuntimeError('Unexpected mutation of shared native data-material slots')
        for name, slots in original_slots.items():
            for slot, (link, material) in zip(scene.objects[name].material_slots, slots):
                slot.link = link
                slot.material = material
        for row in before['objects']:
            obj = scene.objects[row['name']]
            obj.is_holdout = row['is_holdout']
            for key, value in row['ray_flags'].items():
                setattr(obj, key, value)
        for material in temporary_materials:
            bpy.data.materials.remove(material)
        set_view(scene, before['view'])
        render = before['render']
        for name in ('filepath', 'film_transparent', 'use_compositing', 'use_sequencer'):
            setattr(scene.render, name, render[name])
        scene.render.image_settings.file_format = render['format']
        scene.render.image_settings.color_mode = render['mode']
        scene.render.image_settings.color_depth = render['depth']
        scene.render.image_settings.color_management = render['color_management']
        after = native_state(scene)
        (directory / 'state.after.json').write_text(json.dumps(after, indent=2) + '\n')
        if before != after:
            raise RuntimeError('Native two-pass operation did not restore exact scene state')
        if sha(saved) != snapshot['sha256']:
            raise RuntimeError('Original saved/reopened scene was overwritten')
    started = time.monotonic()
    env_pixels, actor_pixels = read_native_png(environment), read_native_png(actor)
    values = display_linear_over(env_pixels, actor_pixels)
    write_display_png(png, values, before['render']['depth'], before['render']['mode'])
    # Preserve the actual native composite before the driver applies fade,
    # title and dialogue. Its file must remain independently inspectable.
    composite = directory / 'composite_before_finishing.png'
    composite.write_bytes(Path(png).read_bytes())
    alpha = actor_pixels[..., 3]
    if not (alpha > .5).any() or not (alpha == 0).any():
        raise RuntimeError('Native actor pass lacks visible content or transparent holdout coverage')
    result = {'schema': SCHEMA, 'frame': frame, 'scope': declaration['scope'],
        'production_actors': production, 'pose_diagnostic_only': not production,
        'consumed_environment_activation': activation,
        'original_saved_scene': snapshot['file'], 'original_saved_scene_sha256': snapshot['sha256'],
        'original_saved_scene_preserved': True, 'state_before_sha256': canonical(before),
        'state_after_sha256': canonical(after), 'runtime_state_restored_exactly': True,
        'state_before_file': str((directory / 'state.before.json').relative_to(output)),
        'state_after_file': str((directory / 'state.after.json').relative_to(output)),
        'native_scene_renders': 2, 'render_seconds': round(sum(render_seconds), 6),
        'passes': [{'kind': kind, 'file': str(path.relative_to(output)), 'sha256': sha(path),
                    'bytes': path.stat().st_size, 'render_seconds': round(seconds, 6)}
                   for kind, path, seconds in zip(('ENVIRONMENT_AGX_ACTOR_CAMERA_INVISIBLE', 'ACTOR_STANDARD_NATIVE_OPAQUE_HOLDOUTS'),
                                                  (environment, actor), render_seconds)],
        'actor_non_camera_ray_flags_preserved': True, 'camera_geometry_dof_motion_unchanged': True,
        'native_opaque_holdout_material_slots': holdout_slots,
        'unsupported_background_materials': unsupported, 'transmission_supported': False,
        'occlusion_preflight_file': str(preflight_path.relative_to(output)),
        'occlusion_preflight_sha256': sha(preflight_path),
        'foreground_unsupported_materials_rejected': True,
        'alpha_representation': 'PNG_UNASSOCIATED_STRAIGHT_CHANNELS',
        'composition_space': 'DISPLAY_LINEAR_SRGB_STANDARD_OVER',
        'actor_alpha_visible_pixels': int(np.count_nonzero(alpha > 0)),
        'actor_alpha_partial_pixels': int(np.count_nonzero((alpha > 0) & (alpha < 1))),
        'composite_seconds': round(time.monotonic() - started, 6),
        'composite_file': str(Path(png).relative_to(output)), 'composite_sha256': sha(png),
        'retained_composite_file': str(composite.relative_to(output)),
        'retained_composite_sha256': sha(composite), 'retained_composite_bytes': composite.stat().st_size,
        'reference_pixels_or_ai_generated_images_used': False,
        'execution_environment': 'GITHUB_ACTIONS_BLENDER' if os.environ.get('GITHUB_ACTIONS') == 'true' else 'CLOUD_BLENDER_NATIVE_TEST',
        'visual_pass': False, 'motion_pass': False, 'contact_pass': False,
        'environment_gate_pass': False, 'final_video_pass': False}
    (directory / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
