"""Unrendered native 2D identity studies; no scene, timeline, or release writes.

Pass the existing `ink` module while a stage.meshink.Cel owns ink.paint. Public
functions use normalized coordinates: 1 unit = 200 authored drawing units.
Head and torso origin is the neck base; +X is screen right, +Y is screen down.
Sleeve origin is its shoulder and its axis is +Y. Scale uniformly outside these
functions. `ink.push(screen_x, screen_y, roll, head_reference_width)` supplies
placement. No automatic expression, blink, speech, breathing, or frame dispatch.

Observed source: Uphill F214/231/428/454 (pickup), F246/265 (girl), 24 FPS.
These are authored paths, not sampled/traced pixels. Colors are opaque six-digit
hex values because the current meshink recorder ignores alpha-filled paths.
"""

STATUS = 'CANDIDATE_UNRENDERED'
PICKUP_STATES = ('window_214', 'reply_454')
GIRL_STATES = ('speaking_246', 'questioning_265')

# Drawing guides only: no inferred world positions or anatomical approvals.
LANDMARKS = {
    'pickup': {'neck': (0, 0), 'shoulders': ((-.40, .105), (.41, .105)),
               'glasses_bridge': (-.115, -.465)},
    'girl': {'neck': (0, 0), 'shoulders': ((-.30, .105), (.31, .13))},
    'sleeve': {'shoulder': (0, 0), 'axis': (0, 1)},
    'held_glasses': {'grip': (0, 0)},
}

K = '100c0b'
P_SKIN, P_SHADE = 'c68b54', 'a7683f'
G_SKIN, G_SHADE = 'f2c9ba', 'eeb09b'


