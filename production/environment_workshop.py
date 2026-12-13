"""One bounded physical roof candidate for the existing S10/S12 workshop.

Call prepare_workshop_roof(scene, scene_id) AFTER prepare_environment. Only the
existing perforated roof vertices, its existing clipped F334/F335 variant, the
existing roof aperture light position, camera-visible sky response, and S12 sun
energy are changed. Camera,
floor, debris, machine supports, contact targets, materials and timeline remain.
No render/save operation, new object, external asset or reference pixel is used.

The same room-space aperture layout is used in both shots. Source geometry is
pinned by a float32 vertex/topology fingerprint, not a guessed object label.
"""
import hashlib
import struct

VERSION = 'workshop-roof-boundaries-01-candidate'
SCENES = ('S10', 'S12')
ROOF_NAME = 'V2 physically perforated deteriorated roof'
NEAR_NAME = 'V4 near damaged roof retained F334 F335'
ROOF_HASH = '1ed5b01e0cabdcbf1c60c4d8d16b55664b61fd6fc9b6563ae735f48535837776'
NEAR_HASH = 'b788a35300bc78e063f57e34b5d7a8d4eda5c265aa8a0951d8b97922ad7f48e5'

# Original roof-local XY centers; roof origin is (0,9,4.85) in both scenes.
# Top boundary indices identify the verified, closed existing aperture loops.
APERTURES = (
    dict(name='left break', original=(-.86055, -1.26017), target=(-1.45, -.50), scale=(.42, .65),
         top=(53,54,56,55,57,61,60,58,67,66,64,69,42,43,44,45,46,47,50,48,49,51,52,72,71,73,70,74,65,68,75,59,62,63)),
    dict(name='main break', original=(.094245, .347375), target=(-.32, .347375), scale=(.62, 1.),
         top=(139,140,133,141,132,143,142,134,138,137,135,136,117,116,122,121,123,125,128,126,127,129,120,124,130,118,115,114,119,113,112,111,110,131)),
    dict(name='right break', original=(2.306435, 2.69374), target=(2.46, .36), scale=(.35, .45),
         top=(179,180,213,212,184,193,194,189,211,195,202,197,201,205,203,208,207,204,210,206,209,200,196,199,198,191,192,190,187,185,186,188,182,183,181)),
)


def _require(value, message):
    if not value:
        raise ValueError(message)


def mesh_fingerprint(mesh):
    digest = hashlib.sha256()
    for vertex in mesh.vertices:
        digest.update(struct.pack('<3f', *vertex.co))
    for face in mesh.polygons:
        digest.update(struct.pack('<I', len(face.vertices)))
        digest.update(struct.pack('<' + 'I' * len(face.vertices), *face.vertices))
    return digest.hexdigest()


def _cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_ring(point, ring):
    # The retained near-roof variant has two additional cut-plane intersection
    # vertices on these same boundary segments; move them coherently as well.
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        if length2 == 0:
            continue
        t = ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length2
        if -.00001 <= t <= 1.00001 and abs(_cross(a, b, point)) <= .00001 * max(1., length2 ** .5):
            return True
    return False


def _area(points):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) * .5


def _validate_faces(mesh, coordinates):
    for face in mesh.polygons:
        before = [tuple(mesh.vertices[i].co) for i in face.vertices]
        if max(p[2] for p in before) - min(p[2] for p in before) > .00001:
            continue
        after = [coordinates[i] for i in face.vertices]
        _require(_area(before) * _area(after) > 0., 'Roof repair would reverse a planar face')
        edges = list(zip(after, after[1:] + after[:1]))
        for i, (a, b) in enumerate(edges):
            for j, (c, d) in enumerate(edges):
                if j <= i + 1 or (i == 0 and j == len(edges) - 1):
                    continue
                crossing = (_cross(a, b, c) * _cross(a, b, d) < -1e-12
                            and _cross(c, d, a) * _cross(c, d, b) < -1e-12)
                _require(not crossing, 'Roof repair would self-intersect an existing face')


def _coordinates(mesh, rings):
    coordinates, counts = [], [0, 0, 0]
    for vertex in mesh.vertices:
        point = tuple(vertex.co)
        hits = [i for i, ring in enumerate(rings) if _on_ring(point, ring)]
        _require(len(hits) <= 1, 'Ambiguous roof aperture boundary')
        if hits:
            index = hits[0]
            spec = APERTURES[index]
            point = tuple(spec['target'][axis] + (point[axis] - spec['original'][axis]) * spec['scale'][axis]
                          for axis in (0, 1)) + (point[2],)
            counts[index] += 1
        coordinates.append(point)
    _validate_faces(mesh, coordinates)
    return coordinates, counts


