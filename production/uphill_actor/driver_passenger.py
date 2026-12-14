"""Finite native seated views. Draft: no scene calls occur at module import.

These authored view registrations are not a 3D human rig or a claim about
hidden anatomy. The real frozen camera, controls and rigid vehicle own motion.
Only native canaries can approve their silhouette and depth relationships.
"""
import math
from contextlib import contextmanager


@contextmanager
def _palette(ink, identity):
    colors = {'driver': ('dca286','c78e77','080505'),
              'passenger': ('c78f82','ae766d','0d0908')}[identity]
    old = {key:getattr(ink,key) for key in ('SK','SH','K')}
    original = ink.p
    mapping = dict(zip((old['SK'],old['SH'],old['K']),colors))
    def draw(path,c=None,w=0,k=old['K']):
        return original(path,mapping.get(c,c),w,mapping.get(k,k))
    ink.SK,ink.SH,ink.K = colors
    ink.p = draw
    try:
        yield
    finally:
        ink.p = original
        for key,value in old.items():
            setattr(ink,key,value)


def _local(p,xy):
    x=(xy[0]-p['origin'][0])/p['scale']
    y=(xy[1]-p['origin'][1])/p['scale']
    c,s=math.cos(p.get('roll',0)),math.sin(p.get('roll',0))
    return (c*x+s*y,-s*x+c*y)


def _place(H,base,origin,scale,role='driver',roll=0.,offset=.065,support_depth=None):
    depth=(float(support_depth) if support_depth is not None else
           H.timeline['frames'][base-1]['anchors']['hero.'+role+'.back']['camera_depth_m']-offset)
    return H.source_placement('hero',base,origin,scale,depth=depth,roll=roll)


def _pixel_layer(H,name,base,depth,draw):
    """Finite visible garment contour in full source-view coordinates.

    The explicit support depth resolves an observed native occluder. It is
    not an anatomical joint or a change to the frozen cabin geometry.
    """
    p=H.source_placement('hero',base,(0,0),1,depth=depth)
    return H.cel(name,p['depth'],lambda:H.attach(draw,p))


def _point(H,base,pixel,depth):
    return H.source_point('hero',base,pixel,max(.04,depth))


def _normal_hand(H,name,point,p,identity,kind='grip',angle=0.,scale=1.):
    # Existing frozen native hand construction; the new identity color mapping
    # is scoped to this one call and never edits the Master source/materials.
    hp=dict(p,origin=point['pixel'],depth=point['depth'])
    def draw(k):
        with _palette(k,identity):
            k.hand(0,0,angle,kind,1,False,scale/200)
    return H.cel(name,point['depth'],lambda:H.attach(draw,hp),[point])


def _long_arm(H,name,p,shoulder,elbow,wrist,radii=(.18,.165,.145)):
    limbs=H.load('native_limb_parts.py')
    def draw(k):
        limbs.long_sleeve(k,*[_local(p,q['pixel']) for q in (shoulder,elbow,wrist)],
                          fill='d10000',outline='080505',fold='dd2b12',radii=radii)
    return H.cel(name,sum(q['depth'] for q in (shoulder,elbow,wrist))/3,
                 lambda:H.attach(draw,p),[shoulder,elbow,wrist])


def _bare_arm(H,name,p,start,elbow,wrist):
    limbs=H.load('native_limb_parts.py')
    return H.cel(name,sum(q['depth'] for q in (start,elbow,wrist))/3,
                 lambda:H.attach(lambda k:limbs.bare_arm(k,*[_local(p,q['pixel']) for q in (start,elbow,wrist)],
                     skin='c78f82',outline='0d0908',radii=(.13,.115,.075)),p),[start,elbow,wrist])


def _head_body(H,p,state,view='front',name='Driver'):
    art=H.load('uphill-driver-identity/uphill_driver_candidate.py')
    def draw(k):
        art.driver_head(k,state)
        art.driver_outfit(k,part='torso',view=view)
    obj=H.cel(name,p['depth'],lambda:H.attach(draw,p),[p['world']])
    obj['drawing_function']='driver_head'
    return obj


