"""S15 native 2D high-angle view candidate; no shared drawing edits.

Only414–432 dispatch here. Reuses pair.player, the existing physical world roots,
two actual sole anchors per actor, native sleeves/hands/legs and the held camera.
Measured source exposure families choose new head/garment views and forearm
layering. All paths are authored vectors; no source image, raster, NPR actor,
camera edit or renderer call occurs. Rendered acceptance remains pending.
"""
from contextlib import contextmanager
import math
import ink
import pair
import meshink as m

VERSION='s15-high-angle-native-view-01-candidate'

HEADS={'host.rear_high_angle.v01': {'paths': [['M -8.88940 -75.28755 L 75.48119 -1.78190 Q 78.08487 17.44482 '
                                         '30.94163 64.10285 Q -11.27680 83.64489 -62.01586 81.92751 L '
                                         '-66.59185 62.02322 -68.12516 16.97526 Z',
                                         'SK',
                                         5],
                                        ['M -31.57702 -111.88943 Q -0.56113 -116.94769 38.43422 -116.64581 L '
                                         '50.74256 -115.82201 Q 87.47155 -107.65636 113.65283 -82.94875 Q '
                                         '118.58960 -52.44494 92.78106 -8.93323 L 72.25811 18.06201 Q '
                                         '16.59425 43.46062 -59.15356 51.48408 L -76.46540 1.01560 -72.53273 '
                                         '-55.24907 Z',
                                         '2b1711',
                                         7],
                                        ['M -27.63239 -110.53430 Q 7.32814 -114.23743 48.29580 -113.25799 Q '
                                         '87.56174 -105.00648 105.85376 -83.00912 Q 68.10916 -103.83248 '
                                         '23.46744 -98.21740 L -57.91476 -26.65720 -59.08729 -61.10564 Z',
                                         '351d17',
                                         0],
                                        ['M 70.19560 14.73457 Q 68.67426 27.30640 34.61568 57.50834 Q '
                                         '7.81500 71.87137 -2.04658 68.48355 L 20.44869 42.16587 Q 39.63068 '
                                         '33.04223 54.77785 19.91358 Z',
                                         'SK',
                                         3],
                                        ['M 53.07612 27.18565 Q 31.92181 35.63173 15.07290 56.03246 Q '
                                         '30.58085 53.50333 47.61014 38.40236',
                                         None,
                                         2]],
                              'mouths': {},
                              'reference_frame': 414,
                              'reference_crown_y': 451.56742560748177,
                              'view': 'native 2D drawing from measured source view; crown/source-anchor '
                                      'retained',
                              'crown_bind_offset_local': [-1.2327432486005307, 1.291818472836739],
                              'crown_bind_delta_px': 0.6549753005681396},
 'guest.high_turn.v01': {'paths': [['M -64.33753 -18.86635 L 86.42686 -4.44195 95.31261 51.56793 Q 67.59311 '
                                    '88.14518 15.30712 106.33782 L -45.44647 98.44959 -66.58343 82.31306 '
                                    '-52.16389 66.67252 -64.13183 51.98403 -54.26140 28.79925 Z',
                                    'BR',
                                    5.5],
                                   ['M 7.26442 -1.58581 L 84.11690 -1.39384 88.45355 47.07179 Q 63.04401 '
                                    '80.60093 13.62776 98.39355 L -27.03762 87.70522 Q 17.19893 73.36071 '
                                    '21.40069 37.33549 Z',
                                    'BS',
                                    0],
                                   ['M 86.35604 9.19851 Q 102.45493 1.50225 101.12291 37.12744 Q 97.55175 '
                                    '62.16029 78.58311 70.25657 L 69.55573 41.52761 Z',
                                    'BR',
                                    3.8],
                                   ['M 91.46493 19.39085 Q 85.09484 31.18325 89.01334 49.71988', None, 2],
                                   ['M -68.39766 -10.12205 Q -89.32217 -67.17996 -73.15246 -88.51669 Q '
                                    '-56.87080 -109.32380 -19.56413 -114.52399 L -5.21541 -116.52407 Q '
                                    '55.49703 -122.80591 94.34142 -92.78092 Q 115.40757 -63.00393 101.89515 '
                                    '-1.14584 L 91.46493 19.39085 Q 38.13019 18.64686 5.51425 4.11039 L '
                                    '-62.09839 -8.27400 Z',
                                    '20100e',
                                    6.5],
                                   ['M -72.59268 -85.86860 Q -44.38421 -106.15730 2.09147 -109.90945 Q '
                                    '57.17639 -114.86165 86.85176 -86.28470 Q 13.57045 -111.50951 -65.17384 '
                                    '-78.72436 Z',
                                    '28140e',
                                    0],
                                   ['M -46.14113 11.31066 Q -24.93336 13.80673 -8.34550 22.39901 L -10.09567 '
                                    '28.09520 Q -31.30345 25.59913 -47.33152 19.65494 Z',
                                    'K',
                                    0],
                                   ['M -10.09567 28.09520 Q 16.29181 27.14315 44.91843 36.78346 L 43.16825 '
                                    '42.47966 Q 16.22099 40.78361 -5.54657 35.63945 Z',
                                    'K',
                                    0],
                                   ['M -48.52191 27.99922 Q -30.18388 30.89531 -13.59602 39.48759 L '
                                    '-15.34619 45.18378 Q -34.24401 39.63960 -46.84255 35.94348 Z',
                                    'K',
                                    0],
                                   ['M -6.73696 43.98373 Q 16.22099 40.78361 44.84761 50.42392 L 40.22769 '
                                    '56.52013 Q 15.59039 51.77598 -1.62807 54.17607 Z',
                                    'K',
                                    0],
                                   ['M 6.91034 66.61649 Q 23.00923 58.92022 41.90705 64.46440', None, 1.8],
                                   ['M -54.33221 42.43971 Q -48.66354 55.28014 -60.77312 67.87257 L '
                                    '-39.00556 73.01673',
                                    None,
                                    1.9]],
                         'mouths': {'grin': [['M -44.18526 76.46485 Q -16.11843 83.45707 20.06867 72.96069 Q '
                                              '26.85691 91.09730 -0.72096 100.39363 Q -27.10843 101.34568 '
                                              '-41.94612 87.05720 Z',
                                              '331018',
                                              3.6],
                                             ['M -37.32620 80.96099 Q -12.68890 85.70514 15.44875 79.05690 L '
                                              '8.51888 88.20121 Q -19.61877 94.84945 -32.77710 88.50525 Z',
                                              'W',
                                              0],
                                             ['M -16.81985 108.08990 Q 4.38793 110.58597 18.80747 94.94544',
                                              None,
                                              1.6]]},
                         'reference_frame': 414,
                         'reference_crown_y': 406.0450300970202,
                         'view': 'native 2D drawing from measured source view; crown/source-anchor retained',
                         'crown_bind_offset_local': [-0.023297273706588937, -0.1102087681716775],
                         'crown_bind_delta_px': -0.04161822931769166},
 'guest.high_threequarter.v01': {'paths': [['M -79.92327 -41.92550 L 61.81111 -23.06100 69.11276 27.69818 Q '
                                            '46.67429 72.07038 -12.47062 96.98513 L -59.86970 88.91014 Q '
                                            '-79.14861 68.46046 -81.92571 36.29758 L -88.66058 25.90736 '
                                            '-72.39019 11.51393 Z',
                                            'BR',
                                            5.5],
                                           ['M -0.11090 -30.30913 L 58.90652 -22.89563 63.07217 25.34869 Q '
                                            '34.36167 64.69115 -10.26031 88.77904 L -49.17705 77.52769 Q '
                                            '4.15868 52.94368 9.86392 17.60444 Z',
                                            'BS',
                                            0],
                                           ['M 57.39048 -6.64882 Q 77.25974 -13.16691 71.55450 22.17233 Q '
                                            '64.46072 41.43013 47.26462 45.10261 L 44.95038 18.30021 Z',
                                            'BR',
                                            3.6],
                                           ['M 60.98934 1.22653 Q 50.06527 9.92874 54.12698 23.16457',
                                            None,
                                            1.7],
                                           ['M -78.76614 -28.52430 Q -91.64554 -76.27250 -73.16484 -98.87203 '
                                            'Q -56.80188 -112.19337 -21.94685 -114.17785 L -4.51933 '
                                            '-115.17009 Q 53.71124 -116.86940 70.54842 -90.89387 Q 87.84845 '
                                            '-59.55785 62.73681 -12.34004 L 32.99667 -18.72703 -17.53841 '
                                            '-29.31689 -73.18839 -31.53529 Z',
                                            '20100e',
                                            6.5],
                                           ['M -72.93342 -96.19179 Q -42.14009 -111.41209 -1.01304 '
                                            '-108.36683 Q 42.78717 -108.16719 65.20210 -85.20264 Q 13.50989 '
                                            '-109.19370 -66.42997 -88.48182 Z',
                                            '28140e',
                                            0],
                                           ['M -74.93586 -17.96871 L -53.67806 -8.40536 -55.88837 -0.19927 '
                                            '-77.14617 -9.76262 Z',
                                            'K',
                                            0],
                                           ['M -39.61798 -14.59271 Q -10.57212 -16.24644 31.01779 -7.84070 L '
                                            '28.80747 0.36539 Q -6.74183 -5.69085 -35.78769 -4.03712 Z',
                                            'K',
                                            0],
                                           ['M -75.75762 6.31882 Q -58.33010 5.32658 -48.69065 15.55142 L '
                                            '-50.90096 23.75752 -75.06335 14.35954 Z',
                                            'K',
                                            0],
                                           ['M -37.07230 14.88993 Q -5.58471 7.71035 33.10061 16.28146 L '
                                            '27.98571 24.65292 Q -7.33217 21.27692 -33.24202 25.44552 Z',
                                            'K',
                                            0],
                                           ['M -26.27572 38.51597 Q -0.82872 28.98689 26.00682 35.53926',
                                            None,
                                            1.8],
                                           ['M -74.60050 19.72002 Q -67.17135 38.15095 -81.00001 47.01854 L '
                                            '-57.06905 53.73627',
                                            None,
                                            1.8]],
                                 'mouths': {'closed': [['M -56.83762 56.41651 Q -29.30780 71.00960 -4.32365 '
                                                        '56.12004',
                                                        None,
                                                        2.8],
                                                       ['M -46.50389 74.68207 Q -25.47751 81.56518 -8.97570 '
                                                        '69.85199',
                                                        None,
                                                        1.8]],
                                            'grin': [['M -57.30047 51.05603 Q -30.46492 57.60840 9.50501 '
                                                      '47.25246 L 11.12498 66.01413 Q -16.06948 89.10978 '
                                                      '-43.59930 74.51670 Z',
                                                      '331018',
                                                      3.6],
                                                     ['M -51.02845 56.08577 Q -24.42433 59.95789 4.15868 '
                                                      '52.94368 L 2.17980 63.83001 Q -22.80435 78.71957 '
                                                      '-44.29358 66.47598 Z',
                                                      'W',
                                                      0],
                                                     ['M -33.72842 87.42178 Q -10.02889 91.45928 8.91467 '
                                                      '74.22023',
                                                      None,
                                                      1.7]]},
                                 'reference_frame': 423,
                                 'reference_crown_y': 397.25237050191953,
                                 'view': 'native 2D drawing from measured source view; crown/source-anchor '
                                         'retained',
                                 'crown_bind_offset_local': [-0.007059170701219522, -0.0817556166543972],
                                 'crown_bind_delta_px': -0.030503096121549333},
 'guest.high_front.v01': {'paths': [['M -72.44003 -47.54802 L 75.96166 -42.45021 74.24121 27.39314 Q '
                                     '55.71567 70.08995 -3.03639 90.63451 Q -49.48219 84.50539 -74.82218 '
                                     '49.15815 L -76.74075 8.81663 Z',
                                     'BR',
                                     5.5],
                                    ['M 0.20599 -40.99333 L 72.98435 -39.81121 68.41894 27.29857 Q 50.09191 '
                                     '61.93653 0.07326 82.62295 L -28.83957 74.09125 Q 9.66689 47.84313 '
                                     '4.96953 2.08176 Z',
                                     'BS',
                                     0],
                                    ['M -76.27755 -9.98735 Q -93.61202 -15.64362 -88.58380 16.68634 Q '
                                     '-80.24742 32.94589 -68.60289 33.13503 Z',
                                     'BR',
                                     3.4],
                                    ['M 72.12413 -4.88954 Q 89.78945 -12.66468 83.17313 19.47614 Q 74.10887 '
                                     '32.76570 62.46433 32.57656 Z',
                                     'BR',
                                     3.4],
                                    ['M -75.61584 -36.85018 Q -83.22434 -82.65884 -65.22817 -103.86539 Q '
                                     '-47.46359 -115.66995 -9.61884 -115.05525 L 13.67023 -114.67697 Q '
                                     '68.94870 -112.43541 82.97500 -90.70873 Q 93.89166 -60.97048 75.69697 '
                                     '-31.70508 L 14.69549 -38.07063 -37.77110 -36.23547 Z',
                                     '20100e',
                                     6.5],
                                    ['M -65.36051 -98.49282 Q -30.02987 -114.04310 16.41594 -107.91398 Q '
                                     '65.90522 -107.11013 76.88805 -80.05817 Q 22.30438 -110.50569 -59.73675 '
                                     '-90.33940 Z',
                                     '28140e',
                                     0],
                                    ['M -61.39103 -23.18234 Q -41.14543 -17.47878 -20.76749 -17.14779 L '
                                     '-20.96600 -9.08894 Q -41.34394 -9.41993 -61.52337 -17.80977 Z',
                                     'K',
                                     0],
                                    ['M 17.07726 -16.53308 Q 40.36634 -16.15480 60.94279 -23.88266 L '
                                     '60.74428 -15.82381 Q 40.10165 -5.40967 16.87875 -8.47423 Z',
                                     'K',
                                     0],
                                    ['M -61.92040 -1.69208 Q -41.47628 -4.04737 -21.29686 4.34248 L '
                                     '-24.40650 12.35404 Q -41.67480 4.01148 -62.11891 6.36677 Z',
                                     'K',
                                     0],
                                    ['M 16.61406 2.27090 Q 37.12435 -2.77067 60.34725 0.29389 L 57.23760 '
                                     '8.30545 Q 36.92583 5.28817 16.34938 13.01603 Z',
                                     'K',
                                     0],
                                    ['M -53.71636 19.94004 Q -39.02835 14.80390 -27.58232 23.05188 M '
                                     '21.90696 23.85573 Q 39.57228 16.08059 51.08448 21.64229',
                                     None,
                                     1.7],
                                    ['M -6.93970 12.63775 Q -13.09282 25.97459 -1.58062 31.53630',
                                     None,
                                     1.8]],
                          'mouths': {'grin': [['M -45.44615 38.88587 Q -7.79992 47.55942 36.13178 37.52356 L '
                                               '35.60241 59.01383 Q 0.00709 85.30923 -31.55219 65.98512 Z',
                                               '331018',
                                               3.8],
                                              ['M -39.75623 44.35301 Q -7.93226 52.93199 30.11100 45.48784 L '
                                               '23.95788 58.82469 Q -8.46163 74.42225 -34.19864 55.19271 Z',
                                               'W',
                                               0],
                                              ['M -29.10425 84.83638 Q -3.10256 93.32080 23.49468 77.62866',
                                               None,
                                               1.7]]},
                          'reference_frame': 432,
                          'reference_crown_y': 397.3137368194311,
                          'view': 'native 2D drawing from measured source view; crown/source-anchor retained',
                          'crown_bind_offset_local': [0.004640804107391259, -0.18839850159284693],
                          'crown_bind_delta_px': -0.07013353703189296}}

