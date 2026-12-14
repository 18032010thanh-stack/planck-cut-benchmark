"""Editable 190-series cabin, authored from observed structure and function.

No original-video texture/actor is used. Every control belongs to the car root;
interaction anchors are children of the evaluated moving control.
"""
import math
import bpy
from mathutils import Vector
from uphill.native import cube, mesh, line, rod, text, material, noisy_material, empty


def cloth():
    m = material('Cabin.Houndstooth', (.17,.16,.145), 1.)
    nt = m.node_tree
    bs = nt.nodes.get('Principled BSDF')
    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeVectorMath')
    mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = (80,20,80)
    nt.links.new(coord.outputs['Object'], mapping.inputs[0])
    ck = nt.nodes.new('ShaderNodeTexChecker')
    ck.inputs['Scale'].default_value = 1.
    ck.inputs['Color1'].default_value = (.075,.068,.061,1)
    ck.inputs['Color2'].default_value = (.25,.24,.21,1)
    nt.links.new(mapping.outputs['Vector'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], bs.inputs['Base Color'])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 900
    nt.links.new(coord.outputs['Object'], noise.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .45
    bump.inputs['Distance'].default_value = .001
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return m


def wood():
    m = material('Cabin.Burl walnut',(.22,.11,.045),.28)
    nt=m.node_tree; bs=nt.nodes.get('Principled BSDF')
    tc=nt.nodes.new('ShaderNodeTexCoord')
    mp=nt.nodes.new('ShaderNodeVectorMath');mp.operation='MULTIPLY'
    mp.inputs[1].default_value=(5,1,6)
    nt.links.new(tc.outputs['Object'],mp.inputs[0])
    ns=nt.nodes.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=18
    ns.inputs['Detail'].default_value=4;ns.inputs['Roughness'].default_value=.8
    nt.links.new(mp.outputs['Vector'],ns.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.07,.025,.008,1)
    ramp.color_ramp.elements[1].color=(.45,.25,.085,1)
    nt.links.new(ns.outputs['Fac'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    return m


def seat(name,x,y,root,leather,plaid):
    parts=[]
    parts.append(cube(name+'.Cushion',(x,y,.455),(.47,.53,.16),leather,.055,root))
    parts.append(cube(name+'.Cushion cloth',(x,y-.035,.543),(.29,.43,.024),plaid,.015,root))
    for side in [-1,1]:
        o=cube(name+'.Base bolster',(x+side*.185,y,.53),(.10,.50,.10),leather,.045,root)
        parts.append(o)
    back=cube(name+'.Back',(x,y+.32,.855),(.47,.17,.63),leather,.065,root)
    back.rotation_euler.x=math.radians(10.)
    face=cube(name+'.Back cloth',(x,y+.22,.86),(.295,.018,.52),plaid,.012,root)
    face.rotation_euler.x=math.radians(10.)
    for side in [-1,1]:
        o=cube(name+'.Side bolster',(x+side*.195,y+.205,.85),(.085,.12,.57),leather,.038,root)
        o.rotation_euler.x=math.radians(10.)
        rod(name+'.Headrest post',(x+side*.105,y+.355,1.10),(x+side*.105,y+.355,1.19),.009,leather,12,root)
    head=cube(name+'.Headrest',(x,y+.36,1.225),(.335,.16,.205),leather,.045,root)
    cube(name+'.Headrest cloth',(x,y+.275,1.225),(.285,.016,.15),plaid,.025,root)
    for off in [-.115,0,.115]:
        line(name+'.Piping',[(x+off,y+.19,.65),(x+off,y+.275,1.08)],.0017,leather,root)
    anchor=empty(name+'.SeatAnchor',root);anchor.location=(x,y,.56)
    back_anchor=empty(name+'.BackAnchor',root);back_anchor.location=(x,y+.19,.83)
    return {'seat':anchor,'back':back_anchor}


def dial(name,center,radius,parent,black,cream,red,top=160):
    # Instrument face normal points toward +Y, toward the seated occupants.
    cx,cy,cz=center
    rod(name+'.Bezel',(cx,cy-.012,cz),(cx,cy+.004,cz),radius*1.09,black,48,parent)
    rod(name+'.Face',(cx,cy+.004,cz),(cx,cy+.007,cz),radius,black,48,parent)
    for j in range(41):
        a=math.radians(220-j*6.5)
        r1=radius*(.78 if j%5==0 else .88)
        pts=[(cx+math.cos(a)*r,cy+.010,cz+math.sin(a)*r) for r in [r1,radius*.96]]
        line(name+'.Tick',pts,.0007 if j%5 else .0011,cream,parent)
        if j%5==0:
            text(name+'.Number',str(round(j/40*top)),
                 (cx+math.cos(a)*radius*.59,cy+.012,cz+math.sin(a)*radius*.59),
                 radius*.20,cream,(math.pi/2,0,math.pi),parent=parent)
    a=math.radians(204)
    line(name+'.Needle',[(cx,cy+.015,cz),(cx+math.cos(a)*radius*.76,cy+.015,cz+math.sin(a)*radius*.76)],.0014,red,parent)
    return name


def build_cabin(root):
    leather=noisy_material('Cabin.Charcoal leather',[(.021,.019,.017),(.055,.049,.043)],150,.69,.0018)
    black=material('Cabin.Black plastic',(.009,.010,.011),.42)
    dark=material('Cabin.Dashboard',(.018,.017,.016),.63)
    chrome=material('Cabin.Brushed chrome',(.32,.34,.35),.24,.8)
    cream=material('Cabin.Markings',(.62,.59,.50),.52)
    red=material('Cabin.Instrument red',(.35,.025,.012),.5)
    w=wood(); plaid=cloth()
    driver=seat('Driver',.40,.11,root,leather,plaid)
    passenger=seat('Passenger',-.40,.11,root,leather,plaid)
    # Rear bench is visible in driver-facing shots and through exterior glazing.
    cube('Rear bench',(0,1.02,.46),(1.28,.47,.15),leather,.06,root)
    cube('Rear back',(0,1.28,.77),(1.28,.14,.54),leather,.05,root)
    for x in [-.4,0,.4]:
        cube('Rear seat cloth',(x,1.195,.76),(.25,.018,.44),plaid,.01,root)
        cube('Rear headrest',(x,1.24,1.09),(.29,.14,.18),plaid,.045,root)
    cube('Cabin floor',(0,.05,.28),(1.43,2.1,.09),black,.02,root)
    cube('Transmission tunnel',(0,-.07,.39),(.285,1.18,.25),dark,.04,root)
    cube('Center armrest',(0,.59,.61),(.23,.38,.13),leather,.045,root)
    # Dashboard shell and stepped center stack.
    cube('Dashboard upper',(0,-.64,.90),(1.28,.18,.11),dark,.045,root)
    cube('Dashboard fascia',(0,-.60,.82),(1.32,.09,.18),black,.022,root)
    cube('Dashboard walnut strip',(0,-.546,.835),(1.34,.012,.065),w,.004,root)
    cube('Glovebox',(-.43,-.541,.715),(.53,.025,.13),dark,.006,root)
    cube('Glovebox release',(-.38,-.521,.77),(.06,.013,.012),chrome,.003,root)
    for x,width in [(-.59,.14),(-.14,.14),(.045,.14),(.61,.12)]:
        cube('Vent housing',(x,-.526,.872),(width,.018,.061),black,.004,root)
        for h in range(6):
            cube('Vent horizontal slat',(x,-.51,.849+h*.008),(width-.012,.01,.0025),chrome,0,root)
        for p in [-1,1]:
            cube('Vent divider',(x+p*width*.22,-.503,.871),(.003,.012,.052),black,0,root)
    # Three circular climate controls, original layout visible in close-ups.
    cube('Climate console',(0,-.55,.725),(.33,.07,.17),w,.008,root)
    for x in [-.105,0,.105]:
        rod('Climate chrome ring',(x,-.50,.73),(x,-.482,.73),.041,chrome,48,root)
        rod('Climate dial',(x,-.480,.73),(x,-.464,.73),.033,black,48,root)
        cube('Climate grip',(x,-.45,.73),(.009,.008,.05),dark,.004,root)
        for j in range(12):
            a=j*math.tau/12
            line('Climate marks',[(x+math.sin(a)*r,-.461,.73+math.cos(a)*r) for r in [.035,.039]],.0007,red if j>6 else cream,root)
    cube('Cassette stereo',(0,-.493,.625),(.303,.037,.072),black,.004,root)
    cube('Stereo display',(-.045,-.469,.639),(.138,.006,.022),material('Cabin.LCD',(.105,.125,.095),.3),.001,root)
    cube('Cassette slot',(0,-.469,.612),(.16,.004,.009),dark,0,root)
    for j in range(8):
        cube('Stereo button',(-.11+j*.03,-.465,.592),(.018,.009,.008),dark,.002,root)
    for x in [-.13,.128]:
        rod('Stereo knob',(x,-.471,.636),(x,-.453,.636),.009,black,20,root)
    # Supplementary gauges below the radio: essential to the gear close-up.
    for x,kind in [(-.104,'Volts'),(0,'Digital'),(.104,'Pressure')]:
        rod('Aux gauge rim',(x,-.47,.538),(x,-.455,.538),.044,chrome,40,root)
        if kind=='Digital':
            cube('Trip LCD',(x,-.444,.538),(.055,.01,.028),cream,.002,root)
            text('Trip digits','2743',(x,-.437,.538),.019,black,(math.pi/2,0,math.pi),parent=root)
        else:
            dial('Aux '+kind,(x,-.449,.538),.036,root,black,cream,red,top=18 if kind=='Volts' else 10)
    # Main cluster hood shields three dial faces from the windshield.
    cube('Instrument cowl',(.39,-.58,.934),(.47,.14,.145),dark,.05,root)
    for x,r,n,top in [(.25,.062,'Fuel',120),(.4,.075,'Speed',240),(.555,.061,'RPM',80)]:
        dial('Cluster '+n,(x,-.513,.927),r,root,black,cream,red,top)
    # Walnut center tunnel, window switches and gear gaiter.
    cube('Walnut gear surround',(0,-.035,.503),(.34,.56,.03),w,.014,root)
    for x in [-.127,.127]:
        for y in [-.185,-.077,.033,.14]:
            cube('Window switch',(x,y,.53),(.055,.070,.025),black,.006,root)
            line('Window glyph',[(x-.012,y-.013,.544),(x+.012,y-.013,.544),(x+.012,y+.009,.544),(x-.012,y+.009,.544),(x-.012,y-.013,.544)],.0012,cream,root)
    # A continuous rounded-square base and restrained interior folds. The
    # earlier per-vertex ripple made the close-up perimeter visibly serrated.
    verts=[];faces=[];N=64
    for lev,(a,b,z,dy) in enumerate([(.101,.135,.525,0),(.080,.104,.554,-.008),(.051,.063,.603,-.018),(.021,.022,.660,-.024)]):
        for j in range(N):
            t=j*math.tau/N
            ripple=1+(0,.055,.07,.025)[lev]*math.sin(8*t+.8*lev)
            exponent=.5+.5*lev/3
            verts.append((a*math.copysign(abs(math.cos(t))**exponent,math.cos(t))*ripple,
                          -.02+dy+b*math.copysign(abs(math.sin(t))**exponent,math.sin(t))*ripple,z))
        if lev:
            for j in range(N): faces.append(((lev-1)*N+j,(lev-1)*N+(j+1)%N,lev*N+(j+1)%N,lev*N+j))
    gaiter=mesh('Gear leather gaiter',verts,faces,leather,root)
    for p in gaiter.data.polygons:p.use_smooth=True
    smooth=gaiter.modifiers.new('Soft leather folds','SUBSURF');smooth.levels=1;smooth.render_levels=2
    line('Gear gaiter base seam',verts[:N],.0045,black,root,True)
    gear=empty('Gear.control',root);gear.location=(0,-.044,.59)
    rod('Gear shaft',(0,0,0),(0,0,.135),.009,chrome,24,gear)
    knob=cube('Gear knob',(0,0,.155),(.055,.07,.052),black,.021,gear)
    text('Gear markings','1 3 5\n2 4 R',(0,0,.183),.011,cream,(0,0,math.pi),font=None,parent=gear)
    grip=empty('Gear.GripAnchor',gear);grip.location=(0,0,.15)
    gear['coordinate_owner']='uphill.scene.evaluate'
    # Wheel's local Z is the steering axis, following the car when pitched.
    steering=empty('Steering.control',root)
    # Clear the windshield: the old upper rim crossed its plane by3.75 mm.
    steering.location=(.40,-.285,.91)
    steering.rotation_euler.x=math.radians(-66)
    rod('Steering column',(0,0,-.335),(0,0,-.025),.028,black,20,steering)
    ring=[(.193*math.cos(i*math.tau/96),.193*math.sin(i*math.tau/96),0) for i in range(96)]
    line('Steering leather rim',ring,.017,leather,steering,True)
    cube('Steering center pad',(0,-.016,.006),(.23,.115,.054),black,.028,steering)
    for angle in [math.radians(200),math.radians(-20),math.radians(-90)]:
        a=(math.cos(angle)*.045,math.sin(angle)*.035,-.008)
        b=(math.cos(angle)*.174,math.sin(angle)*.174,-.004)
        rod('Steering spoke',a,b,.018,black,12,steering)
    ring2=[(.023*math.cos(i*math.tau/48),-.006+.023*math.sin(i*math.tau/48),.036) for i in range(48)]
    line('Three point badge ring',ring2,.0016,chrome,steering,True)
    for a in [math.pi/2,math.pi*7/6,math.pi*11/6]:
        line('Three point badge spoke',[(0,-.006,.037),(.021*math.cos(a),-.006+.021*math.sin(a),.037)],.0017,chrome,steering)
    wheel_anchors={}
    for key,a in [('left',math.pi*.85),('right',math.pi*.15)]:
        o=empty('Steering.'+key+'.GripAnchor',steering)
        o.location=(.193*math.cos(a),.193*math.sin(a),0)
        wheel_anchors[key]=o
    steering['coordinate_owner']='uphill.scene.evaluate'
    rod('Steering stalk',(.38,-.43,.89),(.22,-.35,.88),.007,black,12,root)
    # Foot controls remain independently animatable even without an actor pass.
    pedals={}
    for x,key,width in [(.55,'clutch',.072),(.43,'brake',.072),(.31,'accelerator',.04)]:
        p=empty('Pedal.'+key,root);p.location=(x,-.75,.31)
        rod('Pedal arm',(0,0,0),(0,.07,.06),.009,black,12,p)
        cube('Pedal pad',(0,.075,.07),(width,.015,.08),black,.007,p)
        for j in range(5):
            cube('Pedal rib',(0,.085,.045+j*.012),(width*.8,.003,.002),chrome,0,p)
        anchor=empty('Pedal.'+key+'.FootAnchor',p);anchor.location=(0,.085,.07)
        pedals[key]=p
    rod('Handbrake shaft',(-.12,.23,.46),(-.12,.45,.55),.013,black,16,root)
    cube('Handbrake grip',(-.12,.43,.55),(.036,.16,.032),leather,.014,root)
    # Door inner cards and handles, leaving all window openings physically open.
    for side in [-1,1]:
        x=side*.714
        cube('Door inner card',(x,.13,.67),(.035,1.10,.41),leather,.016,root)
        cube('Door walnut rail',(x-side*.022,-.02,.81),(.018,.78,.045),w,.004,root)
        cube('Door pull',(x-side*.058,.10,.70),(.06,.29,.032),black,.012,root)
        cube('Door latch',(x-side*.033,-.24,.79),(.025,.11,.025),chrome,.004,root)
        for j in range(4):
            line('Door trim groove',[(x-side*.024,-.33,.53+j*.043),(x-side*.024,.55,.53+j*.043)],.0015,black,root)
    # The licensed body already has the curved roof underside. A separate flat
    # sheet protruded above and beside it in the first GitHub exterior render.
    for x in [-.28,.28]:
        cube('Sun visor',(x,.035,1.280),(.37,.15,.018),black,.018,root)
    cube('Roof light housing',(0,.05,1.311),(.18,.16,.020),dark,.01,root)
    cube('Roof light lens',(0,.05,1.298),(.11,.095,.006),material('Cabin.Roof light',(.24,.18,.15),.24),.004,root)
    rod('Mirror stalk',(0,-.12,1.31),(0,-.21,1.21),.011,black,16,root)
    mirror=cube('Interior rear view mirror',(0,-.21,1.20),(.26,.035,.095),black,.016,root)
    cube('Mirror glass',(0,-.188,1.20),(.235,.007,.074),material('Cabin.Mirror silver',(.65,.67,.69),.06,1.),.01,root)
    return {'steering':steering,'steering_grips':wheel_anchors,'gear':gear,'gear_grip':grip,
            'driver':driver,'passenger':passenger,'pedals':pedals}
