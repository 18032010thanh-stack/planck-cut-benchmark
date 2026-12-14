"""Inactive native 2D limb parts for the later Uphill shot adapters.

No scene, camera, timeline, pose solver or automatic movement. All inputs are
explicit projected drawing points. One unit is 200 illustration units, as in
the independent Uphill heads/outfits. The existing ink.taper construction and
ink.leg shoe contour are reused with explicit identity colors. Shot contact,
perspective and occlusion still need the actual native film review.
"""
import math

STATUS = 'CANDIDATE_UNRENDERED_NO_SCENE_INTEGRATION'


def _points(*values):
    values = tuple(tuple(float(v) for v in p) for p in values)
    if any(len(p) != 2 or not all(math.isfinite(v) for v in p) for p in values):
        raise ValueError('Explicit finite two-dimensional drawing points required')
    return values


def _segment(ink, a, b, ra, rb, fill, outline, width=.025, rounded=True):
    a, b = _points(a, b)
    if math.hypot(b[0]-a[0], b[1]-a[1]) < 1e-6:
        raise ValueError('A collapsed projected limb needs its own foreshortened view')
    ink.taper(a, b, ra+width, rb+width, outline, rounded)
    ink.taper(a, b, ra, rb, fill, rounded)


def long_sleeve(ink, shoulder, elbow, wrist, *, fill, outline, fold=None,
                radii=(.18, .165, .145), edge=.025):
    """Bent cloth sleeve only; hand and observed cuff occlusion stay separate."""
    shoulder, elbow, wrist = _points(shoulder, elbow, wrist)
    for extra, color in ((edge, outline), (0., fill)):
        ink.taper(shoulder, elbow, radii[0]+extra, radii[1]+extra, color)
        ink.taper(elbow, wrist, radii[1]+extra, radii[2]+extra, color, False)
    if fold:
        dx, dy = wrist[0]-elbow[0], wrist[1]-elbow[1]
        length = math.hypot(dx, dy)
        if length > 1e-6:
            nx, ny = -dy/length, dx/length
            a = (elbow[0]+nx*radii[1]*.30, elbow[1]+ny*radii[1]*.30)
            b = (wrist[0]+nx*radii[2]*.30, wrist[1]+ny*radii[2]*.30)
            ink.taper(a, b, radii[1]*.20, radii[2]*.12, fold, False)


def bare_arm(ink, shoulder, elbow, wrist, *, skin, outline,
             radii=(.145, .12, .08), edge=.022):
    """Bare upper arm/forearm; caller layers the identity's short sleeve above."""
    shoulder, elbow, wrist = _points(shoulder, elbow, wrist)
    for extra, color in ((edge, outline), (0., skin)):
        ink.taper(shoulder, elbow, radii[0]+extra, radii[1]+extra, color)
        ink.taper(elbow, wrist, radii[1]+extra*.7, radii[2]+extra*.7, color, False)


def forearm(ink, elbow, wrist, *, skin, outline, radii=(.12, .08), edge=.022):
    _segment(ink, elbow, wrist, *radii, skin, outline, edge, False)


def trouser_leg(ink, hip, knee, ankle, *, fill='616063', outline='080505',
                radii=(.225, .19, .18), edge=.025):
    """Two posed trouser segments. Ankle is not the sole; shoe is separate."""
    hip, knee, ankle = _points(hip, knee, ankle)
    for extra, color in ((edge, outline), (0., fill)):
        ink.taper(hip, knee, radii[0]+extra, radii[1]+extra, color)
        ink.taper(knee, ankle, radii[1]+extra, radii[2]+extra, color, False)


def shoe(ink, ankle, *, roll=0., side=1, scale=1., fill='e9e6de',
         outline='080505', detail='655f62'):
    """Existing ankle-origin shoe contour with an explicit independent roll."""
    (ankle,) = _points(ankle)
    if side not in (-1, 1) or not all(math.isfinite(v) for v in (roll, scale)) or scale <= 0:
        raise ValueError('Explicit shoe side, finite roll and positive uniform scale required')
    ink.push(*ankle, roll, side*scale/200, scale/200)
    try:
        ink.p('M-31 -6 Q-3 3 29 -12 Q46 9 63 16 Q73 18 70 34 Q64 47 -29 41 Q-40 37 -31 -6Z', fill, 4.8, outline)
        ink.p('M-32 30 Q33 38 69 28 M26 2 L14 13 M36 9 L23 18', None, 2.2, detail)
    finally:
        ink.pop()
