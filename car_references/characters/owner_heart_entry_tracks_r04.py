"""Three observed S10 entry frames. Embedded similarities, no native pass."""
from __future__ import annotations
from copy import deepcopy
SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
DATA_SHA256='9dfa01d325319008f28347a86638a2de744c9944e49b44ce5b3710f2a770e1d9'
CANONICAL_HEAD_FROM209={'scale': 1.0398839313028236,
 'rotation_degrees': -0.5551391160518179,
 'translation_canvas': [44.690316873955695, 1.4875850066723872],
 'pivot_canvas': [400.0, 330.0]}
_ROWS=[{'frame': 204,
  'placement': {'scale': 1.0,
                'rotation_degrees': 0.0,
                'translation_canvas': [0.0, 0.0],
                'pivot_canvas': [440, 380]},
  'head_independent_placement': {'scale': 1.0,
                                 'rotation_degrees': 0.0,
                                 'translation_canvas': [0.0, 0.0],
                                 'pivot_canvas': [440, 300]},
  'whole_pose_source_normalized_rms': 0.0,
  'independent_head_source_normalized_rms': 0.0,
  'source_frame_jpeg_sha256': '7aff0b0ce6482017483f8bb76d195323c13828c12c65c1952aacbe96d70a7c87'},
 {'frame': 205,
  'placement': {'scale': 1.000133753763364,
                'rotation_degrees': 0.015411475477671063,
                'translation_canvas': [-0.02639802160572088, 0.013355242843549175],
                'pivot_canvas': [440, 380]},
  'head_independent_placement': {'scale': 1.000125726980346,
                                 'rotation_degrees': -0.008859046016477037,
                                 'translation_canvas': [0.006538417622603204, 0.0028859589074278474],
                                 'pivot_canvas': [440, 300]},
  'whole_pose_source_normalized_rms': 0.12948254944221013,
  'independent_head_source_normalized_rms': 0.019326941180445784,
  'source_frame_jpeg_sha256': '7241c8d03704e1f94a052ffdbc50316fe6bff4f1ac5b93182c1bed7d629c97ee'},
 {'frame': 206,
  'placement': {'scale': 1.0003724913531407,
                'rotation_degrees': 0.039305492724973176,
                'translation_canvas': [-0.5751502524283046, 0.5661252607303973],
                'pivot_canvas': [440, 380]},
  'head_independent_placement': {'scale': 1.0007964840030017,
                                 'rotation_degrees': 0.012257642828163781,
                                 'translation_canvas': [-0.49120279315901905, 0.5497384594146835],
                                 'pivot_canvas': [440, 300]},
  'whole_pose_source_normalized_rms': 0.13226359935437543,
  'independent_head_source_normalized_rms': 0.055321099310806685,
  'source_frame_jpeg_sha256': '950d340aef5ff55167fe12ab80afacaf6b74c1f757da641627d363dc33aebb0e'}]

def row_at(frame):
    if isinstance(frame,bool) or not isinstance(frame,(int,float)) or int(frame)!=frame or not 204<=frame<=206:
        raise ValueError('S10 entry has exact source evidence only at F204--206')
    return deepcopy(_ROWS[int(frame)-204])

def placement_at(frame):
    return row_at(frame)['placement']

def receipt_at(frame):
    r=row_at(frame)
    return {'kind':'SOURCE_OBSERVED_EARLY_BODY_WITH_HEAD_TEMPLATE_REUSE_AND_VISIBLE_FAR_CALF',
        'source_sha256':SOURCE_SHA256,'data_sha256':DATA_SHA256,'frame':int(frame),'reference_frame':204,
        'canonical_head_reference_frame':209,'canonical_head_uniform_transform':deepcopy(CANONICAL_HEAD_FROM209),
        'whole_pose_source_normalized_rms':r['whole_pose_source_normalized_rms'],
        'independent_head_source_normalized_rms':r['independent_head_source_normalized_rms'],
        'same_placement_for_skull_and_both_temple_hands':True,'source_far_sole_observed_frame':204,
        'photometric_registration_is_not_anatomy_or_native_contact_error':True,
        'native_visual_pass':False,'native_motion_pass':False,'native_support_contact_pass':False}
