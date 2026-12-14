"""S12-only measured physical aperture and damaged crossmember candidate.

Call prepare_s12_aperture(scene, scene_id) once AFTER prepare_workshop_roof.
Two existing 34-vertex aperture rings are retargeted from measured F322 core
outlines into the original roof planes. The side cuts follow physical view
rays through the 16cm slab; no reference raster/image card enters the scene.
Existing face topology, UVs, material slots, object transforms and animation
remain. Beam.002 keeps its object, material, topology, X/Y and bottom; only
its oversized vertical mesh profile is reduced to the observed source band.
The separate near F334/F335 mesh and restored beam are deliberately untouched.

Source measurement: connected core minimum RGB>210; left493/main1654 pixels
at540x960, simplified by at most1.25px to the existing34 vertices. Geometry
preflight is not a visual pass. Native canaries322/334 remain required.
"""
from mathutils import Vector
from production.environment_workshop import (
    VERSION as PARENT_VERSION, ROOF_NAME, NEAR_NAME,
    mesh_fingerprint, _validate_faces,
)

VERSION = 's12-measured-aperture-beam-01-candidate'
BASE_ROOF_SHA256 = '9b3b6d8fa8c8e89b154cbaf007773f45e60c0f856c0dfb14d79a7375deeadcfb'
BASE_NEAR_SHA256 = '502863b26e275e888b85a0dc96d91526cfd596524e99c1f0eea786ff9c4ede02'
BEAM_NAME = 'V2 structural concrete beam.002'
BASE_BEAM_SHA256 = 'ae4ddd7ec15834ad5cbe896cd2dff1192310a746ad189d9a3f59281e87b2a7ac'
BEAM_Z_BOUNDS = (4.25, 4.465)

