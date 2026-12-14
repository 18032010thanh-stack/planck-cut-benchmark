"""R27 source-measured native cutter projection controls.

Measured from recovered original MP4s at the exact zero-based frames.
No source raster, image texture, screen-space overlay, or video playback.
Both steel endpoints are the visible top heel corners (occluded/offscreen
corners are bounded estimates). Purple-beam leading edges were fitted from
broad blue/luminance gradients, then visually checked against source.
All points are unprojected onto the actual native cutting plane.
"""
from math import atan2
from steel_knife_controller import curve_value

# frame, near heel x/y (local +Y), far heel x/y (local -Y).
# R25 incorrectly used the far x/y as the near corner. Fit the two corners
# of the SAME physical edge, including their separation, on the Z plane.
STEEL={
 'strawberry':(48,(
 (1062,-760,1710,-330,1590),(1064,-120,1630,300,1500),
 (1066,170,1545,610,1430),(1068,455,1435,890,1320),
 (1069,690,1360,1040,1270),(1070,900,1320,1190,1230),
 (1071,1000,1275,1380,1175),(1074,1810,1040,2150,950),
 (1079,3300,660,3660,560))),
 'watermelon':(57,(
 (1155,-650,1720,-210,1600),(1156,-205,1665,220,1540),
 (1158,95,1570,490,1455),(1160,345,1470,735,1350),
 (1161,490,1415,885,1310),(1162,685,1360,1040,1260),
 (1163,895,1305,1255,1205),(1164,1060,1260,1440,1160),
 (1167,1770,1065,2130,955),(1172,3200,690,3540,590)))}
# Absolute source leading edge: y at x540, slope dy/dx.
BEAMS={
 'strawberry':(131,2113,2115,2124,(
 (2115,206,-.148),(2116,284,-.160),(2117,395,-.166),
 (2118,524,-.202),(2119,659,-.226),(2120,806,-.250),
 (2121,959,-.286),(2122,1112,-.316),(2123,1277,-.334),
 (2124,1427,-.394),(2125,1578,-.415),(2126,1734,-.435),
 (2127,1900,-.455),(2128,2070,-.465))),
 'watermelon':(140,2158,2160,2169,(
 (2160,200,-.142),(2161,278,-.160),(2162,386,-.160),
 (2163,518,-.190),(2164,662,-.220),(2165,812,-.244),
 (2166,971,-.280),(2167,1133,-.316),(2168,1304,-.340),
 (2169,1457,-.376),(2170,1620,-.400),(2171,1785,-.420),
 (2172,1955,-.440),(2173,2125,-.460)))}

def _value(rows,col,frame):
    return curve_value(tuple((r[0],r[col]) for r in rows),float(frame))

def _point(cam,axis,plane,x,y):
    from mathutils import Vector
    focal=1080.*cam.data.lens/cam.data.sensor_width
    ray=cam.rotation_euler.to_matrix()@Vector(((x-540.)/focal,(960.-y)/focal,-1.))
    if abs(ray[axis])<1e-7:return None
    d=(plane-cam.location[axis])/ray[axis]
    if d<=.08 or d>60.:return None
    return cam.location+ray*d

def fit_steel(shot,ob,frame,owner,plane,basis,half_length,back):
    """Return the width and roll of a true native Z-heel fit, or None."""
    from mathutils import Vector,Matrix
    cut,rows=STEEL[shot.film]
    if owner!=cut or not rows[0][0]<=frame<=rows[-1][0]:return None
    pts=[_point(shot.cam,2,plane+back,_value(rows,i,frame),_value(rows,i+1,frame)) for i in (1,3)]
    if any(p is None for p in pts):return None
    side=pts[0]-pts[1]
    if side.dot(basis.col[1])<=0.:return None
    width=side.length
    if not .24<=width<=3.5:return None
    roll=atan2(-side.dot(basis.col[0]),side.dot(basis.col[1]))
    rotation=basis@Matrix.Rotation(roll,3,'Z')
    ob.rotation_euler=rotation.to_euler()
    ob.location=(pts[0]+pts[1])*.5-rotation@Vector((-half_length,0.,back))
    return width,roll

def fit_late_beam(shot,ob,frame,count,stage):
    """Constrain the native X-plane beam by two measured optical points.

    The beam stays on the physical current/next cut plane. The orientation
    is fitted in that plane, so the moving edge stays straight in 3D.
    Before the first observed X sweep the previous Z beam is offscreen.
    Post-last-measurement tail is a monotonic extrapolation for exit only.
    """
    if stage!='proton':return False
    from mathutils import Vector,Matrix
    owner,hide_from,start,last,rows=BEAMS[shot.film]
    if hide_from<=frame<start:
        ob.hide_render=True
        ob['beam_motion_mode']='R27_source_offscreen_previous_Z'
        return True
    if not start<=frame<=rows[-1][0]:return False
    axis=0;plane=shot.steel_knife_controller._normal_plane(shot,owner,axis,count,stage)
    y=_value(rows,1,frame);slope=_value(rows,2,frame)
    p=_point(shot.cam,axis,plane,70.,y-470.*slope)
    q=_point(shot.cam,axis,plane,1010.,y+470.*slope)
    if p is None or q is None:return False
    long=(q-p).normalized();norm=Vector((1.,0.,0.));sweep=norm.cross(long)
    if sweep.z<0.:long=-long;sweep=-sweep
    if abs(sweep.z)<.65:return False
    width=.34
    midpoint=(p+q)*.5
    ob.rotation_euler=Matrix((long,sweep,norm)).transposed().to_euler()
    ob.location=midpoint-sweep*(width*.5)
    ob.scale=(max(.60,min(2.0,(q-p).length*.70/4.)),width/.34,1.)
    ob.hide_render=False
    ob['beam_owner_cut']=owner
    ob['beam_motion_mode']='R27_source_two_point_native_X'
    return True
