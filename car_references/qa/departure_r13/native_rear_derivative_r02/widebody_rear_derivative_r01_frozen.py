"""Inactive, bounded rear-track / bolt-on flare derivative of the licensed E46.

BMW M3 E46: Márcio Meireles / MMC Works, CC BY 4.0.
https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497
https://creativecommons.org/licenses/by/4.0/
Changes: fixed wider rear hub carriers; finite source-surface-mounted rear
overfenders; rear damper lower mounts follow the wider carrier, with upper
mount centres fixed. Original body/wheel geometry, UVs and materials remain.

NO runtime callsite is installed. This is a CLEAN-only hypothesis, conditional
on a joint camera/ego fit using these exact pivots. It is not an accepted asset.
Dirty/repair track has not been established and is deliberately rejected.
No source video pixel, image-derived mesh, camera-specific shape or frame-varying
width is used. The mount curve comes from triangles of the locked source GLB.
"""
from pathlib import Path
import hashlib
import json
import math
import struct

VERSION = 'V01_R13_INACTIVE_REAR_TRACK_DERIVATIVE_01'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
AUTHOR = 'Márcio Meireles / MMC Works'
LICENSE = 'CC-BY-4.0'
REAR_DELTA_M = .12
CAP_FACE_OFFSET_M = .1025
SOURCE_PIVOTS = {
    'front_left': (.7402719259262085, -1.4547739028930664, .3208164572715759),
    'front_right': (-.7258506417274475, -1.4835588932037354, .3220483660697937),
    'rear_left': (.7378740310668945, 1.2492440938949585, .32033199071884155),
    'rear_right': (-.740881621837616, 1.249243974685669, .32033199071884155),
}
BODY_PART = 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model'
SHOCK_PART = 'Object_93/shock-absorber_46/GLTF_SceneRootNode/root/Sketchfab_model'
REAR_BINDINGS = {
    'rear_left': {'side': 1, 'steer': 'rear-right-steer', 'spin': 'rear-right-spin',
                  'caliper': 'Object_219/Brake Caliper.002_107/GLTF_SceneRootNode/root/Sketchfab_model'},
    'rear_right': {'side': -1, 'steer': 'rear-left-steer', 'spin': 'rear-left-spin',
                   'caliper': 'Object_236/Brake Caliper.003_115/GLTF_SceneRootNode/root/Sketchfab_model'},
}
FLARE = {'mount_radius_m': .470, 'opening_radius_m': .355,
         'angular_range_deg': [-15., 195.], 'angular_samples': 45,
         'radial_samples': 8, 'sheet_thickness_m': .0035,
         'mount_outset_m': .0015, 'tire_outer_clearance_m': .012,
         'bolt_head_radius_m': .0045, 'bolt_head_height_m': .0028,
         'bolts_per_side': 11}


def candidate_pivots():
    result = dict(SOURCE_PIVOTS)
    for name, binding in REAR_BINDINGS.items():
        p = SOURCE_PIVOTS[name]
        result[name] = (p[0] + binding['side'] * REAR_DELTA_M, p[1], p[2])
    return result


def pivot_contract_sha256():
    return hashlib.sha256(json.dumps(candidate_pivots(), sort_keys=True,
                         separators=(',', ':')).encode()).hexdigest()


def candidate_cap_centres():
    return {name: (p[0] + REAR_BINDINGS[name]['side'] * CAP_FACE_OFFSET_M,
                   p[1], p[2]) for name, p in candidate_pivots().items()
            if name in REAR_BINDINGS}


def rear_rolling_correction(yaw_rad, yaw_origin_rad):
    """Exact signed hub-travel correction for the SAME continuous root path.

    A rear local-X offset d adds longitudinal speed -d*yaw_rate. Its integral
    is -d*(yaw-yaw_origin). This does not remove lateral drift or certify slip.
    Use an unwrapped continuous yaw; never reset phase at an editorial cut.
    """
    yaw_rad, yaw_origin_rad = float(yaw_rad), float(yaw_origin_rad)
    if not all(math.isfinite(v) for v in (yaw_rad, yaw_origin_rad)):
        raise ValueError('Rear rolling correction requires finite continuous yaw')
    return {name: -b['side'] * REAR_DELTA_M * (yaw_rad-yaw_origin_rad)
            for name, b in REAR_BINDINGS.items()}


