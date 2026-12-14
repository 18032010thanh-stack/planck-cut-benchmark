"""Reference-led S12 held work views and physical action retargets.

Native two-dimensional paths only. Existing camera/environment, real apparatus
palms, fixed bone lengths and unrelated exposures remain independent. This is a
candidate: no geometry result declares rendered likeness or a Master release.
"""
from contextlib import contextmanager
import copy, math
import ink, warehouse, structure
import meshink as m
from mathutils import Vector as V
from motion_master.action_templates import solve_pose, projected_joint_pole
from motion_master.solve import add, sub, mul, unit, solve_joint
from motion_master.drawing_views import draw_work_head

VERSION = 's12-explicit-work-views-05-candidate'
SOURCE_SHA256 = 'edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4'
# These are exposure families. No frame-time sinusoid, interpolation or blink
# is permitted inside a source hold. All remaining S12 frames bypass this file.
VIEW_RULES = (
    ((284,285),'raised_calm','front, chin slightly raised; closed mouth; free arm down'),
    ((286,287),'overhead_away','upward/away left head; sleeve occludes mouth'),
    ((288,289),'overhead_away','same higher airborne held view, no readable front smile'),
    ((296,297),'wheel_high_rear','raised wheel-operating palm; source-hidden opposite hand relaxed'),
    ((298,299),'kneel_rear','broad rear folded kneel, short nape, both real engine palms'),
    ((303,305),'push_down','downward three-quarter closed face; real floor and car palms'),
    ((308,309),'stand_away','away-left low handwork at real stand; two observed small palm patches'),
    ((310,311),'low_down','front three-quarter down gaze, closed mouth, compact low elbows'),
    ((312,314),'crouch_rear','rear crouch; physical flywheel occlusion is an environment gate'),
    ((320,321),'kneel_rear_threequarter','rear/right small cheek; near free hand down, far cabinet palm'),
)
CHANGED_FRAMES = tuple(f for (lo,hi),_,_ in VIEW_RULES for f in range(lo,hi+1))
# Fixed metre-space, source-fitted anatomy relative to first real floor contact.
# Hidden depth is an explicit inference. It never changes the measured bone
# lengths, the real contact surfaces or the source exposure clock.
FAMILIES = {'push303': {'look': 'front',
             'direction': -1,
             'head_tilt': 0,
             'neck_axis': [0, 0, 1],
             'hand_modes': ['press', 'press'],
             'contact_hands': [0, 1],
             'foot_profile': 'standard',
             'knee_hints': [[-0.1629096387735466, 0.9556650568358438, 0.24528503569850355],
                            [-0.24217120062275208, 0.9630428775230293, 0.11790473120743786]],
             'elbow_hints': [[-0.3469303971488664, 0.8529722398239948, 0.3899713548759282],
                             [0.3690114785369374, 0.31067496446718135, -0.8759632384759641]],
             'shoulder_axis': [0.7316888688739044, 0.6816387600232445, 0],
             'template_id': 'push.down_closed_reference.v05',
             'template_version': '0.2.0-candidate',
             'support_points': ['sole0', 'sole1'],
             'hip_offset': [0.1464336985876098, -0.10144366204936883, 0.7712861670740682],
             'chest_offset': [0.139341809235475, -0.4194495579726851, 1.1584608735841633],
             'head_offset': [-0.09232532846932395, -0.4919991980887506, 1.3757068544401552],
             'floor_pixels': [[100, 699], [141, 694]],
             'reference_joint_fits': {'knee0': {'target': [108, 638],
                                                'pole': [-0.1629096387735466,
                                                         0.9556650568358438,
                                                         0.24528503569850355],
                                                'joint': [-1.201146470139597,
                                                          5.069500017177012,
                                                          0.48386343984812086],
                                                'residual_px': 15.886344590879531,
                                                'angle_rad': -0.19055065891152267,
                                                'status': 'FIXED_BONE_REFERENCE_FIT_NATIVE_ART_PENDING'},
                                      'knee1': {'target': [139, 635],
                                                'pole': [-0.24217120062275208,
                                                         0.9630428775230293,
                                                         0.11790473120743786],
                                                'joint': [-1.0204011642287532,
                                                          5.1739238181068306,
                                                          0.45092934532035156],
                                                'residual_px': 13.803636065339187,
                                                'angle_rad': -0.2341461466298067,
                                                'status': 'FIXED_BONE_REFERENCE_FIT_NATIVE_ART_PENDING'},
                                      'elbow0': {'target': [35, 565],
                                                 'pole': [-0.3469303971488664,
                                                          0.8529722398239948,
                                                          0.3899713548759282],
                                                 'joint': [-1.4138619227798297,
                                                           4.595398668885614,
                                                           1.122963517238343],
                                                 'residual_px': 20.980502668249045,
                                                 'angle_rad': -1.1944791045074008,
                                                 'status': 'FIXED_BONE_REFERENCE_FIT_NATIVE_ART_PENDING'},
                                      'elbow1': {'target': [90, 573],
                                                 'pole': [0.3690114785369374,
                                                          0.31067496446718135,
                                                          -0.8759632384759641],
                                                 'joint': [-1.231936687377006,
                                                           4.654004678285439,
                                                           1.000310804407524],
                                                 'residual_px': 12.79614295402,
                                                 'angle_rad': 0.4550925103596951,
                                                 'status': 'FIXED_BONE_REFERENCE_FIT_NATIVE_ART_PENDING'}}},
 'kneel299': {'look': 'back',
              'hand_modes': ['grip', 'grip'],
              'neck_axis': [0.0, 0.0, 1],
              'head_tilt': 0.0,
              'knee_hints': [[1.0, -0.18, -0.5], [1.0, 0.18, -0.5]],
              'elbow_hints': [[0, 1, -1], [0, 1, -1]],
              'support_points': ['knee0', 'knee1', 'sole0'],
              'contact_hands': [0, 1],
              'foot_profile': 'folded_sole_view',
              'template_id': 'kneel.folded_rear_work.v05',
              'template_version': '0.2.0-candidate',
              'direction': 1,
              'shoulder_axis': [1.0, 0.0, 0.0],
              'derived_from': 'machine.kneel_handwork.v02',
              'hip_offset': [0.15472205277057327, 0.15492072768014342, 0.4329836978946188],
              'chest_offset': [0.03459621729286755, -0.0024722711889841875, 0.8284928123598504],
              'head_offset': [0.044210790475061046, 0.022599487017564535, 1.1008444173228848],
              'knee_offsets': [[0.2928851571090765, 0.3308493384384974, 0.088],
                               [0.050888623378509745, 0.3685649223131655, 0.088]],
              'floor_pixels': [[451, 625], [439, 606]],
              'reference_joint_fits': None,
              'unweighted_foot_offsets': {'1': [-0.12598832393317916,
                                                0.01014187128061561,
                                                0.19970999443118043]}},
 'kneel320': {'look': 'back',
              'hand_modes': ['loose', 'grip'],
              'neck_axis': [0, 0, 1],
              'head_tilt': 0.0,
              'knee_hints': [[1, -0.18, -0.5], [1, 0.18, -0.5]],
              'elbow_hints': [[0, 1, -1], [0, 1, -1]],
              'support_points': ['knee0', 'knee1', 'sole0', 'sole1'],
              'contact_hands': [1],
              'foot_profile': 'folded_sole_view',
              'template_id': 'kneel.folded_rear_work.v05',
              'template_version': '0.2.0-candidate',
              'direction': 1,
              'shoulder_axis': [0.8775825618903728, -0.479425538604203, 0.0],
              'derived_from': 'machine.kneel_handwork.v02',
              'hip_offset': [0.4728160930923919, 0.46757566988112487, 0.3238072722937099],
              'chest_offset': [0.4876241213214765, 0.2676680563040712, 0.7213245628257846],
              'head_offset': [0.558240988025174, 0.2702317531050573, 1.0200216694993438],
              'knee_offsets': [[0.4226116999820617, 0.1290052364761678, 0.088],
                               [0.5186649228674651, 0.04021409767840822, 0.088]],
              'floor_pixels': [[376, 592], [411, 583]],
              'reference_joint_fits': None}}

