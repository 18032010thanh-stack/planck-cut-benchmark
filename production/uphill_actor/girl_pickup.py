"""UNEXECUTED draft: call only after the parent verifies BOTH frozen Masters.

No imports, scene calls, loading, binding or rendering occur at module scope.
H is the parent's frozen-scene helper, not defined or activated by this draft.
H pixels/origins/scales are 1080px; H.attach performs the 540px conversion.
Only U12, U14 and U24 are covered. Source guides are approximate registrations,
not actual occlusion/contact approval. First native canaries: 214/246/252/435.

Basis: pending_uphill_actor/body-cels/GIRL_U14_GUIDES.json and girl_u14.py;
pickup-girl-placement/PICKUP_GIRL_LANDMARKS.json;
pickup-glasses-hands/TRANSFER_TIMING_F431_F435.json; actual frozen rim study
pipeline-audit/uphill-actor-bindings/WHEEL_RIM_SURFACE_PROJECTION.json.
No reference pictures, new art, idle/blink/mouth generators or interpolation.
"""

STATUS = 'M03_LOCAL_CLOSURE_REPAIR_CANDIDATE'


def _point_record(point):
    return {k: (list(point[k]) if k != 'depth' else float(point[k]))
            for k in ('pixel', 'world', 'owner_local', 'depth') if k in point}


def _placement_record(p):
    return {'origin_px1080': list(p['origin']), 'scale_px_per_unit': p['scale'],
            'roll': p['roll'], 'depth_m': p['depth'],
            'world': list(p['world']), 'owner_local': list(p['owner_local'])}


def _cel(H, objects, name, placement, draw, marks=(), soot=None):
    obj = H.cel(name, placement['depth'],
                lambda: H.attach(draw, placement),
                marks=(placement['world'], *marks))
    objects.append(obj)
    if soot is not None:
        soot.apply(obj)  # Native sentinel slots only, after this actual Cel exists.
    return obj


def _local(point, placement):
    from math import cos, sin
    x = (point['pixel'][0] - placement['origin'][0]) / placement['scale']
    y = (point['pixel'][1] - placement['origin'][1]) / placement['scale']
    c, s = cos(placement['roll']), sin(placement['roll'])
    return (c*x+s*y, -s*x+c*y)


def _head_origin(box, scale, local_center):
    # Uniform authored-view registration; not a newly measured anatomical neck.
    return ((box[0]+box[2])/2-local_center[0]*scale,
            (box[1]+box[3])/2-local_center[1]*scale)


def _support_marks(H, vehicle, base, origin, scale, roll, controls):
    """Finite drawing supports; keep the existing projected paths unchanged."""
    from math import cos, sin
    c, s = cos(roll), sin(roll)
    return [H.source_point(vehicle, base,
                           (origin[0]+scale*(c*x-s*y),
                            origin[1]+scale*(s*x+c*y)), depth)
            for x, y, depth in controls]


def _arm(H, objects, name, vehicle, base, origin, depth, scale, ports, radii,
         sleeve_scale, identity, art, limbs, assembly, ink, soot=None,
         current_wrist=None, wrist_overlap_px=0.):
    from math import atan2, hypot, pi
    place = H.source_placement(vehicle, base, origin, scale, depth=depth)
    points = [H.source_point(vehicle, base, xy, depth) for xy in ports[:2]]
    points.append(current_wrist if current_wrist is not None else
                  H.source_point(vehicle, base, ports[2], depth))
    shoulder, elbow, wrist = [_local(p, place) for p in points]
    draw_wrist = wrist
    if wrist_overlap_px:
        dx, dy = wrist[0]-elbow[0], wrist[1]-elbow[1]
        distance = hypot(dx, dy)
        draw_wrist = (wrist[0]+dx/distance*wrist_overlap_px/scale,
                      wrist[1]+dy/distance*wrist_overlap_px/scale)
    palette = assembly.PALETTES[identity]
    outfit = art.girl_outfit if identity == 'girl' else art.pickup_outfit
    options = {'soot': soot is not None} if identity == 'pickup' else {}
    angle = atan2(elbow[1]-shoulder[1], elbow[0]-shoulder[0])-pi/2

    def draw(k):
        limbs.bare_arm(k, shoulder, elbow, draw_wrist, skin=palette['skin'],
                       outline=palette['line'],
                       radii=tuple(r/scale for r in radii), edge=2.1/scale)
        assembly.attach(k, lambda q: outfit(q, part='sleeve', **options),
                        shoulder, scale=sleeve_scale/scale, roll=angle)
    _cel(H, objects, name, place, draw,
         marks=tuple(p['world'] for p in points), soot=soot)
    return [_point_record(p) for p in points]


