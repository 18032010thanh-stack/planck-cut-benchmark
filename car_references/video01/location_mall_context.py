"""S10 native mall facade, camera fit and structural interaction locators.

S09 faces an open parking lot; S10 faces the shopping frontage. This helper
adds only the latter. All architecture remains in world space. No reference
image or AI image is used. The six-person photographic advertisement is a
known unresolved asset: native printed shapes retain its layout provisionally.
"""
from __future__ import annotations
import json
import math
from pathlib import Path

REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
ANCHOR_CAMERA={'frame':210,'location':(-2.2157961453,-3.0466938410,1.4226285939),
    'target':(.3256997074,-1.6340162777,.6842919951),'lens':40.4444809676,
    'sensor_height':36.,'roll':.0026837014,'shift_y':-.0113641350,
    'horizon_y_native':390.4600977}
FACADE_CENTER=(47.0701828744,24.3870584450,0.)
FACADE_DISTANCE=56.4067138418
_CAMERA_COEFFICIENTS=(
    (-.0084917787,-.0096670898,.0062390636,-.0159257196,-.0015652782,-.0037254909),
    (.0031911920,.0042032922,.0023878501,.0047727383,.0004293598,.0011015232),
    (.0241558676,.0339172032,-.0010795575,.0454704677,.0038996364,.0149394153),
    ANCHOR_CAMERA['location']+ANCHOR_CAMERA['target'])
OWNER_LOCATORS={
    'right_foot_bottom':(1.5357451682,-1.9342398889,0.),
    'right_ankle':(1.5088480027,-1.8858501951,.1636412828),
    'right_knee':(1.4848204101,-1.8426230438,.4136071625),
    'pelvis':(1.4072992416,-1.7031575824,.6502028257),
    'chest':(1.3757718236,-1.6464377730,.8980048047),
    'neck':(1.3259116000,-1.5567360925,1.0634272952),
    'head_top':(1.3146254863,-1.5364316635,1.4393787983),
    'head_center':(1.3105145679,-1.5290358625,1.2528226248),
    'left_temple':(1.2427339958,-1.4070943472,1.1961016786),
    'right_temple':(1.3459000532,-1.5926965778,1.2547153689),
    'left_elbow':(1.2172757240,-1.3612933138,.9768961043),
    'right_elbow':(1.4648877418,-1.8067629190,1.0711616507)}

def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1/math.sqrt(_dot(a,a)))

def camera_pose(frame):
    """Absolute-frame independent camera, fitted to adaptive native pixels."""
    t=(max(202,min(217,float(frame)))-210)/8
    a,b,c,d=_CAMERA_COEFFICIENTS
    values=tuple(((aa*t+bb)*t+cc)*t+dd for aa,bb,cc,dd in zip(a,b,c,d))
    return {'location':values[:3],'target':values[3:],'lens':ANCHOR_CAMERA['lens'],
        'roll':ANCHOR_CAMERA['roll'],'shift_y':ANCHOR_CAMERA['shift_y'],
        'status':'NUMERIC_CANDIDATE_PENDING_NATIVE_CAMERA_AND_MOTION_QA'}

def _basis():
    o=ANCHOR_CAMERA['location'];f=_unit(tuple(b-a for a,b in zip(o,ANCHOR_CAMERA['target'])))
    r=_unit(_cross(f,(0,0,1)));u=_cross(r,f);h=_unit((f[0],f[1],0.))
    return o,f,r,u,h

def world_from_pixel(x,y,depth_offset=0.):
    """Observed ray intersected with a fixed vertical facade plane."""
    o,f,r,u,h=_basis();roll=ANCHOR_CAMERA['roll']
    dx=x-540;dy=y-(960+1920*ANCHOR_CAMERA['shift_y'])
    px=math.cos(roll)*dx+math.sin(roll)*dy;py=-math.sin(roll)*dx+math.cos(roll)*dy
    focal=1920*ANCHOR_CAMERA['lens']/36
    ray=_add(f,_add(_mul(r,px/focal),_mul(u,-py/focal)))
    return _add(o,_mul(ray,(FACADE_DISTANCE+depth_offset)/_dot(ray,h)))

