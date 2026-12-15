"""Source-authored S23 rear seller: two poses, not one warped drawing.

F500--501 retain the closed stance and turned rear head. AtF502 the source
cuts to a squared rear head and open stance, then holds that artwork while
camera magnification changes. All34 source frames supplied one uniform
placement each. Head centroid is an independent placement holdout.
No source raster, generated image, invented eye or gait enters production.
"""
from __future__ import annotations
import json
from pathlib import Path
from .artwork_r01 import shape,stroke

SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PALETTE={'red':'D71A00','red_lit':'E6411F','red_shade':'C51200',
         'hair':'301A12','hair_shade':'38221A','skin':'DFA68C',
         'skin_shade':'E2AB92','grey':'6B6B6B','grey_lit':'787878','shoe':'A1A1A1'}


def closed_stance500():
    s=shape
    return [
        s('S23 closed far shoe','M 14 911 L 49 909 L 58 917 L 58 936 C 44 941 28 944 17 939 L 13 929 Z','shoe',1,'far_shoe',3.8),
        s('S23 closed near shoe','M 54 909 L 107 887 L 118 887 C 129 889 134 898 133 911 L 133 926 C 111 936 83 946 64 942 L 58 937 Z','shoe',2,'near_shoe',4.2),
        s('S23 closed continuous trousers','M 22 739 L 94 741 L 104 782 L 113 812 L 112 867 L 116 874 L 116 898 C 109 912 85 921 59 919 L 56 911 C 44 917 30 922 18 918 L 14 908 L 14 891 L 20 879 L 25 850 L 28 831 L 26 810 Z','grey',3,'legs',3.7),
        s('S23 closed trouser left light plane','M 24 744 L 32 747 L 36 824 L 32 849 L 26 882 L 21 896 L 21 914 L 17 914 L 17 891 L 23 876 L 27 848 L 31 831 Z','grey_lit',4,'legs'),
        s('S23 closed centre trouser plane','M 53 768 L 60 783 L 67 816 L 67 838 L 61 873 L 59 916 L 55 915 L 55 886 L 62 840 L 61 815 Z','grey_lit',4.1,'legs'),
        stroke('S23 closed stance thigh crease','M 51 766 L 55 766 L 60 797',5,'legs',1.2),
        s('S23 hanging closed-stance hand','M -3 724 L 15 728 L 15 737 L 19 746 C 20 750 17 752 15 749 L 12 741 L 14 751 C 13 754 10 754 9 750 L 7 741 L 9 751 C 8 755 5 755 4 751 L 1 739 L 1 749 C 0 752 -2 751 -3 747 L -5 739 Z','skin',6,'free_hand',1.3),
        s('S23 tiny turned wrist edge','M 119 641 C 123 640 126 644 125 648 L 122 648 Z','skin',6.2,'raised_hand',1.0),
        s('S23 closed rear hoodie silhouette','M 8 601 L 24 589 L 84 592 L 99 602 L 109 626 L 117 646 C 126 654 128 671 120 678 C 111 687 98 682 93 673 L 94 742 C 76 748 42 746 22 743 L 19 687 L 17 727 C 11 732 1 728 -4 725 L -6 651 L 0 620 Z','red',8,'body',3.5),
        s('S23 closed rear cloth light','M 11 625 L 19 653 L 22 681 L 29 740 L 24 742 L 19 689 L 13 653 L 6 633 Z','red_lit',9,'body'),
        s('S23 closed elbow highlight','M 82 637 C 84 651 91 667 94 672 L 93 666 C 88 654 86 646 85 639 Z','red_lit',9.1,'body'),
        s('S23 turned rear neck','M 29 566 L 89 571 L 91 587 L 80 591 L 45 581 Z','skin',11,'neck',1.8),
        s('S23 turned rear skull','M 23 536 L 98 539 L 95 575 C 91 582 83 584 76 583 L 72 580 C 53 579 35 573 27 563 Z','skin',20,'head',2.3),
        s('S23 turned rear head light plane','M 26 542 L 30 544 L 31 558 C 35 566 42 571 50 574 C 41 572 33 567 28 562 Z','skin_shade',21,'head'),
        s('S23 turned source angular hair','M 18 509 L 27 492 L 93 494 L 103 511 L 99 541 C 75 543 49 542 24 541 L 25 560 L 22 557 L 18 536 Z','hair',24,'head',2.5),
        s('S23 turned crown side plane','M 20 511 L 29 495 L 38 496 L 29 513 L 24 540 L 21 534 Z','hair_shade',25,'head'),
        stroke('S23 turned visible ear crease','M 93 547 C 89 551 88 558 90 561 C 93 560 95 554 95 549',26,'head',1.0),
        s('S23 closed back hood fold','M 6 585 C 18 580 25 577 34 577 L 66 579 L 90 586 L 90 600 C 72 610 56 620 39 620 C 27 620 17 616 13 609 Z','red',28,'collar',2.4),
        s('S23 closed hood shoulder light','M 9 586 L 28 580 L 39 581 L 34 591 L 18 595 L 16 607 L 11 598 Z','red_lit',29,'collar'),
    ]