def opening(H):
    # Actual M01 hair was behind the roof/visor and the foreground mirror.
    # A finite 2D support in front of those measured surfaces preserves the
    # observed complete head silhouette without moving the frozen camera.
    p=_place(H,1,(535,975),245,support_depth=.34)
    _head_body(H,p,'smile_001','threequarter','Driver.Opening')
    depth0=.34
    shoulder=_point(H,1,(445,1030),depth0)
    elbow=_point(H,1,(505,1215),.43)
    knob=H.anchor('hero','gear.grip')
    # The source sleeve cuff is registered beside the actual native knob.
    # This is a finite authored overlap candidate, not a certified finger wrap.
    wrist=H.project(H.m.cast((knob['pixel'][0]-42)/2,(knob['pixel'][1]-40)/2,
                            knob['depth']-.012),contact_candidate='native knob')
    _long_arm(H,'Driver.ConsoleSleeve',p,shoulder,elbow,wrist)
    _normal_hand(H,'Driver.ConsoleHand',wrist,p,'driver','grip',2.30,1.3)
    rim=H.rim('hero',(-.185897,-.071329,.014427))
    wrist2=H.project(H.m.cast((rim['pixel'][0]-38)/2,(rim['pixel'][1]+5)/2,
                            rim['depth']-.008),contact_candidate='actual frozen rim')
    shoulder2=_point(H,1,(620,975),depth0)
    elbow2=_point(H,1,(730,985),(depth0+rim['depth'])/2)
    _long_arm(H,'Driver.WheelSleeve',p,shoulder2,elbow2,wrist2)
    _normal_hand(H,'Driver.WheelHand',wrist2,p,'driver','grip',math.pi/2,.85)
    passenger=H.load('passenger-profile-001/uphill_passenger_profile_001_candidate.py')
    pas=H.load('uphill_passenger_candidate.py')
    pp=_place(H,1,(94,1152),400,'passenger',support_depth=.255)
    def draw_pass(k):
        passenger.passenger_profile_001(k)
        pas.passenger_outfit(k,part='torso')
    H.cel('Passenger.Opening',pp['depth'],lambda:H.attach(draw_pass,pp),[pp['world']])
    sd=.245
    a=_point(H,1,(270,1195),sd)
    e=_point(H,1,(390,1385),.235)
    w=_point(H,1,(470,1410),.22)
    _bare_arm(H,'Passenger.RestingArm',pp,a,e,w)
    _normal_hand(H,'Passenger.RestingHand',w,pp,'passenger','flat',math.pi/2,.55)
    _pixel_layer(H,'Passenger.OpeningSleeve',1,.23,lambda k:k.p(
        'M176 1144 Q230 1112 285 1178 L332 1260 Q284 1310 238 1284 L180 1234Z',
        '294b1e',9,'0d0908'))
    def driver_lap(k):
        k.p('M578 1215 Q674 1175 797 1164 Q838 1160 877 1190 '
            'L1095 1430 1135 1595 1025 1630 824 1370 Q748 1300 639 1320Z',
            '616063',12,'080505')
        k.p('M641 1290 Q746 1250 818 1280 L1057 1540',None,8,'080505')
    _pixel_layer(H,'Driver.OpeningVisibleLap',1,.79,driver_lap)
    def passenger_lap(k):
        k.p('M300 1548 Q476 1505 654 1544 Q825 1586 1110 1775 '
            'L1140 2010 238 2010Z','616063',14,'080505')
        k.p('M343 1580 Q490 1548 640 1586 L1040 1824 1100 1940 '
            'Q774 1740 467 1650Z','777579')
    _pixel_layer(H,'Passenger.OpeningVisibleLap',1,.25,passenger_lap)
    H.note(scope='U01 finite seated view',driver=p,passenger=pp,
           contacts=[rim,knob],hidden_joint_policy='Visible sleeve elbow guides only; hidden wheel elbow depth is an implementation inference',
           motion='Held drawings; actual frozen camera and vehicle motion applied once')