# Source-visible trouser/ankle measurements, not a guessed ground contact.
# The pelvis is hidden under the hoodie. Its inferred source range overlaps
# the fixed-spine pose; the visible hem at435–436 is not a skeletal joint.
AIRBORNE_LEG_VIEWS = {
    286: {'hold':[286,287], 'observed_knees':[(236,441),(269,447)],
          'solved_knee_pixels':[(239,438.5),(269,447)],
          'ankle_pixels':[(237,458),(290,448)], 'branches':[(1,0),(0,1)]},
    288: {'hold':[288,289], 'observed_knees':[(235,423),(268,429)],
          'solved_knee_pixels':[(238.75,420.5),(268.25,428.5)],
          'ankle_pixels':[(236,440),(289,430)], 'branches':[(1,0),(0,1)]},
}
# Two reusable authored shoe views in the same native character vocabulary.
# These are unloaded airborne contours: no exterior sole point claims floor
# support. Rigid foot axes and the77mm ankle link remain physical.
_AIR_SHOES = {
    0:'M-67 -23 Q-94 -21 -114 1 L-108 49 Q10 65 110 69 Q128 63 124 42 L122 10 Q119 -3 98 -9 Q72 -26 42 -23Z',
    1:'M-61 -28 Q-61 3 -54 24 Q-48 42 -32 47 L89 41 Q120 32 128 8 L127 -39 Q120 -66 104 -73 L61 -77 Q7 -68 -39 -50Z',
}


