"""UNEXECUTED exterior fragment draft; entry point author_exteriors(H).

The parent must instantiate H only after both actual frozen Master gates.
No top-level imports, H calls, scene evaluation, registration or rendering.
All neck origins come from real seat owner-local positions plus fixed metre
offsets. Scale/roll follow projected vehicle-local +Z; no static screen overlay.
These are finite camera-facing native drawings, not invented 3D head turnarounds.

Basis: exterior-visibility/OBSERVATIONS.json (73/84/124), existing source280
cap/yellow-shoulder observation, and exact source194/232/380 viewed through
Video Tool at1080px for this draft. No audio requested. All extended holds are
continuity inferences; source framing/occlusion still needs an actual canary.
Do not substitute the cropped U03 rear drawings: their open crop seams would
be exposed here. New paths are tiny faceless backs and one observed F194 mouth.
"""

STATUS = 'M01_U11_IMAGE_BOUND_REGISTRATION_REPAIR'


def _placement(H, vehicle, local, metres_per_unit):
    from math import atan2, hypot
    neck = H.world_point(vehicle, local)
    up_local = (local[0], local[1], local[2]+.1)
    up = H.world_point(vehicle, up_local)
    dx = up['pixel'][0]-neck['pixel'][0]
    dy = up['pixel'][1]-neck['pixel'][1]
    scale = hypot(dx, dy)*metres_per_unit/.1
    if neck['depth'] <= .025 or scale <= .001:
        return None, neck, up
    return dict(origin=neck['pixel'], scale=scale, roll=atan2(dx,-dy),
                depth=neck['depth'], world=neck['world'], owner_local=local), neck, up


def _neck(H, vehicle, role, offset):
    seat = H.anchor(vehicle, role+'.seat')
    local = tuple(seat['owner_local'][i]+offset[i] for i in range(3))
    return local, seat


def _chest(ink, identity):
    """Only a small upper-chest/collar support patch; no hidden hem or limbs."""
    colors = {'driver': ('d10000','dd2b12','080505'),
              'passenger': ('294b1e','213a18','0d0908'),
              'pickup': ('f1f900','078d2a','100c0b'),
              'girl': ('e3e9e6','332c2a','634035')}
    fill, collar, line = colors[identity]
    ink.push(s=1/200)
    try:
        ink.p('M-28 0 L-78 17 -91 47 -80 91 L78 91 89 43 72 18 29 1Z',
              fill, 4.2 if identity != 'girl' else 2.7, line)
        if identity == 'driver':
            ink.p('M-29 -31 L-60 -33 -65 -8 Q-45 16 -4 34 L-8 1Z', fill,3.8,line)
            ink.p('M28 -30 L57 -35 64 -8 Q45 16 -4 34 L5 1Z', fill,3.8,line)
            ink.p('M-19 -8 L-7 3 -3 26 8 3 17 -9 9 21 -3 35 -21 13Z', collar)
        else:
            ink.p('M-27 0 L-6 18 -26 40 -47 20Z', collar,2.4,line)
            ink.p('M5 18 L28 1 48 20 17 43Z', collar,2.4,line)
    finally:
        ink.pop()


def _tiny_back(ink, identity, chest=False):
    """Closed crown/nape only, with no face and no U03 crop seams."""
    driver = identity == 'driver'
    skin, hair, line = ('dca286','2c180f','080505') if driver else (
        'd69e90','80756b','0d0908')
    ink.push(s=1/200)
    try:
        ink.p('M-48 -119 L48 -119 42 -49 23 -16 23 9 -24 9 -27 -21 -46 -53Z',
              skin, 4., line)
        if driver:
            ink.p('M-66 -93 L-78 -190 -48 -238 Q0 -245 51 -234 L78 -191 '
                  '65 -95 39 -77 -38 -77Z', hair,4.7,line)
        else:
            ink.p('M-68 -82 Q-88 -135 -71 -190 Q-53 -216 5 -216 '
                  'L62 -198 Q83 -157 67 -91 L41 -67 -40 -68Z', hair,4.7,line)
    finally:
        ink.pop()
    if chest:
        _chest(ink, identity)


def _pickup_back_fragment(ink):
    """Source280: pale backward cap, tan nape and yellow shoulder; no face."""
    ink.push(s=1/200)
    try:
        ink.p('M-40 -109 L45 -107 42 -31 24 4 -27 3 -42 -32Z',
              'c68b54',4.,'100c0b')
        ink.p('M-77 -112 Q-91 -176 -48 -210 Q-8 -232 45 -211 '
              'Q85 -190 87 -128 L75 -107Z', 'd7d7d5',4.8,'100c0b')
        ink.p('M51 -123 L95 -113 105 -96 67 -100Z', 'd6d6d4',3.8,'100c0b')
    finally:
        ink.pop()
    _chest(ink, 'pickup')