BODY={'turned': [['M -81.76100 145.59967 Q -22.01258 131.30579 50.31447 174.18744 L 84.90566 227.78949 L 62.89308 '
             '370.72832 L 47.16981 431.47732 Q -18.86792 488.65284 -91.19497 452.91814 L -110.06289 '
             '406.46302 L -97.48428 302.83238 L -106.91824 231.36296 Z',
             'G',
             7],
            ['M -81.76100 149.17314 L -44.02516 149.17314 L -59.74843 263.52420 L -69.18239 381.44873 L '
             '-56.60377 463.63855 Q -84.90566 463.63855 -100.62893 417.18343 L -88.05031 302.83238 '
             '-100.62893 227.78949 Z',
             'GL',
             0],
            ['M -62.89308 142.02620 L -69.18239 177.76091 -22.01258 213.49561 -31.44654 170.61396 Z', 'G', 4],
            ['M 34.59120 149.17314 L 69.18239 177.76091 53.45912 242.08338 6.28931 199.20173 Z', 'G', 4],
            ['M -47.16981 149.17314 L -15.72327 163.46702 22.01258 149.17314 -9.43396 202.77520 Z', 'K', 0]],
 'front': [['M -81.76100 113.43844 Q -22.01258 95.57108 37.73585 134.87926 L 66.03774 188.48132 L 50.31447 '
            '306.40585 L 34.59120 438.62426 Q -25.15723 485.07937 -110.06289 435.05079 L -125.78616 '
            '395.74261 L -110.06289 274.24461 L -113.20755 188.48132 Z',
            'G',
            7],
           ['M -81.76100 117.01191 L -44.02516 113.43844 L -66.03773 249.23032 L -69.18239 381.44873 L '
            '-50.31446 460.06508 Q -100.62893 460.06508 -116.35220 402.88955 L -100.62893 274.24461 '
            '-103.77358 177.76091 Z',
            'GL',
            0],
           ['M -62.89308 106.29149 L -81.76100 142.02620 -44.02516 195.62826 -31.44654 145.59967 Z', 'G', 4],
           ['M 18.86793 109.86497 L 50.31447 145.59967 34.59120 199.20173 -3.14465 156.32008 Z', 'G', 4],
           ['M -53.45912 113.43844 L -25.15723 131.30579 15.72327 117.01191 -22.01258 177.76091 Z', 'K', 0]]}

