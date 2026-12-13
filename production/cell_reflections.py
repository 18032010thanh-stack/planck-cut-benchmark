"""Native rear reflection source fitted to two actual watermelon cell caps.

The observed source480/780 cap-white regions constrain a single distant
softbox. Actual R07 images calibrate its finite-roughness footprint. This
changes a real 3D area light; cameras, flesh RGB, and strawberry are untouched.
"""

SOURCE_CENTER = (-10.0, 9.241640582839215, 5.589286714957165)
SOURCE_SIZE = 6.91689158818662
SOURCE_ENERGY_MULTIPLIER = (SOURCE_SIZE / 3.0) ** 2


def _smooth_between(a, b, value):
    u = max(0.0, min(1.0, (value-a)/(b-a)))
    return u*u*(3.0-2.0*u)


def apply_cell_reflections(rim, film, count, phase, stage):
    """Apply after the renderer resets its ordinary rim-light state.

    Source anchors are full-strength at W20 and W34. A smooth entrance after
    W15 and exit before the W42 wall stage preserve the preceding fruit and
    later wall/fiber lighting, with no counter-boundary light jump.
    """
    q = float(count) + max(0.0, min(1.0, float(phase)))
    weight = 0.0
    if film == 'watermelon' and stage in ('tissue', 'cells'):
        weight = _smooth_between(15.0, 18.0, q) * (1.0-_smooth_between(39.0, 42.0, q))
    rim['R08_CELL_REFLECTION_WEIGHT'] = weight
    if weight <= 0.0:
        return False
    from common import look_at
    initial = tuple(rim.location)
    rim.location = tuple((1.0-weight)*a + weight*b for a, b in zip(initial, SOURCE_CENTER))
    rim.data.shape = 'DISK'
    rim.data.size = (1.0-weight)*float(rim.data.size) + weight*SOURCE_SIZE
    rim.data.energy *= (1.0-weight) + weight*SOURCE_ENERGY_MULTIPLIER
    look_at(rim, (0.0, 0.0, 0.0))
    return True