def _driver_queue_x_head(ink, quarter):
    """Single F194 quarter-X exposure with its small open, uneven mouth."""
    original = ink.p
    old_mouth = 'M16 -61 Q35 -68 57 -65'
    removed = []
    def without_old_mouth(path, *args, **kwargs):
        if path == old_mouth:
            removed.append(path)
            return
        return original(path, *args, **kwargs)
    ink.p = without_old_mouth
    try:
        quarter.driver_quarter_x_336(ink)
    finally:
        ink.p = original
    if len(removed) != 1:
        raise ValueError('Quarter-X source changed; do not draw two mouth states')
    ink.push(s=1/200)
    try:
        ink.p('M-14 -59 Q-18 -75 -4 -78 Q7 -80 18 -73 L32 -65 '
              'Q43 -67 53 -72 L57 -67 56 -49 Q48 -42 37 -48 '
              'L21 -55 8 -61 -3 -58 Q-10 -52 -14 -59Z', '67241f',2.8,'080505')
        ink.p('M-8 -66 Q2 -72 13 -65 L35 -55 49 -57 L48 -49 '
              '33 -52 13 -61 Q1 -67 -8 -61Z', 'b65b49')
    finally:
        ink.pop()


def _tinted_hand(ink, identity, kind, roll=0.):
    """Reuse an existing small hand view with a scoped identity palette."""
    skin, shade, line = {'driver':('dca286','c78e77','080505'),
                         'pickup':('c68b54','a7683f','100c0b')}[identity]
    original = ink.paint
    palette = {ink.SK:skin, ink.SH:shade, ink.K:line}
    def paint(fill, width, outline):
        return original(palette.get(fill,fill),width,palette.get(outline,outline))
    ink.paint = paint
    try:
        ink.hand(0,0,a=roll,kind=kind,s=1/200)
    finally:
        ink.paint = original


def _strip(H, records, name, vehicle, start, end, radii, fill, outline):
    """Visible band between explicit local endpoints; no hidden joint solve."""
    from math import hypot
    a, b = H.world_point(vehicle,start), H.world_point(vehicle,end)
    if min(a['depth'],b['depth']) <= .025:
        return
    widths = []
    for point, local, radius in ((a,start,radii[0]),(b,end,radii[1])):
        high = H.world_point(vehicle,(local[0],local[1],local[2]+radius))
        widths.append(hypot(high['pixel'][0]-point['pixel'][0],
                            high['pixel'][1]-point['pixel'][1])/2)
    aa, bb = tuple(v/2 for v in a['pixel']), tuple(v/2 for v in b['pixel'])
    def draw():
        H.ink.taper(aa,bb,widths[0]+.45,widths[1]+.45,outline,False)
        H.ink.taper(aa,bb,*widths,fill,False)
    obj = H.cel('Exterior.'+name,(a['depth']+b['depth'])/2,draw,
                marks=(a['world'],b['world']))
    records.append(dict(fragment=name,object_name=obj.name,vehicle=vehicle,
                        owner_local_endpoints=[list(start),list(end)],radii_metres=list(radii),
                        endpoint_status='Inferred visible band ends, not hidden elbow centers'))


def _rim_hand(H, records, name, vehicle, control_point, art_port, size, draw):
    """Project a true rim target once; wrist and target remain distinct."""
    from math import cos, sin
    grip = H.rim(vehicle,control_point)
    support, _, _ = _placement(H,vehicle,grip['owner_local'],size)
    if support is None:
        return None
    c, s = cos(support['roll']), sin(support['roll'])
    offset = ((c*art_port[0]-s*art_port[1])*support['scale'],
              (s*art_port[0]+c*art_port[1])*support['scale'])
    xy = tuple(grip['pixel'][i]-offset[i] for i in (0,1))
    hand = H.source_placement(vehicle,H.frame,xy,support['scale'],
                              depth=grip['depth']-.002,roll=support['roll'])
    obj = H.cel('Exterior.'+name,hand['depth'],lambda:H.attach(draw,hand),
                marks=(grip['world'],hand['world']))
    records.append(dict(fragment=name,object_name=obj.name,vehicle=vehicle,
                        steering_control_local=list(control_point),rim_world=list(grip['world']),
                        rim_owner_local=list(grip['owner_local']),wrist_owner_local=list(hand['owner_local']),
                        target_status='Actual frozen rim; exterior contact placement is a continuity inference'))
    return hand['owner_local']


