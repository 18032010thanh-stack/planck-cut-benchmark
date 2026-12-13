"""Reference-led, metre-space candidate actions for Dream House repair.

These samples describe action/support geometry, not final artwork.  They deliberately
keep discrete editorial exposures separate from smooth continuous action.  The R5
renderer remains a Blender-native 2D drawing adapter.  No source pixels are used.
"""
from .solve import add, sub, mul, unit, solve_joint, length

VERSION = "0.2.0-candidate"
LENGTHS = {"upper_arm": .333, "forearm": .318, "palm": .061,
           "thigh": .451, "shin": .442, "ankle": .077}


def _pose(hip, chest, feet, grips, *, head=None, look="side", expression="effort",
          hand_modes=("grip", "grip"), neck_axis=(0, 0, 1), head_tilt=0,
          knee_hints=None, elbow_hints=None, knee_targets=None, support_points=(),
          contact_hands=(0, 1), foot_frames=None, foot_profile='standard',
          observation="measured silhouette; hidden depth inferred"):
    return dict(hip=hip, chest=chest, feet=list(feet), grips=list(grips),
                head=head or add(chest, (0, 0, .265)), look=look,
                expression=expression, hand_modes=list(hand_modes),
                neck_axis=neck_axis, head_tilt=head_tilt,
                knee_hints=knee_hints, elbow_hints=elbow_hints, knee_targets=knee_targets,
                support_points=list(support_points), contact_hands=list(contact_hands),
                foot_frames=foot_frames, foot_profile=foot_profile,
                observation=observation)


