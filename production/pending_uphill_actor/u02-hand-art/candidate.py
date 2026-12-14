"""Five manual U02 hand views; standalone native-vector candidates only.

Pass the existing ink module while a Cairo RecordingSurface or meshink.Cel owns
ink.ctx/ink.paint. No begin()/finish(), image surface, pixel sampling, Blender
import, frame dispatcher, interpolation, actor/control parenting, or animation.

Units match the pending identity studies: 1 local unit = 200 drawing units.
Origin is the drawn cuff/wrist connection; +X right, +Y down. The view is already
authored at its source-observed obliquity. Place/rotate/scale uniformly outside
these functions, once. Do not mirror them just to infer an anatomical hand.
Palette and ink/path/stroke construction are shared with ink.py. Existing
ink.arm(..., kind=None, ...) can supply the sleeve; no replacement sleeve here.

All five are unrendered candidates. Source samples prove the named drawings,
not every intervening exposure or physical knob contact. Environment freeze and
Dream/Character Master gates remain ahead of any actor integration.
"""

STATUS = 'CANDIDATE_VECTOR_PATHS_NOT_RENDERED_OR_INTEGRATED'
SOURCE_FRAMES = (27, 35, 43, 51, 56)

# Drawing guides, not metre-space anchors or assertions of surface contact.
# External placement owns these points; none is automatically gear-parented.
LANDMARKS = {
    'open_27': {'wrist': (0, 0), 'palm': (-.17, -.20),
                'cuff_edge': ((-.19, .115), (.19, -.115))},
    'spread_35': {'wrist': (0, 0), 'palm': (-.35, -.04),
                  'cuff_edge': ((-.16, .14), (.16, -.14))},
    'fork_43': {'wrist': (0, 0), 'palm': (-.21, -.145),
                'folded_fingers': (-.35, -.06),
                'cuff_edge': ((-.175, .14), (.175, -.14))},
    'curl_51': {'wrist': (0, 0), 'palm': (-.35, -.0825),
                'open_grip_region': (-.77, .0025),
                'cuff_edge': ((0, .3775), (0, -.3775)),
                'wrist_extent_inference': 'Partly outside the sampled source crop'},
    'open_56': {'wrist': (0, 0), 'palm': (-.2675, -.15),
                'cuff_edge': ((-.2375, .15), (.2375, -.15))},
}

# Explicit observed keys only. A contact policy is a staging proposal, not a
# biomechanical observation inferred from a single projected overlap.
OBSERVED_KEYS = (
    {'frame':27, 'drawing':'open_27', 'contact_policy':'FREE_HOVER_NO_KNOB_LOCK',
     'basis':'Open fingers above/right of knob; no visible enclosing grasp.'},
    {'frame':35, 'drawing':'spread_35', 'contact_policy':'OVER_KNOB_CONTACT_UNRESOLVED_NO_LOCK',
     'basis':'Broad spread overlaps/occludes knob region; overlap alone does not prove contact.'},
    {'frame':43, 'drawing':'fork_43', 'contact_policy':'TRANSIENT_PASS_NO_FIXED_GRIP',
     'basis':'Extended index/thumb plus foreground folds; rapid-motion trail obscures exact contact.'},
    {'frame':51, 'drawing':'curl_51', 'contact_policy':'EXPLICIT_GRIP_CANDIDATE_ONLY',
     'basis':'C-shaped fingers/thumb curl around the knob region; exact depth/wrap remains unverified.'},
    {'frame':56, 'drawing':'open_56', 'contact_policy':'OPEN_RELEASE_OR_HOVER_NO_KNOB_LOCK',
     'basis':'Upright open fan over the knob; no closed grasp.'},
)

# A sparse first-pass proposal, deliberately not an executable frame lookup.
# Boundaries are inferred, all five observed keys are included, and no loops or
# tweened finger shapes are specified. Review actual motion before accepting.
EXPOSURE_PROPOSAL = (
    {'range':(27,31), 'drawing':'open_27', 'status':'INFERRED_HOLD'},
    {'range':(32,40), 'drawing':'spread_35', 'status':'INFERRED_HOLD'},
    {'range':(41,44), 'drawing':'fork_43', 'status':'INFERRED_SHORT_ACCENT'},
    {'range':(45,53), 'drawing':'curl_51', 'status':'INFERRED_HOLD_NOT_CONTACT_DURATION'},
    {'range':(54,56), 'drawing':'open_56', 'status':'INFERRED_RELEASE_HOLD'},
)


