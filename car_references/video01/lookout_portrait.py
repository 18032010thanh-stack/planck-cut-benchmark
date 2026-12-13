"""Joint S06 camera, crouch envelope and rigid phone candidate.

The sign context is fixed in world space. The same immutable file controls the
near camera and all phone poses; it does not resize the phone or flatten the
future actor. Hidden joints/depth remain inferred until native contact QA.
"""
S06_CAMERA = {'location': [-1.231578947, -2.219298246, 1.05],
 'target': [-0.1, -3.2, 1.12847611],
 'lens_mm': 43.0,
 'shift_x': 0.0,
 'shift_y': 0.0,
 'sensor_height_mm': 36.0,
 'focus_distance_m': 1.5,
 'aperture_fstop_candidate': 3.0,
 'pitch_degrees': 3.0}
S06_CROUCH_FLOOR = (-0.1, -3.2, 0.0)
S06_ACTOR_GUIDES = {'head_top': {'world_m': [-0.137936, -3.223208, 1.395626],
              'source_uv_approx': [0.56, 0.287],
              'camera_depth_m': 1.5},
 'eye_midpoint': {'world_m': [-0.128649, -3.231257, 1.16111],
                  'source_uv_approx': [0.56, 0.474],
                  'camera_depth_m': 1.5},
 'chin': {'world_m': [-0.121596, -3.23737, 0.983029],
          'source_uv_approx': [0.56, 0.616],
          'camera_depth_m': 1.5},
 'left_shoulder': {'world_m': [0.048133, -3.047951, 0.902767],
                   'source_uv_approx': [0.2, 0.68],
                   'camera_depth_m': 1.5},
 'right_shoulder': {'world_m': [-0.266462, -3.410946, 0.902767],
                    'source_uv_approx': [0.88, 0.68],
                    'camera_depth_m': 1.5},
 'hip_center': {'world_m': [-0.095258, -3.241501, 0.551621],
                'source_uv_approx': [0.54, 0.96],
                'camera_depth_m': 1.5}}
S06_PHONE_POSES = [(108,
  [-0.1582979195, -2.9696788114, 1.0033549968],
  [[0.8245404881, -0.5616427752, 0.0684863242],
   [0.5619520379, 0.8270054135, 0.0164909996],
   [-0.0659006117, 0.0248885326, 0.9975157494]]),
 (114,
  [-0.157928962, -2.9699569285, 0.9999755379],
  [[0.8241659145, -0.5620076965, 0.0699849594],
   [0.5624255315, 0.8267034564, 0.0154569317],
   [-0.0665437224, 0.0266222518, 0.9974282875]]),
 (120,
  [-0.1575535653, -2.9702395193, 0.9965942385],
  [[0.8237822671, -0.5623818398, 0.0714803656],
   [0.5629113377, 0.8263913924, 0.0144254116],
   [-0.0671833484, 0.0283537099, 0.9973376885]]),
 (124,
  [-0.1569136208, -2.9707204277, 0.9909544848],
  [[0.8231226502, -0.5630259654, 0.0739652961],
   [0.5637483664, 0.8258487656, 0.012712032],
   [-0.0682413526, 0.0312342533, 0.9971797928]])]
SOURCE_NUMERIC_RECORD_SHA256 = '6b707d3befe2c751c89434fb2d61c37be0ab4847dedaffcf6d3a17911f0e9f39'
STATUS = 'JOINT_CANDIDATE_PENDING_NATIVE_CONTEXT_PHONE_POSE_AND_MOTION_QA'