def sample_action(action, phase=0., direction=1):
    """Return an unplaced structural pose. `phase` is action time, never film frame.

    Direction changes body facing only; it does not swap left/right hand identities.
    A scene binding supplies measured root location, support object and exposure map.
    """
    if direction not in (-1, 1) or not 0 <= phase <= 1:
        raise ValueError("outside action parameter domain")
    d = direction
    if action == "broom.floor_sweep.v02":
        # Two authored exposures; phase is the stroke state, not film-frame time.
        # A hold never advances this phase merely because another frame renders.
        import math
        top0=(-.34*d,-.06,1.55); tip0=(-.32*d,-.06,.055)
        top1=(-.36*d,-.06,1.02); tip1=(.82*d,-.06,.055)
        tip=add(mul(tip0,1-phase),mul(tip1,phase))
        raw=add(mul(top0,1-phase),mul(top1,phase))
        top=add(tip,mul(unit(sub(raw,tip)),1.55))
        fractions=(.10-.02*phase,.30-.06*phase)
        grips=[add(top,mul(sub(tip,top),t)) for t in fractions]
        if d<0:grips.reverse()
        p=_pose((0,0,.88),(-.025*d,0,1.38),[(-.16,-.06,0),(.17,.06,0)],grips,
                head=(-.025*d,0,1.645),look='front',hand_modes=('grip','grip'),
                support_points=('sole0','sole1'),observation='Two measured upright/return broom exposures; shaft length fixed; source holds remain holds')
        p['tool']={'top':top,'brush':sub(tip,(0,0,.055)),'shaft_length_m':1.55}
    elif action == 'broom.overhead_airborne.v02':
        brush=(1.40*d,-.09,2.94)
        axis=unit(sub(brush,(.04*d,-.09,1.10)))
        bottom=sub(brush,mul(axis,1.80))
        grips=[add(bottom,mul(sub(brush,bottom),t)) for t in (.0,.16)]
        p=_pose((0,0,.83),(.03*d,0,1.30),[(.44*d,-.06,.10),(-.50*d,.06,.28)],grips,
                head=(0,0,1.565),hand_modes=('grip','grip'),
                knee_hints=[(d,-.12,.3),(-d,.12,.1)],support_points=(),
                observation='Airborne split legs; two hands on diagonal overhead broom; no imagined ladder or planted sole')
        p['tool']={'top':bottom,'brush':brush,'shaft_length_m':length(sub(brush,bottom))}
    elif action == 'broom.overhead_planted.v02':
        # Same 1.8m long broom: standing grip close to its end, landed grip
        # farther along the shaft. Body/hand states are authored exposure phases.
        grip=(-( .38+.06*phase)*d,-.08,1.80)
        brush=(-( .38+.36*phase)*d,-.08,3.24-.59*phase)
        axis=unit(sub(brush,grip));bottom=sub(brush,mul(axis,1.80))
        p=_pose((0,0,.88-.18*phase),(.04*d,0,1.40-.22*phase),[(-.15,-.06,0),(.17,.06,0)],
                [grip,(.20,.08,.94-.20*phase)],head=(.04*d,0,1.70-.255*phase),look='back',hand_modes=('grip','loose'),
                support_points=('sole0','sole1'),contact_hands=(0,),
                observation='Standing/landed low exposure phase; one hand holds fixed-length long broom, other hand down')
        p['tool']={'top':bottom,'brush':brush,'shaft_length_m':1.80}
        if d<0:
            p['grips'].reverse();p['hand_modes'].reverse();p['contact_hands']=[1]
    elif action == "standing.relaxed.v02":
        p=_pose((0,0,.88),(0,0,1.36),[(-.14,-.04,0),(.14,.04,0)],
                [(-.20,-.06,.86),(.20,.06,.86)],head=(0,0,1.625),look='back',
                hand_modes=('loose','loose'),support_points=('sole0','sole1'),contact_hands=(),
                expression='neutral',observation='Standing pause; arms hang, no invented manipulation')
    elif action in ('standing.handwork.v02','standing.single_contact.v02'):
        one=action=='standing.single_contact.v02'
        p=_pose((0,0,.88),(.06*d,0,1.35),[(-.14*d,-.06,0),(.14*d,.06,0)],
                [(.48*d,-.11,1.13),(-.15*d,.11,.88) if one else (.49*d,.11,1.22)],
                head=(.025*d,0,1.615),hand_modes=('press','loose') if one else ('grip','grip'),
                support_points=('sole0','sole1'),contact_hands=(0,) if one else (0,1),
                observation='Standing handwork; scene binding selects measured physical target and free hand')
    elif action == 'support.beam_pullup_hold.v02':
        p=_pose((0,0,-.44),(0,0,.05),[(-.12,-.04,-1.26),(.14,.04,-1.26)],
                [(-.23,-.12,.01),(.23,-.12,.01)],head=(0,0,.315),look='back',
                hand_modes=('press','press'),support_points=('palm0','palm1'),
                observation='Body behind beam; head above top, legs below soffit; palms bear weight')
    elif action == 'work.wall_and_head.v02':
        p=_pose((0,0,.86),(0,0,1.35),[(-.13,-.06,0),(.16,.06,0)],
                [(-.64,-.02,1.48),(.155,.065,1.735)],head=(.01,0,1.615),look='back',
                hand_modes=('press','temple'),support_points=('sole0','sole1'),contact_hands=(0,1),
                elbow_hints=[(-1,-.1,-.4),(.75,.18,.15)],
                observation='One hand at left column/wall, opposite hand at head; held source exposure')
    elif action == "floor_work.low_crouch.v02":
        p = _pose((0, 0, .405), (.115*d, 0, .775),
                  [(-.12*d, -.11, 0), (.16*d, .11, 0)],
                  [(.34*d, -.145, .555), (.36*d, .115, .57)],
                  head=(.17*d, 0, 1.015), hand_modes=("loose", "loose"),
                  knee_hints=[(d, -.18, 0), (d, .18, 0)],
                  support_points=("sole0", "sole1"), contact_hands=(),
                  observation="F352-353 low floor-work hold; long tool not visible")
    elif action == "work.hand_to_head.v02":
        p = _pose((0, 0, .86), (.015*d, 0, 1.35),
                  [(-.13*d, -.08, 0), (.16*d, .08, 0)],
                  [(-.12*d, -.09, 1.20), (.155*d, .065, 1.735)],
                  head=(.01*d, 0, 1.615), look="back", expression="tired",
                  hand_modes=("loose", "temple"),
                  elbow_hints=[(-.70*d, -.12, -.20),(.75*d, .18, .15)],
                  support_points=("sole0", "sole1"), contact_hands=(1,),
                  observation="F357-358 hand at head, standing hold; no broom visible")
    elif action == "gesture.raised_bilateral.v02":
        p = _pose((0, 0, .89), (0, 0, 1.38),
                  [(-.16, 0, 0), (.17, .025, 0)],
                  [(-.46, -.025, 1.63), (.46, -.025, 1.63)],
                  look="back", hand_modes=("loose", "loose"),
                  elbow_hints=[(-1, 0, -.6), (1, 0, -.6)],
                  support_points=("sole0", "sole1"), contact_hands=(),
                  observation="F294-295 raised forearms visible above car; lower body intentionally occluded")
    elif action == "machine.kneel_handwork.v02":
        import math
        axis = unit((.34, .94, 0))
        knee_x = math.sqrt(.451**2 - (.43-.088)**2)
        shin_x = math.sqrt(.442**2 - (.088-.077)**2)
        knees = [add(mul(axis, sign*.093), (knee_x*d, 0, .088)) for sign in (-1, 1)]
        feet = [add(k, (-shin_x*d, 0, -.088)) for k in knees]
        p = _pose((0, 0, .43), (.14*d, 0, .86),
                  feet,
                  [(.47*d, -.12, .68), (.48*d, .12, .78)],
                  head=(.22*d, 0, 1.10), hand_modes=("grip", "grip"),
                  knee_hints=[(d, -.18, -.5), (d, .18, -.5)],
                  knee_targets=knees,
                  support_points=("knee0", "knee1", "sole0", "sole1"),
                  observation="F310 low handwork at visible machine/tub; bind hands to actual object")
    elif action == 'kneel.folded_reach_back.v02':
        import math
        axis=(d,0,0);hip=(0,0,.35)
        h0=add(hip,mul(axis,-.093));h1=add(hip,mul(axis,.093))
        k0=(-.18*d,math.sqrt(.451**2-(-.18*d-h0[0])**2-(.35-.088)**2),.088)
        k1=(.11*d,math.sqrt(.451**2-(.11*d-h1[0])**2-(.35-.088)**2),.088)
        f0=(-.25*d,k0[1]-math.sqrt(.442**2-.07**2-(.088-.077)**2),0)
        f1=(.32*d,k1[1]-math.sqrt(.442**2-(.32-.077-.11)**2-(.20-.088)**2),.20)
        p=_pose(hip,(-.06*d,0,.79),[f0,f1],
                [(.10*d,.38,.70),(.28*d,.38,.74)],
                head=(-.10*d,0,1.04),look='back',expression='neutral',
                hand_modes=('press','press'),knee_targets=[k0,k1],
                elbow_hints=[(0,1,-1),(0,1,-1)],
                foot_frames=[{'up':(0,0,1),'forward':(-d,0,0)},
                             {'up':(-d,0,0),'forward':(0,0,-1)}],
                foot_profile='hero_broad_sole',
                support_points=('knee0','knee1','sole0'),contact_hands=(0,1),
                observation='F317-319 rear three-quarter folded kneel: both knees below hip, separated folded shoes, hands reach toward machine behind torso; no elevated crouching knee')
        p['shoulder_axis']=axis
        p['support_probes']={'knee0':('knee0',(0,0,-.088)),
                             'knee1':('knee1',(0,0,-.088)),
                             'sole0':('sole0',(0,0,0))}
    elif action == 'run.lifted_trailing_stride.v02':
        import math
        axis=unit((.34*d,.94,0));hip=(.08*d,0,.75)
        h0=add(hip,mul(axis,-.093));h1=add(hip,mul(axis,.093))
        k0=(-.12*d,h0[1]-math.sqrt(.451**2-(-.12*d-h0[0])**2-(.49-.75)**2),.49)
        a0=(k0[0]-d*math.sqrt(.442**2-(.40-.49)**2-(-.30-k0[1])**2),-.30,.40)
        foot0=sub(a0,(.077*d,0,0));foot1=(.48*d,.06,0)
        a1=add(foot1,(0,0,.077));k1=solve_joint(h1,a1,.451,.442,(d,.12,.1))
        p = _pose(hip, (.22*d, 0, 1.22),
                  [foot0,foot1],
                  [(-.45*d, -.12, 1.34), (.43*d, .13, 1.08)],
                  head=(.42*d, 0, 1.49), head_tilt=.19*d, expression='effort',
                  hand_modes=('loose', 'loose'),
                  knee_targets=[k0,k1],
                  elbow_hints=[(-d,-.2,1), (0,0,-1)],
                  foot_frames=[{'up':(d,0,0),'forward':(0,0,-1)},
                               {'up':(0,0,1),'forward':(d,0,0)}],
                  foot_profile='hero_broad_sole',
                  support_points=('sole1',), contact_hands=(),
                  observation='Measured F359-361 held lunge; trailing shin reaches back to a lifted vertical shoe, front sole alone bears weight')
        p['shoulder_axis']=axis
        p['support_probes']={'loaded_front_sole':('sole1',(0,0,0))}
    elif action == 'fall.supine_hold.v02':
        p = _pose((0, 0, .155), (-.475*d, 0, .165),
                  [(.85*d, -.095, .10), (.855*d, .105, .11)],
                  [(-.40*d, -.63, .015), (-.14*d, .50, .015)],
                  head=(-.68*d, 0, .15), neck_axis=(-d,0,0),
                  head_tilt=-d*1.5707963267948966, expression='shut',
                  hand_modes=('open', 'loose'),
                  knee_hints=[(0,-1,.05),(0,1,.05)],
                  elbow_hints=[(d,0,.05),(d,0,.05)],
                  foot_frames=[{'up':(-d,0,0),'forward':(0,0,1)},
                               {'up':(-d,0,0),'forward':(0,0,1)}],
                  foot_profile='hero_broad_sole',
                  support_points=('back','pelvis','heel0','heel1','palm0'),
                  contact_hands=(0,),
                  observation='F363 flash-normalized source measurement confirms SUPINE: face and toes upward, arms low at sides. Earlier face-down inference is withdrawn; F364-365 retain this hidden impact hold')
        p['shoulder_axis']=(0,1,0)
        p['support_probes']={'back_chest':('chest',(0,0,-.165)),
                             'pelvis':('pelvis',(0,0,-.155)),
                             'heel0':('sole0',(0,0,-.10)),
                             'heel1':('sole1',(0,0,-.11)),
                             'palm0':('palm0',(0,0,-.015))}
    elif action == 'kneel.one_knee_reaction.v02':
        import math
        axis=unit((.34*d,.94,0));hip=(0,0,.36)
        h0=add(hip,mul(axis,-.093));h1=add(hip,mul(axis,.093))
        k0=add(h0,(.08*d,-math.sqrt(.451**2-.272**2-.08**2),-.272))
        k1=(.28*d,h1[1]+math.sqrt(.451**2-(.28*d-h1[0])**2-.11**2),.25)
        # The supported knee is close to the hip in screen X: thigh depth carries
        # its remaining fixed length. The other leg has a separate raised knee.
        dz=.12;dx=-.29*d;dy=math.sqrt(.442**2-dx**2-dz**2)
        ankle0=add(k0,(dx,dy,dz));foot0=sub(ankle0,(.077*d,0,0))
        foot1=(.23*d,k1[1]-math.sqrt(.442**2-.05**2-(.25-.077)**2),0)
        p=_pose(hip,(.015*d,0,.79),[foot0,foot1],
                [(.39*d,-.13,.70),(.37*d,.12,.84)],
                head=(.14*d,0,1.03),expression='surprise',
                hand_modes=('open','open'),knee_targets=[k0,k1],
                elbow_hints=[(-d,-.1,-.6),(-d,.1,-.6)],
                foot_frames=[{'up':(d,0,0),'forward':(0,0,-1)},
                             {'up':(0,0,1),'forward':(d,0,0)}],
                foot_profile='hero_broad_sole',
                support_points=('knee0','sole1'),contact_hands=(),
                observation='F366 after hard cut: one knee on floor, other knee raised with forward foot; reaching/reaction hands, no invented distant machinery grip')
        p['shoulder_axis']=axis
        p['support_probes']={'loaded_knee':('knee0',(0,0,-.088)),
                             'forward_sole':('sole1',(0,0,0))}
    elif action == "fall.prone_hold.v02":
        p = _pose((0, 0, .15), (-.475, 0, .15),
                  [(.835, -.095, .025), (.84, .105, .035)],
                  [(-.52, -.28, .06), (-.48, .24, .06)],
                  head=(-.775, 0, .14), neck_axis=(-1, 0, 0),
                  head_tilt=-1.5707963267948966, expression="shut",
                  hand_modes=("loose", "loose"),
                  knee_hints=[(0, -.6, .02), (0, .6, .02)],
                  elbow_hints=[(0, -.7, 0), (0, .7, 0)],
                  support_points=("chest", "pelvis", "palm0", "palm1"),
                  contact_hands=(0, 1),
                  observation="DEPRECATED reference binding: old horizontal candidate was incorrectly labelled prone; it does not represent F363 source")
    elif action == "run.held_stride.v02":
        p = _pose((0, 0, .84), (.24*d, 0, 1.26),
                  [(-.51*d, -.08, .20), (.40*d, .06, 0)],
                  [(-.34*d, -.12, 1.39), (.49*d, .13, 1.24)],
                  head=(.36*d, 0, 1.53), expression="effort",
                  hand_modes=("loose", "loose"),
                  knee_hints=[(-d, 0, -.2), (d, 0, .05)],
                  elbow_hints=[(-d, -.2, .2), (-d, .2, -.3)],
                  support_points=("sole1",), contact_hands=(),
                  observation="F359-361 same running exposure held in position while white flash rises")
    elif action == "fall.slip_recoil.v02":
        p = _pose((0, 0, .62), (-.27*d, 0, 1.07),
                  [(0, -.08, .025), (.48*d, .06, .25)],
                  [(-.60*d, -.12, .98), (.20*d, .12, 1.04)],
                  head=(-.31*d, 0, 1.35), head_tilt=-.12*d, expression="surprise",
                  hand_modes=("open", "open"),
                  knee_hints=[(.269519496*d,.961729671,.049348564), (.3*d, 1, -.1)],
                  elbow_hints=[(-d, -.2, -.2), (d, .2, -.2)],
                  foot_frames=[{'up':(.5*d,0,.8660254),'forward':(.8660254*d,0,-.5)},
                               {'up':(-.5*d,0,.8660254),'forward':(.8660254*d,0,.5)}],
                  foot_profile='hero_broad_sole',
                  support_points=(), contact_hands=(),
                  observation="F362 backward slip stays near previous lunge: near leg folds back, far foot kicks forward; source-position measured, no planted foot claim")
        p['shoulder_axis']=unit((.34*d,.94,0))
    else:
        raise KeyError(action)
    p.update(template_id=action, template_version=VERSION, phase=phase,
             direction=direction, status="CANDIDATE")
    return p


