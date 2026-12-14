"""Reference-led, metre-space candidate actions for Dream House repair.

These samples describe action/support geometry, not final artwork.  They deliberately
keep discrete editorial exposures separate from smooth continuous action.  The R5
renderer remains a Blender-native 2D drawing adapter.  No source pixels are used.
"""
from .solve import add, sub, mul, unit, solve_joint, length, dot, cross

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
    elif action == 'broom.floor_sweep_loaded.v02':
        p=sample_action('broom.floor_sweep.v02',phase,d)
        p.update(hip=(-.08*d+.11*d*phase,0,.82-.05*phase),
                 chest=(-.08*d+.13*d*phase,-.06,1.32),
                 head=(-.04*d+.07*d*phase,-.08,1.58+.03*phase),
                 head_tilt=.16*(1-phase)+.03*phase,
                 knee_hints=[(0,1,0),(0,1,0)],
                 elbow_hints=[(-d,1,-.3),(d,0,-1)],
                 observation='Loaded floor-work exposure with measured stance and torso lean. Scene retarget binds actual support surfaces, both hands to one fixed shaft and visible limb poles; hidden source landmarks remain inferred')
        p['derived_from']='broom.floor_sweep.v02'
        p['tool_profile']={'id':'house_sweep_broom.v02','shaft_length_m':1.34,'bristle_height_m':.28,'head_width_m':.40}
        brush=p['tool']['brush'];socket=add(brush,(0,0,.28))
        top=add(socket,mul(unit(sub(p['tool']['top'],socket)),1.34))
        p['grips']=[add(top,mul(sub(socket,top),u)) for u in (.20-.02*phase,.43)]
        if d<0:p['grips'].reverse()
        p['tool']={'top':top,'socket':socket,'brush':brush,'profile':'house_sweep_broom.v02',
                   'shaft_length_m':1.34,'bristle_height_m':.28,'head_width_m':.40}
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
    elif action == 'broom.overhead_landed.v02':
        p=sample_action('broom.overhead_planted.v02',1,d)
        grip=((- .475-.005*phase)*d,-.08,1.80-.30*phase)
        brush=((- .66-.05*phase)*d,-.08,2.65-.17*phase)
        axis=unit(sub(brush,grip));bottom=sub(brush,mul(axis,1.80))
        p.update(hip=(0,0,.70-.08*phase),chest=(.08*phase*d,0,1.18-.12*phase),
                 head=((.04+.08*phase)*d,0,1.445-.12*phase),
                 feet=[(-.15*d,-.06,0),(.17*d,.06,0)],
                 grips=[grip,(.20*d,.08,.52-.12*phase)],
                 hand_modes=['grip','loose'],contact_hands=[0],
                 knee_hints=[(0,-1,0),(0,-1,0)],
                 elbow_hints=[(-.6*d,-.2,-.5),(0,1,-.2)],
                 head_tilt=.12+.04*phase,
                 observation='Two landed overhead exposures: same fixed long shaft, lower return grip and head, naturally hanging free arm; original measured floor placement retained')
        p['tool']={'top':bottom,'brush':brush,'shaft_length_m':1.80}
        p['derived_from']='broom.overhead_planted.v02'
        p['shoulder_axis']=(d,0,0)
    elif action == 'broom.overhead_landed_fold.v03':
        p=sample_action('broom.overhead_landed.v02',phase,d)
        p['hip']=add(p['hip'],(.017+.023*phase,.057-.089*phase,-.111+.0872*phase))
        p['head_tilt']=.33+.02*phase
        p['knee_hints']=[(-d,0,0),(-d,0,0)]
        p['derived_from']='broom.overhead_landed.v02'
        p['observation']='Two landed exposures share visible planted soles; hip settles and knees fold left in the observed view. Hands, fixed long shaft, chest and physical head anchor are inherited unchanged; scene binding fits only visible knee poles and actual floor soles.'
    elif action in ('broom.overhead_planted_endgrip.v04',
                    'broom.overhead_airborne_endgrip.v04',
                    'broom.overhead_landed_endgrip.v04'):
        base={'broom.overhead_planted_endgrip.v04':'broom.overhead_planted.v02',
              'broom.overhead_airborne_endgrip.v04':'broom.overhead_airborne.v02',
              'broom.overhead_landed_endgrip.v04':'broom.overhead_landed_fold.v03'}[action]
        p=sample_action(base,phase,d)
        loaded=p['contact_hands'][0];grip=p['grips'][loaded]
        axis=unit(sub(p['tool']['brush'],grip))
        p=bind_endgrip_broom(p,grip,add(grip,mul(axis,1.58)),loaded,
                            second_grip=1-loaded if 'airborne' in action else None)
        p['derived_from']=base
        p['observation']='Reference end-grip broom: one fixed1.58m shaft ends at the loaded palm; an airborne second hand holds the same shaft80mm above it. Body/support family is inherited; reference binding owns observed socket ray and fixed-bone elbow poles. The old1.8m nominal guess was rejected by source scale and real beam clearance.'
    elif action == "standing.relaxed.v02":
        p=_pose((0,0,.88),(0,0,1.36),[(-.14,-.04,0),(.14,.04,0)],
                [(-.20,-.06,.86),(.20,.06,.86)],head=(0,0,1.625),look='back',
                hand_modes=('loose','loose'),support_points=('sole0','sole1'),contact_hands=(),
                expression='neutral',observation='Standing pause; arms hang, no invented manipulation')
    elif action == 'standing.relaxed_drape.v02':
        # A+B: keep the standing body and change the arm/leg plane to the
        # observed rear exposure. Short shoulder-to-hand targets plus lateral
        # IK poles created the rejected akimbo silhouette in the native R3.
        p=sample_action('standing.relaxed.v02',phase,d)
        p.update(feet=[(-.095,-.04,0),(.10,.04,0)],
                 grips=[(-.105,-.03,.72),(.18,.03,.70)],
                 elbow_hints=[(0,1,-.1),(0,1,-.1)],
                 knee_hints=[(0,1,0),(0,1,0)],
                 observation='Rear relaxed hold: arms fall beside the hoodie; separate trouser axes project almost vertically. Native R3 akimbo/lateral-knee interpretation rejected')
        p['derived_from']='standing.relaxed.v02'
    elif action in ('standing.handwork.v02','standing.single_contact.v02'):
        one=action=='standing.single_contact.v02'
        p=_pose((0,0,.88),(.06*d,0,1.35),[(-.14*d,-.06,0),(.14*d,.06,0)],
                [(.48*d,-.11,1.13),(-.15*d,.11,.88) if one else (.49*d,.11,1.22)],
                head=(.025*d,0,1.615),hand_modes=('press','loose') if one else ('grip','grip'),
                support_points=('sole0','sole1'),contact_hands=(0,) if one else (0,1),
                observation='Standing handwork; scene binding selects measured physical target and free hand')
    elif action == 'standing.single_contact_drape.v02':
        p=sample_action('standing.single_contact.v02',phase,d)
        # Foot identity follows hip identity; facing left must not swap soles
        # under a fixed shoulder girdle and produce a crossed-leg silhouette.
        p.update(feet=[(-.10,-.06,0),(.09,.06,0)],
                 chest=(.04*d,0,1.28),
                 grips=[(.42*d,-.11,1.06),(.15,.11,.65)],
                 head=(.15*d,0,1.555),
                 elbow_hints=[(-d,1,-1),(0,1,-.1)],
                 knee_hints=[(.5*d,1,0),(.5*d,1,0)],
                 observation='Side wall-contact hold with free arm hanging and separated upright trouser axes; scene adapter binds the loaded palm to the visible physical pier')
        p['derived_from']='standing.single_contact.v02'
    elif action == 'standing.single_contact_open_view.v03':
        p=sample_action('standing.single_contact_drape.v02',phase,d)
        p['expression']='calm'
        p['drawing_view']={'id':'work.calm_profile.v03','source_view':'left profile, visible dark eye and closed mouth; no teeth or blink'}
        p['derived_from']='standing.single_contact_drape.v02'
        p['observation']='Measured wall contact retains the planted stance and actual floor soles. The environment adapter corrects the oversized pilaster protrusion; the loaded hand rebinds to its real surface. Existing profile geometry uses a calm closed expression.'
    elif action == 'standing.low_handwork.v02':
        p=sample_action('standing.handwork.v02',phase,d)
        p.update(hip=(-.04*d,0,.83),chest=(.11*d,0,1.38),
                 head=(.11*d,0,1.645),
                 grips=[(.40*d,-.11,.98),(.41*d,.11,1.0)],
                 elbow_hints=[(-.3*d,-1,-.7),(-.3*d,1,-.7)],
                 knee_hints=[(0,1,0),(0,1,0)],
                 observation='Forward torso load over low hands; both physical grips below the chest. Source low apparatus/pipe operation is not an upright chest-height gesture')
        p['derived_from']='standing.handwork.v02'
    elif action == 'standing.low_handwork_down.v03':
        p=sample_action('standing.low_handwork.v02',phase,d)
        p['hip']=add(p['hip'],(-.12*d,0,0))
        p['head_tilt']=.42
        p['drawing_view']={'id':'work.down_profile.v03','offset_y':0,'source_view':'right/down, closed mouth, dark lowered eye'}
        p['derived_from']='standing.low_handwork.v02'
        p['observation']='Low apparatus operation: pelvis stays behind the loaded chest, with head pitched toward unchanged real pipe grips. Existing sole/chest/head/hand targets retained; fixed bone lengths, no body scaling.'
    elif action == 'standing.low_handwork_away.v04':
        p=sample_action('standing.low_handwork_down.v03',phase,d)
        p['drawing_view']={'id':'work.down_away.v04','source_view':'hair-dominant away/down head; small nape, no source-visible eye or mouth'}
        p['derived_from']='standing.low_handwork_down.v03'
        p['observation']='A+B low pipe work retains every world joint, body lean and real hand/sole contact. Source306–307 shows the back of the pitched head; the previously drawn readable side eye was a view error, not a reason to move the body.'
    elif action == 'support.beam_pullup_hold.v02':
        p=_pose((0,0,-.44),(0,0,.05),[(-.12,-.04,-1.26),(.14,.04,-1.26)],
                [(-.23,-.12,.01),(.23,-.12,.01)],head=(0,0,.315),look='back',
                hand_modes=('press','press'),knee_hints=[(0,1,0),(0,1,0)],
                support_points=('palm0','palm1'),
                observation='Body behind beam; head above top, legs below soffit; palms bear weight')
    elif action == 'support.beam_pullup_clearance.v03':
        p=sample_action('support.beam_pullup_hold.v02',phase,d)
        # One coherent336–337 body placement resolves the native rear-beam
        # tangent. The observed head rises with the body; both real loaded
        # palm anchors stay fixed. Unsupported feet never bind that rear beam.
        for k in ('hip','chest','head'):p[k]=add(p[k],(.065*d,0,.11))
        p['feet']=[add(p['feet'][0],(0,0,.11)),add(p['feet'][1],(.14*d,0,.11))]
        p['derived_from']='support.beam_pullup_hold.v02'
        p['observation']='Measured336–337 rear pull-up hold: source head and two separated airborne soles; fixed foreground palms, positive projected air gap above unrelated rear beam'
    elif action == 'support.beam_seated_compact.v02':
        import math
        # Seat local origin is an actual point on the beam top near its front
        # edge. The thighs clear the front edge before dropping below the top;
        # the shins turn back underneath it. Neither sole is a floor support.
        hip=(0,0,.06)
        knee_z=.06-math.sqrt(.451**2-.27**2-.007**2)
        knees=[(-.10,-.27,knee_z),(.10,-.27,knee_z)]
        feet=[(-.11,.13,knee_z-math.sqrt(.442**2-.40**2-.01**2)-.077),
              (.14,.13,knee_z-math.sqrt(.442**2-.40**2-.04**2)-.077)]
        p=_pose(hip,(0,0,.29),feet,[(-.13,-.12,-.16),(.13,-.12,-.16)],
                head=(0,0,.47),look='front',expression='neutral',
                hand_modes=('loose','loose'),contact_hands=(),
                knee_targets=knees,elbow_hints=[(0,1,-1),(0,1,-1)],
                support_points=('seat',),
                observation='Measured seated beam hold: upright compact torso, elbows beside body and hands at lap; two separated hanging legs, no cross-legged pose')
        p['support_probes']={'seat':('pelvis',(0,.02,-.06))}
    elif action == 'support.one_hand_hang.v02':
        # The loaded palm is the support-local origin. Its shoulder-to-palm
        # span is close to full extension without touching the strict limit.
        p=_pose((-.11*d,0,-1.14),(.07*d,0,-.70),
                [(-.43*d,0,-1.77),(-.03*d,0,-1.78)],
                [(0,0,0),(.43*d,-.05,-1.20)],
                head=(.24*d,0,-.52),look='side',head_tilt=.35*d,
                hand_modes=('hook','loose'),contact_hands=(0,),
                knee_hints=[(0,-1,0),(0,-1,0)],
                elbow_hints=[(0,1,0),(0,1,-1)],
                support_points=('palm0',),
                observation='One loaded overhead arm nearly straight; other hand low beside hip; two unsupported dangling legs. Bent-arm/tucked-knee native R3 interpretation rejected')
        p['shoulder_axis']=(d,0,0)
    elif action == 'support.one_hand_hang_away.v03':
        p=sample_action('support.one_hand_hang.v02',phase,d)
        # Source343–345 shows hair/nape and a mostly occluded free sleeve,
        # not a visible side face and outward bent free arm. Preserve the
        # loaded chain, head center, torso and soles exactly; only free-arm
        # depth/pose and the native2D back drawing view change.
        p.update(look='back',head_tilt=.60*d)
        p['grips'][1]=(-.07*d,.16,-1.235)
        p['elbow_hints'][1]=(-.15*d,1,-.4)
        p['derived_from']='support.one_hand_hang.v02'
        p['observation']='Away-facing held one-hand hang; loaded chain unchanged, hair covers facial features, low free sleeve behind torso with only small distal hand edge; no invented visible gaze/expression'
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
    elif action == 'work.upright_hand_to_head.v02':
        p=sample_action('work.hand_to_head.v02',phase,d)
        p.update(grips=[(-.15*d,-.05,.67),(.24*d,.065,1.69)],
                 knee_hints=[(0,1,0),(0,1,0)],
                 elbow_hints=[(0,1,-.1),(.8*d,.1,-1)],
                 observation='Rear standing head-touch hold with the opposite hand hanging low. The two trouser axes stay separate; no akimbo free elbow or invented motion')
        p['derived_from']='work.hand_to_head.v02'
        p['shoulder_axis']=(d,0,0)
    elif action == 'work.upright_wall_and_head.v02':
        p=sample_action('work.wall_and_head.v02',phase,d)
        p['grips']=[(-.64,-.02,1.65),(.32,.065,1.70)]
        p['knee_hints']=[(0,1,0),(0,1,0)]
        p['observation']='Rear upright two-contact hold: left hand at actual column face, right hand at head; distinct contact roles and separated nearly vertical trouser axes'
        p['derived_from']='work.wall_and_head.v02'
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


