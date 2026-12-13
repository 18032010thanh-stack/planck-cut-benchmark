"""S02 fixed rear-lookout world and coupled native camera/vehicle candidate.

Only frames15--35. The supplied F15/F28/F35 show a substantial early change
in both background bearing and car flank. The previous fixed35mm camera and
~4degree body-yaw interval cannot reproduce those two observed changes.
R12 retains the single14.711mm vertical36mm pinhole lens and exact F28 world
anchor, while using one no-slip rear-axle parking arc, smooth braking,
individual Ackermann wheels and jointly fitted rigid camera keys.
All results remain candidates until actual GitHub still/motion inspection.

Integration: use camera_pose()/vehicle_pose() in S02 instead of old poses;
call build_s02_background(frame,camera) instead of the old S02 context. Calling
it after the old context is also supported: only exact S02 objects are hidden.
No physical light, world shader, other shot, actor, or shared builder is edited.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

REVISION='V01_S02_GROUNDED_REAR_LOOKOUT_R01'
STATUS='CANDIDATE_PENDING_NATIVE_F15_F28_F35_AND_CONTINUOUS_15_35'
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PREFIX='S02 BACKGROUND '
LENS=14.711208117010388
FRAMES=(15.,28.,35.)
CAMERA_KEYS=(
 (2.006653626404401,4.182499489001947,1.4434122088989132,-2.088906588468644,-.16832747688980343),
 (1.66598336387838,3.9738333465722935,1.4392407708826633,-1.9772673256144462,-.1734731864479919),
 (1.5887536234563215,3.706087227581012,1.4595302616646049,-1.9747326503348521,-.17574919363448407),
)
VEHICLE_KEYS=(
 (-.18414849757694754,.8281096034555672,0.,-.3216700131595294),
 (.084525,.231035,0.,.009592862252707569),
 (0.,0.,0.,.04034977386562779),
)
POLE_BASE=(-4.0517352921973835,-.1467845933271663,.14)
POLE_TOP=(-4.01426768798432,-.16291222262452454,2.7101690675659453)
SHOP_DISTANCE=56.165427567692944
RIDGE_PIXELS=(
 (-400,740),(0,700),(150,695),(270,681),(313,677),(349,663),(368,659),
 (403,661),(432,652),(448,652),(456,652),(483,659),(520,676),(567,690),
 (603,694),(631,695),(669,703),(692,708),(708,728),(748,741),(783,742),
 (807,736),(837,745),(874,751),(915,760),(958,771),(995,780),(1080,793),(1480,815),
)
LAYOUT_SHA256=hashlib.sha256(json.dumps({'camera':CAMERA_KEYS,'vehicle':VEHICLE_KEYS,
    'lens':LENS,'pole':[POLE_BASE,POLE_TOP],'ridge':RIDGE_PIXELS,'shop_distance':SHOP_DISTANCE,
    'revision':REVISION},sort_keys=True).encode()).hexdigest()


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1./math.sqrt(_dot(a,a)))


def _pchip(values,frame):
    """Deterministic monotone cubic interpolation, evaluated from absolute time."""
    t=max(FRAMES[0],min(FRAMES[-1],float(frame)));h0,h1=13.,7.
    d0=(values[1]-values[0])/h0;d1=(values[2]-values[1])/h1
    m1=0. if d0*d1<=0 else (2*(h0+h1)+h0+h1)/((2*h1+h0)/d0+(h1+2*h0)/d1)
    m0=((2*h0+h1)*d0-h0*d1)/(h0+h1)
    m2=((2*h1+h0)*d1-h1*d0)/(h0+h1)
    if m0*d0<=0:m0=0.
    elif d0*d1<0 and abs(m0)>3*abs(d0):m0=3*d0
    if m2*d1<=0:m2=0.
    elif d0*d1<0 and abs(m2)>3*abs(d1):m2=3*d1
    i=0 if t<=28 else 1;h=FRAMES[i+1]-FRAMES[i];u=(t-FRAMES[i])/h
    ms=(m0,m1,m2)
    return (2*u**3-3*u*u+1)*values[i]+(u**3-2*u*u+u)*h*ms[i]+(-2*u**3+3*u*u)*values[i+1]+(u**3-u*u)*h*ms[i+1]


def _key_values(keys,frame):return tuple(_pchip([r[k]for r in keys],frame)for k in range(len(keys[0])))

def _r11_camera_pose(frame):
    if not 15<=float(frame)<=35:raise ValueError('Rear-lookout camera is scoped to F15--35')
    x,y,z,az,pitch=_key_values(CAMERA_KEYS,frame)
    forward=(math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch))
    return {'location':(x,y,z),'target':_add((x,y,z),_mul(forward,7.)),
            'lens':LENS,'roll':0.,'shift_x':0.,'shift_y':0.,'sensor_fit':'VERTICAL','sensor_height':36.,
            'focus':None,'status':STATUS,'revision':REVISION,'absolute_frame':float(frame)}


def _r11_vehicle_pose(frame):
    if not 15<=float(frame)<=35:raise ValueError('Rear-lookout vehicle is scoped to F15--35')
    x,y,z,yaw=_key_values(VEHICLE_KEYS,frame)
    # Analytic arc-length quadrature has no preceding-frame state or cache.
    last=_key_values(VEHICLE_KEYS,15.);distance=0.
    steps=max(1,int(math.ceil((float(frame)-15.)*8)))
    for i in range(1,steps+1):
        point=_key_values(VEHICLE_KEYS,15.+(float(frame)-15.)*i/steps)
        distance+=math.hypot(point[0]-last[0],point[1]-last[1]);last=point
    return {'location':(x,y,z),'yaw':yaw,'wheel_spin':distance/.3208,
            'steer':-.10*(1.-(float(frame)-15.)/20.),'distance_m':distance,
            'status':STATUS,'revision':REVISION,
            'uncertainty':'Three image keys constrain the direct body path; intermediate tyre slip/steer and source-model rear proportions require actual15--35 motion QA.'}



# R12 movement is a rear-axle no-slip parking arc with smooth braking.
# The old camera/vehicle tables remain above only as a comparison and as the
# unchanged F28 construction anchor. Keeping CAMERA_KEYS/REVISION intact
# preserves the background layout hash and every static geometry recipe.
MOTION_REVISION='V01_S02_R12_PHYSICAL_PARKING_ARC_R01'
MOTION_STATUS='CANDIDATE_PENDING_GITHUB_F15_F24_F35_AND_FULL_21_FRAME_MOTION'
E46_SHA256='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
REAR_ANCHOR_28=(0.04063920575220132, 1.4608254633976872, 0.0)
YAW_ANCHOR_28=-0.058286950704466885
REAR_SPEED_ENDPOINTS_M_PER_S=(1.8746223325261697, 0.10036609651569232)
REAR_CURVATURE_PER_M=.23
REAR_CENTER_CAR=(-.001503780484199524,1.249244049191475,0.)
WHEEL_PIVOTS={
    'front_left':(.7402719259262085,-1.4547739028930664,.3208164572715759),
    'front_right':(-.7258506417274475,-1.4835588932037354,.3220483660697937),
    'rear_left':(.7378740310668945,1.2492440938949585,.32033199071884155),
    'rear_right':(-.740881621837616,1.249243974685669,.32033199071884155),
}
PHYSICAL_CAMERA_KEYS=(
    (15,(2.049920789216476, 4.456637657984797, 1.513381742234374, -2.07953164407651, -0.17619890896688542)),
    (24,(1.7874962931106413, 4.064840617784131, 1.4657281355025789, -1.993593504397472, -0.17168359369192593)),
    (28,(1.66598336387838, 3.9738333465722935, 1.4392407708826633, -1.9772673256144462, -0.1734731864479919)),
    (35,(1.6858449692307622, 3.7570571216528865, 1.4401214313072517, -1.9783550607536864, -0.17535780005084237)),
)


def _motion_sample(index,frame):
    keys=[(f,row[index]) for f,row in PHYSICAL_CAMERA_KEYS]
    if frame<=keys[0][0]:return keys[0][1]
    if frame>=keys[-1][0]:return keys[-1][1]
    h=[b[0]-a[0] for a,b in zip(keys,keys[1:])]
    delta=[(b[1]-a[1])/step for a,b,step in zip(keys,keys[1:],h)]
    slopes=[((2*h[0]+h[1])*delta[0]-h[0]*delta[1])/(h[0]+h[1])]
    for i in range(1,len(keys)-1):
        if delta[i-1]*delta[i]<=0:slopes.append(0.)
        else:
            w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1]
            slopes.append((w1+w2)/(w1/delta[i-1]+w2/delta[i]))
    slopes.append(((2*h[-1]+h[-2])*delta[-1]-h[-1]*delta[-2])/(h[-1]+h[-2]))
    for i,j in [(0,0),(-1,-1)]:
        if slopes[i]*delta[j]<=0:slopes[i]=0.
        elif delta[j]*(delta[1] if j==0 else delta[-2])<0 and abs(slopes[i])>3*abs(delta[j]):slopes[i]=3*delta[j]
    for i,(a,b) in enumerate(zip(keys,keys[1:])):
        if a[0]<=frame<=b[0]:
            u=(frame-a[0])/h[i]
            return (2*u**3-3*u*u+1)*a[1]+(u**3-2*u*u+u)*h[i]*slopes[i]+(-2*u**3+3*u*u)*b[1]+(u**3-u*u)*h[i]*slopes[i+1]
    raise RuntimeError('S02 camera interpolation has no interval')


def _rear_distance(frame):
    u=(float(frame)-15.)/20.;v0,v1=REAR_SPEED_ENDPOINTS_M_PER_S
    return (20./24.)*(v0*u+(v1-v0)*(u**3-.5*u**4))


def _rear_speed(frame):
    u=(float(frame)-15.)/20.;v0,v1=REAR_SPEED_ENDPOINTS_M_PER_S
    return v0+(v1-v0)*u*u*(3.-2.*u)


def _rotate_car(point,yaw):
    c,s=math.cos(yaw),math.sin(yaw)
    return (c*point[0]-s*point[1],s*point[0]+c*point[1],point[2])


def _physical_root(frame):
    relative_distance=_rear_distance(frame)-_rear_distance(28.)
    yaw=YAW_ANCHOR_28+REAR_CURVATURE_PER_M*relative_distance;k=REAR_CURVATURE_PER_M
    rear=(REAR_ANCHOR_28[0]+(math.cos(YAW_ANCHOR_28)-math.cos(yaw))/k,
          REAR_ANCHOR_28[1]+(math.sin(YAW_ANCHOR_28)-math.sin(yaw))/k,0.)
    offset=_rotate_car(REAR_CENTER_CAR,yaw)
    return tuple(a-b for a,b in zip(rear,offset)),yaw,rear


def _physical_wheels(frame):
    distance=_rear_distance(frame);k=REAR_CURVATURE_PER_M;records={}
    for name,pivot in WHEEL_PIVOTS.items():
        dx,dy=pivot[0]-REAR_CENTER_CAR[0],pivot[1]-REAR_CENTER_CAR[1]
        forward=1.-k*dx;lateral=-k*dy
        if name.startswith('front'):
            steer=math.atan2(lateral,forward);factor=math.hypot(forward,lateral)
        else:
            steer=0.;factor=forward
        if forward<=0:raise RuntimeError('S02 inner wheel path reversed')
        records[name]={'distance_m':distance*factor,'steer_rad':steer,
                       'speed_m_per_s':_rear_speed(frame)*factor,'pivot_car_m':pivot,
                       'rear_axle_constraint':'Rigid no-slip curve; original rear pivotY differs below0.1micrometre'}
    return records


def camera_pose(frame):
    if not 15<=float(frame)<=35:raise ValueError('Rear-lookout camera is scoped to F15--35')
    x,y,z,az,pitch=(_motion_sample(i,float(frame)) for i in range(5))
    forward=(math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch))
    return {'location':(x,y,z),'target':_add((x,y,z),_mul(forward,7.)),
            'lens':LENS,'roll':0.,'shift_x':0.,'shift_y':0.,'sensor_fit':'VERTICAL','sensor_height':36.,
            'focus':None,'status':MOTION_STATUS,'revision':MOTION_REVISION,'absolute_frame':float(frame),
            'static_F28_construction_camera_preserved':True}


def vehicle_pose(frame):
    if not 15<=float(frame)<=35:raise ValueError('Rear-lookout vehicle is scoped to F15--35')
    position,yaw,rear=_physical_root(float(frame));wheels=_physical_wheels(float(frame));distance=_rear_distance(frame)
    steer=(wheels['front_left']['steer_rad']+wheels['front_right']['steer_rad'])/2.
    return {'location':position,'yaw':yaw,'wheel_spin':distance/.3208,'steer':steer,'distance_m':distance,
            'status':MOTION_STATUS,'revision':MOTION_REVISION,'rear_axle_position':rear,
            'rear_speed_m_per_s':_rear_speed(frame),'rear_path_curvature_per_m':REAR_CURVATURE_PER_M,
            'wheel_states':wheels,'per_wheel_application_required':True,
            'uncertainty':'Source wheel/rim and modified rear silhouette are not exact native-model landmarks; physical contact wins over unsupported sliding. Review all 21 frames.'}


def apply_s02_wheel_motion(vehicle,frame):
    """After build_vehicle: rigid native Ackermann steer and wheel distances.

    Only original wheel Euler spin/steer change. No camera, root, mesh,
    material, radius or pivot is edited. Root integrates this once at S02.
    """
    import bpy
    from mathutils import Vector
    from .vehicle import refresh_vehicle_diagnostics
    state=vehicle_pose(frame);root=vehicle['root']
    if vehicle.get('source_sha256')!=E46_SHA256 or root.get('vehicle_state')!='clean':
        raise RuntimeError('S02 wheel motion requires the locked clean E46')
    bpy.context.view_layer.update()
    if (root.matrix_world.translation-Vector(state['location'])).length>1.e-5:
        raise RuntimeError('Build the S02 car at its coupled physical root first')
    forward=(root.matrix_world.to_3x3()@Vector((0.,-1.,0.))).normalized()
    if (forward-Vector((math.sin(state['yaw']),-math.cos(state['yaw']),0.))).length>1.e-5:
        raise RuntimeError('Build the S02 car at its coupled physical yaw first')
    if set(vehicle['wheels'])!=set(WHEEL_PIVOTS):raise RuntimeError('Unexpected S02 native wheel set')
    inverse=root.matrix_world.inverted();records={}
    for name,assembly in vehicle['wheels'].items():
        spin,steer=assembly['spin'],assembly['steer'];radius=float(assembly['radius'])
        pivot=inverse@steer.matrix_world.translation
        if (pivot-Vector(WHEEL_PIVOTS[name])).length>1.e-4 or not .319<=radius<=.323:
            raise RuntimeError('S02 native wheel pivot/radius changed')
        row=state['wheel_states'][name];spin.rotation_mode='XYZ';steer.rotation_mode='XYZ'
        spin.rotation_euler.x=row['distance_m']/radius;steer.rotation_euler.z=row['steer_rad']
        records[name]={'native_spin_object':spin.name,'native_steer_object':steer.name,
                       'rolling_radius_m':radius,'distance_m':row['distance_m'],
                       'spin_rad':float(spin.rotation_euler.x),'steer_rad':row['steer_rad'],
                       'source_pivot_car_m':WHEEL_PIVOTS[name]}
    refresh_vehicle_diagnostics(vehicle)
    # Rotated object-bound-box corners are not actual tire contact geometry.
    # Use the retained native mesh vertices after rigid spin/steer instead.
    actual_min_z={}
    for name,assembly in vehicle['wheels'].items():
        mesh=assembly['spin'];matrix=inverse@mesh.matrix_world
        actual_min_z[name]=min(float((matrix@vertex.co).z) for vertex in mesh.data.vertices)
    proof={'schema':MOTION_REVISION,'frame_zero_based':frame,'status':MOTION_STATUS,
           'source_asset_sha256':E46_SHA256,'source_reference_sha256':REFERENCE_SHA256,
           'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           'root_pose':{'position':state['location'],'yaw_rad':state['yaw']},
           'rear_axle_position':state['rear_axle_position'],'rear_axle_distance_m':state['distance_m'],
           'rear_speed_m_per_s':state['rear_speed_m_per_s'],'rear_path_curvature_per_m':REAR_CURVATURE_PER_M,
           'wheel_assemblies':records,'source_mesh_uv_materials_pivots_preserved':True,
           'actual_native_wheel_min_z_car_m':actual_min_z,
           'grounding_limit':'Original discrete tire profile retained; native contact and 24FPS motion review required',
           'camera_and_background_not_modified_by_wheel_hook':True,'quality_pass':False}
    vehicle['diagnostics']['s02_physical_parking_motion']=proof
    root['vehicle_diagnostics_json']=json.dumps(vehicle['diagnostics'],sort_keys=True)
    root['s02_physical_parking_motion_json']=json.dumps(proof,sort_keys=True)
    bpy.context.scene['s02_physical_parking_motion_json']=json.dumps(proof,sort_keys=True)
    return proof


def _basis(frame=28.):
    pose=camera_pose(frame);origin=pose['location'];forward=_unit(_sub(pose['target'],origin))
    right=_unit(_cross(forward,(0,0,1)));up=_cross(right,forward)
    horizontal=_unit((forward[0],forward[1],0.))
    return origin,right,up,forward,horizontal


def project(point,frame=28.):
    origin,right,up,forward,_=_basis(frame);d=_sub(point,origin);depth=_dot(d,forward)
    if depth<=0:raise ValueError('S02 projection point is behind camera')
    f=1920.*LENS/36.
    return (540.+f*_dot(d,right)/depth,960.-f*_dot(d,up)/depth)


def _ray_at_depth(pixel,distance):
    origin,right,up,forward,horizontal=_basis();f=1920.*LENS/36.
    ray=_add(forward,_add(_mul(right,(pixel[0]-540.)/f),_mul(up,(960.-pixel[1])/f)))
    return _add(origin,_mul(ray,distance/_dot(ray,horizontal)))


def _local(x,d,z):
    origin,right,_,_,horizontal=_basis()
    return (origin[0]+right[0]*x+horizontal[0]*d,origin[1]+right[1]*x+horizontal[1]*d,z)


def _local_xy(point):
    origin,right,_,_,horizontal=_basis();d=_sub(point,origin)
    return _dot(d,right),_dot(d,horizontal)


def _lerp_profile(values,x):
    if x<=values[0][0]:return values[0][1]
    for (a,u),(b,v)in zip(values,values[1:]):
        if x<=b:return u+(v-u)*(x-a)/(b-a)
    return values[-1][1]


class _Mesh:
    """Full native closed exterior volumes without hundreds of operator calls."""
    def __init__(self,name,materials):self.name=name;self.materials=materials;self.v=[];self.f=[];self.mi=[]
    def face(self,points,material):
        n=len(self.v);self.v.extend(points);self.f.append(tuple(range(n,n+len(points))));self.mi.append(material)
    def box(self,center,size,material):
        x,d,z=center;a,b,c=(s/2 for s in size)
        pp=[_local(x+i*a,d+j*b,z+k*c)for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        n=len(self.v);self.v.extend(pp)
        for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:self.f.append(tuple(n+i for i in face));self.mi.append(material)
    def rod(self,a,b,radius,material,sides=8):
        axis=_unit(_sub(b,a));guide=(0,0,1) if abs(axis[2])<.9 else (1,0,0)
        right=_unit(_cross(axis,guide));up=_cross(axis,right);n=len(self.v)
        for p in (a,b):
            for i in range(sides):self.v.append(_add(p,_add(_mul(right,radius*math.cos(2*math.pi*i/sides)),_mul(up,radius*math.sin(2*math.pi*i/sides)))))
        self.f.append(tuple(n+i for i in reversed(range(sides))));self.mi.append(material)
        self.f.append(tuple(n+sides+i for i in range(sides)));self.mi.append(material)
        for i in range(sides):self.f.append((n+i,n+(i+1)%sides,n+sides+(i+1)%sides,n+sides+i));self.mi.append(material)
    def finish(self):
        import bpy
        mesh=bpy.data.meshes.new(self.name+' mesh');mesh.from_pydata(self.v,[],self.f);mesh.update()
        for mat in self.materials:mesh.materials.append(mat)
        for poly,index in zip(mesh.polygons,self.mi):poly.material_index=index
        ob=bpy.data.objects.new(PREFIX+self.name,mesh);bpy.context.scene.collection.objects.link(ob)
        ob['scope']='V01_S02_ONLY';ob['fixed_world_layout_sha256']=LAYOUT_SHA256
        ob['source']='Native full-3D observed exterior, no reference texture';return ob


def _terrain_material(common):
    material=common.mat(PREFIX+'rugged dry soil',(.045,.024,.009),.96)
    n,l=material.node_tree.nodes,material.node_tree.links;p=n.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value=.13
    geo=n.new('ShaderNodeNewGeometry');broad=n.new('ShaderNodeTexNoise');fine=n.new('ShaderNodeTexNoise');gravel=n.new('ShaderNodeTexNoise')
    for noise,scale,detail in [(broad,.027,3.2),(fine,.23,3.),(gravel,2.2,2.)]:
        noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=detail;noise.inputs['Roughness'].default_value=.68
        l.new(geo.outputs['Position'],noise.inputs['Vector'])
    mix=n.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.24;l.new(broad.outputs['Fac'],mix.inputs[1]);l.new(fine.outputs['Fac'],mix.inputs[2])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(.016,.008,.003,1)
    ramp.color_ramp.elements[1].position=.79;ramp.color_ramp.elements[1].color=(.105,.057,.019,1)
    mid=ramp.color_ramp.elements.new(.54);mid.color=(.045,.023,.0075,1)
    l.new(mix.outputs[0],ramp.inputs[0])
    attr=n.new('ShaderNodeAttribute');attr.attribute_name='s02_exposed_gully'
    tint=n.new('ShaderNodeMixRGB');tint.blend_type='MIX';tint.inputs[2].default_value=(.16,.088,.031,1)
    l.new(attr.outputs['Fac'],tint.inputs[0]);l.new(ramp.outputs['Color'],tint.inputs[1]);l.new(tint.outputs[0],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.07
    l.new(gravel.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    return material


def _ridge_profile():
    return [(_local_xy(_ray_at_depth(pixel,900.))[0],_ray_at_depth(pixel,900.)[2]) for pixel in RIDGE_PIXELS]


def _terrain_height_tone(x,d,profile=None):
    profile=_ridge_profile() if profile is None else profile
    shape=[(75.,0.),(220.,.025),(360.,.15),(520.,.34),(700.,.67),(900.,1.),(1150.,.67),(1400.,.20),(1700.,0.)]
    factor=_lerp_profile(shape,d)
    envelope=math.sin(math.pi*max(0.,min(1.,(d-75.)/825.)))**2 if d<=900 else 0.
    summit=_lerp_profile(profile,x);base=-.04*max(0.,d-75.)
    height=base+factor*(summit+.04*(900.-75.));valley=0.;tint=0.
    for center,width,amplitude,lean in [(-110.,26.,37.,-.18),(-52.,15.,27.,.06),(95.,34.,25.,.10),(245.,20.,22.,-.17),(-280.,28.,25.,.13)]:
        path=center+lean*(d-900.)+8.*math.sin(d*.009+center*.03)
        q=math.exp(-((x-path)/width)**2);valley+=amplitude*q;tint=max(tint,q*.72)
    height-=envelope*valley
    height+=envelope*(.7*math.sin(x*.173+d*.119)+.4*math.sin(x*.31-d*.071))
    return height,tint*math.sqrt(envelope)


def _ridge(common):
    profile=_ridge_profile()
    # Exact profile columns and an exact900m crest row keep the silhouette pins.
    xs=sorted(set([profile[0][0]+(profile[-1][0]-profile[0][0])*i/240 for i in range(241)]+[x for x,z in profile]))
    ds=sorted(set([75.+(1700.-75.)*i/100 for i in range(101)]+[900.]))
    mesh=_Mesh('rugged hill with physical gullies',[_terrain_material(common)]);tones=[]
    for d in ds:
        for x in xs:
            height,tint=_terrain_height_tone(x,d,profile)
            mesh.v.append(_local(x,d,height));tones.append(tint)
    nx=len(xs)
    for j in range(len(ds)-1):
        for i in range(nx-1):
            k=j*nx+i;mesh.f.append((k,k+1,k+1+nx,k+nx));mesh.mi.append(0)
    ob=mesh.finish()
    for p in ob.data.polygons:p.use_smooth=True
    attribute=ob.data.attributes.new(name='s02_exposed_gully',type='FLOAT',domain='POINT')
    for entry,value in zip(attribute.data,tones):entry.value=value
    proof=[{'pixel_observed':list(pixel),'world_m':list(_ray_at_depth(pixel,900.)),'projection_px':list(project(_ray_at_depth(pixel,900.)))}for pixel in RIDGE_PIXELS]
    return {'object_id':ob.name,'vertices':len(mesh.v),'faces':len(mesh.f),'crest_horizontal_distance_m':900.,'silhouette_pins':proof,
            'coordinate_scale':'World metres; soil.027/m,gravel.23/m,small relief2.2/m',
            'real_gully_max_depths_m':[37,27,25,22,25],'observed':'Rugged brown hill and gold exposed gullies; exact unseen erosion/depth inferred'}


def _ground_and_buildings(common,paving):
    white=common.mat(PREFIX+'weathered cream plaster',(.55,.49,.36),.93)
    pale=common.mat(PREFIX+'light shop plaster',(.64,.60,.49),.9)
    road=common.mat(PREFIX+'dark cross street',(.058,.046,.031),.90)
    soil=common.mat(PREFIX+'dry verge',(.11,.080,.035),.98)
    curb=common.mat(PREFIX+'worn yellow curb',(.48,.28,.025),.88)
    black=common.mat(PREFIX+'dark recess and iron',(.018,.014,.009),.78,.08)
    roof=common.mat(PREFIX+'aged flat roofs',(.14,.12,.085),.93)
    grass=common.mat(PREFIX+'sparse dry green strip',(.10,.115,.040),.98)
    material=[paving,white,pale,road,soil,curb,black,roof,grass]
    mesh=_Mesh('parking road and grounded commercial exteriors',material);supports=[]
    # Retain the car's Z0 floor and actual existing near-ground material.
    mesh.box((-20.,-14.,-.09),(60.,100.,.16),0)
    mesh.box((-24.,43.,-.09),(72.,14.,.16),3)
    mesh.box((-40.,89.,-.10),(90.,78.,.18),4)
    # Right raised sidewalk and low perimeter wall, observed next to the tall post.
    mesh.box((4.45,16.,.065),(1.7,75.,.15),8)
    mesh.box((3.62,16.,.045),(.22,75.,.11),1)
    mesh.box((5.28,23.,.39),(.22,86.,.80),1)
    for d in [(-20.+i*1.1)for i in range(66)]:mesh.box((3.48,d,.035),(.30,.74,.09),5)
    # Left raised narrow traffic island visible in front of the shop.
    mesh.box((-15.8,18.5,.06),(21.2,.50,.14),1)
    for i in range(17):mesh.box((-25.8+i*1.2,18.17,-.003),(.11,1.7,.012),5)
    # Cross-street curb and connected fence footer keep far buildings grounded.
    mesh.box((-23.,49.85,.10),(58.,.32,.22),1)
    shop_top=_ray_at_depth((148,691),SHOP_DISTANCE);xr,_=_local_xy(shop_top)
    shop_width=16.2;xc=xr-shop_width/2;top=shop_top[2];body_top=top-3.7
    mesh.box((xc,SHOP_DISTANCE+4.,.035),(shop_width+1.,8.8,.23),1)
    mesh.box((xc,SHOP_DISTANCE+4.,(.15+body_top)/2),(shop_width,8.,body_top-.15),2)
    mesh.box((xc,SHOP_DISTANCE+4.,body_top+.12),(shop_width+.35,8.4,.24),7)
    # Side returns, real recessed front openings, roof lip. No unseen interior.
    for offset,width in [(-5.6,1.15),(-1.9,1.55),(2.8,1.1)]:
        mesh.box((xc+offset,SHOP_DISTANCE-.018,1.55),(width,.045,2.75),6)
        mesh.box((xc+offset,SHOP_DISTANCE-.065,.18),(width+.18,.12,.20),1)
    mesh.box((xc+1.7,SHOP_DISTANCE-.03,body_top-1.45),(.78,.06,.55),6)
    # Actual cropped CAR ACCESSORIES board on the roof; letters are native curves.
    board_height=top-body_top-.32
    mesh.box((xc,SHOP_DISTANCE-.16,body_top+.32+board_height/2),(shop_width,.20,board_height),2)
    mesh.box((xc,SHOP_DISTANCE-.29,body_top+.22),(shop_width+.08,.26,.18),6)
    supports.append({'id':'auto_accessory_shop','base_z':.15,'footing_top_z':.15,'roof_z':body_top+.24,'distance_m':SHOP_DISTANCE,'right_edge_world_m':_local(xr,SHOP_DISTANCE,.15)})
    # The low cream enclosure/building immediately to the sign's right.
    mesh.box((-16.6,53.,.75),(19.7,.32,1.50),1)
    mesh.box((-15.4,60.5,1.65),(13.4,9.,3.30),1)
    mesh.box((-15.4,60.5,3.38),(13.8,9.4,.16),7)
    for x in (-20.,-16.9,-13.2,-10.6):mesh.box((x,55.97,1.42),(1.1,.06,2.15),6)
    supports.append({'id':'low_cream_enclosure','base_z':0.,'ground_z':0.,'roof_z':3.46,'distance_m':60.5})
    # Low city visible beyond the parking-right wall; each mass has real returns,
    # coherent roof/door/window detail and its own continuous support apron.
    for idx,(x,d,w,depth,h)in enumerate([(12.8,58.,9.1,6.5,4.0),(22.5,83.,12.8,8.0,5.0),(33.,110.,14.5,11.,7.3),(53.,138.,17.,11.,6.0),(-1.5,104.,11.,8.,3.4)]):
        floor=-.025*max(0.,d-75.) if x>5.3 else 0.
        mesh.box((x,d,floor-.10),(w+4,depth+4,.20),4)
        mesh.box((x,d,floor+h/2),(w,depth,h),2 if idx in (0,2) else 1)
        mesh.box((x,d,floor+h+.12),(w+.24,depth+.24,.24),7)
        for k in range(max(2,int(w/2))):
            xx=x-w/2+1.+k*(w-2)/max(1,int(w/2)-1)
            for z in ([1.35] if h<4.5 else [1.35,h-1.1]):mesh.box((xx,d-depth/2-.025,floor+z),(.75,.045,1.10),6)
        supports.append({'id':'lower_city_%d'%idx,'base_z':floor,'ground_z':floor,'roof_z':floor+h+.24,'distance_m':d})
    # A connected lower terrain under the city volumes, no isolated floating pads.
    for a,b in [(75.,100.),(100.,130.),(130.,180.)]:
        mesh.face([_local(x,d,-.025*max(0.,d-75.))for x,d in [(5.6,a),(115,a),(115,b),(5.6,b)]],4)
    ob=mesh.finish()
    # Sign lettering is attached to the real vertical sign, not a camera plane.
    red=common.mat(PREFIX+'old sign red lettering',(.23,.037,.014),.90)
    charcoal=common.mat(PREFIX+'sign dark small lettering',(.020,.015,.009),.92)
    _,right,_,_,horizontal=_basis()
    from mathutils import Matrix
    # Local X along the facade, local Y up, local Z facing the camera.
    rot=Matrix(((right[0],0.,-horizontal[0]),(right[1],0.,-horizontal[1]),(0.,1.,0.))).to_quaternion()
    for label,value,z,size,mat in [('headline','CAR ACCESSORIES',top-.83,1.37,red),('offer','$9.99',body_top+1.03,1.04,charcoal)]:
        text=common.text3d(PREFIX+'shop sign '+label,value,_local(xc,SHOP_DISTANCE-.273,z),size,mat)
        text.rotation_mode='QUATERNION';text.rotation_quaternion=rot;text['scope']='V01_S02_ONLY'
    return {'object_id':ob.name,'supports':supports,'shop_sign_right_top_reference_px':[148,691],
            'shop_sign_right_top_native_px':project(shop_top),'sign_transcription':'CAR ACCESSORIES observed;9.99 likely but ambiguous lower microtext is omitted instead of invented',
            'paving_material_reused':paving.name,'near_ground_top_z':-.01,
            'right_sidewalk_z':.14,'right_post_ground_z':POLE_BASE[2]},material


def _fence_and_poles(common,materials):
    mesh=_Mesh('grounded fence poles and skyline masts',materials)
    # Left source picket fence; a true volume, each picket sits on the footer.
    for i in range(139):
        x=-40.+i*.24
        mesh.rod(_local(x,49.80,.21),_local(x,49.80,3.15),.028,6,6)
    for z in (.64,2.60):mesh.rod(_local(-40.,49.8,z),_local(-6.88,49.8,z),.037,6,8)
    for x in (-40.,-33.,-26.,-19.,-12.,-6.9):mesh.box((x,49.8,1.75),(.13,.13,3.08),6)
    # This exact post is the grounded parallax constraint; no moving background.
    mesh.rod(POLE_BASE,POLE_TOP,.067,6,4)
    mesh.rod(_add(POLE_TOP,(.01,0,-.13)),_add(POLE_TOP,(.10,.01,-.15)),.009,6,6)
    # Two farther simple posts/frame rails seen over the car roof.
    for d,h in [(15.8,3.4),(31.,3.0)]:
        mesh.rod(_local(4.15,d,.14),_local(4.15,d,h),.055,6,6)
    mesh.rod(_local(4.15,15.8,2.1),_local(4.15,31.,2.1),.025,6,6)
    for x in (-6.3,-18.,-28.):
        mesh.rod(_local(x,50.1,.21),_local(x,50.1,4.6),.045,6,6)
    # Distant thin radio arrays: real braced rods, grounded on the ridge.
    for idx,(px,py,distance,height)in enumerate([(610,647,900.,66.),(650,672,920.,48.),(1035,721,1100.,59.)]):
        top=_ray_at_depth((px,py),distance);x,_=_local_xy(top)
        terrain_z,_=_terrain_height_tone(x,distance)
        base=(top[0],top[1],terrain_z-.15)
        # The hidden rod foot embeds15cm into the actual native terrain; the
        # observed top is retained without inventing a floating support.
        mesh.rod(base,top,.25,6,6)
        for t in (.2,.4,.6,.8):
            p=_add(base,(0,0,height*t));mesh.rod(_add(p,(-1.2,0,0)),_add(p,(1.2,0,0)),.10,6,6)
    ob=mesh.finish()
    return {'object_id':ob.name,'near_post':{'base_m':POLE_BASE,'top_m':POLE_TOP,'height_m':POLE_TOP[2]-POLE_BASE[2],
             'ground_error_m':0.,'reference_base_px':[1000,990],'native_base_px':project(POLE_BASE),
             'reference_top_px':[1030,646],'native_top_px':project(POLE_TOP),
             'lean_m':math.hypot(POLE_TOP[0]-POLE_BASE[0],POLE_TOP[1]-POLE_BASE[1])},
            'fence_pickets':139,'fence_footing_top_z':.21,'fence_picket_base_z':.21}


def _vegetation(common):
    import bpy
    from mathutils import Vector
    records=[]
    for name,pixel,distance,base_z,yaw in [('left crown behind sign',(38,602),64.,0.,.55),('left cropped crown',(-90,640),61.,0.,1.84),('low foliage beside shop',(385,786),70.,0.,2.61)]:
        top=_ray_at_depth(pixel,distance);height=top[2]-base_z
        if height<=0:raise RuntimeError('S02 foliage top is below its ground')
        root,objects=common.import_asset('plane-tree',(top[0],top[1],base_z),height=height,yaw=yaw,name=PREFIX+name)
        root.hide_render=False
        for obj in objects:obj.hide_render=False
        common.foliage_materials(objects);root['scope']='V01_S02_ONLY'
        bpy.context.view_layer.update()
        points=[obj.matrix_world@Vector(c)for obj in objects if obj.type=='MESH'for c in obj.bound_box]
        minz=min(p.z for p in points);maxz=max(p.z for p in points)
        if abs(minz-base_z)>.002:raise RuntimeError('S02 imported vegetation is not on its declared ground')
        records.append({'root':root.name,'asset_id':'plane-tree','asset_sha256':next((ob.get('asset_sha256')for ob in objects if ob.get('asset_sha256')),None),
            'base_world_m':list(root.location),'height_m':height,'native_min_z':minz,'native_max_z':maxz,
            'ground_z':base_z,'reference_top_px':pixel,'numeric_top_px':project(top),'no_source_mesh_deformation':True})
    return records


def _snapshot_guard(bpy,camera):
    bpy.context.view_layer.update()
    transforms={obj.name:tuple(v for row in obj.matrix_world for v in row)for obj in bpy.context.scene.objects}
    lights={obj.name:(obj.data.energy,tuple(obj.data.color),obj.data.type)for obj in bpy.context.scene.objects if obj.type=='LIGHT'}
    camera_state=(tuple(camera.location),tuple(camera.rotation_euler),tuple(camera.rotation_quaternion),tuple(camera.scale),camera.data.lens,camera.data.shift_x,camera.data.shift_y,camera.data.sensor_fit,camera.data.sensor_height)
    world=bpy.context.scene.world
    world_state=(world.name if world else None,tuple((node.name,node.bl_idname)for node in world.node_tree.nodes)if world and world.use_nodes else None)
    return transforms,lights,camera_state,world_state


def build_s02_background(frame,camera):
    """One world-fixed context; run after common.lookout and the real camera."""
    import bpy
    from . import common
    if not 15<=float(frame)<=35:return {'applied':False,'frame':frame,'scope':'V01_S02_ONLY'}
    if any(obj.name.startswith(PREFIX)for obj in bpy.context.scene.objects):raise RuntimeError('S02 fixed context was applied twice')
    before=_snapshot_guard(bpy,camera);paving_obj=bpy.data.objects.get('V01 continuous paved ground')
    if paving_obj is None or not paving_obj.data.materials:raise RuntimeError('S02 requires the original lookout ground material')
    paving=paving_obj.data.materials[0];hidden=[]
    old_assets={'office-tower','plane-tree','nature-palm-kit','utility-pole','roadside-motel'}
    for obj in list(bpy.context.scene.objects):
        old_context=obj.name.startswith('S02 context ')
        generic=obj.name.startswith(('Observed distant hillside','Fence post','Fence rail'))
        if old_context or generic or obj.get('asset_id')in old_assets or obj==paving_obj:
            obj.hide_render=True;hidden.append(obj.name)
            if old_context:
                for child in obj.children_recursive:child.hide_render=True;hidden.append(child.name)
    terrain=_ridge(common);ground,materials=_ground_and_buildings(common,paving)
    fences=_fence_and_poles(common,materials);plants=_vegetation(common)
    bpy.context.view_layer.update();after=_snapshot_guard(bpy,camera)
    if before[1:]!=after[1:]:raise RuntimeError('S02 context changed a physical light, camera, or world')
    for name,transform in before[0].items():
        if name not in after[0]or after[0][name]!=transform:raise RuntimeError('S02 context changed an existing object transform: '+name)
    result={'applied':True,'frame':int(frame),'revision':REVISION,'status':STATUS,'reference_sha256':REFERENCE_SHA256,
      'layout_sha256':LAYOUT_SHA256,'same_geometry_every_frame':True,'frame_independent':True,
      'camera_pose':camera_pose(frame),'vehicle_pose':vehicle_pose(frame),'terrain':terrain,'ground_architecture':ground,
      'fences_and_posts':fences,'vegetation':plants,'hidden_old_objects':sorted(set(hidden)),
      'new_objects':sorted(obj.name for obj in bpy.context.scene.objects if obj.name not in before[0]),
      'guards':{'existing_transforms_unchanged':True,'camera_unchanged_by_background':True,'physical_lights_unchanged':True,'world_shader_not_edited':True,
                'near_ground_material_reused':True,'near_post_grounded':True,'every_imported_tree_grounded':True},
      'uncertainties':['Known original-model rear tyre/plate silhouette residuals remain; no geometry warp.',
          'R12 physical parking arc and joint camera require all21native frames at24FPS; no quality pass from numeric zero-slip.',
          'Hill depth/hidden slopes, far building dimensions and minor sign text are inferred from observed exterior projections.',
          'Physical sky/light preserved as required; any remaining S02 sky-color mismatch is not addressed by this context helper.'],
      'local_blender_execution':False,'reference_pixels_as_texture':False,'quality_pass':False}
    bpy.context.scene['s02_rear_lookout_diagnostics_json']=json.dumps(result,sort_keys=True)
    return result
