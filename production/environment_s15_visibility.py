"""S15-only physical visibility candidate; native review remains mandatory.

Apply after prepare_s15_camera. This rotates the existing personnel-door
hinge, carrying its existing leaf and latch. A 6mm outward hinge clearance
keeps its folded leaf inside the original jamb socket and off the adjacent
solid pier. It changes no camera, actor, sole, mesh, material, light or action.

The source holds the foreground/Host across all 19 exposures. Its hidden
door angle is not measured: 167 degrees and the clearance are a bounded
physical inference, selected by exact native-cel visibility and bevel rays.
"""

import hashlib
import math


VERSION = 's15-existing-door-visibility-02-candidate'
REQUIRED_CAMERA_VERSION = 's15-held-facade-camera-01-candidate'
HINGE_NAME = 'V2 personnel door hinge'
SOURCE_LOCATION = (2.180000066757202, -0.2750000059604645, 0.)
SOURCE_YAW = 1.884955644607544
CANDIDATE_YAW = math.radians(167.)
OUTWARD_CLEARANCE_M = .006
CHILDREN = {
    'V2 personnel door': {
        'coordinates_sha256': 'a7d006db638d1932ed14884a8bf9f9be391eed4d483b8258e851adad6e18404e',
        'location': (-0.5300000905990601, 0., 1.149999976158142),
    },
    'V2 personnel latch': {
        'coordinates_sha256': 'bcd83c45a78bede1cc7879d154270095f3fe8ed79090ebc215770b3423acafdb',
        'location': (-0.9000000953674316, -0.06000000238418579, 1.1200000047683716),
    },
}


def _require(value, message):
    if not value:
        raise ValueError(message)


def _near(values, expected, tolerance=1.e-6):
    return len(values) == len(expected) and all(abs(a-b) <= tolerance
                                               for a, b in zip(values, expected))


def _coordinates_sha256(mesh):
    # Same exact float-coordinate representation as the immutable scene audit.
    return hashlib.sha256(str([list(v.co) for v in mesh.vertices]).encode()).hexdigest()


def _validate_children(hinge):
    _require({o.name for o in hinge.children} == set(CHILDREN),
             'S15 hinge may move only its original leaf and latch')
    for obj in hinge.children:
        expected = CHILDREN[obj.name]
        _require(obj.type == 'MESH' and obj.parent == hinge and not obj.constraints
                 and obj.animation_data is None and not obj.hide_render,
                 'S15 door child must retain its visible, unanimated rigid binding')
        _require(_near(obj.location, expected['location'])
                 and _near(obj.rotation_euler, (0., 0., 0.))
                 and _near(obj.scale, (1., 1., 1.)),
                 'Unexpected S15 original door-child local transform')
        _require(_coordinates_sha256(obj.data) == expected['coordinates_sha256'],
                 'Unexpected S15 immutable door-child mesh')


def prepare_s15_visibility(scene, scene_id):
    if scene_id != 'S15':
        return None
    _require(scene.get('master_s15_camera_revision') == REQUIRED_CAMERA_VERSION,
             'Prepare the reviewed S15 physical camera before door visibility')
    hinge = scene.objects.get(HINGE_NAME)
    _require(hinge is not None and hinge.parent is None and not hinge.constraints
             and hinge.animation_data is None and hinge.rotation_mode == 'XYZ'
             and _near(hinge.scale, (1., 1., 1.)),
             'S15 requires the original unanimated, unparented rigid door hinge')
    _validate_children(hinge)
    target_location = (SOURCE_LOCATION[0], SOURCE_LOCATION[1]-OUTWARD_CLEARANCE_M,
                       SOURCE_LOCATION[2])
    if scene.get('master_s15_visibility_revision') == VERSION:
        _require(_near(hinge.location, target_location)
                 and _near(hinge.rotation_euler, (0., 0., CANDIDATE_YAW)),
                 'Prepared S15 visibility hinge changed unexpectedly')
        return dict(version=VERSION, already_prepared=True)
    _require(_near(hinge.location, SOURCE_LOCATION)
             and _near(hinge.rotation_euler, (0., 0., SOURCE_YAW)),
             'Unexpected immutable S15 hinge source pose')
    before = dict(location=list(hinge.location), rotation_euler=list(hinge.rotation_euler))
    # Validation precedes mutation. Child local frames and mesh bytes stay exact.
    hinge.location.y = target_location[1]
    hinge.rotation_euler.z = CANDIDATE_YAW
    scene['master_s15_visibility_revision'] = VERSION
    scene['master_s15_visibility_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, frames=[414, 432], held=True,
                changed_root=HINGE_NAME, carried_children=sorted(CHILDREN),
                prehook=before,
                posthook=dict(location=list(hinge.location),
                              rotation_euler=list(hinge.rotation_euler)),
                source_measured='held Host silhouette and foreground boundary, all19 exposures',
                hidden_door_pose='bounded physical inference; not a measured source hinge angle',
                clearance_reason='6mm outward within the original jamb socket prevents free-leaf pier penetration',
                camera_actor_soles_meshes_materials_lights_actions='UNCHANGED',
                required_native_canaries=[414, 423, 432],
                remaining_risk='S14-to-S15 hidden door angle continuity and actual daylight/shadow appearance',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
