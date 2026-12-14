"""A fixed, source-measured S18 pose for the existing licensed GTR.

Only its existing top-level root receives a planar rigid transform. The room,
camera, four-wheel height, scale, mesh, materials and all other cars retain their
source states. This is a bounded candidate, not a claim of exact model matching
or a shared parked-car transform for every other shot. Native review is required.
"""
import hashlib
import json

VERSION = 's18-existing-gtr-rigid-pose-01-candidate'
ROOT_NAME = 'V3_GTR'
ORIGINAL_LOCATION = (.05000000074505806, 9.100000381469727, 0.)
ORIGINAL_YAW = 2.9915926456451416
LOCATION = (.1878881476409434, 9.034204893286697, 0.)
YAW = 3.060779514744085
CHILD_NAMES_SHA256 = '2448a961f24ea38cac5560391c8cae831db7f52fda75b877120f6fc51e987de4'


def _require(value, message):
    if not value:
        raise ValueError(message)


def _check(scene, prepared=False):
    root = scene.objects[ROOT_NAME]
    _require(root.type == 'EMPTY' and root.parent is None and not root.constraints
             and not root.animation_data and root.rotation_mode == 'XYZ',
             'S18 requires the original unanimated, unconstrained GTR root')
    _require(root.get('source_asset') == 'nissan_gtr_r35', 'Unexpected S18 car asset')
    target = LOCATION if prepared else ORIGINAL_LOCATION
    yaw = YAW if prepared else ORIGINAL_YAW
    _require(max(abs(a-b) for a, b in zip(root.location, target)) < 2e-6
             and abs(root.rotation_euler.z-yaw) < 2e-6
             and max(abs(v) for v in root.rotation_euler[:2]) < 1e-7,
             'Unexpected S18 car pose; do not stack corrections')
    _require(max(abs(v-1.) for v in root.scale) < 1e-7
             and max(abs(v) for v in root.delta_location) < 1e-7
             and max(abs(v) for v in root.delta_rotation_euler) < 1e-7
             and max(abs(v-1.) for v in root.delta_scale) < 1e-7,
             'S18 requires the existing unit-scale car without delta transforms')
    children = list(root.children_recursive)
    names = sorted(o.name for o in children)
    digest = hashlib.sha256(json.dumps(names, separators=(',', ':')).encode()).hexdigest()
    _require(len(children) == 396 and sum(o.type == 'MESH' for o in children) == 395
             and digest == CHILD_NAMES_SHA256 and all(o.parent == root for o in children),
             'Unexpected S18 car ownership or hierarchy')
    _require(len(scene.objects['r35_body_r35_paint_0'].data.vertices) == 5945,
             'Unexpected S18 sourced car body')
    return root


def prepare_s18_car(scene, scene_id):
    if scene_id != 'S18':
        return None
    revision = scene.get('master_s18_car_revision')
    _require(revision in (None, VERSION), 'A different S18 car revision is applied')
    if revision == VERSION:
        _check(scene, prepared=True)
        return dict(version=VERSION, already_prepared=True)
    root = _check(scene)
    root.location = LOCATION
    root.rotation_euler.z = YAW
    root.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    _check(scene, prepared=True)
    scene['master_s18_car_revision'] = VERSION
    scene['master_s18_car_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, root=ROOT_NAME, location=list(LOCATION), yaw=YAW,
                scale=[1., 1., 1.], changed_frames=[476, 505],
                measured_source_frames=[476, 489, 505],
                prediction_rms_px=dict(before=42.675551, after=21.056567),
                limits=['Front-wheel projection retains a 39–42 px residual.',
                        'Right desk and room projection are unchanged.',
                        'Cross-shot parked-car continuity still requires film review.'],
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
