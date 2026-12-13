"""Audit the R12 rigid S08 camera/car/road candidate without rendering.

Run from repo root with Python and NumPy. Only the hash-locked E46 is
read. Reference pixels are never loaded as a production resource. Observed
coordinates below come from exact F/24 review and bounded source measurements;
they have pixel uncertainty and are not a visual-similarity score.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT/'car_references/video01/location_sunset_context.py'
spec = importlib.util.spec_from_file_location('s08_tracking',MODULE)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
ASSET = ROOT/'car_references/assets/road-bmw-m3-e46.glb'
ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
REFERENCE_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
OPTICS = np.array([
    [.587156711,-1.90783494,.63213345],[-.58744849,-1.90733133,.63223564],
    [.63207491,-2.05668203,.34189561],[-.63103257,-2.05714910,.34023855],
    [.43555618,-1.98662252,.63658249],[-.43527833,-1.98631643,.63689038],
])
# Outer halos, fog lamps, inner halos. Near/far role follows physical +X/-X.
OBSERVED_OPTICS = {
    152:[[589,1026],[274,1029],[598,1124],[248,1117],[542,1028],[295,1031]],
    156:[[593,1043],[268,1047],[604,1145],[243,1138],[544,1046],[291,1049]],
    160:[[602,1052],[268,1058],[615,1158],[243,1152],[551,1054],[292,1061]],
    166:[[607,1058],[256,1067],[622,1170],[230,1165],[553,1061],[279,1069]],
    171:[[610,1068],[243,1079],[627,1184],[217,1181],[554,1072],[269,1082]],
    176:[[622,1079],[239,1093],[642,1201],[212,1200],[565,1084],[268,1096]],
    181:[[628,1100],[226,1114],[650,1230],[197,1227],[566,1108],[255,1117]],
}
OBSERVED_BODY = {
    152:[213,830,830,1185],156:[207,840,830,1207],160:[206,845,837,1222],
    166:[190,841,840,1237],171:[175,844,839,1254],176:[169,845,848,1276],181:[154,858,850,1308],
}
ROAD_SAMPLE_Y = [1350,1500,1700,1850]
OBSERVED_ROAD = {
    152:[[751,804],[699,770],[628,725],[570,701]],
    156:[[808,859],[778,845],[742,825],[707,811]],
    160:[[864,915],[853,920],[839,922],[816,943]],
    166:[[909,961],[915,983],[922,1011],[923,1033]],
    171:[[913,967],[920,988],[935,1022],[943,1047]],
    176:[[902,955],[903,977],[912,1005],[910,1020]],
    181:[[868,923],[869,932],[858,951],[851,968]],
}


def body_points():
    data=ASSET.read_bytes()
    if hashlib.sha256(data).hexdigest()!=ASSET_SHA:raise ValueError('Changed E46 asset')
    size=struct.unpack_from('<I',data,12)[0]
    gltf=json.loads(data[20:20+size]);binary=data[28+size:];points=[]
    for node in gltf['nodes']:
        if 'mesh' not in node:continue
        for primitive in gltf['meshes'][node['mesh']]['primitives']:
            if gltf['materials'][primitive['material']]['name']!='Car_Paint_-_All_Colors':continue
            if any(key in node for key in ('matrix','scale','translation','rotation')):
                raise ValueError('Paint node acquired a transform; re-audit landmarks')
            accessor=gltf['accessors'][primitive['attributes']['POSITION']]
            view=gltf['bufferViews'][accessor['bufferView']]
            xyz=np.ndarray((accessor['count'],3),dtype='<f4',buffer=binary,
                offset=view.get('byteOffset',0)+accessor.get('byteOffset',0),
                strides=(view.get('byteStride',12),4)).copy()
            points.append(xyz[:,[0,2,1]]*[1,-1,1])
    return np.concatenate(points)


def basis(state):
    position,yaw,spin,steer,location,target,roll=state
    forward=np.array(target)-location;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    return forward,right*math.cos(roll)+up*math.sin(roll),up*math.cos(roll)-right*math.sin(roll)


def project(points,state,model=True):
    position,yaw,spin,steer,location,target,roll=state
    if model:
        c,s=math.cos(yaw),math.sin(yaw)
        points=points@np.array([[c,s,0],[-s,c,0],[0,0,1]])+position
    forward,right,up=basis(state);delta=points-location;depth=delta@forward
    return np.column_stack([540+1920*38/36*(delta@right)/depth,
                           960-1920*38/36*(delta@up)/depth])


def road_projection(state):
    values=[]
    for x in M.YELLOW_LINE_X:
        points=np.array([M.road_to_world((x,y,.008)) for y in (-30,120)])
        a,b=project(points,state,False)
        values.append([a[0]+(y-a[1])/(b[1]-a[1])*(b[0]-a[0]) for y in ROAD_SAMPLE_Y])
    return np.array(values).T


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
    args=parser.parse_args();body=body_points();rows=[]
    for frame,observed in OBSERVED_OPTICS.items():
        entry={'frame':frame,'time_seconds':frame/24,
               'observed_optics_pixels':observed,'observed_body_pixels':OBSERVED_BODY[frame],
               'observed_road_pair_pixels':OBSERVED_ROAD[frame]}
        for revision,fn in [('r11',M._r11_sunset_road_state),('r12_unconstrained_pose_fit',M._s08_unconstrained_state),('r12_candidate',M.sunset_road_state)]:
            state=fn(frame);optics=project(OPTICS,state);uv=project(body,state)
            box=np.r_[uv.min(0),uv.max(0)];road=road_projection(state)
            entry[revision]={'optics_pixels':optics.tolist(),'paint_body_bbox_pixels':box.tolist(),
                'road_pair_pixels':road.tolist(),
                'optics_coordinate_rms_pixels':float(np.sqrt(np.mean((optics-observed)**2))),
                'body_bbox_coordinate_rms_pixels':float(np.sqrt(np.mean((box-OBSERVED_BODY[frame])**2))),
                'road_coordinate_rms_pixels':float(np.sqrt(np.mean((road-OBSERVED_ROAD[frame])**2)))}
        rows.append(entry)
    finite=[];max_basis_error=0.;ground=[];dist=[];rear_slips=[];unconstrained_slips=[];steering=[];speeds=[];curvatures=[]
    for frame in np.arange(143.825,185.176,.125):
        state=M.sunset_road_state(float(frame));flat=np.r_[state[0],state[1:4],state[4],state[5],state[6]]
        finite.append(bool(np.all(np.isfinite(flat))));ground.append(state[0][2]);dist.append(state[2]*.3208)
        axes=np.array(basis(state));max_basis_error=max(max_basis_error,float(abs(axes@axes.T-np.eye(3)).max()))
        def rear_slip(fn):
            epsilon=.001;sa=fn(float(frame)-epsilon);sb=fn(float(frame)+epsilon)
            def rear_point(st):
                yaw=st[1];c,s=math.cos(yaw),math.sin(yaw);x,y,z=M.S08_REAR_CENTER
                return np.array(st[0])+[c*x-s*y,s*x+c*y,z]
            velocity=(rear_point(sb)-rear_point(sa))/(2*epsilon)
            yaw=fn(float(frame))[1];c,s=math.cos(yaw),math.sin(yaw)
            local=np.array([c*velocity[0]+s*velocity[1],-s*velocity[0]+c*velocity[1]])
            return math.degrees(math.atan2(local[0],-local[1])),np.linalg.norm(velocity[:2])*24.
        slip,speed=rear_slip(M.sunset_road_state);rear_slips.append(slip);speeds.append(speed)
        unconstrained_slips.append(rear_slip(M._s08_unconstrained_state)[0])
        steering.append(math.degrees(state[3]));curvatures.append(M.physical_wheel_state(float(frame))['rear_path_curvature_per_m'])
    report={
        'schema':'V01_S08_R12_JOINT_RIGID_CAR_CAMERA_ROAD_NUMERIC_CANDIDATE',
        'status':'NUMERIC_CANDIDATE_ONLY_PENDING_GITHUB_VISUAL_AND_MOTION_REVIEW',
        'source_sha256':hashlib.sha256(MODULE.read_bytes()).hexdigest(),
        'reference_sha256':REFERENCE_SHA,'locked_e46_sha256':ASSET_SHA,
        'source_review':'Exact F/24 video_view at144..184, full-resolution166; old R07 native156/166/181 also viewed',
        'observations_note':'Outer/inner lamp centres are bounded manual/colour-supported estimates. Body bounds combine red segmentation with visible roof. Motion-blurred line positions have roughly3..12px uncertainty; no source alpha or author camera claimed.',
        'fit_method':'Joint sequence fit: rigid source optics + body bounds + both road-paint lines, fixed38mm lens and camera height near1.13m, with rear-axle trajectory integrated from cubic yaw and fixed11.121951m/s. Free pose fit retained as an audit comparison only',
        'physical_decision':'80/20: prefer supported rigid car and zero rear slip over forcing approximate image landmarks. Unconstrained fit implies3..7deg rear slip without source support. Constrained fit accepts up to43px extra rear silhouette error and22px road RMS atlate181; retest source landmarks/native footage, do not deform mesh.',
        'native_wheelbase_m':M.physical_wheel_state(166)['wheelbase_m'],
        'steering_model':'Native front pivots plus rear axle/yaw rate; mean left/right Ackermann steer through existing single-angle API. Common spin follows rear-centre path; exact individual wheel path differences remain future motion QA detail',
        'yaw_polynomial_coefficients':list(M.S08_YAW_COEFFICIENTS),
        'speed_choice':'Retained baseline19m/41frames to preserve parallax speed; a6.6m/s no-slip trial reducedearly residual butstillmissed late silhouette and road, so not adopted',
        'scope':'S08 frames144..185, including incoming crossfade and local motion-blur shutter samples only',
        'preserved':['vehicle mesh/scale','38mm lens/36mm vertical gate','road yaw and geometry types','static world','source lights/materials/sky','timing and transition alpha','return tuple/API'],
        'changed':['camera distance/aim/orientation','car root lateral/yaw','world calibration via shared F166 camera','rear-axis no-slip world trajectory','front steer from native wheelbase and yaw rate','wheel spin from rear-centre path length'],
        'validation':{'all_sample_states_finite':all(finite),'ground_z_range':[min(ground),max(ground)],
            'monotone_forward_wheel_distance':bool(np.all(np.diff(dist)>0)),
            'max_orthonormal_camera_basis_error':max_basis_error,
            'rear_axle_slip_absolute_max_degrees':max(abs(v) for v in rear_slips),
            'unconstrained_rear_axle_slip_degrees_range':[min(unconstrained_slips),max(unconstrained_slips)],
            'independent_rear_speed_m_per_s_range':[min(speeds),max(speeds)],
            'front_steer_mean_degrees_range':[min(steering),max(steering)],
            'rear_path_curvature_per_m_range':[min(curvatures),max(curvatures)],
            'fitted_key_count':7,'production_key_count':len(M.S08_TRACKING_KEYS)},
        'rows':rows,'canary_frames':[156,166,181],
        'required_motion_scope':[144,185],
        'limits':['No Blender render performed locally. Numerical residual is not visual similarity.',
                  'Source and E46 trim/body details differ; do not deform source to force all optical points.',
                  'Rear no-slip is numerically verified, while tire appearance and road pace must still be judged in real-speed native footage.',
                  'Camera-derived facade anchors remain static per scene; native render must verify parallax and no geometry regression.',
                  'F144/F185 pose extension inferred under transitions; verify143..152 and181..185 boundaries.']}
    Path(args.output).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'output':args.output,'validation':report['validation'],
        'mean_optics_coordinate_rms_before':float(np.mean([r['r11']['optics_coordinate_rms_pixels'] for r in rows])),
        'mean_optics_coordinate_rms_unconstrained':float(np.mean([r['r12_unconstrained_pose_fit']['optics_coordinate_rms_pixels'] for r in rows])),
        'mean_optics_coordinate_rms_candidate':float(np.mean([r['r12_candidate']['optics_coordinate_rms_pixels'] for r in rows])),
        'mean_body_bbox_coordinate_rms_before':float(np.mean([r['r11']['body_bbox_coordinate_rms_pixels'] for r in rows])),
        'mean_body_bbox_coordinate_rms_unconstrained':float(np.mean([r['r12_unconstrained_pose_fit']['body_bbox_coordinate_rms_pixels'] for r in rows])),
        'mean_body_bbox_coordinate_rms_candidate':float(np.mean([r['r12_candidate']['body_bbox_coordinate_rms_pixels'] for r in rows]))},indent=2))


if __name__=='__main__':main()