def _source(path=None):
    import numpy as np
    path = Path(path) if path else Path(__file__).resolve().parents[1]/'assets/road-bmw-m3-e46.glb'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise RuntimeError('Rear derivative requires the exact attributed E46 GLB')
    length = struct.unpack_from('<I', data, 12)[0]
    gltf = json.loads(data[20:20+length]); binary = data[28+length:]

    def accessor(index):
        a = gltf['accessors'][index]; view = gltf['bufferViews'][a['bufferView']]
        width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dtype = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        step = np.dtype(dtype).itemsize
        return np.ndarray((a['count'], width), dtype=dtype, buffer=binary,
            offset=view.get('byteOffset', 0)+a.get('byteOffset', 0),
            strides=(view.get('byteStride', width*step), step)).copy()

    def geometry(node_index, primitive_index=0):
        node = gltf['nodes'][node_index]
        primitive = gltf['meshes'][node['mesh']]['primitives'][primitive_index]
        positions = accessor(primitive['attributes']['POSITION'])[:, [0, 2, 1]] * [1., -1., 1.]
        faces = accessor(primitive['indices']).reshape((-1, 3)).astype(int)
        return positions, faces

    body, body_faces = geometry(4); shocks, shock_faces = geometry(15)
    if (len(body), len(body_faces), len(shocks), len(shock_faces)) != (5889, 8117, 4744, 6784):
        raise RuntimeError('Locked rear derivative source topology changed')
    tire_outer = {}
    for name, node_index in [('rear_left', 41), ('rear_right', 43)]:
        primitives = gltf['meshes'][gltf['nodes'][node_index]['mesh']]['primitives']
        indices = [i for i, p in enumerate(primitives)
                   if gltf['materials'][p['material']]['name'] == 'tire-low']
        if len(indices) != 1:
            raise RuntimeError('Source rear tire primitive is ambiguous')
        tire, _ = geometry(node_index, indices[0]); side = REAR_BINDINGS[name]['side']
        tire_outer[name] = float(np.max(side*tire[:, 0]))
    return body, body_faces, shocks, shock_faces, tire_outer


def _mount_intersection(body, faces, side, y, z):
    import numpy as np
    tri = body[faces]; a = tri[:, 0]; b = tri[:, 1]-a; c = tri[:, 2]-a
    det = b[:, 1]*c[:, 2]-b[:, 2]*c[:, 1]; good = abs(det) > 1e-12
    dy, dz = y-a[:, 1], z-a[:, 2]
    u, v = np.zeros(len(tri)), np.zeros(len(tri))
    u[good] = (dy[good]*c[good, 2]-dz[good]*c[good, 1])/det[good]
    v[good] = (b[good, 1]*dz[good]-b[good, 2]*dy[good])/det[good]
    x = a[:, 0]+u*b[:, 0]+v*c[:, 0]
    candidates = np.flatnonzero(good & (u >= -1e-8) & (v >= -1e-8) &
                               (u+v <= 1.+1e-8) & (side*x > .65))
    if not len(candidates):
        raise RuntimeError('Flare attachment ray misses actual source paint surface')
    index = int(candidates[np.argmax(side*x[candidates])])
    return np.array([x[index], y, z]), {'source_triangle': index,
        'source_vertex_indices': faces[index].tolist(),
        'barycentric_weights': [float(1.-u[index]-v[index]), float(u[index]), float(v[index])]}


def _vertex_normals(vertices, faces):
    import numpy as np
    result = np.zeros_like(vertices)
    for face in faces:
        ids = np.asarray(face, int); p = vertices[ids]
        normal = np.cross(p[1]-p[0], p[2]-p[0])
        result[ids] += normal
    lengths = np.linalg.norm(result, axis=1)
    if np.any(lengths < 1e-12):
        raise RuntimeError('Degenerate finite flare normal')
    return result/lengths[:, None]


def _bolt_mesh(centre, normal):
    import numpy as np
    normal = np.asarray(normal, float); normal /= np.linalg.norm(normal)
    axis = np.array([0., 0., 1.])
    if abs(float(axis@normal)) > .85:
        axis = np.array([0., 1., 0.])
    u = np.cross(normal, axis); u /= np.linalg.norm(u); v = np.cross(normal, u)
    points = []
    for h in (0., FLARE['bolt_head_height_m']):
        for i in range(6):
            theta = i*math.tau/6.
            points.append(np.asarray(centre)+normal*h+FLARE['bolt_head_radius_m']*(u*math.cos(theta)+v*math.sin(theta)))
    faces = [tuple(reversed(range(6))), tuple(range(6, 12))]
    faces += [(i, (i+1)%6, (i+1)%6+6, i+6) for i in range(6)]
    return np.asarray(points), faces