def open_stance502():
    s=shape
    return [
        s('S23 open far shoe cropped at source bottom','M 0 925 L 48 927 L 54 937 L 52 962 C 37 972 12 971 3 958 L -3 941 Z','shoe',1,'far_shoe',4.0),
        s('S23 open near shoe','M 59 923 L 119 901 L 127 902 C 137 905 138 915 137 938 C 114 950 85 963 65 958 L 61 949 Z','shoe',2,'near_shoe',4.3),
        s('S23 open continuous trouser silhouette','M 19 752 L 95 752 L 109 793 L 121 822 L 122 837 L 119 881 L 123 888 L 123 908 C 119 924 89 937 64 934 L 59 928 L 58 910 L 64 892 L 70 843 L 69 828 L 61 808 L 57 788 L 59 818 L 56 869 L 54 926 C 51 940 35 947 20 944 C 9 943 1 936 -1 924 L -1 906 L 5 895 L 11 835 L 15 785 Z','grey',3,'legs',3.7),
        s('S23 open left trouser light plane','M 21 758 L 27 761 L 22 819 L 18 868 L 13 901 L 12 927 L 5 934 L 1 922 L 1 907 L 8 893 L 14 835 Z','grey_lit',4,'legs'),
        s('S23 open inner near shin light','M 62 803 L 73 825 L 74 840 L 68 879 L 61 909 L 64 931 L 59 926 L 59 910 L 65 891 L 71 843 L 70 827 Z','grey_lit',4.1,'legs'),
        stroke('S23 open crotch crease','M 53 782 L 57 781 L 61 791',5,'legs',1.2),
        s('S23 open stance relaxed visible hand','M -3 740 L 12 743 L 12 753 C 14 759 13 762 11 762 L 8 754 L 9 765 C 8 769 5 769 4 766 L 2 756 L 3 766 C 1 771 -2 770 -3 766 L -5 756 L -5 764 C -8 769 -11 763 -10 756 L -9 744 Z','skin',6,'free_hand',1.2),
        s('S23 open rear hoodie silhouette','M 8 611 L 26 596 L 85 600 L 103 613 L 112 638 L 129 675 C 132 685 125 691 116 691 C 107 691 100 685 95 675 L 96 752 C 77 759 44 757 19 754 L 15 699 L 14 741 C 8 745 -2 743 -7 740 L -8 661 L -2 627 Z','red',8,'body',3.7),
        s('S23 open back cloth light','M 8 643 L 15 669 L 19 701 L 24 752 L 20 752 L 15 704 L 11 671 L 5 650 Z','red_lit',9,'body'),
        s('S23 open sleeve soft crease','M 89 650 L 93 666 L 100 680 L 96 675 L 92 663 Z','red_lit',9.1,'body'),
        s('S23 squared rear neck','M 35 574 L 89 579 L 93 595 L 73 597 L 41 586 Z','skin',11,'neck',1.8),
        s('S23 squared rear right ear','M 95 550 C 101 547 101 554 99 560 C 98 565 96 568 93 568 Z','skin',19,'head',1.7),
        s('S23 squared rear head','M 23 544 L 96 545 L 93 580 L 78 587 L 73 585 C 54 582 43 584 34 580 C 27 576 23 568 23 558 Z','skin',20,'head',2.2),
        s('S23 squared rear head light','M 25 548 L 29 549 L 29 565 C 32 574 39 579 48 581 L 37 579 C 29 573 25 565 25 555 Z','skin_shade',21,'head'),
        s('S23 squared angular rear crown','M 20 513 L 31 498 L 85 499 L 100 514 L 96 548 C 77 552 48 551 24 548 L 24 565 L 21 561 Z','hair',24,'head',2.5),
        s('S23 squared crown side plane','M 22 514 L 32 501 L 39 501 L 30 516 L 25 547 L 23 544 Z','hair_shade',25,'head'),
        s('S23 open back hood fold','M 7 592 C 20 585 31 581 43 582 L 66 584 L 91 592 L 91 606 C 75 618 58 628 42 628 C 28 628 17 622 13 614 Z','red',28,'collar',2.5),
        s('S23 open hood shoulder light','M 10 592 L 29 585 L 41 586 L 35 596 L 20 600 L 17 613 L 13 605 Z','red_lit',29,'collar'),
    ]


