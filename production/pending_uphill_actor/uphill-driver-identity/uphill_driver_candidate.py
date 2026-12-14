"""Standalone native 2D Uphill driver drawings; no scene or timeline dispatch.

Source samples: F1,66,144,288,360,370 at 24 FPS. Literal paths are authored
from visible structure; no source pixels, raster masks or generated images.
Pass the existing ink recorder while stage.meshink.Cel owns ink.paint.
Origin: neck base; +X screen right, +Y screen down; 1 unit = 200 drawing units.
The sleeve has a shoulder origin and +Y axis. Placement/roll/contact belong to
the later shot adapter. No ink.face/eye/actor call or shared global mutation.
"""

STATUS = 'CANDIDATE_UNRENDERED'
IDENTITY = 'uphill.red_driver.v01-candidate'
STATES = ('smile_001', 'uneasy_066', 'worried_144', 'xeyes_288',
          'effort_closed_360', 'effort_open_370')
K, WHITE = '080505', 'fffdf9'
SKIN, SKIN_LIGHT, SKIN_SHADE = 'dca286', 'dfb19a', 'c78e77'
HAIR, HAIR_LIGHT = '2c180f', '361e13'
RED, RED_LIGHT, RED_SHADE = 'd10000', 'dd2b12', 'a90000'
LANDMARKS = {
    'neck': (0, 0), 'front_crown': (0, -1.24), 'front_chin': (0, -.06),
    'front_eye_centers': ((-.20, -.555), (.20, -.555)),
    'shoulders': ((-.46, .16), (.46, .16)),
    'sleeve_shoulder': (0, 0), 'sleeve_cuff': (0, .76),
}


def _front(ink, state):
    p = ink.p
    for side in (-1, 1):
        ink.push(s=side, t=1)
        p('M73 -119 Q87 -131 85 -107 Q84 -91 73 -88Z', SKIN_SHADE, 3.1, K)
        ink.pop()
    p('M-71 -185 L72 -185 72 -68 Q67 -43 34 -24 L16 -14 Q0 -8 -16 -14 Q-43 -24 -66 -47 L-75 -110Z', SKIN, 4.7, K)
    p('M1 -183 L69 -183 69 -68 Q64 -43 32 -26 L15 -16 Q7 -12 0 -13Z', SKIN_LIGHT)
    # Source-specific flat crown, bevelled sides and shallow central V fringe.
    p('M-79 -135 L-87 -202 -49 -247 Q0 -250 51 -244 L87 -198 76 -134 70 -137 68 -169 22 -174 2 -166 -20 -175 -69 -174 -71 -135Z', HAIR, 5.7, K)
    p('M4 -173 L5 -217 31 -242 49 -240 83 -197 73 -143 70 -172 22 -178Z', HAIR_LIGHT)
    if state == 'xeyes_288':
        p('M-65 -132 Q-43 -139 -19 -134 M20 -134 Q43 -139 65 -132', None, 6.2, K)
        p('M-62 -116 L-20 -98 M-62 -98 L-20 -116 M20 -116 L62 -98 M20 -98 L62 -116', None, 7.2, K)
    else:
        if state == 'uneasy_066':
            p('M-64 -131 Q-45 -129 -19 -132 M20 -131 Q42 -128 64 -126', None, 5.8, K)
        else:
            p('M-63 -124 Q-43 -120 -17 -131 M17 -131 Q42 -120 63 -123', None, 5.8, K)
        p('M-63 -119 Q-41 -117 -20 -120 Q-15 -115 -25 -112 Q-24 -99 -38 -98 L-54 -99 Q-63 -102 -63 -114Z', K)
        p('M20 -120 Q42 -117 63 -119 Q66 -114 58 -111 Q58 -98 43 -98 L30 -99 Q22 -102 22 -112Z', K)
        p('M-59 -96 Q-43 -100 -25 -96 M26 -96 Q43 -100 59 -96', None, 1.7, K)
    p('M-11 -68 Q0 -62 11 -68 Q1 -57 -11 -68Z', K)
    if state == 'uneasy_066':
        p('M-35 -68 Q-42 -62 -37 -48 Q-31 -37 1 -37 Q32 -38 37 -50 Q41 -65 33 -68 Q17 -59 0 -59 Q-19 -58 -35 -68Z', K, 2.0, K)
        p('M-32 -65 Q-18 -54 0 -55 Q18 -55 32 -64 Q35 -54 25 -48 Q1 -41 -27 -48 Q-34 -54 -32 -65Z', WHITE)
        p('M-29 -52 Q0 -43 29 -53', None, 1.1, 'b9b3aa')
        p('M-10 -27 Q0 -30 10 -27', None, 1.4, K)
    else:
        p('M-24 -53 Q-15 -59 -7 -54 Q0 -48 10 -53 Q18 -56 24 -51', None, 3.8, K)


