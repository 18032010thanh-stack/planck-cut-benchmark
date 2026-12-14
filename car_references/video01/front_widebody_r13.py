"""Inactive front-overfender/splitter candidate; original front track retained.

Derivative of BMW M3 E46 by Márcio Meireles / MMC Works, CC BY4.0.
https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497
The licensed body triangles provide every mounting point. New finite shells
and the wider authored splitter are camera/frame independent. No original
body/wheel mesh, UV, material, pivot, steering or suspension is changed.
Width and small fasteners are declared inference, not recovered dimensions.
There is deliberately no environment caller until native preflight review.
"""
from pathlib import Path
import hashlib
import inspect
import json
import math

VERSION = 'V01_R13_FRONT_FLARE_FIXED_TRACK_CANDIDATE_01'
DATA_PATH = Path(__file__).with_name('data')/'front_widebody_r13.json'
DATA_SHA256 = 'ea2ce7a48516c4f85e368cc8d2386d7f0c129bf3d589d90f2920b8b645ff0ca8'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
AUTHOR = 'Márcio Meireles / MMC Works'
LICENSE = 'CC-BY-4.0'
SOURCE_URL = 'https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497'


def load_profile():
    from . import widebody_rear_derivative_r13 as shared
    from . import front_intake_geometry as intake
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('Front-widebody profile changed without a new reviewed candidate')
    data = json.loads(raw)
    if data['source_asset_sha256'] != SOURCE_SHA256 or shared.SOURCE_SHA256 != SOURCE_SHA256:
        raise RuntimeError('Front-widebody source provenance mismatch')
    for name, expected in data['shared_rear_utility_function_sha256'].items():
        if hashlib.sha256(inspect.getsource(getattr(shared, name)).encode()).hexdigest() != expected:
            raise RuntimeError('Reviewed source-geometry utility changed: '+name)
    if (hashlib.sha256(Path(intake.__file__).read_bytes()).hexdigest() != data['intake_module_sha256']
            or hashlib.sha256(intake.DATA_PATH.read_bytes()).hexdigest() != data['intake_design_sha256']):
        raise RuntimeError('Existing splitter geometry changed; re-audit the extension')
    if any(tuple(shared.SOURCE_PIVOTS[k]) != tuple(v) for k, v in data['front_pivots_car_m'].items()):
        raise RuntimeError('Original front wheel pivots changed')
    return data


def _smooth(value):
    value = min(1., max(0., float(value)))
    return value*value*(3.-2.*value)


def _triangulate(faces):
    return [(p[0], p[i], p[i+1]) for p in faces for i in range(1, len(p)-1)]


def _bolt(centre, normal, profile):
    import numpy as np
    normal = np.asarray(normal, float); normal /= np.linalg.norm(normal)
    axis = np.array([0., 0., 1.]) if abs(normal[2]) < .85 else np.array([0., 1., 0.])
    u = np.cross(normal, axis); u /= np.linalg.norm(u); v = np.cross(normal, u)
    vertices = [centre+height*normal+profile['bolt_head_radius_m']*(
        math.cos(k*math.tau/6)*u+math.sin(k*math.tau/6)*v)
        for height in (0., profile['bolt_head_height_m']) for k in range(6)]
    faces = [tuple(reversed(range(6))), tuple(range(6, 12))]
    faces += [(i, (i+1)%6, (i+1)%6+6, i+6) for i in range(6)]
    return np.asarray(vertices), np.asarray(_triangulate(faces), int)