def solve_pose(p):
    """Strict geometry solver shared by diagnostics and the drawing adapter.

    The render adapter may use different art for a hand or head, but cannot silently
    stretch a limb. Any unreachable target is a binding error to repair.
    """
    axis = p.get("shoulder_axis") or ((1, 0, 0) if p["look"] != "side" else unit((.34, .94, 0)))
    hip, chest = p["hip"], p["chest"]
    j = {"pelvis": hip, "chest": chest, "head": p["head"]}
    for i in range(2):
        sign = 2*i-1
        shoulder = add(chest, mul(axis, sign*.148))
        h = add(hip, mul(axis, sign*.093))
        palm = p["grips"][i]
        wrist = sub(palm, mul(unit(sub(palm, shoulder)), LENGTHS["palm"]))
        up = p['foot_frames'][i]['up'] if p.get('foot_frames') else (0,0,1)
        ankle = add(p["feet"][i], mul(unit(up), LENGTHS["ankle"]))
        eh = p.get("elbow_hints") or [(s*.62, -.22, -1) for s in (-1, 1)]
        kh = p.get("knee_hints") or [(p["direction"]*.83, -.31+k*.63, 0) for k in range(2)]
        elbow = solve_joint(shoulder, wrist, LENGTHS["upper_arm"], LENGTHS["forearm"], eh[i])
        knee = (p["knee_targets"][i] if p.get("knee_targets")
                else solve_joint(h, ankle, LENGTHS["thigh"], LENGTHS["shin"], kh[i]))
        if abs(length(sub(knee,h))-LENGTHS["thigh"]) > 1.e-6 or abs(length(sub(ankle,knee))-LENGTHS["shin"]) > 1.e-6:
            raise ValueError(("knee support violates fixed limb lengths", action if "action" in locals() else p["template_id"], i))
        for name, value in [("shoulder", shoulder), ("elbow", elbow), ("wrist", wrist),
                            ("palm", palm), ("hip", h), ("knee", knee),
                            ("ankle", ankle), ("sole", p["feet"][i])]:
            j[name+str(i)] = value
    return j