def pickup_head(ink, state='window_214', *, soot=False, uncovered=False):
    """Tan face/backward cap. Glasses are ALWAYS a separate accessory.

    `uncovered=True` is the observed F454 soot/squint profile. There is no
    invented clean uncovered-eye profile. F231 is a nearby low-mouth exposure,
    not a third facial preset. Its exact hold timing remains for film review.
    """
    if state not in PICKUP_STATES:
        raise ValueError(state)
    if uncovered and (not soot or state != 'reply_454'):
        raise ValueError('The only observed uncovered profile is soot reply_454')
    ink.push(s=1/200)
    try:
        p = ink.p
        p('M-23 -28 L44 -27 42 9 9 24 -27 6Z', P_SKIN, 4.5, K)
        p('M7 -23 L44 -27 42 9 9 24Z', P_SHADE)
        p('M-78 -138 L73 -132 76 -76 61 -35 Q45 -13 7 -15 L-50 -30 Q-71 -36 -77 -65Z', P_SKIN, 5.2, K)
        p('M63 -103 Q93 -121 94 -88 L87 -61 67 -59Z', P_SKIN, 3.8, K)
        p('M80 -96 Q87 -102 85 -78', None, 1.7, P_SHADE)
        p('M49 -123 L73 -132 76 -76 61 -35 Q42 -20 7 -19 L32 -38 43 -78Z', P_SHADE)
        if soot:
            p('M-74 -132 L-54 -139 -36 -124 -13 -133 10 -117 35 -124 65 -111 67 -87 47 -84 28 -99 9 -88 -16 -98 -35 -91 -60 -102 -76 -99Z', '251812')
            p('M-72 -81 L-52 -83 -36 -70 -19 -79 4 -67 23 -75 54 -60 45 -40 27 -43 9 -30 -18 -35 -36 -29 -59 -42 -72 -53Z', '211710')
            p('M-69 -65 L-56 -50 -64 -35 -53 -31 -46 -46 -37 -41 -39 -56 -25 -54 -28 -64 -46 -62 -57 -76Z', '4a2d1b')
            p('M35 -114 L48 -108 43 -97 59 -91 62 -78 50 -75 34 -86 22 -83 20 -100Z', '613b23')
        if uncovered:
            # F454: bold lowered brow/lid masses, surrounded by a visible skin
            # band. Do not turn the hidden eyes into a clean generic male face.
            p('M-77 -102 L-42 -93 -31 -85 -13 -88 36 -75 66 -73 61 -57 28 -60 8 -72 -14 -73 -22 -62 -41 -67 -48 -80 -71 -83Z', P_SKIN)
            p('M-73 -99 L-47 -94 -36 -88 -38 -82 -58 -85 -75 -91Z', K)
            p('M-73 -87 Q-60 -78 -44 -80 Q-44 -67 -57 -67 Q-69 -69 -73 -77Z', K)
            p('M-20 -88 L3 -86 41 -76 49 -69 42 -66 10 -72 -17 -76Z', K)
            p('M-19 -76 Q3 -70 34 -67 Q36 -51 13 -52 Q-3 -55 -11 -63Z', K)
            p('M-7 -49 Q10 -45 25 -45', None, 1.9, K)
        p('M-46 -74 Q-52 -60 -39 -59 L-30 -57', None, 1.8, K)
        if state == 'window_214':
            p('M-54 -49 Q-40 -37 -19 -44', None, 2.8, K)
            p('M-52 -43 Q-49 -30 -38 -34 Q-45 -39 -52 -43Z', K)
            p('M-52 -55 Q-49 -47 -42 -46', None, 1.6, K)
        else:
            p('M-62 -47 Q-35 -36 -6 -36 Q3 -22 -23 -23 Q-51 -25 -62 -47Z', '24100d', 2.7, K)
            p('M-57 -44 Q-35 -35 -11 -35 L-16 -31 Q-39 -31 -54 -38Z', 'fffaf2')
            p('M-49 -29 Q-29 -32 -13 -27 Q-27 -23 -49 -29Z', 'b94739')
        # Pale backward cap, dark adjustment opening, small rear peak.
        p('M80 -125 L110 -100 119 -88 90 -94Z', 'd6d6d4', 4.5, K)
        p('M-94 -126 Q-96 -183 -69 -208 Q-51 -225 -13 -224 Q44 -223 83 -189 Q109 -160 100 -119 L93 -106Z', 'd7d7d5', 6.5, K)
        p('M-88 -132 Q-87 -181 -64 -202 Q-48 -217 -20 -218 L-28 -189 -49 -162Z', 'dededc')
        p('M-72 -159 Q-64 -182 -43 -179 Q-8 -173 23 -154 Q42 -141 36 -126 L-72 -159Z', '211610', 4.5, K)
        if soot:
            p('M-91 -136 L-80 -143 -72 -132 -64 -139 -49 -127 -39 -132 -28 -119 -13 -122 -3 -112 14 -112 27 -102 12 -105 -9 -108 -30 -115 -50 -119 -70 -128 -94 -128Z', '64645d')
            p('M-83 -135 L-76 -130 -66 -134 -57 -123 -43 -125 -33 -116 -24 -119 -14 -112 -32 -113 -52 -120 -69 -123Z', '373831')
    finally:
        ink.pop()