def author_exteriors(H):
    """Return evidence + mode flag; parent stores it with H.note.

    Only the listed fragments are authored. Native body/seat/glass occlusion is
    retained by the worker. A glass/volume flag never changes frozen materials.
    """
    frame = H.frame
    spans = ((73,83,'U05'),(84,99,'U06'),(124,143,'U08'),
             (194,213,'U11'),(232,245,'U13'),(266,287,'U15'),(380,418,'U21-U23'))
    selected = next((s for s in spans if s[0] <= frame <= s[1]), None)
    if selected is None:
        return {'active': False, 'frame': frame, 'requires_integrated': False}
    first, last, shot = selected
    driver = H.load('uphill-driver-identity/uphill_driver_candidate.py')
    passenger = H.load('uphill_passenger_candidate.py')
    identity = H.load('uphill_identity_drawings_candidate.py')
    quarter = H.load('body-cels/driver_head_views.py') if shot == 'U11' else None
    records = []

    # Fixed seat-to-neck offsets in metres. These are explicit staging
    # inferences, not source-measured skeletal proportions or new animations.
    profiles = {
        'driver': ('hero','driver',(0.,.02,.48),.245),
        'passenger': ('hero','passenger',(0.,.02,.49),.290),
        'pickup': ('pickup','driver',(.35,.16,.43),.265),
        'girl': ('skyline','driver',(0.,.06,.43),.235),
    }

    def add(who, view, draw, *, flip_to_forward=False, clothing=True):
        vehicle, role, offset, size = profiles[who]
        local, seat = _neck(H, vehicle, role, offset)
        # Actual M01 F194: shift the two visible heads inside their frozen
        # windshields. Deltas are the F194 camera-plane -30px/-65px moves
        # unprojected once into each real vehicle; the owner carries motion.
        u11_delta = {'driver': (-.10466046694,-.02175712613,-.00348125367),
                     'pickup': (-.39902412913,-.08295085158,-.01327210020)}
        delta = u11_delta.get(who, (0.,0.,0.)) if shot == 'U11' else (0.,0.,0.)
        local = tuple(local[i]+delta[i] for i in range(3))
        p, neck, up = _placement(H, vehicle, local, size)
        record = dict(actor=who, vehicle=vehicle, view=view, neck_owner_local=list(local),
                      seat_offset_metres=list(offset), metres_per_normalized_unit=size,
                      source_hold_inference=[first,last], seat=seat['anchor'],
                      m01_u11_owner_local_delta=list(delta))
        if p is None:
            records.append(dict(record, authored=False, reason='Behind/at evaluated camera plane'))
            return
        forward = H.world_point(vehicle, (local[0],local[1]-.2,local[2]))
        flipped = flip_to_forward and forward['pixel'][0] < neck['pixel'][0]

        def draw_at_origin(k):
            k.push(s=-1 if flipped else 1, t=1)
            try:
                draw(k)
                if clothing:
                    _chest(k, who)
            finally:
                k.pop()
        # U11 finite support must not be pulled back to the old seat by the
        # native Cel's inverse-Z mark fit. The seat remains evidence only.
        marks = (neck['world'],) if shot == 'U11' else (seat['world'],neck['world'],up['world'])
        obj = H.cel('Exterior.'+who+'.'+view, p['depth'],
                    lambda: H.attach(draw_at_origin,p), marks=marks)
        records.append(dict(record, authored=True, object_name=obj.name,
                            neck_world=list(neck['world']), origin_px1080=list(p['origin']),
                            scale_px_per_unit=p['scale'], roll=p['roll'], depth_m=p['depth'],
                            mirrored_view=bool(flipped)))

    if shot in ('U05','U21-U23'):
        add('driver','rear_fragment',lambda k: _tiny_back(k,'driver'),
            clothing=shot == 'U05')
        add('passenger','rear_fragment',lambda k: _tiny_back(k,'passenger'), clothing=False)
    elif shot == 'U06':
        add('driver','small_side_quarter',lambda k: driver.driver_head(k,'smile_001'),
            flip_to_forward=True)
    elif shot == 'U08':
        add('driver','front_held',lambda k: driver.driver_head(k,'uneasy_066'))
        add('passenger','front_held',lambda k: passenger.passenger_head(k,'stern_100'))
    elif shot == 'U11':
        add('driver','quarter_x_open_194',lambda k:_driver_queue_x_head(k,quarter))
        def pickup_front(k):
            identity.pickup_head(k,'window_214')
            identity.pickup_glasses(k,view='worn')
        add('pickup','front_cap_glasses',pickup_front)
    elif shot == 'U13':
        add('driver','front_x_held',lambda k: driver.driver_head(k,'xeyes_288'))
        add('passenger','front_held',lambda k: passenger.passenger_head(k,'stern_100'))
        def pickup_front(k):
            identity.pickup_head(k,'window_214')
            identity.pickup_glasses(k,view='worn')
        add('pickup','overhead_window',pickup_front)
        add('girl','overhead_windshield',lambda k: identity.girl_head(k,'speaking_246'))
    else:
        add('pickup','rear_cap_shoulder',_pickup_back_fragment, clothing=False)

    # Visible U11 steering skin/cuff edge; retain it in the smaller U13 view.
    # This measured F1 surface is reused as a real wheel attachment, not forced
    # to the approximate F194 source pixel. No new grip or steering movement.
    if shot in ('U11','U13'):
        wrist = _rim_hand(H,records,'driver.steering_hand','hero',
                          (-.1858971715,-.0713285208,.0144270733),(-.005,-.13),.24,
                          lambda k:_tinted_hand(k,'driver','grip'))
        if wrist is not None:
            start = (wrist[0]-.02,wrist[1]+.16,wrist[2]-.05)
            _strip(H,records,'driver.red_forearm','hero',start,wrist,(.035,.027),
                   'd10000','080505')
    if shot == 'U13':
        # One visible inner passenger forearm patch. Its low end continues
        # under the actual dashboard: no guessed finger/console-contact shape.
        _strip(H,records,'passenger.inner_forearm','hero',(-.29,.08,.95),
               (-.22,-.09,.81),(.031,.024),'c78f82','0d0908')
        # Pickup's observed raised free forearm/hand at the open window.
        _strip(H,records,'pickup.yellow_upper_patch','pickup',(.70,-.15,1.03),
               (.87,-.20,.96),(.047,.039),'f1f900','100c0b')
        _strip(H,records,'pickup.free_forearm','pickup',(.87,-.20,.96),
               (.94,-.30,1.17),(.034,.023),'c68b54','100c0b')
        p, wrist_point, _ = _placement(H,'pickup',(.94,-.30,1.17),.265)
        if p is not None:
            obj = H.cel('Exterior.pickup.free_hand',p['depth'],
                        lambda:H.attach(lambda k:_tinted_hand(k,'pickup','cup_upright',.8),p),
                        marks=(wrist_point['world'],))
            records.append(dict(fragment='pickup.free_hand',object_name=obj.name,
                                owner_local=[.94,-.30,1.17],contact='FREE_NO_PROP_OR_WHEEL_LOCK'))
        # Girl-specific fingers, not scaled male hands. Actual rim targets are
        # the frozen measured U14 surfaces; no inferred far elbow is constructed.
        hands = H.load('girl-wheel-hands/candidate.py')
        for side, point, draw, dx in (
            ('near',(.1245065331,-.1539830863,.0117174089),hands.near_wrap_246_265,-.04),
            ('far',(.0717224777,-.1837854534,-.0134472251),hands.far_wrap_246_265,.04)):
            port = hands.LANDMARKS[side+'_wrap_246_265']['rim_region']
            wrist = _rim_hand(H,records,'girl.'+side+'_wrap','skyline',point,port,.245,draw)
            if wrist is not None:
                start = (wrist[0]+dx,wrist[1]+.19,wrist[2]-.05)
                _strip(H,records,'girl.'+side+'_forearm_fragment','skyline',start,wrist,
                       (.025,.018),'f2c9ba','634035')

    # Hero side panes are closed in actual vehicles.py too. U15 alone contains
    # only the +X out-of-window pickup fragment, beyond the rear pane's x extent.
    integrated = shot != 'U15'
    return {
        'active': True, 'frame': frame, 'shot': shot, 'range': [first,last],
        'requires_integrated': integrated, 'occupants': records,
        'mode_reason': ('Closed hero/queue glazing; include frozen smoke after394'
                        if integrated else 'Only pickup cap/shoulder through the open +X window'),
        'reference_frames': {'U05':[73], 'U06':[84], 'U08':[124], 'U11':[194],
                             'U13':[232], 'U15':[280], 'U21-U23':[380]}[shot],
        'inferences': [
            'Metre offsets and uniform size are provisional, fixed per identity across exterior shots.',
            'Vehicle roots and camera alone carry motion; no separate launch recoil or gesture loop.',
            'These are camera-facing native cels with owner-local origins, not volumetric heads.',
            'Native seats, roof, dashboard, body and panes must determine visible fragments.',
            'No cropped U03 rear art is loaded or exposed as a complete exterior head.',
        ],
        'known_limits': [
            'F194 source driver is readable, not merely a tiny speck; first actor review must include it.',
            'U11 uses one source-observed open/wavy mouth variant; no mouth cycle is inferred.',
            'U11/U13 hand/arm fragments are finite and vehicle-bound; their exact exterior placements are inferences, not a contact/occlusion PASS.',
            'U15 open-window choice is based on local placement and pane extents, not an actual optical canary PASS.',
            'Source73/84/124/194/232/280/380 are sparse visibility samples, not every-frame exposure proof.',
        ],
        'visual_status': 'NOT_RENDERED',
    }
