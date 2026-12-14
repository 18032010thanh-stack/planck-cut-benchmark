"""Isolated seated/control geometry candidate; no drawing or timeline writes.

Use with the repository on PYTHONPATH. The solver is ordinary Python; only
snapshot_controls() needs Blender and an already evaluated, existing ctx.
Vehicle -Y is forward. Joint index0 is root -X; index1 is root +X. Anchor
labels 'left'/'right' are target labels, NOT inferred anatomical hand names.
No identity, expression, blink, speech, action cycle or visual approval here.
"""
import math

from motion_master.action_templates import LENGTHS, solve_pose
from motion_master.solve import add, sub, mul, unit, length

VERSION = 'uphill.seated-controls.v01-candidate'
SPINE_M = .400
HEAD_LINK_M = .240


def _point(value):
    value = tuple(float(x) for x in value)
    if len(value) != 3 or not all(math.isfinite(x) for x in value):
        raise ValueError('Expected a finite metre-space point/vector')
    return value


def snapshot_controls(ctx, vehicle='hero'):
    """Read evaluated anchors; never evaluate animation or change the playhead.

    The caller first uses the authoritative baked scene/frame, or scene.evaluate
    in a later actor phase. Re-snapshot after every control-state change.
    Missing queue gear/pedals stay absent. No replacement geometry is created.
    """
    import bpy
    from mathutils import Vector

    if vehicle not in ('hero', 'pickup', 'skyline'):
        raise ValueError('Only the three supplied, unscaled hero/queue roots')
    root = ctx['cars'][vehicle]
    api = ctx['cabin'] if vehicle == 'hero' else ctx['cars'][vehicle+'_cabin']
    depsgraph = bpy.context.evaluated_depsgraph_get()
    matrix = root.evaluated_get(depsgraph).matrix_world.copy()
    basis = matrix.to_3x3()
    cols = [basis.col[i] for i in range(3)]
    if (max(abs(v.length-1) for v in cols) > 1e-6
            or max(abs(cols[i].dot(cols[j])) for i in range(3) for j in range(i)) > 1e-6
            or abs(basis.determinant()-1) > 1e-6):
        raise ValueError('Vehicle root must be rigid and metre-scale; do not stretch anatomy')
    inverse = matrix.inverted()

    def anchor(obj):
        control = obj.parent
        if control is None:
            raise ValueError('Interaction anchor needs its actual control/root parent')
        world = obj.evaluated_get(depsgraph).matrix_world.translation
        cm = control.evaluated_get(depsgraph).matrix_world
        local_control = inverse @ cm
        return {
            'anchor': obj.name, 'control': control.name,
            'control_local': list(cm.inverted() @ world),
            'owner_local': list(inverse @ world),
            'axes': {k:list((local_control.to_3x3() @ Vector(v)).normalized())
                     for k,v in {'x':(1,0,0),'y':(0,1,0),'z':(0,0,1)}.items()},
            'status': 'AUTHORED_TARGET_NOT_SURFACE_OR_ACTOR_APPROVAL',
        }

    result = {
        'vehicle': vehicle, 'owner': root.name,
        'frame': int(ctx['scene'].frame_current),
        'owner_world_matrix': [list(row) for row in matrix],
        'seat': anchor(api['driver']['seat']),
        'back': anchor(api['driver']['back']),
        'wheel': {key:anchor(obj) for key,obj in api['steering_grips'].items()},
        'pedals': {},
    }
    if 'gear_grip' in api:
        result['gear'] = anchor(api['gear_grip'])
    for key,control in api.get('pedals', {}).items():
        expected = 'Pedal.'+key+'.FootAnchor'
        found = [obj for obj in control.children if obj.name == expected]
        if len(found) != 1:
            raise ValueError('Expected one existing foot anchor: '+expected)
        result['pedals'][key] = anchor(found[0])
    return result


