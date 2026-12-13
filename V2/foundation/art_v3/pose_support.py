"""A+B construction data for native 2D artwork; never final visible geometry.

The support is an authored joint construction, not a character renderer. It
records the action line and the actual contact that determines world depth.
All contours are separately drawn in poses_ab.py; no limb is stretched from
another pose. Construction empties are hidden from render and export QA
landmarks through the same camera-facing transform as their finished drawing.
"""
import json
from pathlib import Path
import bpy
from mathutils import Vector

DATA=json.loads(Path(__file__).with_suffix('.json').read_text())

def attach(d,pose):
    spec=DATA['poses'][pose]
    d.root['pose_method']='A+B: joint construction, independent native 2D contours'
    d.root['pose_support_id']=pose
    d.root['preserve_drawn_proportions']=True
    d.root['construction_landmarks']=json.dumps(spec['joints'],sort_keys=True)
    d.root['construction_view']=spec['view']
    d.root['ground_contact_kind']=spec['contact_kind']
    d.root['sole_canvas_anchor']=spec['sole']
    d.root['grip_canvas_anchors']=[v for p in spec.get('grips',[]) for v in p]
    if 'support' in spec:
        d.root['support_canvas_anchor']=spec['support']
        d.root['support_contact_kind']=spec['support_kind']
    d.root['airborne']=spec.get('suspended',False)
    for name,point in spec['joints'].items():
        ob=bpy.data.objects.new(d.name+' CONSTRUCTION '+name,None)
        d.collection.objects.link(ob);ob.parent=d.root
        ob.location=((point[0]-270)*d.unit,(480-point[1])*d.unit,0)
        ob.hide_render=True;ob.hide_viewport=True
        ob['support_only']=True;ob['joint_id']=name
    return d

def world_landmarks(d):
    if 'construction_landmarks' not in d.root:return {}
    data=json.loads(d.root['construction_landmarks'])
    return {name:list(d.root.matrix_world@Vector(((p[0]-270)*d.unit,(480-p[1])*d.unit,0))) for name,p in data.items()}

def check_construction(d):
    """Check actual authored landmarks, rather than mirroring contour code."""
    spec=DATA['poses'][d.root['pose_support_id']]
    joints=spec['joints']; failures=[]
    for a,b in DATA['bones']:
        if a not in joints or b not in joints:continue
        length=((joints[a][0]-joints[b][0])**2+(joints[a][1]-joints[b][1])**2)**.5
        if length<6:failures.append('collapsed joint: '+a+' / '+b)
    if not spec.get('suspended') and 'knee' in spec['contact_kind']:
        ground=spec['sole'][1]
        if min(abs(joints[k][1]-ground) for k in ['knee_near','foot_far'] if k in joints)>35:
            failures.append('no knee or foot within support band')
    if failures:raise ValueError('; '.join(failures))
    return {'pose':d.root['pose_support_id'],'joint_count':len(joints),'status':'CONSTRUCTION_VALID; render QA required'}
