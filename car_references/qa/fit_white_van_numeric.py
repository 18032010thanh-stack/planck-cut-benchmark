"""Numerical projection only; does not import or execute Blender.

Decode verified Tevy van geometry, evaluate frozen R05 cameras and fit the
same vehicle continuously across S22/S23. Source frame observations are
manual native-pixel landmarks with explicit occlusion weights.
"""
from pathlib import Path
import json,struct,math,sys
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
PRODUCTION=next(q for p in Path(__file__).resolve().parents for q in (p,p/'production')
                if (q/'car_references/assets/decoded/kei-van.glb').exists())
ROOT=PRODUCTION
ASSET=PRODUCTION/'car_references/assets/decoded/kei-van.glb'

def project_native(points,location,target,lens,size=(1080,1920)):
 location=np.asarray(location,float);forward=np.asarray(target,float)-location
 forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
 up=np.cross(right,forward);relative=np.asarray(points)-location;depth=relative@forward
 focal=size[1]*lens/36
 return np.column_stack((size[0]/2+(relative@right)/depth*focal,
                         size[1]/2-(relative@up)/depth*focal))

def load_points(path):
 data=path.read_bytes();jl=struct.unpack_from('<I',data,12)[0];j=json.loads(data[20:20+jl]);blob=data[28+jl:]
 components={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
 sizes={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
 def acc(index):
  a=j['accessors'][index];v=j['bufferViews'][a['bufferView']];dt=components[a['componentType']];n=sizes[a['type']]
  points=np.ndarray((a['count'],n),dt,buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',np.dtype(dt).itemsize*n),np.dtype(dt).itemsize)).astype(float)
  if a.get('normalized') and a['componentType']!=5126:
   points/=np.iinfo(dt).max
   if np.issubdtype(dt,np.signedinteger):points=np.maximum(points,-1)
  return points
 parts={}
 def visit(index,parent):
  node=j['nodes'][index];m=np.eye(4)
  if 'matrix'in node:m=np.array(node['matrix']).reshape((4,4)).T
  else:
   if 'rotation'in node:m[:3,:3]=Rotation.from_quat(node['rotation']).as_matrix()
   m[:3,:3]=m[:3,:3]@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0])
  world=parent@m
  if 'mesh'in node:
   pp=[]
   for prim in j['meshes'][node['mesh']]['primitives']:
    v=acc(prim['attributes']['POSITION']);v=(world[:3,:3]@v.T).T+world[:3,3];pp.append(v)
   v=np.concatenate(pp);parts[node.get('name',str(index))]=np.column_stack([v[:,0],-v[:,2],v[:,1]])
  for c in node.get('children',[]):visit(c,world)
 for index in j['scenes'][j.get('scene',0)]['nodes']:visit(index,np.eye(4))
 points=np.concatenate(list(parts.values()));lo=points.min(0);hi=points.max(0);origin=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])
 parts={k:(v-origin)*[1.04,1.18,.98] for k,v in parts.items()}
 points=np.concatenate([v for k,v in parts.items() if k!='roof_rack'])
 return points,parts
VAN,VAN_PARTS=load_points(ASSET)

def clamp(x):return min(1,max(0,x))
def ease(x):
 x=clamp(x);return x*x*(3-2*x)

def r05_camera(frame):
 if frame<500:
  moving=ease((frame-490)/9)
  return np.array([3.35,-.04-.34*moving,1.25]),np.array([.1,-.12-.34*moving,1.02]),44,0.
 delta=(frame-515)/33
 loc=np.array([2.65,3.45-1.1*delta,2.30]);h=math.hypot(6.85,17.45)
 heading=math.atan2(-17.45,-6.85)+.0646*delta;pitch=math.atan2(-1.2,h)+.0475*delta
 return loc,loc+[h*math.cos(heading),h*math.sin(heading),h*math.tan(pitch)],32,0.

def cam_from_parameters(v,frame):
 x,y,z,heading,pitch,lens,shift=v
 moving=ease((frame-490)/9)
 loc=np.array([x,y-.34*moving,z]);target=loc+3*np.array([math.cos(heading),math.sin(heading),math.tan(pitch)])
 return loc,target,lens,shift

def project(points,camera):
 loc,target,lens,shift=camera;return project_native(points,loc,target,lens)+[0,1920*shift]

def bbox(points,camera):
 p=project(points,camera);return np.r_[p.min(0),p.max(0)]

