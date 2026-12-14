"""Inactive U02/U03/U10/U20 adapter; call only after both real Master gates.

This module authors finite native drawing cels through the existing Helpers.
It has no scene import, frame evaluation, rendering, dispatcher or file writes.
Screen guides are manual 1080x1920 observations; all depths remain staging
inferences until actual native images are reviewed. No hidden joints are fitted.
"""
import math

STATUS = 'INACTIVE_CANDIDATE_NOT_EXECUTED_OR_VISUALLY_APPROVED'
SOURCE_SHA256 = '83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8'

# start, end, source key, module, function, cuff origin1080, scale, roll radians.
# Fourteen observed exposures; the broad holds in the old five-view module are
# superseded. Uniform reuse at37/39/52 approximates a different foreshortening.
U02 = (
    (27,28,27,'u02-hand-art/candidate.py','open_27',(900,885),450,0.),
    (29,30,29,'u02-hand-art-missing/candidate.py','over_knob_29',(732,803),450,0.),
    (31,32,31,'u02-hand-art-missing/candidate.py','folded_31',(786,935),450,0.),
    (33,34,33,'u02-hand-art/candidate.py','spread_35',(888,1156),450,0.),
    (35,36,35,'u02-hand-art/candidate.py','spread_35',(900,1100),450,0.),
    (37,38,37,'u02-hand-art/candidate.py','spread_35',(710,924),450,-.55),
    (39,40,39,'u02-hand-art/candidate.py','spread_35',(636,720),450,-.90),
    (41,42,41,'u02-hand-art-missing/candidate.py','edge_down_41',(564,611),450,0.),
    (43,44,43,'u02-hand-art/candidate.py','fork_43',(900,985),450,0.),
    (45,47,45,'u02-hand-art/candidate.py','fork_43',(980,1032),450,0.),
    (48,49,48,'u02-hand-art-missing/candidate.py','cuff_curl_48',(627,905),450,0.),
    (50,51,51,'u02-hand-art/candidate.py','curl_51',(1080,1135),450,0.),
    (52,53,52,'u02-hand-art/candidate.py','open_56',(1034,1510),450,.30),
    (54,56,56,'u02-hand-art/candidate.py','open_56',(566,936),450,0.),
)
TRAIL_FRAMES = frozenset((31,33,37,39,41,43,50,52))
TRAIL_ALPHA = .25                 # Explicit inference, not measured opacity.
U02_BASE = 43                     # Visible F43 source knob; one early registration.
U02_SOURCE_GEAR = (620.,910.)      # Manual source guide, about+/-30px.
U02_FRONT_CLEARANCE = .055        # Actual F51 knob/marking ray evidence; metres.
CURL_APERTURE = (-.77,.0025)
CUFF_EDGES = {
    'open_27': ((-.19,.115),(.19,-.115)),
    'spread_35': ((-.16,.14),(.16,-.14)),
    'fork_43': ((-.175,.14),(.175,-.14)),
    'curl_51': ((0,.3775),(0,-.3775)),
    'open_56': ((-.2375,.15),(.2375,-.15)),
    'over_knob_29': ((-.115,-.305),(.12,.30)),
    'folded_31': ((-.095,-.21),(.095,.21)),
    'edge_down_41': ((-.055,-.295),(.055,.295)),
    'cuff_curl_48': ((.155,-.365),(-.16,.365)),
}
# Existing read-only frozen-rim study: actual closest surface,42.285px from the
# approximate source guide. This is an inferred alternative, not exact contact.
U10_RIM_LOCAL = (.13092242181301117,-.11754120886325836,.0000010383417929915595)
U10_RIM_PIXEL = (515.449462890625,1090.6219482421875)
U10_RIM_DEPTH = .37201711535453796
U10_SOURCE_CONTACT = (550.,1115.)
U10_SOURCE_WRIST = (510.,1140.)


