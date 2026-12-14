"""Fixed world context and coupled S08 road/vehicle trajectory candidate.

R12 solves the rigid car and camera together against the same source frames,
using locked E46 optical centres, body bounds and both road paint lines. The
constant car-relative camera offset in R07 kept the car nearly the same size
and displaced its nose right while the source approaches and exposes a side.
The world remains static. No focal animation or vehicle deformation is used.

Facades, palms and white/yellow bridge rail are static 3D objects at real depth.
No reference pixels, background cards or camera-parented scenery are used.
Roofline placements are observed; metre dimensions, shoreline elevation and
occluded building bases remain explicitly inferred pending GitHub motion QA.
"""
import json
import math

ROAD_YAW = math.radians(10.027660223058849)
FPS = 24
FRAME_RANGE = (144,185)
YELLOW_LINE_X = (1.1017288968534653,1.2243702989998282)
YELLOW_LINE_WIDTH = .033
# Drift-aware lateral fit retains the F166 road-local zero. Endpoints before
#150 are held because the crossfade/ghosting obscures the complete road pair.
LATERAL_KEYS = ((144,.4052),(150,.4052),(156,.2310),(166,0.),(176,.0223),(181,.1179),(185,.18))
AIM_Z_KEYS = ((144,.74),(150,.74),(153,.77),(156,.85),(161,.90),(166,.878),
              (171,1.04),(176,1.13),(181,1.20),(185,1.26))
CAMERA_OFFSET = (2.56,-7.97,1.14)
CAMERA_AIM_XY = (-.256,-.261)
LENS_MM = 38.


def _sample(keys,frame):
    """Deterministic shape-preserving cubic interpolation, including shutter samples."""
    if frame<=keys[0][0]:return keys[0][1]
    if frame>=keys[-1][0]:return keys[-1][1]
    h=[b[0]-a[0] for a,b in zip(keys,keys[1:])]
    delta=[(b[1]-a[1])/dt for a,b,dt in zip(keys,keys[1:],h)]
    slopes=[delta[0]]
    for i in range(1,len(keys)-1):
        if delta[i-1]*delta[i]<=0:slopes.append(0.)
        else:
            w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1]
            slopes.append((w1+w2)/(w1/delta[i-1]+w2/delta[i]))
    slopes.append(delta[-1])
    for i,(a,b) in enumerate(zip(keys,keys[1:])):
        if a[0]<=frame<=b[0]:
            t=(frame-a[0])/h[i]
            return ((2*t**3-3*t*t+1)*a[1]+(t**3-2*t*t+t)*h[i]*slopes[i]
                    +(-2*t**3+3*t*t)*b[1]+(t**3-t*t)*h[i]*slopes[i+1])
    raise ValueError('Uncovered S08 pose frame')


def road_to_world(point):
    x,y,z=point;c,s=math.cos(ROAD_YAW),math.sin(ROAD_YAW)
    return (c*x-s*y,s*x+c*y,z)


def world_to_road(point):
    x,y,z=point;c,s=math.cos(ROAD_YAW),math.sin(ROAD_YAW)
    return (c*x+s*y,-s*x+c*y,z)


def _r11_sunset_road_state(frame,camera_drift=True):
    """Same tuple contract as environment._sunset_road_state, including subframes.

    The world-axis camera offset is deliberately NOT rotated with the road.
    Aim-Z drift is a separate candidate supported by stable-width facades
    moving down together after F166; the actual motion canary must judge it.
    """
    u=(frame-144)/41.;travel=19*u
    position=road_to_world((_sample(LATERAL_KEYS,frame),8-travel,0.))
    yaw=ROAD_YAW+.045*math.sin(u*math.tau+.4)
    steer=.035*math.sin(u*math.tau+.7)
    location=tuple(p+c for p,c in zip(position,CAMERA_OFFSET))
    aim_z=_sample(AIM_Z_KEYS,frame) if camera_drift else .878
    target=(position[0]+CAMERA_AIM_XY[0],position[1]+CAMERA_AIM_XY[1],position[2]+aim_z)
    roll=-.060+.008*math.sin(u*math.tau+.5)
    return position,yaw,travel/.3208,steer,location,target,roll


# R12 direct pose keys: frame, camera offset XYZ (world axes), car yaw,
# road-local lateral position, camera heading/pitch/optical-axis roll.
# Source coordinates are observations; world dimensions/poses are inferred.
# F144/F185 extend the adjacent fitted motion under the observed transitions;
# they are not additional claimed measurements. Camera height is regularized
# near 1.13m so compressed road paint cannot inject artificial camera bob.
S08_UNCONSTRAINED_POSE_KEYS = (
    (144, (3.110940764,-8.568786237,1.126712751,.059002957,.222266850,1.938957685,-.050322792,-.018990669)),
    (152, (2.931677508,-8.270589169,1.126712751,.067982239,.052823100,1.928817531,-.038012616,-.025146173)),
    (156, (2.842045880,-8.121490635,1.131406246,.072471880,-.031898775,1.923747454,-.031857528,-.028223925)),
    (160, (2.759882513,-7.969903921,1.128840169,.075214310,-.108757723,1.922390333,-.028646032,-.035925695)),
    (166, (2.660497876,-7.677710482,1.130275402,.083822916,-.169048018,1.920930198,-.029601757,-.046406702)),
    (171, (2.574610831,-7.460575116,1.130306694,.091657429,-.146117793,1.917042915,-.027522032,-.049757803)),
    (176, (2.505289218,-7.223982122,1.129227418,.101635071,-.071851173,1.920492894,-.024877441,-.056270575)),
    (181, (2.396586075,-6.996717568,1.128701749,.105898245,.046901943,1.915054898,-.017761754,-.052673780)),
    (185, (2.309623561,-6.814905925,1.128701749,.109308784,.141904436,1.910704501,-.012069204,-.049796344)),
)
_S08_UNCONSTRAINED_CHANNELS = tuple(tuple((frame,values[index]) for frame,values in S08_UNCONSTRAINED_POSE_KEYS)
                                    for index in range(8))