def derive_flare_geometry(path=None):
    """Pure source-geometry derivation, usable for numerical QA without Blender."""
    import numpy as np
    body, faces, _, _, tire_outer = _source(path)
    na, nr = FLARE['angular_samples'], FLARE['radial_samples']
    theta = np.radians(np.linspace(*FLARE['angular_range_deg'], na))
    result = {}
    for name, binding in REAR_BINDINGS.items():
        side = binding['side']; pivot = candidate_pivots()[name]
        opening_x = pivot[0]+side*(tire_outer[name]+FLARE['tire_outer_clearance_m'])
        outer, mounts = [], []
        for ai, angle in enumerate(theta):
            y = pivot[1]+FLARE['mount_radius_m']*math.cos(angle)
            z = pivot[2]+FLARE['mount_radius_m']*math.sin(angle)
            mount, proof = _mount_intersection(body, faces, side, y, z)
            proof['source_point_m'] = mount.tolist(); mounts.append(proof)
            # Finite end taper, identical at every frame and camera.
            edge = min(ai, na-1-ai)/4.
            edge = min(1., max(0., edge)); taper = edge*edge*(3.-2.*edge)
            for ri in range(nr):
                t = ri/(nr-1); blend = t*t*(3.-2.*t)
                radius = FLARE['mount_radius_m']*(1.-t)+FLARE['opening_radius_m']*t
                x0 = mount[0]+side*FLARE['mount_outset_m']
                x = x0+(opening_x-x0)*blend*taper
                outer.append((x, pivot[1]+radius*math.cos(angle), pivot[2]+radius*math.sin(angle)))
        outer = np.asarray(outer); outer_faces = []
        for ai in range(na-1):
            for ri in range(nr-1):
                a = ai*nr+ri; q = (a, a+nr, a+nr+1, a+1)
                outer_faces.append(q if side > 0 else tuple(reversed(q)))
        normals = _vertex_normals(outer, outer_faces)
        if np.any(side*normals[:, 0] < .05):
            raise RuntimeError('Flare outer sheet normal turned into source body')
        count = len(outer)
        vertices = np.concatenate((outer, outer-FLARE['sheet_thickness_m']*normals))
        closed_faces = list(outer_faces)+[tuple(i+count for i in reversed(q)) for q in outer_faces]
        directed = {}
        for q in outer_faces:
            for a, b in zip(q, q[1:]+q[:1]):
                key = tuple(sorted((a, b))); directed.setdefault(key, []).append((a, b))
        for edges in directed.values():
            if len(edges) == 1:
                a, b = edges[0]; closed_faces.append((b, a, a+count, b+count))
            elif len(edges) != 2:
                raise RuntimeError('Nonmanifold outer flare sheet')
        bolts = []
        for ai in np.linspace(2, na-3, FLARE['bolts_per_side']).round().astype(int):
            a, b = ai*nr, ai*nr+1
            centre = outer[a]*.5+outer[b]*.5
            normal = normals[a]+normals[b]; normal /= np.linalg.norm(normal)
            points, bolt_faces = _bolt_mesh(centre+normal*.0003, normal)
            bolts.append({'vertices': points.tolist(), 'faces': bolt_faces})
        result[name] = {'vertices': vertices.tolist(), 'faces': closed_faces,
            'outer_face_count': len(outer_faces), 'outer_vertex_count': count,
            'bolts': bolts, 'mounts': mounts, 'opening_x_m': opening_x,
            'source_tire_outward_extent_from_hub_m': tire_outer[name]}
    return result


