"""S15 additive street-context candidate using only existing licensed scene assets.

After the held S15 camera and door-visibility helpers, extend the positive-X
street beyond the camera frustum. Linked existing tree and house groups fill
the previously empty opposite-street context. No original object, mesh,
material, action, camera, actor, light or sole support is modified.

Source canopy/street coverage is measured; hidden planting/building layout is
bounded physical inference. The source upper-left concrete fragment/wires
are not reproduced. Actual GitHub F414/F432 remain the appearance gate.
"""

import array
import hashlib

VERSION = 's15-linked-street-context-01-candidate'
REQUIRED_CAMERA_VERSION = 's15-held-facade-camera-01-candidate'
REQUIRED_VISIBILITY_VERSION = 's15-existing-door-visibility-02-candidate'
COLLECTION = 'MASTER S15 linked street context'
PREFIX = 'MASTER_S15_CONTEXT_'

# source root, target world base, uniform scale relative to that existing asset,
# and additional rigid yaw. All roots remain on the existing -0.13m verge.
TREE_LAYOUT = (
    ('V2 sourced plane-tree.004', (20.5, -23.8, -.13), 1.3, .4),
    ('V2 sourced plane-tree.004', (25., -21., -.13), 1.5, .2),
    ('V2 sourced silver-birch.002', (35., -21.5, -.13), 1.55, .7),
    ('V2 sourced plane-tree.004', (48., -22.5, -.13), 2., 1.1),
    ('V2 sourced plane-tree.004', (65., -23., -.13), 2.4, 2.),
    ('V2 sourced silver-birch.002', (83., -22., -.13), 2.2, 1.8),
    ('V2 sourced plane-tree.004', (104., -24., -.13), 2.6, 2.8),
    ('V2 sourced plane-tree.004', (134., -25., -.13), 2.6, 1.5),
)
HOUSE_X = (30., 46., 62., 78., 94., 110., 126., 142., 158.)
TILE_TRANSLATIONS = (
    ('V2 front road', (50., 100., 150.)),
    ('V2 double yellow road marking', (50., 100., 150.)),
    ('V2 double yellow road marking.001', (50., 100., 150.)),
    ('V2 street edge white paint', (50., 100., 150.)),
    ('V2 street edge white paint.001', (50., 100., 150.)),
    ('V2 opposite sidewalk', (70., 140., 210.)),
    ('V2 opposite curb', (70., 140., 210.)),
    ('V2 front sidewalk', (16., 32., 48., 64.)),
    ('V2 road curb', (16., 32., 48., 64.)),
    ('V2 continuous neighbourhood ground', (120., 240.)),
)