def prepare_workshop_roof(scene, scene_id):
    if scene_id not in SCENES:
        return None
    roof = scene.objects[ROOF_NAME]
    if scene.get('master_workshop_roof_revision') == VERSION:
        _require(mesh_fingerprint(roof.data) == scene['master_workshop_roof_sha256'],
                 'Previously prepared roof geometry was changed unexpectedly')
        return dict(version=VERSION, already_prepared=True)
    _require(mesh_fingerprint(roof.data) == ROOF_HASH and not roof.modifiers
             and roof.data.shape_keys is None, 'Unexpected perforated roof source')
    _require(all(abs(a - b) < .0001 for a, b in zip(roof.location, (0., 9., 4.85))),
             'Unexpected roof coordinate frame')
    rings = [[tuple(roof.data.vertices[index].co) for index in spec['top']] for spec in APERTURES]
    coordinates, counts = _coordinates(roof.data, rings)
    _require(counts == [68, 68, 70], 'Incomplete full-roof aperture boundary mapping')
    prepared = [(roof, coordinates, counts)]
    if scene_id == 'S12':
        near = scene.objects[NEAR_NAME]
        _require(mesh_fingerprint(near.data) == NEAR_HASH and not near.modifiers,
                 'Unexpected retained F334/F335 roof source')
        near_coordinates, near_counts = _coordinates(near.data, rings)
        _require(near_counts[0] == 68 and near_counts[1] > 0 and near_counts[2] == 0,
                 'Retained near-roof mapping does not match the original clipped apertures')
        prepared.append((near, near_coordinates, near_counts))
    light = scene.objects['R03 light through damaged roof aperture']
    _require(light.type == 'LIGHT' and light.data.type == 'AREA' and light.animation_data is None,
             'Unexpected aperture-light source')
    sun = scene.objects['V2 directional afternoon sunlight'] if scene_id == 'S12' else None
    if sun:
        _require(sun.data.animation_data is None and abs(sun.data.energy - 7.68) < .002,
                 'Apply S12 roof correction after the existing base1.6 x4.8 environment preparation')
    world = scene.world.node_tree
    camera_sky = world.nodes['Background']
    illumination = world.nodes['Background.001']
    split = world.nodes['Mix Shader']
    _require(split.inputs[0].is_linked and split.inputs[0].links[0].from_node.type == 'LIGHT_PATH'
             and split.inputs[0].links[0].from_socket.name == 'Is Camera Ray'
             and split.inputs[1].links[0].from_node == illumination
             and split.inputs[2].links[0].from_node == camera_sky,
             'Camera sky must remain isolated from physical HDRI illumination')
    _require(abs(camera_sky.inputs['Strength'].default_value - 1.) < .0001
             and abs(illumination.inputs['Strength'].default_value - .62) < .0001,
             'Unexpected camera/illumination sky baseline')
    # All checks precede mutation. Existing mesh faces, UV data, material slots,
    # object transforms and hide/keyframe tracks are left intact.
    for obj, points, _ in prepared:
        for vertex, point in zip(obj.data.vertices, points):
            vertex.co = point
        obj.data.update()
        obj.data.calc_loop_triangles()
    light.location.x, light.location.y = -.32, 9.347375
    # Source white-core≈(253,254,255), native sky≈(192,205,224). The
    # decoded-linear red-channel ratio is1.88. A1.90 camera-world response
    # restores bright interior apertures without multiplying floor lighting.
    # Both licensed JPEG/HDRI assets and the original light-ray branch remain.
    camera_sky.inputs['Strength'].default_value = 1.90
    if sun:
        sun.data.energy = 5.12  # S12-only base1.6 x3.2; measured R3 floor clipping.
    scene['master_workshop_roof_revision'] = VERSION
    scene['master_workshop_roof_sha256'] = mesh_fingerprint(roof.data)
    scene['master_workshop_roof_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, meshes=[dict(name=obj.name, changed_vertices=sum(numbers),
                boundary_counts=numbers, mesh_sha256=mesh_fingerprint(obj.data)) for obj, _, numbers in prepared],
                aperture_light_xy=[-.32, 9.347375], s12_sun_energy=5.12 if sun else None,
                camera_sky_strength=1.90, hdri_illumination_strength=.62,
                camera_floor_debris_contacts='UNCHANGED', visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