def _world(x,y,z):
    _,_,r,_,h=_basis()
    return _add(FACADE_CENTER,_add(_mul(r,x),_add(_mul(h,y),(0,0,z))))

def _surface(name,pixels,material,offset=-.06):
    import bpy
    mesh=bpy.data.meshes.new(name+' mesh')
    mesh.from_pydata([world_from_pixel(x,y,offset)for x,y in pixels],[],[tuple(reversed(range(len(pixels))))])
    mesh.update();ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(material);ob['environment_role']='S10 fixed-world printed facade surface'
    return ob

def _rect(name,rect,material,offset=-.06):
    a,b,c,d=rect;return _surface(name,[(a,b),(c,b),(c,d),(a,d)],material,offset)

def _slab(common,name,rect,material,thickness=.18):
    _,_,r,_,h=_basis();p=[world_from_pixel(*q)for q in [(rect[0],rect[1]),(rect[2],rect[3])]]
    coords=[(_dot(tuple(a-b for a,b in zip(q,FACADE_CENTER)),r),q[2])for q in p]
    left,right=sorted([c[0]for c in coords]);lo,hi=sorted([c[1]for c in coords])
    return common.box(name,_world((left+right)/2,thickness/2,(lo+hi)/2),
        (right-left,thickness,hi-lo),material,rotation=math.atan2(r[1],r[0]))

def _text(common,name,value,rect,material,offset=-.12):
    import bpy
    from mathutils import Matrix
    _,_,r,_,h=_basis();p0=world_from_pixel(rect[0],rect[1],offset);p1=world_from_pixel(rect[2],rect[3],offset)
    font=Path(__file__).resolve().parents[2]/'shared'/'fonts'/'Montserrat_700Bold.ttf'
    ob=common.text3d(name,value,_mul(_add(p0,p1),.5),1.,material,rotation=(0,0,0),font=font)
    ob.rotation_mode='QUATERNION';ob.rotation_quaternion=Matrix((r,(0,0,1),_mul(h,-1))).transposed().to_quaternion()
    bpy.context.view_layer.update();corners=list(ob.bound_box)
    w=max(p[0]for p in corners)-min(p[0]for p in corners);height=max(p[1]for p in corners)-min(p[1]for p in corners)
    dw=abs(_dot(tuple(b-a for a,b in zip(p0,p1)),r));dh=abs(p1[2]-p0[2])
    if w>0 and height>0:ob.scale=(dw/w,dh/height,1.)
    ob['source_readability']='Observed lettering; native curves, not extracted image'
    return ob