def pickup_glasses(ink, *, soot=False, view='worn'):
    """Separable accessory: neck-origin worn view, or grip-origin F454 view.

    Later staging must draw it once, at the head OR at the observed outer-hand
    contact. `held_454` is a separately authored projection of the same white
    frame and open temples; rotating the worn front view is insufficient.
    """
    if view not in ('worn', 'held_454'):
        raise ValueError(view)
    ink.push(s=1/200)
    try:
        p = ink.p
        if view == 'held_454':
            # Grip origin lies on the near temple, just above its lens hinge.
            # Sparse opaque grime leaves the rest of each lens visually open.
            p('M0 0 L8 -91 Q9 -106 5 -114 Q-1 -107 -1 -91 L-7 6', None, 5.2, 'eeeeea')
            p('M-88 55 L-78 -15 Q-75 -36 -65 -43 Q-60 -42 -63 -35 L-72 -10 -78 48', None, 5.1, 'deded7')
            p('M-90 45 Q-74 52 -49 50 L-34 57 Q-19 54 -2 41 L1 59 Q-8 77 -29 78 L-38 65 Q-62 77 -92 60Z', None, 5.3, 'f2f0e9')
            p('M-89 57 Q-67 70 -41 62 M-30 72 Q-13 73 -3 60', None, 2.0, 'a8aaa4')
            if soot:
                p('M-86 56 L-74 60 -64 62 -71 65 -86 61Z', '8a8880')
                p('M-27 65 L-17 61 -8 58 -13 67 -26 70Z', '74756c')
            return
        lens = '77756d' if soot else '84604a'
        p('M64 -99 L86 -105 89 -98 69 -88Z', 'efefe9')
        p('M-85 -112 Q-73 -114 -37 -100 L-29 -85 Q-37 -66 -52 -70 Q-76 -77 -85 -100Z', lens, 6, 'f1f1eb')
        p('M-24 -95 Q8 -94 63 -76 L66 -61 Q53 -47 31 -52 L-8 -64 Q-23 -71 -24 -95Z', lens, 6.5, 'f1f1eb')
        if soot:
            p('M-78 -104 L-64 -107 -54 -95 -39 -94 -37 -85 -49 -78 -68 -84Z', '41433c')
            p('M-17 -86 L4 -88 18 -75 37 -78 54 -67 50 -59 29 -61 11 -70 -2 -68Z', '46463e')
            p('M-75 -99 L-71 -87 -65 -83 -64 -92Z M30 -72 L39 -65 43 -70 35 -77Z', 'b3b4aa')
        p('M-32 -93 Q-28 -99 -19 -90 M64 -78 L86 -91', None, 6.3, 'f1f1eb')
    finally:
        ink.pop()


def pickup_outfit(ink, *, part='torso', soot=False):
    """Yellow/green jersey or one shoulder-origin short sleeve; no arm/hand."""
    if part not in ('torso', 'sleeve'):
        raise ValueError(part)
    ink.push(s=1/200)
    try:
        p = ink.p
        if part == 'sleeve':
            p('M-38 -8 Q0 -20 37 -4 L35 73 Q6 89 -33 75Z', 'f2f600', 4.8, K)
            p('M-34 62 Q4 74 36 62 L35 77 Q3 91 -33 78Z', '078b29', 2.0, K)
            if soot:
                p('M-32 10 L-17 4 -10 20 8 17 18 34 32 31 31 61 12 66 -3 57 -22 61 -31 42Z', '243010')
            return
        p('M-27 3 L-80 18 -96 61 -79 150 Q-17 178 70 153 L88 62 82 20 31 4Z', 'f1f900', 5.0, K)
        p('M-69 30 L-83 58 -71 141 -49 146 -54 87Z', 'e0e812')
        p('M-22 2 L4 21 -16 48 -41 27 -50 33 -39 10Z', '048826', 3.6, K)
        p('M7 21 L30 4 51 16 22 48Z', '078d2a', 3.6, K)
        p('M4 24 L8 65', None, 2, '3b651a')
        # Only the visible color blocks of the small chest badge; no invented
        # lettering or a false claim that its fine emblem detail is resolved.
        ink.el(4, 64, 14, 17, 'eee8b4', 1.5, '5c8e3f')
        p('M-5 51 L13 54 14 67 4 78 -5 69Z', '496b94')
        p('M0 51 L5 52 5 59 12 60 11 64 5 64 4 73 0 70 0 64 -5 64 -5 60 0 59Z', 'f6f3d9')
        if soot:
            p('M-36 18 L-19 36 -9 32 3 51 20 43 30 61 48 56 64 77 73 99 61 119 65 147 41 155 27 135 10 147 -6 130 -24 141 -37 115 -52 104 -44 82 -57 62 -46 49Z', '20260d')
            p('M-68 49 L-55 38 -46 58 -37 54 -29 78 -37 104 -25 118 -35 135 -53 126 -66 137 -73 119 -62 98 -73 77Z', '6e7314')
            p('M20 101 L34 94 42 110 55 106 58 121 47 126 33 117 22 124Z', 'b9bf18')
            p('M-4 57 L8 59 12 66 4 73 -4 68Z', '75796a')
    finally:
        ink.pop()