SOURCE_GUARDS = {'V2 continuous neighbourhood ground': {'children': [],
                                        'material_names': ['V2 muted distant green verge'],
                                        'matrix': [[1.0, 0.0, 0.0, 0.0],
                                                   [0.0, 1.0, 0.0, -2.0],
                                                   [0.0, 0.0, 1.0, -0.1899999976158142],
                                                   [0.0, 0.0, 0.0, 1.0]],
                                        'mesh_name': 'V2 continuous neighbourhood ground',
                                        'mesh_sha256': 'f6a41e8a600188db84c4eec5b37aba5e7b2e0da39cf2382f226000b54f122eeb',
                                        'modifiers': [],
                                        'parent': None,
                                        'type': 'MESH'},
 'V2 double yellow road marking': {'children': [],
                                   'material_names': ['V2 road faded yellow marking'],
                                   'matrix': [[1.0, 0.0, 0.0, 0.0],
                                              [0.0, 1.0, 0.0, -7.300000190734863],
                                              [0.0, 0.0, 1.0, -0.07500000298023224],
                                              [0.0, 0.0, 0.0, 1.0]],
                                   'mesh_name': 'V2 double yellow road marking',
                                   'mesh_sha256': 'efb8864348e1aef8f5ee1f19ed5002afcbf2e35ae311812461e76e6937627d04',
                                   'modifiers': [],
                                   'parent': None,
                                   'type': 'MESH'},
 'V2 double yellow road marking.001': {'children': [],
                                       'material_names': ['V2 road faded yellow marking'],
                                       'matrix': [[1.0, 0.0, 0.0, 0.0],
                                                  [0.0, 1.0, 0.0, -7.550000190734863],
                                                  [0.0, 0.0, 1.0, -0.07500000298023224],
                                                  [0.0, 0.0, 0.0, 1.0]],
                                       'mesh_name': 'V2 double yellow road marking.001',
                                       'mesh_sha256': 'efb8864348e1aef8f5ee1f19ed5002afcbf2e35ae311812461e76e6937627d04',
                                       'modifiers': [],
                                       'parent': None,
                                       'type': 'MESH'},
 'V2 front road': {'children': [],
                   'material_names': ['V2 asphalt fine aggregate adaptation'],
                   'matrix': [[1.0, 0.0, 0.0, 0.0],
                              [0.0, 1.0, 0.0, -9.0],
                              [0.0, 0.0, 1.0, -0.12999999523162842],
                              [0.0, 0.0, 0.0, 1.0]],
                   'mesh_name': 'V2 front road',
                   'mesh_sha256': 'e61b53ab0eb5ab8702de6de8b3ceb46a569b66a5607b774eb86e0f92256d8a62',
                   'modifiers': [],
                   'parent': None,
                   'type': 'MESH'},
 'V2 front sidewalk': {'children': [],
                       'material_names': ['V2 exterior weathered pavement'],
                       'matrix': [[1.0, 0.0, 0.0, 0.0],
                                  [0.0, 1.0, 0.0, -1.850000023841858],
                                  [0.0, 0.0, 1.0, -0.07999999821186066],
                                  [0.0, 0.0, 0.0, 1.0]],
                       'mesh_name': 'V2 front sidewalk',
                       'mesh_sha256': '3f27292b11680a7d613f27eed649bd96108dd79f2a1309e4e886e559d66525a2',
                       'modifiers': [['Manufactured edge radius', 'BEVEL', True, True],
                                     ['Weighted corner normals', 'WEIGHTED_NORMAL', True, True]],
                       'parent': None,
                       'type': 'MESH'},
 'V2 opposite curb': {'children': [],
                      'material_names': ['V2 opposite sidewalk muted grey'],
                      'matrix': [[1.0, 0.0, 0.0, 0.0],
                                 [0.0, 1.0, 0.0, -14.34000015258789],
                                 [0.0, 0.0, 1.0, -0.009999999776482582],
                                 [0.0, 0.0, 0.0, 1.0]],
                      'mesh_name': 'V2 opposite curb',
                      'mesh_sha256': '863a1bd9aa2e7a9ed45ee488ec0b38c4cf959122b5551e5cad47f6454e8fe342',
                      'modifiers': [['Manufactured edge radius', 'BEVEL', True, True],
                                    ['Weighted corner normals', 'WEIGHTED_NORMAL', True, True]],
                      'parent': None,
                      'type': 'MESH'},
 'V2 opposite sidewalk': {'children': [],
                          'material_names': ['V2 opposite sidewalk muted grey'],
                          'matrix': [[1.0, 0.0, 0.0, 0.0],
                                     [0.0, 1.0, 0.0, -16.299999237060547],
                                     [0.0, 0.0, 1.0, -0.07000000029802322],
                                     [0.0, 0.0, 0.0, 1.0]],
                          'mesh_name': 'V2 opposite sidewalk',
                          'mesh_sha256': 'dae6552edcce7378e4b9951a46d7e807fbf3f28a0283909be14beb81a234bf55',
                          'modifiers': [['Manufactured edge radius', 'BEVEL', True, True],
                                        ['Weighted corner normals', 'WEIGHTED_NORMAL', True, True]],
                          'parent': None,
                          'type': 'MESH'},
 'V2 road curb': {'children': [],
                  'material_names': ['V2 exterior weathered pavement'],
                  'matrix': [[1.0, 0.0, 0.0, 0.0],
                             [0.0, 1.0, 0.0, -3.7200000286102295],
                             [0.0, 0.0, 1.0, -0.03999999910593033],
                             [0.0, 0.0, 0.0, 1.0]],
                  'mesh_name': 'V2 road curb',
                  'mesh_sha256': '124dfb77d1b742ca3b2c7bb6e9edd2b626df9a30d29dfb69de279e8a33e2502c',
                  'modifiers': [['Manufactured edge radius', 'BEVEL', True, True],
                                ['Weighted corner normals', 'WEIGHTED_NORMAL', True, True]],
                  'parent': None,
                  'type': 'MESH'},
 'V2 sourced plane-tree.004': {'children': ['branches.004', 'leaves.004', 'trunk.004'],
                               'material_names': [],
                               'matrix': [[0.33202168345451355, -0.23205620050430298, 0.0, -13.0],
                                          [0.23205620050430298, 0.33202168345451355, 0.0, -20.5],
                                          [0.0, 0.0, 0.40507835149765015, -0.12999999523162842],
                                          [0.0, 0.0, 0.0, 1.0]],
                               'mesh_name': None,
                               'mesh_sha256': None,
                               'modifiers': [],
                               'parent': None,
                               'type': 'EMPTY'},
 'V2 sourced silver-birch.002': {'children': ['branches.008', 'leaves.008', 'trunk.008'],
                                 'material_names': [],
                                 'matrix': [[0.2227911353111267, 0.5021094083786011, 0.0, 9.0],
                                            [-0.5021094083786011, 0.2227911353111267, 0.0, -21.0],
                                            [0.0, 0.0, 0.5493175387382507, -0.12999999523162842],
                                            [0.0, 0.0, 0.0, 1.0]],
                                 'mesh_name': None,
                                 'mesh_sha256': None,
                                 'modifiers': [],
                                 'parent': None,
                                 'type': 'EMPTY'},
 'V2 street edge white paint': {'children': [],
                                'material_names': ['V2 worn road edge paint'],
                                'matrix': [[1.0, 0.0, 0.0, 0.0],
                                           [0.0, 1.0, 0.0, -4.03000020980835],
                                           [0.0, 0.0, 1.0, -0.0729999989271164],
                                           [0.0, 0.0, 0.0, 1.0]],
                                'mesh_name': 'V2 street edge white paint',
                                'mesh_sha256': 'a1fe6b1b9bd2dc884e2d0223d6a7f3ec3a5f29a7665fd9b3411964b4de00b2d2',
                                'modifiers': [],
                                'parent': None,
                                'type': 'MESH'},
 'V2 street edge white paint.001': {'children': [],
                                    'material_names': ['V2 worn road edge paint.001'],
                                    'matrix': [[1.0, 0.0, 0.0, 0.0],
                                               [0.0, 1.0, 0.0, -4.179999828338623],
                                               [0.0, 0.0, 1.0, -0.0729999989271164],
                                               [0.0, 0.0, 0.0, 1.0]],
                                    'mesh_name': 'V2 street edge white paint.001',
                                    'mesh_sha256': 'a1fe6b1b9bd2dc884e2d0223d6a7f3ec3a5f29a7665fd9b3411964b4de00b2d2',
                                    'modifiers': [],
                                    'parent': None,
                                    'type': 'MESH'},
 'branches.004': {'children': [],
                  'material_names': ['plane_bark.004'],
                  'matrix': [[2.557025194168091, -1.7871530055999756, 0.0, -12.948378562927246],
                             [1.7871530055999756, 2.557025194168091, 0.0, -20.50868797302246],
                             [0.0, 0.0, 3.1196625232696533, 5.542474746704102],
                             [0.0, 0.0, 0.0, 1.0]],
                  'mesh_name': 'branches.004',
                  'mesh_sha256': '837ee0d507597c4c4ec1d45367a53e573bbde9dac34f8b5bcb8a8105e4373ea4',
                  'modifiers': [],
                  'parent': 'V2 sourced plane-tree.004',
                  'type': 'MESH'},
 'branches.008': {'children': [],
                  'material_names': ['birch_bark.002', 'birch_twig.002'],
                  'matrix': [[1.3879717588424683, 3.128103256225586, 0.0, 9.067365646362305],
                             [-3.128103256225586, 1.3879717588424683, 0.0, -21.03213882446289],
                             [0.0, 0.0, 3.422206401824951, 5.7017340660095215],
                             [0.0, 0.0, 0.0, 1.0]],
                  'mesh_name': 'branches.008',
                  'mesh_sha256': 'efdaa5f775c2128ba8547410b5d14a8a619bd43b6eded7aa75db9497b5e4bbcd',
                  'modifiers': [],
                  'parent': 'V2 sourced silver-birch.002',
                  'type': 'MESH'},
 'leaves.004': {'children': [],
                'material_names': ['plane_leaves.004'],
                'matrix': [[3.3021576404571533, -2.3079400062561035, 0.0, -13.0],
                           [2.3079400062561035, 3.3021576404571533, 0.0, -20.5],
                           [0.0, 0.0, 4.028750419616699, 5.605186462402344],
                           [0.0, 0.0, 0.0, 1.0]],
                'mesh_name': 'leaves.004',
                'mesh_sha256': '3966795be48be97e8fba99b00244d74165426c479ae1d00318feb8791f38dd7c',
                'modifiers': [],
                'parent': 'V2 sourced plane-tree.004',
                'type': 'MESH'},
 'leaves.008': {'children': [],
                'material_names': ['birch_leaves.002'],
                'matrix': [[1.69862961769104, 3.828239917755127, 0.0, 9.0],
                           [-3.828239917755127, 1.69862961769104, 0.0, -21.0],
                           [0.0, 0.0, 4.188169479370117, 5.681829929351807],
                           [0.0, 0.0, 0.0, 1.0]],
                'mesh_name': 'leaves.008',
                'mesh_sha256': 'bcbe7073fdd32bd7e85033a27b1edb67f27e09c76a49b9d36079a94f20a8b486',
                'modifiers': [],
                'parent': 'V2 sourced silver-birch.002',
                'type': 'MESH'},
 'modern-house.001': {'children': ['modern-house_body.001',
                                   'modern-house_details.001',
                                   'modern-house_details_cushion_0.001',
                                   'modern-house_details_cushion_1.001',
                                   'modern-house_door_l.001',
                                   'modern-house_frame.001',
                                   'modern-house_glints.001',
                                   'modern-house_plants.001'],
                      'material_names': [],
                      'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 14.0],
                                 [-0.10802842676639557, -0.8263015747070312, 0.0, -30.0],
                                 [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                 [0.0, 0.0, 0.0, 1.0]],
                      'mesh_name': None,
                      'mesh_sha256': None,
                      'modifiers': [],
                      'parent': 'V2 sourced modern-house.001',
                      'type': 'EMPTY'},
 'modern-house_body.001': {'children': [],
                           'material_names': ['V4 distant sourced modern-house_body_pbr.001'],
                           'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 14.016412734985352],
                                      [-0.10802842676639557, -0.8263015747070312, 0.0, -30.50210952758789],
                                      [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                      [0.0, 0.0, 0.0, 1.0]],
                           'mesh_name': 'modern-house_body.001',
                           'mesh_sha256': '6ef60185d6c14948935a741d2475b266a01f363a52aee195678b747259c11aaf',
                           'modifiers': [],
                           'parent': 'modern-house.001',
                           'type': 'MESH'},
 'modern-house_details.001': {'children': [],
                              'material_names': ['V4 distant sourced modern-house_window_glass_x.001',
                                                 'V4 distant sourced modern-house_frame_white_x.001',
                                                 'V4 distant sourced modern-house_slat_wood_x.001',
                                                 'V4 distant sourced modern-house_slab_white_x.001',
                                                 'V4 distant sourced modern-house_plinth_stone_x.001',
                                                 'V4 distant sourced modern-house_roof_green_x.001',
                                                 'V4 distant sourced modern-house_cushion_mint_x.001',
                                                 'V4 distant sourced modern-house_lamp_butter_x.001',
                                                 'V4 distant sourced modern-house_steel_charcoal_x.001'],
                              'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 14.016412734985352],
                                         [-0.10802842676639557, -0.8263015747070312, 0.0, -30.50210952758789],
                                         [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                         [0.0, 0.0, 0.0, 1.0]],
                              'mesh_name': 'modern-house_details.001',
                              'mesh_sha256': '09564e7d48e4686364f5dbba10b4db3e49400e50cbaa5927262e9cc05b612848',
                              'modifiers': [],
                              'parent': 'modern-house.001',
                              'type': 'MESH'},
 'modern-house_details_cushion_0.001': {'children': [],
                                        'material_names': ['V4 distant sourced modern-house_cushion_mint_x.001'],
                                        'matrix': [[-0.8263015747070312,
                                                    0.10802842676639557,
                                                    0.0,
                                                    14.016412734985352],
                                                   [-0.10802842676639557,
                                                    -0.8263015747070312,
                                                    0.0,
                                                    -30.50210952758789],
                                                   [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                                   [0.0, 0.0, 0.0, 1.0]],
                                        'mesh_name': 'modern-house_details_cushion_0.001',
                                        'mesh_sha256': '08caa0d4d1f05864e6d9bb6ae9f189a6866f3ad92cdf5c32bfd733cf4d9cf79e',
                                        'modifiers': [],
                                        'parent': 'modern-house.001',
                                        'type': 'MESH'},
 'modern-house_details_cushion_1.001': {'children': [],
                                        'material_names': ['V4 distant sourced modern-house_cushion_mint_x.001'],
                                        'matrix': [[-0.8263015747070312,
                                                    0.10802842676639557,
                                                    0.0,
                                                    14.016412734985352],
                                                   [-0.10802842676639557,
                                                    -0.8263015747070312,
                                                    0.0,
                                                    -30.50210952758789],
                                                   [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                                   [0.0, 0.0, 0.0, 1.0]],
                                        'mesh_name': 'modern-house_details_cushion_1.001',
                                        'mesh_sha256': 'cb98ad467eda0cb35d468a5d4b4085426f8e2033a98c2202fc49207de54e0555',
                                        'modifiers': [],
                                        'parent': 'modern-house.001',
                                        'type': 'MESH'},
 'modern-house_door_l.001': {'children': [],
                             'material_names': ['V4 distant sourced modern-house_door_butter_x.001',
                                                'V4 distant sourced modern-house_brass_x.001'],
                             'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 12.006223678588867],
                                        [-0.10802842676639557, -0.8263015747070312, 0.0, -27.34018325805664],
                                        [0.0, 0.0, 0.8333333134651184, 0.03666667640209198],
                                        [0.0, 0.0, 0.0, 1.0]],
                             'mesh_name': 'modern-house_door_l.001',
                             'mesh_sha256': '208279ab0cbdc21b7d52206a0ced13a5bd50d7999048382ea3e07edb295e7f8a',
                             'modifiers': [],
                             'parent': 'modern-house.001',
                             'type': 'MESH'},
 'modern-house_frame.001': {'children': [],
                            'material_names': ['V4 distant sourced modern-house_frame_white_x.001',
                                               'V4 distant sourced modern-house_opening_dark_x.001'],
                            'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 14.016412734985352],
                                       [-0.10802842676639557, -0.8263015747070312, 0.0, -30.50210952758789],
                                       [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                       [0.0, 0.0, 0.0, 1.0]],
                            'mesh_name': 'modern-house_frame.001',
                            'mesh_sha256': 'dcc3983d5afd89cd87f1a9d4a8ec946a24faad4c48e02fc1bf22c87c0762a5a4',
                            'modifiers': [],
                            'parent': 'modern-house.001',
                            'type': 'MESH'},
 'modern-house_glints.001': {'children': [],
                             'material_names': ['V4 distant sourced modern-house_glint_x.001'],
                             'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 14.016412734985352],
                                        [-0.10802842676639557, -0.8263015747070312, 0.0, -30.50210952758789],
                                        [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                        [0.0, 0.0, 0.0, 1.0]],
                             'mesh_name': 'modern-house_glints.001',
                             'mesh_sha256': 'ce0321dfc9228f686f4272b8c0108cced5647554367a96bd7bb3e48f19ffd736',
                             'modifiers': [],
                             'parent': 'modern-house.001',
                             'type': 'MESH'},
 'modern-house_plants.001': {'children': [],
                             'material_names': ['V4 distant sourced modern-house_leaves_sage_x.001'],
                             'matrix': [[-0.8263015747070312, 0.10802842676639557, 0.0, 14.016412734985352],
                                        [-0.10802842676639557, -0.8263015747070312, 0.0, -30.50210952758789],
                                        [0.0, 0.0, 0.8333333134651184, -0.12999999523162842],
                                        [0.0, 0.0, 0.0, 1.0]],
                             'mesh_name': 'modern-house_plants.001',
                             'mesh_sha256': '4555871d0cd99f86aa167e1ca416ca7db5e53b178ed9bb5f32161c1ecf2febea',
                             'modifiers': [],
                             'parent': 'modern-house.001',
                             'type': 'MESH'},
 'trunk.004': {'children': [],
               'material_names': ['plane_bark.004'],
               'matrix': [[2.5932533740997314, -1.8124735355377197, 0.0, -12.879408836364746],
                          [1.8124735355377197, 2.5932533740997314, 0.0, -20.579824447631836],
                          [0.0, 0.0, 3.1638619899749756, 3.0338621139526367],
                          [0.0, 0.0, 0.0, 1.0]],
               'mesh_name': 'trunk.004',
               'mesh_sha256': '9d479567e6a0ac957f9c77ecb37ae9f1d8ead3cdcd547a7709b521b14c13e8a3',
               'modifiers': [],
               'parent': 'V2 sourced plane-tree.004',
               'type': 'MESH'},
 'trunk.008': {'children': [],
               'material_names': ['birch_bark.002'],
               'matrix': [[1.676503300666809, 3.7783732414245605, 0.0, 9.079026222229004],
                          [-3.7783732414245605, 1.676503300666809, 0.0, -21.203275680541992],
                          [0.0, 0.0, 4.133614540100098, 4.00361442565918],
                          [0.0, 0.0, 0.0, 1.0]],
               'mesh_name': 'trunk.008',
               'mesh_sha256': 'c82a131d44d96131cb501c33f1e2c40e220811f6ab48dd041120bf57abab5c36',
               'modifiers': [],
               'parent': 'V2 sourced silver-birch.002',
               'type': 'MESH'}}


def _require(value, message):
    if not value:
        raise ValueError(message)


def _matrix_near(actual, expected, tolerance=1.e-5):
    return all(abs(actual[i][j]-expected[i][j]) <= tolerance
               for i in range(4) for j in range(4))


def _mesh_sha256(mesh):
    co = array.array('f', [0.]) * (len(mesh.vertices)*3)
    mesh.vertices.foreach_get('co', co)
    loops = array.array('i', [0]) * len(mesh.loops)
    mesh.loops.foreach_get('vertex_index', loops)
    materials = array.array('i', [0]) * len(mesh.polygons)
    mesh.polygons.foreach_get('material_index', materials)
    return hashlib.sha256(co.tobytes()+loops.tobytes()+materials.tobytes()).hexdigest()


def _validate_sources(scene):
    for name, expected in SOURCE_GUARDS.items():
        obj = scene.objects.get(name)
        _require(obj is not None and obj.type == expected['type'],
                 'S15 context source missing or changed: '+name)
        _require((obj.parent.name if obj.parent else None) == expected['parent']
                 and sorted(o.name for o in obj.children) == expected['children']
                 and _matrix_near(obj.matrix_world, expected['matrix']),
                 'S15 context source hierarchy or transform changed: '+name)
        _require(not obj.hide_render and not obj.hide_viewport
                 and obj.animation_data is None and not obj.constraints,
                 'S15 context sources must remain visible, static rigid assets: '+name)
        _require([[m.name, m.type, m.show_render, m.show_viewport]
                  for m in obj.modifiers] == expected['modifiers'],
                 'S15 context source modifiers changed: '+name)
        if obj.type == 'MESH':
            _require(obj.data.name == expected['mesh_name']
                     and _mesh_sha256(obj.data) == expected['mesh_sha256']
                     and [m.name if m else None for m in obj.data.materials]
                     == expected['material_names'],
                     'S15 context immutable source mesh/material changed: '+name)


def _plan(scene):
    from mathutils import Matrix, Vector
    plan = []
    for i, (name, base, scale, yaw) in enumerate(TREE_LAYOUT):
        source = scene.objects[name]
        delta = (Matrix.Translation(Vector(base)) @ Matrix.Rotation(yaw, 4, 'Z')
                 @ Matrix.Scale(scale, 4) @ Matrix.Translation(-source.matrix_world.translation))
        plan.append((PREFIX+'TREE_%02d__'%i, source, delta, True))
    for i, x in enumerate(HOUSE_X):
        source = scene.objects['modern-house.001']
        delta = Matrix.Translation(Vector((x, -30., -.13))-source.matrix_world.translation)
        plan.append((PREFIX+'HOUSE_%02d__'%i, source, delta, True))
    for tile_index, (name, translations) in enumerate(TILE_TRANSLATIONS):
        source = scene.objects[name]
        for i, dx in enumerate(translations):
            plan.append((PREFIX+'P%02d_%02d__'%(tile_index, i), source,
                         Matrix.Translation((dx, 0., 0.)), False))
    return plan


def _members(source, grouped):
    return [source] + (list(source.children_recursive) if grouped else [])


def _validate_instances(scene, collection, plan):
    expected_names = set()
    for prefix, source, delta, grouped in plan:
        members = _members(source, grouped)
        source_names = {ob.name for ob in members}
        for original in members:
            name = prefix+original.name
            expected_names.add(name)
            obj = scene.objects.get(name)
            _require(obj is not None and obj.type == original.type
                     and obj.data == original.data and not obj.hide_render
                     and obj.animation_data is None and not obj.constraints,
                     'S15 linked context instance changed: '+name)
            expected_parent = (prefix+original.parent.name if original.parent
                               and original.parent.name in source_names else None)
            _require((obj.parent.name if obj.parent else None) == expected_parent
                     and _matrix_near(obj.matrix_world, delta@original.matrix_world, 5.e-5),
                     'S15 context rigid instance placement changed: '+name)
            if expected_parent:
                _require(_matrix_near(obj.matrix_basis, original.matrix_basis)
                         and _matrix_near(obj.matrix_parent_inverse,
                                          original.matrix_parent_inverse),
                         'S15 linked context child binding changed: '+name)
    _require({obj.name for obj in collection.objects} == expected_names,
             'S15 additive collection membership changed')
    _require(not collection.hide_render and not collection.hide_viewport,
             'S15 context collection must be visible')
    return expected_names


def prepare_s15_context(scene, scene_id):
    if scene_id != 'S15':
        return None
    import bpy
    from mathutils import Matrix
    _require(scene.get('master_s15_camera_revision') == REQUIRED_CAMERA_VERSION
             and scene.get('master_s15_visibility_revision') == REQUIRED_VISIBILITY_VERSION,
             'Prepare the held S15 camera and reviewed door visibility before street context')
    _validate_sources(scene)
    plan = _plan(scene)
    if scene.get('master_s15_context_revision') == VERSION:
        collection = bpy.data.collections.get(COLLECTION)
        _require(collection is not None, 'Prepared S15 context collection is missing')
        _validate_instances(scene, collection, plan)
        return dict(version=VERSION, already_prepared=True)
    _require(scene.get('master_s15_context_revision') is None
             and bpy.data.collections.get(COLLECTION) is None
             and not any(obj.name.startswith(PREFIX) for obj in bpy.data.objects),
             'Refuse overlapping or stale S15 context construction')
    # All source validation precedes mutation. Data are shared; no mesh/material copy.
    collection = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(collection)
    for prefix, source, delta, grouped in plan:
        members = _members(source, grouped)
        copies = {}
        for original in members:
            obj = original.copy()
            obj.name = prefix+original.name
            collection.objects.link(obj)
            copies[original] = obj
        for original, obj in copies.items():
            if original.parent in copies:
                obj.parent = copies[original.parent]
                obj.matrix_parent_inverse = original.matrix_parent_inverse.copy()
                obj.matrix_basis = original.matrix_basis.copy()
            else:
                obj.parent = None
                obj.matrix_parent_inverse = Matrix.Identity(4)
                obj.matrix_world = delta@original.matrix_world
    bpy.context.view_layer.update()
    names = _validate_instances(scene, collection, plan)
    scene['master_s15_context_revision'] = VERSION
    scene['master_s15_context_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    meshes = [obj for obj in collection.objects if obj.type == 'MESH']
    return dict(version=VERSION, frames=[414, 432], held=True,
                added_objects=len(names), added_mesh_objects=len(meshes),
                added_unique_mesh_data=0, added_unique_material_data=0,
                linked_instance_vertices=sum(len(obj.data.vertices) for obj in meshes),
                linked_instance_polygons=sum(len(obj.data.polygons) for obj in meshes),
                linked_instance_triangles=sum(max(0, len(p.vertices)-2)
                                              for obj in meshes for p in obj.data.polygons),
                tree_groups=len(TREE_LAYOUT), house_groups=len(HOUSE_X),
                additive_tile_objects=sum(len(xs) for _, xs in TILE_TRANSLATIONS),
                original_objects_camera_actors_soles_meshes_materials_lights_actions='UNCHANGED',
                inference='existing-asset planting/building layout; source canopy/street coverage measured',
                source_corner_residual='upper-left concrete beam/facade fragment and utility wires differ',
                required_native_canaries=[414, 432],
                remaining_risk='native canopy density, repeated-house appearance, soft shadows and tiled seams',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