def _provisional_print_layout(common):
    """Fixed-world ad ink: two portraits, then parents behind two children.

    These source-positioned printed shapes only repair the group composition.
    They are not a substitute for the still-unresolved photographic asset,
    and they are not final video actors. Lower anatomy hidden by the source
    title is deliberately left as broad clothing masses rather than invented.
    """
    palette={
        'portrait_green':(.29,.30,.25),'portrait_red':(.28,.115,.082),
        'father_blue':(.073,.132,.153),'child_blue':(.12,.18,.18),
        'child_cream':(.42,.39,.31),'mother_pale':(.47,.44,.35),
        'skin':(.43,.395,.315),'skin_shadow':(.36,.335,.266),
        'portrait_skin':(.36,.38,.31),'portrait_shadow':(.30,.33,.27),
        'dark_hair':(.075,.084,.073),'brown_hair':(.25,.235,.18),
        'light_hair':(.36,.32,.235),'pale_shirt':(.42,.45,.395),
        'blue_shadow':(.060,.105,.12),'soft_detail':(.285,.28,.225)}
    ink={key:common.mat('S10 provisional printed ink '+key,color,.97)
         for key,color in palette.items()}
    records=[]

    def print_shape(role,part,points,material,offset):
        ob=_surface('S10 provisional printed '+role+' '+part,points,ink[material],offset)
        ob.visible_shadow=False
        ob['environment_role']='S10 billboard printed ink; not a scene actor'
        ob['quality_status']='PHOTOGRAPHIC_POSTER_ASSET_UNRESOLVED'
        ob['printed_group_role']=role
        return ob

    # The two left portraits have broad shoulders. The family adults form a
    # separate rear layer; the narrower children are visibly in front.
    people=[
        {'role':'portrait_male','group':'left_portraits','head':(382,244,28,39),
         'body':[(370,263),(356,270),(345,290),(343,330),(352,367),(353,439),
                 (407,439),(410,357),(419,321),(416,290),(403,270),(392,264)],
         'body_ink':'portrait_green','hair':'dark_hair','skin':'portrait_skin',
         'shoulder_y':270,'shoulder_width':61,'depth':-.094,'long_hair':False},
        {'role':'portrait_female','group':'left_portraits','head':(465,242,31,43),
         'body':[(452,264),(434,273),(423,297),(425,344),(438,368),(438,441),
                 (490,441),(499,383),(508,350),(510,300),(496,274),(478,263)],
         'body_ink':'portrait_red','hair':'dark_hair','skin':'portrait_skin',
         'shoulder_y':274,'shoulder_width':74,'depth':-.095,'long_hair':True},
        {'role':'family_father','group':'family_rear','head':(621,210,29,39),
         'body':[(608,230),(596,234),(585,248),(579,280),(585,311),(597,323),
                 (608,350),(649,350),(659,312),(670,287),(662,253),(647,237),(635,230)],
         'body_ink':'father_blue','hair':'dark_hair','skin':'skin',
         'shoulder_y':238,'shoulder_width':67,'depth':-.096,'long_hair':False},
        {'role':'family_mother','group':'family_rear','head':(820,186,28,39),
         'body':[(808,205),(796,216),(789,234),(791,259),(802,280),(803,316),
                 (799,351),(850,351),(859,313),(865,281),(855,250),(851,226),(835,211)],
         'body_ink':'mother_pale','hair':'light_hair','skin':'skin',
         'shoulder_y':220,'shoulder_width':56,'depth':-.097,'long_hair':True},
        {'role':'family_child_left','group':'family_front','head':(690,235,26,35),
         'body':[(681,250),(672,257),(667,274),(668,301),(676,321),(676,343),
                 (706,343),(711,317),(718,300),(717,274),(708,258),(698,251)],
         'body_ink':'child_cream','hair':'brown_hair','skin':'skin',
         'shoulder_y':260,'shoulder_width':42,'depth':-.116,'long_hair':False},
        {'role':'family_child_right','group':'family_front','head':(761,232,27,36),
         'body':[(751,249),(740,256),(733,271),(731,298),(739,321),(742,345),
                 (777,345),(782,320),(789,301),(789,274),(780,256),(770,249)],
         'body_ink':'child_blue','hair':'brown_hair','skin':'skin',
         'shoulder_y':258,'shoulder_width':45,'depth':-.117,'long_hair':False}]
    for spec in people:
        role=spec['role'];cx,cy,hw,hh=spec['head'];depth=spec['depth']
        body=print_shape(role,'clothing mass',spec['body'],spec['body_ink'],depth)
        # Small hair silhouette behind the face, without a cartoon outline.
        if spec['long_hair']:
            hair_points=[(cx-hw*.58,cy+hh*.60),(cx-hw*.66,cy+hh*.10),
                (cx-hw*.59,cy-hh*.36),(cx-hw*.24,cy-hh*.62),
                (cx+hw*.32,cy-hh*.59),(cx+hw*.59,cy-hh*.31),
                (cx+hw*.65,cy+hh*.13),(cx+hw*.57,cy+hh*.68),
                (cx+hw*.28,cy+hh*.62),(cx-hw*.28,cy+hh*.61)]
        else:
            hair_points=[(cx-hw*.53,cy+hh*.12),(cx-hw*.57,cy-hh*.20),
                (cx-hw*.37,cy-hh*.47),(cx-hw*.06,cy-hh*.58),
                (cx+hw*.32,cy-hh*.49),(cx+hw*.51,cy-hh*.29),
                (cx+hw*.53,cy+hh*.12)]
        print_shape(role,'hair silhouette',hair_points,spec['hair'],depth-.001)
        print_shape(role,'neck',[(cx-hw*.20,cy+hh*.32),(cx+hw*.21,cy+hh*.32),
            (cx+hw*.24,cy+hh*.72),(cx-hw*.23,cy+hh*.70)],spec['skin'],depth-.002)
        # A tapered oval keeps the source head proportions; low-contrast face
        # planes remain provisional printed tone, not invented expressions.
        face=[(cx+hw*.47*math.cos(a*math.tau/24)*(1-.10*max(0,math.sin(a*math.tau/24))),
               cy+hh*.48*math.sin(a*math.tau/24))for a in range(24)]
        print_shape(role,'face tone',face,spec['skin'],depth-.003)
        shadow='portrait_shadow'if spec['group']=='left_portraits'else'skin_shadow'
        print_shape(role,'face side tone',[(cx+hw*.27,cy-hh*.37),(cx+hw*.45,cy-hh*.16),
            (cx+hw*.41,cy+hh*.25),(cx+hw*.17,cy+hh*.45),(cx+hw*.07,cy+hh*.21),
            (cx+hw*.17,cy-hh*.12)],shadow,depth-.004)
        print_shape(role,'hairline',[(cx-hw*.47,cy-hh*.15),(cx-hw*.37,cy-hh*.43),
            (cx+hw*.20,cy-hh*.50),(cx+hw*.44,cy-hh*.30),(cx+hw*.39,cy-hh*.12),
            (cx+hw*.15,cy-hh*.27),(cx-hw*.21,cy-hh*.29)],spec['hair'],depth-.005)
        records.append({'role':role,'group':spec['group'],'name':body.name,
            'source_head_center_pixels':[cx,cy],'source_head_width_height_pixels':[hw,hh],
            'source_shoulder_y_candidate':spec['shoulder_y'],
            'shoulder_width_candidate_pixels':spec['shoulder_width'],
            'body_bbox_pixels':[min(p[0]for p in spec['body']),min(p[1]for p in spec['body']),
                                max(p[0]for p in spec['body']),max(p[1]for p in spec['body'])],
            'facade_depth_offset_m':depth,'geometry_status':'NATIVE_LAYOUT_CANDIDATE_PHOTOGRAPH_UNRESOLVED'})
    # Source clothing masses that distinguish the right group from four
    # equal-height cutouts: open blue shirt, pale undershirt, smaller collars,
    # and adults' arms behind the front children's shoulder silhouettes.
    details=[
        ('family_father','pale open shirt',[(613,232),(628,232),(640,285),(605,285)],'pale_shirt',-.102),
        ('family_father','left shirt fold',[(600,238),(609,236),(602,285),(591,284)],'blue_shadow',-.103),
        ('family_father','near forearm',[(648,271),(660,269),(670,281),(677,284),(674,294),(657,289)],'skin',-.104),
        ('family_mother','pale near sleeve',[(801,221),(811,220),(817,253),(805,271),(794,268),(797,244)],'child_cream',-.103),
        ('family_mother','near forearm',[(800,257),(807,264),(795,281),(779,285),(776,278),(789,268)],'skin',-.104),
        ('family_child_left','pale collar',[(679,255),(687,260),(696,253),(701,263),(689,270),(677,262)],'mother_pale',-.123),
        ('family_child_left','shirt print accent',[(681,271),(688,273),(687,282),(681,279)],'soft_detail',-.124),
        ('family_child_right','pale open collar',[(752,252),(761,257),(769,252),(774,263),(762,271),(750,262)],'pale_shirt',-.124),
        ('family_child_right','blue shirt fold',[(742,269),(748,270),(750,299),(741,298)],'blue_shadow',-.125)]
    for role,part,points,material,depth in details:print_shape(role,part,points,material,depth)
    return records