def _girl_eye(ink, *, far, questioning):
    """Independent anime eye drawing; never calls ink.eye/face/prof."""
    p = ink.p
    p('M-19 -11 Q0 -19 20 -10 L19 13 Q0 22 -18 12Z', 'fffdfa', 1.3, '5b3d32')
    ink.el(-5, 1, 10.5, 15, '3b7287')
    p('M-13 6 Q-3 16 4 6 L2 13 Q-6 20 -13 11Z', '77bad0')
    ink.el(-5, -2, 5.5, 10, '244b5c')
    ink.el(-9, -7, 4.2, 6, 'f8ffff')
    ink.el(1, 8, 2.1, 3, 'c9f1ef')
    p('M-24 -16 Q-4 -24 23 -13 L24 -8 Q1 -15 -18 -9 L-27 -11Z', '30201c')
    if questioning:
        p('M-24 -34 L19 -24 19 -20 -22 -29Z' if far else 'M-24 -25 L23 -35 24 -31 -23 -21Z', '6c4938')
    else:
        p('M-22 -29 Q-4 -34 20 -29', None, 2.7, '795440')


def girl_head(ink, state='speaking_246'):
    """Independent layered-hair, small-face, large-blue-eye three-quarter view."""
    if state not in GIRL_STATES:
        raise ValueError(state)
    questioning = state == 'questioning_265'
    ink.push(s=1/200)
    try:
        p = ink.p
        p('M-100 -119 Q-112 -184 -76 -216 Q-48 -240 3 -240 Q66 -241 93 -187 L106 -135 120 -121 104 -121 109 -72 91 -91 92 -35 76 -53 70 -7 54 -26 45 -9 23 -32 -57 -57 -101 -83Z', '71503a', 3.3, '4d3227')
        p('M48 -202 Q88 -162 88 -103 L72 -87 78 -46 59 -65 60 -30 40 -46 25 -70Z', '8c6549')
        p('M-22 -31 L29 -37 31 2 6 20 -24 5Z', G_SKIN, 2.5, '654037')
        p('M9 -31 L29 -37 31 2 6 20 9 -4Z', G_SHADE)
        p('M-70 -169 Q-26 -181 44 -150 L65 -100 Q61 -56 22 -27 Q-10 -7 -39 -29 Q-78 -47 -83 -86Z', G_SKIN, 2.8, '634035')
        p('M47 -142 L65 -100 Q61 -56 22 -27 L6 -25 28 -45 42 -73Z', G_SHADE)
        p('M57 -91 Q76 -107 77 -91 Q75 -74 59 -71Z', G_SKIN, 2.2, '674237')
        p('M64 -89 L69 -92 66 -81', None, 1.3, 'b46e61')
        ink.push(-65, -102, .06, .64, .90)
        _girl_eye(ink, far=True, questioning=questioning)
        ink.pop()
        ink.push(-11, -86, .08, 1, 1)
        _girl_eye(ink, far=False, questioning=questioning)
        ink.pop()
        p('M-57 -65 Q-60 -61 -57 -59', None, 1.8, '744a3b')
        if questioning:
            p('M-61 -48 Q-39 -43 -14 -43 Q-10 -24 -34 -23 Q-52 -25 -61 -48Z', '6d302b', 1.8, '673b32')
            p('M-56 -46 Q-37 -42 -18 -42 L-23 -39 -48 -41Z', 'fff5e8')
            p('M-49 -28 Q-36 -38 -17 -30 Q-31 -21 -49 -28Z', 'e89992')
            for x in (-75, -70, -65):
                ink.line((x, -69), (x-3, -64), .8, 'd68f88')
            for x in (-24, -19, -14, -9, -4):
                ink.line((x, -58), (x-5, -53), .8, 'd68f88')
        else:
            p('M-57 -48 Q-37 -42 -17 -42 Q-12 -27 -33 -26 Q-48 -28 -57 -48Z', '69312e', 1.8, '673b32')
            p('M-53 -46 Q-36 -42 -21 -42 L-25 -39 -46 -42Z', 'fff5e8')
            p('M-46 -30 Q-33 -37 -19 -30 Q-31 -24 -46 -30Z', 'e99b97')
        # Crown/fringe and both side locks are new contours, not male-head
        # rescaling. Sparse authored highlights preserve the source hair tiers.
        p('M-99 -139 Q-106 -192 -75 -216 Q-53 -235 -30 -237 L-55 -265 -13 -244 Q12 -253 54 -230 Q88 -209 98 -166 L102 -121 80 -139 89 -94 66 -116 63 -153 47 -172 51 -131 31 -143 13 -181 Q9 -158 25 -132 L3 -147 -20 -179 Q-37 -159 -23 -136 L-42 -150 -57 -174 -73 -142 -80 -111 -101 -89 -91 -119Z', 'b69476', 2.7, '65432f')
        p('M-59 -193 Q-66 -160 -45 -132 L-23 -116 Q-40 -146 -31 -183 L-41 -209Z', '715039', 2.0, '65432f')
        p('M40 -195 Q51 -155 70 -119 L88 -79 Q61 -90 43 -119 L29 -153Z', '9e7958', 2.4, '65432f')
        p('M-92 -188 Q-66 -186 -43 -178 L-50 -175 -91 -184Z M-27 -184 Q6 -182 47 -161 L61 -164 81 -137 60 -151 46 -153 4 -173Z', 'eee0c9')
        p('M17 -237 Q43 -234 65 -219 L37 -231Z', 'cdb69b')
        p('M76 -212 Q96 -193 103 -157 M81 -83 L73 -44 M50 -82 L48 -42', None, 1.8, '5f402e')
    finally:
        ink.pop()