EXPOSURES={'low_turn': {'frames': [414, 415],
              'head': 'guest.high_turn.v01',
              'body': 'turned',
              'sample': 414,
              'arms': [{'shoulder': [-91.19496718213381, 156.32008239381665],
                        'elbow': [-176.1006275594923, 217.06908182206135],
                        'wrist': [-210.69182252804575, 238.50990514967714],
                        'kind': 'gesture',
                        'rot': -1.9,
                        'hand_scale': 0.98,
                        'source_points': {'shoulder': [270, 485], 'elbow': [243, 502], 'wrist': [232, 508]}},
                       {'shoulder': [84.9056617486838, 199.20172904904823],
                        'elbow': [78.61635357258318, 360.00790400616654],
                        'wrist': [40.8805045159794, 388.5956684429876],
                        'kind': 'explain',
                        'rot': -0.8,
                        'hand_scale': 0.98,
                        'source_points': {'shoulder': [326, 497],
                                          'elbow': [324, 542],
                                          'wrist': [312, 550]}}]},
 'inward_outward': {'frames': [416, 425],
                    'head': 'guest.high_threequarter.v01',
                    'body': 'front',
                    'sample': 423,
                    'arms': [{'shoulder': [-78.61635082993254, 131.30578851159825],
                              'elbow': [-125.78616215068726, 217.06908182206135],
                              'wrist': [-113.20754579848601, 267.09766958649817],
                              'kind': 'gesture',
                              'rot': 2.8,
                              'hand_scale': 0.82,
                              'source_points': {'shoulder': [274, 478],
                                                'elbow': [259, 502],
                                                'wrist': [263, 516]}},
                             {'shoulder': [69.18239130843223, 131.30578851159825],
                              'elbow': [113.20754854113663, 267.09766958649817],
                              'wrist': [160.37735986189136, 263.52419903189553],
                              'kind': 'gesture',
                              'rot': 1.35,
                              'hand_scale': 1.02,
                              'source_points': {'shoulder': [321, 478],
                                                'elbow': [335, 516],
                                                'wrist': [350, 515]}}]},
 'wide_palms': {'frames': [426, 427],
                'head': 'guest.high_threequarter.v01',
                'body': 'front',
                'sample': 423,
                'arms': [{'shoulder': [-81.76100491798286, 131.30578851159825],
                          'elbow': [-157.2327030311904, 206.34867015825347],
                          'wrist': [-157.2327030311904, 256.37725792269026],
                          'kind': 'gesture',
                          'rot': 2.95,
                          'hand_scale': 0.88,
                          'source_points': {'shoulder': [273, 478],
                                            'elbow': [249, 499],
                                            'wrist': [249, 513]}},
                         {'shoulder': [69.18239130843223, 131.30578851159825],
                          'elbow': [132.07547306943852, 267.09766958649817],
                          'wrist': [198.11320891849513, 259.9507284772929],
                          'kind': 'gesture',
                          'rot': 1.3,
                          'hand_scale': 1.02,
                          'source_points': {'shoulder': [321, 478],
                                            'elbow': [341, 516],
                                            'wrist': [362, 514]}}]},
 'raised_palms': {'frames': [428, 432],
                  'head': 'guest.high_front.v01',
                  'body': 'front',
                  'sample': 432,
                  'arms': [{'shoulder': [-94.33962127018411, 127.73231795699562],
                            'elbow': [-207.54716843999543, 109.86496518398248],
                            'wrist': [-261.00628793685075, 27.67514242812199],
                            'kind': 'spread',
                            'rot': -0.35,
                            'hand_scale': 1.1,
                            'source_points': {'shoulder': [269, 477],
                                              'elbow': [233, 472],
                                              'wrist': [216, 449]}},
                           {'shoulder': [66.03773722038191, 124.158847402393],
                            'elbow': [163.52201394994165, 170.61396461222716],
                            'wrist': [220.12578753484732, 91.99761241096932],
                            'kind': 'spread',
                            'rot': 0.35,
                            'hand_scale': 1.1,
                            'source_points': {'shoulder': [320, 476],
                                              'elbow': [351, 489],
                                              'wrist': [369, 467]}}]}}