def solve_seated(snapshot, rest_soles, *, mode='neutral_steering',
                 gear_hand=None, pedal=None, pedal_foot=None,
                 wheel_hands=('left', 'right'),
                 pelvis_offset=(0, -.060, .070),
                 back_aim_offset=(0, -.220, .180)):
    """Return fixed-length joint points in vehicle-root local metres.

    Modes are explicit held candidates, not animation phases. Caller supplies
    two resting sole points and assigns hand/foot indices from the source view.
    Those hidden rest points and the default seat/body offsets are inferences;
    they are not a floor collision or backrest contact certificate.
    Pedal mode pins a sole probe to the supplied pad anchor with a fixed77mm
    ankle link along its outward +Y normal. Actual shoe contours remain undrawn.
    """
    if mode not in ('neutral_steering', 'gear_reach', 'pedal_foot'):
        raise ValueError('No unobserved action modes/cycles are provided')
    if len(rest_soles) != 2 or len(wheel_hands) != 2 or set(wheel_hands) != {'left','right'}:
        raise ValueError('Supply two soles and a one-to-one wheel target assignment')
    if mode == 'gear_reach':
        if gear_hand not in (0,1) or 'gear' not in snapshot:
            raise ValueError('Gear reach needs an explicit hand and existing gear anchor')
    elif gear_hand is not None:
        raise ValueError('Gear hand belongs only to the explicit gear_reach mode')
    if mode == 'pedal_foot':
        if pedal_foot not in (0,1) or pedal not in snapshot.get('pedals', {}):
            raise ValueError('Pedal mode needs an explicit foot and existing pedal anchor')
    elif pedal is not None or pedal_foot is not None:
        raise ValueError('Pedal binding belongs only to the explicit pedal_foot mode')

    hip = add(_point(snapshot['seat']['owner_local']), _point(pelvis_offset))
    back_aim = add(_point(snapshot['back']['owner_local']), _point(back_aim_offset))
    spine_axis = unit(sub(back_aim, hip))
    chest = add(hip, mul(spine_axis, SPINE_M))
    head = add(chest, mul(spine_axis, HEAD_LINK_M))
    targets = [snapshot['wheel'][key] for key in wheel_hands]
    target_kinds = ['steering_rim_candidate', 'steering_rim_candidate']
    if mode == 'gear_reach':
        targets[gear_hand] = snapshot['gear']
        target_kinds[gear_hand] = 'gear_knob_candidate'
    feet = [_point(v) for v in rest_soles]
    foot_frames = [dict(up=(0,0,1), forward=(0,-1,0)) for _ in range(2)]
    if mode == 'pedal_foot':
        pad = snapshot['pedals'][pedal]
        feet[pedal_foot] = _point(pad['owner_local'])
        foot_frames[pedal_foot] = dict(up=_point(pad['axes']['y']),
                                       forward=_point(pad['axes']['z']))
    pose = {
        'template_id': VERSION, 'hip':hip, 'chest':chest, 'head':head,
        'feet':feet, 'grips':[_point(t['owner_local']) for t in targets],
        'shoulder_axis':(1,0,0),
        'elbow_hints':[(-.7,0,-1),(.7,0,-1)],
        'knee_hints':[(0,-1,.8),(0,-1,.8)],
        'foot_frames':foot_frames,
    }
    # The existing solver rejects unreachable targets rather than clamping
    # wrists, sliding contacts, changing hip position, or stretching bones.
    joints = solve_pose(pose)
    errors = []
    for i in range(2):
        for a,b,key in [('shoulder','elbow','upper_arm'),('elbow','wrist','forearm'),
                        ('wrist','palm','palm'),('hip','knee','thigh'),
                        ('knee','ankle','shin'),('ankle','sole','ankle')]:
            errors.append(abs(length(sub(joints[a+str(i)],joints[b+str(i)]))-LENGTHS[key]))
    errors.extend([abs(length(sub(chest,hip))-SPINE_M),
                   abs(length(sub(head,chest))-HEAD_LINK_M)])
    if not all(math.isfinite(v) and v < 1e-6 for v in errors):
        raise ValueError('Fixed anatomy verification failed')
    contacts = [dict(joint='palm'+str(i), kind=target_kinds[i], binding=target)
                for i,target in enumerate(targets)]
    if mode == 'pedal_foot':
        contacts.append(dict(joint='sole'+str(pedal_foot),
                             kind='pedal_pad_candidate', binding=pad))
    max_contact_error = max(length(sub(joints[c['joint']],
                                       c['binding']['owner_local'])) for c in contacts)
    return {
        'version':VERSION, 'status':'CANDIDATE_GEOMETRY_ONLY',
        'visual_status':'NOT_REVIEWED', 'mode':mode,
        'owner':snapshot['owner'], 'owner_world_matrix':snapshot['owner_world_matrix'],
        'snapshot_frame':snapshot.get('frame'), 'pose':pose, 'joints':joints,
        'contacts':contacts, 'max_limb_error_m':max(errors),
        'max_anchor_binding_error_m':max_contact_error,
        'support_basis':{'seat':snapshot['seat'], 'back_aim':snapshot['back'],
                         'pelvis_offset_m':list(pelvis_offset),
                         'back_aim_offset_m':list(back_aim_offset),
                         'rest_soles':'CALLER_SUPPLIED_NOT_SURFACE_VERIFIED'},
        'limits':['Generic fixed anatomy only; no identity/drawing approval',
                  'Hidden joint bends/body offsets inferred; no collision or seat compression check',
                  'Anchor equality does not establish finger wrap, shoe shape, force or visible contact',
                  'Gear selection, pedal identity/foot assignment and timing need actual source evidence',
                  'No timeline, idle, blink, mouth or autonomous control motion'],
    }


def world_joints(result):
    """Apply the same snapshot root matrix once; do not re-add vehicle motion."""
    matrix = result['owner_world_matrix']
    return {key:tuple(sum(matrix[row][col]*v[col] for col in range(3))+matrix[row][3]
                      for row in range(3)) for key,v in result['joints'].items()}
