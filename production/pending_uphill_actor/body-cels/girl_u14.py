"""Inactive U14 observed drawing exposures; native commands only.

All20 source frames246-265 inspected at24fps. No scene, actor, camera, frame
evaluator, interpolation, blink/speech generator, 3D head or raster artwork.
Existing girl's skin, layered hair, eyes, blouse and far wheel hand are reused.
Head origin is neck base; hand origin is wrist/forearm join; +X right,+Y down;
200 illustration units = 1. Hidden wrist/caption joins are support closures,
not measured contacts. Native depth/controls/fixed anatomy belong to the caller.
"""
from production.pending_uphill_actor import uphill_identity_drawings_candidate as art

STATUS = 'INACTIVE_SOURCE_HELD_DRAWINGS_UNRENDERED'
SKIN, SHADE, LINE = art.G_SKIN, art.G_SHADE, '634035'
HEAD_KEYS = ('initial_open', 'closed_248', 'wide_250', 'closed_blush_252',
             'open_blush_254', 'wide_blush_258', 'closed_blush_260', 'open_blush_262')
BODY_KEYS = ('A', 'B', 'C', 'D', 'E', 'F')
EXPOSURES = (
    (246, 247, 'A', 'initial_open', 'wrap'),
    (248, 249, 'B', 'closed_248', 'extended_248'),
    (250, 251, 'C', 'wide_250', 'chest_fragment_250'),
    (252, 253, 'D', 'closed_blush_252', 'edge_fragment_252'),
    (254, 255, 'D', 'open_blush_254', 'edge_fragment_252'),
    (256, 257, 'D', 'closed_blush_252', 'edge_fragment_252'),
    (258, 259, 'D', 'wide_blush_258', 'edge_fragment_252'),
    (260, 261, 'E', 'closed_blush_260', 'return_260'),
    (262, 265, 'F', 'open_blush_262', 'wrap'),
)