def placed(p, origin):
    """Translate an action once; scene/object adapters own this transform."""
    result = dict(p)
    for k in ("hip", "chest", "head"):
        result[k] = add(p[k], origin)
    for k in ("feet", "grips"):
        result[k] = [add(v, origin) for v in p[k]]
    if p.get("knee_targets"):
        result["knee_targets"] = [add(v, origin) for v in p["knee_targets"]]
    if p.get('tool'):
        result['tool']=dict(p['tool'])
        for k in ('top','brush'):result['tool'][k]=add(p['tool'][k],origin)
    result["origin"] = tuple(origin)
    return result


def rotated(p, yaw, look=None):
    """Rigid retarget in the support plane; do not stretch a drawn template."""
    import math
    c, s = math.cos(yaw), math.sin(yaw)
    def turn(v):
        return (c*v[0]-s*v[1], s*v[0]+c*v[1], v[2])
    result = dict(p)
    axis = p.get("shoulder_axis") or ((1, 0, 0) if p["look"] != "side" else unit((.34, .94, 0)))
    result["shoulder_axis"] = turn(axis)
    for k in ("hip", "chest", "head", "neck_axis"):
        result[k] = turn(p[k])
    for k in ("feet", "grips", "knee_targets", "knee_hints", "elbow_hints"):
        if p.get(k):result[k] = [turn(v) for v in p[k]]
    if p.get('foot_frames'):
        result['foot_frames']=[{k:turn(v) for k,v in frame.items()} for frame in p['foot_frames']]
    if p.get('support_probes'):
        result['support_probes']={role:(joint,turn(offset)) for role,(joint,offset) in p['support_probes'].items()}
    if p.get('tool'):
        result['tool']=dict(p['tool'])
        for k in ('top','brush'):result['tool'][k]=turn(p['tool'][k])
    if look is not None:result["look"] = look
    return result