def rear_heads(H):
    art=H.load('uphill-rear-u03/uphill_rear_u03_candidate.py')
    pd=_place(H,57,(52,1122),400,'driver',support_depth=.27)
    pp=_place(H,57,(950,1038),400,'passenger',support_depth=.24)
    def driver(k):
        art.driver_rear_head_u03(k);art.driver_rear_hood_u03(k)
    def passenger(k):
        art.passenger_rear_head_u03(k);art.passenger_rear_polo_u03(k)
    H.cel('Driver.U03Rear',pd['depth'],lambda:H.attach(driver,pd),[pd['world']])
    H.cel('Passenger.U03Rear',pp['depth'],lambda:H.attach(passenger,pp),[pp['world']])
    _pixel_layer(H,'Passenger.U03VisibleShoulder',57,.255,lambda k:k.p(
        'M1040 1020 Q940 1060 845 1240 L790 1370 875 1430 '
        '985 1190 1090 1080Z','294b1e',9,'0d0908'))
    def driver_lap(k):
        k.p('M165 1280 Q236 1238 300 1265 L368 1342 426 1465 '
            'L404 1550 240 1500 140 1380Z','616063',12,'080505')
        k.p('M333 1270 Q361 1252 391 1280 L468 1385 463 1475 '
            'L429 1460 375 1378Z','777579',9,'080505')
    _pixel_layer(H,'Driver.U03VisibleLap',57,.66,driver_lap)
    if H.frame>=61:
        # Only the visible forward sleeve support at the observed skin/cloth
        # edge. Its far closure remains behind the native seat; no hidden
        # anatomical shoulder or full extra arm is manufactured.
        depth=H.timeline['frames'][62]['anchors']['hero.passenger.back']['camera_depth_m']+.015
        sleeve=H.source_placement('hero',63,(640,1530),400,depth=depth)
        def support(k):
            k.p('M.3375 -.3875 Q.15 -.3625 -.0375 -.15 L-.10 -.0375 '
                'Q-.04 .0375 .085 .07 L.285 -.095Z','294b1e',.025,'0d0908')
            k.p('M-.10 -.0375 Q-.04 .0375 .085 .07',None,.026,'0d0908')
        H.cel('Passenger.U03ForwardSleeve',sleeve['depth'],lambda:H.attach(support,sleeve))
    H.note(scope='U03 cropped rear identities only',driver=pd,passenger=pp,
           crop_seams='Remain beyond the authored left/right crop; no unseen face completion',
           forward_sleeve='F61-65 finite cloth support joins the observed forearm edge near640,1530; hidden closure remains seat-occluded')


def driver_front(H,base,state,neck,scale):
    support=.46 if base==288 else .55
    p=_place(H,base,neck,scale,support_depth=support)
    _head_body(H,p,state,'front','Driver.'+state)
    sd=support
    if base==288:
        # Only cropped sleeve bands are visible in this close-up. No hand or
        # hidden elbow cycle is introduced to imitate the optical blur.
        for side in (-1,1):
            a=_point(H,base,(neck[0]+side*.46*scale,neck[1]+.16*scale),sd)
            e=_point(H,base,(neck[0]+side*.68*scale,neck[1]+.70*scale),sd-.02)
            w=_point(H,base,(neck[0]+side*.85*scale,2050),sd-.03)
            _long_arm(H,'Driver.CloseSleeve.'+str(side),p,a,e,w)
    else:
        # F66/F144 are the opposite camera view from the opening. The old
        # opening rim sample projects off the left edge here. Use the actual
        # nearest leather surface to the observed right-hand guide instead.
        rim=H.rim('hero',(.046510458,-.174889445,-.012020826))
        wrist=H.project(H.m.cast((rim['pixel'][0]-28)/2,(rim['pixel'][1]+28)/2,
                                rim['depth']+.004),contact_candidate='rim far-side patch')
        shoulder=_point(H,base,(705,1145),sd)
        elbow=_point(H,base,(790,1460),(sd+rim['depth'])/2)
        _long_arm(H,'Driver.FrontSleeve',p,shoulder,elbow,wrist)
        _normal_hand(H,'Driver.FrontWheelHand',wrist,p,'driver','grip',.7,.85)
        # The other red sleeve is visibly cropped at the left/bottom edge in
        # both frontal source views. Add that finite cloth continuation only.
        a=_point(H,base,(neck[0]-.46*scale,neck[1]+.16*scale),sd-.01)
        e=_point(H,base,(210,1410),.38)
        w=_point(H,base,(-90,1760),.20)
        _long_arm(H,'Driver.FrontCroppedSleeve',p,a,e,w)
    H.note(scope='Observed driver face/body view',base_frame=base,placement=p,
           body_depth='Seat/back anchored view registration; hidden support is inferred',
           optical_motion='Frame finishing owns blur; no extra body shaking')


def passenger_close(H,base,state,neck,scale,roll):
    art=H.load('uphill_passenger_candidate.py')
    limbs=H.load('native_limb_parts.py')
    p=_place(H,base,neck,scale,'passenger',roll,support_depth=.55)
    def draw(k):
        art.passenger_head(k,state)
        art.passenger_outfit(k,part='torso')
        # Source close-up contains cropped bare forearm ends, no visible hand.
        for side in (-1,1):
            limbs.forearm(k,(side*.42,.32),(side*.53,2.8),
                          skin='c78f82',outline='0d0908',radii=(.115,.095))
            k.push(side*.42,.16,-.10*side,1)
            art.passenger_outfit(k,part='sleeve');k.pop()
    H.cel('Passenger.'+state,p['depth'],lambda:H.attach(draw,p),[p['world']])
    H.note(scope='Passenger close-up finite view',base_frame=base,placement=p,
           hidden_parts='No hands or full lower body; arm ends close below crop')