def _fixed_ray_sphere(center,radius,pixel):
    """Actual camera-ray / fixed-radius intersections, with no reach clamp."""
    eye=tuple(m.eye);d=unit(sub(tuple(m.cast(*pixel,1)),eye));q=sub(center,eye)
    along=sum(x*y for x,y in zip(q,d));side2=sum(x*x for x in q)-along*along
    gap=radius*radius-side2
    if gap<=0:raise ValueError(('source joint ray does not intersect fixed bone sphere',pixel,radius,gap))
    delta=math.sqrt(gap)
    return [add(eye,mul(d,t)) for t in (along-delta,along+delta)]


def _airborne_legs(f,pose):
    """A+B running-in-air view: fixed hips/spine and explicit free-leg depth."""
    p=copy.deepcopy(pose);spec=AIRBORNE_LEG_VIEWS[286 if f<=287 else 288]
    J=_solve_work(p);feet=[];knees=[];frames=[];evidence=[]
    right=tuple(m.M[i][0] for i in range(3));camera_up=tuple(m.M[i][1] for i in range(3))
    for i in range(2):
        kb,ab=spec['branches'][i];H=J['hip'+str(i)]
        K=_fixed_ray_sphere(H,.451,spec['solved_knee_pixels'][i])[kb]
        A=_fixed_ray_sphere(K,.442,spec['ankle_pixels'][i])[ab]
        up=unit(sub(K,A))
        # Neutral unloaded ankle follows its shin. Toe directions are inferred
        # from the visible side sole (front) and trailing plantar view (rear).
        desired=mul(right,-1) if i==0 else add(mul(right,-.23),mul(camera_up,-.97))
        forward=unit(sub(desired,mul(up,sum(x*y for x,y in zip(desired,up)))))
        sole=sub(A,mul(up,.077));feet.append(sole);knees.append(K)
        frames.append({'up':up,'forward':forward})
        evidence.append({'leg':i,'source_knee_pixel':spec['observed_knees'][i],
                         'solved_knee_pixel':spec['solved_knee_pixels'][i],
                         'source_ankle_pixel':spec['ankle_pixels'][i],
                         'knee_reference_residual_px':math.dist(spec['observed_knees'][i],spec['solved_knee_pixels'][i]),
                         'source_joint_uncertainty_px':5,'depth_branches':[kb,ab],
                         'optical_depths_m':[m.depth(V(H)),m.depth(V(K)),m.depth(V(A))],
                         'rigid_foot_up':up,'rigid_foot_forward':forward,
                         'floor_contact':False})
    p['feet']=feet;p['knee_targets']=knees;p['foot_frames']=frames
    p['foot_profile']='airborne_running_sole_views.v06';p['support_points']=[]
    p['derived_from']=pose['template_id'];p['template_id']='broom.airborne_running_legs.v06'
    p.setdefault('view_retarget',{})['airborne_legs']={
        'source_hold':spec['hold'],'legs':evidence,'method':'fixed thigh/shin camera-ray spheres; no floor support; rigid neutral unloaded ankle',
        'preserved_world_keys':['origin','hip','chest','head','grips','tool'],
        'hidden_pelvis_inference':'source garment hem is not the skeletal root; fixed0.4709565m spine retained; inferred pelvis uncertainty is documented',
        'old_two_downward_knees_withdrawn':True,'native_visual_status':'PENDING_GITHUB'}
    p['view_retarget']['overhead_end_grip']['body_head_soles_unchanged']=False
    p['view_retarget']['overhead_end_grip']['head_chest_hips_hands_tool_unchanged']=True
    p['observation']+='; source airborne running legs with extended rear shin and unloaded rigid foot views; fixed spine/limbs, no planted-foot claim'
    return p


def _rule(f):
    return next((r for r in VIEW_RULES if r[0][0]<=f<=r[0][1]),None)


def _floor(xy):
    """Bind a source sole bottom to the actual upward foundation polygon."""
    ob=m.scene.objects['V2 foundation floor'];inv=ob.matrix_world.inverted_safe()
    ray=(m.cast(*xy,1)-m.eye).normalized()
    hit,co,no,index=ob.ray_cast(inv@m.eye,(inv.to_3x3()@ray).normalized())
    if not hit:raise ValueError(('measured sole has no physical foundation ray',xy))
    normal=(inv.to_3x3().transposed()@no).normalized();point=ob.matrix_world@co
    if normal.z<.9:raise ValueError(('sole ray hit a non-upward foundation face',xy,list(normal)))
    if math.dist(m.screen(point),xy)>.001:raise ValueError(('floor projection changed',xy))
    return point,dict(object=ob.name,point=list(point),normal=list(normal),reference_pixel=list(xy),
                      role='VISIBLE_SOLE_BOTTOM',status='ACTUAL_UPWARD_SURFACE_NATIVE_QA_PENDING')