def girl_outfit(ink, *, part='torso'):
    """Pale blouse/dark pointed collar and visible maroon waist, or one sleeve.

    No arms, legs, wheel hands, or male body scaling are hidden in this function.
    """
    if part not in ('torso', 'sleeve'):
        raise ValueError(part)
    ink.push(s=1/200)
    try:
        p = ink.p
        if part == 'sleeve':
            p('M-29 -7 Q-2 -20 30 -3 Q37 18 29 47 L28 65 Q4 78 -29 63 L-34 32Z', 'e5ebe8', 2.8, '5a5551')
            p('M17 2 Q32 19 22 43 L8 53 27 59 30 43 32 17Z', 'abb6b3')
            p('M-29 55 Q0 66 28 55 L28 67 Q2 80 -29 66Z', '302826', 2.5, '362b27')
            return
        p('M-55 141 L54 144 64 205 Q8 224 -71 193Z', '813d48', 2.8, '4d3034')
        p('M10 154 L45 153 57 204 33 212Z', 'a15159')
        p('M-25 3 L-62 17 -75 54 -57 119 -58 159 Q-7 180 54 161 L65 72 75 31 28 6Z', 'e3e9e6', 2.8, '5b5954')
        p('M50 28 L67 33 59 72 48 97 51 152 29 163 32 120 27 88Z', 'b0bcb8')
        p('M-57 31 L-65 56 -51 83 -42 76Z', 'bec7c3')
        p('M-25 3 L-9 20 -24 51 -41 29Z', '332c2a', 2.0, '332c2a')
        p('M-25 8 L-15 21 -25 37 -33 27Z', 'f2f4ee')
        p('M6 20 L28 5 46 22 10 58 -1 28Z', '332c2a', 2.0, '332c2a')
        p('M10 23 L28 11 37 22 13 44Z', 'f2f4ee')
        p('M-4 34 L-9 83 -15 140', None, 2.1, 'c4ceca')
        p('M-50 145 Q-8 166 46 152', None, 1.2, 'a8b4b0')
    finally:
        ink.pop()