def _tracking_lateral(frame):
    return _sample(_S08_UNCONSTRAINED_CHANNELS[4],frame)


def _unconstrained_path_distance(frame):
    """Deterministic path arc length for rolling wheels; no previous state."""
    # Five point Gauss integration per key interval. The only varying path
    # component is the smooth lateral curve; forward speed remains 19m/41f.
    nodes=(0.,-.5384693101056831,.5384693101056831,-.9061798459386640,.9061798459386640)
    weights=(.5688888888888889,.4786286704993665,.4786286704993665,.2369268850561891,.2369268850561891)
    limit=max(FRAME_RANGE[0],min(FRAME_RANGE[1],frame));total=0.
    for left,right in zip(S08_UNCONSTRAINED_POSE_KEYS,S08_UNCONSTRAINED_POSE_KEYS[1:]):
        a=left[0];b=min(right[0],limit)
        if b<=a:break
        half=(b-a)/2.;middle=(a+b)/2.
        for node,weight in zip(nodes,weights):
            t=middle+half*node;epsilon=1.e-4
            lateral_velocity=(_tracking_lateral(t+epsilon)-_tracking_lateral(t-epsilon))/(2*epsilon)
            total+=half*weight*math.hypot(19./41.,lateral_velocity)
        if b>=limit:break
    # Keep the centered shutter moving at the shot endpoints instead of
    # freezing the first/last half shutter sample.
    if frame<144:total+=(frame-144)*19./41.
    if frame>185:total+=(frame-185)*19./41.
    return total


def _s08_unconstrained_state(frame,camera_drift=True):
    """Audit-only independent pose fit; production uses the no-slip solve below.

    The tuple/API and 38mm portrait lens are unchanged. No mesh scale, body
    shape, material, lighting, output timing or transition is changed here.
    Short shot yaw is an observed pose fit, not a recovered driving model;
    steering/body/road agreement still requires native motion review.
    """
    values=[_sample(channel,frame) for channel in _S08_UNCONSTRAINED_CHANNELS]
    x,y,z,yaw,lateral,heading,pitch,roll=values
    travel=19.*(frame-144)/41.
    position=road_to_world((lateral,8.-travel,0.))
    location=(position[0]+x,position[1]+y,position[2]+z)
    if not camera_drift:
        heading,pitch,roll=(S08_UNCONSTRAINED_POSE_KEYS[4][1][index] for index in (5,6,7))
    direction=(math.cos(pitch)*math.cos(heading),math.cos(pitch)*math.sin(heading),math.sin(pitch))
    target=tuple(a+8.*b for a,b in zip(location,direction))
    u=(frame-144)/41.;steer=.035*math.sin(u*math.tau+.7)
    return position,yaw,_unconstrained_path_distance(frame)/.3208,steer,location,target,roll



# R12 production solve: preserve rigid optics/road evidence, while imposing
# zero rear-axle lateral velocity. The independent pose fit above remains
# an audit baseline only: its 3..7 degree rear slip was not supported by the
# reference. The small extra image residual of this physical solve is an
# explicit 80/20 decision, not an excuse to warp the licensed E46.
S08_REAR_CENTER = (-.0015037953853607178,1.2492440342903137,0.)
S08_FRONT_CENTERS = ((.7402719259262085,-1.4547739028930664,0.),
                     (-.7258506417274475,-1.4835588932037354,0.))
S08_REAR_SPEED_M_PER_FRAME = 19./41.
S08_YAW_COEFFICIENTS = (0.1299911920473795, 0.10743445706398706, -0.030684982730115166, 0.006726889130488328)
S08_ANCHOR_FRAME = 166.
S08_ANCHOR_ROAD_X = -0.256451530426342
# camera world-axis offset XYZ, heading, pitch, optical-axis roll. F144/185
# are adjacent-motion extensions under transitions, not measured new poses.
S08_CAMERA_KEYS = (
    (144,(2.634874625758, -8.591400666053, 1.110794072412, 1.896237546643, -0.05025908291, -0.021333602559)),
    (152,(2.729179006105, -8.259515445031, 1.124114505372, 1.910766056727, -0.038307762618, -0.025954434074)),
    (156,(2.776331196279, -8.09357283452, 1.130774721852, 1.918030311768, -0.032332102473, -0.028264849832)),
    (160,(2.769948422435, -7.898277631777, 1.128388687495, 1.923496495622, -0.02950376035, -0.035306221252)),
    (166,(2.754152286737, -7.567097325828, 1.128376080569, 1.929801386277, -0.03042226978, -0.043010418016)),
    (171,(2.757185866554, -7.355795029869, 1.128913002767, 1.93437656136, -0.027720315955, -0.042140374457)),
    (176,(2.787891628279, -7.153522328898, 1.130956566746, 1.947768953396, -0.024366658654, -0.045275881712)),
    (181,(2.77259760589, -6.958414970782, 1.135164789784, 1.951823501702, -0.016445720273, -0.031085634326)),
    (185,(2.76036238798, -6.802329084289, 1.138531368215, 1.955067140347, -0.010108969569, -0.019733436418)),
)
_S08_CAMERA_CHANNELS = tuple(tuple((frame,values[index]) for frame,values in S08_CAMERA_KEYS)
                            for index in range(6))


def _physical_yaw(frame,derivative=False):
    t=(frame-S08_ANCHOR_FRAME)/20.;a,b,c,d=S08_YAW_COEFFICIENTS
    return (b+2*c*t+3*d*t*t)/20. if derivative else a+t*(b+t*(c+t*d))