def open_27(ink):
    """Three visible long fingers fan left; opposed upright thumb at right."""
    ink.push(s=1/200)
    try:
        ink.p('M-38 23 Q-48 3 -67 -12 '
              'L-129 -54 -122 -66 -113 -69 -68 -35 '
              'L-124 -88 -115 -101 -104 -103 -55 -56 '
              'L-103 -122 -91 -135 -81 -136 '
              'Q-42 -103 -12 -62 L-1 -111 16 -110 27 -106 '
              'L22 -53 Q30 -36 38 -23Z', ink.SK, 6.5, ink.K)
        ink.p('M-121 -60 L-112 -63 -66 -30 -43 -14 '
              'Q-57 -19 -73 -32Z', ink.SH)
        ink.p('M-115 -93 L-105 -98 -55 -52 -31 -27 '
              'Q-46 -36 -61 -48Z', ink.SH)
        ink.p('M-91 -130 L-82 -132 Q-44 -101 -16 -60 '
              'L-10 -44 Q-43 -85 -91 -130Z', ink.SH)
        ink.p('M15 -106 L23 -103 18 -56 9 -42 10 -71Z', ink.SH)
    finally:
        ink.pop()


def spread_35(ink):
    """Broad five-digit spread; long lowered thumb, palm crossing knob area."""
    ink.push(s=1/200)
    try:
        ink.p('M32 -28 Q7 -63 -14 -76 '
              'L-40 -138 -59 -134 Q-54 -99 -27 -75 '
              'L-70 -142 -84 -147 -99 -135 Q-81 -87 -53 -65 '
              'L-117 -137 -135 -129 -145 -116 Q-126 -78 -85 -48 '
              'L-143 -80 -160 -76 -171 -53 Q-151 -24 -113 -12 '
              'Q-87 0 -77 23 Q-68 36 -84 54 '
              'L-109 83 -111 109 -92 125 '
              'Q-67 103 -47 89 L-32 28Z', ink.SK, 6.5, ink.K)
        ink.p('M-162 -56 Q-149 -36 -111 -21 Q-78 -10 -64 13 '
              'Q-45 18 -28 34 L-32 55 Q-46 37 -63 41 '
              'Q-66 13 -113 -5 Q-152 -23 -162 -56Z', ink.SH)
        ink.p('M-135 -116 Q-116 -79 -73 -48 L-49 -37 '
              'Q-84 -43 -108 -68 Q-129 -90 -135 -116Z', ink.SH)
        ink.p('M-89 -135 Q-76 -98 -48 -70 L-31 -56 '
              'Q-55 -67 -70 -88Z', ink.SH)
        ink.p('M-93 119 L-104 107 -103 85 -79 61 '
              'Q-53 55 -37 69 Q-60 95 -93 119Z', ink.SH)
    finally:
        ink.pop()


def fork_43(ink, *, part='whole'):
    """Extended index/thumb with two folded foreground fingers.

    `palm` and `folds` expose only the existing drawing layers for a later
    manually staged near/far pair. They never create depth or bind the knob.
    Draw both once, or draw `whole` once; do not duplicate whole plus parts.
    The observed translucent motion trail is not baked into these opaque paths.
    """
    if part not in ('whole', 'palm', 'folds'):
        raise ValueError(part)
    ink.push(-.05, -.045, s=1/200)
    try:
        if part in ('whole', 'palm'):
            ink.p('M-25 37 L-77 24 -100 9 -92 -13 -76 -42 '
                  'L-148 -88 -135 -108 -102 -96 -46 -70 '
                  'Q-27 -61 -9 -57 Q-16 -76 -3 -98 '
                  'L9 -119 26 -124 44 -109 '
                  'Q30 -91 28 -71 L25 -49 40 -21 45 -19Z', ink.SK, 6.5, ink.K)
            ink.p('M-139 -88 L-132 -101 -103 -89 -49 -63 '
                  'L-34 -49 Q-62 -61 -139 -88Z', ink.SH)
            ink.p('M28 -118 L38 -108 Q25 -88 23 -68 '
                  'L20 -51 11 -40 Q12 -63 17 -87Z', ink.SH)
        if part in ('whole', 'folds'):
            ink.p('M-74 -40 Q-51 -37 -17 -17 '
                  'L-25 5 -66 0 -87 -14Z', ink.SK, 5.8, ink.K)
            ink.p('M-78 -15 Q-57 -12 -26 2 '
                  'L-27 -7 Q-54 -22 -72 -26Z', ink.SH)
            ink.p('M-83 -12 Q-58 -10 -30 3 '
                  'L-33 20 -69 21 -94 7Z', ink.SK, 5.8, ink.K)
            ink.p('M-87 7 Q-61 10 -35 15 L-35 19 -69 18Z', ink.SH)
    finally:
        ink.pop()