def damper_maps(path=None):
    """Straight rear damper map: fixed top centre, relocated lower centre.

    Mount centres use source rear damper end geometry. The wider suspension is
    an inference, not a reconstruction of unobserved control-arm hardpoints.
    Axial extension retains perpendicular cross-section sizes; no bending warp.
    """
    import numpy as np
    _, _, positions, _, _ = _source(path); result = {}
    for name, binding in REAR_BINDINGS.items():
        side = binding['side']; ids = np.flatnonzero((positions[:, 1] > .8) & (side*positions[:, 0] > .4))
        p = positions[ids]
        if len(ids) != 1186:
            raise RuntimeError('Native rear damper source partition changed')
        lo, hi = p.min(0), p.max(0)
        lower = p[p[:, 2] < lo[2]+.04]; upper = p[p[:, 2] > hi[2]-.04]
        a = (lower.min(0)+lower.max(0))/2.; b = (upper.min(0)+upper.max(0))/2.
        new_a = a+np.array([side*REAR_DELTA_M, 0., 0.])
        u = b-a; v = b-new_a; old_length = np.linalg.norm(u); new_length = np.linalg.norm(v)
        u /= old_length; v /= new_length
        cross = np.cross(u, v); cosine = float(u@v)
        k = np.array([[0., -cross[2], cross[1]], [cross[2], 0., -cross[0]], [-cross[1], cross[0], 0.]])
        rotation = np.eye(3)+k+k@k/(1.+cosine)
        axial_scale = new_length/old_length
        linear = rotation@(np.eye(3)+(axial_scale-1.)*np.outer(u, u))
        result[name] = {'source_vertex_count': len(ids), 'side': side,
            'upper_mount_source_m': b.tolist(), 'lower_mount_source_m': a.tolist(),
            'lower_mount_derivative_m': new_a.tolist(), 'linear_root_map': linear.tolist(),
            'translation_root_map': (b-linear@b).tolist(), 'axial_length_ratio': float(axial_scale),
            'rotation_deg': math.degrees(math.acos(max(-1., min(1., cosine)))),
            'upper_mount_preserved': True, 'front_dampers_changed': False}
    return result


def _mesh_hashes(obj):
    mesh = obj.data
    mesh.update()
    h = lambda value: hashlib.sha256(value).hexdigest()
    return {'positions': h(b''.join(struct.pack('<3f', *v.co) for v in mesh.vertices)),
            'topology': h(b''.join(struct.pack('<I', l.vertex_index) for l in mesh.loops)),
            'material_indices': h(b''.join(struct.pack('<I', p.material_index) for p in mesh.polygons)),
            'uvs': h(b''.join(struct.pack('<2f', *v.uv) for layer in mesh.uv_layers for v in layer.data)),
            'corner_normals': h(b''.join(struct.pack('<3f', *n.vector) for n in mesh.corner_normals)),
            'material_slots': tuple(m.as_pointer() if m else None for m in mesh.materials)}


