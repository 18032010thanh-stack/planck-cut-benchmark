"""Embedded source-view tracks for inactive S02/S13 owner cabin library.

All source frames were inspected. Numeric provenance JSON is not a runtime
file dependency. Five independent view drawings use uniform similarity
placements; the S02 no-drawing interval has affirmative absence evidence.
"""
from __future__ import annotations
import math
from copy import deepcopy

SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PLACEMENT_EVIDENCE_SHA256 = '738692048a36cd36eb4308b30a8c1ee850d204c311f58da559ecaa6c80395f5a'
ABSENCE_EVIDENCE_SHA256 = 'a1ea7388926b5c7e6d24bea38f176fdb0df9ab88adb1ab9e5d3b8f4c43d18d14'

_TRACKS = {249: {'canonical_frame': 251,
       'landmark_max_error_canvas': 0.326825191,
       'landmark_rms_canvas': 0.304420182,
       'limitation': 'Source fade at249 and small source features limit exact crown/line-weight inference.',
       'pivot_canvas': [478.0, 451.0],
       'rotation_degrees': 1.98728151328,
       'scale': 0.938664880756,
       'source_jpeg_sha256': '9c02558532de78a292158d89052dc0ecdfbbb18be9e126e9676b91194c4d3d4d',
       'source_observed_occluders': ['native_roof', 'side_window_sill'],
       'translation_canvas': [25.143543223052, -5.927427961579]},
 250: {'canonical_frame': 251,
       'landmark_max_error_canvas': 0.859108294,
       'landmark_rms_canvas': 0.800213419,
       'limitation': 'Source fade at249 and small source features limit exact crown/line-weight inference.',
       'pivot_canvas': [478.0, 451.0],
       'rotation_degrees': 0.449117852383,
       'scale': 0.953070902016,
       'source_jpeg_sha256': '81a2b452b3ee1b91609f24526ede979bb72e7cd00edee7be38ab4640ab3ddc40',
       'source_observed_occluders': ['native_roof', 'side_window_sill'],
       'translation_canvas': [12.125933831377, -3.163287086446]},
 251: {'canonical_frame': 251,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'Source fade at249 and small source features limit exact crown/line-weight inference.',
       'pivot_canvas': [478.0, 451.0],
       'rotation_degrees': 0.0,
       'scale': 1.0,
       'source_jpeg_sha256': 'c6f5a4f0c5040eca32239c9d3d0ff2e557968435006067e86c610321538fb3e9',
       'source_observed_occluders': ['native_roof', 'side_window_sill'],
       'translation_canvas': [0.0, 0.0]},
 252: {'canonical_frame': 251,
       'landmark_max_error_canvas': 0.514071018,
       'landmark_rms_canvas': 0.478829653,
       'limitation': 'Source fade at249 and small source features limit exact crown/line-weight inference.',
       'pivot_canvas': [478.0, 451.0],
       'rotation_degrees': 1.631822126234,
       'scale': 0.91819521001,
       'source_jpeg_sha256': 'ea1a41230eef9c6664028f8e6afdc2b49da2895636e4843dc11c5dc8f9f1284e',
       'source_observed_occluders': ['native_roof', 'side_window_sill'],
       'translation_canvas': [-23.173425827108, 2.832443970117]},
 253: {'canonical_frame': 253,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'External mirror hides nose/mouth/lower cheek; hidden contour is a bounded anatomical '
                     'continuation, not an observed hand.',
       'pivot_canvas': [432.0, 456.0],
       'rotation_degrees': 0.0,
       'scale': 1.0,
       'source_jpeg_sha256': 'dc5ed5bf83697af41fc180584f3896577d4287b2898cfafdce8973fefd568778',
       'source_observed_occluders': ['native_roof', 'external_driver_mirror', 'side_window_sill'],
       'translation_canvas': [0.0, 0.0]},
 254: {'canonical_frame': 254,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'External mirror hides nose/mouth/lower cheek; hidden contour is a bounded anatomical '
                     'continuation, not an observed hand.',
       'pivot_canvas': [405.0, 456.0],
       'rotation_degrees': 0.0,
       'scale': 1.0,
       'source_jpeg_sha256': '59c6c5dff2918b268cd6e9943ce270fa4e4bf95cde976e0fb1d46c01bdb33f15',
       'source_observed_occluders': ['native_roof', 'external_driver_mirror', 'side_window_sill'],
       'translation_canvas': [0.0, 0.0]},
 255: {'canonical_frame': 254,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'A-pillar crosses the head; source skull fragments are measured on both sides, no '
                     'clipping is baked into artwork.',
       'pivot_canvas': [405.0, 456.0],
       'rotation_degrees': -0.0,
       'scale': 1.0,
       'source_jpeg_sha256': 'e8af7632ea4766ba1c4cc670f8f17820022380eb41a8ea49b0b6ff6c6bfb01df',
       'source_observed_occluders': ['native_roof',
                                     'driver_A_pillar',
                                     'external_driver_mirror',
                                     'window_sill'],
       'translation_canvas': [-29.6, 1.8]},
 256: {'canonical_frame': 257,
       'landmark_max_error_canvas': 0.5762818,
       'landmark_rms_canvas': 0.438285219,
       'limitation': 'Source pillar hides the near half of the head; three remaining crown/brow landmarks '
                     'give limited placement evidence.',
       'pivot_canvas': [312.0, 455.0],
       'rotation_degrees': 1.048376090458,
       'scale': 1.026786362036,
       'source_jpeg_sha256': '2b9e9970be2a2528ad52d5d584ef4a6b82e5141f684c8c78277be371791fb68e',
       'source_observed_occluders': ['native_roof',
                                     'driver_A_pillar',
                                     'steering_wheel',
                                     'dashboard',
                                     'windshield_haze'],
       'translation_canvas': [28.629197651663, 0.659412915851]},
 257: {'canonical_frame': 257,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'Smoke/glass and wheel hide lower face; mouth expression is not observed or fabricated. '
                     'Scene fade260–261 belongs to finishing.',
       'pivot_canvas': [312.0, 455.0],
       'rotation_degrees': 0.0,
       'scale': 1.0,
       'source_jpeg_sha256': '016f322c1becbe24444105dce5ad2c4d99c31516eedf12e4e5b76ed97f76fd87',
       'source_observed_occluders': ['native_roof', 'steering_wheel', 'dashboard', 'windshield_haze'],
       'translation_canvas': [0.0, 0.0]},
 258: {'canonical_frame': 259,
       'landmark_max_error_canvas': 0.928807028,
       'landmark_rms_canvas': 0.632921086,
       'limitation': 'Smoke/glass and wheel hide lower face; mouth expression is not observed or fabricated. '
                     'Scene fade260–261 belongs to finishing.',
       'pivot_canvas': [254.0, 455.0],
       'rotation_degrees': 0.555481842942,
       'scale': 1.063378398705,
       'source_jpeg_sha256': '6a9a7f880f1cdbcdddd1e5d3e44e9f3018799a02e53c3393487bf486d0cdf936',
       'source_observed_occluders': ['native_roof', 'steering_wheel', 'dashboard', 'windshield_haze'],
       'translation_canvas': [28.410898379971, 0.846833578792]},
 259: {'canonical_frame': 259,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'Smoke/glass and wheel hide lower face; mouth expression is not observed or fabricated. '
                     'Scene fade260–261 belongs to finishing.',
       'pivot_canvas': [254.0, 455.0],
       'rotation_degrees': 0.0,
       'scale': 1.0,
       'source_jpeg_sha256': 'f5a69305948c28d943c3a9e7da7a778bc8954dfb27b5ab06a8d5f46262132022',
       'source_observed_occluders': ['native_roof', 'steering_wheel', 'dashboard', 'windshield_haze'],
       'translation_canvas': [0.0, 0.0]},
 260: {'canonical_frame': 259,
       'landmark_max_error_canvas': 1.05834467,
       'landmark_rms_canvas': 0.690243388,
       'limitation': 'Smoke/glass and wheel hide lower face; mouth expression is not observed or fabricated. '
                     'Scene fade260–261 belongs to finishing.',
       'pivot_canvas': [254.0, 455.0],
       'rotation_degrees': 0.667169605985,
       'scale': 1.011850629973,
       'source_jpeg_sha256': 'a32fe8903cad2f2544d1e21ba2e31c17b8947edb46dc035dc5849f50da4e9086',
       'source_observed_occluders': ['native_roof', 'steering_wheel', 'dashboard', 'windshield_haze'],
       'translation_canvas': [-27.147275405007, -0.835051546392]},
 261: {'canonical_frame': 259,
       'landmark_max_error_canvas': 0.0,
       'landmark_rms_canvas': 0.0,
       'limitation': 'Smoke/glass and wheel hide lower face; mouth expression is not observed or fabricated. '
                     'Scene fade260–261 belongs to finishing.',
       'pivot_canvas': [254.0, 455.0],
       'rotation_degrees': 0.0,
       'scale': 1.0,
       'source_jpeg_sha256': 'fe5d480879416f95e94228482e3b63e0fcc158df3c22b64e791807cd2f1d9d12',
       'source_observed_occluders': ['native_roof', 'steering_wheel', 'dashboard', 'windshield_haze'],
       'translation_canvas': [-48.0, -3.0]}}