def bind_endgrip_broom(pose, grip, socket, loaded, second_grip=None, *, visible=True):
    """Rigid household tool attachment, independent of shot/frame/camera.

    The grasp is the actual shaft endpoint. The optional second hand is an
    authored80mm grip spacing on that same rod. A source visibility cut can
    release the tool without inventing an unseen swing or external contact.
    """
    if loaded not in (0,1) or second_grip==loaded:raise ValueError('invalid broom hand roles')
    shaft=1.58;axis=unit(sub(socket,grip))
    if abs(length(sub(socket,grip))-shaft)>1.e-5:raise ValueError('end-grip broom must keep fixed shaft length')
    result=dict(pose);result['grips']=list(pose['grips']);result['grips'][loaded]=tuple(grip)
    result['contact_hands']=[loaded] if visible else []
    if second_grip is not None:
        result['grips'][second_grip]=add(grip,mul(axis,.08))
        if visible:result['contact_hands'].append(second_grip)
    result['tool']={'top':tuple(grip),'socket':tuple(socket),'brush':add(socket,mul(axis,.435)),
                    'profile':'house_overhead_broom.endgrip.v04','shaft_length_m':shaft,
                    'head_width_m':.32,'rail_height_m':.055,'bristle_height_m':.045,
                    'head_face_height_m':.35,'head_depth_m':.06,
                    'head_appearance_profile':'house_overhead_broom.backed_flat_brush.v06',
                    'head_mount_rotation_degrees':(2.3,12.5,-2.),
                    'head_mount_neck_m':.12,'head_anchor_fraction':.10,
                    'visible':bool(visible),'loaded_hand':loaded,
                    'second_grip_spacing_m':.08 if second_grip is not None else None}
    return result