# Finite immutable measurements in room coordinates. The existing topology
# binding was chosen from8 valid assignments, minimizing vertex displacement.
_RINGS = ({'name': 'left break',
  'top_indices': (53,
                  54,
                  56,
                  55,
                  57,
                  61,
                  60,
                  58,
                  67,
                  66,
                  64,
                  69,
                  42,
                  43,
                  44,
                  45,
                  46,
                  47,
                  50,
                  48,
                  49,
                  51,
                  52,
                  72,
                  71,
                  73,
                  70,
                  74,
                  65,
                  68,
                  75,
                  59,
                  62,
                  63),
  'bottom_indices': (8,
                     9,
                     11,
                     10,
                     12,
                     16,
                     13,
                     14,
                     29,
                     19,
                     21,
                     24,
                     31,
                     32,
                     34,
                     33,
                     35,
                     36,
                     39,
                     37,
                     38,
                     40,
                     41,
                     26,
                     28,
                     27,
                     23,
                     25,
                     20,
                     22,
                     30,
                     15,
                     17,
                     18),
  'top_world': ((-1.72754078, 8.59206501, 4.92999983),
                (-1.66802437, 8.51382193, 4.92999983),
                (-1.60987448, 8.43737536, 4.92999983),
                (-1.5530446, 8.36266411, 4.92999983),
                (-1.49749027, 8.28962978, 4.92999983),
                (-1.44316903, 8.21821651, 4.92999983),
                (-1.42636733, 8.1229478, 4.92999983),
                (-1.41007026, 8.03054048, 4.92999983),
                (-1.39425544, 7.94086756, 4.92999983),
                (-1.37890176, 7.85380942, 4.92999983),
                (-1.3282165, 7.87642922, 4.92999983),
                (-1.29997994, 7.94372216, 4.92999983),
                (-1.27108067, 8.01259444, 4.92999983),
                (-1.24149509, 8.08310233, 4.92999983),
                (-1.21119846, 8.15530479, 4.92999983),
                (-1.25106314, 8.29467503, 4.92999983),
                (-1.32885479, 8.31165762, 4.92999983),
                (-1.40700787, 8.3287191, 4.92999983),
                (-1.42870072, 8.41606145, 4.92999983),
                (-1.45099625, 8.50583036, 4.92999983),
                (-1.47391993, 8.59812839, 4.92999983),
                (-1.49749867, 8.69306395, 4.92999983),
                (-1.58872848, 8.71237968, 4.92999983),
                (-1.68040995, 8.73179104, 4.92999983),
                (-1.723588, 8.84769989, 4.92999983),
                (-1.76826383, 8.9676294, 4.92999983),
                (-1.8305804, 8.98718217, 4.92999983),
                (-1.89321391, 9.00683439, 4.92999983),
                (-1.95616679, 9.02658681, 4.92999983),
                (-2.01944148, 9.0464402, 4.92999983),
                (-2.01469002, 8.90871276, 4.92999983),
                (-1.91478848, 8.83822967, 4.92999983),
                (-1.8508705, 8.75420008, 4.92999983),
                (-1.78847246, 8.67216867, 4.92999983)),
  'bottom_world': ((-1.64935874, 8.27297514, 4.76999998),
                   (-1.59268905, 8.19847449, 4.76999998),
                   (-1.53732052, 8.12568441, 4.76999998),
                   (-1.48320885, 8.05454667, 4.76999998),
                   (-1.43031173, 7.98500562, 4.76999998),
                   (-1.37858872, 7.91700811, 4.76999998),
                   (-1.36259065, 7.82629617, 4.76999998),
                   (-1.34707309, 7.73830877, 4.76999998),
                   (-1.3320147, 7.65292496, 4.76999998),
                   (-1.3173954, 7.57003088, 4.76999998),
                   (-1.26913446, 7.59156876, 4.76999998),
                   (-1.24224847, 7.65564303, 4.76999998),
                   (-1.21473148, 7.7212211, 4.76999998),
                   (-1.186561, 7.78835654, 4.76999998),
                   (-1.15771348, 7.8571055, 4.76999998),
                   (-1.1956714, 7.98980956, 4.76999998),
                   (-1.26974222, 8.00597985, 4.76999998),
                   (-1.34415717, 8.02222527, 4.76999998),
                   (-1.36481244, 8.10538996, 4.76999998),
                   (-1.38604156, 8.19086516, 4.76999998),
                   (-1.40786878, 8.27874851, 4.76999998),
                   (-1.43031973, 8.36914322, 4.76999998),
                   (-1.51718594, 8.38753507, 4.76999998),
                   (-1.60448222, 8.40601797, 4.76999998),
                   (-1.64559503, 8.5163828, 4.76999998),
                   (-1.68813398, 8.630576, 4.76999998),
                   (-1.7474699, 8.64919354, 4.76999998),
                   (-1.8071076, 8.66790578, 4.76999998),
                   (-1.8670494, 8.68671342, 4.76999998),
                   (-1.92729761, 8.70561721, 4.76999998),
                   (-1.92277342, 8.57447738, 4.76999998),
                   (-1.82765024, 8.50736555, 4.76999998),
                   (-1.76678951, 8.42735516, 4.76999998),
                   (-1.70737601, 8.34924738, 4.76999998))},
 {'name': 'main break',
  'top_indices': (139,
                  140,
                  133,
                  141,
                  132,
                  143,
                  142,
                  134,
                  138,
                  137,
                  135,
                  136,
                  117,
                  116,
                  122,
                  121,
                  123,
                  125,
                  128,
                  126,
                  127,
                  129,
                  120,
                  124,
                  130,
                  118,
                  115,
                  114,
                  119,
                  113,
                  112,
                  111,
                  110,
                  131),
  'bottom_indices': (105,
                     106,
                     99,
                     107,
                     98,
                     108,
                     109,
                     100,
                     101,
                     104,
                     102,
                     103,
                     82,
                     81,
                     88,
                     87,
                     86,
                     93,
                     91,
                     94,
                     90,
                     92,
                     95,
                     89,
                     96,
                     83,
                     84,
                     80,
                     85,
                     79,
                     78,
                     77,
                     76,
                     97),
  'top_world': ((-0.14796683, 10.02273639, 4.92999983),
                (-0.29668243, 10.02843188, 4.92999983),
                (-0.44543972, 10.03412897, 4.92999983),
                (-0.59423874, 10.03982765, 4.92999983),
                (-0.50585184, 9.81162622, 4.92999983),
                (-0.49130642, 9.35806772, 4.92999983),
                (-0.47835102, 8.95408983, 4.92999983),
                (-0.65847404, 8.92629373, 4.92999983),
                (-0.7547428, 8.81172174, 4.92999983),
                (-0.84780841, 8.7009619, 4.92999983),
                (-0.8089514, 8.34975034, 4.92999983),
                (-0.77394411, 8.03333478, 4.92999983),
                (-0.69513448, 8.10962075, 4.92999983),
                (-0.61363467, 8.27132549, 4.92999983),
                (-0.52764767, 8.44193331, 4.92999983),
                (-0.36779836, 8.48099408, 4.92999983),
                (-0.20576044, 8.52058967, 4.92999983),
                (-0.1271513, 8.36824381, 4.92999983),
                (-0.05205775, 8.22271121, 4.92999983),
                (0.01975091, 8.08354481, 4.92999983),
                (0.08848559, 7.95033582, 4.92999983),
                (0.12476853, 8.16090489, 4.92999983),
                (0.04482695, 8.21916481, 4.92999983),
                (-0.03656548, 8.27848208, 4.92999983),
                (-0.06565915, 8.45481844, 4.92999983),
                (-0.06438973, 8.67997938, 4.92999983),
                (-0.0630291, 8.92131859, 4.92999983),
                (-0.06156706, 9.18064469, 4.92999983),
                (-0.05999184, 9.46004635, 4.92999983),
                (-0.02428954, 9.45869785, 4.92999983),
                (0.08998683, 9.74549054, 4.92999983),
                (0.07538756, 9.92277566, 4.92999983),
                (0.01850219, 9.92494935, 4.92999983),
                (0.00070708, 10.01704249, 4.92999983)),
  'bottom_world': ((-0.14533704, 9.6352164, 4.76999998),
                   (-0.28693946, 9.64063947, 4.76999998),
                   (-0.42858158, 9.64606406, 4.76999998),
                   (-0.57026342, 9.65149017, 4.76999998),
                   (-0.48610413, 9.43420379, 4.76999998),
                   (-0.47225443, 9.00233935, 4.76999998),
                   (-0.4599187, 8.61768403, 4.76999998),
                   (-0.63142629, 8.59121744, 4.76999998),
                   (-0.72309045, 8.48212552, 4.76999998),
                   (-0.81170466, 8.3766634, 4.76999998),
                   (-0.77470621, 8.04225057, 4.76999998),
                   (-0.74137335, 7.74096941, 4.76999998),
                   (-0.66633324, 7.81360656, 4.76999998),
                   (-0.58873163, 7.96757684, 4.76999998),
                   (-0.50685746, 8.13002435, 4.76999998),
                   (-0.35465386, 8.16721682, 4.76999998),
                   (-0.20036634, 8.20491852, 4.76999998),
                   (-0.12551713, 8.05985948, 4.76999998),
                   (-0.05401536, 7.92128782, 4.76999998),
                   (0.01435863, 7.78877785, 4.76999998),
                   (0.07980567, 7.66194035, 4.76999998),
                   (0.11435317, 7.86243774, 4.76999998),
                   (0.03823526, 7.91791104, 4.76999998),
                   (-0.03926411, 7.97439112, 4.76999998),
                   (-0.0669662, 8.14229318, 4.76999998),
                   (-0.0657575, 8.3566845, 4.76999998),
                   (-0.06446195, 8.58648026, 4.76999998),
                   (-0.06306984, 8.83340259, 4.76999998),
                   (-0.06156997, 9.09944026, 4.76999998),
                   (-0.02757533, 9.09815626, 4.76999998),
                   (0.08123511, 9.37123143, 4.76999998),
                   (0.06733413, 9.54003687, 4.76999998),
                   (0.01316964, 9.54210659, 4.76999998),
                   (-0.00377432, 9.62979485, 4.76999998))})


