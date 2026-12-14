"""Two authored U14 wheel-hand views; recording commands only.

Call with the existing ink module while its native path recorder owns paint.
One local unit = 200 drawing units. Origin is the visible wrist/forearm join;
+X screen right, +Y screen down. The oblique view is already drawn. Place and
uniformly scale outside these functions; no anatomical mirroring is implied.

No wheel, forearm, actor, scene, frame lookup, motion or raster surface is made.
Wrist connection cuts are fill-only. The far thumb termination is partly hidden
by the near hand/rim in the reference and must remain occluded in later staging.
The paths do not establish physical contact or the final native depth ordering.
"""

STATUS = 'CANDIDATE_VECTOR_PATHS_NOT_RENDERED_OR_INTEGRATED'
SOURCE_FRAMES = (246, 265)

# Exact existing girl skin/shadow and face-contour palette; no new color system.
G_SKIN, G_SHADE, G_LINE = 'f2c9ba', 'eeb09b', '634035'

# Normalized drawing guides only, not metre-space control anchors.
LANDMARKS = {
    'near_wrap_246_265': {
        'wrist': (0, 0), 'wrist_edge': ((-.04, .04), (.06, -.02)),
        'palm': (-.1575, -.0775), 'rim_region': (-.155, .0025),
        'visible_hook_tips': ((-.19, .115), (-.13, .115)),
        'contact_status': 'Projected rim wrap observed; depth/contact unresolved',
    },
    'far_wrap_246_265': {
        'wrist': (0, 0), 'wrist_edge': ((-.035, .03), (.05, -.015)),
        'palm': (-.155, -.1475), 'rim_region': (-.1325, -.135),
        'outer_finger_tip': (-.21, 0),
        'contact_status': 'Narrow upper-rim wrap; thumb termination partly occluded',
    },
}


def near_wrap_246_265(ink):
    """Broader near hand: long staggered hooks over the sloping upper rim."""
    ink.push(s=1/200)
    try:
        contour = (
            'M12 -4 Q-1 -26 -13 -35 Q-28 -43 -44 -43 '
            'Q-50 -46 -57 -41 Q-68 -35 -73 -26 '
            'L-79 -16 Q-80 -11 -75 -9 Q-68 -7 -63 -17 '
            'L-59 -23 Q-53 -29 -45 -29 '
            'Q-52 -24 -55 -15 Q-60 -3 -55 6 '
            'L-49 18 Q-43 28 -38 23 Q-35 21 -38 15 '
            'L-43 5 Q-44 0 -40 -6 L-35 -13 '
            'Q-35 -3 -40 4 Q-43 10 -38 18 '
            'L-34 23 Q-30 28 -26 23 L-27 17 '
            'Q-32 10 -31 5 L-26 -1 Q-18 -3 -10 0 L-8 8')
        ink.p(contour+'Z', G_SKIN)
        # Thin underside shade; the wheel itself is never painted into the hand.
        ink.p('M-76 -10 Q-68 -6 -62 -14 L-60 -20 '
              'Q-61 -10 -56 -2 L-50 8 -45 19 -40 23 '
              'Q-43 27 -49 18 L-55 6 Q-60 -3 -55 -15 '
              'L-59 -23 -63 -17 Q-68 -7 -75 -9Z', G_SHADE)
        ink.p(contour, None, 1.8, G_LINE)  # No stroke across the wrist cut.
        # Separate hooked fingers, with a small opposed segment at the left rim.
        ink.p('M-45 -29 Q-36 -30 -18 -28 '
              'M-35 -13 Q-31 -18 -23 -17 L-10 -15 '
              'M-62 -10 Q-58 -5 -53 -3', None, 1.5, G_LINE)
    finally:
        ink.pop()


def far_wrap_246_265(ink):
    """Narrow far hand: upright outer curls and short opposed thumb segment."""
    ink.push(s=1/200)
    try:
        contour = (
            'M10 -3 Q-8 -12 -20 -22 L-28 -30 '
            'Q-31 -33 -31 -39 Q-27 -44 -14 -44 L-5 -45 '
            'Q-14 -55 -28 -57 L-39 -58 Q-47 -58 -50 -48 '
            'L-54 -39 Q-58 -32 -58 -22 L-57 -12 -46 0 '
            'Q-42 3 -39 -1 Q-37 -3 -40 -9 L-45 -18 '
            'Q-47 -25 -45 -31 L-41 -39 '
            'Q-43 -27 -39 -16 Q-35 -9 -31 -13 '
            'Q-29 -16 -33 -21 L-35 -28 Q-35 -33 -32 -37 '
            'L-30 -23 Q-28 -17 -22 -15 L-7 6')
        ink.p(contour+'Z', G_SKIN)
        ink.p('M-55 -37 Q-59 -25 -55 -15 L-45 -3 '
              'Q-42 1 -40 -2 L-45 -12 Q-52 -21 -49 -34Z', G_SHADE)
        ink.p('M-31 -28 Q-27 -25 -20 -20 L-9 -14 '
              'Q-7 -10 -12 -10 Q-22 -14 -31 -20Z', G_SKIN)
        ink.p(contour, None, 1.7, G_LINE)  # Wrist closure remains unoutlined.
        ink.p('M-39 -56 Q-47 -44 -44 -34 '
              'M-30 -54 Q-39 -42 -35 -28 '
              'M-31 -28 Q-27 -25 -20 -20 L-9 -14', None, 1.4, G_LINE)
    finally:
        ink.pop()