def fixed_segment_end_on_ray(start, ray_origin, ray_direction, segment_length, branch=0):
    """Intersect a fixed physical segment with an observed endpoint ray.

    Both real solutions remain explicit. The reference adapter must choose a
    branch using room clearance and plausible depth, not silently clamp it.
    """
    import math
    ray=unit(ray_direction);offset=sub(ray_origin,start);b=dot(ray,offset)
    discriminant=b*b-dot(offset,offset)+segment_length*segment_length
    if discriminant<0:raise ValueError(('fixed segment misses observed ray',discriminant))
    roots=[-b-math.sqrt(discriminant),-b+math.sqrt(discriminant)]
    if branch not in (0,1) or roots[branch]<=0:raise ValueError('invalid positive segment branch')
    return add(ray_origin,mul(ray,roots[branch]))


def projected_joint_pole(a,b,u,l,target_xy,project,preferred_hint,angle_limit=1.5707963267948966):
    """Fit one observed bend on the fixed-bone IK circle, within a bounded arc.

    This is a reference-pose retarget, not an image warp or a limb-length edit.
    A hidden joint should not be passed as an observation. The residual remains
    evidence for native review, never a visual approval. The bounded angular
    default arc retains the preferred bend side when depth is ambiguous. A
    measured visible joint can select the full circle explicitly; that choice
    and its residual must remain in the binding evidence for native review.
    """
    import math
    delta=sub(b,a);dist=length(delta)
    if not abs(u-l)+1.e-8<dist<u+l-1.e-8:raise ValueError(('unreachable reference joint',dist,u,l))
    axis=unit(delta);k=(u*u-l*l+dist*dist)/(2*dist)
    center=add(a,mul(axis,k));radius=math.sqrt(u*u-k*k)
    first=sub(preferred_hint,mul(axis,dot(preferred_hint,axis)))
    if length(first)<1.e-7:first=cross(axis,(0,0,1) if abs(axis[2])<.9 else (0,1,0))
    first=unit(first);second=unit(cross(axis,first))
    def evaluate(theta):
        pole=add(mul(first,math.cos(theta)),mul(second,math.sin(theta)))
        point=add(center,mul(pole,radius));px=project(point)
        error=sum((x-y)**2 for x,y in zip(px,target_xy))
        return error,pole,point
    steps=32
    grid=[-angle_limit+2*angle_limit*i/steps for i in range(steps+1)]
    index=min(range(len(grid)),key=lambda i:(evaluate(grid[i])[0],abs(grid[i])))
    low=grid[max(0,index-1)];high=grid[min(steps,index+1)]
    ratio=(math.sqrt(5)-1)/2
    for _ in range(26):
        left=high-ratio*(high-low);right=low+ratio*(high-low)
        if evaluate(left)[0]<=evaluate(right)[0]:high=right
        else:low=left
    theta=(low+high)/2;error,pole,point=evaluate(theta)
    return {'pole':pole,'joint':point,'residual_px':math.sqrt(error),'angle_rad':theta,
            'status':'FIXED_BONE_REFERENCE_FIT_NATIVE_ART_PENDING'}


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
        for k in ('top','brush','socket'):
            if k in p['tool']:result['tool'][k]=add(p['tool'][k],origin)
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
        for k in ('top','brush','socket'):
            if k in p['tool']:result['tool'][k]=turn(p['tool'][k])
    if look is not None:result["look"] = look
    return result