def _quarter(ink, state):
    p = ink.p
    p('M-64 -133 Q-85 -141 -82 -119 Q-78 -103 -65 -103Z', SKIN, 3.6, K)
    p('M-65 -190 L75 -204 78 -112 Q72 -71 58 -45 Q42 -20 19 -16 Q-13 -23 -43 -45 Q-64 -65 -68 -102Z', SKIN, 4.7, K)
    p('M28 -193 L72 -201 75 -113 Q69 -72 55 -47 Q41 -24 20 -19 L27 -70Z', SKIN_LIGHT)
    p('M-69 -145 L-83 -152 -92 -221 -75 -251 59 -259 83 -224 82 -202 48 -189 25 -190 9 -198 -57 -190 -56 -156 -68 -159Z', HAIR, 5.5, K)
    p('M40 -251 L57 -255 79 -223 78 -205 47 -193 27 -194 25 -222Z', HAIR_LIGHT)
    if state == 'smile_001':
        p('M-49 -145 L-11 -155 M42 -149 L69 -161', None, 4.3, K)
        p('M-45 -136 Q-28 -137 -10 -141 Q-6 -136 -13 -133 Q-13 -122 -26 -122 Q-43 -121 -44 -130Z', K)
        p('M45 -143 L72 -151 72 -145 Q67 -135 55 -136 Q47 -136 45 -143Z', K)
        p('M57 -119 Q65 -101 56 -98', None, 1.5, K)
        p('M42 -96 Q50 -92 58 -97', None, 1.9, K)
        p('M-10 -62 Q20 -52 60 -67 L58 -54 Q29 -35 2 -47 Q-14 -50 -10 -62Z', K, 2.6, K)
        p('M-6 -60 Q22 -50 55 -64 L52 -55 Q24 -44 1 -52Z', WHITE)
        p('M8 -47 Q28 -40 43 -48', None, 1.0, 'b9b3aa')
    else:
        # F360: curved closed lids, not X eyes; compact clenched-teeth mouth.
        p('M-48 -146 Q-30 -151 -9 -142 M42 -146 L70 -156', None, 4.5, K)
        p('M-46 -131 Q-28 -115 -9 -131 Q-22 -108 -42 -123Z', K)
        p('M43 -136 Q58 -124 71 -139 Q63 -119 47 -127Z', K)
        p('M35 -122 Q39 -106 46 -99 Q43 -95 37 -97', None, 1.5, SKIN_SHADE)
        p('M-14 -59 Q-13 -70 -2 -65 Q17 -52 45 -62 Q56 -69 60 -58 L57 -46 Q39 -48 26 -49 Q7 -50 -7 -45 Q-17 -48 -14 -59Z', K)
        p('M-8 -61 Q-5 -66 4 -60 Q24 -51 47 -62 Q54 -64 54 -56 L49 -51 Q24 -54 1 -51 Q-11 -47 -9 -55 L-4 -56Z', WHITE)


def _effort_open(ink):
    p = ink.p
    p('M-68 -139 Q-87 -145 -86 -124 Q-85 -106 -68 -101Z', SKIN, 3.8, K)
    p('M-64 -209 L57 -198 77 -182 69 -89 Q60 -49 24 -24 Q15 -17 3 -21 Q-30 -30 -56 -56 Q-73 -77 -72 -117Z', SKIN, 5.0, K)
    p('M24 -199 L54 -195 73 -181 65 -90 Q57 -51 22 -27 L12 -23 21 -87Z', SKIN_LIGHT)
    p('M-76 -143 L-87 -137 -90 -224 -79 -243 -27 -275 68 -253 92 -196 81 -169 62 -176 32 -166 8 -182 -62 -190 -65 -148 -76 -148Z', HAIR, 5.8, K)
    p('M41 -248 L66 -249 88 -196 78 -174 61 -181 35 -172 35 -218Z', HAIR_LIGHT)
    # F370's brows and squeezed lids meet in bold wedges; no pupils or blinks.
    p('M-58 -152 L-38 -163 -9 -147 17 -132 22 -139 22 -121 -4 -133 Q-31 -148 -45 -130 Q-47 -141 -34 -146Z', K)
    p('M42 -137 L46 -128 69 -141 78 -157 79 -134 68 -130 77 -124 69 -116 Q57 -131 45 -121 L42 -114Z', K)
    p('M43 -143 Q37 -117 50 -92 L44 -85 M32 -85 Q45 -76 55 -88', None, 2.0, K)
    p('M-40 -91 Q-52 -88 -49 -66 L-47 -54 Q-35 -40 -15 -43 L47 -45 Q60 -52 64 -80 L59 -84 Q35 -70 14 -76 L-25 -95 Q-32 -98 -40 -91Z', K, 2.1, K)
    p('M-28 -89 L-36 -75 Q-7 -55 29 -57 Q48 -57 51 -75 Q33 -65 13 -71Z', WHITE)
    p('M-27 -46 Q-16 -55 6 -53 L30 -49 Q6 -47 -27 -46Z', 'd83218')
    p('M-48 -51 Q-42 -43 -28 -42 M59 -64 Q60 -45 48 -39', None, 1.9, K)


