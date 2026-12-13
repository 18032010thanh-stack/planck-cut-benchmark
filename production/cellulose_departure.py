"""R11 source-scoped first cellulose Z fragment. Native mesh, no screen plane."""
from mathutils import Euler,Vector,Matrix


def _ease(x):
    x=max(0.,min(1.,float(x)))
    return x*x*(3.-2.*x)


def apply_first_cellulose_departure(parent, film, owner, age, top_z, screen_right, camera, frame):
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
    rotation=Euler((.12*w,.14*w,-.06*w),'XYZ')
    # Source S1198 lower edge slopes down to the right; W1285's opposite
    # corner points down-left. R13 used one orientation for both.
    # Rotate the actual 3D fragment in the calibrated camera gauge.
    camrot=camera.rotation_euler.to_matrix()
    roll=(-.31 if film=='strawberry' else .28)*w
    rot=camrot@Matrix.Rotation(roll,3,'Z')@camrot.transposed()@rotation.to_matrix()
    parent.rotation_euler=rot.to_euler('XYZ')
    min_z=None
    corners=[]
    for obj in parent.children:
        if obj.type!='MESH' or obj.name.startswith('CUT_VOLUME_OUTLINE'):
            continue
        for corner in obj.bound_box:
            local=obj.matrix_basis@Vector(corner)
            scaled=Vector(tuple(local[i]*parent.scale[i] for i in range(3)))
            point=rot@scaled
            corners.append(point)
            z=point.z
            min_z=z if min_z is None else min(min_z,z)
    if min_z is None:
        return False
    gap=.025*w+.28*_ease((age-1.02)/.5)+1.9*max(0.,age-1.42)**2
    offset=(-.02 if film=='strawberry' else .35)*w-.38*max(0.,age-1.0)
    parent.location=Vector(screen_right)*offset
    parent.location.z=float(top_z)+gap-min_z
    # Actual reference grid measurements of the lower visible silhouette;
    # camera-space displacement is converted back to a native 3D parent pose.
    # Use only the observed early departing interval, no arbitrary late extrapolation.
    keys=((1176,1150.),(1186,650.),(1194,480.),(1198,450.),(1202,440.)) if film=='strawberry' else ((1264,1150.),(1274,650.),(1285,500.),(1288,440.),(1292,405.))
    if keys[0][0]<=frame<=keys[-1][0]:
        from steel_knife_controller import curve_value
        target=curve_value(keys,float(frame))
        camrot=camera.rotation_euler.to_matrix();inv=camrot.transposed()
        focal=1080.*camera.data.lens/camera.data.sensor_width
        projected=[]
        for corner in corners:
            p=inv@(parent.location+corner-camera.location)
            depth=-p.z
            if depth>.015:projected.append((960.-focal*p.y/depth,depth))
        if projected:
            bottom,depth=max(projected,key=lambda item:item[0])
            dy=max(-.65,min(1.40,(bottom-target)*depth/focal))
            parent.location+=camrot@Vector((0.,dy,0.))
    parent['R12_SOURCE_FIRST_CELLULOSE_Z']=True
    return True
