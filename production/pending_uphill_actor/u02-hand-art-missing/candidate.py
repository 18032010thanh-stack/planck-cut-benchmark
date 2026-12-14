"""Four brief source-observed U02 views missing from the five-key candidate.

Companion artwork only: the existing five functions remain unchanged. Pass the
existing ink module while a recording context or meshink.Cel owns ink.paint.
Only push/p/path/pop commands are issued; no surface, scene, prop, frame lookup,
interpolation, automatic contact, actor integration, or animation is created.

One normalized unit is 200 authored drawing units, +X right and +Y down. Each
origin is the midpoint of the visible cuff junction, not an inferred hidden
joint. Place and uniformly scale outside the function. The source projection
is authored explicitly; no rotated existing hand is claimed as a new view.
"""

STATUS = 'CANDIDATE_VECTOR_PATHS_NOT_RENDERED_OR_INTEGRATED'
SOURCE_FRAMES = (29, 31, 41, 48)

# Local drawing guides, not metre-space anchors or proved surface contacts.
LANDMARKS = {
    'over_knob_29': {
        'wrist': (0, 0), 'cuff_edge': ((-.115, -.305), (.12, .30)),
        'visible_finger_ends': ((-.485, .595), (-.33, .595), (.025, .445)),
        'visible_open_region': (-.21, .23), 'exact_contact': None,
    },
    'folded_31': {
        'wrist': (0, 0), 'cuff_edge': ((-.095, -.21), (.095, .21)),
        'visible_short_finger_ends': ((-.765, -.035), (-.71, .25),
                                      (-.655, .43), (-.52, .595)),
        'exact_contact': None,
    },
    'edge_down_41': {
        'wrist': (0, 0), 'cuff_edge': ((-.055, -.295), (.055, .295)),
        'visible_descending_ends': ((-.43, .36), (.0, .515)),
        'open_region_below_hand': (-.20, .33), 'exact_contact': None,
    },
    'cuff_curl_48': {
        'wrist': (0, 0), 'cuff_edge': ((.155, -.365), (-.16, .365)),
        'visible_upper_tip': (-.37, .195),
        'visible_lower_tip': (-.35, .36),
        'visible_open_region': (-.20, .10), 'exact_contact': None,
        'occlusion': 'Cuff hides the joining anatomy; two visible pieces only',
    },
}


def over_knob_29(ink):
    """F29-30: top-down curl, two hanging contours and an open knob aperture."""
    ink.push(s=1/200)
    try:
        ink.p('M-23 -61 Q-67 -41 -101 -24 Q-120 -14 -128 12 '
              'L-139 38 -142 53 -136 80 Q-121 104 -97 119 L-87 115 '
              'Q-113 91 -122 72 Q-130 55 -124 37 L-113 17 '
              'Q-121 51 -111 79 L-81 117 -66 119 -43 103 -31 87 '
              'Q-48 67 -63 51 L-71 35 Q-71 24 -63 20 L-38 18 '
              'Q-27 19 -22 30 L-17 57 -21 71 5 89 24 60 '
              'Q31 41 17 0 L3 -37Z', ink.SK, 6.5, ink.K)
        ink.p('M-128 12 Q-117 -5 -101 -21 L-110 8 -125 40 '
              'Q-132 58 -123 78 Q-112 101 -96 116 L-106 111 '
              'Q-130 89 -137 65 Q-141 44 -128 12Z', ink.SH)
        ink.p('M-111 20 Q-115 49 -104 73 L-77 108 -65 113 '
              'L-84 81 Q-101 56 -96 28Z', ink.SH)
    finally:
        ink.pop()


def folded_31(ink):
    """F31-32: compact short fingers at left/down; prior-position trail omitted."""
    ink.push(s=1/200)
    try:
        ink.p('M-19 -42 L-81 -42 Q-117 -36 -154 -20 L-153 7 '
              'Q-133 4 -108 -5 Q-111 2 -135 11 L-151 19 -150 34 -142 50 '
              'L-129 46 -103 28 Q-103 37 -111 42 L-144 63 -131 86 -118 88 '
              'L-85 60 Q-84 65 -91 72 L-117 98 -104 119 -46 78 '
              'Q-38 75 -29 79 L-60 104 -39 115 -12 73 19 42Z', ink.SK, 6.5, ink.K)
        ink.p('M-148 -17 Q-114 -32 -84 -36 L-66 -22 -108 -19 '
              'L-149 1Z', ink.SH)
        ink.p('M-146 23 L-123 15 -99 6 Q-77 9 -63 24 '
              'L-87 49 -114 70 -128 81 -137 64 -106 44 '
              'Q-95 33 -91 24 L-130 40 -141 44Z', ink.SH)
        ink.p('M-110 98 L-77 70 Q-51 60 -33 65 L-42 73 '
              'Q-55 77 -67 89 L-103 112Z', ink.SH)
    finally:
        ink.pop()


def edge_down_41(ink):
    """F41-42: narrow edge projection with two visible descending contours."""
    ink.push(s=1/200)
    try:
        ink.p('M-11 -59 Q-45 -47 -63 -31 L-73 -4 '
              'Q-81 27 -86 42 L-98 55 -91 70 -81 74 Q-65 69 -53 55 '
              'L-45 8 Q-43 1 -38 9 L-18 101 12 106 15 99 11 59 '
              'Q0 17 -11 -59Z', ink.SK, 6.5, ink.K)
        ink.p('M-63 -31 L-72 5 Q-80 34 -86 46 L-93 56 -86 66 '
              'Q-73 60 -64 48 L-56 10Z', ink.SH)
        ink.p('M-38 9 L-18 101 8 103 L1 96 -10 67 -23 20Z', ink.SH)
    finally:
        ink.pop()


def cuff_curl_48(ink):
    """F48-49: visible upper arch and lower finger beside the large opaque cuff.

    The cuff occludes their connection in the source. Keep these two visible
    pieces; do not add a complete back-hand, hidden fingers, sleeve, or prop.
    """
    ink.push(s=1/200)
    try:
        ink.p('M31 -73 Q-11 -77 -49 -52 L-81 -34 Q-91 -27 -91 -16 '
              'L-92 9 -87 39 -61 39 L-60 1 Q-61 -13 -51 -14 '
              'Q-41 -13 -33 5 L-23 23Z', ink.SK, 6.5, ink.K)
        ink.p('M-67 50 Q-48 48 -30 40 L-32 73 -71 72Z', ink.SK, 6.5, ink.K)
        ink.p('M-82 -30 Q-59 -46 -35 -52 L-46 -39 -72 -19 '
              'Q-81 -7 -78 15 L-75 34 -84 35 -88 10 -87 -15Z', ink.SH)
        ink.p('M-66 54 L-34 47 -35 58 -67 65Z', ink.SH)
    finally:
        ink.pop()