def driver_head(ink, state='smile_001'):
    """Six observed exposures in five expression families; no interpolation."""
    if state not in STATES:
        raise ValueError(state)
    ink.push(s=1/200)
    try:
        ink.p('M-26 -37 L29 -34 27 8 5 17 -29 7Z', SKIN, 4.0, K)
        ink.p('M5 -34 L27 -32 25 7 5 14Z', SKIN_LIGHT)
        if state in ('smile_001', 'effort_closed_360'):
            _quarter(ink, state)
        elif state == 'effort_open_370':
            _effort_open(ink)
        else:
            # Frontal crown-to-chin / hair-width ratio is about 1.4 in F66/144.
            ink.push(s=.94, t=1)
            _front(ink, state)
            ink.pop()
    finally:
        ink.pop()


def driver_outfit(ink, *, part='torso', view='front'):
    """High red hood and plain long sleeve; no hands, body pose or cloth loop.

    Torso includes the foreground hood edge: draw after the head when they
    share one neck origin. For posed arms the later adapter must respect its
    solved joints and observed folds; this straight sleeve is an identity guide.
    """
    if part not in ('torso', 'sleeve') or view not in ('front', 'threequarter'):
        raise ValueError((part, view))
    ink.push(s=1/200)
    try:
        p = ink.p
        if part == 'sleeve':
            p('M-31 -7 Q-2 -20 31 -7 L34 65 29 145 Q2 159 -27 147 L-35 66Z', RED, 5.5, K)
            p('M-15 21 Q-20 62 -11 88 L-8 140 -20 146 -26 79Z', RED_LIGHT)
            p('M-28 140 Q0 130 30 139 L29 150 Q2 161 -27 151Z', K)
            return
        if view == 'front':
            p('M-42 0 L-92 18 -105 43 -91 117 -84 228 Q-6 250 85 227 L91 116 105 42 89 20 39 1Z', RED, 6.1, K)
            p('M7 18 L54 10 86 29 73 119 80 222 Q49 233 15 235 L6 118Z', RED_LIGHT)
            p('M-72 76 Q-64 105 -65 141 M69 86 L66 135', None, 2.1, RED_SHADE)
            p('M-31 -39 L-61 -42 -67 -11 Q-56 21 -5 39 L-8 5Z', RED, 4.8, K)
            p('M29 -38 L61 -43 67 -12 Q55 18 -5 39 L5 7Z', RED, 4.8, K)
            p('M-20 -11 L-9 2 -5 32 5 6 16 -11 10 20 -5 40 -24 16Z', RED_LIGHT)
            p('M-7 4 L-5 25 1 5Z', RED_SHADE)
        else:
            p('M-44 -1 L-96 24 -103 66 -82 122 -60 225 Q2 250 85 228 L89 111 108 47 76 24 34 3Z', RED, 6.1, K)
            p('M47 29 L80 33 79 109 84 219 58 229 35 144 34 81Z', RED_LIGHT)
            p('M-72 71 Q-57 99 -54 124 M58 187 L64 213', None, 2.2, RED_SHADE)
            p('M-34 -38 L-77 -23 -81 -4 -60 22 5 39 -6 4Z', RED, 4.8, K)
            p('M32 -39 L58 -35 62 -7 Q54 17 5 39 L9 6Z', RED, 4.8, K)
            p('M-17 -9 L0 0 4 26 8 36 -12 24 -19 11Z', RED_LIGHT)
            p('M-58 21 Q-28 21 5 39', None, 2.0, K)
    finally:
        ink.pop()
