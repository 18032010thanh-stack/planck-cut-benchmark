"""Inactive native path assembly; no Blender, scene, frame dispatch or poses.

All points are explicit projected drawing points, in the pending identities'
normalized units (200 illustration units = 1). The caller owns native Cel
depth/layers and the fixed-anatomy world solution. This module never solves,
stretches, interpolates or invents a joint. Pass already selected head/hand/
outfit callbacks; no candidate is silently declared visually approved.
"""
import math

from production.pending_uphill_actor import native_limb_parts as limbs

STATUS = 'INACTIVE_DRAWING_PREPARATION_NO_SCENE_INTEGRATION'
PALETTES = {
    'driver': {'skin': 'dca286', 'line': '080505', 'cloth': 'd10000', 'fold': 'dd2b12'},
    'passenger': {'skin': 'c78f82', 'line': '0d0908', 'cloth': '294b1e', 'fold': '213a18'},
    'girl': {'skin': 'f2c9ba', 'line': '634035', 'cloth': 'e3e9e6', 'fold': 'b0bcb8'},
    'pickup': {'skin': 'c68b54', 'line': '100c0b', 'cloth': 'f1f900', 'fold': 'e0e812'},
}


def _point(value):
    if value is None or len(value) != 2:
        raise ValueError('An explicit observed or projected point is required')
    point = tuple(float(v) for v in value)
    if not all(math.isfinite(v) for v in point):
        raise ValueError('Drawing points must be finite')
    return point


def _positive(*values):
    if not all(math.isfinite(v) and v > 0 for v in values):
        raise ValueError('Explicit positive uniform scales/radii required')


def _chain(*values):
    points = tuple(_point(p) for p in values)
    if any(math.dist(a, b) < 1e-6 for a, b in zip(points, points[1:])):
        raise ValueError('Collapsed projection needs a separately authored view')
    return points


def attach(ink, draw, origin, *, scale=1., roll=0.):
    """Place an existing drawing at its neck/wrist/shoulder origin.

    Uniform scale only. Scale must come from the later calibrated native
    projection; this helper does not fit a source box or change anatomy.
    """
    origin = _point(origin)
    _positive(scale)
    if not callable(draw) or not math.isfinite(roll):
        raise ValueError('Explicit drawing callback and finite roll required')
    ink.push(*origin, roll, scale)
    try:
        draw(ink)
    finally:
        ink.pop()


def head_and_garment(ink, *, head, outfit, neck, scale=1., roll=0.,
                     outfit_options=None):
    """Reuse one identity's actual head and torso, with its collar on top.

    Suitable existing outfit callbacks: driver_outfit, passenger_outfit,
    girl_outfit and pickup_outfit. Head/outfit share a neck and uniform scale.
    Arms/hands remain independent layers so native occluders can separate them.
    For driver effort, use driver_effort.draw_layer instead of a full torso.
    """
    options = dict(outfit_options or {})
    if 'part' in options or not callable(head) or not callable(outfit):
        raise ValueError('Head and torso callbacks required; part is fixed')
    def draw(local_ink):
        head(local_ink)
        outfit(local_ink, part='torso', **options)
    attach(ink, draw, neck, scale=scale, roll=roll)


def long_arm(ink, *, shoulder, elbow, wrist, radii=(.18, .165, .145)):
    """Red driver's posed sleeve, without a hand or hidden joint inference."""
    points = _chain(shoulder, elbow, wrist)
    _positive(*radii)
    p = PALETTES['driver']
    limbs.long_sleeve(ink, *points, fill=p['cloth'], outline=p['line'],
                     fold=p['fold'], radii=radii)


def short_arm(ink, identity, *, outfit, shoulder, elbow, wrist,
              sleeve_scale=1., radii, outfit_options=None):
    """Explicit bare arm + that identity's own shoulder-origin short sleeve.

    No hidden elbow is synthesized. If only a forearm fragment is visible,
    use forearm_fragment. Sleeve orientation follows the supplied upper arm;
    its width/length are uniformly scaled, never fitted by axial stretching.
    Radii are required: the girl's own projected proportions cannot silently
    inherit a generic male limb width.
    """
    if identity not in ('passenger', 'girl', 'pickup') or not callable(outfit):
        raise ValueError('An existing short-sleeve identity is required')
    shoulder, elbow, wrist = _chain(shoulder, elbow, wrist)
    _positive(sleeve_scale, *radii)
    dx, dy = elbow[0]-shoulder[0], elbow[1]-shoulder[1]
    if math.hypot(dx, dy) < 1e-6:
        raise ValueError('Collapsed upper-arm projection needs a separate view')
    options = dict(outfit_options or {})
    if 'part' in options:
        raise ValueError('part is fixed to sleeve')
    p = PALETTES[identity]
    limbs.bare_arm(ink, shoulder, elbow, wrist, skin=p['skin'],
                   outline=p['line'], radii=radii)
    attach(ink, lambda k: outfit(k, part='sleeve', **options), shoulder,
           scale=sleeve_scale, roll=math.atan2(dy, dx)-math.pi/2)


def forearm_fragment(ink, identity, *, start, wrist, radii=(.12, .08)):
    """Visible bare fragment; start may be an occlusion edge, not an elbow."""
    start, wrist = _point(start), _point(wrist)
    _positive(*radii)
    p = PALETTES[identity]
    limbs.forearm(ink, start, wrist, skin=p['skin'], outline=p['line'], radii=radii)


def trouser_segments(ink, *, hip, knee, ankle, radii=(.225, .19, .18)):
    """Existing fixed-joint construction for a later verified footwell pose.

    Does not infer pedal identity or draw a shoe. U19 uses its observed
    foreground fragment instead; its hidden hip/knee/ankle are not measured.
    """
    points = _chain(hip, knee, ankle)
    _positive(*radii)
    limbs.trouser_leg(ink, *points, radii=radii)
