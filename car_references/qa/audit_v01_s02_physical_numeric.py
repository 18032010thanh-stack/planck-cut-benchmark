"""Independent native-geometry/kinematics check; no Blender render."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
MODULE=ROOT/'car_references/video01/location_rear_lookout.py'
spec=importlib.util.spec_from_file_location('s02_physical',MODULE);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
SOURCE=ROOT/'car_references/qa/V01_R12_S02_PHYSICAL_FIT_INPUT.json'
ASSET=ROOT/'car_references/assets/road-bmw-m3-e46.glb'


def rotate_z(points,angle):
    c,s=math.cos(angle),math.sin(angle)
    return np.asarray(points)@np.array([[c,s,0],[-s,c,0],[0,0,1]])


def rotate_x(points,angle):
    c,s=math.cos(angle),math.sin(angle)
    return np.asarray(points)@np.array([[1,0,0],[0,c,s],[0,-s,c]])


def native_parts():
    data=ASSET.read_bytes()
    if hashlib.sha256(data).hexdigest()!=M.E46_SHA256:raise RuntimeError('E46 asset hash changed')
    size=struct.unpack_from('<I',data,12)[0];gltf=json.loads(data[20:20+size]);blob=data[28+size:];parts=[];radii={}
    names={'front-right':'front_left','front-left':'front_right','rear-right':'rear_left','rear-left':'rear_right'}
    def visit(index,parent,wheel=None,spin=False):
        node=gltf['nodes'][index];matrix=np.eye(4)
        if 'matrix'in node:matrix=np.array(node['matrix']).reshape(4,4).T
        else:
            x,y,z,w=node.get('rotation',[0,0,0,1]);matrix[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(node.get('scale',[1,1,1]));matrix[:3,3]=node.get('translation',[0,0,0])
        world=parent@matrix;name=node.get('name','')
        if name.endswith('-steer'):wheel=names[name[:-6]]
        if name.endswith('-spin'):
            spin=True;radii[wheel]=node['extras']['radiusMeters']
        if 'mesh'in node:
            for primitive in gltf['meshes'][node['mesh']]['primitives']:
                accessor=gltf['accessors'][primitive['attributes']['POSITION']];view=gltf['bufferViews'][accessor['bufferView']]
                xyz=np.ndarray((accessor['count'],3),dtype='<f4',buffer=blob,
                    offset=view.get('byteOffset',0)+accessor.get('byteOffset',0),strides=(view.get('byteStride',12),4))
                xyz=xyz@world[:3,:3].T+world[:3,3];xyz=xyz[:,[0,2,1]]*[1,-1,1]
                parts.append({'wheel':wheel,'spin':spin,'vertices':xyz,'material':gltf['materials'][primitive['material']]['name']})
        for child in node.get('children',[]):visit(child,world,wheel,spin)
    for node in gltf['scenes'][gltf.get('scene',0)]['nodes']:visit(node,np.eye(4))
    floor=-min(row['vertices'][:,2].min() for row in parts)
    for row in parts:row['vertices'][:,2]+=floor
    return parts,radii


def model_points(parts,radii,frame,revision):
    state=(M.vehicle_pose if revision=='physical' else M._r11_vehicle_pose)(frame);points=[];contact={}
    for row in parts:
        vertices=row['vertices'];wheel=row['wheel']
        if wheel:
            pivot=np.array(M.WHEEL_PIVOTS[wheel]);local=vertices-pivot
            motion=state.get('wheel_states',{}).get(wheel)
            spin=motion['distance_m']/radii[wheel] if motion else state['wheel_spin']
            steer=motion['steer_rad'] if motion else state['steer'] if wheel.startswith('front') else 0.
            if row['spin']:local=rotate_x(local,spin)
            vertices=rotate_z(local,steer)+pivot
            contact[wheel]=min(contact.get(wheel,float('inf')),float(vertices[:,2].min()))
        points.append(rotate_z(vertices,state['yaw'])+state['location'])
    return np.concatenate(points),contact


def project(points,frame,revision):
    camera=(M.camera_pose if revision=='physical' else M._r11_camera_pose)(frame)
    forward=np.array(camera['target'])-camera['location'];forward/=np.linalg.norm(forward);right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    delta=np.array(points)-camera['location'];depth=delta@forward;f=1920*M.LENS/36
    return np.c_[540+f*(delta@right)/depth,960-f*(delta@up)/depth]


def world_wheel(frame,name,revision):
    state=(M.vehicle_pose if revision=='physical' else M._r11_vehicle_pose)(frame)
    return rotate_z(M.WHEEL_PIVOTS[name],state['yaw'])+state['location']


def audit_kinematics():
    rows=[];slip={'r11':[],'physical':[]};rear_slip={'r11':[],'physical':[]};rolling=[];distances={name:[] for name in M.WHEEL_PIVOTS};contact_range=[]
    for frame in np.linspace(15.001,34.999,161):
        state=M.vehicle_pose(float(frame));epsilon=.0005
        for revision in ('r11','physical'):
            cur=(M.vehicle_pose if revision=='physical' else M._r11_vehicle_pose)(float(frame))
            for name in M.WHEEL_PIVOTS:
                velocity=(world_wheel(frame+epsilon,name,revision)-world_wheel(frame-epsilon,name,revision))/(2*epsilon)*24.
                steer=cur['wheel_states'][name]['steer_rad'] if revision=='physical' else cur['steer'] if name.startswith('front') else 0.
                local=rotate_z(velocity,-(cur['yaw']+steer));angle=math.degrees(math.atan2(local[0],-local[1]));slip[revision].append(angle)
                if name.startswith('rear'):rear_slip[revision].append(angle)
                if revision=='physical':
                    aa=M.vehicle_pose(frame-epsilon)['wheel_states'][name]['distance_m'];bb=M.vehicle_pose(frame+epsilon)['wheel_states'][name]['distance_m'];roll=(bb-aa)/(2*epsilon)*24.
                    rolling.append(abs(roll+local[1]));distances[name].append(cur['wheel_states'][name]['distance_m'])
        rows.append({'frame':float(frame),'rear_speed_m_per_s':state['rear_speed_m_per_s'],'root_z':state['location'][2],
            'rear_curvature_per_m':state['rear_path_curvature_per_m'],'steer_radians':{n:r['steer_rad'] for n,r in state['wheel_states'].items()}})
    return {'physical_max_absolute_wheel_slip_degrees':max(abs(x) for x in slip['physical']),
        'r11_wheel_slip_range_degrees':[min(slip['r11']),max(slip['r11'])],
        'r11_rear_wheel_slip_range_degrees':[min(rear_slip['r11']),max(rear_slip['r11'])],
        'physical_rear_wheel_max_absolute_slip_degrees':max(abs(x)for x in rear_slip['physical']),
        'maximum_rolling_vs_longitudinal_speed_error_m_per_s':max(rolling),
        'all_wheel_distances_strictly_increase':all(np.all(np.diff(a)>0) for a in distances.values()),
        'root_ground_z_range':[min(r['root_z'] for r in rows),max(r['root_z'] for r in rows)],
        'rear_speed_m_per_s_endpoints':list(M.REAR_SPEED_ENDPOINTS_M_PER_S),
        'rear_speed_monotone_decreasing':bool(np.all(np.diff([r['rear_speed_m_per_s']for r in rows])<0)),
        'front_steer_degrees':{n:math.degrees(r['steer_rad'])for n,r in M.vehicle_pose(24)['wheel_states'].items()},
        'rear_path_distance_m':M.vehicle_pose(35)['distance_m'],
        'peak_longitudinal_deceleration_m_per_s2':(M.REAR_SPEED_ENDPOINTS_M_PER_S[0]-M.REAR_SPEED_ENDPOINTS_M_PER_S[1])*1.5/(20/24)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args();source=json.loads(SOURCE.read_text());parts,radii=native_parts();rows=[];all_contacts=[]
    for frame,observed in source['source_car_observations'].items():
        frame=int(frame);row={'frame':frame,'time_seconds':frame/24,'observed_bbox':observed['bbox'],'variants':{}}
        for revision in ('r11','physical'):
            points,contacts=model_points(parts,radii,frame,revision);uv=project(points,frame,revision);bbox=np.r_[uv.min(0),uv.max(0)]
            model=(M.vehicle_pose if revision=='physical' else M._r11_vehicle_pose)(frame);landmarks={};errors=[]
            for name,pixel in observed.items():
                if name=='bbox':continue
                if name=='plate':point=np.array([0.,2.157,.754])
                else:
                    wheel='front_left' if name.startswith('front') else 'rear_left';point=np.array(M.WHEEL_PIVOTS[wheel])
                    if name.endswith('ground'):point[2]=0.
                    else:
                        steer=model['wheel_states'][wheel]['steer_rad'] if revision=='physical' else model['steer'] if wheel.startswith('front') else 0.
                        # Authored retained-wheel BBS cap front plane in vehicle.py.
                        # The native source hub median is .0994..0998m; the
                        # final native adaptation caps it at .1025m.
                        point+=rotate_z([.1025,0.,0.],steer)
                pp=project([rotate_z(point,model['yaw'])+model['location']],frame,revision)[0];errors.extend(pp-pixel)
                landmarks[name]={'predicted_pixel':pp.tolist(),'observed_pixel':pixel,'error_pixel':(pp-pixel).tolist()}
            context={};world_errors=[]
            for name,pixel in source['source_world_observations'][str(frame)].items():
                pp=project([source['world_landmarks'][name]],frame,revision)[0];world_errors.extend(pp-pixel);context[name]={'predicted_pixel':pp.tolist(),'observed_pixel':pixel,'error_pixel':(pp-pixel).tolist()}
            parking=project([[.44674757687040795,1.8738814269829909,-.008],[-1.9346200065630754,3.58092226790396,-.008]],frame,revision)
            yp=parking[0,1]+(1078-parking[0,0])/(parking[1,0]-parking[0,0])*(parking[1,1]-parking[0,1])
            row['variants'][revision]={'car_pose':{'position':model['location'],'yaw':model['yaw']},'bbox':bbox.tolist(),
                'bbox_coordinate_rms_px':float(np.sqrt(np.mean((bbox-observed['bbox'])**2))),
                'car_landmark_coordinate_rms_px':float(np.sqrt(np.mean(np.array(errors)**2))),
                'world_landmark_coordinate_rms_px':float(np.sqrt(np.mean(np.array(world_errors)**2))),
                'landmarks':landmarks,'world_landmarks':context,'parking_line_y_at_x1078':float(yp),'native_discrete_wheel_min_z_m':contacts}
            if revision=='physical':all_contacts.extend(contacts.values())
        rows.append(row)
    # All geometry builders use the same F28 calibration. Check their actual
    # pure placement outputs, not only a string/hash declaration.
    current=M.camera_pose
    probes=[((-400,740),900),((448,652),900),((148,691),M.SHOP_DISTANCE),((1030,646),7)]
    M.camera_pose=M._r11_camera_pose;old=[M._ray_at_depth(pixel,d)for pixel,d in probes];M.camera_pose=current
    new=[M._ray_at_depth(pixel,d)for pixel,d in probes]
    consistency=audit_kinematics();consistency.update({'static_background_placement_max_error_m':float(np.max(abs(np.array(old)-new))),
        'F28_location_target_and_lens_exactly_preserved':all(M.camera_pose(28)[k]==M._r11_camera_pose(28)[k] for k in ('location','target','lens')),
        'native_discrete_wheel_min_z_m_canary_range':[min(all_contacts),max(all_contacts)]})
    report={'schema':'V01_S02_R12_PHYSICAL_CAMERA_AXLE_NUMERIC_CANDIDATE','status':'CANDIDATE_ONLY_PENDING_NATIVE_CANARIES_AND_FULL_21_FRAME_MOTION',
       'source_module_sha256':hashlib.sha256(MODULE.read_bytes()).hexdigest(),'source_asset_sha256':M.E46_SHA256,'reference_sha256':M.REFERENCE_SHA256,
       'layout_sha256_unchanged':M.LAYOUT_SHA256,'validation':consistency,'rows':rows,'canary_frames':[15,24,35],'mandatory_motion_frames':[15,35],
       'preserved':['Single14.711208mm lens','ExactF28camera/world anchor','All static background recipes and geometry parameters','OriginalE46mesh/scale/radii/pivots/materials','GroundZ0','Shot timing'],
       'changed':['Coupled physical rear-axle path and yaw','Smooth braking','Individual native Ackermann steering and rolling distance','Camera15/24/35withPCHIP andfixed28'],
       'limits':['Zero-slip and numerical residuals are not a visual quality pass.','Source rim/contact coordinates have8..20px uncertainty and model rear anatomy differs.','Body/bbox projection uses source GLB geometry; wheel centers use the actual authored cap front plane at .1025m. Authored front trim, rim spoke shape, paint shading and lighting require actual canary images.','Strong frontsteering uses the physical native pivots; inspect fender clearance/contact atreal speed.','No localBlender render performed.']}
    Path(args.output).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'output':args.output,'validation':consistency,'residual_rows':[{f:r[f] for f in ['frame']}|{v:{k:r['variants'][v][k] for k in ['bbox_coordinate_rms_px','car_landmark_coordinate_rms_px','world_landmark_coordinate_rms_px','parking_line_y_at_x1078']}for v in ['r11','physical']}for r in rows]},indent=2))


if __name__=='__main__':main()