_ABSENCE_SOURCE_SHA256 = {15: '967c0e4224ff62cdbe96230af2d1d5d579d3c57957de99843c738bf1a809e7b0',
 16: '5ad1dee1995cc5dcf09b4af05455f6a5b5179487daa551b21a1e936359f98d01',
 17: '5b3d872fda0ab04105dae385cc101d2bfa54538cacb96119b15b29a4e024c87b',
 18: 'a653a6b06afa537ec6699f3cc8a18b1e1534aa82d2221b652e9537bdacf69b0b',
 19: '267e0baeb225aa5dd020667ea84cc6e825e6b15525eecc0137f28cba4273764c',
 20: '9ec6c58fb161310003f4c2211f2ecc8529a6213d316a0ff6125adccc79406628',
 21: '4d83a78ff58b8da16ac9b264ff4f960e3e679f21bf99a35741aea43ba1728778',
 22: '15253572da693f8cfc42d4c71474e1256d0b31a2b9651593de7c632b323d8567',
 23: 'db96212c1b3887fda1820a24dc03f2762246af552c1b36cc28474be5371fae6c',
 24: '343e22a3d58fa07c729c5530a0d2760db451d1e5cc4d4c96931602bdee420d2d',
 25: 'd7a1c193a9863b8a6ddf94ffc3efb9168df88e4bd8d276241578060821b740f0',
 26: '6c55e22a248c0eaca83ad52fb5acbf5b7740fe35f7507686a5a958603e360d8b',
 27: 'e8b3718ebc4ca78b0c40b89e3d9f08774e1b934b429f915b8356c54e0a0f3ecd',
 28: 'c9ccb4465447e4f4b982b598e19a8ae48380b4265a26c7e469520aae72213b80',
 29: 'a003829cdbb937dc9d1335d4bc80542e2b863518c1357820e0be16c120d5e4a3',
 30: '9115cb7e7060d47b3de4dba3b11ed7626b165cdad72acf93bd79a48c364f13ea',
 31: '33a47f260767329a8c19710769cc9bbd4cbadf5856b5b73aed0f50a4a302d2a6',
 32: '68c64a6219e98261780dce6b780694cadd8362b612d58055666a7867f9c67b74',
 33: '5d734b5211d671170020dd08710328d2afb0470f8d5b3df15b82629a9c0e4a25',
 34: '0901bfecf9b83de7fef9bbad765eb6c92ab721a929fcc77541ad2f9146e595d0',
 35: 'cdd1a0574fc51f3220f9fe31053f938efd4a903c2e1e0adec6710806b3f76f32'}


