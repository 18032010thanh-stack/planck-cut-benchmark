"""R11 source-scoped first cellulose Z fragment. Native mesh, no screen plane."""
from mathutils import Euler,Vector


def _ease(x):
    x=max(0.,min(1.,float(x)))
    return x*x*(3.-2.*x)


def apply_first_cellulose_departure(parent, film, owner, age, top_z, screen_right):
    """Keep S54/W63's upper fragment close while it pivots and lifts away.

    The supplied source shows the fragment's lowest corner near the retained
    top throughout the first following Y pass. R10's generic Z launch removed
    it too early. The same absolute owner clock governs current and history.
    Values are a bounded geometric initializer, pending native image QA.
    """
    if int(owner)!=(54 if film=='strawberry' else 63):
        return False
    age=max(0.,float(age))
    w=_ease(age/.72)
    rotation=Euler((.12*w,.36*w,0.),'XYZ')
    rot=rotation.to_matrix()
    parent.rotation_euler=rotation
    min_z=None
    for obj in parent.children:
        if obj.type!='MESH' or obj.name.startswith('CUT_VOLUME_OUTLINE'):
            continue
        for corner in obj.bound_box:
            local=obj.matrix_basis@Vector(corner)
            scaled=Vector(tuple(local[i]*parent.scale[i] for i in range(3)))
            z=(rot@scaled).z
            min_z=z if min_z is None else min(min_z,z)
    if min_z is None:
        return False
    gap=.025*w+.28*_ease((age-1.02)/.5)+1.9*max(0.,age-1.42)**2
    offset=-.27*w-.38*max(0.,age-1.0)
    parent.location=Vector(screen_right)*offset
    parent.location.z=float(top_z)+gap-min_z
    parent['R11_SOURCE_FIRST_CELLULOSE_Z']=True
    return True
