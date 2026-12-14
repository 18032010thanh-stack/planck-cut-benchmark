"""Unrendered native 2D identity studies; no scene, timeline, or release writes.

Pass the existing `ink` module while a stage.meshink.Cel owns ink.paint. Public
functions use normalized coordinates: 1 unit = 200 authored drawing units.
Head and torso origin is the neck base; +X is screen right, +Y is screen down.
Sleeve origin is its shoulder and its axis is +Y. Scale uniformly outside these
functions. `ink.push(screen_x, screen_y, roll, head_reference_width)` supplies
placement. No automatic expression, blink, speech, breathing, or frame dispatch.

Observed source: Uphill F214/231/428/454 (pickup), F246/265 (girl), 24 FPS.
These are authored paths, not sampled/traced pixels. Clean colors remain opaque
six-digit hex values. Soot-only sentinel fills receive native procedural materials
in the independent preview; they require no raster masks or recorder changes.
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
# Six-digit native mask tags; independent preview assigns procedural soot only.
SOOT_FACE, SOOT_CAP, SOOT_CLOTH, SOOT_LENS, SOOT_HELD = ('010b01','010b02','010b03','010b04','010b05')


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
            # Smooth authored coverage masks; native pores/grain reveal the skin below.
            p('M-75 -133 Q-64 -143 -51 -134 Q-41 -124 -29 -132 Q-17 -139 -6 -127 Q4 -116 17 -123 Q32 -131 43 -119 Q54 -119 65 -110 Q73 -95 64 -84 Q54 -78 40 -89 Q29 -101 17 -94 Q4 -85 -9 -95 Q-21 -105 -34 -95 Q-44 -88 -57 -99 Q-71 -102 -76 -109Z', SOOT_FACE)
            p('M-72 -81 Q-57 -88 -45 -78 Q-30 -65 -19 -77 Q-6 -84 8 -70 Q23 -79 36 -66 Q50 -70 56 -58 Q56 -43 42 -38 Q30 -45 18 -34 Q6 -25 -10 -33 Q-24 -26 -37 -34 Q-55 -31 -67 -45 Q-78 -55 -72 -81Z', SOOT_FACE)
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
            p('M-91 -143 Q-79 -148 -67 -137 Q-56 -140 -44 -130 Q-29 -133 -15 -121 Q1 -125 17 -115 Q36 -116 52 -110 L63 -109 Q38 -109 16 -113 Q-7 -114 -29 -119 Q-52 -122 -73 -128 L-92 -130Z', SOOT_CAP)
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
                p('M-86 56 Q-76 58 -65 62 Q-73 67 -86 61Z', SOOT_HELD)
                p('M-27 65 Q-17 60 -8 58 Q-10 67 -26 70Z', SOOT_HELD)
            return
        lens = SOOT_LENS if soot else '84604a'
        p('M64 -99 L86 -105 89 -98 69 -88Z', 'efefe9')
        p('M-85 -112 Q-73 -114 -37 -100 L-29 -85 Q-37 -66 -52 -70 Q-76 -77 -85 -100Z', lens, 6, 'f1f1eb')
        p('M-24 -95 Q8 -94 63 -76 L66 -61 Q53 -47 31 -52 L-8 -64 Q-23 -71 -24 -95Z', lens, 6.5, 'f1f1eb')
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
                p('M-32 11 Q-20 1 -12 16 Q-5 25 8 20 Q21 22 22 35 Q35 32 32 48 L30 61 Q15 69 3 61 Q-9 54 -21 62 Q-33 56 -31 40Z', SOOT_CLOTH)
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
            p('M-35 19 Q-26 25 -19 36 Q-11 29 0 48 Q13 39 25 57 Q38 54 46 65 Q61 70 68 91 Q77 103 64 117 Q60 130 65 146 Q54 157 42 149 Q28 130 17 142 Q5 151 -5 136 Q-14 128 -25 138 Q-39 127 -38 115 Q-54 111 -48 95 Q-40 83 -52 72 Q-59 59 -46 49 Q-39 40 -35 19Z', SOOT_CLOTH)
            p('M-68 50 Q-58 37 -50 49 Q-42 61 -38 57 Q-25 67 -33 87 Q-42 100 -31 111 Q-24 123 -36 133 Q-49 126 -58 134 Q-70 140 -72 125 Q-76 115 -65 99 Q-76 86 -71 72Z', SOOT_CLOTH)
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