def derive_geometry(asset_path=None):
    """Pure source geometry only. No Blender, image, frame or camera input."""
    import numpy as np
    from . import widebody_rear_derivative_r13 as shared
    from . import front_intake_geometry as intake
    profile = load_profile(); spec = profile['flare']
    body, triangles, _, _, _ = shared._source(asset_path)
    design = intake.load_design(); original_parts, old_proof = intake.geometry_components(design)
    parts, flare_proofs = {}, {}
    angles = np.linspace(*spec['angular_range_degrees'], spec['angular_samples'])
    nr = spec['radial_samples']; removed = set(design['removed_source_face_ids'])
    for name, side in [('front_left', 1), ('front_right', -1)]:
        pivot = profile['front_pivots_car_m'][name]
        positions, mounts = [], []
        for degree in angles:
            angle = math.radians(float(degree))
            mount, binding = shared._mount_intersection(body, triangles, side,
                pivot[1]+spec['mount_radius_m']*math.cos(angle),
                pivot[2]+spec['mount_radius_m']*math.sin(angle))
            if binding['source_triangle'] in removed:
                raise RuntimeError('Front flare attachment belongs to a deleted intake face')
            binding['source_point_m'] = mount.tolist(); mounts.append(binding)
            taper = _smooth(min(degree-angles[0], angles[-1]-degree)/spec['end_taper_degrees'])
            for ri in range(nr):
                t = ri/(nr-1); radius = (1-t)*spec['mount_radius_m']+t*spec['opening_radius_m']
                x0 = mount[0]+side*spec['mount_outset_m']
                x = x0+(side*spec['lip_absolute_x_m']-x0)*_smooth(t)*taper
                positions.append((x, pivot[1]+radius*math.cos(angle), pivot[2]+radius*math.sin(angle)))
        outer = np.asarray(positions); quads = []
        for ai in range(len(angles)-1):
            for ri in range(nr-1):
                a = ai*nr+ri; face = (a, a+nr, a+nr+1, a+1)
                quads.append(face if side > 0 else tuple(reversed(face)))
        normals = shared._vertex_normals(outer, quads)
        if np.min(side*normals[:, 0]) < .05:
            raise RuntimeError('Front flare sheet turns through the source body')
        count = len(outer); vertices = np.concatenate((outer, outer-spec['sheet_thickness_m']*normals))
        faces = list(quads)+[tuple(i+count for i in reversed(face)) for face in quads]
        edges = {}
        for face in quads:
            for a, b in zip(face, face[1:]+face[:1]):
                edges.setdefault(tuple(sorted((a, b))), []).append((a, b))
        for edge in edges.values():
            if len(edge) == 1:
                a, b = edge[0]; faces.append((b, a, a+count, b+count))
            elif len(edge) != 2:
                raise RuntimeError('Nonmanifold source-mounted front sheet')
        parts[name+'_flare'] = (vertices, np.asarray(_triangulate(faces), int), 'paint')
        bolt_indices = [int(np.argmin(abs(angles-degree))) for degree in np.linspace(
            *spec['bolt_angle_range_degrees'], spec['bolts_per_side'])]
        for i, ai in enumerate(bolt_indices):
            a, b = ai*nr, ai*nr+1
            normal = normals[a]+normals[b]; normal /= np.linalg.norm(normal)
            # Head base penetrates the shell by0.1mm, so there is no floating cap.
            centre = (outer[a]+outer[b])*.5-normal*.0001
            points, bolt_faces = _bolt(centre, normal, spec)
            parts[name+f'_fastener_{i:02d}'] = (points, bolt_faces, 'steel')
        flare_proofs[name] = {'mounts': mounts, 'opening_absolute_x_m': spec['lip_absolute_x_m'],
            'front_pivot_unchanged_m': pivot, 'mount_radius_m': spec['mount_radius_m'],
            'opening_radius_m': spec['opening_radius_m'], 'sheet_thickness_m': spec['sheet_thickness_m'],
            'bolt_count_inferred': spec['bolts_per_side'], 'outer_vertex_count': count,
            'outer_minimum_outward_normal_dot_x': float(np.min(side*normals[:, 0]))}
    old_vertices, old_faces, material = original_parts['grounded_front_splitter']
    splitter = old_vertices.copy(); n = len(splitter)//6
    if (len(splitter), len(old_faces)) != (606, 1208):
        raise RuntimeError('Current closed splitter topology changed')
    source_profile = np.array([row['position'] for row in design['splitter_source_profile']])
    xs = np.linspace(source_profile[0, 0], source_profile[-1, 0], n)
    start = profile['splitter']['unchanged_core_source_absolute_x_m']
    delta = np.sign(xs)*profile['splitter']['outer_lateral_extension_m']*np.array([
        _smooth((abs(x)-start)/(max(abs(xs))-start)) for x in xs])
    for row in (1, 2, 3, 4):
        splitter[row*n:(row+1)*n, 0] += delta
    if not np.array_equal(splitter[np.r_[0:n, 5*n:6*n]], old_vertices[np.r_[0:n, 5*n:6*n]]):
        raise RuntimeError('Splitter extension moved an attached inner edge')
    parts['extended_front_splitter'] = (splitter, old_faces.copy(), material)
    proof = {'schema': VERSION, 'profile_sha256': DATA_SHA256,
        'source_sha256': SOURCE_SHA256, 'front_flare': flare_proofs,
        'front_track_hub_pivots_camber_steering_wheelbase_unchanged': True,
        'splitter': {'old_bounds_m': [old_vertices.min(0).tolist(), old_vertices.max(0).tolist()],
            'new_bounds_m': [splitter.min(0).tolist(), splitter.max(0).tolist()],
            'inner_edges_unchanged': True, 'all_z_unchanged': bool(np.array_equal(splitter[:, 2], old_vertices[:, 2])),
            'central_and_stay_contact_region_unchanged': bool(np.array_equal(
                splitter[np.tile(abs(xs) <= start, 6)], old_vertices[np.tile(abs(xs) <= start, 6)])),
            'existing_stays_and_mounts': old_proof['stays_and_mounts']},
        'reference_pixels_used': False, 'frame_or_camera_dependent': False,
        'visual_pass': False, 'motion_pass': False}
    return parts, proof