def girl_head_u14(ink, key):
    """Observed face states only; same independent girl identity/scaffold.

    The single eye closure belongs only to248-249. Repeated closed mouth at
   252-253 and256-257 reuses one drawing; no automatic cycle is implemented.
    """
    if key not in HEAD_KEYS:
        raise ValueError(key)
    closed_eyes = key == 'closed_248'
    blush = 'blush' in key
    shut_mouth = closed_eyes or key.startswith('closed_blush')
    wide = key in ('wide_250', 'wide_blush_258')
    ink.push(s=1/200)
    try:
        p = ink.p
        # Existing girl-specific head/neck/hair construction, not a male rescale.
        p('M-100 -119 Q-112 -184 -76 -216 Q-48 -240 3 -240 Q66 -241 93 -187 L106 -135 120 -121 104 -121 109 -72 91 -91 92 -35 76 -53 70 -7 54 -26 45 -9 23 -32 -57 -57 -101 -83Z', '71503a', 3.3, '4d3227')
        p('M48 -202 Q88 -162 88 -103 L72 -87 78 -46 59 -65 60 -30 40 -46 25 -70Z', '8c6549')
        p('M-22 -31 L29 -37 31 2 6 20 -24 5Z', SKIN, 2.5, '654037')
        p('M9 -31 L29 -37 31 2 6 20 9 -4Z', SHADE)
        p('M-70 -169 Q-26 -181 44 -150 L65 -100 Q61 -56 22 -27 Q-10 -7 -39 -29 Q-78 -47 -83 -86Z', SKIN, 2.8, LINE)
        p('M47 -142 L65 -100 Q61 -56 22 -27 L6 -25 28 -45 42 -73Z', SHADE)
        p('M57 -91 Q76 -107 77 -91 Q75 -74 59 -71Z', SKIN, 2.2, '674237')
        p('M64 -89 L69 -92 66 -81', None, 1.3, 'b46e61')
        if closed_eyes:
            p('M-82 -126 Q-71 -111 -58 -116 M-32 -111 Q-8 -100 11 -106', None, 2.6, '6c4938')
            p('M-83 -105 Q-72 -97 -59 -101 Q-69 -91 -81 -98Z', '30201c')
            p('M-35 -87 Q-14 -66 9 -75 Q0 -58 -22 -72Z', '30201c')
        else:
            ink.push(-65, -102, .06, .64, .90)
            art._girl_eye(ink, far=True, questioning=key != 'initial_open')
            ink.pop()
            ink.push(-11, -86, .08, 1., 1.)
            art._girl_eye(ink, far=False, questioning=key != 'initial_open')
            ink.pop()
        p('M-57 -65 Q-60 -61 -57 -59', None, 1.8, '744a3b')
        if shut_mouth:
            p('M-57 -46 Q-42 -49 -26 -45' if closed_eyes else 'M-58 -45 Q-42 -44 -27 -45', None, 1.6, '94655a')
        elif wide:
            p('M-62 -50 Q-40 -45 -15 -46 Q-10 -17 -36 -18 Q-56 -22 -62 -50Z', '6d302b', 1.8, '673b32')
            p('M-57 -48 Q-38 -44 -19 -44 L-24 -40 -49 -43Z', 'fff5e8')
            p('M-51 -27 Q-36 -39 -17 -28 Q-31 -16 -46 -22Z', 'e89992')
        elif key == 'initial_open':
            p('M-57 -48 Q-37 -42 -17 -42 Q-12 -27 -33 -26 Q-48 -28 -57 -48Z', '69312e', 1.8, '673b32')
            p('M-53 -46 Q-36 -42 -21 -42 L-25 -39 -46 -42Z', 'fff5e8')
            p('M-46 -30 Q-33 -37 -19 -30 Q-31 -24 -46 -30Z', 'e99b97')
        else:
            p('M-61 -48 Q-39 -43 -14 -43 Q-10 -24 -34 -23 Q-52 -25 -61 -48Z', '6d302b', 1.8, '673b32')
            p('M-56 -46 Q-37 -42 -18 -42 L-23 -39 -48 -41Z', 'fff5e8')
            p('M-49 -28 Q-36 -38 -17 -30 Q-31 -21 -49 -28Z', 'e89992')
        if blush:
            for x in (-75, -70, -65):
                ink.line((x, -69), (x-3, -64), .8, 'd68f88')
            for x in (-24, -19, -14, -9, -4):
                ink.line((x, -58), (x-5, -53), .8, 'd68f88')
        p('M-99 -139 Q-106 -192 -75 -216 Q-53 -235 -30 -237 L-55 -265 -13 -244 Q12 -253 54 -230 Q88 -209 98 -166 L102 -121 80 -139 89 -94 66 -116 63 -153 47 -172 51 -131 31 -143 13 -181 Q9 -158 25 -132 L3 -147 -20 -179 Q-37 -159 -23 -136 L-42 -150 -57 -174 -73 -142 -80 -111 -101 -89 -91 -119Z', 'b69476', 2.7, '65432f')
        p('M-59 -193 Q-66 -160 -45 -132 L-23 -116 Q-40 -146 -31 -183 L-41 -209Z', '715039', 2., '65432f')
        p('M40 -195 Q51 -155 70 -119 L88 -79 Q61 -90 43 -119 L29 -153Z', '9e7958', 2.4, '65432f')
        p('M-92 -188 Q-66 -186 -43 -178 L-50 -175 -91 -184Z M-27 -184 Q6 -182 47 -161 L61 -164 81 -137 60 -151 46 -153 4 -173Z', 'eee0c9')
        p('M17 -237 Q43 -234 65 -219 L37 -231Z', 'cdb69b')
        p('M76 -212 Q96 -193 103 -157 M81 -83 L73 -44 M50 -82 L48 -42', None, 1.8, '5f402e')
    finally:
        ink.pop()


def near_extended_248(ink):
    """Visible long edge-on digits along rim; hidden thumb not completed."""
    ink.push(s=1/200)
    try:
        c = 'M12 4 Q3 -19 -14 -43 L-36 -73 Q-51 -89 -58 -116 Q-60 -124 -64 -121 Q-67 -116 -62 -103 L-50 -72 -40 -55 Q-27 -31 -15 7'
        ink.p(c+'Z', SKIN)
        ink.p('M-61 -109 Q-54 -85 -39 -64 L-14 -28 2 5 -10 7 -30 -34 -46 -59Z', SHADE)
        ink.p(c, None, 1.8, LINE)
        ink.p('M-58 -105 Q-49 -86 -39 -76 L-20 -51', None, 1.3, LINE)
    finally:
        ink.pop()