def _rotate_xy(point,yaw):
    c,s=math.cos(yaw),math.sin(yaw)
    return (c*point[0]-s*point[1],s*point[0]+c*point[1],point[2])


def _rear_trajectory(frame):
    """Exact rigid rear-axle kinematics, integrated deterministically per call."""
    nodes=(0.,-.5384693101056831,.5384693101056831,-.9061798459386640,.9061798459386640)
    weights=(.5688888888888889,.4786286704993665,.4786286704993665,.2369268850561891,.2369268850561891)
    start,stop=sorted((float(frame),S08_ANCHOR_FRAME));sign=1. if frame>=S08_ANCHOR_FRAME else -1.
    cuts=[start]+[f for f,_ in S08_CAMERA_KEYS if start<f<stop]+[stop]
    integral=[0.,0.]
    for left,right in zip(cuts,cuts[1:]):
        half=(right-left)/2.;mid=(right+left)/2.
        for node,weight in zip(nodes,weights):
            yaw=_physical_yaw(mid+half*node)
            integral[0]+=half*weight*math.sin(yaw)
            integral[1]-=half*weight*math.cos(yaw)
    anchor=road_to_world((S08_ANCHOR_ROAD_X,8.-19.*(S08_ANCHOR_FRAME-144.)/41.,0.))
    offset=_rotate_xy(S08_REAR_CENTER,_physical_yaw(S08_ANCHOR_FRAME))
    return tuple(anchor[i]+offset[i]+(sign*S08_REAR_SPEED_M_PER_FRAME*integral[i] if i<2 else 0.)
                 for i in range(3))


def _physical_position(frame):
    rear=_rear_trajectory(frame);offset=_rotate_xy(S08_REAR_CENTER,_physical_yaw(frame))
    return tuple(a-b for a,b in zip(rear,offset))


def physical_wheel_state(frame):
    """Front steering from the same rear speed/yaw rate and native wheelbase.

    Native API accepts one front angle and one wheel-spin value. The returned
    steer is the mean of the two Ackermann angles; spin follows rear-centre
    path length. Exact left/right values remain in the QA receipt for review.
    """
    rate=_physical_yaw(frame,True);speed=S08_REAR_SPEED_M_PER_FRAME
    angles=[]
    for point in S08_FRONT_CENTERS:
        dx,dy=point[0]-S08_REAR_CENTER[0],point[1]-S08_REAR_CENTER[1]
        angles.append(math.atan2(-rate*dy,speed-rate*dx))
    return {'front_steer_radians':tuple(angles),'mean_steer_radians':sum(angles)/2.,
            'rear_speed_m_per_s':speed*FPS,'yaw_rate_rad_per_s':rate*FPS,
            'rear_path_curvature_per_m':rate/speed,
            'rear_distance_m':speed*(frame-FRAME_RANGE[0]),
            'wheelbase_m':sum(S08_REAR_CENTER[1]-p[1] for p in S08_FRONT_CENTERS)/2.}


# Redundant pose fields are a human-readable calibration receipt, not
# independent root animation channels. Production position/yaw come only
# from the constrained rear trajectory above.
S08_TRACKING_KEYS = tuple((frame,tuple(values[:3])+(_physical_yaw(frame),world_to_road(_physical_position(frame))[0])+tuple(values[3:]))
                         for frame,values in S08_CAMERA_KEYS)
_S08_CHANNELS = tuple(tuple((frame,values[index]) for frame,values in S08_TRACKING_KEYS)
                      for index in range(8))


def sunset_road_state(frame,camera_drift=True):
    """Joint evidence fit with zero rear slip, fixed world and a rigid E46."""
    x,y,z,heading,pitch,roll=(_sample(channel,frame) for channel in _S08_CAMERA_CHANNELS)
    position=_physical_position(frame);yaw=_physical_yaw(frame);wheels=physical_wheel_state(frame)
    location=(position[0]+x,position[1]+y,position[2]+z)
    if not camera_drift:heading,pitch,roll=S08_CAMERA_KEYS[4][1][3:]
    direction=(math.cos(pitch)*math.cos(heading),math.cos(pitch)*math.sin(heading),math.sin(pitch))
    target=tuple(a+8.*b for a,b in zip(location,direction))
    return position,yaw,wheels['rear_distance_m']/.3208,wheels['mean_steer_radians'],location,target,roll


def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _unit(p):
    length=math.sqrt(_dot(p,p));return tuple(v/length for v in p)
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def camera_basis(frame=166,camera_drift=True):
    *_,loc,target,roll=sunset_road_state(frame,camera_drift)
    forward=_unit(tuple(b-a for a,b in zip(loc,target)))
    right=_unit(_cross(forward,(0,0,1)));up=_cross(right,forward)
    right,up=(tuple(r*math.cos(roll)+u*math.sin(roll) for r,u in zip(right,up)),
              tuple(u*math.cos(roll)-r*math.sin(roll) for r,u in zip(right,up)))
    return loc,forward,right,up


def project_world(point,frame=166,camera_drift=True):
    loc,f,r,u=camera_basis(frame,camera_drift);direction=tuple(v-c for v,c in zip(point,loc));depth=_dot(direction,f)
    focal=1920*LENS_MM/36.
    return (540+focal*_dot(direction,r)/depth,960-focal*_dot(direction,u)/depth)


def _pixel_at_height(pixel,height):
    loc,f,r,u=camera_basis(166);focal=1920*LENS_MM/36.
    ray=tuple(a+b*(pixel[0]-540)/focal-c*(pixel[1]-960)/focal for a,b,c in zip(f,r,u))
    scale=(height-loc[2])/ray[2]
    if scale<=0:raise ValueError('S08 roof landmark behind the fitted camera')
    return world_to_road(tuple(c+scale*d for c,d in zip(loc,ray)))