def author_girl(ctx, frame, m, ink, H):
    """Nine exact source exposures; far grasp held, near action finite.

    ctx/m belong to the parent author protocol. The parent gate must run before
    entering this function; no gate identity or scene loader is invented here.
    """
    if not 246 <= frame <= 265:
        return {'actor': 'girl', 'frame': frame, 'active': False}
    girl = H.load('body-cels/girl_u14.py')
    hands = H.load('girl-wheel-hands/candidate.py')
    art = H.load('uphill_identity_drawings_candidate.py')
    assembly = H.load('body-cels/assembly.py')
    limbs = H.load('native_limb_parts.py')
    start, end, body, head_key, hand_key = next(
        exposure for exposure in girl.EXPOSURES if exposure[0] <= frame <= exposure[1])

    # Six source body holds. Hidden B/C/D wrist registrations are explicitly
    # inferred from the existing hand's visible tip; they are NOT contact claims.
    # (representative, head bbox, near shoulder contour/proxy, elbow, wrist)
    guides = {
        'A': (246, (425,556,1034,1177), (811,1234), (532,1495), (294,977)),
        'B': (248, (420,570,1040,1190), (820,1254), (620,1580), (393,1157)),
        'C': (250, (410,575,1040,1205), (840,1270), (885,1735), (612,1313)),
        'D': (252, (400,585,1020,1205), (825,1275), (790,1695), (414,1239)),
        'E': (260, (405,580,1040,1205), (840,1270), (625,1540), (285,1000)),
        'F': (262, (404,576,1043,1204), (852,1274), (612,1512), (282,979)),
    }
    base, box, shoulder, elbow, wrist_xy = guides[body]
    objects = []
    # One uniform head/body scale across all holds; preserve the authored shape.
    head_scale = 472.0
    origin = _head_origin(box, head_scale, (.02, -.6125))
    # M01 actual214/246/252/435 review: clear the frozen header/headrest.
    # Finite camera-facing drawing supports, not physical head-depth claims.
    head = H.source_placement('skyline', base, origin, head_scale, depth=.30)
    torso = H.source_placement('skyline', base, origin, head_scale, depth=.52)
    # M02 exposed the finite lower hem. Retain its source-derived contour,
    # but tuck only that support behind the real cushion, without new legs.
    # The front row lies below the blouse; the .85m rows enclose the hem.
    lower_support = _support_marks(H, 'skyline', base, origin, head_scale, 0.,
        [(x,y,d) for y,d in ((.87,.52),(.96,.85),(1.14,.85)) for x in (-.50,.50)])
    back = H.anchor('skyline', 'driver.back')

    # True frozen rim surface points, relative to Skyline.Steering.control.
    # These are finger targets. They deliberately do not equal wrist targets.
    far_local = (.0717224777, -.1837854534, -.0134472251)
    near_local = (.1245065331, -.1539830863, .0117174089)
    far = H.rim('skyline', far_local)
    near = H.rim('skyline', near_local)
    hand_scale = 400.0
    far_port = hands.LANDMARKS['far_wrap_246_265']['rim_region']
    near_port = hands.LANDMARKS['near_wrap_246_265']['rim_region']
    far_wrist_xy = tuple(far['pixel'][i]-hand_scale*far_port[i] for i in (0,1))
    if hand_key == 'wrap':
        wrist_xy = tuple(near['pixel'][i]-hand_scale*near_port[i] for i in (0,1))
    # 2mm separation is a declared Cel-plane inference, not a raycast verdict.
    # Rim results are already evaluated at this frame. Do not reinterpret
    # their current projection in F246 and apply the owner/camera change twice.
    far_hand = H.source_placement('skyline', frame, far_wrist_xy, hand_scale,
                                  depth=far['depth']-.002)
    # The observed free fingers cross the native rim's front/side silhouette;
    # the actual two wraps retain their measured frozen surface depths.
    near_depth = near['depth']-.002 if hand_key in ('wrap','return_260') else .375
    near_base = frame if hand_key == 'wrap' else base
    near_hand = H.source_placement('skyline', near_base, wrist_xy, hand_scale,
                                   depth=near_depth)
    current_wrist = dict(pixel=near_hand['origin'], world=near_hand['world'],
                         owner_local=near_hand['owner_local'], depth=near_hand['depth'])

    _cel(H, objects, 'Girl.U14.head', head,
         lambda k: girl.girl_head_u14(k, head_key))
    _cel(H, objects, 'Girl.U14.blouse', torso,
         lambda k: girl.girl_body_layer(k, body, 'torso', assembly_api=assembly,
                                       neck=(0,0), scale=1., roll=0.),
         marks=tuple(p['world'] for p in lower_support))
    # F252 elbow support was .943m behind the .651m cushion. This finite
    # support reveals the complete source bend and closes it into the wrist.
    arm_depth = .50
    arm_ports = _arm(H, objects, 'Girl.U14.near_arm', 'skyline', base,
                     origin, arm_depth, head_scale,
                     (shoulder, elbow, wrist_xy), (42,34,18), 440,
                     'girl', art, limbs, assembly, ink, current_wrist=current_wrist)
    # No far elbow or complete far arm: source does not show them.
    _cel(H, objects, 'Girl.U14.far_hand', far_hand, hands.far_wrap_246_265,
         marks=(far['world'],))
    _cel(H, objects, 'Girl.U14.near_hand', near_hand,
         lambda k: girl.near_hand_u14(k, hand_key,
                                     existing_wrap=hands.near_wrap_246_265),
         marks=(near['world'],) if hand_key == 'wrap' else ())
    return {
        'actor': 'girl', 'frame': frame, 'active': True, 'shot': 'U14',
        'exposure': [start,end], 'body': body, 'head': head_key, 'near_hand': hand_key,
        'object_names': [o.name for o in objects],
        'placements': {'head': _placement_record(head),
                       'torso': _placement_record(torso),
                       'far_wrist': _placement_record(far_hand),
                       'near_wrist': _placement_record(near_hand)},
        'back_anchor_evidence_only': _point_record(back),
        'lower_garment_supports': [_point_record(p) for p in lower_support],
        'near_arm_ports': arm_ports,
        'contacts': {
            'far': {'steering_control_local': far_local, **_point_record(far)},
            'near': {'active': hand_key == 'wrap', 'steering_control_local': near_local,
                     **_point_record(near)},
            'near_return': 'Upper-rim region only; no exact F260 contact measured',
        },
        'inferences': [
            'Fixed uniform head registration uses authored silhouette center; hidden neck is not measured.',
            'B/C/D wrist origins and B/C/D/E shoulder ports are local drawing registration inferences.',
            'Surface contours are arm construction guides, not measured skeletal joint centers.',
            'M01 image-bound supports: head .30m, torso .52m, near arm .50m; ray evidence preserves frozen occluders.',
            'M03 only the existing lower garment support recedes to .85m behind the measured .648-.786m seat; no hidden anatomy added.',
            'Free near fingers use .375m front/side support; no new wheel-contact assertion or world-space reach PASS.',
            'F uses the same actual rim grasp as A; 10-13px endpoint differences are within source tolerance.',
        ],
        'unresolved': ['C/D support closures must be checked against actual wheel/caption occlusion',
                       'No far elbow/hidden lower-body completion',
                       'Head silhouette aspect differs slightly from source; no anisotropic warp'],
        'visual_status': 'REPAIR_NOT_YET_RENDERED',
    }


