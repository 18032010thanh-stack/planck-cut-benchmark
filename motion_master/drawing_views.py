"""Measured native 2D work-head candidates; no raster or generated imagery.

These are view drawings, not replacement anatomy. A scene binds the physical
head anchor and neck; this module supplies a pitched skull/face drawing with a
lowered gaze and a closed mouth. Unknown source eyes remain unspecified in the
rear view, which never calls these profiles. No default ink routine is edited.
"""
from contextlib import contextmanager
import ink

VERSION = 'work-head-views-04-candidate'


def _down_eye(x, y, width=1., far=False):
    ink.push(x, y, 0, width, 1)
    ink.p('M-26 -10 Q-8 -15 22 -11', None, 3.1)
    ink.p('M-25 -4 Q-6 -8 23 -3 L20 13 Q4 19 -19 12Z', ink.K)
    # The source has a dark lower-looking eye mass, without a white glint or
    # an invented blink. A small lid accent remains separated from the brow.
    ink.p('M-23 17 Q-5 14 18 18', None, 1.5)
    ink.pop()


def draw_work_head(spec):
    profile = spec['id']
    if profile not in ('work.down_front.v03', 'work.down_threequarter.v03',
                       'work.down_profile.v03'):
        raise ValueError(('unknown measured head drawing', profile))
    yaw = float(spec.get('yaw', .24))
    ink.push(float(spec.get('offset_x', 0)), float(spec.get('offset_y', 7)))
    if profile == 'work.down_profile.v03':
        # Native right profile with a lowered nose/chin axis; its mirror is a
        # separate physical-facing placement owned by the scene adapter.
        ink.p('M-64 -24 L56 -26 Q72 -8 71 25 L96 53 Q101 61 79 65 L82 83 Q72 108 36 122 Q9 129 -24 102 L-47 72Z', ink.SK, 4.6)
        ink.p('M-60 -20 L-24 -12 -19 61 Q-12 91 36 119 L13 124 Q-17 113 -38 91 L-49 62Z', ink.SH)
        ink.p('M-75 16 L-82 -55 Q-74 -99 -35 -111 Q12 -125 52 -96 L82 -61 74 -20 57 -10 46 -33 -4 -21 -50 -27 -53 15Z', '2a1711', 5.0)
        ink.p('M-76 -52 Q-65 -91 -32 -105 Q6 -118 35 -98 L5 -70 -3 -27 -47 -31 -51 9Z', '361e18')
        ink.p('M-51 18 Q-72 12 -68 43 Q-62 61 -48 49', ink.SK, 2.3)
        _down_eye(45, 36, .73)
        ink.p('M70 69 Q79 74 86 70', None, 2.1)
        ink.p('M42 88 Q57 95 76 88', None, 2.8)
        ink.p('M49 102 Q59 99 66 101', None, 1.3)
        ink.pop()
        return
    if yaw < 0:
        ink.push(0, 0, 0, -1, 1)
    u = abs(yaw)
    threequarter=profile=='work.down_threequarter.v03'
    if not 0 <= u <= .95:
        raise ValueError(('head yaw outside authored 2D view range', yaw))
    # The front and three-quarter views share a pitched cranium, closed jaw
    # and hair silhouette. Turning compresses the far facial side in drawing
    # space; all physical joints/neck/contacts remain in scene metres.
    view_width=1.16 if threequarter else 1.08
    ink.push(0, 0, 0, (1-.08*u)*view_width, 1)
    ink.p('M-72 16 Q-90 4 -87 36 Q-84 56 -69 51Z', ink.SH, 3.8)
    if u < .5:
        ink.p('M71 20 Q87 13 84 39 Q82 57 68 53Z', ink.SH, 3.5)
    if threequarter:
        # A turned nose breaks the contour and the near cheek remains broad.
        # Reusing the frontal oval here was the measured narrow-head failure.
        ink.p(f'M-75 -26 L72 -23 71 31 {88+28*u} 54 Q{96+22*u} 62 {76+12*u} 68 L{66+8*u} 76 Q{40+22*u} 107 {4+31*u} 128 Q{-11+28*u} 129 {-32+14*u} 109 L-62 78 Q-73 54 -75 -26Z', ink.SK, 4.5)
    else:
        ink.p(f'M-75 -26 L72 -23 71 31 {66+8*u} 72 Q{40+22*u} 107 {4+31*u} 128 Q{-11+28*u} 129 {-32+14*u} 109 L-62 78 Q-73 54 -75 -26Z', ink.SK, 4.5)
    ink.p(f'M-72 -18 L-27 -15 Q-18 38 {-4+24*u} 75 Q{12+25*u} 104 {5+31*u} 124 Q{-12+28*u} 125 {-31+14*u} 105 L-59 75Z', ink.SH)
    crown=22 if threequarter else 0
    ink.p(f'M-77 22 L-83 {-51-crown*.3} Q-80 {-91-crown} -43 {-108-crown} Q-8 {-125-crown} 35 {-108-crown} L84 {-65-crown*.5} 80 17 68 28 62 0 {17+18*u} -5 {1+19*u} 3 {-22+12*u} -8 -65 -11 -66 22Z', '2a1711', 5.0)
    ink.p(f'M-77 {-51-crown*.3} Q-72 {-88-crown} -40 {-102-crown} Q-6 {-118-crown} 28 {-104-crown} L{7+14*u} -68 {7+18*u} -4 {-20+12*u} -12 -61 -16 -65 16Z', '361e18')
    eye_shift=(55 if threequarter else 27)*u
    _down_eye(eye_shift-34, 39, 1-.07*u)
    _down_eye(eye_shift+34-7*u, 39, 1-.62*u, far=True)
    ink.p(f'M{17+31*u} 64 Q{25+31*u} 72 {17+31*u} 75', None, 1.7)
    ink.p(f'M{-7+34*u} 78 Q{1+34*u} 83 {10+34*u} 78', None, 1.9)
    ink.push((45*u+10) if threequarter else 29*u, 97)
    ink.p('M-31 -1 Q-9 13 26 2 L31 -2', None, 2.9)
    ink.p('M-11 14 Q0 11 11 13', None, 1.3)
    ink.pop();ink.pop()
    if yaw < 0:
        ink.pop()
    ink.pop()


@contextmanager
def scoped_work_head(spec, structure_module):
    """Replace only this actor's head draw; restore shared routines on errors."""
    if not spec:
        yield
        return
    previous_face, previous_profile = ink.face, structure_module.prof
    previous_viseme=ink.viseme
    if spec['id']=='work.down_away.v04':
        # Reuse the existing native rear skull and nape. The physical head
        # anchor, pitched placement and side body remain owned by the pose.
        # Saving this callback before the scope avoids recursive face calls.
        try:
            ink.face=lambda *a,**kw: previous_face('back',0,0,0,0,0)
            structure_module.prof=lambda *a,**kw: previous_face('back',0,0,0,0,0)
            yield
        finally:
            ink.face, structure_module.prof = previous_face, previous_profile
        return
    if spec['id']=='work.calm_profile.v03':
        try:
            ink.viseme='closed'
            structure_module.prof=lambda *a,**kw: previous_profile(False,0,'calm')
            yield
        finally:
            ink.viseme=previous_viseme
            structure_module.prof=previous_profile
        return
    try:
        ink.face = lambda *a, **kw: draw_work_head(spec)
        structure_module.prof = lambda *a, **kw: draw_work_head(spec)
        yield
    finally:
        ink.face, structure_module.prof = previous_face, previous_profile
