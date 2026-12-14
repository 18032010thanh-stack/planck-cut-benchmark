"""Inactive U20 visible fragments; literal native 2D paths only.

No imports, scene objects, frame dispatcher, interpolation, rig or contacts.
Call draw_layer with an explicit held key and one layer. Each layer has its own
registration origin; SOURCE_PORTS_1080 gives approximate reference guides only.
One normalized unit = 200 drawing units; +X right,+Y down. Nominal reference
registration is 2 source pixels per drawing unit, hence 400px per normalized
unit. This ratio is a drawing guide, never a metre scale or a screen-only rig.
Actual frozen camera/depth, fixed anatomy and occlusion remain external.

Only visible fragments are authored. Support closures must stay beyond the
frame or behind the native wheel/dashboard/console. No hips, knees, hidden
ankles, full wheel hand, complete far shoe or pedal identities are supplied.
"""

STATUS = 'INACTIVE_PATH_CANDIDATE_UNRENDERED_NOT_INTEGRATED'
SOURCE_FRAMES = (371, 375, 379)
# Requested two-held binding plan; not a new executable frame lookup.
EXPOSURES = ((371, 374, 'initial'), (375, 379, 'later'))
LAYERS = ('far_trouser', 'far_shoe_tip', 'near_trouser', 'near_shoe_tip',
          'wheel_hand_fragment', 'console_hand', 'console_cuff')
K, GRAY, GRAY_LIGHT = '080505', '616063', '77777a'
SHOE, SHOE_LIGHT = '9fa0a1', 'c0c1c1'  # white footwear in the shaded footwell
SKIN, SKIN_LIGHT, SKIN_SHADE = 'dca286', 'dfb19a', 'c78e77'
RED, RED_LIGHT = 'd10000', 'dd2b12'

# Surface drawing registrations, NOT anatomical joints or native constraints.
# near_trouser + near_shoe_tip share the visible shoe/trouser-edge guide.
# console_hand + console_cuff share a visible cuff-edge midpoint, not a hidden
# wrist center. Far fragments use bbox registrations, not inferred endpoints.
SOURCE_PORTS_1080 = {
    'initial': {'near_trouser': (669, 938), 'near_shoe_tip': (669, 938),
                'far_trouser': (170, 920), 'far_shoe_tip': (560, 900),
                'wheel_hand_fragment': (0, 420),
                'console_hand': (950, 1805), 'console_cuff': (950, 1805)},
    'later': {'near_trouser': (676, 1008), 'near_shoe_tip': (676, 1008),
              'far_trouser': (230, 835), 'far_shoe_tip': (498, 1000),
              'wheel_hand_fragment': (0, 398),
              'console_hand': (948, 1836), 'console_cuff': (948, 1836)},
}
PORTS = {
    'initial': {'near_visible_shoe_edge': (0., 0.),
                'near_visible_toe': (.0325, -.2675),
                'console_visible_cuff_edge': ((-.3025, -.23), (.3025, .23)),
                'wheel_wrist': None, 'far_ankle': None,
                'hip': None, 'knee': None, 'pedal_contact': None},
    'later': {'near_visible_shoe_edge': (0., 0.),
              'near_visible_toe': (.07, -.2325),
              'console_visible_cuff_edge': ((-.2925, -.2025), (.2925, .2025)),
              'wheel_wrist': None, 'far_ankle': None,
              'hip': None, 'knee': None, 'pedal_contact': None},
}