def _emit(paths):
    for path,color,width in paths:
        ink.p(path,getattr(ink,color,color) if color is not None else None,width)


def _head(profile,mouth):
    data=HEADS[profile]
    # Each view shares the existing native crown anchor. This constant local
    # authoring offset is below one source pixel; it is not a runtime screen fit.
    ink.push(*data.get('crown_bind_offset_local',(0,0)))
    _emit(data['paths'])
    _emit(data['mouths'].get(mouth,[]))
    ink.pop()


def _anatomy(arm):
    # Camera-plane view distances retain the existing0.88 vertical projection.
    # Positive hidden-depth solutions demonstrate fixed181/171 anatomy; these
    # are drawing guides, not a claim that a3D character mesh was constructed.
    points=[(arm[k][0],arm[k][1]*.88) for k in ('shoulder','elbow','wrist')]
    upper=math.dist(points[0],points[1]);lower=math.dist(points[1],points[2])
    if not upper<181 or not lower<171:raise ValueError(('unreachable S15 projected arm',upper,lower))
    ez=math.sqrt(181**2-upper**2);wz=ez-math.sqrt(171**2-lower**2)
    chain=[(*points[0],0),(*points[1],ez),(*points[2],wz)]
    return {'projected_lengths':[upper,lower],'fixed_lengths':[181,171],
            'hidden_depth_inference':[0,ez,wz],
            'max_length_error':max(abs(math.dist(chain[0],chain[1])-181),abs(math.dist(chain[1],chain[2])-171))}