def effort(H):
    f=H.frame
    body=H.load('body-cels/driver_effort.py')
    heads=H.load('body-cels/driver_head_views.py')
    driver=H.load('uphill-driver-identity/uphill_driver_candidate.py')
    if f<=358:
        key='336';p=_place(H,336,(535,1080),250,offset=.10)
        head=heads.driver_quarter_x_336
    elif f<=360:
        key='359';p=_place(H,359,(500,1068),256,offset=.10)
        head=lambda k:driver.driver_head(k,'effort_closed_360')
    elif f<=362:
        key='361';p=_place(H,361,(480,1145),420,support_depth=.39)
        head=heads.driver_low_clench_361
    elif f<=368:
        key='363';p=_place(H,363,(480,1125),430,support_depth=.39)
        head=lambda k:driver.driver_head(k,'effort_open_370')
    else:
        key='369';p=_place(H,369,(480,1090),445,support_depth=.39)
        head=lambda k:driver.driver_head(k,'effort_open_370')
    for layer in body.LAYERS[key]:
        if layer=='collar':
            obj=H.cel('Driver.EffortHead',p['depth']-.002,
                      lambda:H.attach(head,p),[p['world']])
            obj['drawing_function']='driver_head'
        offset={'torso':0.,'near_sleeve':-.015,'collar':-.004,'foreground_leg':-.06}[layer]
        lp=dict(p,depth=p['depth']+offset)
        obj=H.cel('Driver.Effort.'+layer,lp['depth'],
                  lambda layer=layer:H.attach(lambda k:body.draw_layer(k,key,layer),lp))
        obj['drawing_function']='driver_outfit'
    if f>=361:
        # The lower hand is just a cropped skin continuation of the visible
        # cuff, not a newly inferred button/knob grasp or full palm.
        cuff=body.ports(key)['near_cuff']
        def fragment(k):
            x,y=cuff
            k.p('M%s %s Q%s %s %s %s L%s %s %s %sZ' %
                (x-.40,y,x,y-.12,x+.42,y+.04,x+.5,y+.6,x-.43,y+.6),
                'dca286',.025,'080505')
        H.cel('Driver.Effort.CroppedHand',p['depth']-.025,
              lambda:H.attach(fragment,p))
    else:
        # Actual source336 and360 show only this green shoulder fragment at
        # the extreme left. The passenger's unseen head is not reconstructed.
        pp=_place(H,336,(0,1150),200,'passenger',offset=.07)
        H.cel('Passenger.U18CroppedPolo',pp['depth'],lambda:H.attach(
            lambda k:k.p('M-.20 -.15 Q.10 -.10 .21 .02 Q.36 .10 .30 .34 '
                         'L-.20 .34Z','294b1e',.02,'0d0908'),pp))
    H.note(scope='U18/U19 exact finite body/face exposures',key=key,placement=p,
           hidden_parts='No invented full legs, shoes, wheel hand or unseen control contact',
           integrated_glass_required=f<=360)
    return f<=360


def author_seated(H):
    f=H.frame
    if 1<=f<=26:opening(H)
    elif 57<=f<=65:rear_heads(H)
    elif 66<=f<=72:driver_front(H,66,'uneasy_066',(540,1130),370)
    elif 100<=f<=123:passenger_close(H,100,'stern_100',(415,1120),470,.32)
    elif 144<=f<=166:driver_front(H,144,'worried_144',(540,1125),355)
    elif 167<=f<=193:
        def lap(k):
            k.p('M470 1670 Q522 1560 653 1520 Q704 1505 755 1565 '
                'L836 1728 800 1980 384 1990Z','616063',14,'080505')
            k.p('M903 1550 Q975 1560 1100 1700 L1130 1990 820 1980 '
                'Q818 1760 903 1550Z','616063',14,'080505')
        _pixel_layer(H,'Driver.U10VisibleLap',167,.49,lap)
        H.note(scope='U10 visible gray lap omitted in M01',
               support_depth=.49,hidden_parts='No feet, hips or pedal contact inferred')
    elif 288<=f<=319:driver_front(H,288,'xeyes_288',(540,1248),560)
    elif 320<=f<=335:passenger_close(H,320,'listen_320',(510,1135),550,.39)
    elif 336<=f<=370:return effort(H)
    return False