def _require(value, message):
    if not value:
        raise ValueError(message)


def prepare_s12_aperture(scene, scene_id):
    if scene_id != 'S12':
        return None
    roof, near, beam = (scene.objects[n] for n in (ROOF_NAME, NEAR_NAME, BEAM_NAME))
    if scene.get('master_s12_aperture_revision') == VERSION:
        _require(mesh_fingerprint(roof.data) == scene['master_s12_aperture_roof_sha256']
                 and mesh_fingerprint(beam.data) == scene['master_s12_aperture_beam_sha256']
                 and mesh_fingerprint(near.data) == BASE_NEAR_SHA256,
                 'Previously prepared S12 aperture/beam geometry changed unexpectedly')
        return dict(version=VERSION, already_prepared=True)
    _require(scene.get('master_workshop_roof_revision') == PARENT_VERSION,
             'S12 aperture correction requires the frozen shared roof preparation first')
    _require(mesh_fingerprint(roof.data) == BASE_ROOF_SHA256
             and mesh_fingerprint(near.data) == BASE_NEAR_SHA256
             and mesh_fingerprint(beam.data) == BASE_BEAM_SHA256,
             'Unexpected S12 roof, retained near roof, or damaged beam source')
    _require(roof.data.users == 1 and beam.data.users == 1
             and roof.data.shape_keys is None and beam.data.shape_keys is None,
             'S12 physical repair requires unshared static mesh data')
    _require(not roof.modifiers and roof.parent is None and beam.parent is None,
             'Unexpected roof modifier or parent affects the physical coordinate frame')
    _require(all(abs(a-b) < 1e-5 for a,b in zip(roof.matrix_world.translation,(0.,9.,4.85))),
             'Unexpected S12 roof world transform')
    expected_beam = ((1.,0.,0.,0.),(0.,1.,0.,9.25),(0.,0.,1.8333333730697632,4.525000095367432),(0.,0.,0.,1.))
    _require(all(abs(beam.matrix_world[r][c]-expected_beam[r][c]) < 1e-5
                 for r in range(4) for c in range(4)), 'Unexpected S12 beam transform')
    coordinates = [tuple(v.co) for v in roof.data.vertices]
    inverse = roof.matrix_world.inverted()
    indices = []
    for ring in _RINGS:
        for key, points in (('top_indices',ring['top_world']),('bottom_indices',ring['bottom_world'])):
            _require(len(ring[key]) == len(points) == 34, 'Incomplete measured aperture boundary')
            for index, point in zip(ring[key],points):
                coordinates[index] = tuple(inverse @ Vector(point))
                indices.append(index)
    _require(len(indices) == len(set(indices)) == 136, 'Overlapping aperture vertex assignments')
    _validate_faces(roof.data, coordinates)
    beam_coordinates = []
    inverse_beam = beam.matrix_world.inverted()
    for vertex in beam.data.vertices:
        point = beam.matrix_world @ vertex.co
        point.z = 4.25 + (point.z-4.25) * ((BEAM_Z_BOUNDS[1]-BEAM_Z_BOUNDS[0])/.55)
        beam_coordinates.append(tuple(inverse_beam @ point))
    # All source, topology, and coordinate checks precede mutation. No object
    # transform, hide track, material, modifier, light or camera is changed.
    for vertex, point in zip(roof.data.vertices,coordinates):
        vertex.co = point
    roof.data.update()
    roof.data.calc_loop_triangles()
    for vertex, point in zip(beam.data.vertices,beam_coordinates):
        vertex.co = point
    beam.data.update()
    scene['master_s12_aperture_revision'] = VERSION
    scene['master_s12_aperture_base_roof_sha256'] = BASE_ROOF_SHA256
    scene['master_s12_aperture_roof_sha256'] = mesh_fingerprint(roof.data)
    scene['master_s12_aperture_beam_sha256'] = mesh_fingerprint(beam.data)
    scene['master_s12_aperture_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, changed_meshes=[ROOF_NAME,BEAM_NAME],
                aperture_vertices=136, beam_world_z=list(BEAM_Z_BOUNDS),
                roof_sha256=scene['master_s12_aperture_roof_sha256'],
                beam_sha256=scene['master_s12_aperture_beam_sha256'],
                near334335_sha256=BASE_NEAR_SHA256,
                camera_floor_props_materials_lighting_timeline='UNCHANGED',
                residual='Separate tiny source aperture chips are not added; near334335 continuity requires native review',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