def _anchor_at(H, frame, name):
    row = H.timeline['frames'][frame-1]
    if row['frame'] != frame:
        raise ValueError('Frozen timeline is not indexed by native frame')
    return row['anchors']['hero.'+name]


def _turn(xy, angle):
    c,s = math.cos(angle),math.sin(angle)
    return (c*xy[0]-s*xy[1],s*xy[0]+c*xy[1])


def _trail_materials(obj, frame):
    """Copy only this trail's material slots; no shared material is modified.

    Existing emission is preserved. Transparent/Emission Mix Shader factor is
    an inferred per-surface alpha; overlapping fill/stroke surfaces can compound
    it. This is a bounded native trail, not an exact source blur reconstruction.
    """
    copies = {}
    for slot in obj.material_slots:
        original = slot.material
        if original is None:
            continue
        if original.name not in copies:
            material = original.copy()
            material.name = original.name+'.U02Trail.F%04d'%frame
            tree = material.node_tree
            outputs = [n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
            if len(outputs)!=1 or len(outputs[0].inputs['Surface'].links)!=1:
                raise ValueError('Trail requires the existing single-output emission material')
            output = outputs[0]
            link = output.inputs['Surface'].links[0]
            source = link.from_socket
            if link.from_node.type != 'EMISSION':
                raise ValueError('Only native ink emission materials are supported')
            tree.links.remove(link)
            transparent = tree.nodes.new('ShaderNodeBsdfTransparent')
            transparent.inputs['Color'].default_value = (1.,1.,1.,1.)
            mix = tree.nodes.new('ShaderNodeMixShader')
            mix.inputs[0].default_value = TRAIL_ALPHA
            tree.links.new(transparent.outputs[0],mix.inputs[1])
            tree.links.new(source,mix.inputs[2])
            tree.links.new(mix.outputs[0],output.inputs['Surface'])
            material.diffuse_color = (*material.diffuse_color[:3],TRAIL_ALPHA)
            material['uphill_trail_alpha_inferred'] = TRAIL_ALPHA
            copies[original.name] = material
        slot.material = copies[original.name]
    obj['prior_exposure_trail'] = True
    obj['trail_alpha_inferred'] = TRAIL_ALPHA
    obj.visible_shadow = False


def _u02_place(H, exposure, represented_frame, *, trail=False):
    # Keep the free early gestures near the visible source F43 knob instead
    # of borrowing F51's substantially lower source-camera knob guide. Late
    # low fan and release use their own finite observed registration; none
    # follows the lever continuously. No exposure/timing/drawing is changed.
    if exposure[0]>=54:
        base,source_gear = 56,(440.,850.)
    elif exposure[0]>=50:
        base,source_gear = 51,(670.,1090.)
    else:
        base,source_gear = U02_BASE,U02_SOURCE_GEAR
    gear = _anchor_at(H,base,'gear.grip')
    dx,dy = (gear['native_pixel'][i]-source_gear[i] for i in (0,1))
    scale,roll = exposure[6:8]
    origin = (exposure[5][0]+dx,exposure[5][1]+dy)
    # F51's actual aperture registration is retained by the F52 prior-position
    # trail at the PREVIOUS base pose, never re-gripped to the F52 moving lever.
    if exposure[4]=='curl_51':
        gap = _turn(CURL_APERTURE,roll)
        origin = tuple(gear['native_pixel'][i]-scale*gap[i] for i in (0,1))
    p = H.source_placement('hero',base,origin,scale,
                           depth=gear['camera_depth_m']-U02_FRONT_CLEARANCE,roll=roll)
    if H.frame==51 and not trail:
        anchor = H.anchor('hero','gear.grip')
        gap = _turn(CURL_APERTURE,p['roll'])
        p['origin'] = [anchor['pixel'][i]-p['scale']*gap[i] for i in (0,1)]
        p['depth'] = anchor['depth']-U02_FRONT_CLEARANCE
    p['registration_shift_1080'] = [dx,dy]
    p['registration_source_gear_1080'] = list(source_gear)
    p['observed_source_frame'] = exposure[2]
    p['manual_source_origin'] = list(exposure[5])
    return p


def _u02_draw(H, exposure, p, *, trail=False):
    from production.uphill_actor.driver_passenger import _palette
    art = H.load(exposure[3])
    limbs = H.load('native_limb_parts.py')
    edge = CUFF_EDGES[exposure[4]]
    delta = (edge[1][0]-edge[0][0],edge[1][1]-edge[0][1])
    length = math.hypot(*delta)
    normal = (delta[1]/length,-delta[0]/length)
    if normal[0]<0:
        normal = (-normal[0],-normal[1])
    # The actual F43 canary exposed a full extra sleeve across the title.
    # Retain the prior hand and only its local cuff ghost, not an inferred
    # full-length previous arm. Main opaque sleeves still close off-crop.
    extent = .45 if trail else 3.5
    exit_point = (normal[0]*extent,normal[1]*extent)
    def draw(ink):
        # Only the visible cuff-to-right-crop sleeve, not an inferred elbow.
        limbs.forearm(ink,exit_point,(0,0),skin='d10000',outline='080505',
                       radii=(length*(.53 if trail else .72),length*.50),edge=.032)
        with _palette(ink,'driver'):
            getattr(art,exposure[4])(ink)
    H.attach(draw,p)


def _u02(H):
    index = next(i for i,e in enumerate(U02) if e[0]<=H.frame<=e[1])
    exposure = U02[index]
    if H.frame in TRAIL_FRAMES:
        prior = U02[index-1]
        p_old = _u02_place(H,prior,prior[1],trail=True)
        obj = H.cel('U02.PriorExposure',p_old['depth']+.006,
                    lambda:_u02_draw(H,prior,p_old,trail=True))
        _trail_materials(obj,H.frame)
        H.note(scope='U02 finite prior-position trail',frame=H.frame,
               prior_exposure=list(prior[:2]),alpha_inferred=TRAIL_ALPHA,
               sleeve_extent_normalized=.45,
               placement=p_old,continuous_motion=False)
    p = _u02_place(H,exposure,H.frame)
    obj = H.cel('U02.'+exposure[4],p['depth'],lambda:_u02_draw(H,exposure,p))
    obj['drawing_function'] = exposure[4]
    H.note(scope='U02 exact finite exposure',range=list(exposure[:2]),placement=p,
           contact='APERTURE_GRIP_CANDIDATE' if H.frame==51 else 'FREE_GESTURE_NO_CONTROL_LOCK',
           source_guide_uncertainty_px=35,
           depth='55mm before the registered grip anchor; F51 rays clear knob markings, no certified wrap',
           family_foreshortening_approximation=exposure[0] in (37,39,52),
           omitted='Ambiguous F45 trail; slight54-to55 settle not independently fitted')


def _u03(H):
    from production.uphill_actor.driver_passenger import _local,_point,_long_arm,_normal_hand
    limbs = H.load('native_limb_parts.py')
    hands = H.load('contact-hand-additions/candidate.py')
    base = 57 if H.frame<=58 else 60 if H.frame<=60 else 63
    wrist_px = (555,1412) if base==57 else (560,1404) if base==60 else (530,1420)
    back = _anchor_at(H,base,'driver.back')['camera_depth_m']-.04
    depth = _anchor_at(H,base,'gear.grip')['camera_depth_m']-.025
    p = H.source_placement('hero',base,wrist_px,400,depth=depth)
    wrist = _point(H,base,wrist_px,depth)
    shoulder = _point(H,base,(45,1245),back)
    elbow = _point(H,base,(320,1605),(back+depth)/2)
    _long_arm(H,'U03.Driver.ConsoleSleeve',p,shoulder,elbow,wrist,(.23,.25,.105))
    _normal_hand(H,'U03.Driver.ConsoleHand',wrist,p,'driver',
                 'flat' if base==57 else 'grip',-.08,.65 if base==57 else .52)
    # Small opposite hand remains at the upper-left real rim. Same existing
    # frozen surface is used as a candidate; U03 contact has not been ray-fitted.
    rim = H.rim('hero',U10_RIM_LOCAL)
    ww = H.project(H.m.cast((rim['pixel'][0]-8)/2,(rim['pixel'][1]+8)/2,rim['depth']-.006))
    start = _point(H,57,(70,1110),_anchor_at(H,57,'driver.back')['camera_depth_m']-.04)
    def wheel_sleeve(k):
        limbs.forearm(k,_local(p,start['pixel']),_local(p,ww['pixel']),
                       skin='d10000',outline='080505',radii=(.06,.04),edge=.012)
    H.cel('U03.Driver.WheelSleeve',(start['depth']+ww['depth'])/2,
          lambda:H.attach(wheel_sleeve,p),[start,ww])
    _normal_hand(H,'U03.Driver.WheelHand',ww,p,'driver','grip',.65,.28)
    if base==57:
        # Only the observed thin bare strip beside the seat; no raised hand.
        depthp = _anchor_at(H,57,'passenger.back')['camera_depth_m']-.01
        pp = H.source_placement('hero',57,(728,1540),400,depth=depthp)
        H.cel('U03.Passenger.LowerArmStrip',pp['depth'],
              lambda:H.attach(lambda k:limbs.forearm(k,(0,0),(-.01,.60),
                  skin='d69e90',outline='080505',radii=(.0225,.025),edge=.008),pp))
    else:
        wp = (700,1390) if base==60 else (520,1262)
        ep = (718,1610) if base==60 else (640,1530)
        # Passenger foreground crosses the driver's console hand at61-65.
        hand_depth = depth-.06
        sleeve_depth = _anchor_at(H,base,'passenger.back')['camera_depth_m']+.015
        pp = H.source_placement('hero',base,wp,400,depth=hand_depth)
        a = _point(H,base,ep,sleeve_depth)
        b = _point(H,base,wp,hand_depth)
        def arm(k):
            limbs.forearm(k,_local(pp,a['pixel']),_local(pp,b['pixel']),
                           skin='d69e90',outline='080505',
                           radii=(.032,.035) if base==60 else (.125,.08),edge=.014)
        H.cel('U03.Passenger.Forearm',(a['depth']+b['depth'])/2,
              lambda:H.attach(arm,pp),[a,b])
        fn = hands.passenger_stop_60 if base==60 else hands.passenger_stop_63
        H.cel('U03.Passenger.OpenHand',pp['depth'],lambda:H.attach(fn,pp))
    H.note(scope='U03 arms and hands only',base_frame=base,
           driver_hand='Existing flat/grip construction; approximate small rear view',
           passenger='Source-specific open hands; no raised hand57-58; free gesture',
           garment_owner='Root rear head/hood/polo adapter; cover passenger forearm support at(640,1530)',
           depth='Inferred depth gradients; passenger arm precedes driver hand61-65',
           hidden_joints='Sleeve support guides are not measured hidden anatomy',
           rim_contact_candidate=rim)


def _u10(H):
    from production.uphill_actor.driver_passenger import _local
    hands = H.load('contact-hand-additions/candidate.py')
    limbs = H.load('native_limb_parts.py')
    shift = tuple(U10_RIM_PIXEL[i]-U10_SOURCE_CONTACT[i] for i in (0,1))
    origin = tuple(U10_SOURCE_WRIST[i]+shift[i] for i in (0,1))
    p = H.source_placement('hero',167,origin,400,depth=U10_RIM_DEPTH)
    rim = H.rim('hero',U10_RIM_LOCAL)
    # Source contact-relative wrist guide, scaled/rolled by the actual camera.
    gap = _turn((.10,-.0625),p['roll'])
    p['origin'] = [rim['pixel'][i]-p['scale']*gap[i] for i in (0,1)]
    p['depth'] = rim['depth']
    end = H.source_point('hero',167,(100+shift[0],2050+shift[1]),.18)
    wrist = H.project(H.m.cast(p['origin'][0]/2,p['origin'][1]/2,rim['depth']+.003))
    def sleeve(k):
        limbs.forearm(k,_local(p,end['pixel']),(0,0),skin='d10000',outline='080505',
                       radii=(.40,.24),edge=.035)
        k.taper(_local(p,end['pixel']),(0,0),.045,.02,'dd2b12',False)
    H.cel('U10.VisibleForearm',(end['depth']+wrist['depth'])/2,
          lambda:H.attach(sleeve,p),[end,wrist])
    for part,offset in (('far',.008),('near',-.009)):
        H.cel('U10.RimHand.'+part,rim['depth']+offset,
              lambda part=part:H.attach(lambda k:hands.driver_wheel_167(k,part=part),p))
    H.note(scope='U10 two visible rim fragments and cropped forearm',
           source_frame=167,held_range=[167,193],placement=p,rim=rim,
           original_guide_offset_px=list(shift),
           contact='Closest recorded actual rim surface; not source-exact reach proof',
           depth='Inferred8mm far /9mm near optical offsets; actual rim supplies occlusion',
           hidden_parts='No full fist, fingers behind rim, elbow or upper arm')


def _u20(H):
    # Adopt the byte-identical scratch body-cels/u20_footwell.py at this pending
    # path later. No fallback import outside the project source boundary.
    art = H.load('body-cels/u20_footwell.py')
    key,base = ('initial',371) if H.frame<=374 else ('later',375)
    foot = min(_anchor_at(H,base,'foot.'+p)['camera_depth_m']
               for p in ('clutch','brake','accelerator'))
    gear = _anchor_at(H,base,'gear.grip')['camera_depth_m']
    wheel = _anchor_at(H,base,'steering.right')['camera_depth_m']
    depths = {'far_trouser':foot-.06,'far_shoe_tip':foot-.058,
              'near_trouser':foot-.16,'near_shoe_tip':foot-.162,
              'wheel_hand_fragment':wheel-.012,
              'console_hand':gear-.012,'console_cuff':gear-.014}
    placements = {}
    for layer in depths:
        p = H.source_placement('hero',base,art.SOURCE_PORTS_1080[key][layer],400,
                               depth=depths[layer])
        placements[layer] = p
        marks = []
        if layer in ('near_trouser','far_trouser'):
            # M01 proved a constant foot-depth plane went behind the seat.
            # This finite inverse-depth support keeps the upper cloth behind
            # the real rim, but its lower visible continuation before the
            # cushion. Screen contours and all shoe/hand planes are unchanged.
            for x in (-256.,1340.):
                for y in (800.,2100.):
                    z = 1/(1/1.02+(y-950.)/1000.*(1/.42-1/1.02))
                    if layer=='far_trouser':
                        z += .025
                    marks.append(H.source_point('hero',base,(x,y),z))
        H.cel('U20.'+layer,p['depth'],
              lambda layer=layer,p=p:H.attach(lambda k:art.draw_layer(k,key,layer),p),marks)
    H.note(scope='U20 seven source-visible fragments only',key=key,placements=placements,
           visible_ports=art.ports(key),contacts='No pedal identity/press or knob grasp inferred',
           depth='Two trouser supports vary inverse-depth1.02m@y950 to0.42m@y1950, far cloth+25mm; other layers retain control-derived planes',
           hidden_parts='No hip/knee/hidden ankle, complete far shoe, head or shoulder')


def author_hands(H):
    """Root-owned dispatcher calls this after Helpers verifies both Masters."""
    if H.api.get('verified_frozen') is not True:
        raise RuntimeError('Both actual frozen Master packages are required')
    if 27<=H.frame<=56:
        _u02(H)
    elif 57<=H.frame<=65:
        _u03(H)
    elif 167<=H.frame<=193:
        _u10(H)
    elif 371<=H.frame<=379:
        _u20(H)
    # All records go through H.note; caller does not need a return value.
