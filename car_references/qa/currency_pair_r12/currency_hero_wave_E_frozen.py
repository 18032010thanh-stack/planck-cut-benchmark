"""Only the observed inverted reverse foreground sheet, native note ID2.

Source F386/387/389/390 shows eagle-left/pyramid-right inverted engraving.
The same broad curved sheet drops to the lower border at392 and clears393.
The separate right folded cluster must not be used as this sheet's next pose.

This override runs after every legacy/support track has been evaluated.
No parent table is changed, so children of upper_middle_wave stay unchanged.
The native paper keeps its UVs, physical aspect, depth rank and note ID.
Its centre-line tangent integrates two smooth opposite bends at unit arc
length. The strip is extruded without twist: both long edges retain length1
and every short span retains the original physical aspect ratio.
"""
from __future__ import annotations

import hashlib
import json
import math


VERSION = 'V01_CURRENCY_HERO2_INVERTED_DESCENT_R01'
PROFILE = 'hero2_front_wave'
HERO_ID = 2
HERO_NAME = 'upper_middle_wave'
CLEAR_FROM_FRAME = 393
BEND_CENTRES = (.2017534822, .8479823469)

# Absolute held-pose frames; positions and nominal widths are projected
# authoring controls, as in the existing producer. The obscured full extent
# and metric bends are bounded hypotheses, not a recovered particle solve.
# frame, (u,v,width), (EulerX,EulerY,EulerZ), bend amplitude
POSE_KEYS = (
    (386, (.5688522911, .2730078160, .7817254678),
     (.6936817320, -.3360260645, 2.6477481244), 1.5845945036),
    (387, (.5567131492, .2790941234, .8596016047),
     (.6239626668, -.3007441548, 2.7112092567), 1.5845945036),
    (389, (.5741742144, .4415744065, .9454575044),
     (.5046450003, -.2513287567, 2.7108387377), 1.5845945036),
    (390, (.6169903729, .6916354294, 1.1558508845),
     (.4148054710, -.1948984258, math.pi-.24), 1.5845945036),
    (392, (.57, 1.12, 1.50), (.42, -.19, math.pi-.07), 1.55),
    (393, (.55, 1.60, 1.52), (.42, -.19, math.pi-.05), 1.55),
)


def tangent_angle(s, amplitude):
    """Smooth tangent, not a screen warp or a sharp V-shaped crease.

    Existing _unit_paper integrates cos/sin at a fixed unit step. Keeping
    this function in angle space preserves every strip segment's length.
    """
    # The unequal bend locations produce one broad asymmetric wave. Its
    # handedness keeps the observed eagle-left lobe below the pyramid-right
    # lobe after the persistent inverted in-plane orientation.
    return -amplitude*(.82*math.tanh((s-BEND_CENTRES[0])/.13)
                       -.82*math.tanh((s-BEND_CENTRES[1])/.17)-.73)


def _sample(frame):
    if frame <= POSE_KEYS[0][0]:
        return POSE_KEYS[0][1:]
    for a, b in zip(POSE_KEYS, POSE_KEYS[1:]):
        if frame <= b[0]:
            t = (frame-a[0])/(b[0]-a[0])
            position = tuple(x+(y-x)*t for x, y in zip(a[1], b[1]))
            rotation = tuple(x+(y-x)*t for x, y in zip(a[2], b[2]))
            return position, rotation, a[3]+(b[3]-a[3])*t
    return POSE_KEYS[-1][1:]


def override_hero2(pose):
    """Return the same object for every other ID; copy and correct only ID2."""
    if pose['id'] != HERO_ID:
        return pose
    if (pose['name'] != HERO_NAME or pose['parent_track'] != HERO_NAME or
            abs(pose['distance']-.314) > 1e-12):
        raise RuntimeError('ID2 currency identity/depth differs from the audited producer')
    result = dict(pose)
    held = int(pose['pose_frame'])
    if held < 386:
        # Its tiny initial burst is partly hidden. A persistent in-plane
        # orientation avoids inventing a180deg flip just before the clear386.
        result['rotation'] = (*pose['rotation'][:2], pose['rotation'][2]+math.pi)
        result['curl'] = POSE_KEYS[0][3]
    else:
        position, rotation, bend = _sample(held)
        result.update(u=position[0], v=position[1], width=position[2],
                      rotation=rotation, curl=bend)
    result.update(paper_profile=PROFILE, curl_phase=0., twist=0.)
    result['hero2_refinement'] = {
        'schema': VERSION, 'applied_after_support_pose_generation': True,
        'selected_id': HERO_ID, 'other_track_count_unchanged': 37,
        'face': 'Same front reverse scan; rigid in-plane orientation presents inverted eagle-left/pyramid-right',
        'paper': 'Arc-length-integrated smooth two-bend strip; original UV/topology and zero twist',
        'observed_frames': [386, 387, 389, 390, 392, 393],
        'clear_from_frame': CLEAR_FROM_FRAME,
        'status': 'CANDIDATE_PENDING_NATIVE_386_390_392_396_AND_MOTION_QA',
        'inference': 'Metric bends, hidden corners and initial tiny383/384 orientation remain inferred.',
    }
    return result


def override_tracks(poses):
    """Pure isolation guard: all37 other serialized poses must stay identical."""
    if sorted(pose['id'] for pose in poses) != list(range(38)):
        raise RuntimeError('ID2 isolation expects the existing38 note identities')

    def protected_bytes(rows):
        return json.dumps([pose for pose in rows if pose['id'] != HERO_ID],
                          sort_keys=True, separators=(',', ':')).encode('utf-8')

    before = protected_bytes(poses)
    result = [override_hero2(pose) for pose in poses]
    if protected_bytes(result) != before:
        raise RuntimeError('ID2 refinement changed another note trajectory or paper profile')
    original = next(pose for pose in poses if pose['id'] == HERO_ID)
    selected = next(pose for pose in result if pose['id'] == HERO_ID)
    for key in ('id', 'name', 'parent_track', 'distance', 'opacity', 'pose_frame', 'status'):
        if selected[key] != original[key]:
            raise RuntimeError('ID2 refinement changed a protected identity/depth/hold field')
    selected['hero2_refinement']['protected_other37_pose_sha256'] = hashlib.sha256(before).hexdigest()
    selected['hero2_refinement']['protected_other37_exact'] = True
    return result
