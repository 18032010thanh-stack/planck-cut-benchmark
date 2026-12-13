"""Source-constrained native softboxes for cut fruit and full cell-wall caps.

The reflection source is a real area light. Its radiance is preserved while
moving the observed white footprint onto the cut cap. This helper is applied
after the renderer restores the ordinary light, so seeks are deterministic.
It never changes the accepted R08 cell light or any hybrid/particle stage.
"""

FRUIT_CENTER = (-3.655, 4.150007580266497, 2.2026550093158934)
FRUIT_SIZE = (4.14162572427727, 1.2131338021057245)
# Actual R08 wall glare has effective radius1.832 for physical radius1.5.
# Keep the existing lamp size/power at the same source-surface distance and
# move its footprint. This avoids transferring a close-lamp halo to a far
# lamp with a very different angular size and peak specular response.
WALL_CENTER = (-2.878707982711937, 3.5998384943896897, 2.182954187992084)
WALL_SIZE = 3.0


def smooth_between(a, b, value):
    t = max(0.0, min(1.0, (value-a)/(b-a)))
    return t*t*(3.0-2.0*t)


def apply_cut_surface_reflections(rim, film, count, phase, stage):
    """Bounded continuous entrance/exit around the inspected source stages."""
    rim['R09_CUT_REFLECTION_WEIGHT'] = 0.0
    rim['R09_CUT_REFLECTION_SCOPE'] = 'none'
    # size_y is inactive for a disk, but resetting it prevents an irrelevant
    # rectangle dimension from persisting after a backward/forward seek.
    if rim.data.shape == 'DISK':
        rim.data.size_y = .25
    if film != 'watermelon':
        return False
    q = float(count) + max(0.0, min(1.0, float(phase)))
    if stage == 'fruit':
        weight = smooth_between(2.5, 4.0, q) * (1.0-smooth_between(7.0, 9.0, q))
        center = FRUIT_CENTER
        width, height = FRUIT_SIZE
        scope = 'watermelon_cut_fruit'
    elif stage == 'cell_wall':
        weight = smooth_between(54.0, 55.0, q) * (1.0-smooth_between(61.0, 63.0, q))
        center = WALL_CENTER
        width = WALL_SIZE
        height = None
        scope = 'watermelon_full_cell_wall'
    else:
        return False
    if weight <= 0.0:
        return False
    from common import look_at
    original = tuple(rim.location)
    old_width = float(rim.data.size)
    old_height = float(rim.data.size_y)
    rim.location = tuple(a+(b-a)*weight for a,b in zip(original,center))
    rim.data.size = old_width+(width-old_width)*weight
    if height is not None:
        rim.data.shape = 'RECTANGLE'
        rim.data.size_y = old_height+(height-old_height)*weight
        ratio = float(rim.data.size)*float(rim.data.size_y)/(old_width*old_height)
    else:
        rim.data.shape = 'DISK'
        ratio = (float(rim.data.size)/old_width)**2
    rim.data.energy *= ratio
    look_at(rim, (0.0,0.0,0.0))
    rim['R09_CUT_REFLECTION_WEIGHT'] = weight
    rim['R09_CUT_REFLECTION_SCOPE'] = scope
    return True
