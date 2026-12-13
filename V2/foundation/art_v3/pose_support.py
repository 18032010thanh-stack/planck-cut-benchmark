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
from mathutils import Matrix,Vector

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
    bound={o.get('joint_id'):o for o in d.collection.objects
           if o.get('support_only') and o.get('depth_bound_to_exterior')}
    def bound_world(ob):
        # Hidden construction is excluded from viewport evaluation, so its
        # cached matrix_world can be stale. Evaluate the saved native location
        # curves explicitly, then use the same current body root transform.
        local=ob.location.copy();frame=d.scene.frame_current+d.scene.frame_subframe
        action=ob.animation_data.action if ob.animation_data else None
        if action:
            for fc in action.fcurves:
                if fc.data_path=='location':local[fc.array_index]=fc.evaluate(frame)
        return d.root.matrix_world@local
    return {name:list(bound_world(bound[name])) if name in bound else
            list(d.root.matrix_world@Vector(((p[0]-270)*d.unit,(480-p[1])*d.unit,0)))
            for name,p in data.items()}

def bind_exterior_push_arms(d,scene,frame,bake=True):
    """Bind newly authored flat sleeves to the visible prop exterior.

    A camera-facing drawing is allowed to reach in depth. The source drawing
    remains 2D: each new arm is a flat native fill/ink group, with a single
    uniform perspective compensation. Its projection is unchanged. This is
    not an old limb rotated or stretched into a new pose; the authored paths
    and hidden shoulder/elbow/wrist construction define the actual action.
    F303–305 and F310–311 declare this physical exterior-contact requirement.
    """
    spec=DATA['poses'].get(d.root.get('pose_support_id',''),{})
    binding=spec.get('exterior_contact')
    if not binding:return None
    if not binding['frames'][0]<=int(frame)<=binding['frames'][1]:
        raise ValueError('Exterior push arm evaluated outside authored interval')
    car=scene.objects.get(binding['object'])
    if car is None or car.type!='MESH':
        raise ValueError('Required intact outer prop mesh missing: '+binding['object'])
    bpy.context.view_layer.update()
    camera=scene.camera;cm=camera.matrix_world.copy();ci=cm.inverted()
    origin=cm.translation.copy();root_matrix=d.root.matrix_world.copy()
    root_inverse=root_matrix.inverted();depsgraph=bpy.context.evaluated_depsgraph_get()
    evaluated=car.evaluated_get(depsgraph);car_matrix=evaluated.matrix_world.copy()
    car_inverse=car_matrix.inverted();clearance=float(binding['clearance_m'])
    contacts=[];world_grips=[]
    joints=spec['joints']
    hidden={o.get('joint_id'):o for o in d.collection.objects if o.get('support_only')}
    def base_joint(name):
        p=joints[name]
        return root_matrix@Vector(((p[0]-270)*d.unit,(480-p[1])*d.unit,0))
    for arm in binding['arms']:
        group=d.groups[arm['group']]
        if 'exterior_authored_basis' not in group:
            group['exterior_authored_basis']=[v for row in group.matrix_basis for v in row]
        values=list(group['exterior_authored_basis'])
        basis=Matrix([values[i:i+4] for i in range(0,16,4)])
        original_wrist=base_joint(arm['wrist'])
        direction=(original_wrist-origin).normalized()
        local_origin=car_inverse@origin
        local_direction=(car_inverse.to_3x3()@direction).normalized()
        hit,point,normal,face=evaluated.ray_cast(local_origin,local_direction)
        if not hit:raise ValueError('Authored wrist misses visible car exterior: '+arm['wrist'])
        exterior=car_matrix@point
        wrist=exterior-direction*clearance
        ratio=(ci@wrist).z/(ci@original_wrist).z
        if not .75<ratio<1.025:
            raise ValueError('Exterior depth exceeds this authored reach: '+str(ratio))
        # Homothety about the camera preserves every authored contour's
        # perspective projection, including its line thickness. It is one
        # uniform XYZ scale, never a width/height deformation of a limb.
        desired_world=cm@Matrix.Scale(ratio,4)@ci@root_matrix@basis
        group.rotation_mode='QUATERNION';group.matrix_basis=root_inverse@desired_world
        group['exterior_contact_mesh']=car.name
        group['exterior_projection_scale']=ratio
        group['fresh_authored_depth_binding']=True
        if bake:
            for prop in ['location','rotation_quaternion','scale']:
                group.keyframe_insert(data_path=prop,frame=int(frame))
            for fc in group.animation_data.action.fcurves:
                for key in fc.keyframe_points:key.interpolation='LINEAR'
        # B is a hidden spatial guide. Its elbow reaches partway forward
        # while its wrist terminates at the actual visible outer panel.
        shoulder=base_joint(arm['shoulder']);elbow=base_joint(arm['elbow'])
        before=(elbow-shoulder).length;after=(original_wrist-elbow).length
        reach=before/max(before+after,1e-9)
        elbow_ratio=1-(1-ratio)*reach
        elbow=cm@(Matrix.Scale(elbow_ratio,4)@(ci@elbow))
        for name,target in [(arm['wrist'],wrist),(arm['elbow'],elbow)]:
            ob=hidden[name];ob.location=root_inverse@target
            ob['depth_bound_to_exterior']=True;ob['physical_contact_mesh']=car.name
            if bake:
                ob.keyframe_insert(data_path='location',frame=int(frame))
                for fc in ob.animation_data.action.fcurves:
                    for key in fc.keyframe_points:key.interpolation='LINEAR'
        world_grips.append(list(wrist))
        contacts.append({'joint':arm['wrist'],'group':arm['group'],'object':car.name,
                         'surface_world':list(exterior),'wrist_world':list(wrist),
                         'shoulder_world':list(shoulder),'elbow_world':list(elbow),
                         'clearance_m':clearance,'uniform_projection_scale':ratio,
                         'old_recess_depth_gap_m':(original_wrist-exterior).length,
                         'method':'fresh flat native artwork bound to visible outer panel'})
    bpy.context.view_layer.update()
    return {'frames':binding['frames'],'contacts':contacts,'grip_world_anchors':world_grips,
            'final_art':'native flat 2D curves; hidden construction not rendered'}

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
