"""Observed molecular cutter trajectories; native plane-preserving translation.

Coordinates are centerline samples from cyan-source optical segment fits in
the two supplied videos. Only observed passes are altered, with two-frame
continuous entrance/exit blending. No screen-aligned beam or source raster.
"""
from bisect import bisect_right

# (source frame, visible screen x, visible screen y), 1080x1920 native.
# Source line fits use the median of cyan edge detections, not the HUD.
_KEYS={
 'strawberry':{
  73:((1490,900.,1227.),(1494,900.,1538.)),
  74:((1502,100.,351.),(1506,100.,997.)),
  77:((1546,540.,195.),(1547,540.,271.),(1548,540.,391.)),
  83:((1636,540.,263.),(1637,540.,346.),(1638,540.,493.),(1639,540.,644.),(1640,540.,815.)),
  84:((1652,320.,1131.),(1656,320.,691.),(1660,720.,640.)),
 },
 'watermelon':{
  85:((1605,930.,841.),(1609,900.,1546.)),
  86:((1616,540.,198.),(1617,540.,281.),(1618,540.,408.),(1621,100.,1053.),(1625,930.,1360.)),
  92:((1701,540.,196.),(1702,540.,275.),(1703,540.,400.),(1704,540.,557.),(1705,540.,731.)),
  93:((1716,260.,1192.),(1720,540.,914.),(1724,720.,665.)),
 },
}
def _smooth(x):
    t=max(0.,min(1.,x));return t*t*(3.-2.*t)

def _sample(keys,frame):
    if frame<=keys[0][0]:return keys[0][1:]
    if frame>=keys[-1][0]:return keys[-1][1:]
    i=bisect_right([k[0] for k in keys],frame)-1
    a,b=keys[i],keys[i+1];u=(frame-a[0])/(b[0]-a[0])
    return tuple((1-u)*x+u*y for x,y in zip(a[1:],b[1:]))

def apply_measured_molecular_beam(ob,camera,film,frame,owner,axis):
    keys=_KEYS.get(film,{}).get(int(owner))
    if not keys or axis!=(1,0,2)[(int(owner)-1)%3]:return False
    frame=float(frame)
    weight=_smooth((frame-keys[0][0]+2.)/2.)*_smooth((keys[-1][0]+2.-frame)/2.)
    if weight<=0.:return False
    from mathutils import Vector
    x,y=_sample(keys,frame)
    focal=1080.*camera.data.lens/camera.data.sensor_width
    ray=camera.rotation_euler.to_matrix()@Vector(((x-540.)/focal,(960.-y)/focal,-1.))
    if abs(ray[axis])<1.e-6:return False
    depth=(ob.location[axis]-camera.location[axis])/ray[axis]
    if depth<=.015:return False
    hit=camera.location+ray*depth
    sweep=2 if axis!=2 else 1
    delta=max(-4.,min(4.,hit[sweep]-ob.location[sweep]))
    ob.location[sweep]+=weight*delta
    ob['R13_BEAM_SOURCE_OWNER']=int(owner)
    ob['R13_BEAM_ANCHOR_PX']=(x,y)
    return True