def _family(pose,key):
    p=copy.deepcopy(pose);cfg=FAMILIES[key]
    evidence=[_floor(xy) if str(i) not in cfg.get('unweighted_foot_offsets',{}) else None for i,xy in enumerate(cfg['floor_pixels'])]
    origin=evidence[0][0]
    for k in ('hip','chest','head'):p[k]=list(origin+V(cfg[k+'_offset']))
    p['origin']=list(origin)
    p['feet']=[list(e[0]) if e is not None else [float(origin[j])+cfg['unweighted_foot_offsets'][str(i)][j] for j in range(3)] for i,e in enumerate(evidence)]
    for k in ('shoulder_axis','knee_hints','elbow_hints','look','direction','head_tilt','neck_axis',
              'hand_modes','contact_hands','foot_profile','template_id','template_version','support_points'):
        if k in cfg:p[k]=copy.deepcopy(cfg[k])
    p['expression']='calm';p['derived_from']=pose['template_id'];p['knee_targets']=None
    if cfg.get('knee_offsets'):
        p['knee_targets']=[]
        for i,hint in enumerate(cfg['knee_offsets']):
            h=[p['hip'][j]+p['shoulder_axis'][j]*(2*i-1)*.093 for j in range(3)]
            a=[p['feet'][i][j]+(.077 if j==2 else 0) for j in range(3)]
            z=float(origin.z)+.088
            rr=.451**2-(h[2]-z)**2;ss=.442**2-(a[2]-z)**2
            if min(rr,ss)<=0:raise ValueError(('knee support cannot fit the fixed bones',key,i))
            dx,dy=a[0]-h[0],a[1]-h[1];d=math.hypot(dx,dy)
            if not abs(math.sqrt(rr)-math.sqrt(ss))<d<math.sqrt(rr)+math.sqrt(ss):
                raise ValueError(('two supported-knee circles do not intersect',key,i,d))
            x=(rr-ss+d*d)/(2*d);hh=math.sqrt(rr-x*x);ex,ey=dx/d,dy/d
            choices=[[h[0]+ex*x-ey*sgn*hh,h[1]+ey*x+ex*sgn*hh,z] for sgn in (-1,1)]
            target=[float(origin[j])+hint[j] for j in range(3)]
            p['knee_targets'].append(min(choices,key=lambda k:math.dist(k,target)))
    p['sweep_contact_surface']=True
    p['observation']='Measured source held work view; fixed bones, actual upward floor, original apparatus palms; hidden joint depth remains an anatomical inference.'
    p['contact_evidence']=dict(pose.get('contact_evidence',{}),soles=[e[1] for e in evidence if e is not None])
    if cfg.get('unweighted_foot_offsets'):
        p['contact_evidence']['unweighted_far_heel']={'point':p['feet'][1],'reference_pixel':cfg['floor_pixels'][1],'status':'VISIBLE_RAISED_HEEL_NOT_A_GROUND_CONTACT','depth_inference':'fixed-leg fold; actual supported knees and near toe carry weight'}
    if p.get('knee_targets'):
        knees=[]
        for k in p['knee_targets']:
            q=V(k);hit,name=structure.surface('V2 foundation floor',q+structure.Z,q-structure.Z)
            if hit is None or abs((q-hit).z-.088)>1e-5:raise ValueError(('folded knee lost upward support',key,k))
            knees.append(dict(object=name,point=list(hit),joint=list(q),clothing_radius_m=.088,
                              status='GEOMETRY_CONTACT_NATIVE_QA_PENDING'))
        p['contact_evidence']['loaded_knees']=knees
    p['view_retarget']={'profile':key,'source_sha256':SOURCE_SHA256,
                       'old_sole_center_contract_withdrawn':key=='push303',
                       'fixed_car_palms_preserved':key=='push303',
                       'body_scale_changed':False,'reference_uncertainty_px':5,
                       'hidden_joint_depth':'20 percent physical inference, not a measured reference joint',
                       'joint_fit_limits':cfg.get('reference_joint_fits')}
    return p


def _surface_pixel(name,xy):
    """First real polygon on the observed palm ray; never a screen clamp."""
    root=m.scene.objects[name];D=(m.cast(*xy,1)-m.eye).normalized();hits=[]
    for ob in [root,*root.children_recursive]:
        if ob.type!='MESH' or ob.hide_render:continue
        inv=ob.matrix_world.inverted_safe();hit,co,no,index=ob.ray_cast(inv@m.eye,(inv.to_3x3()@D).normalized())
        if hit:
            point=ob.matrix_world@co;normal=(inv.to_3x3().transposed()@no).normalized()
            hits.append(((point-m.eye).length,point,normal,ob.name))
    if not hits:raise ValueError(('measured palm ray misses physical target',name,xy))
    _,point,normal,obj=min(hits,key=lambda row:row[0])
    return list(point),dict(object=obj,point=list(point),normal=list(normal),reference_pixel=list(xy),
                           projected_pixel=list(m.screen(point)),status='ACTUAL_SURFACE_NATIVE_QA_PENDING')