def _front(left_pixel,right_pixel,height,base,depth,calibration=None):
    pixel_at_height=calibration.pixel_at_height if calibration is not None else _pixel_at_height
    to_local=calibration.world_to_road if calibration is not None else world_to_road
    basis=calibration.camera_basis if calibration is not None else camera_basis
    left=pixel_at_height(left_pixel,base+height);right=pixel_at_height(right_pixel,base+height)
    tangent=_unit((right[0]-left[0],right[1]-left[1],0.));inward=(-tangent[1],tangent[0],0.)
    camera=to_local(basis()[0]);middle=tuple((a+b)/2 for a,b in zip(left,right))
    if _dot(inward,tuple(a-b for a,b in zip(middle,camera)))<0:inward=tuple(-v for v in inward)
    return {'left':left,'right':right,'tangent':tangent,'inward':inward,'width':math.dist(left[:2],right[:2]),
            'height':height,'base':base,'depth':depth,'fitted_front_edge_pixels':[left_pixel,right_pixel]}


def _point(front,across,z,inset=0):
    return (front['left'][0]+front['tangent'][0]*across+front['inward'][0]*inset,
            front['left'][1]+front['tangent'][1]*across+front['inward'][1]*inset,z)


def _batch_boxes(name,boxes,material):
    import bpy
    vertices=[];faces=[]
    for center,size,yaw in boxes:
        cx,cy,cz=center;sx,sy,sz=[v/2 for v in size];c,s=math.cos(yaw),math.sin(yaw);start=len(vertices)
        for x,y,z in [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]:
            vertices.append((cx+c*x-s*y,cy+s*x+c*y,cz+z))
        faces.extend(tuple(start+i for i in f) for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(vertices,[],faces);mesh.materials.append(material);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);return ob


def _mass(C,name,front,material):
    center=_point(front,front['width']/2,front['base']+front['height']/2,front['depth']/2)
    yaw=math.atan2(-front['inward'][0],front['inward'][1])
    ob=C.box(name,center,(front['width'],front['depth'],front['height']),material,.06,rotation=yaw)
    ob['reference_role']='S08 fixed exterior mass, observed roof silhouette';return ob


def _front_grid(name,front,glass,trim,columns,rows,window_ratio=(.48,.57),bands=False):
    w,h=front['width'],front['height'];base=front['base'];yaw=math.atan2(front['tangent'][1],front['tangent'][0]);boxes=[]
    for row in range(rows):
        z=base+.7+(row+.5)*(h-1.4)/rows
        for col in range(columns):
            boxes.append((_point(front,(col+.5)*w/columns,z,-.08),(w/columns*window_ratio[0],.11,(h-1.4)/rows*window_ratio[1]),yaw))
    _batch_boxes(name+' recessed window rhythm',boxes,glass)
    if bands:
        boxes=[(_point(front,w/2,base+i*h/rows,-.15),(w+.14,.22,.13),yaw) for i in range(1,rows+1)]
        _batch_boxes(name+' horizontal floor ledges',boxes,trim)


def _facade_finish(C,name,color):
    """Subtle sourced mineral finish, with reference-specific warm albedo."""
    material=C.photo_material('concrete_floor_02',name,4.0)
    nodes,links=material.node_tree.nodes,material.node_tree.links
    shader=nodes.get('Principled BSDF')
    source=shader.inputs['Base Color'].links[0].from_socket
    value=nodes.new('ShaderNodeRGBToBW');value.name='Licensed mineral finish value only'
    links.new(source,value.inputs['Color'])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.name='Restrained warm facade tint, no white clipping'
    ramp.color_ramp.elements[0].position=.12
    ramp.color_ramp.elements[0].color=tuple(c*.88 for c in color)+(1,)
    ramp.color_ramp.elements[1].position=.80
    ramp.color_ramp.elements[1].color=tuple(c*1.04 for c in color)+(1,)
    links.new(value.outputs[0],ramp.inputs[0]);links.new(ramp.outputs[0],shader.inputs['Base Color'])
    material['reference_role']='Warm mineral facade; original CC0 map adds restrained surface variation'
    return material


def _visible_side_front(front,calibration=None):
    """The single physical side visible from the locked S08 camera."""
    to_local=calibration.world_to_road if calibration is not None else world_to_road
    basis=calibration.camera_basis if calibration is not None else camera_basis
    camera=to_local(basis(166)[0])
    center=_point(front,front['width']/2,front['base']+front['height']/2,front['depth']/2)
    right=_dot(tuple(a-b for a,b in zip(camera,center)),front['tangent'])>0
    edge=_point(front,front['width'] if right else 0,front['base']+front['height'])
    result=dict(front)
    result['left']=edge
    result['right']=tuple(edge[i]+front['inward'][i]*front['depth'] for i in range(3))
    result['width']=front['depth'];result['depth']=front['width']
    result['tangent']=front['inward']
    result['inward']=tuple((-1 if right else 1)*q for q in front['tangent'])
    result['source_visible_side']='right' if right else 'left'
    return result


