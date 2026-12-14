"""Original, editable uphill street assembled from native Blender geometry.

Coordinates: road centre x=0, uphill is -Y, driver lane x=-1.7.
The module has no vehicle, actor, camera, raster-reference or external asset
dependency. Material variation is procedural and deterministic.
"""
import math
import random
from collections import defaultdict

import bpy
from mathutils import Vector

from uphill.native import cube, empty, line, material, mesh, noisy_material, rod, text


ROAD_HALF_WIDTH = 3.6
SIDEWALK_WIDTH = 1.8
FACADE_X = 5.4
GRADE = .16


def road_z(y):
    """The drivable height, shared with vehicle/contact transforms."""
    if y >= -18.0:
        return -GRADE * y
    if y >= -35.0:
        return 2.88
    return 2.88 - .025 * (-35.0-y)


class _Boxes:
    """Keep repeated architectural detail in a small number of mesh batches."""
    _faces = ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))

    def __init__(self):
        self.items = defaultdict(lambda: [[], []])

    def add(self, loc, dims, mat):
        vs, fs = self.items[mat]
        x,y,z = loc
        a,b,c = [v*.5 for v in dims]
        base = len(vs)
        vs.extend([(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),
                   (x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)])
        fs.extend(tuple(base+i for i in f) for f in self._faces)

    def flush(self, parent):
        out=[]
        for mat,(vs,fs) in self.items.items():
            out.append(mesh('CITY | '+mat.name, vs, fs, mat, parent))
        return out