def apply_joint_candidate(vehicle, joint_contract):
    """Native-only opt-in API. No production caller exists in this revision.

    A caller must supply the joint fit's exact pivot contract. This deliberately
    rejects the old standalone wheel-motion helper's original pivot model.
    Apply before candidate per-wheel rolling and scene contact diagnostics.
    """
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from .vehicle import refresh_vehicle_diagnostics
    expected = {'schema': 'V01_R13_REAR_TRACK_JOINT_CANDIDATE',
                'pivot_contract_sha256': pivot_contract_sha256(),
                'rear_delta_per_side_m': REAR_DELTA_M,
                'fixed_across_frames': True, 'camera_and_ego_refit': True}
    if any(joint_contract.get(k) != v for k, v in expected.items()):
        raise RuntimeError('Rear derivative cannot be applied without the matching joint calibration')
    fit_sha = joint_contract.get('joint_fit_source_sha256', '')
    if len(fit_sha) != 64 or any(c not in '0123456789abcdef' for c in fit_sha):
        raise RuntimeError('Joint fit provenance SHA is required for rear derivative')
    root = vehicle['root']
    if vehicle.get('source_sha256') != SOURCE_SHA256 or root.get('vehicle_state') != 'clean':
        raise RuntimeError('Rear derivative is a clean-only locked E46 candidate')
    if root.get('rear_track_derivative_r13'):
        raise RuntimeError('Rear derivative must be applied exactly once')
    if any(abs(float(v)-1.) > 1e-8 for v in root.scale):
        raise RuntimeError('Rear derivative requires unchanged metric unit root scale')
    if set(vehicle['wheels']) != set(SOURCE_PIVOTS):
        raise RuntimeError('Rear derivative requires all four native wheel assemblies')
    bpy.context.view_layer.update(); inverse = root.matrix_world.inverted()
    objects = [o for o in vehicle['objects'] if o.type == 'MESH']
    by_part = {}
    for ob in objects:
        if ob.get('sourcePart'):
            by_part.setdefault(ob['sourcePart'], []).append(ob)
    # The existing roof lining is an intentional source.copy(), so it retains
    # sourcePart. Select the intact paint owner by its exact original topology,
    # as the current source-mounted trunk-retainer helper already does.
    body_owners = [o for o in by_part.get(BODY_PART, [])
                   if (len(o.data.vertices), len(o.data.polygons)) == (5889, 8117)]
    if len(body_owners) != 1 or len(by_part.get(SHOCK_PART, [])) != 1:
        raise RuntimeError('Rear source body or damper owner is missing/ambiguous')
    body, shock = body_owners[0], by_part[SHOCK_PART][0]
    for name, source_pivot in SOURCE_PIVOTS.items():
        assembly = vehicle['wheels'][name]
        if (inverse@assembly['steer'].matrix_world.translation-Vector(source_pivot)).length > 1e-5:
            raise RuntimeError('Derivative requires original incoming wheel pivot: '+name)
        if not .319 <= float(assembly['radius']) <= .323:
            raise RuntimeError('Derivative cannot change native tire radius')
    for name, binding in REAR_BINDINGS.items():
        assembly = vehicle['wheels'][name]
        if not assembly['steer'].name.startswith(binding['steer']) or not assembly['spin'].name.startswith(binding['spin']):
            raise RuntimeError('Rear wheel physical/native alias mismatch')
        calipers = by_part.get(binding['caliper'], [])
        if len(calipers) != 1 or calipers[0].parent != assembly['steer'] or assembly['spin'].parent != assembly['steer']:
            raise RuntimeError('Rear carrier must move its spin assembly and nonspinning caliper together')
    recipes = derive_flare_geometry(); dampers = damper_maps()
    source_body, _, _, _, _ = _source()
    body_matrix = inverse@body.matrix_world
    native_body = np.asarray([tuple(body_matrix@v.co) for v in body.data.vertices])
    source_ids = sorted({i for recipe in recipes.values() for m in recipe['mounts'] for i in m['source_vertex_indices']})
    nearest = {}; possible = {}; max_error = 0.
    for index in source_ids:
        distance = np.linalg.norm(native_body-source_body[index], axis=1); chosen = int(np.argmin(distance))
        max_error = max(max_error, float(distance[chosen])); nearest[index] = chosen
        possible[index] = set(np.flatnonzero(distance <= .000025).tolist())
    if max_error > .000025:
        raise RuntimeError('Actual native quarter-panel mount differs from locked source by more than25micrometres')
    native_faces = [frozenset(p.vertices) for p in body.data.polygons]
    by_vertex = {}
    for fi, face in enumerate(native_faces):
        for vi in face:
            by_vertex.setdefault(vi, set()).add(fi)
    for recipe in recipes.values():
        for mount in recipe['mounts']:
            # Imported seams can duplicate coincident native vertices. Require
            # a real face with all three source corners, not a guessed index.
            ids = mount['source_vertex_indices']
            candidates = set.union(*(by_vertex.get(i, set()) for i in possible[ids[0]]))
            if not any(len(native_faces[fi]) == 3 and
                       all(native_faces[fi] & possible[i] for i in ids)
                       for fi in candidates):
                raise RuntimeError('Source flare mount triangle is not an actual native body face')
    paint = next((m for m in body.data.materials if m and m.get('v01_source_material', m.name) == 'Car_Paint_-_All_Colors'), None)
    silver = next((m for ob in objects for m in ob.data.materials if m and m.get('v01_source_material', m.name) == 'Metal_-_Chrome_-_Rough_0.2'), None)
    if paint is None or silver is None:
        raise RuntimeError('Derivative requires existing source paint and bolt-metal materials')
    before = {ob.name: _mesh_hashes(ob) for ob in objects}
    shock.data.update(); old_normals = [Vector(n.vector) for n in shock.data.corner_normals]
    incoming_normals = [v.copy() for v in old_normals]
    matrix = inverse@shock.matrix_world; back = matrix.inverted(); ids_by_side = {}
    positions_before = [v.co.copy() for v in shock.data.vertices]
    for name, binding in REAR_BINDINGS.items():
        ids = [v.index for v in shock.data.vertices if (p := matrix@v.co).y > .8 and binding['side']*p.x > .4]
        if len(ids) != 1186:
            raise RuntimeError('Actual native rear damper partition changed')
        ids_by_side[name] = set(ids)
    # All guards above precede the first mutation.
    for name, binding in REAR_BINDINGS.items():
        carrier = vehicle['wheels'][name]['steer']; world = carrier.matrix_world.copy()
        world.translation += root.matrix_world.to_3x3()@Vector((binding['side']*REAR_DELTA_M, 0., 0.))
        carrier.matrix_world = world
        anchor = vehicle['anchors'][name.replace('rear_', 'rear_wheel_')]
        anchor.location.x += binding['side']*REAR_DELTA_M
        record = dampers[name]; linear = Matrix(record['linear_root_map']); shift = Vector(record['translation_root_map'])
        normal_matrix = (back.to_3x3()@linear@matrix.to_3x3()).inverted().transposed()
        for i in ids_by_side[name]:
            shock.data.vertices[i].co = back@(linear@(matrix@positions_before[i])+shift)
        for loop in shock.data.loops:
            if loop.vertex_index in ids_by_side[name]:
                old_normals[loop.index] = (normal_matrix@old_normals[loop.index]).normalized()
    shock.data.update(); shock.data.normals_split_custom_set(old_normals); shock.data.update()
    changed_ids = set.union(*ids_by_side.values())
    if any(tuple(shock.data.vertices[i].co) != tuple(v) for i, v in enumerate(positions_before) if i not in changed_ids):
        raise RuntimeError('Rear derivative changed a front damper vertex')
    front_normal_error = max(((Vector(shock.data.corner_normals[l.index].vector)-incoming_normals[l.index]).length
                              for l in shock.data.loops if l.vertex_index not in changed_ids), default=0.)
    if front_normal_error > 1e-4:
        raise RuntimeError('Rear derivative changed front damper normals beyond native encoding tolerance')
    additions = []

    def add(name, positions, polygons, material, smooth_count=0):
        mesh = bpy.data.meshes.new(name+' mesh'); mesh.from_pydata(positions, [], polygons); mesh.materials.append(material); mesh.update()
        for poly in mesh.polygons:
            poly.use_smooth = poly.index < smooth_count
        ob = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(ob)
        ob.parent = root; ob.matrix_parent_inverse.identity()
        ob['asset_author'] = AUTHOR; ob['asset_license'] = LICENSE; ob['source_sha256'] = SOURCE_SHA256
        ob['derivative_revision'] = VERSION; ob['reference_pixels'] = False
        additions.append(ob)

    for name, recipe in recipes.items():
        add('V01 R13 '+name+' source-mounted overfender', recipe['vertices'], recipe['faces'], paint, recipe['outer_face_count']*2)
        for i, bolt in enumerate(recipe['bolts']):
            add('V01 R13 '+name+f' overfender bolt{i:02d}', bolt['vertices'], bolt['faces'], silver)
    for ob in objects:
        after = _mesh_hashes(ob)
        keys = set(before[ob.name]) - ({'positions', 'corner_normals'} if ob == shock else set())
        if any(before[ob.name][k] != after[k] for k in keys):
            raise RuntimeError('Rear derivative changed unrelated source geometry/UV/material/topology: '+ob.name)
    bpy.context.view_layer.update()
    for name, pivot in candidate_pivots().items():
        actual = inverse@vehicle['wheels'][name]['steer'].matrix_world.translation
        if (actual-Vector(pivot)).length > 1e-5:
            raise RuntimeError('Actual rear derivative hub does not match frozen joint pivot')
    vehicle['objects'].extend(additions)
    report = {'revision': VERSION, 'status': 'NATIVE_CANDIDATE_PENDING_CANARY',
        'source_sha256': SOURCE_SHA256, 'author': AUTHOR, 'license': LICENSE,
        'joint_contract': dict(joint_contract), 'rear_delta_per_side_m': REAR_DELTA_M,
        'candidate_pivots_m': candidate_pivots(), 'pivot_contract_sha256': pivot_contract_sha256(),
        'native_source_mount_max_error_m': max_error, 'added_mesh_objects': len(additions),
        'front_damper_normal_max_vector_error': front_normal_error,
        'flare_recipe': FLARE, 'rear_damper_maps': dampers,
        'source_body_wheels_UVs_materials_preserved': True,
        'front_track_radius_wheelbase_preserved': True,
        'calipers_follow_carriers_without_wheel_spin': True,
        'dirty_repair_asset_decision': 'OPEN_REJECTED_BY_THIS_CLEAN_ONLY_HELPER',
        'old_original_pivot_motion_helper_compatible': False,
        'wheel_no_slip_pass': False, 'visual_pass': False, 'motion_pass': False}
    vehicle['diagnostics']['rear_track_derivative_r13'] = report
    root['rear_track_derivative_r13'] = json.dumps(report, sort_keys=True)
    refresh_vehicle_diagnostics(vehicle)
    return report