def _solve_work(p):
    axis=p.get('work_shoulder_axis')
    if axis is None:return solve_pose(p)
    if abs(sum(x*x for x in axis)-1)>1e-6:raise ValueError('work shoulder orientation must preserve fixed girdle width')
    center=p.get('work_shoulder_center',p['chest'])
    elbow_hints=p.get('elbow_hints') or [(-.62,-.22,-1),(.62,-.22,-1)]
    # An independently turned shoulder girdle is a normal torso twist. The
    # original hip axes, leg chains, pelvis, soles and chest stay exact.
    base=copy.deepcopy(p)
    old_axis=p.get('shoulder_axis') or ((1,0,0) if p['look']!='side' else unit((.34,.94,0)))
    base['grips']=[add(add(p['chest'],mul(old_axis,(2*i-1)*.148)),(0,0,-.5)) for i in range(2)]
    J=solve_pose(base)
    for i in range(2):
        A=add(center,mul(axis,(2*i-1)*.148));P=p['grips'][i]
        W=sub(P,mul(unit(sub(P,A)),.061))
        E=solve_joint(A,W,.333,.318,elbow_hints[i])
        for key,value in [('shoulder',A),('elbow',E),('wrist',W),('palm',P)]:J[key+str(i)]=value
    return J


def _pole(p,kind,i,xy):
    J=_solve_work(p);upper,lower=(.333,.318) if kind=='elbow' else (.451,.442)
    a=J[('shoulder' if kind=='elbow' else 'hip')+str(i)]
    b=J[('wrist' if kind=='elbow' else 'ankle')+str(i)]
    hints=p.get(kind+'_hints') or [(-.62,-.22,-1),(.62,-.22,-1)]
    hints=list(hints)
    fit=projected_joint_pole(a,b,upper,lower,xy,lambda q:m.screen(V(q)),hints[i],angle_limit=math.pi)
    hints[i]=fit['pole'];p[kind+'_hints']=hints
    p.setdefault('view_retarget',{}).setdefault('visible_joint_poles',{})[kind+str(i)]={
        'reference_pixel':list(xy),'residual_px':fit['residual_px'],'status':'FIXED_BONE_PROJECTION_ONLY'}


def _retarget(f,pose):
    rule=_rule(f);kind=rule[1];p=copy.deepcopy(pose)
    if kind=='raised_calm':
        # Source free hand is behind the car; its endpoint is explicitly
        # inferred below the visible descending sleeve, not an object grip.
        p['grips'][0]=list(m.cast(77,521,m.depth(V(p['chest']))+.07))
        p['hand_modes'][0]='loose';_pole(p,'elbow',0,(80,503))
        p['head_tilt']=-.14
        p['observation']+='; source free sleeve descends behind car; free endpoint depth inferred'
    elif kind=='overhead_away':
        p=_airborne_legs(f,p)
    elif kind=='wheel_high_rear':
        palm,evidence=_surface_pixel('V4 cleanup control flywheel',(284,472))
        p['grips'][1]=palm;p['grips'][0]=list(V(p['chest'])+V((-.12,.10,-.52)))
        p['hand_modes']=['loose','grip'];p['contact_hands']=[1];p['contact_targets']={'1':evidence['object']}
        p['elbow_hints']=[(0,1,-1),(1,0,-1)];_pole(p,'elbow',0,(266,499));_pole(p,'elbow',1,(280,478))
        p['contact_evidence']={'raised_operating_palm':evidence,'other_hand':'SOURCE_HIDDEN_RELAXED_UNLOADED_INFERENCE'}
        p['sweep_contact_surface']=True
        p['observation']='Source raised wheel-operating hand; earlier low hub contact withdrawn. Actual visible rim polygon is bound at284,472,1px from source blur estimate; opposite hidden hand has no claimed load.'
    elif kind=='stand_away':
        contacts=[_surface_pixel('V2 rear flywheel stand',xy) for xy in ((287,498),(297,494))]
        p['grips']=[q[0] for q in contacts];p['contact_targets']={str(i):q[1]['object'] for i,q in enumerate(contacts)}
        p['contact_hands']=[0,1];p['hand_modes']=['grip','grip']
        p['shoulder_axis']=p.get('shoulder_axis') or list(unit((.34,.94,0)))
        p['work_shoulder_axis']=(1,0,0);p['elbow_hints']=[(0,1,-1),(0,1,-1)]
        p['look']='back';p['head']=list(m.cast(312,478,m.depth(V(p['head']))))
        _pole(p,'elbow',0,(308,498));_pole(p,'elbow',1,(316,494))
        p['contact_evidence']={'low_stand_palms':[q[1] for q in contacts],
                               'source_uncertainty_px':3,'second_small_palm_patch':'source-visible but blurred'}
        p['view_retarget']['independent_girdle']='shoulders rotate to worldX; original hips, legs, soles, pelvis and chest exact'
        p['sweep_contact_surface']=True
        p['observation']='Source low stand work with rear-left lowered head. Two realstand palms, fixed333/318/61mm arms and independent shoulder girdle; original lower body/chest retained, no reach clamp.'
    elif kind=='kneel_rear':
        p=_family(p,'kneel299');p['arm_order']='behind_torso'
        _pole(p,'elbow',0,(446,562));_pole(p,'elbow',1,(472,561))
    elif kind=='kneel_rear_threequarter':
        p=_family(p,'kneel320')
        # Near palm is source-visible and relaxed at the thigh, not loaded
        # against the upper cabinet. The far original cabinet contact remains.
        p['grips'][0]=list(m.cast(413,562,m.depth(V(p['chest']))))
        p['contact_hands']=[1];p['contact_targets']={'1':pose['contact_targets']['1']}
        p['hand_modes']=['loose','grip'];_pole(p,'elbow',0,(409,550));_pole(p,'elbow',1,(419,548))
        p['arm_order']='standard'
    elif kind=='low_down':
        _pole(p,'elbow',0,(342,534));_pole(p,'elbow',1,(357,535))
    p['drawing_view']={'id':'work.v05.'+kind,'source_hold':list(rule[0]),'mouth':'closed_or_source_occluded',
                       'source_view':rule[2],'no_blink':True}
    p['expression']='calm'
    if kind=='overhead_away':p['drawing_view']['airborne_foot_profiles']='airborne_running_sole_views.v06'
    return p