def _pickup_free_hand(ink, kind, roll):
    # Existing palm/cup views, with pickup colors only during this native draw.
    paint = ink.paint
    remap = {ink.BR: 'c68b54', ink.BS: 'a7683f', ink.K: '100c0b'}
    def recolor(fill, width, outline):
        return paint(remap.get(fill, fill), width, remap.get(outline, outline))
    ink.paint = recolor
    try:
        ink.hand(0, 0, a=roll, kind=kind, g=True, s=1/200)
    finally:
        ink.paint = paint


def author_pickup(ctx, frame, m, ink, H):
    """U12 endpoint gesture and one U24 glasses transfer; one prop owner.

    Full source reach timing is not measured at429-430. The finite proposed
    hold below must not be reported as an exact observed exposure at those frames.
    """
    if not (214 <= frame <= 231 or 419 <= frame <= 454):
        return {'actor': 'pickup_driver', 'frame': frame, 'active': False}
    art = H.load('uphill_identity_drawings_candidate.py')
    hands = H.load('pickup-glasses-hands/candidate.py')
    assembly = H.load('body-cels/assembly.py')
    limbs = H.load('native_limb_parts.py')
    burnt = frame >= 419
    soot = H.load('uphill_soot_material.py') if burnt else None
    objects = []
    if not burnt:
        endpoint = frame == 231
        state, interval = ('free_open', [231,231]) if endpoint else ('free_cup', [214,230])
        base, scale = (231 if endpoint else 214), 210.
        box = (536,712,769,970) if endpoint else (529,709,753,959)
        shoulder = (703,964) if endpoint else (688,948)
        elbow = (807,1041) if endpoint else (792,1022)
        wrist = (816,950) if endpoint else (799,949)
    else:
        scale = 470.
        if frame <= 430:
            state, interval, base = 'low_worn', [419,430], 428
            box, shoulder, elbow, wrist = (368,607,889,1178), (706,1305), (748,1498), (306,1556)
        elif frame == 431:
            state, interval, base = 'temple_worn', [431,431], 431
            box, shoulder, elbow, wrist = (376,620,904,1180), (706,1305), (787,1608), (756,1205)
        elif frame <= 433:
            state, interval, base = 'lowered_pinch', [432,433], 432
            box, shoulder, elbow, wrist = (376,620,904,1180), (706,1305), (787,1608), (756,1205)
        else:
            state, interval, base = 'detached_held', [434,454], 434
            box, shoulder, elbow, wrist = (386,621,885,1178), (740,1320), (837,1568), (559,1476)
    # Register the existing view about the source-visible neck; one finite
    # cap/head roll per shot, with unchanged face paths and exposure timing.
    origin = ((598,968) if endpoint else (590,956)) if not burnt else (
        (545,1177) if state == 'low_worn' else (550,1185) if state in ('temple_worn','lowered_pinch') else (550,1181))
    head_roll = .35 if burnt else .27
    head_depth = .52 if burnt else 2.05
    head = H.source_placement('pickup', base, origin, scale,
                              depth=head_depth, roll=head_roll)
    # The M02 rolled cap still met roof at .445-.521m. Move only its upper
    # support to .40m; the face/glasses row and all hand depths stay at M02.
    cap_support = _support_marks(H, 'pickup', base, origin, scale, head_roll,
        [(x,y,d) for y,d in ((-1.22,.40),(-.90,.40),(-.78,.52))
         for x in (-.65,.65)]) if burnt else []
    torso = H.source_placement('pickup', base, origin, scale,
                               depth=.42 if burnt else 2.05)
    back = H.anchor('pickup', 'driver.back')
    sill = H.anchor('pickup', 'driver_window.sill')
    head_owned = state not in ('lowered_pinch', 'detached_held')
    # The near-face pinch stays close to face depth. Low/outside arm planes use
    # the actual sill depth; this is not a claim of a measured support patch.
    near_face = state in ('temple_worn', 'lowered_pinch')
    hand_depth = head['depth']-.008 if near_face else sill['depth']-.006
    hand_scale = 240. if not burnt else (405. if near_face else 450.)
    hand_roll = -.15 if state == 'low_worn' else 0.
    hand = H.source_placement('pickup', base, wrist, hand_scale,
                              depth=hand_depth, roll=hand_roll)
    worn = H.source_placement('pickup', base, origin, scale,
                              depth=head['depth'], roll=head_roll)
    prop = None
    if state == 'lowered_pinch':
        # Neck-origin worn-view prop moved down-left once. The transfer is an
        # ownership inference at432; exact physical release is not observable.
        # Authored bridge(-.115,-.465), rotated .25rad at470px/unit, lands
        # approximately on source(439,958). The visible temple pinch is a region.
        prop = H.source_placement('pickup', base, (437,1183), 470., depth=hand_depth, roll=.25)
    elif state == 'detached_held':
        # Fit the visible long temples/lens group, not an invented hidden pinch.
        prop = H.source_placement('pickup', base, (252,1346), 470., depth=hand_depth, roll=.25)

    def head_draw(k):
        art.pickup_head(k, 'reply_454' if not head_owned else 'window_214',
                        soot=burnt, uncovered=not head_owned)
        if head_owned:
            art.pickup_glasses(k, soot=burnt, view='worn')
    _cel(H, objects, 'Pickup.head_with_worn_prop' if head_owned else 'Pickup.uncovered_head',
         head, head_draw, marks=tuple(p['world'] for p in cap_support), soot=soot)
    _cel(H, objects, 'Pickup.jersey', torso,
         lambda k: art.pickup_outfit(k, part='torso', soot=burnt), soot=soot)
    # Keep the raised/held arm outside the actual sill, continuous with its
    # hand. M01 averaging with the head put the F435 elbow behind the door.
    arm_depth = hand_depth+.004
    current_wrist = dict(pixel=hand['origin'], world=hand['world'],
                         owner_local=hand['owner_local'], depth=hand['depth'])
    arm_ports = _arm(H, objects, 'Pickup.outer_arm', 'pickup', base, origin,
                     arm_depth, scale, (shoulder,elbow,wrist),
                     (25,22,17) if not burnt else (62,49,43 if state == 'detached_held' else 34),
                     250. if not burnt else 560., 'pickup', art, limbs, assembly,
                     ink, soot=soot, current_wrist=current_wrist,
                     wrist_overlap_px=16. if state == 'detached_held' else 0.)

    def draw_hand_cel():
        if prop is not None:
            H.attach(lambda k: art.pickup_glasses(
                k, soot=True, view='held_454' if state == 'detached_held' else 'worn'), prop)
        if not burnt:
            H.attach(lambda k: _pickup_free_hand(
                k, 'palm_up' if state == 'free_open' else 'cup_upright', .8), hand)
        else:
            H.attach(hands.temple_pinch_432 if near_face else hands.held_435_454, hand)
    # Glasses and hand share one actual native Cel after432: no second worn prop.
    hand_obj = H.cel('Pickup.outer_hand_with_prop' if prop else 'Pickup.outer_hand',
                     hand_depth, draw_hand_cel,
                     marks=(hand['world'], prop['world'] if prop else sill['world']))
    objects.append(hand_obj)
    if soot is not None:
        soot.apply(hand_obj)
    return {
        'actor': 'pickup_driver', 'frame': frame, 'active': True,
        'shot': 'U24' if burnt else 'U12', 'state': state, 'proposed_exposure': interval,
        'object_names': [o.name for o in objects], 'soot': burnt,
        'placements': {'head': _placement_record(head), 'torso': _placement_record(torso),
                       'wrist': _placement_record(hand),
                       'glasses': _placement_record(prop if prop is not None else worn)},
        'back_anchor_evidence_only': _point_record(back),
        'cap_supports': [_point_record(p) for p in cap_support],
        'wrist_join': {'overlap_px1080':16 if state == 'detached_held' else 0,
                       'held_wrist_radius_px1080':43 if state == 'detached_held' else None,
                       'hand_and_prop_registration_unchanged':True},
        'outer_arm_ports': arm_ports, 'sill': _point_record(sill),
        'glasses': {'native_cel_owner': 'head' if head_owned else 'outer_hand',
                    'drawing_count': 1, 'fully_detached': state == 'detached_held',
                    'first_fully_detached_source_frame': 434, 'duplicate_or_trail': False,
                    'exact_grasp_world': None},
        'inferences': [
            'U12 holds214 through230 then uses observed231 endpoint; interior switch timing unmeasured.',
            'U24 low hold extends through430; source419/428 and431 bracket unmeasured429-430 reach.',
            '431 reuses the near-face pinch silhouette;432-433 lowering and434 detachment are observed.',
            'Reply head reused from432 when eyes emerge; no newly measured mouth exposure is claimed.',
            'Held434 pose extends through454; endpoint differences are within manual placement tolerance.',
            'Source-visible neck origins and finite .27/.35rad head rolls retain existing identity paths.',
            'M01 image-bound supports: U12 head/torso2.05m; U24 head.52m/torso.42m; outside arm handdepth+.004m.',
            'M03 cap-only support .40m clears the measured roof; face/glasses remain on the M02 .52m support.',
            'M03 detached-hand wrist is overlapped by16px with43px arm radius; hand paths, position and prop ownership are unchanged.',
            'Upper-arm centers, finite Cel depths and held-prop origin remain view registrations, not hidden anatomy.',
            'Clean free hand uses existing oblique cup/palm views with pickup palette, without new art.',
        ],
        'unresolved': ['Actual sill/arm, pillar/torso and caption/hand occlusion need native canaries',
                       'Hand/prop exact pinch is caption-hidden; no invented contact point',
                       'Inner arm and lower body omitted because source does not establish visible anatomy'],
        'visual_status': 'REPAIR_NOT_YET_RENDERED',
    }