def _frame(frame):
    if isinstance(frame, bool) or not isinstance(frame, (int, float)) or not math.isfinite(frame) or int(frame) != frame:
        raise ValueError("Cabin source frame must be a finite integer")
    return int(frame)


def _row(shot_id, frame):
    frame = _frame(frame)
    if shot_id not in ("S13", "V01_S13") or frame not in _TRACKS:
        raise ValueError("No sourced S13 placement at this frame")
    return _TRACKS[frame]


def placement_at(shot_id, frame):
    row = _row(shot_id, frame)
    return {k: deepcopy(row[k]) for k in ("scale", "rotation_degrees", "translation_canvas", "pivot_canvas")}


def receipt_at(shot_id, frame):
    row = _row(shot_id, frame)
    return {
        "schema": "CAR_OWNER_S13_CABIN_PLACEMENT_R03", "frame": int(frame), "shot_id": "V01_S13",
        "kind": ("SOURCE_CANONICAL_FRAME" if frame == row["canonical_frame"] else "SOURCE_MANUAL_LANDMARK_UNIFORM_SIMILARITY"),
        "canonical_frame": row["canonical_frame"], "source_sha256": SOURCE_SHA256,
        "source_jpeg_sha256": row["source_jpeg_sha256"],
        "numeric_provenance_sha256": PLACEMENT_EVIDENCE_SHA256,
        "landmark_rms_canvas": row["landmark_rms_canvas"],
        "landmark_max_error_canvas": row["landmark_max_error_canvas"],
        "source_observed_occluders": list(row["source_observed_occluders"]),
        "limitations": row["limitation"], "all_source_frames_directly_inspected": True,
        "source_pixels_or_external_provenance_needed_at_runtime": False,
        "native_placement_checked": False, "native_occlusion_checked": False,
        "contact_pass": False, "native_visual_pass": False, "native_motion_pass": False,
        "source_similarity_fit_is_not_anatomy_or_native_contact_acceptance": True,
    }


def absence_at(shot_id, frame):
    frame = _frame(frame)
    if shot_id not in ("S02", "V01_S02") or frame not in _ABSENCE_SOURCE_SHA256:
        return None
    return {
        "schema": "CAR_OWNER_S02_SOURCE_OBSERVED_ABSENCE_R03", "shot_id": "V01_S02", "frame": frame,
        "entity_id": "owner", "source_sha256": SOURCE_SHA256,
        "source_jpeg_sha256": _ABSENCE_SOURCE_SHA256[frame],
        "numeric_provenance_sha256": ABSENCE_EVIDENCE_SHA256,
        "absence_kind": "SOURCE_OBSERVED_OCCLUSION", "drawing_required": False,
        "separable_cartoon_contour_observed": False,
        "reason": "Only headrests/interior, reflections and background are distinguishable. No source-visible cartoon driver contour.",
        "all_21_source_frames_directly_inspected": True,
        "physical_driver_absence_inferred": False, "production_activation": False,
        "native_visual_pass": False, "native_motion_pass": False,
    }
