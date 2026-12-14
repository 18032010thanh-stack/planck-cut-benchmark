"""Three missing source-bound hand views; pure native path commands only.

One normalized unit is 200 drawing units. Each origin is the visible/inferred
wrist join; +X screen right, +Y down. Placement and contact are external.
No scene, Cel, image surface, author dispatcher or automatic control following.
The driver view exposes two fragments; the native rim supplies their separation.
"""

STATUS = 'CANDIDATE_PATHS_NOT_RENDERED_OR_INTEGRATED'
K = '080505'
# Existing Uphill driver identity and U03 passenger rear-view palette.
DRIVER_SKIN = 'dca286'
PASSENGER_LIGHT = 'd69e90'


def _open_contour(ink, contour, color, width):
    """Fill the attachment seam, without drawing a false line across the wrist."""
    ink.p(contour + 'Z', color)
    ink.p(contour, None, width, K)


def passenger_stop_60(ink):
    """Small F59–60 raised view; the body hides the thumb-side continuation.

    Only four distinct visible finger projections are drawn. The right/lower
    support edge must remain under the existing passenger/body/forearm overlap.
    This open hand has no established contact with the driver or controls.
    """
    ink.push(s=1/200)
    try:
        _open_contour(ink,
            'M-6 2 Q-9 -5 -16 -11 L-31 -24 Q-33 -27 -31 -29 '
            'L-28 -31 Q-26 -32 -23 -30 L-17 -26 '
            'L-24 -42 Q-25 -44 -22 -46 L-19 -48 L-9 -32 '
            'L-15 -56 Q-16 -58 -13 -59 L-10 -60 L3 -34 '
            'L0 -58 Q0 -60 3 -61 L6 -62 L16 -35 '
            'L12 -20 Q6 -6 4 2', PASSENGER_LIGHT, 2.9)
    finally:
        ink.pop()


def passenger_stop_63(ink):
    """F61–65 broad open fan seen at F63; four long digits and opposed thumb.

    The attachment seam is partly caption-covered in the source. It is a
    drawing join, not a measured hidden wrist joint. No palm creases are added.
    """
    ink.push(s=1/200)
    try:
        _open_contour(ink,
            'M-12 1 Q-25 -7 -34 -18 L-55 -42 Q-57 -44 -54 -47 '
            'L-50 -49 L-34 -35 L-46 -62 Q-47 -65 -43 -66 '
            'L-39 -68 L-23 -41 L-34 -79 Q-35 -82 -31 -83 '
            'L-27 -84 L-12 -43 L-21 -82 Q-21 -85 -17 -86 '
            'L-13 -87 Q-4 -65 1 -40 L6 -57 Q8 -60 11 -58 '
            'L15 -56 L8 -41 Q4 -31 7 -17 Q9 -9 19 -4 L18 3',
            PASSENGER_LIGHT, 3.2)
    finally:
        ink.pop()


def driver_wheel_167(ink, *, part):
    """Two F167 visible skin fragments sharing one cuff/wrist drawing origin.

    Draw part='far' behind the native wheel rim. The small part='near' occupies
    the visible inner-side fold region; preserve the rim/cuff occlusion rather
    than expanding it into a full fist. No hidden fingers or wheel are drawn.
    Only this source view is supported; this is not a generic grip function.
    """
    if part not in ('far', 'near'):
        raise ValueError("Choose exactly the observed 'far' or 'near' fragment")
    ink.push(s=1/200)
    try:
        if part == 'far':
            _open_contour(ink,
                'M-40 -5 Q-29 -22 -9 -35 L1 -40 L14 -40 '
                'L12 -31 Q3 -22 0 -15 Q-2 -9 3 -5', DRIVER_SKIN, 3.3)
        else:
            _open_contour(ink,
                'M22 -4 L30 -15 Q32 -16 35 -14 L46 -10 '
                'Q48 -9 46 -5 L39 11 Q37 14 34 10 L21 1',
                DRIVER_SKIN, 3.3)
    finally:
        ink.pop()
