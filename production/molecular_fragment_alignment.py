"""Bounded native silhouette alignment for measured molecular fragment owners.

The target is a measured approximate source silhouette edge, not a raster
texture. All translations are applied to actual Blender mesh parents.
No geometry, particle identities, cut signs, or camera motion is changed.
"""
import numpy as np
from mathutils import Vector
from bisect import bisect_right

# Source crop grid: upper fragments' lowest edge, lower fragments' highest
# edge. Pixel values are approximate measurements at the listed exact frames.
# Cutoff frames are independently recorded in fragment_visibility_keys.json.
_KEYS={
 ('strawberry',72):('bottom',1470,((1480,585.),(1490,475.),(1495,440.),(1500,365.),(1505,310.)),1506),
 ('watermelon',81):('bottom',1543,((1553,585.),(1563,435.),(1567,425.),(1572,385.),(1577,310.)),1578),
 ('strawberry',81):('top',1615,((1620,1220.),(1624,1300.),(1629,1400.),(1630,1410.),(1635,1515.)),1636),
 ('watermelon',90):('top',1681,((1686,1240.),(1690,1300.),(1695,1400.),(1700,1510.),(1701,1520.)),1702),
}
def _ease(t):
    t=max(0.,min(1.,float(t)));return t*t*(3.-2.*t)

def _target(knots,f):
    if f<=knots[0][0]:return knots[0][1]
    if f>=knots[-1][0]:return knots[-1][1]
    i=bisect_right([x[0] for x in knots],f)-1
    a,b=knots[i],knots[i+1];u=_ease((f-a[0])/(b[0]-a[0]))
    return a[1]+(b[1]-a[1])*u

def align_observed_molecular_fragment(parent,camera,film,owner,frame):
    key=_KEYS.get((film,int(owner)))
    if not key:return False
    mode,first,knots,last=key
    if not first<frame<last:return False
    weight=_ease((frame-first)/(knots[0][0]-first))
    rot=camera.rotation_euler.to_matrix()
    inv=np.asarray(rot.transposed(),dtype=np.float64)
    parent_mat=np.asarray(parent.rotation_euler.to_matrix(),dtype=np.float64)@np.diag(tuple(parent.scale))
    origin=np.asarray(tuple(parent.location-camera.location),dtype=np.float64)
    focal=1080.*camera.data.lens/camera.data.sensor_width
    best=None
    for ob in parent.children:
        if ob.type!='MESH' or not str(ob.get('micro_role','')).startswith('atom_'):continue
        data=ob.data;n=len(data.vertices)
        if not n:continue
        coords=np.empty(n*3,dtype=np.float32);data.vertices.foreach_get('co',coords)
        basis=np.asarray(ob.matrix_basis,dtype=np.float64)
        world=(coords.reshape(-1,3)@basis[:3,:3].T+basis[:3,3])@parent_mat.T+origin
        view=world@inv.T;depth=-view[:,2]
        valid=depth>.05
        if not valid.any():continue
        v=view[valid];z=depth[valid];x=540.+focal*v[:,0]/z;y=960.-focal*v[:,1]/z
        on=(x>=-50.)&(x<=1130.)
        if not on.any():continue
        ys=y[on];zs=z[on];i=int(np.argmax(ys) if mode=='bottom' else np.argmin(ys))
        val=float(ys[i]);dep=float(zs[i])
        if best is None or (val>best[0] if mode=='bottom' else val<best[0]):best=(val,dep)
    if best is None:return False
    target=_target(knots,frame);dy=(best[0]-target)*best[1]/focal
    # No teleport; entry is eased. Exact source cutoff is handled separately.
    dy=max(-1.5,min(1.5,dy))*weight
    parent.location+=rot@Vector((0.,dy,0.))
    parent['R17_FRAGMENT_EDGE_EVIDENCE']=(best[0],target,dy)
    return True
