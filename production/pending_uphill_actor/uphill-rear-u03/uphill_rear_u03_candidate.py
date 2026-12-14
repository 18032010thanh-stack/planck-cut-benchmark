"""U03-only visible rear fragments, authored from original F57 and F60.

These are cropped rear three-quarter views, NOT complete rear model sheets.
No eyes/nose/mouth, hidden collar front, hands or unseen back detail are drawn.
Origin is each visible nape/neck base; 1 normalized unit=200 authored units.
+X screen right,+Y down. Pass the existing ink recorder; no scene dispatch.
The driver left crop seam and passenger right crop seam must remain outside
the image in later staging. Actual native seats must provide their occlusion.
"""

STATUS = 'CANDIDATE_UNRENDERED_U03_ONLY'
SOURCE_KEYS = (57, 60)
K = '080505'
D_SKIN, D_LIGHT, D_HAIR = 'dca286', 'dfb19a', '2c180f'
RED, RED_LIGHT = 'd10000', 'dd2b12'
P_SKIN, P_SHADE, P_HAIR = 'd69e90', 'c78f82', '80756b'
GREEN, GREEN_SHADE = '294b1e', '213a18'
GUIDES = {
    'driver': {'origin': (0, 0), 'crop_seam_x': -.13,
               'source_origin_approx_1080': (52, 1122),
               'ear_center': (.055, -.535)},
    'passenger': {'origin': (0, 0), 'crop_seam_x': .325,
                  'source_origin_approx_1080': (950, 1038),
                  'ear_center': (-.10, -.47)},
    'reference_scale_note': 'At these source guides, 1 authored unit is approximately 2 source pixels; guides are visual estimates, not a scene transform.'
}


def driver_rear_head_u03(ink):
    """Left-cropped brown rear hair, one ear and exposed side/nape; no face."""
    ink.push(s=1/200)
    try:
        p=ink.p
        p('M-26 -147 L43 -124 41 -93 33 -54 Q26 -24 15 -9 Q8 -2 -26 -7Z', D_SKIN, 4.8, K)
        p('M29 -118 L39 -122 37 -91 29 -53 Q20 -21 12 -12 L6 -9 19 -46Z', D_LIGHT)
        p('M-26 -286 L48 -224 63 -201 53 -133 44 -120 43 -135 -26 -149Z', D_HAIR, 5.7, K)
        # Only the interior-side ear is visible; its opening is a simple fold.
        p('M6 -124 Q29 -132 27 -114 Q23 -92 9 -81 Q-4 -83 -6 -92 L-3 -113 Q0 -122 6 -124Z', D_SKIN, 3.7, K)
        p('M8 -121 Q24 -127 23 -114 Q19 -94 9 -84 Q19 -102 19 -117Z', D_LIGHT)
    finally:
        ink.pop()


def driver_rear_hood_u03(ink):
    """Rear hood rim and visible back patch; console-side arm stays separate.

    Lower/side closure lies behind the seat or the later posed sleeve. It is
    support fill, not a claimed unseen shoulder blade/hem drawing.
    """
    ink.push(s=1/200)
    try:
        p=ink.p
        p('M-26 34 L8 43 86 88 72 157 63 267 65 310 24 308 Q-4 275 -17 225 L-26 174Z', RED, 5.8, K)
        p('M-26 3 Q-10 4 1 14 L2 34 -12 44 -26 46Z', RED, 4.8, K)
        p('M-26 26 Q-11 20 0 25 L-17 31Z', RED_LIGHT)
        p('M-26 42 Q-13 35 -2 36', None, 2.8, K)
    finally:
        ink.pop()


def passenger_rear_head_u03(ink):
    """Right-cropped gray rear crown, near ear and pink nape/jaw edge."""
    ink.push(s=1/200)
    try:
        p=ink.p
        p('M-39 -161 L65 -118 65 -4 44 -13 30 -1 -2 -4 -23 -11 -25 -24 -37 -33Z', P_SKIN, 4.7, K)
        p('M48 -75 L65 -65 65 -7 45 -16 31 -4 18 -6 38 -26Z', P_SHADE)
        p('M65 -329 L-50 -226 Q-78 -205 -77 -190 Q-72 -175 -58 -157 L-54 -164 -43 -90 Q-31 -77 -12 -75 Q23 -66 65 -68Z', P_HAIR, 5.7, K)
        p('M-27 -123 Q-10 -133 0 -112 L4 -86 Q-1 -70 -8 -61 Q-15 -67 -18 -87 L-28 -118Z', P_SKIN, 3.6, K)
        p('M-23 -121 Q-8 -128 -5 -106 L-5 -81 -10 -64 Q-9 -93 -16 -111Z', P_SHADE)
        p('M42 -31 Q54 -34 65 -42 M27 -8 L32 -2', None, 1.6, K)
    finally:
        ink.pop()


def passenger_rear_polo_u03(ink):
    """Tiny rear collar edge plus exposed green strip left of the seatback.

    The two patches are deliberately not connected across the seat's hidden
    shoulder/back region. No front collar, buttons or chest details are added.
    """
    ink.push(s=1/200)
    try:
        p=ink.p
        p('M31 1 L43 -11 65 -19 65 -8 44 4Z', GREEN, 3.2, K)
        p('M-37 107 Q-83 128 -101 159 Q-111 187 -108 239 L-104 345 Q-101 363 -91 373 L-62 340 -52 245Z', GREEN, 5.4, K)
        p('M-43 126 L-52 239 -63 333 -88 365 -82 332 -72 229Z', GREEN_SHADE)
    finally:
        ink.pop()