def apply_front_widebody_candidate(vehicle):
    """Native opt-in, after current intake; does not relocate any wheel.

    Other states are exact no-ops. Existing rear derivatives may coexist;
    all incoming wheel transforms, including rear, are preserved byte-for-byte.
    """
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        return {'schema': VERSION, 'applied': False, 'status': 'SKIPPED_NON_CLEAN', 'vehicle_mutated': False}
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Front-widebody candidate requires the locked E46')
    profile = load_profile(); module_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    diagnostics = vehicle.setdefault('diagnostics', {})
    old = diagnostics.get('front_widebody_r13')
    if old:
        if old['module_sha256'] != module_sha or old['profile_sha256'] != DATA_SHA256:
            raise RuntimeError('Rebuild before changing the front-widebody candidate')
        return old
    import bpy
    import numpy as np
    from mathutils import Vector
    from . import widebody_rear_derivative_r13 as shared
    from . import front_intake_geometry as intake
    from .body_normal_refinement import _select_source_body
    from .vehicle import _source_material_name, _connected_crease_corner_normals, refresh_vehicle_diagnostics
    prior_intake = diagnostics.get('front_intake_geometry', {})
    if (prior_intake.get('module_sha256') != profile['intake_module_sha256']
            or prior_intake.get('design_data_sha256') != profile['intake_design_sha256']):
        raise RuntimeError('Front-widebody candidate must follow the reviewed current intake')
    if any(abs(float(x)-1.) > 1e-8 for x in root.scale):
        raise RuntimeError('Front-widebody requires unchanged metric root scale')
    bpy.context.view_layer.update(); inverse = root.matrix_world.inverted()
    for name, pivot in profile['front_pivots_car_m'].items():
        assembly = vehicle['wheels'][name]
        if (inverse@assembly['steer'].matrix_world.translation-Vector(pivot)).length > 1e-5:
            raise RuntimeError('Unmeasured front track/pivot was moved: '+name)
        if not .319 <= float(assembly['radius']) <= .323:
            raise RuntimeError('Front tire radius is not the original source radius')
    body, selection = _select_source_body(vehicle['objects'])
    parts, geometry_proof = derive_geometry()
    source_body, _, _, _, _ = shared._source()
    splitters = [o for o in vehicle['objects'] if o.name.split('.')[0] == 'V01_R12_GROUNDED_FRONT_SPLITTER']
    if len(splitters) != 1 or splitters[0].hide_render or splitters[0].modifiers:
        raise RuntimeError('Cannot isolate the active current closed splitter')
    splitter = splitters[0]
    original_parts, _ = intake.geometry_components(intake.load_design())
    old_vertices, old_faces, _ = original_parts['grounded_front_splitter']
    native_splitter = np.array([tuple(inverse@splitter.matrix_world@v.co) for v in splitter.data.vertices])
    if (native_splitter.shape != old_vertices.shape
            or float(np.max(np.linalg.norm(native_splitter-old_vertices, axis=1))) > .000025
            or [tuple(p.vertices) for p in splitter.data.polygons] != [tuple(f) for f in old_faces]):
        raise RuntimeError('Actual current splitter differs from the pinned derived source')
    mounts = [m for flare in geometry_proof['front_flare'].values() for m in flare['mounts']]
    source_ids = sorted({i for m in mounts for i in m['source_vertex_indices']})
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); mesh = evaluated.to_mesh()
    try:
        points = np.array([tuple(inverse@body.matrix_world@v.co) for v in mesh.vertices])
        possible, max_error = {}, 0.
        for i in source_ids:
            distance = np.linalg.norm(points-source_body[i], axis=1)
            max_error = max(max_error, float(np.min(distance)))
            possible[i] = set(np.flatnonzero(distance <= .000025).tolist())
        if max_error > .000025:
            raise RuntimeError('Native front source mount changed by more than25micrometres')
        faces = [frozenset(p.vertices) for p in mesh.polygons]
        for mount in mounts:
            if not any(len(face) == 3 and all(face & possible[i] for i in mount['source_vertex_indices'])
                       for face in faces):
                raise RuntimeError('A front flare mount is absent from the actual evaluated paint body')
    finally:
        evaluated.to_mesh_clear()
    objects = [o for o in vehicle['objects'] if o.type == 'MESH']
    before = {o.name: shared._mesh_hashes(o) for o in objects}
    wheel_before = {name: {'steer': tuple(v for row in a['steer'].matrix_world for v in row),
                           'spin': tuple(v for row in a['spin'].matrix_world for v in row),
                           'radius': float(a['radius'])} for name, a in vehicle['wheels'].items()}
    paint = next((m for m in body.data.materials if m and _source_material_name(m) == 'Car_Paint_-_All_Colors'), None)
    carbon = splitter.data.materials[0] if len(splitter.data.materials) == 1 else None
    steel = bpy.data.materials.get('V01_AUTHORED_SPLITTER_STAYS')
    materials = {'paint': paint, 'carbon': carbon, 'steel': steel}
    if any(m is None for m in materials.values()):
        raise RuntimeError('Front candidate must reuse existing paint/carbon/fastener materials')
    additions = []
    for name, (vertices, faces, material) in parts.items():
        mesh = bpy.data.meshes.new('R13 front '+name+' mesh')
        mesh.from_pydata(vertices.tolist(), [], faces.tolist()); mesh.materials.append(materials[material]); mesh.update()
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        normals, _ = _connected_crease_corner_normals(vertices.tolist(), faces.tolist(), crease_degrees=35.)
        mesh.normals_split_custom_set(np.asarray(normals).reshape(-1, 3).tolist()); mesh.update()
        obj = bpy.data.objects.new('V01_R13_'+name.upper(), mesh); bpy.context.scene.collection.objects.link(obj)
        obj.parent = root; obj.matrix_parent_inverse.identity(); obj.matrix_basis.identity()
        obj['asset_author'] = AUTHOR; obj['asset_license'] = LICENSE; obj['asset_source'] = SOURCE_URL
        obj['source_sha256'] = SOURCE_SHA256; obj['derivative_revision'] = VERSION
        obj['reference_pixels'] = False; obj['front_track_changed'] = False
        additions.append(obj)
    if any(shared._mesh_hashes(o) != before[o.name] for o in objects):
        raise RuntimeError('Front candidate changed an original mesh/material/UV/normal')
    bpy.context.view_layer.update()
    wheel_after = {name: {'steer': tuple(v for row in a['steer'].matrix_world for v in row),
                          'spin': tuple(v for row in a['spin'].matrix_world for v in row),
                          'radius': float(a['radius'])} for name, a in vehicle['wheels'].items()}
    if wheel_after != wheel_before:
        raise RuntimeError('Front candidate changed incoming wheel state')
    splitter.hide_render = True; splitter['superseded_by_front_widebody_r13'] = VERSION
    vehicle['objects'].extend(additions)
    report = {'schema': VERSION, 'applied': True, 'module_sha256': module_sha,
        'profile_sha256': DATA_SHA256, 'source_sha256': SOURCE_SHA256,
        'source_body_selection': selection, 'actual_evaluated_mount_max_error_m': max_error,
        'existing_mesh_UV_normals_materials_unchanged': True,
        'all_incoming_wheel_matrices_and_radii_exactly_unchanged': True,
        'hidden_prior_authored_splitter_only': splitter.name, 'geometry': geometry_proof,
        'added_mesh_count': len(additions), 'status': 'NATIVE_CANDIDATE_PENDING_VISUAL_AND_MOTION',
        'source_wide_tire_exposure_recovered': False, 'visual_pass': False, 'motion_pass': False}
    diagnostics['front_widebody_r13'] = report
    root['front_widebody_r13_json'] = json.dumps(report, sort_keys=True)
    refresh_vehicle_diagnostics(vehicle)
    return report
