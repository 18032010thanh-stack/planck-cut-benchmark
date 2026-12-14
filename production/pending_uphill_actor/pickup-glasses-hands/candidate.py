"""Two source-specific pickup hand drawings; native vector candidates only.

Pass the existing ink module while a recording context or meshink.Cel owns it.
No actor, prop, frame dispatch, parenting, animation, or raster surface is made.
Origin is the visible wrist/forearm join; +X right, +Y down. One normalized unit
equals 200 authored drawing units, matching the independent Uphill identities.
Place and uniformly scale outside these functions. The hand views are already
drawn at the source obliquity; a rotation is not a new anatomical view.

The held view deliberately has no thumb/index pinch or exact prop-contact point.
Its short upper fill closure is unoutlined and must stay behind the observed
caption/prop occlusion; it is not an observed exposed anatomical contour.
Both environment and Dream/Character Master gates precede any integration.
"""

STATUS = 'CANDIDATE_VECTOR_PATHS_NOT_RENDERED_OR_INTEGRATED'
K = '100c0b'
P_SKIN, P_SHADE = 'c68b54', 'a7683f'

# Drawing guides only, in normalized local units; no world/contact solver.
LANDMARKS = {
    'temple_pinch_432': {
        'wrist': (0, 0),
        'wrist_edge': ((-.065, 0), (.08, 0)),
        'visible_upright_tips': ((-.02, -.78), (.05, -.735)),
        'visible_frame_contact_region': (-.28, -.48, -.08, -.25),
        'exact_prop_contact': None,
        'contact_status': 'Opposed contact at temple/frame visible; exact depth unresolved',
    },
    'held_435_454': {
        'wrist': (0, 0),
        'wrist_edge': ((0, -.095), (0, .09)),
        'visible_finger_tips': ((-.96, -.19), (-.925, -.045), (-.83, .145)),
        'exact_prop_contact': None,
        'contact_status': 'Held prop observed; exact pinch hidden by caption/prop',
        'unobserved_upper_closure': ((-.30, -.23), (-.58, -.285), (-.94, -.255)),
    },
}


def temple_pinch_432(ink):
    """Upright stepped fingers and opposed temple contact; no glasses/forearm."""
    ink.push(s=1/200)
    try:
        # Open concavity at left receives the separately drawn frame/temple.
        # The wrist edge is a connection cut, not an outlined bracelet/cuff.
        ink.p('M-13 0 L-20 -15 -39 -33 -59 -50 -53 -65 -34 -53 '
              'Q-25 -48 -20 -55 Q-17 -61 -18 -84 '
              'L-35 -85 -58 -86 -59 -99 -32 -103 -12 -96 '
              'L-8 -129 -9 -154 4 -158 7 -147 11 -148 12 -128 12 -102 '
              'Q13 -93 16 -85 L18 -96 19 -83 '
              'Q26 -76 22 -66 L18 -50 16 0Z', P_SKIN)
        ink.p('M-59 -50 L-53 -65 -34 -53 Q-25 -48 -20 -55 '
              'L-22 -34 -13 -9 -13 0 -20 -15 -39 -33Z', P_SHADE)
        ink.p('M-13 0 L-20 -15 -39 -33 -59 -50 -53 -65 -34 -53 '
              'Q-25 -48 -20 -55 Q-17 -61 -18 -84 '
              'L-35 -85 -58 -86 -59 -99 -32 -103 -12 -96 '
              'L-8 -129 -9 -154 4 -158 7 -147 11 -148 12 -128 12 -102 '
              'Q13 -93 16 -85 L18 -96 19 -83 '
              'Q26 -76 22 -66 L18 -50 16 0', None, 2.5, K)
        ink.p('M-7 -146 L7 -147 M-8 -129 L9 -130 12 -103 '
              'M-12 -96 L-17 -89 -18 -84', None, 1.8, K)
    finally:
        ink.pop()


def held_435_454(ink):
    """Shared broad held view: three visible long fingers, unresolved pinch.

    No thumb, hidden fourth digit, contact loop, prop, or forearm is invented.
    The upper-left closure between visible regions is fill-only under the
    caption. Exposing that closure in a new crop requires source review.
    """
    ink.push(s=1/200)
    try:
        ink.p('M0 -19 Q-31 -31 -60 -46 '
              'L-116 -57 -188 -51 -195 -38 -188 -27 '
              'Q-169 -29 -147 -34 Q-122 -40 -96 -35 '
              'Q-142 -36 -183 -21 L-187 -9 -181 0 '
              'Q-145 -5 -96 -11 Q-133 -9 -171 12 '
              'L-170 29 -162 33 Q-135 23 -122 21 '
              'Q-103 18 -77 21 Q-43 22 -8 16 L0 18Z', P_SKIN)
        # Only visible outer boundaries are inked. The omitted upper interval
        # is hidden in the source, so it carries no asserted thumb/pinch shape.
        ink.p('M-188 -51 L-195 -38 -188 -27 '
              'Q-169 -29 -147 -34 Q-122 -40 -96 -35 '
              'Q-142 -36 -183 -21 L-187 -9 -181 0 '
              'Q-145 -5 -96 -11 Q-133 -9 -171 12 '
              'L-170 29 -162 33 Q-135 23 -122 21 '
              'Q-103 18 -77 21 Q-43 22 -8 16 L0 18 '
              'M-60 -46 Q-31 -31 0 -19', None, 3.6, K)
    finally:
        ink.pop()
