"""Preserve measured native object projections across a camera calibration.

The retained cube uses the corrected source-edge camera. Previously measured
S173 fragment poses and measured light-cutter passes used the R08 camera as
their world-coordinate gauge. A rigid transform into the corrected camera
frame preserves those independently verified projections and their depth.
No images, screen geometry, camera changes, scale changes or cut-clock changes.
"""
import json
from pathlib import Path
from mathutils import Euler,Vector

_DATA=json.loads(Path(__file__).with_suffix('.json').read_text())

def preserve_measured_projection(ob,camera,film,frame,kind,owner):
    if film!=_DATA['film'] or frame<2400 or frame>2700:return False
    if kind=='fragment' and int(owner) not in _DATA['scope']['fragment_owners']:return False
    if kind not in ('fragment','beam'):return False
    t=float(frame)/60;keys=_DATA['old_camera_keys'];before=keys[0];after=keys[-1]
    for row in keys:
        if row['time_s']<=t:before=row
        if row['time_s']>=t:after=row;break
    u=max(0.,min(1.,(t-before['time_s'])/max(.001,after['time_s']-before['time_s'])))
    a,b=before['camera'],after['camera']
    old_location=Vector(tuple((1-u)*x+u*y for x,y in zip(a['location'],b['location'])))
    old_rotation=Euler(tuple((1-u)*x+u*y for x,y in zip(a['rotation_euler_xyz_radians'],b['rotation_euler_xyz_radians'])),'XYZ').to_matrix()
    old_lens=(1-u)*a['focal_length_mm']+u*b['focal_length_mm']
    if abs(camera.data.lens-old_lens)>1e-3:raise RuntimeError('Camera gauge requires identical focal length')
    rotation=camera.rotation_euler.to_matrix()@old_rotation.transposed()
    ob.location=camera.location+rotation@(ob.location-old_location)
    ob.rotation_euler=(rotation@ob.rotation_euler.to_matrix()).to_euler('XYZ')
    ob['source_camera_gauge']='R08_measured_projection_preserved'
    return True