def _masonry(name, c1, c2, brick=True, facing_y=False, mortar_color=(.24,.24,.22)):
    old = bpy.data.materials.get(name)
    if old:
        return old
    mat = material(name,c1,.93)
    nt = mat.node_tree
    bs = nt.nodes.get('Principled BSDF')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    vec = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(geo.outputs['Position'],sep.inputs['Vector'])
    nt.links.new(sep.outputs['X' if facing_y else 'Y'],vec.inputs['X'])
    nt.links.new(sep.outputs['Z'],vec.inputs['Y'])
    nt.links.new(sep.outputs['Y' if facing_y else 'X'],vec.inputs['Z'])
    weather = nt.nodes.new('ShaderNodeTexNoise')
    weather.inputs['Scale'].default_value = 1.35
    weather.inputs['Detail'].default_value = 5.
    weather.inputs['Roughness'].default_value = .78
    nt.links.new(geo.outputs['Position'],weather.inputs['Vector'])
    stains = nt.nodes.new('ShaderNodeValToRGB')
    stains.color_ramp.elements[0].position = .22
    stains.color_ramp.elements[0].color = (*[v*.80 for v in c1],1.)
    stains.color_ramp.elements[1].position = .77
    stains.color_ramp.elements[1].color = (*c2,1.)
    nt.links.new(weather.outputs['Fac'],stains.inputs['Fac'])
    relief = weather.outputs['Fac']
    if brick:
        mortar = nt.nodes.new('ShaderNodeTexBrick')
        mortar.inputs['Scale'].default_value = 1.0
        mortar.inputs['Color1'].default_value = (*c1,1.)
        mortar.inputs['Color2'].default_value = (*c2,1.)
        mortar.inputs['Mortar'].default_value = (*mortar_color,1.)
        mortar.inputs['Mortar Size'].default_value = .008
        mortar.inputs['Mortar Smooth'].default_value = .009
        mortar.inputs['Brick Width'].default_value = .46
        mortar.inputs['Row Height'].default_value = .19
        nt.links.new(vec.outputs['Vector'],mortar.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MIX'
        mix.inputs[0].default_value = .30
        nt.links.new(mortar.outputs['Color'],mix.inputs[1])
        nt.links.new(stains.outputs['Color'],mix.inputs[2])
        nt.links.new(mix.outputs['Color'],bs.inputs['Base Color'])
        relief = mortar.outputs['Fac']
    else:
        nt.links.new(stains.outputs['Color'],bs.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .26
    bump.inputs['Distance'].default_value = .012
    nt.links.new(relief,bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return mat


def _strip(name, x0, x1, y0, y1, offset, mat, parent):
    # Piecewise slope matches the contact surface at the crest.
    breaks = [y0]+[y for y in (-35.,-18.) if y0<y<y1]+[y1]
    vs=[]
    for y in breaks:
        vs.extend([(x0,y,road_z(y)+offset),(x1,y,road_z(y)+offset)])
    fs=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(breaks)-1)]
    return mesh(name,vs,fs,mat,parent)


def _window(batch,side,y,z,w,h,mats,rng):
    x = side*FACADE_X
    front = x-side*.055
    # A deep dark recess, a framed pane and narrow horizontal sash.
    batch.add((front,y,z),(.075,w+.18,h+.16),mats['recess'])
    shade = rng.choice(mats['panes'])
    batch.add((x-side*.103,y,z),(.025,w,h),shade)
    frame = mats['frame']
    for yy in (y-w*.5,y+w*.5):
        batch.add((x-side*.135,yy,z),(.06,.055,h+.09),frame)
    for zz in (z-h*.5,z+h*.5,z-.04):
        batch.add((x-side*.139,y,zz),(.065,w+.07,.05),frame)
    batch.add((x-side*.12,y,z-h*.5-.055),(.17,w+.20,.085),mats['stone_trim'])
    if rng.random()<.5:
        for k in range(5):
            batch.add((x-side*.118,y,z+h*.34-k*.14),(.018,w-.04,.025),mats['blind'])


def _building(batch,side,y0,y1,height,style,mats,rng):
    yc = (y0+y1)*.5
    low = min(road_z(y0),road_z(y1))-.45
    top = max(road_z(y0),road_z(y1))+height
    depth = 7.2+rng.random()*4.
    old_residential = side < 0 and y0 >= -19. and y1 <= 40.
    # Source F214/F246: blue shutters and a green shop fascia below this canopy.
    # Keep the upstream residential wall seen in F280; only this one block has shops.
    canopy_shops = side < 0 and y0 == 5. and y1 == 22.
    residential = old_residential and not canopy_shops
    wallmat = mats['walls'][1 if residential else style%len(mats['walls'])]
    batch.add((side*(FACADE_X+depth*.5),yc,(low+top)*.5),
              (depth,y1-y0,top-low),wallmat)
    batch.add((side*(FACADE_X-.025),yc,top-.15),(.25,y1-y0+.08,.35),mats['roof_edge'])
    batch.add((side*(FACADE_X+depth*.5),yc,top+.025),(depth+.12,y1-y0+.1,.08),mats['roof'])
    ncols=max(2,int((y1-y0)/3.1))
    spacing=(y1-y0)/(ncols+1)
    nrows=max(2,int(height/3.15)-1)
    base=max(road_z(y0),road_z(y1))+3.9
    for col in range(ncols):
        y=y0+(col+1)*spacing
        for row in range(nrows):
            z=base+row*2.85
            if z<top-1.0:
                _window(batch,side,y,z,.88+(style%3)*.08,1.65,mats,rng)
        # Ground floor bays follow sidewalk elevations; their lintels stay local.
        z=road_z(y)+1.55
        if canopy_shops and col != ncols//2:
            # Preserve the old ground-window random draws for all later facades.
            rng.choice(mats['panes']);rng.random()
        if residential:
            # Source queue wall: masonry and small lower windows, with sparse doors.
            if col == ncols//2:
                batch.add((side*(FACADE_X-.07),y,road_z(y)+1.18),
                          (.045,.91,2.12),mats['shop_frame'])
            else:
                _window(batch,side,y,road_z(y)+1.35,.74,1.10,mats,rng)
        elif (col+style)%3:
            batch.add((side*(FACADE_X-.09),y,z),(.065,spacing*.76,2.62),mats['shutter'])
            for k in range(19):
                batch.add((side*(FACADE_X-.14),y,z-1.24+k*.136),(.018,spacing*.75,.014),mats['shutter_dark'])
        else:
            batch.add((side*(FACADE_X-.09),y,z),(.075,spacing*.73,2.55),mats['shop_glass'])
            for d in (-spacing*.35,0.,spacing*.35):
                batch.add((side*(FACADE_X-.15),y+d,z),(.09,.055,2.7),mats['shop_frame'])
            batch.add((side*(FACADE_X-.15),y,z+1.34),(.09,spacing*.75,.09),mats['shop_frame'])
    # Scuffed shop fascia and stone base register across shots.
    fascia_z=max(road_z(y0),road_z(y1))+3.0
    batch.add((side*(FACADE_X-.08),yc,fascia_z),
              (.12,y1-y0,.14 if residential else .72),
              mats['stone_trim'] if residential else mats['fascia_green'] if style%2 else mats['fascia_stone'])
    return {'side':side,'range':[y0,y1],'top':top}


def _marquee(name,side,yc,length,mats,parent,batch):
    z=road_z(yc)+5.5
    wall=side*(FACADE_X-.05)
    nose=side*(FACADE_X-2.5)
    # Six-sided corner shape preserves the rounded/bevelled street silhouette.
    outline=[(wall,yc-length*.5),(nose+side*.4,yc-length*.5),
             (nose,yc-length*.5+.45),(nose,yc+length*.5-.45),
             (nose+side*.4,yc+length*.5),(wall,yc+length*.5)]
    def prism(label,z0,z1,mat):
        vs=[(x,y,zz) for zz in (z0,z1) for x,y in outline]
        fs=[tuple(range(5,-1,-1)),tuple(range(6,12))]
        fs.extend((i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6))
        return mesh(name+' '+label,vs,fs,mat,parent)
    prism('black underside',z-.97,z-.84,mats['marquee_bottom'])
    prism('lower red frame',z-.84,z-.59,mats['marquee_red'])
    prism('weathered cream lightbox',z-.59,z+.62,mats['marquee_cream'])
    prism('upper red frame',z+.62,z+.87,mats['marquee_red'])
    for i in range(7):
        points=[(x-side*.012,y,z-.5+i*.16) for x,y in outline]
        line(name+' horizontal rib %02d'%i,points,.016,mats['marquee_rib'],parent,True)
    # The vertical three-X theater marker is geometry, not a borrowed texture.
    sy=yc+length*.34
    sx=nose+side*.25
    batch.add((sx,sy,z+3.2),(.32,1.05,5.1),mats['sign_border'])
    batch.add((sx-side*.19,sy,z+3.2),(.08,.88,4.85),mats['marquee_red'])
    for k in range(3):
        zz=z+1.65+k*1.52
        for direction in (-1,1):
            line(name+' X %d %d'%(k,direction),
                 [(sx-side*.25,sy-.32,zz-direction*.57),(sx-side*.25,sy+.32,zz+direction*.57)],
                 .075,mats['sign_neon'],parent)
    return (nose,yc,z)


def _stop_sign(x,y,mats,parent):
    z=road_z(y)
    rod('STOP sign post',(x,y,z+.12),(x,y,z+2.9),.037,mats['pole'],parent=parent)
    def face(label,r,yy,mat):
        vs=[(x+math.sin((k+.5)*math.pi/4)*r,yy,z+2.5+math.cos((k+.5)*math.pi/4)*r) for k in range(8)]
        return mesh(label,vs,[tuple(range(8))],mat,parent)
    face('STOP sign reflective border',.42,y+.02,mats['sign_white'])
    face('STOP sign red octagon',.378,y+.025,mats['stop_red'])
    text('STOP letters','STOP',(x,y+.035,z+2.5),.235,mats['sign_white'],
         rotation=(math.pi/2,0,math.pi),parent=parent)


def _signal(x,y,mats,parent,batch,full_arm=True):
    z=road_z(y)
    # Concrete pedestal and galvanized mast survive low-angle closeups.
    batch.add((x,y,z+.25),(.42,.42,.5),mats['concrete'])
    rod('Traffic pole',(x,y,z+.42),(x,y,z+5.8),.058,mats['pole'],parent=parent)
    tx=1.6 if x<0 else -1.7
    if full_arm:
        line('Traffic cantilever',[(x,y,z+5.55),(x*.5,y,z+5.95),(tx,y,z+5.95)],
             .045,mats['pole'],parent)
        line('Traffic mast brace',[(x,y,z+5.65),(tx,y,z+6.04)],.018,mats['pole'],parent)
    else:
        tx=x
    batch.add((tx,y,z+5.38),(.32,.29,1.03),mats['signal_yellow'])
    for k in range(3):
        zz=z+5.7-k*.32
        rod('Traffic lens hood',(tx,y+.135,zz),(tx,y+.245,zz),.115,mats['signal_black'],parent=parent)
        rod('Traffic lens',(tx,y+.244,zz),(tx,y+.252,zz),.083,mats['signal_lenses'][k],parent=parent)
    # Opposing signal on the far side of the mast.
    batch.add((tx,y-.17,z+5.38),(.31,.11,1.02),mats['signal_yellow'])


def _fire_escape(batch,side,y,mats,parent):
    x=side*(FACADE_X-.65)
    base=road_z(y)
    for level in range(1,5):
        z=base+level*2.9+.8
        batch.add((x,y,z),(1.25,2.8,.075),mats['iron'])
        for yy in (y-1.36,y+1.36):
            line('Fire escape side rail',[(side*(FACADE_X-.1),yy,z+1.),
                                         (side*(FACADE_X-1.25),yy,z+1.)],.024,mats['iron'],parent)
        for yy in [y-1.3+k*.26 for k in range(11)]:
            batch.add((side*(FACADE_X-1.25),yy,z+.5),(.035,.035,1.),mats['iron'])
        batch.add((side*(FACADE_X-1.25),y,z+1.),(.035,2.8,.035),mats['iron'])
        if level<4:
            a=Vector((x,y-1.1,z))
            b=Vector((x,y+1.1,z+2.9))
            for xx in (x-.33,x+.33):
                line('Fire escape stair stringer',[(xx,a.y,a.z),(xx,b.y,b.z)],.035,mats['iron'],parent)
            for j in range(12):
                p=a.lerp(b,j/11.)
                batch.add((x,p.y,p.z),(.68,.15,.045),mats['iron'])


def _junction_frontages(batch,mats):
    """Bounded junction massing observed in F80/F280; depths are inferred.

    Both near corners leave the hero lane open. The central return is low
    enough for the existing airborne launch to clear it by over two metres.
    Existing side blocks, cinema marquees and the cross street are retained.
    """
    blocks=[('left commercial corner',.6,17.,-28.85,6.0,10.0,1),
            ('right cinema corner',-17.,-4.1,-28.85,6.5,14.5,2),
            ('low central return',-4.1,.6,-46.,5.0,5.3,0)]
    front_walls=[_masonry('Junction brown brick',(.32,.30,.27),(.43,.41,.36),True,True),
                 mats['walls'][1],
                 _masonry('Junction gray brick',(.30,.30,.27),(.43,.42,.38),True,True)]
    for name,x0,x1,y,depth,height,style in blocks:
        ground=road_z(y)
        width=x1-x0
        xc=(x0+x1)*.5
        top=ground+height
        batch.add((xc,y-depth*.5,ground+height*.5-.15),
                  (width,depth,height+.30),front_walls[style])
        batch.add((xc,y+.06,top-.12),(width+.10,.22,.24),mats['roof_edge'])
        batch.add((xc,y-depth*.5,top+.025),(width+.1,depth+.1,.05),mats['roof'])
        cols=max(2,int(width/2.65))
        spacing=width/(cols+1)
        for col in range(cols):
            x=x0+(col+1)*spacing
            # Front-facing shop bays, unlike the street's longitudinal walls.
            w=min(1.72,spacing*.78)
            batch.add((x,y+.035,ground+1.43),(w,.065,2.55),mats['shop_glass'])
            for xx in (x-w*.5,x+w*.5):
                batch.add((xx,y+.08,ground+1.43),(.065,.08,2.62),mats['shop_frame'])
            for level in range(max(1,int((height-3.4)/2.8))):
                z=ground+4.25+level*2.8
                if z+.78>top-.35:
                    continue
                batch.add((x,y+.035,z),(.99,.055,1.56),mats['recess'])
                batch.add((x,y+.07,z),(.82,.025,1.40),mats['panes'][(col+level)%len(mats['panes'])])
                for xx in (x-.44,x+.44):
                    batch.add((xx,y+.09,z),(.045,.065,1.48),mats['frame'])
                for zz in (z-.73,z+.73,z-.06):
                    batch.add((x,y+.09,zz),(.92,.065,.05),mats['frame'])
                batch.add((x,y+.12,z-.81),(1.13,.20,.12),mats['stone_trim'])
        batch.add((xc,y+.08,ground+3.02),(width,.16,.48),mats['fascia_stone'])
        # A narrow opposite sidewalk locates the facing frontage at the junction.
        batch.add((xc,y+.45,ground+.085),(width,.9,.17),mats['concrete'])


def _garage_block(batch,mats,rng):
    """F129: low repair frontage, then a warmer brick apartment set behind it."""
    # F129 projection: garage cornice ends at x606/y632, clear of the apartment.
    x0,x1,y0,y1=FACADE_X,11.8,-4.,8.3
    low,top=road_z(y1)-.35,6.35
    garage=_masonry('Garage aged warm gray masonry',(.28,.275,.23),(.43,.415,.35),False)
    batch.add(((x0+x1)*.5,(y0+y1)*.5,(low+top)*.5),
              (x1-x0,y1-y0,top-low),garage)
    batch.add(((x0+x1)*.5,(y0+y1)*.5,top+.035),
              (x1-x0+.12,y1-y0+.12,.07),mats['roof'])
    for z in (top-.27,top-.12,top+.02):
        batch.add((x0-.06,(y0+y1)*.5,z),(.18,y1-y0+.08,.075),mats['roof_edge'])
    # Existing sign at y=5.7 stays on this frontage, above one wide repair bay.
    by=5.7
    bz=road_z(by)+1.45
    batch.add((x0-.045,by,bz),(.055,5.0,2.70),mats['shop_glass'])
    for y in (by-2.56,by+2.56):
        batch.add((x0-.09,y,bz),(.13,.14,2.88),mats['stone_trim'])
    batch.add((x0-.09,by,bz+1.42),(.13,5.26,.15),mats['stone_trim'])
    # Fit to the fixed F129 camera: brown facade roof corner and level window row.
    # Its front runs from (14.223,18.835) to (5.4,34.972), entirely on the +X side.
    # Rotating the local mass removes the previous steep street-parallel facade.
    angle=math.radians(28.669318)
    ca,sa=math.cos(angle),math.sin(angle)
    class ApartmentPlacement:
        def add(self,loc,dims,mat):
            batch.add(loc,dims,mat)
            vertices=batch.items[mat][0]
            for i in range(len(vertices)-8,len(vertices)):
                x,y,z=vertices[i]
                x-=FACADE_X
                vertices[i]=(14.223212+ca*x-sa*y,18.835496+sa*x+ca*y,
                             z+road_z(18.835496))
    rear_mats=dict(mats)
    rear_mats['walls']=[_masonry('Garage rear apartment warm brown brick',
                              (.070,.055,.045),(.160,.120,.095),True,
                              mortar_color=(.085,.080,.070))]+mats['walls'][1:]
    rear_mats['frame']=material('Garage apartment dark window frames',(.065,.060,.052),.88)
    rear_mats['stone_trim']=noisy_material('Garage apartment weathered lintels',
                                          [(.11,.10,.085),(.24,.22,.19)],10.,.92,.006)
    apartment=_building(ApartmentPlacement(),1,0.,18.391127,30.481011,0,rear_mats,rng)
    apartment.update(range=[18.835496,34.971929],top=27.467332,
                     role='angled rear apartment',rotation_degrees=28.669318)
    return [{'side':1,'range':[y0,y1],'top':top,'role':'low repair frontage'},apartment]


def build_city():
    root=empty('UPHILL_CITY_ENVIRONMENT')
    root['authorship']='Original native geometry and procedural materials; no source video pixels or game rips.'
    root['forward']='-Y'
    root['road_grade']=GRADE
    root['road_center_x']=0.0
    before=set(bpy.data.objects)
    rng=random.Random(414)
    batch=_Boxes()
    mats={
        'asphalt':noisy_material('Street asphalt worn gray',[(.182,.185,.182),(.260,.257,.244)],38.,.97,.009),
        'concrete':noisy_material('Sidewalk old concrete',[(.48,.48,.46),(.82,.80,.75)],8.,.94,.012),
        'seam':material('Sidewalk joints',(.19,.19,.175),.95),
        'yellow':noisy_material('Faded double yellow paint',[(.52,.45,.17),(.68,.60,.29)],40.,.92,.002),
        'frame':material('Window painted gray frame',(.32,.33,.31),.82),
        'recess':material('Window deep recess',(.022,.026,.025),.9),
        'stone_trim':noisy_material('Stone lintels and sills',[(.32,.32,.29),(.49,.47,.43)],10.,.9,.006),
        'blind':material('Old pale window blinds',(.17,.18,.17),.85),
        'roof_edge':material('Blackened cornice',(.095,.105,.102),.91),
        'roof':noisy_material('Tar rooftop',[(.10,.10,.095),(.18,.18,.165)],20.,.95,.01),
        'shop_glass':material('Vacant shop dark glass',(.027,.041,.045),.36,.05),
        'shop_frame':material('Old storefront frame',(.10,.105,.095),.8),
        'shutter':noisy_material('Blue gray steel shutter',[(.045,.105,.11),(.12,.19,.19)],4.,.77,.004),
        'shutter_dark':material('Steel shutter ribs',(.055,.075,.072),.8),
        'fascia_green':noisy_material('Faded green shop fascia',[(.035,.07,.065),(.10,.15,.13)],9.,.92,.006),
        'fascia_stone':noisy_material('Stone shop fascia',[(.19,.20,.17),(.34,.34,.28)],6.,.9,.01),
        'marquee_red':noisy_material('Weathered theater red enamel',[(.34,.05,.04),(.54,.10,.08)],7.,.72,.006),
        'marquee_cream':noisy_material('Old cream marquee lightbox',[(.43,.45,.36),(.66,.65,.51)],12.,.86,.006),
        'marquee_rib':material('Marquee dark horizontal strips',(.16,.20,.15),.78),
        'marquee_bottom':material('Marquee underside',(.064,.062,.05),.95),
        'sign_border':material('Theater sign dull brass border',(.35,.28,.065),.64,.12),
        'sign_neon':material('Red theater tubes',(.58,.095,.065),.48,emission=.06),
        'sign_white':material('Aged sign white',(.77,.76,.68),.68),
        'stop_red':material('Stop sign red',(.47,.035,.026),.6),
        'pole':noisy_material('Galvanized traffic steel',[(.16,.18,.18),(.31,.32,.31)],12.,.65,.004),
        'signal_yellow':material('Traffic signal ochre yellow',(.62,.43,.055),.73),
        'signal_black':material('Traffic lens dark hood',(.025,.03,.024),.82),
        'iron':material('Fire escape iron',(.052,.057,.052),.83,.18),
    }
    mats['signal_lenses']=[material('Traffic red lens',(.16,.012,.008),.35),
                           material('Traffic amber lens',(.17,.11,.015),.35),
                           material('Traffic green lens',(.015,.085,.055),.35)]
    mats['panes']=[material('Window pane %d'%i,c,.42,.1) for i,c in enumerate(
        ((.035,.043,.042),(.07,.085,.085),(.115,.135,.135),(.045,.049,.044),(.155,.17,.16)))]
    mats['walls']=[_masonry('Weathered brown brick',(.32,.30,.27),(.43,.41,.36),True),
                   _masonry('Weathered gray stone',(.32,.33,.30),(.50,.50,.46),False),
                   _masonry('Dark city brick',(.30,.30,.27),(.43,.42,.38),True),
                   _masonry('Old beige plaster',(.34,.33,.29),(.49,.47,.42),False)]

    road=_strip('Sloped street contact surface',-3.6,3.6,-100.,145.,0.,mats['asphalt'],root)
    road['contact_surface']=True
    road['profile']='z=-.16*y to y=-18; crest plateau to -35; gentle far descent'
    # Cross street on the crest. Main corridor remains open in both directions.
    mesh('Crest cross street',[(-40,-29,2.88),(40,-29,2.88),(40,-19,2.88),(-40,-19,2.88)],
         [(0,1,2,3)],mats['asphalt'],root)
    for side in (-1,1):
        x0,x1=sorted((side*3.6,side*5.4))
        for lo,hi in [(-100.,-29.),(-19.,145.)]:
            _strip('Sidewalk',x0,x1,lo,hi,.17,mats['concrete'],root)
            # Exposed vertical kerb follows the same exact grade.
            ys=[lo]+[v for v in (-35.,-18.) if lo<v<hi]+[hi]
            for a,b in zip(ys,ys[1:]):
                mesh('Kerb face',[(side*3.6,a,road_z(a)),(side*3.6,b,road_z(b)),
                                  (side*3.6,b,road_z(b)+.17),(side*3.6,a,road_z(a)+.17)],
                     [(0,1,2,3)],mats['concrete'],root)
            for y in range(math.ceil(lo),math.floor(hi),2):
                _strip('Sidewalk transverse expansion seam',x0+.04,x1-.04,y-.012,y+.012,.173,mats['seam'],root)
            _strip('Sidewalk lengthwise seam',(x0+x1)*.5-.011,(x0+x1)*.5+.011,lo,hi,.173,mats['seam'],root)
    for x in (-.13,.13):
        for lo,hi in [(-100.,-29.),(-19.,145.)]:
            _strip('Double yellow centre line',x-.042,x+.042,lo,hi,.005,mats['yellow'],root)

    spans=[(-99.,-81.),(-81.,-63.),(-63.,-46.),(-46.,-29.),(-19.,5.),
           (5.,22.),(22.,40.),(40.,56.),(56.,75.),(75.,93.),(93.,113.),(113.,139.)]
    buildings=[]
    for side in (-1,1):
        for i,(a,b) in enumerate(spans):
            height=15.+(i%4)*2.5+(1.0 if side>0 else 0.)
            if side==1 and i in (4,5,6):
                # The angled apartment replaces the old +X y22..40 block as well.
                # Preserve the random stream for all untouched blocks and trees.
                class OmittedBlock:
                    def add(self,*args):
                        pass
                local_rng=random.Random()
                local_rng.setstate(rng.getstate())
                _building(OmittedBlock(),side,a,b,height,(i+1)%4,mats,rng)
                if i==4:
                    buildings.append(_building(batch,side,a,-4.,height,1,mats,local_rng))
                    buildings.extend(_garage_block(batch,mats,local_rng))
                continue
            buildings.append(_building(batch,side,a,b,height,(i+(side>0))%4,mats,rng))
    _junction_frontages(batch,mats)
    near_marquee=_marquee('Near right theater',-1,-12.1,10.4,mats,root,batch)
    far_marquee=_marquee('Far left theater',1,-34.8,10.8,mats,root,batch)
    # Additional canopy visible in the reverse, downhill queue view.
    queue_marquee=_marquee('Downhill theater',-1,13.3,9.4,mats,root,batch)
    for args in [(-3.75,-17.4), (3.8,-31.), (-3.8,31.), (3.8,60.),(-3.8,96.)]:
        _signal(*args,mats,root,batch)
    _stop_sign(-3.87,-17.0,mats,root)
    _stop_sign(3.87,-30.4,mats,root)
    _fire_escape(batch,1,-39.,mats,root)
    # The removed +X y22..40 block no longer carries its old fire escape.
    _fire_escape(batch,-1,49.,mats,root)

    # Observed sign reconstructed from plain geometry and editable text.
    sy=5.7
    sz=road_z(sy)+3.5
    batch.add((FACADE_X-.17,sy,sz),(.16,4.6,1.15),mats['sign_white'])
    signmat=material('Repair shop dark red lettering',(.16,.055,.035),.8)
    text('Service shop sign',"PAY 'N' SPRAY",(FACADE_X-.265,sy,sz+.2),.43,signmat,
         rotation=(math.pi/2,0,-math.pi/2),parent=root)
    text('Service shop subheading','THE ONE STOP AUTOSHOP',(FACADE_X-.27,sy,sz-.29),.17,signmat,
         rotation=(math.pi/2,0,-math.pi/2),parent=root)
    # Utility wiring and occasional pavement furniture; no unseen interiors.
    for y in (-18.,32.,82.):
        z=road_z(y)+8.1
        line('Overhead utility cable',[(-7.,y,z),(0.,y,z-.38),(7.,y,z)],.014,mats['iron'],root)
    for side,y in [(-1,4.),(1,-12.),(1,41.),(-1,64.)]:
        x=side*4.7
        z=road_z(y)+.17
        batch.add((x,y,z+.36),(.44,.44,.72),mats['pole'])
        batch.add((x,y,z+.75),(.48,.48,.06),mats['iron'])
    # The low curb shot includes a small stone lamp foot at its right edge.
    # Keep the whole foot on the sidewalk rather than across the driving lane.
    lx,ly=-3.86,-4.05
    lz=road_z(ly)+.17
    granite=noisy_material('Lamp foot speckled granite',[(.09,.10,.105),(.60,.61,.61)],210.,.91,.0009)
    grain=granite.node_tree.nodes.get('Color Ramp').color_ramp
    grain.elements[0].position=.30;grain.elements[1].position=.70
    batch.add((lx,ly,lz+.016),(.150,.150,.032),granite)
    batch.add((lx,ly,lz+.108),(.125,.125,.152),granite)
    batch.add((lx,ly,lz+.196),(.140,.140,.024),granite)
    for side in (-1,1):
        batch.add((lx+side*.063,ly,lz+.108),(.003,.080,.096),granite)
        batch.add((lx,ly+side*.063,lz+.108),(.080,.003,.096),granite)
    rod('Curb foreground lamp post',(lx,ly,lz+.208),(lx,ly,lz+5.3),.012,mats['pole'],parent=root)
    line('Curb foreground lamp arm',[(lx,ly,lz+5.3),(lx+.28,ly,lz+5.58),(lx+1.25,ly,lz+5.63)],.012,mats['pole'],root)
    objs=batch.flush(root)
    # Sparse treetops at the long approach, needed behind cabin side glass.
    leaves=noisy_material('Street tree leaves',[(.032,.061,.017),(.105,.17,.048)],5.,.95,.03)
    bark=noisy_material('Street tree bark',[(.08,.055,.027),(.18,.13,.065)],7.,1.,.02)
    for side,y in [(-1,101.),(1,113.),(-1,125.),(1,137.)]:
        x=side*4.45
        z=road_z(y)+.17
        rod('Street tree trunk',(x,y,z),(x,y,z+4.2),.17,bark,parent=root)
        for j in range(5):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.,
                location=(x+rng.uniform(-1.25,1.25),y+rng.uniform(-1.1,1.1),z+4.+rng.uniform(-.2,1.2)))
            o=bpy.context.object
            o.name='Street tree crown'
            o.scale=(1.6,1.4,1.45)
            o.data.materials.append(leaves)
            o.parent=root
    objects=list(set(bpy.data.objects)-before)
    for o in objects:
        o['environment_only']=True
    root['mesh_batches']=len(objs)
    return {'root':root,'road':road,'objects':objects,'buildings':buildings,
            'anchors':{'near_marquee':near_marquee,'far_marquee':far_marquee,
                       'queue_marquee':queue_marquee,'crest':(0.,-18.,2.88),
                       'hero_lane':(-1.7,0.,0.),'stop_sign':(-3.87,-17.,road_z(-17.)+2.5)}}