def build_mall_context(shot,camera,frame=None):
    """S10 only; call after the actual camera. S09 and common.py stay untouched."""
    import bpy
    from . import common
    if isinstance(shot,str):shot=int(shot.rsplit('S',1)[-1])
    if shot!=10:return {'applied':False,'shot':shot}
    before=set(bpy.context.scene.objects);_,_,r,_,h=_basis();yaw=math.atan2(r[1],r[0])
    cream=common.mat('S10 mall warm gray cladding',(.48,.47,.39),.91)
    brown=common.mat('S10 mall brown storefront',(.105,.079,.058),.88)
    dark=common.mat('S10 mall dark teal glazing',(.037,.070,.072),.35,.17)
    pale=common.mat('S10 mall pale advertising print',(.57,.57,.47),.93)
    blue=common.mat('S10 mall blue printed band',(.043,.116,.14),.91)
    white=common.mat('S10 mall offwhite lettering',(.76,.76,.65),.85)
    green=common.mat('S10 mall sign green',(.033,.19,.055),.74)
    red=common.mat('S10 mall faded red sign',(.26,.058,.036),.86)
    common.box('S10 mall full building shell',_world(0,5,6),(78,10,12),cream,rotation=yaw)
    common.box('S10 mall roof parapet',_world(0,.2,12),(78,.35,.36),cream,rotation=yaw)
    for name,rect,ma,depth in [
        ('brown storefront',(-480,122,302,448),brown,.30),
        ('central billboard substrate',(302,20,930,446),pale,.23),
        ('right glass bay',(932,-250,1270,442),dark,.26),
        ('lower facade plinth',(-500,435,1280,452),brown,.35),
        ('left beige lintel',(-500,121,301,148),cream,.42)]:_slab(common,'S10 '+name,rect,ma,depth)
    _rect('S10 central pale advertising panel',(301,71,937,445),pale,-.055)
    _rect('S10 lower blue poster stripe',(555,375,936,441),blue,-.075)
    for x in (948,1008,1074,1140,1206):_slab(common,'S10 glass mullion %d'%x,(x,-200,x+4,440),cream,.30)
    _slab(common,'S10 JYSK frame',(-55,211,122,337),white,.46)
    _rect('S10 JYSK blue inset',(-47,222,113,328),common.mat('S10 JYSK navy',(.017,.048,.100),.83),-.49)
    _text(common,'S10 JYSK','JYSK',(-37,247,108,296),white,-.52)
    _slab(common,'S10 Auchan board',(124,193,268,246),green,.48)
    _text(common,'S10 Auchan','АШАН',(166,205,253,228),white,-.52)
    _surface('S10 Auchan round mark',[(149+18*math.cos(a*math.tau/32),219+21*math.sin(a*math.tau/32))for a in range(32)],red,-.53)
    _text(common,'S10 Foxtrot','ФОКСТРОТ',(321,122,541,156),red,-.095)
    _slab(common,'S10 MOYO board',(631,37,820,100),dark,.30)
    _rect('S10 MOYO UA blue square',(746,39,816,94),blue,-.33)
    _text(common,'S10 MOYO','MOYO',(637,53,740,85),white,-.35)
    _text(common,'S10 UA','UA',(756,49,809,80),white,-.35)
    _slab(common,'S10 partial right store',(990,132,1330,318),cream,.34)
    _text(common,'S10 partial right store text','NEW',(1000,202,1150,244),red,-.37)
    roofsign=_text(common,'S10 cropped roof glyphs','МЕХ UA',(-110,16,242,99),green,-.28)
    roofsign['source_readability']='PARTIAL_AMBIGUOUS_GLYPHS_NOT_CONFIDENT_BRAND_TRANSCRIPTION'
    _surface('S10 rooftop red mark',[(142+16*math.cos(a*math.tau/24),47+22*math.sin(a*math.tau/24))for a in range(24)],red,-.30)
    for x in range(-24,31,4):common.rod('S10 roof sign support',_world(x,.2,11.6),_world(x,.2,13),.035,brown,vertices=8)
    for x in range(-37,38,2):common.rod('S10 frontage rail post',_world(x,-1,0),_world(x,-1,.8),.04,white,vertices=8)
    for z in (.25,.65):common.rod('S10 frontage rail',_world(-39,-1,z),_world(39,-1,z),.035,white,vertices=8)
    yellow=common.mat('S10 faded yellow road paint',(.52,.43,.13),.96)
    for x in range(-38,39,3):common.box('S10 curb dash',_world(x,-1.65,.012),(1.15,.20,.018),yellow,rotation=yaw)
    for x in range(-18,19,4):common.box('S10 parking bay',_world(x,-34,.014),(.065,20,.022),yellow,rotation=yaw)
    common.box('S10 parking cross line',_world(0,-25,.014),(45,.065,.022),yellow,rotation=yaw)
    point=world_from_pixel(48,451,-4);point=(point[0],point[1],0.)
    parked,objects=common.import_asset('road-bmw-m3-e46',point,height=1.30,yaw=yaw-math.pi/2,name='S10 distant charcoal sedan')
    paint=common.mat('S10 distant sedan charcoal',(.035,.034,.029),.42,.38)
    for ob in objects:
        if ob.type=='MESH':
            for slot in ob.material_slots:
                if slot.material and 'Car_Paint' in slot.material.name:slot.material=paint
    printed=_provisional_print_layout(common);locators=[]
    for name,world in OWNER_LOCATORS.items():
        ob=common.locator('S10 owner structure '+name,world);ob.hide_render=True
        ob['source_frame_zero_based']=210;ob['basis']='Observed pixel / inferred vertical pose plane; no final character'
        locators.append({'role':name,'object_id':ob.name,'world_xyz':world,'range':[206,217]})
    result={'applied':True,'shot':10,'reference_sha256':REFERENCE_SHA256,'anchor_camera':ANCHOR_CAMERA,
        'actual_frame':frame,'facade_center_world':FACADE_CENTER,'ground_world_z':0,
        'camera_motion_range':[202,217],'world_space_fixed':True,'camera_parented_objects':False,
        'poster_status':'NATIVE_PRINT_LAYOUT_PROXY_PHOTOGRAPHIC_ASSET_UNRESOLVED',
        'poster_gap':'No suitable photograph with verified public-asset redistribution was found. Native printed ink now separates two broad left portraits from a taller mother and blue-clothed father behind two shorter children. Photographic faces, fabric and tonal detail remain unresolved; this is not a visual pass.',
        'poster_layout':printed,'owner_bent_pose_height_m':1.4393788,
        'owner_pose_note':'Standing height1.65..1.85m inferred. Hidden left shoe/knee depth unknown. No hand/car contact.',
        'interaction_locators':locators,'created_object_ids':[ob.name for ob in bpy.context.scene.objects if ob not in before],
        'status':'CANDIDATE_PENDING_NATIVE_S10_CAMERA_CONTEXT_AND_MOTION_QA',
        'preserved_scope':'S09 and common.py unchanged; no reference texture'}
    bpy.context.scene['mall_context_diagnostics_json']=json.dumps(result,sort_keys=True)
    return result