def get_pose_spec(frame):
    frame=int(frame)
    if not 500<=frame<=533:return None
    data=json.loads((Path(__file__).with_name('S23_SOURCE_PLACEMENT_R03.json')).read_text())
    row=data['frames'][frame-500]
    canonical=row['reference_frame']
    placement={k:row[k]for k in ('scale','rotation_degrees','translation_canvas','pivot_canvas')}
    spec={'reference_frame':canonical,'frames':[500,501]if canonical==500 else[502,533],
          'view':'rear_threequarter_closed_stance'if canonical==500 else'rear_open_stance',
          'expression':'face_not_visible_source_rear_head','factory':closed_stance500 if canonical==500 else open_stance502,
          'drawing_id':'owner_s23_rear_f'+str(canonical),'source_sha256':SOURCE_SHA256,
          'head_pivot':[60.,575.],'body_pivot':[60.,740.],
          'palette':PALETTE,'measured_placement':placement,
          'placement_evidence':{'kind':'ALL_SOURCE_FRAMES_UNIFORM_BODY_REGISTRATION_TWO_OBSERVED_POSES',
             'frame':frame,'canonical_frame':canonical,
             'record':'car_references/characters/S23_SOURCE_PLACEMENT_R03.json',
             'body_boundary_p95_canvas':row['boundary_distance_p95_canvas'],
             'independent_hair_centroid_error_canvas':row['independent_hair_centroid_error_canvas']},
          'depth_anchor':'seller_stand','eye_centres_canvas':{},
          'head_landmarks_canvas':{'crown':[60,493]if canonical==500 else[60,499],
                                   'rear_neck':[61,580]if canonical==500 else[61,585]},
          'contact_landmarks_canvas':{},'contact_groups':{},'contact_layers':{},
          'anatomy_landmarks_canvas':{'shoulder_midpoint':[56,604],'hip_midpoint':[58,745],
                                     'hanging_wrist':[6,727]if canonical==500 else[5,742]},
          'native_dependencies':['seller_stand','Sale sidewalk slab'],
          'contact_binding_status':'NO_VISIBLE_SURFACE_CONTACT',
          'support_status':'SOURCE_LOWEST_SOLE_CONTACTS_CROPPED_AFTER_F501_NO_HIDDEN_GAIT_CLAIM',
          'gaze_status':'REAR_HEAD_NO_VISIBLE_EYES_NO_INVENTED_PUPILS',
          'native_visual_pass':False,'native_motion_pass':False,
          'warning':'Source changes complete pose at502. Uniform image placement is measured; native body silhouette, world occlusion and support require actual review.'}
    if canonical==500:
        spec['contact_binding_status']='NATIVE_GROUNDED_VERTICAL_ART_PLANE'
        spec['ground_sole_landmarks']={'far_sole':[29,941],'near_sole':[80,942]}
        spec['ground_surface']='Sale sidewalk slab'
        spec['support_status']='TWO_VISIBLE_SOLE_RAYS_BIND_VERTICAL_NATIVE_ART_PLANE_PENDING_NATIVE_QA'
        spec['contact_landmarks_canvas']=dict(spec['ground_sole_landmarks'])
        spec['contact_groups']={'far_sole':'far_shoe','near_sole':'near_shoe'}
        spec['contact_layers']={'far_sole':1,'near_sole':2}
    if canonical==502:
        from .s23_owner_crop_depth_r17 import POLICY
        spec['depth_policy']=POLICY
        spec['support_status']='SOURCE_CROPPED_OWNER_ACTUAL_PAVEMENT_VISIBILITY_BOUND_NO_HIDDEN_SOLE_CONTACT'
    return spec
