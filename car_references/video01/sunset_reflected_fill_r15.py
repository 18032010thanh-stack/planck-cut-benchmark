"""One fixed broad-light candidate for the observed readable S08 car front.

AA166/181 show a dark red fascia and bronze hood while the reference retains
a brighter red front and broad neutral reflection. The inherited model uses
the same world for all rays; its backlit geometry has little front-side fill.
This is an explicitly inferred reflected-daylight approximation, not a claim
to have recovered the author's light rig. Keep the existing world, SUN,
materials, exposure, camera and road unchanged, then judge actual canaries.
"""
from pathlib import Path
import hashlib
import math

SCHEMA = 'V01_S08_FIXED_BROAD_REFLECTED_FILL_R15'
NAME = 'V01 S08 fixed broad reflected daylight'
ENERGY_W = 1800.0
SIZE_M = (24.0, 18.0)
COLOR_LINEAR = (0.80, 0.88, 1.0)


def fixed_profile():
    from .sunset_joint_camera_r14 import sunset_road_state
    position, _, _, _, camera, _, _ = sunset_road_state(166.0)
    # A single frozen location for the entire shot. No per-frame camera/light
    # following, material light linking or view-ray exclusion is introduced.
    location = (position[0] + 3.5 * (camera[0] - position[0]),
                position[1] + 3.5 * (camera[1] - position[1]), 18.0)
    target = (position[0], position[1], 0.75)
    return {'location_m': list(location), 'target_m': list(target),
            'energy_W': ENERGY_W, 'size_m': list(SIZE_M),
            'color_linear_RGB': list(COLOR_LINEAR), 'anchor_frame': 166,
            'world_static_all_shot_frames': True}


def apply_sunset_reflected_fill(frame):
    if type(frame) is not int or not 144 <= frame <= 185:
        raise ValueError('Reflected fill requires the actual integer S08 frame')
    import bpy
    from .common import area_light
    scene = bpy.context.scene
    if not scene.camera or scene.objects.get(NAME) or bpy.data.lights.get(NAME):
        raise RuntimeError('Expected a fresh built S08 scene and camera')
    profile = fixed_profile()
    if not all(math.isfinite(x) for v in (profile['location_m'], profile['target_m']) for x in v):
        raise RuntimeError('Nonfinite fixed light pose')
    before = {o.as_pointer(): (o.data.as_pointer() if o.data else None,
              tuple(v for row in o.matrix_world for v in row)) for o in scene.objects}
    camera_before = (tuple(v for row in scene.camera.matrix_world for v in row),
                     scene.camera.data.lens)
    object_count = len(scene.objects)
    light = area_light(NAME, profile['location_m'], profile['target_m'],
                       ENERGY_W, SIZE_M[0], COLOR_LINEAR, SIZE_M[1])
    light['reference_role'] = 'Inferred broad reflected daylight; actual source rig unknown'
    light['candidate_revision'] = SCHEMA
    light['world_static'] = True
    bpy.context.view_layer.update()
    if len(scene.objects) != object_count + 1 or light.parent is not None:
        raise RuntimeError('Expected exactly one independent world-space fill')
    for obj in scene.objects:
        if obj == light:
            continue
        state = (obj.data.as_pointer() if obj.data else None,
                 tuple(v for row in obj.matrix_world for v in row))
        if before.get(obj.as_pointer()) != state:
            raise RuntimeError('Reflected fill moved or replaced existing geometry: ' + obj.name)
    if camera_before != (tuple(v for row in scene.camera.matrix_world for v in row),
                         scene.camera.data.lens):
        raise RuntimeError('Reflected fill altered the camera')
    return {'schema': SCHEMA, 'frame': frame, 'applied': True,
            'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'profile': profile, 'new_native_area_lights': 1,
            'source_reference_frames': [166, 181],
            'source_rig_recovered': False, 'inference': 'Broad front reflected daylight',
            'protected': ['camera', 'vehicle', 'materials', 'SUN', 'world graph', 'exposure', 'road'],
            'source_raster_or_AI_image': False, 'visual_pass': False, 'motion_pass': False}