def _head(kind):
    """Authored view drawings. No source pixels, raster or generated imagery."""
    kind={'wheel_high_rear':'crouch_rear','stand_away':'kneel_rear_threequarter'}.get(kind,kind)
    if kind=='raised_calm':
        # Raised chin, closed half-lidded front. Reuse the original character
        # vocabulary, with a measured wider cheek and no effort mouth.
        ink.push(0,6,0,1.13,1)
        _ORIGINAL_FACE('calm',0,.12,0,0,0)
        ink.pop();return
    if kind in ('overhead_away','kneel_rear_threequarter'):
        if kind=='overhead_away':
            # Canonical right/away-up view; the scene's direction mirrors it.
            # The raised sleeve naturally covers the lower cheek/mouth.
            ink.p('M-77 -35 L39 -65 62 -36 83 -27 93 -10 82 -3 88 17 73 34 48 72 -42 67 -72 32Z',ink.SK,5)
            ink.p('M-83 28 L-91 -45 Q-78 -96 -32 -111 Q10 -117 65 -78 L77 -51 45 -51 27 -35 -3 -28 -37 9 -53 42Z','2a1711',5)
            ink.p('M-81 -40 Q-62 -91 -29 -105 Q8 -108 44 -85 L8 -62 -10 -22 -40 6 -52 34Z','361e18')
            ink.p('M51 -21 L66 -16 Q72 -12 64 -10 L51 -13Z',ink.K)
            return
        # Rear/right three-quarter: hair and nape dominate. Only a small
        # contour cheek/nose remains; no invented eye, teeth or front smile.
        ink.p('M-78 -20 L78 -25 79 21 98 38 91 43 80 45 79 71 52 88 -14 56 -65 48Z',ink.SK,4.5)
        ink.p('M-88 -64 Q-62 -112 -13 -112 L65 -102 87 -78 81 14 33 17 -62 9 -78 -8Z','2a1711',5.5)
        ink.p('M-81 -61 Q-54 -101 -12 -105 L31 -100 9 -60 -4 11 -61 4Z','361e18')
        ink.p('M54 27 Q45 29 48 43 M81 60 L87 61',None,1.5)
        return
    if kind in ('kneel_rear','crouch_rear'):
        ink.p('M-76 -23 L77 -21 73 59 Q25 57 -68 49Z',ink.SK,4.5)
        ink.p('M-91 -65 Q-64 -112 -16 -113 L56 -106 88 -79 82 10 Q21 10 -78 5Z','2a1711',5.5)
        ink.p('M-84 -63 Q-57 -104 -16 -107 L30 -101 9 -60 -4 7 -75 0Z','361e18')
        return
    if kind=='low_down':
        draw_work_head({'id':'work.down_front.v03','yaw':.24,'offset_y':2})
        return
    if kind=='push_down':
        # Fixed head view measured from the held close push. Scene direction
        # mirrors this canonical drawing into the leftward/downward look.
        ink.push(0,0,0,-1,1)
        ink.p('M-101 -23 L99 -25 105 29 Q83 80 -7 115 Q-36 111 -76 69 L-98 20Z',ink.SK,5)
        ink.p('M-96 -16 L-56 -11 -38 39 Q-19 80 -6 110 Q-37 105 -73 66 L-94 19Z',ink.SH)
        ink.p('M-112 -40 Q-105 -73 -71 -97 Q-18 -120 45 -112 Q89 -98 101 -43 L104 10 81 36 77 5 45 31 26 15 -31 39 -81 28Z','2a1711',5.5)
        ink.p('M-105 -41 Q-98 -73 -67 -93 Q-21 -114 32 -108 L-4 -75 -20 -18 -38 34 -78 22Z','361e18')
        ink.p('M-76 44 Q-57 43 -35 48 L-35 55 Q-55 62 -73 54Z',ink.K)
        ink.p('M-25 35 Q5 28 36 20 L33 27 Q4 39 -23 43Z',ink.K)
        ink.p('M-24 45 Q5 38 35 30 L28 48 Q0 61 -20 54Z',ink.K)
        ink.p('M-37 60 L-33 76 -19 82 M-37 89 Q-4 97 27 72',None,2.6)
        ink.pop();return
    raise ValueError(('unmeasured work head view',kind))


