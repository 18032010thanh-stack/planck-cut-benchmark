"""Independent native 2D passenger study, not attached to the Uphill scene.

Observed source: F100 and F320 of Driving Manual Uphill (24 fps). Pass the
existing ink recorder. Origin is neck base, +X screen right, +Y screen down;
1 unit = 200 authored drawing units. Apply placement and camera roll outside
these functions. Literal paths are authored drawings, not sampled video pixels.
No automatic expression sequence, blink, mouth loop, or timeline integration.
"""

STATUS = 'CANDIDATE_UNRENDERED'
STATES = ('stern_100', 'listen_320')
K = '0d0908'
SKIN, SHADE, LIGHT = 'c78f82', 'ae766d', 'd69e90'
HAIR, HAIR_LIGHT = '696159', '80756b'
GREEN, GREEN_SHADE = '294b1e', '213a18'


def passenger_head(ink, state='stern_100'):
    """Gray-haired older passenger; the Dream House guest is a different person.

    stern_100 is a near-frontal face; listen_320 is a distinct three-quarter
    silhouette. The large source shot roll is a later staging transform.
    """
    if state not in STATES:
        raise ValueError(state)
    ink.push(s=1/200)
    try:
        p = ink.p
        p('M-30 -31 L28 -31 29 4 6 19 -35 8Z', SKIN, 4.7, K)
        p('M4 -29 L28 -31 29 4 6 19 -3 6Z', SHADE)
        if state == 'stern_100':
            p('M-74 -143 L-69 -192 12 -205 73 -192 86 -111 65 -59 39 -22 7 -10 -39 -25 -68 -57Z', HAIR, 6.2, K)
            p('M-57 -180 L9 -190 63 -178 73 -127 52 -123 42 -154 5 -168 -53 -162Z', HAIR_LIGHT)
            p('M-63 -158 Q-18 -174 34 -154 L46 -128 65 -125 73 -83 55 -42 26 -20 3 -13 -36 -24 -67 -52 -80 -94Z', SKIN, 5.1, K)
            p('M36 -147 L46 -128 65 -125 73 -83 55 -42 26 -20 3 -13 -7 -28 16 -47 24 -89Z', SHADE)
            p('M-66 -126 Q-92 -138 -92 -115 L-84 -93 -70 -96Z', SKIN, 4.0, K)
            p('M-82 -120 L-85 -111 -77 -104', None, 1.7, SHADE)
            p('M-59 -134 Q-40 -140 -16 -124 L-10 -117 -22 -119 -51 -130Z', K)
            p('M12 -120 Q31 -126 55 -108 L59 -101 44 -103 13 -113Z', K)
            p('M-57 -121 Q-35 -119 -17 -108 Q-17 -96 -31 -95 Q-50 -99 -57 -113Z', K)
            p('M12 -106 Q34 -102 52 -88 Q47 -76 33 -79 Q18 -85 12 -99Z', K)
            p('M-7 -106 L-15 -81 -4 -77 4 -79', None, 2.0, K)
            p('M-18 -72 Q-7 -65 9 -66', None, 1.9, K)
            # Visible tense teeth, not a generic smiling or speech-cycle mouth.
            p('M-49 -64 Q-26 -76 -1 -64 L29 -46 Q36 -36 29 -28 L18 -26 -22 -43 -48 -56Z', '4b3b32', 3.5, K)
            p('M-44 -62 Q-25 -69 -7 -61 L24 -43 26 -34 -17 -49 -39 -59Z', 'fff9ef', 2.0, K)
            p('M-37 -64 L-22 -51 M-21 -57 L17 -41', None, 1.2, 'c6c0b4')
            p('M-60 -79 Q-62 -69 -57 -61 M29 -47 L34 -37 M-21 -34 L4 -23', None, 1.7, SHADE)
            p('M-50 -143 Q-35 -147 -18 -140', None, 2.8, LIGHT)
        else:
            # Separate hairline, far cheek and near ear for the turned view.
            p('M-61 -158 L-62 -196 30 -207 81 -187 94 -92 64 -60 26 -36 -20 -47 -62 -87Z', HAIR, 6.2, K)
            p('M-46 -181 L26 -192 70 -176 80 -103 62 -92 39 -152 -15 -166Z', HAIR_LIGHT)
            p('M-58 -163 L-17 -167 -5 -146 20 -145 38 -115 49 -86 30 -51 6 -29 -31 -20 -72 -36 -92 -61 -83 -85 -70 -108Z', SKIN, 5.0, K)
            p('M13 -145 L20 -145 38 -115 49 -86 30 -51 6 -29 -31 -20 -45 -30 -15 -48 3 -82Z', SHADE)
            p('M38 -84 Q64 -97 64 -77 Q61 -57 36 -53 L27 -63Z', SKIN, 4.0, K)
            p('M44 -78 L53 -81 48 -67 39 -65', None, 1.7, SHADE)
            p('M-72 -135 L-57 -128 -43 -118 -45 -111 -64 -121 -77 -129Z', K)
            p('M-18 -123 Q9 -117 30 -95 L30 -89 Q5 -105 -18 -114Z', K)
            p('M-73 -119 L-58 -113 -52 -101 -64 -98 -75 -105Z', K)
            p('M-18 -103 Q5 -96 20 -79 Q13 -68 -3 -75 L-12 -86 -21 -89Z', K)
            p('M-58 -100 L-70 -81 -62 -76 -54 -78', None, 2.1, K)
            p('M-70 -67 Q-54 -76 -37 -64 L-10 -47 Q-8 -33 -24 -28 Q-48 -30 -71 -49Z', '671b13', 3.6, K)
            p('M-67 -65 Q-54 -69 -42 -62 L-15 -46 -18 -38 Q-45 -40 -66 -56Z', 'fff9ee', 2.0, K)
            p('M-58 -42 Q-43 -45 -25 -35 L-28 -30 Q-44 -31 -58 -42Z', 'b63a22')
            p('M-26 -22 Q-7 -24 12 -35 M-79 -68 L-82 -59', None, 1.7, SHADE)
    finally:
        ink.pop()


def passenger_outfit(ink, *, part='torso'):
    """Dark green short-sleeve polo; sleeves remain separate poseable pieces."""
    if part not in ('torso', 'sleeve'):
        raise ValueError(part)
    ink.push(s=1/200)
    try:
        p = ink.p
        if part == 'sleeve':
            p('M-40 -8 Q-4 -24 34 -5 L40 65 Q14 87 -34 76 L-45 29Z', GREEN, 5.0, K)
            p('M21 8 L35 1 40 65 Q14 87 -34 76 L-35 67 18 62Z', GREEN_SHADE)
            p('M-34 75 Q7 62 40 66', None, 4.0, K)
            return
        p('M-34 1 L-81 10 -100 37 -90 112 -66 169 Q-9 193 70 169 L89 115 91 37 66 11 29 2Z', GREEN, 6.0, K)
        p('M53 19 L85 36 81 111 62 164 29 174 36 127 48 102Z', GREEN_SHADE)
        p('M-34 -1 L-10 19 -35 45 -59 28 -67 31 -66 16Z', GREEN, 6.0, K)
        p('M4 19 L29 1 57 18 54 42 23 38 -4 52Z', GREEN, 6.0, K)
        p('M-8 24 L-16 69', None, 4.5, K)
        p('M-46 104 Q-33 114 -17 110 M31 108 L22 137', None, 3.0, '192c13')
    finally:
        ink.pop()