def near_chest_fragment_250(ink):
    """Only the visible narrow finger/hand edge; caption hides wrist/palm.

    Origin is the later native wrist, but this source does not measure its
    exact2D point. Support closure must remain behind caption/wheel overlap.
    """
    ink.push(s=1/200)
    try:
        c = 'M9 5 Q-16 -13 -37 -36 L-78 -75 -98 -95 Q-107 -103 -111 -99 Q-114 -94 -102 -82 L-65 -44 -38 -16 -17 10'
        ink.p(c+'Z', SKIN)
        ink.p(c, None, 1.7, LINE)
        ink.p('M-98 -90 L-71 -63 -46 -42', None, 1.2, LINE)
    finally:
        ink.pop()


def near_edge_fragment_252(ink):
    """Two visible long adjacent finger edges in the lower side gesture.

    F252-259 reuse this view; exact contact/occluded wrist is not supplied.
    """
    ink.push(s=1/200)
    try:
        c = 'M10 7 Q-7 -13 -28 -31 L-64 -71 Q-83 -93 -92 -98 Q-99 -102 -102 -97 Q-104 -91 -92 -80 L-59 -45 -42 -24 Q-65 -43 -84 -66 Q-92 -76 -97 -72 Q-101 -68 -91 -56 L-54 -15 -23 11'
        ink.p(c+'Z', SKIN)
        ink.p(c, None, 1.8, LINE)
        ink.p('M-92 -87 Q-70 -60 -47 -37 M-84 -62 L-57 -31', None, 1.3, LINE)
    finally:
        ink.pop()


def near_return_260(ink):
    """Looser returning rim wrap before the settled existing wrap at262."""
    ink.push(s=1/200)
    try:
        c = 'M12 -3 Q-3 -27 -26 -38 Q-43 -46 -59 -36 L-77 -24 Q-84 -18 -81 -13 Q-78 -9 -70 -15 L-52 -25 Q-44 -29 -34 -26 L-48 -14 Q-57 -5 -53 2 Q-49 7 -42 0 L-28 -10 Q-20 -15 -10 -12 L-28 0 Q-38 7 -33 13 Q-29 18 -21 12 L-8 4 1 6'
        ink.p(c+'Z', SKIN)
        ink.p(c, None, 1.8, LINE)
        ink.p('M-59 -36 Q-43 -35 -26 -28 M-52 -25 Q-35 -24 -19 -17', None, 1.4, LINE)
    finally:
        ink.pop()


def near_hand_u14(ink, key, *, existing_wrap):
    """Select an explicit hand view, not a frame; existing final wrap reused."""
    if key == 'wrap':
        return existing_wrap(ink)
    draws = {'extended_248': near_extended_248, 'chest_fragment_250': near_chest_fragment_250,
             'edge_fragment_252': near_edge_fragment_252, 'return_260': near_return_260}
    if key not in draws:
        raise ValueError(key)
    draws[key](ink)


def girl_body_layer(ink, body_key, layer, *, assembly_api, neck, scale, roll,
                    near_arm=None, far_arm=None):
    """Reuse her own blouse/sleeves around caller-supplied fixed-girl joints.

    Body keys identify the six observed holds, not hard-coded screen poses.
    Native neck/wrist/shoulder/elbow ports and per-joint projected radii must
    come from later authoring. No scaled male solve/default radii is provided.
    A hidden far elbow is never manufactured; omit that layer until justified.
    """
    if body_key not in BODY_KEYS:
        raise ValueError(body_key)
    if layer == 'torso':
        assembly_api.attach(ink, lambda k: art.girl_outfit(k, part='torso'),
                            neck, scale=scale, roll=roll)
    elif layer in ('near_arm', 'far_arm'):
        arm = near_arm if layer == 'near_arm' else far_arm
        if arm is None or 'radii' not in arm:
            raise ValueError('Explicit girl arm ports and projected radii required')
        assembly_api.short_arm(ink, 'girl', outfit=art.girl_outfit, **arm)
    else:
        raise ValueError(layer)