def transformed(position,yaw=0):
 c,s=math.cos(yaw),math.sin(yaw);rot=np.array([[c,-s,0],[s,c,0],[0,0,1]])
 return VAN@rot.T+position

# Entire van is clear in these S23 frames. F522 lower/left outline is hidden
# by the SUV and excluded from the fit.
OBS_S23={500:[414,830,574,938],508:[335,846,478,940],515:[285,856,410,945],530:[204,894,309,968],533:[195,902,292,972]}
OBS_S22={475:([654,578,1095,799],[.35,1,0,0]),479:([294,578,733,799],[1,1,1,0]),483:([-72,575,369,815],[0,1,1,1])}


# Near-door correspondences. A-roof is a low-confidence source/model match;
# handle, B-pillar sill and lower door are the primary held image landmarks.
CAR_POINTS=np.array([[.84664,.28578,.81915],[.54703,.55544,1.30126],[.75355,.45566,.93069],[.504116,-.226783,1.280058],[.79,.36,.15]])
CAR_PIXELS=np.array([[885,1286],[1025,790],[978,1160],[390,750],[900,1780]])
CAR_WEIGHTS=np.array([.9,.55,.9,.4,.7])[:,None]
VAN_LANE_X=-8.3

def fit_s22_camera():
 def error(v):
  e=[]
  for f,(bb,w) in OBS_S22.items():
   points=transformed([VAN_LANE_X,v[7]+v[8]*(f-475),0])
   e.extend((bbox(points,cam_from_parameters(v[:7],f))-bb)*w)
  e.extend(((project(CAR_POINTS,cam_from_parameters(v[:7],483))-CAR_PIXELS)*CAR_WEIGHTS).ravel())
  e.extend([(v[1]+.04)*12,(v[3]-math.pi)*80,v[6]*12])
  return np.array(e)
 r=least_squares(error,[2.1,0,1.5,math.pi+.03,-.13,23,-.07,3.,-.85],
  bounds=([1.75,-1,.9,math.pi-.18,-.55,16,-.25,-2,-1.6],
          [3.5,1,2.3,math.pi+.18,.1,45,.25,6,-.3]),max_nfev=1300)
 return r,np.sqrt(np.mean(error(r.x)**2))

def fit_s23_y(frame,observed):
 def error(q):return (bbox(transformed([VAN_LANE_X,float(q[0]),0]),r05_camera(frame))-observed)*[1,.8,1,.8]
 r=least_squares(error,[-25-(frame-500)*.8],bounds=([-100],[-10]))
 return float(r.x[0])