@contextmanager
def _view(role,spec,mouth):
    saved_face,saved_arm,saved_path=ink.face,ink.arm,ink.p
    saved_actor=pair.actor
    pending=[]
    body_started=False
    def face(*args,**kwargs):
        return _head('host.rear_high_angle.v01' if role=='Host' else spec['head'],mouth)
    def path(source,color=None,width=0,outline=ink.K):
        nonlocal body_started
        if role=='Guest':
            if source.startswith('M-92 123 Q-16 92 92 123'):
                body_started=True
                for p,c,w in BODY[spec['body']]:saved_path(p,getattr(ink,c,c),w)
                return
            if source.startswith(('M-92 126 L-31 110','M-96 242 L-90 425',
                                  'M-40 62 L-39 114','M-32 113 L30 112',
                                  'M-46 76 L-62 99','M41 80 L57 100',
                                  'M87 149 Q126 170','M95 239 Q103 220')):
                return
        return saved_path(source,color,width,outline)
    def arm(a,e,w,side,g,kind,rotation,front=False,hand_scale=1):
        if role!='Guest':return saved_arm(a,e,w,side,g,kind,rotation,front,hand_scale)
        view=spec['arms'][0 if side<0 else 1]
        aa,ee,ww=(view[k] for k in ('shoulder','elbow','wrist'))
        matrix=tuple(ink.ctx.get_matrix())
        # Sleeve and elbow remain behind the shirt. Only the anatomically
        # connected bare forearm/palm is replayed in front, as source shows.
        saved_arm(aa,ee,ww,side,g,None,view['rot'],front,view['hand_scale'])
        pending.append((view,side,g,matrix))
    def actor(*args,**kwargs):
        value=saved_actor(*args,**kwargs)
        if role=='Guest':
            if not body_started:raise ValueError('S15 garment view did not match retained native body path')
            for view,side,g,matrix in pending:
                ink.ctx.save();ink.ctx.set_matrix(type(ink.ctx.get_matrix())(*matrix))
                e,w=view['elbow'],view['wrist']
                ink.taper(e,w,27.45,19.4,ink.K,False)
                ink.taper(e,w,24,16,ink.BR,False)
                ink.hand(*w,view['rot'],view['kind'],-side,True,.94*view['hand_scale'])
                ink.ctx.restore()
        return value
    try:
        ink.face,ink.arm,ink.p=face,arm,path
        pair.actor=actor
        yield
    finally:
        ink.face,ink.arm,ink.p=saved_face,saved_arm,saved_path
        pair.actor=saved_actor