def _facade_detail_boxes(front,style,columns,rows,secondary=False):
    """Pure fixed-world detail specification; masses/roof anchors stay intact.

    Reference F150/F166 shows continuous slab/glazing bands on gray and tan
    blocks, narrow residential bays on cream blocks, vertical core slots,
    salmon balcony bands, and a differentiated low roadside facade. Generic
    equal black squares on all nine buildings were an actual R06B failure.
    Details occupy the existing faces; no interior or extra building is made.
    """
    w,h,base=front['width'],front['height'],front['base']
    yaw=math.atan2(front['tangent'][1],front['tangent'][0])
    groups={name:[] for name in ('glazing','shadow','slab','frame','warm_panel','rail')}
    def add(group,x,z,width,height,depth=.08,inset=-.06):
        if min(width,height,depth)<=0:raise ValueError('Invalid facade detail dimensions')
        groups[group].append((_point(front,x,z,inset),(width,depth,height),yaw))
    floor=(h-1.0)/rows;start=base+.40
    if style in ('gray','tan','office_asset'):
        # Glass ribbons and projecting slab edges carry the source's dominant
        # horizontal rhythm. The licensed office keeps its original glazing.
        for row in range(rows):
            z=start+row*floor
            if style!='office_asset':
                add('shadow',w/2,z+floor*.53,w*.975,floor*.78,.06,-.035)
                add('glazing',w/2,z+floor*.56,w*.950,floor*.59,.045,-.078)
            add('slab',w/2,z+.10,w+.10,.20 if style=='gray' else .24,.30,-.12)
            if style=='tan':
                add('warm_panel',w/2,z+floor*.23,w*.97,floor*.20,.13,-.14)
                add('rail',w/2,z+floor*.35,w*.97,.075,.07,-.215)
        for column in range(columns+1):
            add('frame',w*column/columns,base+h/2,.12 if style=='gray' else .15,h-.25,.11,-.105)
        add('slab',w/2,base+h-.18,w+.10,.27,.30,-.12)
    elif style=='cream':
        bay=w/columns
        for row in range(rows):
            z=start+row*floor
            for column in range(columns):
                x=(column+.5)*bay
                add('shadow',x,z+floor*.55,bay*.49,floor*.75,.055,-.035)
                add('glazing',x,z+floor*.58,bay*.32,floor*.62,.045,-.078)
                # Shallow balcony/ledge front, jambs and dark recess differ
                # from a black square pasted directly on a flat white block.
                add('slab',x,z+floor*.17,bay*.75,.15,.32,-.13)
                add('rail',x,z+floor*.30,bay*.70,.07,.07,-.225)
                for side in (-1,1):
                    add('frame',x+side*bay*.265,z+floor*.54,max(.10,bay*.075),floor*.79,.14,-.11)
            if row in (0,rows//2,rows-1):
                add('slab',w/2,z+.06,w+.12,.17,.24,-.095)
        for fraction in (0.,1.):
            add('warm_panel',w*fraction,base+h/2,max(.16,w*.025),h,.18,-.075)
        add('slab',w/2,base+h-.34,w+.12,.18,.30,-.12)
    elif style=='white_core':
        count=2 if secondary else 4
        for index in range(count):
            x=w*(.24+index*.53/max(1,count-1))
            width=w*(.11 if secondary else .075)
            add('shadow',x,base+h*.55,width*1.15,h*.86,.05,-.035)
            add('glazing',x,base+h*.55,width*.80,h*.84,.045,-.078)
            for side in (-1,1):
                add('frame',x+side*width*.61,base+h*.55,max(.12,width*.16),h*.87,.13,-.115)
            for row in range(2,rows):
                add('frame',x,base+row*h/rows,width*1.16,.16,.14,-.105)
        # The narrow pale edge remains legible beside the dark vertical slots.
        add('warm_panel',w*.06,base+h/2,w*.10,h,.12,-.04)
    elif style=='crown':
        bay=w/columns
        for column in range(columns):
            x=(column+.5)*bay
            add('shadow',x,base+h*.49,bay*.62,h*.93,.05,-.035)
            add('glazing',x,base+h*.49,bay*.46,h*.91,.045,-.078)
            add('frame',column*bay,base+h/2,max(.13,bay*.13),h-.10,.16,-.11)
        for row in range(rows+1):
            add('slab',w/2,base+.20+row*(h-.5)/rows,w,.14,.16,-.10)
        add('slab',w/2,base+h-.30,w+.12,.24,.30,-.12)
    elif style=='salmon':
        bay=w/columns
        for row in range(rows):
            z=start+row*floor
            add('shadow',w/2,z+floor*.56,w*.975,floor*.65,.05,-.035)
            for column in range(columns):
                x=(column+.5)*bay
                add('glazing',x,z+floor*.58,bay*.82,floor*.46,.045,-.078)
                if column%3==1:
                    add('warm_panel',x-bay*.40,z+floor*.52,bay*.12,floor*.83,.19,-.12)
            add('slab',w/2,z+.12,w+.14,.29,.32,-.13)
            add('warm_panel',w/2,z+floor*.28,w*.97,floor*.20,.13,-.15)
            add('rail',w/2,z+floor*.39,w*.97,.08,.07,-.23)
        add('slab',w/2,base+h-.15,w+.14,.27,.32,-.13)
    elif style=='boathouse':
        # Source: thick warm upper fascia, a glazing ribbon with narrow
        # uprights, a dark lower bay and a pale lower office with small windows.
        add('warm_panel',w/2,base+h-.47,w,.94,.15,-.08)
        add('slab',w/2,base+h-.03,w+.12,.18,.30,-.12)
        add('shadow',w/2,base+h*.66,w*.96,h*.28,.05,-.035)
        add('glazing',w/2,base+h*.67,w*.925,h*.21,.045,-.078)
        ribbon_columns=max(8,columns+4)
        for column in range(ribbon_columns+1):
            add('frame',w*(.03+.94*column/ribbon_columns),base+h*.66,.12,h*.29,.15,-.105)
        add('slab',w/2,base+h*.49,w+.10,.19,.30,-.12)
        add('shadow',w*.27,base+h*.25,w*.37,h*.48,.055,-.04)
        for fraction in (.10,.22,.34,.46):
            add('frame',w*fraction,base+h*.25,.10,h*.48,.13,-.105)
        add('warm_panel',w*.71,base+h*.25,w*.43,h*.49,.20,-.09)
        for column in range(4):
            x=w*(.565+.095*column)
            add('shadow',x,base+h*.36,w*.066,h*.16,.045,-.21)
            add('glazing',x,base+h*.365,w*.051,h*.12,.035,-.24)
        for fraction in (.015,.49,.99):
            add('frame',w*fraction,base+h/2,.23,h,.28,-.12)
    return {group:boxes for group,boxes in groups.items() if boxes}


def _build_facade_detail(C,name,front,style,columns,rows,palette,calibration=None):
    record={'reference_frames':[150,166],'style':style,'front':{},'visible_side':{}}
    surfaces=[('front',front,columns)]
    side=_visible_side_front(front,calibration)
    to_world=calibration.road_to_world if calibration is not None else road_to_world
    project=calibration.project_world if calibration is not None else project_world
    pixels=[project(to_world(p)) for p in (side['left'],side['right'])]
    if math.dist(*pixels)>3:
        surfaces.append(('visible_side',side,max(2,round(columns*side['width']/front['width']))))
    for label,surface,count in surfaces:
        groups=_facade_detail_boxes(surface,style,count,rows,label!='front')
        for group,boxes in groups.items():
            obj=_batch_boxes(name+' '+label+' '+group,boxes,palette[group])
            obj['reference_role']='S08 observed exterior facade layering at fixed world depth'
            obj['facade_detail_group']=group
            obj['source_pixels_used']=False
        record[label]={'visible_side':surface.get('source_visible_side'),
                       'boxes_by_material':{key:len(value) for key,value in groups.items()}}
    return record


# Native F166 visible roof silhouettes. Some roofs expose a side face, so the
# modeled front edge is inset from this envelope before its real depth is
# added. Treating the whole image envelope as the front edge made the side
# walls occupy sky absent from the reference. Heights, front/side division and
# occluded bases are metre-scale inferences, not recovered author geometry.
FACADE_ROOF_ENVELOPES = {
    'left_gray_horizontal':((-35,809),(122,809)),
    'left_cream_front_a':((145,813),(230,809)),
    'left_white_vertical_core':((234,766),(299,774)),
    'left_cream_front_b':((268,811),(353,825)),
    'right_red_crown_office':((581,771),(639,768)),
    'right_tan_narrow_tower':((623,729),(671,720)),
    'right_brown_striped_tower':((684,744),(735,741)),
    'right_salmon_stepped_tower':((766,716),(846,707)),
    'right_low_boathouse':((897,837),(1160,813)),
}
FACADE_SPECS = (
    ('left_gray_horizontal',(-35,809),(122,809),18.,-2.5,16.,'gray',8,8),
    ('left_cream_front_a',(145,813),(200,808),21.,-2.5,8.5,'cream',5,8),
    ('left_white_vertical_core',(257,768),(299,774),36.,-2.5,5.4,'white_core',4,13),
    ('left_cream_front_b',(298,816),(353,825),22.,-2.5,5.8,'cream',6,9),
    ('right_red_crown_office',(581,771),(639,768),32.,-2.5,4.,'crown',6,13),
    ('right_tan_narrow_tower',(623,729),(651,724),49.,-2.5,7.,'tan',4,17),
    ('right_brown_striped_tower',(684,744),(735,741),43.,-2.5,17.,'office_asset',5,16),
    ('right_salmon_stepped_tower',(766,716),(825,709),56.,-2.5,14.5,'salmon',7,19),
    ('right_low_boathouse',(897,837),(1160,813),5.0,-1.5,9.,'boathouse',8,2),
)


def build_sunset_context(calibration=None):
    """Build S08-only fixed world context; root wires the matching pose helper."""
    import bpy
    from . import common as C
    root=C.locator('V01 S08 fixed boulevard context',(0,0,0));root['object_id']='sunset_boulevard_context'
    before=set(bpy.data.objects)
    asphalt=C.photo_material('concrete_floor_02','S08 worn warm roadway',3.8,True)
    ramp=next(n for n in asphalt.node_tree.nodes if n.type=='VALTORGB')
    ramp.color_ramp.elements[0].color=(.040,.018,.007,1);ramp.color_ramp.elements[1].color=(.235,.105,.043,1)
    C.box('S08 static asphalt bridge deck',(1.05,145,-.10),(8.0,510,.20),asphalt)
    sidewalk=C.photo_material('concrete_floor_02','S08 pale bridge walkway',2.8)
    C.box('S08 left bridge walkway',(-4.70,145,.015),(3.6,510,.23),sidewalk)
    yellow=C.mat('S08 faded ochre road marking',(.60,.31,.018),.9)
    for x in YELLOW_LINE_X:C.box('S08 observed double-yellow line',(x,145,.005),(YELLOW_LINE_WIDTH,500,.006),yellow)
    railwhite=C.mat('S08 sunlit off-white bridge concrete',(.64,.64,.55),.9)
    railgold=C.mat('S08 ochre-yellow bridge rail',(.60,.30,.035),.82)
    C.box('S08 yellow curb face',(-2.91,145,.065),(.16,510,.13),railgold,.012)
    C.box('S08 pale curb top',(-2.91,145,.135),(.19,510,.025),railwhite,.008)
    # Native F166 left edge: top cap around974px, middle band1007px,
    # base1050px. Backprojection at road-local x=-6.5 gives z~.77/.48/.12.
    C.box('S08 white continuous rail base',(-6.5,145,.265),(.26,510,.29),railwhite,.018)
    C.box('S08 yellow upper rail',(-6.5,145,.78),(.33,510,.17),railgold,.025)
    C.box('S08 yellow intermediate rail',(-6.5,145,.485),(.22,510,.065),railgold,.012)
    posts=[((-6.5,y,.50),(.19,.20,.75),0.) for y in range(-110,401,3)]
    _batch_boxes('S08 fixed white rail posts',posts,railwhite)

    water=C.mat('S08 restrained blue-green water',(.040,.105,.115),.19,.08)
    p=water.node_tree.nodes.get('Principled BSDF');noise=water.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.2;noise.inputs['Detail'].default_value=2
    bump=water.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.10;bump.inputs['Distance'].default_value=.06
    water.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);water.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    C.box('S08 water below left bridge',(-160,200,-3.15),(305,900,.05),water)
    shore=C.mat('S08 far promenade pale paving',(.46,.42,.30),.91)
    C.box('S08 far-bank promenade',(-137,430,-2.63),(190,360,.25),shore)

    wallmats={
        'gray':_facade_finish(C,'S08 gray-green mineral slab block',(.25,.28,.235)),
        'cream':_facade_finish(C,'S08 warm residential mineral facades',(.48,.37,.24)),
        'white_core':_facade_finish(C,'S08 pale mineral vertical core',(.52,.49,.38)),
        'crown':_facade_finish(C,'S08 warm beige crown office',(.43,.36,.25)),
        'tan':_facade_finish(C,'S08 tan layered narrow tower',(.43,.32,.20)),
        'salmon':_facade_finish(C,'S08 salmon layered masonry',(.43,.21,.12)),
        'boathouse':_facade_finish(C,'S08 ochre roadside mineral facade',(.44,.29,.15)),
    }
    glass=C.mat('S08 gray-green facade glazing',(.095,.135,.12),.34,.22)
    bronze_glass=C.mat('S08 warm bronze facade glazing',(.12,.095,.066),.38,.20)
    shadow=C.mat('S08 deep warm architectural reveals',(.065,.058,.041),.72)
    trim=C.mat('S08 restrained limestone slab bands',(.50,.43,.30),.83)
    residential_trim=C.mat('S08 residential cream bay surrounds',(.57,.46,.30),.84)
    brown_trim=C.mat('S08 tower warm horizontal slab edges',(.38,.28,.17),.82)
    pale_panel=C.mat('S08 low roadside pale office panel',(.58,.43,.25),.86)
    dark_rail=C.mat('S08 muted facade rail metal',(.14,.115,.075),.58,.22)
    rust=C.mat('S08 red terracotta crowns',(.38,.095,.042),.85)
    palettes={}
    for style in (*wallmats,'office_asset'):
        palettes[style]={'glazing':glass if style in ('gray','white_core') else bronze_glass,
            'shadow':shadow,'slab':brown_trim if style=='office_asset' else trim,
            'frame':residential_trim if style in ('cream','crown','white_core') else brown_trim,
            'warm_panel':pale_panel if style=='boathouse' else wallmats.get(style,brown_trim),
            'rail':dark_rail}
    records=[]
    for name,left,right,height,base,depth,style,columns,rows in FACADE_SPECS:
        front=_front(left,right,height,base,depth,calibration)
        if style=='office_asset':
            centre=_point(front,front['width']/2,base,depth/2)
            yaw=math.atan2(-front['inward'][0],front['inward'][1])
            asset,objects=C.import_asset('office-tower',centre,height=height,yaw=yaw,name='S08 source-matched striped office tower')
            native=asset['native_dimensions'];asset.scale=(front['width']/native[0],depth/native[1],height/native[2])
            asset['source_geometry_adaptation']='Nonuniform mass proportions fitted to observed narrow banded facade; native windows retained'
            front['asset']='Tevy office-tower, CC0, locked existing asset'
            details=_build_facade_detail(C,'S08 '+name,front,style,columns,rows,palettes[style],calibration)
        else:
            _mass(C,'S08 '+name,front,wallmats[style])
            details=_build_facade_detail(C,'S08 '+name,front,style,columns,rows,palettes[style],calibration)
            if style in ('cream','crown'):
                cap=C.box('S08 '+name+' terracotta parapet',_point(front,front['width']/2,base+height-.10,depth/2),(front['width']+.25,depth+.25,.45),rust,.03,rotation=math.atan2(-front['inward'][0],front['inward'][1]))
            if style=='crown':
                C.box('S08 visible red office crown',_point(front,front['width']*.55,base+height+1.5,depth*.45),(front['width']*.74,depth*.60,3.0),rust,.05,rotation=math.atan2(-front['inward'][0],front['inward'][1]))
            if style=='salmon':
                upper=dict(front);upper['left']=_point(front,front['width']*.13,base+height,depth*.10);upper['right']=_point(front,front['width']*.87,base+height,depth*.10);upper['width']=front['width']*.74;upper['base']=base+height;upper['height']=9.5;upper['depth']=depth*.76
                _mass(C,'S08 salmon stepped upper block',upper,wallmats[style])
                details['upper_block']=_build_facade_detail(C,'S08 salmon upper',upper,style,5,3,palettes[style],calibration)
                front['upper_height_m']=9.5
            if style=='gray':
                for k in range(4):
                    start=_point(front,front['width']*(.14+.11*k),base+height,depth*.18)
                    C.rod('S08 left roof projecting construction rods',start,(start[0],start[1],start[2]+5.5),.045,rust)
                C.rod('S08 left roof horizontal construction beam',_point(front,front['width']*.04,base+height+2.6,depth*.18),_point(front,front['width']*.76,base+height+2.6,depth*.18),.045,rust)
        records.append({'id':name,**front,'reference_roof_envelope_pixels':FACADE_ROOF_ENVELOPES[name],
                        'facade_detail_candidate':details,
                        'status':'SOURCE_SILHOUETTE_CANDIDATE_DEPTH_AND_BASE_INFERRED'})

    # Source feathery palms occupy the distant banks/right low block; no giant
    # 12m palm is placed 25m behind the camera as in R05's generic avenue.
    palm_records=[]
    palm_pixels=[((750,795),11.,-2.5,'PRY'),((822,797),11.,-2.5,'PCO'),((882,786),12.,-1.5,'PCO'),
                 ((973,755),13.,-1.5,'PRY'),((1066,769),12.,-1.5,'PCO'),((915,815),9.,-1.5,'PCO')]
    for i,(pixel,height,base,variety) in enumerate(palm_pixels):
        pixel_at_height=calibration.pixel_at_height if calibration is not None else _pixel_at_height
        tip=pixel_at_height(pixel,base+height);location=(tip[0],tip[1],base)
        C.palm(location,height,yaw=.37*i,variety=variety)
        palm_records.append({'role':'right-bank fronds','position_road_local':location,'height_m':height,'variety':variety,'reference_top_pixel':pixel})
    # Shorter far-bank trees provide the observed dense low layer below the
    # cream facades. Bounded explicit positions follow that visible frontage.
    for i,(x,y,h) in enumerate([(-100,250,8),(-116,270,9),(-135,295,10),(-151,320,9),(-90,330,8),(-70,345,8),(-53,370,9),(-30,400,10)]):
        C.palm((x,y,-2.5),h,.41*i,'PRY' if i%2 else 'PCO')
        palm_records.append({'role':'far left-bank row','position_road_local':(x,y,-2.5),'height_m':h})

    new=list(set(bpy.data.objects)-before)
    for obj in new:
        if obj.parent not in new:
            obj.parent=root;obj.matrix_parent_inverse.identity()
    root.rotation_euler.z=ROAD_YAW
    if calibration is not None:
        root.location,root.rotation_euler.z=calibration.world_root_pose()
    root['source_reference_frames']=json.dumps([150,153,156,161,166,171,176,178,181,185])
    root['camera_parented']=False;root['geometry_frame_independent']=True
    diagnostics={'road_yaw_rad':ROAD_YAW,'road_heading_degrees':math.degrees(ROAD_YAW),
                 'yellow_line_x':list(YELLOW_LINE_X),'yellow_line_width_m':YELLOW_LINE_WIDTH,
                 'camera_offset_world_axes':list(S08_TRACKING_KEYS[4][1][:3]),'camera_offset_rotated':False,
                 'tracking_revision':'R12_JOINT_RIGID_NO_SLIP_CAMERA_ROAD_CANDIDATE',
                 'rear_axle_constraint':'zero lateral velocity, constant rear speed, cubic yaw',
                 'rear_speed_m_per_s':S08_REAR_SPEED_M_PER_FRAME*FPS,
                 'yaw_polynomial_coefficients':list(S08_YAW_COEFFICIENTS),
                 'front_steering_model':'mean native-wheelbase Ackermann angle from yaw rate and rear speed',
                 'tracking_pose_keys':[(f,list(v)) for f,v in S08_TRACKING_KEYS],
                 'tracking_key_columns':['camera_x','camera_y','camera_z','car_yaw','road_lateral','heading','pitch','roll'],
                 'tracking_native_canaries':[156,166,181],
                 'tracking_body_and_lens_unchanged':True,
                 'r11_camera_aim_z_keys_for_history':list(AIM_Z_KEYS),
                 'lateral_car_keys':list(_S08_CHANNELS[4]),
                 'facades':records,'palms':palm_records,
                 'facade_appearance_revision':{
                     'cause':'Actual R06B repeated black-square grids, blank exposed sides and bright flat blocks',
                     'method':'Source-specific native exterior slab/balcony/window/core/ribbon layers at the frozen building anchors',
                     'source_reference_frames':[150,166],
                     'material_reuse':'Existing locked CC0 concrete_floor_02 maps, restrained mineral tint; Tevy office asset retained',
                     'new_assets':False,'interiors_built':False,
                     'building_mass_specs_unchanged':True,
                     'road_camera_motion_revision':'R12 joint pose; static facade anchors reproject at the shared F166 calibration',
                     'status':'PENDING_ACTUAL_NATIVE_F150_F166_F181_VISUAL_AND_MOTION_QA'},
                 'rail_reference_native_F166':{'x0_top_y':974,'x0_mid_y':1007,'x0_base_y':1050},
                 'rail_road_local_x':-6.5,'yellow_curb_road_local_x':-2.91,
                 'shoreline_elevation_inferred_m':-2.5,
                 'source_pixels_used_as_materials':False,'static_world_depth':True,
                 'status':'CANDIDATE_PENDING_GITHUB_F150_F166_F181_AND_MOTION_QA'}
    if calibration is not None:
        calibration_record=calibration.calibration_receipt()
        diagnostics.update({
            'road_yaw_rad':calibration.ROAD_YAW,
            'road_heading_degrees':math.degrees(calibration.ROAD_YAW),
            'road_lateral_m':calibration.ROAD_LATERAL_M,
            'camera_offset_world_axes':list(calibration.CAMERA_KEYS[2][1][:3]),
            'tracking_revision':calibration.SCHEMA,
            'tracking_body_and_lens_unchanged':False,
            'tracking_vehicle_geometry_unchanged':True,
            'tracking_pose_keys':[(f,list(v)) for f,v in calibration.CAMERA_KEYS],
            'tracking_key_columns':['camera_x','camera_y','camera_z','heading','pitch','roll'],
            'static_authoring_calibration':calibration_record,
            'status':calibration.STATUS})
        diagnostics['facade_appearance_revision'].update({
            'method':'Existing facade types/details at one static F166 shared-lens calibration',
            'building_mass_specs_unchanged':False,
            'building_height_base_depth_unchanged':True,
            'front_width_and_position_recalibrated_once':True,
            'road_camera_motion_revision':calibration.SCHEMA,
            'status':calibration.STATUS})
    root['s08_context_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    return {'ground_z':0.,'lane_center_x':0.,'double_yellow_x':list(YELLOW_LINE_X),
            's08_context_root':root,'s08_context_diagnostics':diagnostics}