# Broad structural curves, manually authored from the three observed views.
# Long contour endpoints are support closures outside the source crop.
_NEAR = {
    'initial': 'M-350 235 L-220 85 Q-173 27 -77 7 '
               'Q-38 -10 -8 0 Q25 9 34 45 Q41 78 30 110 '
               'Q22 136 -13 138 Q-42 143 -62 176 '
               'L-279 520 L-370 520 L-370 255',
    'later': 'M-355 204 Q-280 151 -207 96 L-75 34 '
             'Q-57 23 -42 -2 Q-18 -14 7 1 Q29 18 33 53 '
             'Q36 96 15 120 L-9 132 Q-40 149 -66 183 '
             'L-293 500 L-370 500 L-370 223',
}
_NEAR_LIGHT = {
    'initial': 'M-350 237 L-220 87 Q-169 29 -77 8 '
               'L-63 6 Q-145 36 -210 94 L-345 250Z',
    'later': 'M-355 204 Q-280 151 -207 96 L-75 34 '
             'Q-57 23 -42 -2 L-35 0 -38 16 -68 44 '
             'L-201 105 Q-277 160 -352 219Z',
}
_FAR = {
    'initial': 'M-100 50 Q-72 14 -32 0 Q9 -4 78 14 '
               'L82 67 L-55 224 L-85 226 L-100 226',
    'later': 'M-130 32 Q-112 11 -79 10 Q-18 10 30 31 '
             'L118 92 L118 115 Q76 135 5 125 L-57 250 '
             'Q-79 265 -111 267 L-130 260',
}
_NEAR_SHOE = {
    'initial': 'M-33 -12 Q-26 -44 -9 -54 Q0 -58 14 -55 '
               'L36 -51 L40 29 Q17 13 -3 3 L-33 -6',
    'later': 'M-19 -13 Q-13 -38 4 -47 Q14 -53 31 -49 '
             'L38 -46 L40 29 Q20 13 2 5 L-19 -13',
}
_FAR_SHOE = {
    'initial': 'M-13 -4 L-5 -12 8 -10 12 -6 10 9 -15 10',
    'later': 'M-8 -30 L12 -30 8 -5 -4 29 -8 31 -12 4',
}


def ports(key):
    """Copy explicit surface guides; no frame selection or hidden-joint fit."""
    if key not in PORTS:
        raise ValueError(key)
    return dict(PORTS[key])


def _fragment(ink, contour, fill, width):
    # Close the fill while leaving the crop/occlusion support seam unoutlined.
    ink.p(contour + 'Z', fill)
    ink.p(contour, None, width, K)


def draw_layer(ink, key, layer):
    """Record one explicit fragment at its own local drawing origin.

    Layer listing is an inventory, not a global painter/depth prescription.
    Native wheel/console geometry must supply occlusion at later adoption.
    The two hand views are held artwork shared by both body keys; no finger
    cycle or automatic knob/rim following is introduced.
    """
    if key not in SOURCE_PORTS_1080 or layer not in LAYERS:
        raise ValueError((key, layer))
    ink.push(s=1/200)
    try:
        p = ink.p
        if layer == 'near_trouser':
            _fragment(ink, _NEAR[key], GRAY, 10.5)
            p(_NEAR_LIGHT[key], GRAY_LIGHT)
        elif layer == 'far_trouser':
            _fragment(ink, _FAR[key], GRAY, 10.5)
        elif layer == 'near_shoe_tip':
            _fragment(ink, _NEAR_SHOE[key], SHOE, 9.)
            if key == 'initial':
                p('M-32 -12 Q-26 -43 -9 -54 L-2 -55 '
                  'Q-18 -36 -21 -14Z', SHOE_LIGHT)
            else:
                p('M-18 -13 Q-11 -37 5 -47 L13 -50 '
                  'Q-3 -31 -6 -12Z', SHOE_LIGHT)
        elif layer == 'far_shoe_tip':
            _fragment(ink, _FAR_SHOE[key], SHOE_LIGHT, 6.)
        elif layer == 'wheel_hand_fragment':
            # Only skin protrusions seen at the left image edge, no full grip.
            _fragment(ink,
                'M-20 -23 L10 -23 25 -14 31 -5 8 20 -20 33',
                SKIN, 5.1)
            p('M26 13 L30 14 31 19 25 18Z', SKIN, 2.2, K)
        elif layer == 'console_hand':
            # Two complete upper contour tips plus the cropped right finger
            # continuation. No extra finger, palm completion or knob wrap.
            contour = ('M-64 -46 L-76 -93 -66 -100 -47 -90 '
                       'L-57 -69 -49 -64 -35 -89 -27 -148 '
                       'L-2 -138 0 -112 Q3 -100 8 -110 '
                       'L14 -133 44 -118 43 -84 55 -103 92 -82')
            p(contour + 'L105 100 L60 48Z', SKIN)
            p(contour, None, 7.6, K)
            p('M-14 -140 L-4 -137 -6 -102 -13 -82 '
              'L-24 -78 -20 -111Z', SKIN_SHADE)
            p('M28 -125 L40 -120 34 -76 26 -55 '
              'L12 -51 14 -84Z', SKIN_LIGHT)
        else:  # console_cuff: cropped red sleeve, no inferred forearm joint
            p('M-104 -60 L-65 -48 72 58 103 100 -190 100Z', K)
            p('M-103 -29 L54 91 -178 91Z', RED)
            p('M-103 -29 L-35 22 -76 91 -178 91Z', RED_LIGHT)
    finally:
        ink.pop()