def curl_51(ink):
    """Open C-shaped grasp candidate; preserve the negative thumb/finger gap.

    This is not ink.hand('grip'): that existing silhouette closes the hand into
    a fist. Here the concave outer contour leaves an actual open region through
    which the native knob can remain visible when later staged at real depth.
    """
    ink.push(-.24, -.0225, s=1/200)
    try:
        ink.p('M48 -71 Q8 -112 -33 -118 Q-63 -121 -81 -111 '
              'L-102 -102 Q-124 -96 -140 -77 L-152 -60 -139 -56 '
              'Q-122 -66 -103 -67 L-66 -58 '
              'Q-112 -79 -136 -63 L-164 -36 -171 -21 -155 -8 '
              'Q-127 -20 -105 -17 Q-69 -12 -57 8 '
              'Q-48 22 -53 29 L-102 23 -116 42 -114 63 '
              'Q-71 87 -16 81 L48 80Z', ink.SK, 7.0, ink.K)
        ink.p('M-158 -23 Q-129 -43 -103 -35 Q-47 -22 -9 13 '
              'L37 46 44 15 Q6 -16 -44 -43 Q-100 -67 -135 -48Z', ink.SH)
        ink.p('M-133 -75 Q-104 -96 -74 -84 L-43 -66 '
              'Q-82 -84 -111 -79Z', ink.SH)
        ink.p('M-102 -102 Q-75 -112 -49 -96 L-20 -77 '
              'Q-57 -102 -83 -99Z', ink.SH)
        ink.p('M-68 -114 Q-41 -119 -14 -103 L10 -84 '
              'Q-34 -110 -51 -108Z', ink.K)
        ink.p('M-109 -98 Q-78 -109 -46 -82 '
              'Q-83 -101 -109 -98Z', ink.K)
        ink.p('M-148 -58 Q-112 -77 -68 -58 '
              'Q-112 -66 -139 -50Z', ink.K)
    finally:
        ink.pop()


def open_56(ink):
    """Upright open fan with low, outward thumb; a release/hover view."""
    ink.push(.0125, 0, s=1/200)
    try:
        ink.p('M45 -30 Q39 -51 29 -65 '
              'L11 -128 -6 -126 -18 -119 0 -69 '
              'L-43 -143 -61 -134 -73 -126 -35 -62 '
              'L-88 -151 -107 -145 -123 -130 -60 -47 '
              'L-133 -120 -151 -108 -156 -96 '
              'Q-110 -24 -91 6 Q-88 16 -91 22 '
              'L-142 29 -145 60 -105 58 -65 72 -50 30Z', ink.SK, 6.5, ink.K)
        ink.p('M-145 -99 L-133 -111 -61 -39 -44 -13 '
              'Q-84 -34 -145 -99Z', ink.SH)
        ink.p('M-111 -129 L-104 -138 -91 -143 -34 -59 '
              'L-23 -35 Q-53 -58 -111 -129Z', ink.SH)
        ink.p('M-62 -126 L-46 -136 -7 -72 1 -49 '
              'Q-21 -72 -62 -126Z', ink.SH)
        ink.p('M-136 34 L-96 29 Q-84 28 -81 21 '
              'Q-66 23 -53 31 L-69 51 -108 49 -137 53Z', ink.SH)
    finally:
        ink.pop()
