"""Native sparse source landmark calibration. No reference raster or screen mesh.

The fitted coordinates are fixed canonical 3D atom positions. Every adjusted
atom keeps its original first future discard owner. Camera translations are
continuous and bounded to the inspected molecule passage. The fitted sphere
positions describe the reference illustration, not a chemical simulation.
"""
import json
from pathlib import Path
from bisect import bisect_right
_DATA=json.loads(Path(__file__).with_suffix('.json').read_text())
_ATOMS={(int(r['cluster']),int(r['atom'])):r for r in _DATA['landmarks']}
def _owner(p):
    lo=[-1.]*3;hi=[0.]*3
    if any(not lo[i]<=p[i]<=hi[i] for i in range(3)):return -1
    for n,i,neg in ((85,1,True),(86,0,False),(87,2,False),(88,1,True),
                    (89,0,True),(90,2,False),(91,1,False),(92,0,True),(93,2,False)):
        m=(lo[i]+hi[i])*.5
        if (p[i]<=m if neg else p[i]>m):
            if neg:hi[i]=m
            else:lo[i]=m
        else:return n
    return 94
def calibrated_atom(cluster,atom,kind,p,radius):
    row=_ATOMS.get((int(cluster),int(atom)))
    if row is None:return p,radius
    assert row['kind']==kind and max(abs(x-y) for x,y in zip(p,row['original_position']))<.00001, 'Molecular source layout changed'
    assert _owner(p)==_owner(row['position'])==row['watermelon_discard_owner']
    assert (int(cluster),int(atom)) not in ((13,0),(13,7))
    return tuple(row['position']),float(row['radius'])
def _smooth(t):
    t=max(0.,min(1.,float(t)));return t*t*(3.-2.*t)
def _sample(keys,frame):
    i=max(0,min(len(keys)-2,bisect_right([r[0] for r in keys],frame)-1))
    a,b=keys[i],keys[i+1]
    t=_smooth((frame-a[0])/max(1.,b[0]-a[0]))
    return tuple((1-t)*x+t*y for x,y in zip(a[1],b[1]))
def apply_molecular_camera(camera,film,frame):
    fit=_DATA['camera_fit'].get(film)
    if not fit:return False
    first,last=(1525,1565) if film=='strawberry' else (1596,1634)
    if not first<frame<last:return False
    from mathutils import Vector
    keys=[(first,(0.,0.,0.))]+[(r['frame'],r['local_displacement']) for r in fit]+[(last,(0.,0.,0.))]
    camera.location-=camera.rotation_euler.to_matrix()@Vector(_sample(keys,frame))
    camera['R15_molecular_landmark_camera']=True
    return True
def apply_upper_molecular_fragment(parent,camera,film,owner,frame):
    """Translate S75/W84's native upper cube using approximate visible cage anchors.

    S follows the corresponding observed W motion; source occlusion limits
    exact corner extraction. The final anchor exits above the visible field.
    No change to rotation, scale, atom identities or history lifetime.
    """
    if film=='strawberry':
        if int(owner)!=75:return False
        first,knots,last=1525,((1534,(505.,620.)),(1539,(475.,520.)),(1544,(460.,410.)),(1545,(455.,380.))),1546
    else:
        if int(owner)!=84:return False
        first,knots,last=1596,((1605,(505.,620.)),(1609,(475.,520.)),(1614,(460.,410.)),(1615,(455.,380.))),1616
    if not first<frame<last:return False
    from mathutils import Vector
    # Z cut follows two orthogonal cuts of the canonical unit field.
    half=.5*2.**(2./3.)
    local=Vector((half,-half,0.))
    local=Vector(tuple(local[i]*parent.scale[i] for i in range(3)))
    point=parent.location+parent.rotation_euler.to_matrix()@local
    rot=camera.rotation_euler.to_matrix();v=rot.transposed()@(point-camera.location)
    depth=-v.z
    if depth<=.015:return False
    focal=1080.*camera.data.lens/camera.data.sensor_width
    x,y=_sample(knots,frame)
    correction=Vector(((x-540.)*depth/focal-v.x,(960.-y)*depth/focal-v.y,0.))
    # Smoothly enter the observed trajectory at the first reliable corner.
    weight=_smooth((frame-first)/(knots[0][0]-first))
    if correction.length>1.7:correction*=1.7/correction.length
    parent.location+=rot@correction*weight
    parent['R15_upper_fragment_anchor']=(x,y)
    return True