def main():
 import ast,hashlib
 from scipy.optimize import brentq
 r,rms=fit_s22_camera();v=r.x
 keys=[(f,(v[7]+v[8]*(f-475),)) for f in (475,479,483)]
 # Reference van is fully off the left edge by487. Solve that visible
 # bound rather than inventing an arbitrary discontinuity before the cut.
 exit_y=brentq(lambda y:bbox(transformed([VAN_LANE_X,y,0]),cam_from_parameters(v[:7],487))[2]+2,-9,-5)
 keys.append((487,(exit_y,)))
 for f,observed in OBS_S23.items():keys.append((f,(fit_s23_y(f,observed),)))
 source=PRODUCTION/'car_references/video01/location_city.py'
 tree=ast.parse(source.read_text());function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='sample_street_motion')
 namespace={};exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),namespace)
 sample=namespace['sample_street_motion']
 points=[]
 for f in range(475,534):
  y=sample(keys,f)[0];camera=cam_from_parameters(v[:7],f) if f<500 else r05_camera(f)
  pred=bbox(transformed([VAN_LANE_X,y,0]),camera)
  record={'frame':f,'position':[VAN_LANE_X,y,0],'yaw_radians':0,'projected_full_bbox':pred.tolist()}
  if f in OBS_S23:record['observed_bbox']=OBS_S23[f]
  elif f in OBS_S22:record['observed_bbox']=OBS_S22[f][0];record['observed_bbox_weights']=OBS_S22[f][1]
  points.append(record)
 velocity=[abs(sample(keys,f+.01)[0]-sample(keys,f-.01)[0])/.02*24 for f in np.linspace(475.01,532.99,600)]
 loc,tar,lens,shift=cam_from_parameters(v[:7],483)
 result={
  'video_id':'VIDEO_01','scope':'S22_camera_and_continuous_white_van_track_only',
  'status':'NUMERICAL_CANDIDATE_PENDING_NATIVE_GITHUB_QA','quality_pass':False,
  'frozen_R05_source_commit':'1ebc4badcd81b0b4366c2b117ac2fb22b752d05f',
  'reference_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
  'observations':{'frames':[475,479,483,487,491,495,499,500,508,515,522,530,533],
   'heading':'Same boxy windowed van: front points image-left inS22; rear faces viewer while receding inS23. Native source front=-Y confirmed by windshield versus rear-glass geometry.',
   'occlusions':'S22 lower outline partly behind red E46, frame475 rear outside image, frame483 front cropped; frame522 van partly hidden by SUV and excluded from fit.',
   'ground':'Visible tires remain on road. No adjacent-frame evidence supports invented road grade or van Z elevation.',
   'fixed_camera_problem':'R05S22 horizon~794 places source roof~578 and actual tire bottom~815 in a geometrically inconsistent near-horizon silhouette at model height. Current van rendered roof~709 and bottom~975.'},
  'asset':{'path':str(ASSET.relative_to(ROOT)),'sha256':hashlib.sha256(ASSET.read_bytes()).hexdigest(),
   'native_visible_bounds_after_existing_scale':{'minimum':VAN.min(0).tolist(),'maximum':VAN.max(0).tolist()},
   'scale_unchanged':[1.04,1.18,.98],'roof_rack_hidden':True,'vertices':len(VAN)},
  'recommended_minimum_change':{
   'S22_camera':{'location':loc.tolist(),'target':tar.tolist(),'lens_mm':lens,'shift_y':shift,
                'sensor_fit':'VERTICAL','sensor_height_mm':36,'roll':0,
                'late_tracking':'Both camera and target retain -.34*ease((frame-490)/9) inworldY'},
   'van_lane_x':VAN_LANE_X,'van_z':0,'van_yaw':0,'van_y_keys':[[f,xyz[0]] for f,xyz in keys],
   'interpolation':'Existing shape-preserving sample_street_motion at absolute frame; one curve across499/500',
   'wheel_spin':'Travel distance (Y475-Yframe)/.285; existing wheel axis convention',
   'S23_camera_and_hero_car_unchanged':True,
   'road_lane_check':{'current_double_yellow_far_edge_x':-7.10,'van_max_world_x':VAN_LANE_X+float(VAN[:,0].max()),
                      'entire_vehicle_stays_on_far_side_of_marking':True}},
  'projection_evidence':{'S22_weighted_fit_RMS_pixels':rms,
   'car_reference_points':CAR_PIXELS.tolist(),
   'car_current_R05_pixels':project(CAR_POINTS,r05_camera(483)).tolist(),
   'car_recommended_pixels':project(CAR_POINTS,cam_from_parameters(v[:7],483)).tolist(),
   'car_point_roles':['handle','B_pillar_top','B_pillar_sill','A_roof_low_confidence','lower_door'],
   'all_frame_projections':points},
  'continuity':{'position_499':[VAN_LANE_X,sample(keys,499)[0],0],'position_500':[VAN_LANE_X,sample(keys,500)[0],0],
   'cut_has_no_special_transform_or_teleport':True,'reference_hidden_interval':[488,499],
   'maximum_inferred_speed_m_per_second':max(velocity),
   'speed_status':'Numerically continuous authored interpolation. Unseen acceleration is not observed or physically validated.'},
  'remaining_risks':[
   'A-roof source/model correspondence retains55px residual; primary handle/sill/lower-door pins have~9–19px residual. Actual silhouette/occlusion must be checked.',
   'FrozenS23camera plus this source-model shape retains late projected van width60px versus source~97px at533. This is a recorded camera/source-model residual, not an accepted match.',
   'Matching both shot timings without a teleport requires acceleration while van is off-screen488–499; direct interpolation is inferred, not a claim about author physics.',
   'ChangedS22camera changes environment perspective; native frame483 must verify pink facade, palms, window trim, road and the future occupant envelope.'
  ],
  'validation':'No Blender executed; verified GLB vertex projection only. No PASS or similarity percentage.'}
 output=Path(__file__).with_name('WHITE_VAN_JOINT_FIT.json');output.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'output':str(output),'camera':result['recommended_minimum_change']['S22_camera'],'van_y_keys':result['recommended_minimum_change']['van_y_keys'],'max_speed':max(velocity)},indent=2))

if __name__=='__main__':main()