def act(f,notes):
    if not 414<=f<=432:raise ValueError(('S15 view called outside its shot',f))
    name,spec=next((name,spec) for name,spec in EXPOSURES.items() if spec['frames'][0]<=f<=spec['frames'][1])
    mouth='closed' if 416<=f<=417 else 'grin'
    original_player=pair.player
    saved_viseme=ink.viseme
    anchors=[]
    def player(*args,**kwargs):
        values=list(args);role=values[1]
        anchors.append({'role':role,'world_root':list(values[2]),'scale':values[3],
                        'view_y':kwargs.get('view_y',1),'legs':kwargs.get('legs')})
        if role=='Guest':
            sample=spec['sample']
            values[4]=-.30 if sample==414 else -.45 if sample==423 else 0
            kwargs=dict(kwargs,tilt=.17 if sample==414 else .07 if sample==423 else -.02,
                        head_offset=(0,32) if sample==414 else (0,0) if sample==423 else (-18,0),
                        blink_override=0)
        with _view(role,spec,mouth):return original_player(*values,**kwargs)
    try:
        pair.player=player;ink.viseme=mouth
        pair.reverse(f,notes)
    finally:
        pair.player=original_player;ink.viseme=saved_viseme
    notes[-1]['action']='reverse high-angle source exposure: '+name
    notes[-1]['s15_native_view']={'version':VERSION,'exposure_id':name,'source_hold':spec['frames'],
        'head_view':spec['head'],'Host_head_view':'host.rear_high_angle.v01','mouth_family':mouth,
        'source_mouth_holds':[[414,415,'teeth'],[416,417,'closed'],[418,432,'teeth']],
        'world_roots_and_sole_recipe':anchors,'camera_and_context':'UNCHANGED',
        'arm_source_points':[arm['source_points'] for arm in spec['arms']],
        'fixed_projected_arm_guides':[_anatomy(arm) for arm in spec['arms']],
        'layering':'native sleeves behind garment, connected bare forearms and palms in front; no masks',
        'source_crown_timing':'414–415 and428–432 retain aligned endpoint crown; source416 switches to the held middle view earlier than old interpolation',
        'status':'CANDIDATE_NATIVE_GITHUB_QA_REQUIRED; no release or similarity claim'}