_ORIGINAL_FACE=ink.face
_SHOE='M-33 -52 Q-8 -48 25 -56 L46 -34 Q83 -27 72 -6 Q49 1 -30 -3 Q-43 -16 -33 -52Z'
_SHOE_LINES='M-34 -16 Q30 -9 72 -20 M37 -39 L24 -27 M47 -33 L35 -23'


@contextmanager
def _view_scope(spec,structure_module,previous_scope):
    if not spec or not spec['id'].startswith('work.v05.'):
        with previous_scope(spec,structure_module):yield
        return
    kind=spec['id'].split('.')[-1];previous_face=ink.face;previous_profile=structure_module.prof
    previous_viseme=ink.viseme;previous_path=warehouse.p;previous_taper=warehouse.taper;shoe_count=0;neck_drawn=False
    neck_spec=spec.get('neck_before_collar')
    air_feet=spec.get('airborne_foot_profiles')=='airborne_running_sole_views.v06'
    previous_structure_path=structure_module.p
    previous_structure_taper=structure_module.taper;previous_structure_el=structure_module.el
    air_taper_calls=0
    # Garment width is an authored loose-trouser view, not a scaled limb.
    # The guides, bone lengths, world depths and upper-body paths stay exact.
    trouser_radii={0:((81,78),(78,70)),1:((63,60),(59,49))}
    def air_taper(a,b,ra,rb,c,*args,**kwargs):
        nonlocal air_taper_calls
        if air_feet and shoe_count<2 and c in (ink.K,'767577','676668'):
            i=1 if shoe_count==0 else 0;segment=(air_taper_calls//2)%2;air_taper_calls+=1
            outline=5 if c==ink.K else 0
            scale=ra/((47 if segment==0 else 38)+outline)
            wa,wb=trouser_radii[i][segment]
            return previous_structure_taper(a,b,(wa+outline)*scale,(wb+outline)*scale,c,*args,**kwargs)
        return previous_structure_taper(a,b,ra,rb,c,*args,**kwargs)
    def air_el(x,y,rx,ry,c,*args,**kwargs):
        if air_feet and shoe_count<2 and c in ('767577','676668'):
            i=1 if shoe_count==0 else 0;scale=rx/37;xx,yy=(78,75) if i==0 else (60,55)
            return previous_structure_el(x,y,xx*scale,yy*scale,c,*args,**kwargs)
        return previous_structure_el(x,y,rx,ry,c,*args,**kwargs)
    def neck_path():
        nonlocal neck_drawn
        neck_drawn=True;ch,hd=map(V,neck_spec);a=m.screen(ch+structure.Z*.061);b=m.screen(hd-structure.Z*.068)
        scale=1/(m.depth(ch)*m.unit*520)
        ink.ctx.save();ink.ctx.identity_matrix()
        previous_taper(a,b,36*scale,43*scale,ink.K);previous_taper(a,b,31*scale,38*scale,ink.SK)
        ink.ctx.restore()
    def taper(a,b,*args,**kwargs):
        if neck_spec:
            ch,hd=map(V,neck_spec)
            if math.dist(a,m.screen(ch+structure.Z*.061))<1e-5 and math.dist(b,m.screen(hd-structure.Z*.068))<1e-5:return
        return previous_taper(a,b,*args,**kwargs)
    def path(d,*args,**kwargs):
        nonlocal shoe_count
        if neck_spec and not neck_drawn and d.startswith('M-95 -5 L-100 '):neck_path()
        if air_feet:
            if d==_SHOE_LINES:return
            if d==_SHOE:
                index=1 if shoe_count==0 else 0;shoe_count+=1
                ink.p(_AIR_SHOES[index],'e8e6dd',8);return
            return previous_structure_path(d,*args,**kwargs)
        if kind not in ('kneel_rear','kneel_rear_threequarter') or d not in (_SHOE,_SHOE_LINES):
            return previous_path(d,*args,**kwargs)
        if d==_SHOE_LINES:return
        index=1 if shoe_count==0 else 0;shoe_count+=1
        # Both views terminate at the original structural contact pixel. A
        # folded plantar view replaces the unrelated flat side-running shoe.
        if index==0:
            if kind=='kneel_rear_threequarter':
                ink.p('M-58 -3 Q-69 -16 -55 -44 L-6 -119 Q16 -147 40 -126 Q69 -105 48 -69 L13 -9 Q-1 -2 -58 -3Z','e8e6dd',5)
                ink.p('M-49 -12 Q-58 -22 -47 -42 L1 -115 Q17 -135 37 -119',None,2,'6c6868')
            else:
                ink.p('M-43 -3 Q-59 -24 -49 -75 L-30 -127 Q-19 -150 8 -151 Q48 -145 53 -112 L50 -39 Q47 -11 20 -4 L-43 -3Z','e8e6dd',5)
                ink.p('M-35 -11 Q-50 -27 -41 -73 L-22 -125 Q-13 -140 8 -141',None,2,'6c6868')
        else:
            ink.p('M-45 -3 L-51 -34 Q-41 -64 -10 -68 L31 -45 39 -9 Q0 -1 -45 -3Z','e8e6dd',5)
            ink.p('M-42 -13 Q-5 -7 31 -18',None,2,'6c6868')
    try:
        ink.viseme='closed';ink.face=lambda *a,**k:_head(kind)
        structure_module.prof=lambda *a,**k:_head(kind)
        warehouse.p=path;warehouse.taper=taper
        if air_feet:
            structure_module.p=path;structure_module.taper=air_taper;structure_module.el=air_el
        yield
    finally:
        ink.face=previous_face;structure_module.prof=previous_profile;ink.viseme=previous_viseme;warehouse.p=previous_path;warehouse.taper=previous_taper;structure_module.p=previous_structure_path;structure_module.taper=previous_structure_taper;structure_module.el=previous_structure_el


def _push(f,notes,original_library):
    c=warehouse.exposure(f);name='V2 original sourced wreck 0'
    probes=[V((-1.51,4.372,1.8)),V((-1.60,4.702,1.8))]
    contacts=[structure.surface(name,q,q-structure.Z*2) for q in probes]
    if any(q[0] is None for q in contacts):raise ValueError('original actual car palm surface missing')
    seed=dict(template_id='original.fixed_palm_car_push',grips=[list(q[0]) for q in contacts],
              contact_targets={str(i):q[1] for i,q in enumerate(contacts)},phase=0,
              support_points=['sole0','sole1'],contact_evidence={})
    p=_family(seed,'push303')
    p['grips'][1],near_evidence=_surface_pixel(name,(62,594))
    p['contact_targets']['1']=near_evidence['object']
    p['contact_evidence']['near_palm']=near_evidence
    p['view_retarget']['fixed_car_palms_preserved']=False
    p['view_retarget']['old_near_palm_withdrawn']='Old26.1,574.6 physical point was41px away from source-visible near palm62,594; samecar unchanged'
    p['view_retarget']['far_palm_preserved']=True
    _pole(p,'elbow',1,(94,564))
    p['arm_order']='near_arm1'
    p['drawing_view']={'id':'work.v05.push_down','source_hold':[303,305],
        'mouth':'closed','source_view':'downward three-quarter, short neck','no_blink':True,'neck_before_collar':[p['chest'],p['head']]}
    p['view_retarget']['neck_garment_order']='Actual neck path before native hoodie/collar; no mask or skin erasure'
    original_library(f,notes,p,c['action_id'],name,force=-structure.Y)
    notes[-1]['mesh']=[contacts[0][1],near_evidence['object']]
    notes[-1]['native_2d_head_view']['physical_head_anchor_unchanged']=False
    notes[-1]['source_work_view']={'version':VERSION,'hold':[303,305],'family':'push_down',
                                  'scope':'physical source sole bottoms, same-car corrected visible near palm, preserved far palm, native down view',
                                  'native_visual_status':'PENDING'}


def act(f,notes):
    """Drop-in S12 work adapter. Outside the22 revised positions, exact bypass."""
    rule=_rule(f)
    if rule is None:return warehouse.work(f,notes)
    original_library=warehouse.library_pose;original_scope=warehouse.scoped_work_head
    original_push=warehouse.pushcar;original_solve=warehouse.solve_pose
    def library(fr,ns,pose,*args,**kwargs):
        p=_retarget(fr,pose)
        args=list(args)
        if rule[1]=='wheel_high_rear':args[1]='V4 cleanup control flywheel'
        elif rule[1]=='stand_away':args[1]='V2 rear flywheel stand'
        answer=original_library(fr,ns,p,*args,**kwargs)
        if ns[-1].get('native_2d_head_view'):
            ns[-1]['native_2d_head_view']['physical_head_anchor_unchanged']=rule[1] not in ('kneel_rear','kneel_rear_threequarter','stand_away')
        ns[-1]['source_work_view']={'version':VERSION,'hold':list(rule[0]),'family':rule[1],
            'source_sha256':SOURCE_SHA256,'source_view':rule[2],'mouth':'closed_or_source_occluded',
            'native_visual_status':'PENDING'}
        return answer
    try:
        warehouse.library_pose=library;warehouse.solve_pose=_solve_work
        warehouse.scoped_work_head=lambda spec,mod:_view_scope(spec,mod,original_scope)
        if rule[1]=='push_down':warehouse.pushcar=lambda fr,ns:_push(fr,ns,original_library)
        return warehouse.work(f,notes)
    finally:
        warehouse.library_pose=original_library;warehouse.scoped_work_head=original_scope;warehouse.pushcar=original_push;warehouse.solve_pose=original_solve
