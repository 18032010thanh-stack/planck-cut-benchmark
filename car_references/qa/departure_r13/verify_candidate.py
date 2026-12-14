"""Check frozen S23 math without Blender; this cannot accept native video quality."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys
import numpy as np
from scipy.integrate import quad

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fit_joint_source as F
spec=importlib.util.spec_from_file_location('departure_r13',ROOT/'car_references/video01/departure_trajectory_r13.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
record_path=HERE/'CANDIDATE_SOURCE_FIT.json'
record=json.loads(record_path.read_text());q=np.array(record['numeric_fit']['params'])
frames=np.linspace(500.,533.,529)
pos,vel,acc,yaw,yr,yacc,steer=F.states(q,frames)
errors={k:0. for k in ('position','velocity','acceleration','yaw','yaw_rate','yaw_acceleration','steering','camera_location','camera_lens','projection','distance_integral','arc_speed_derivative')}
cam=F.camera(q,frames)
for i,frame in enumerate(frames):
 s=M.vehicle_state(frame);c=M.camera_pose(frame)
 for name,actual,expected in (
  ('position',s['location'][:2],pos[i]),('velocity',s['velocity_world_m_per_s'][:2],vel[i]),
  ('acceleration',s['acceleration_world_m_per_s2'][:2],acc[i]),('yaw',s['yaw'],yaw[i]),
  ('yaw_rate',s['yaw_rate_rad_per_s'],yr[i]),('yaw_acceleration',s['yaw_acceleration_rad_per_s2'],yacc[i]),
  ('steering',s['steer'],steer[i]),('camera_location',c['location'],cam[0][i]),('camera_lens',c['lens'],cam[2][i])):
  errors[name]=max(errors[name],float(np.max(np.abs(np.asarray(actual)-expected))))
 assert not s['motion_pass'] and not s['visual_pass'] and not s['wheel_no_slip_pass'] and not s['ordinary_road_physics_pass']
 for point in ((0.,-20.,0.),(-4.,-40.,3.),(1.05,-30.,.14)):
  predicted=M.project_world(frame,point)[:2]
  errors['projection']=max(errors['projection'],float(np.max(np.abs(np.asarray(predicted)-F.project(q,[point],frame)[0]))))
 if 500.<frame<533.:
  step=.00001
  delta=(M.path_distance_metres(frame+step)-M.path_distance_metres(frame-step))/(2*step/24)
  errors['arc_speed_derivative']=max(errors['arc_speed_derivative'],abs(delta-s['speed_m_per_s']))
for frame in (500.,500.03125,504.,508.,515.,522.,530.,533.):
 u=(frame-500.)/33.
 independent=quad(lambda t:float(np.linalg.norm(F.states(q,[500+33*t])[1][0]))*33/24,0.,u,epsabs=1e-11,epsrel=1e-11)[0]
 errors['distance_integral']=max(errors['distance_integral'],abs(independent-M.path_distance_metres(frame)))
query_frames=(500.,500.125,504.75,515.333,522.,530.5,533.)
before={f:M.pose_at_frame(f)for f in query_frames}
for frame in reversed(frames):M.vehicle_state(frame)
after={f:M.pose_at_frame(f)for f in query_frames}
prefix_identical=before==after
limits={name:1e-9 for name in errors};limits['arc_speed_derivative']=1e-6
checks={name:value<=limits[name] for name,value in errors.items()}
checks.update({'absolute_history_prefix_invariant':prefix_identical,
 'record_sha256_matches_module':hashlib.sha256(record_path.read_bytes()).hexdigest()==M.FIT_RECORD_SHA256,
 'spin_is_same_path_integral':all(M.vehicle_state(f)['wheel_spin']==(M.INITIAL_TRAVEL_METRES+M.path_distance_metres(f))/.3208 for f in query_frames),
 'candidate_does_not_claim_native_video_pass':not any(record['production_gates'][k]for k in ('video_image_pass','video_motion_pass','three_visual_review_rounds_complete'))})
report={'schema':'V01_S23_R13_NUMERIC_API_CHECK_01','checks':checks,'max_absolute_errors':errors,'limits':limits,
 'all_numeric_api_checks_pass':all(checks.values()),'arc_length_500_to_533_m':M.path_distance_metres(533),
 'scope':'Pure numerical consistency only; no Blender execution, no native contact proof, no ordinary-road physics pass, no image or motion pass',
 'module_sha256':hashlib.sha256((ROOT/'car_references/video01/departure_trajectory_r13.py').read_bytes()).hexdigest(),
 'fit_record_sha256':M.FIT_RECORD_SHA256}
(HERE/'NUMERIC_API_VERIFICATION.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(checks.values()):raise SystemExit(1)
