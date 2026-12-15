"""Source-specific rear seated S16 owner, prepared for native actor QA.

All source frames293--332 were inspected. One rear pose remains held while
its source scale and observed dusk colours change. No eye, hidden foot,
anatomical hip or hand grip is inferred from the rear silhouette.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke
from .owner_seated_tracks_r03 import placement_at, receipt_at, palette_at, DATA_SHA256 as SEATED_TRACK_SHA256

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
REVISION = "CAR_V01_S16_REAR_SEATED_R05_READABLE_HAND_PENDING_NATIVE_QA"
AVAILABLE_CANONICAL_FRAMES = [309]


def rear_seated_touch():
    """Native editable contours authored against source F309, canvas540x960."""
    s=shape
    return [
        s("S16 far bent leg occluded fragment", "M 87 653 L 97 657 L 100 686 L 93 694 L 85 687 C 81 678 82 664 87 653 Z", "ink", 1, "far_leg", 2.4),
        s("S16 near bent upper leg", "M 187 621 C 193 629 200 632 202 638 L 204 661 C 202 667 197 671 188 676 L 181 658 Z", "grey", 2, "near_leg", 3.8),
        s("S16 near folded lower leg", "M 188 677 L 205 668 C 205 681 201 690 194 694 L 184 698 L 180 690 Z", "grey_lit", 3, "near_leg", 3.7),
        s("S16 seated lower body dark outline", "M 95 698 L 188 701 L 188 711 C 177 721 152 730 139 730 C 122 729 104 723 95 713 Z", "ink", 4, "body"),
        s("S16 seated torso and unchanged free arm", "M 100 509 C 114 500 130 499 145 502 C 164 503 176 508 180 518 L 185 536 L 190 591 L 187 624 L 190 698 C 191 706 184 711 175 714 C 155 719 129 713 110 714 C 101 713 97 708 95 702 L 91 659 C 77 651 62 640 54 630 C 48 624 48 618 52 609 C 59 587 72 562 83 550 L 100 542 Z", "red", 8, "body", 3.2),
        s("S16 independently rigid upper sleeve", "M 178 532 L 198 541 C 207 553 217 566 224 574 L 236 585 L 241 610 C 226 607 205 600 190 591 L 184 580 Z", "red", 8.4, "raised_upper_arm"),
        s("S16 independently rigid lower sleeve", "M 224 574 C 236 561 248 542 259 530 L 282 543 C 270 565 253 595 241 610 L 231 602 Z", "red", 8.6, "raised_forearm"),
        s("S16 upper sleeve underside", "M 187 574 L 195 583 C 209 591 225 596 239 600 L 241 608 C 224 604 203 598 190 589 Z", "red_shade", 9.4, "raised_upper_arm"),
        s("S16 lower sleeve underside", "M 239 600 C 251 584 264 562 273 542 L 280 546 C 268 571 252 597 240 608 L 234 603 Z", "red_shade", 9.6, "raised_forearm"),
        stroke("S16 upper sleeve exposed edges", "M 185 536 L 198 541 C 207 553 217 566 224 574 M 241 610 C 226 607 205 600 190 591", 10.4, "raised_upper_arm", 3.2),
        stroke("S16 lower sleeve exposed edges", "M 224 574 C 236 561 248 542 259 530 M 282 543 C 270 565 253 595 241 610", 10.6, "raised_forearm", 3.2),
        s("S16 source back cloth shadow plane", "M 109 548 L 127 544 L 140 553 L 147 570 C 154 604 160 647 165 679 L 173 711 C 154 716 130 710 111 711 L 101 703 L 96 606 L 92 589 Z", "red_shade", 9, "body"),
        s("S16 collar upper cloth plane", "M 101 510 C 116 503 130 502 146 505 C 161 506 173 509 177 515 L 181 526 L 181 535 C 164 531 153 535 142 535 L 130 532 L 121 526 L 101 529 Z", "red_collar", 11, "body"),
        stroke("S16 free arm inner fold", "M 89 605 C 91 621 91 641 91 659", 12, "body", 2.9),
        stroke("S16 short left lower sleeve edge", "M 90 658 L 92 683", 12.2, "body", 2.0),
        s("S16 rear exposed neck strip", "M 105 498 C 126 491 154 494 182 503 L 182 511 C 156 502 129 499 105 506 Z", "neck", 17, "neck", 1.6),
        s("S16 rear skull and angular crown", "M 100 465 C 101 456 109 450 116 446 C 129 442 145 441 158 443 C 166 448 177 461 184 470 L 182 502 C 156 494 128 491 105 500 L 103 502 Z", "hair", 20, "head", 2.0),
        s("S16 rear hair lower shade", "M 102 478 C 122 472 156 474 183 481 L 181 500 C 157 491 128 492 105 499 L 104 500 Z", "hair_shade", 21, "head"),
        s("S16 open panel palm rounded fingers", "M 260 530 C 260 526 262 524 265 522 L 268 516 C 270 511 274 507 277 506 C 279 505 282 506 281 509 L 276 517 C 280 511 284 505 287 505 C 290 504 292 507 290 510 L 283 519 C 287 515 291 512 293 513 C 296 513 297 515 294 518 L 287 525 C 291 522 294 519 296 520 C 299 523 292 530 288 533 L 279 539 Z", "skin", 30, "rear_panel_hand", 1.2),
        stroke("S16 thumb bend visible on palm", "M 266 520 C 265 525 263 527 261 528", 31, "rear_panel_hand", .8),
        stroke("S16 middle finger separation", "M 281 509 C 276 515 273 520 272 523", 31, "rear_panel_hand", .85),
        stroke("S16 ring finger separation", "M 290 511 C 284 516 281 520 278 524", 31, "rear_panel_hand", .85),
        stroke("S16 little finger separation", "M 294 519 L 284 527", 31, "rear_panel_hand", .85),
        s("S16 narrow cuff at panel palm", "M 259 529 L 280 538 L 278 542 L 257 533 Z", "ink", 32, "rear_panel_hand"),
    ]


def get_pose_spec(shot_id,frame):
    if (shot_id!="V01_S16" or isinstance(frame,bool) or not isinstance(frame,(int,float))
            or int(frame)!=frame or not 293<=frame<=332):
        return None
    frame=int(frame)
    evidence=receipt_at(frame)
    return {
        "factory":rear_seated_touch,"reference_frame":309,"frames":[293,332],
        "drawing_id":"owner_s16_rear_seated_touch","source_sha256":SOURCE_SHA256,
        "view":"rear_seated_open_palm_on_screen_right_rear_quarter",
        "expression":"rear_head_face_and_eyes_not_visible",
        "head_pivot":[142,501],"body_pivot":[130,730],
        "eye_centres_canvas":{},
        "head_landmarks_canvas":{"crown":[140,443],"back_nape":[142,499],"neck":[142,502]},
        "contact_landmarks_canvas":{"seated_body_base_outline":[130,730],"rear_panel_palm":[287,522]},
        "contact_groups":{"seated_body_base_outline":"body","rear_panel_palm":"rear_panel_hand"},
        "contact_layers":{"seated_body_base_outline":4,"rear_panel_palm":30},
        "support_status":"VISIBLE_SEATED_CLOTH_OUTLINE_TO_NATIVE_GROUND_CANDIDATE_PELVIS_AND_HIDDEN_FEET_UNRESOLVED",
        "gaze_status":"REAR_HEAD_ONLY_NO_VISIBLE_EYES_OR_PUPIL_TARGET_CLAIM",
        "depth_anchor":"beach_sit",
        "native_dependencies":["beach_sit","rear_panel_touch"],
        "contact_binding_status":"NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS",
        "seated_support_outline":{"landmark":"seated_body_base_outline","group":"body"},
        "ground_surface":"Coastal level foreground",
        "ground_source_evidence":{
            "kind":"SOURCE_VISIBLE_BODY_BASE_OUTLINE_NOT_HIP_OR_SOLE",
            "observed_reference_frame":309,"reference_body_base_canvas":[130,730],
            "retained_native_guide":"beach_sit","retained_native_guide_source":"video01.beach_contacts",
            "hidden_feet_visible":False,"anatomical_pelvis_position_claimed":False,
        },
        "native_plane_contacts":[{
            "landmark":"rear_panel_palm","group":"rear_panel_hand","clearance_m":.0015,
            "surface":{"owner_root":"V01_E46_ROOT","source_part_contains":"/door_4/",
                       "topology_counts":[5889,8117,24351],"triangles_only":True}}],
        "source_panel_contact_evidence":{
            "retained_guide":"rear_panel_touch","source_guide_triangle_index":5479,
            "reference_source_footprint_canvas":[287,522],"observed_source_frames":[309,329],
            "guide_is_not_final_hand_binding":True,
        },
        "articulated_panel_contact":{
            "kind":"BOUNDED_NATIVE_TWO_LINK_WITH_READABLE_RIGID_PALM_AND_EDGE_CONTACT",
            "readable_rigid_hand":{
                "kind":"SOURCE_READABLE_RIGID_PALM_WITH_ACTUAL_OUTER_EDGE_CONTACT",
                "method_contact_placement_r06":{'diagnostic_frames': [309], 'rotation_euler_car_xyz_degrees': [17.499828617349163, 40.27341097360937, -75.00145469654666], 'translation_car_local_m': [-0.010593584128361056, -0.03310478850281287, -0.04538827777734478], 'maximum_translation_m': 0.075, 'pressure_pads_canvas': {'palm_heel': [274.0, 533.0], 'middle_pad': [287.0, 507.0], 'little_pad': [293.0, 523.0]}, 'scope': 'BOUND_CANDIDATE_FOR_F309_NATIVE_REVIEW_NO_POSE_OR_MOTION_ACCEPTANCE'},
                "method_heel_support_r07":{'diagnostic_frame_range': [293, 332], 'source_track_sha256': SEATED_TRACK_SHA256, 'rotation_euler_car_xyz_degrees': [-3.0527532409617204, 17.189522197353398, -53.02719796935239], 'translation_car_local_m': [-0.0017452626081679787, -0.026615636151470733, -3.468228391057199e-05], 'maximum_translation_m': 0.075, 'heel_canvas': [283.5, 530.0], 'contact_radius_m': 0.0015, 'taper_radius_m': 0.007, 'baseline_thickness_m': 0.0002, 'maximum_heel_thickness_m': 0.015, 'heel_clearance_m': 0.0007, 'maximum_heel_mesh_edge_m': 0.00125, 'minimum_contact_patch_area_m2': 1e-06, 'minimum_heel_inside_front_margin_canvas': 0.5, 'minimum_projected_area_fraction': 0.75, 'minimum_transverse_width_fraction': 0.75, 'maximum_wrist_displacement_canvas': 8.0, 'maximum_elbow_displacement_canvas': 8.0, 'maximum_required_hand_displacement_canvas': 12.0, 'readability_landmarks_canvas': {'heel_axis': [280.0, 535.5], 'thumb': [265.0, 522.0], 'index': [277.0, 508.0], 'middle': [287.0, 507.0], 'little': [293.0, 523.0]}, 'scope': 'S16_SOURCE_HELD_HEEL_CONTACT_DIAGNOSTIC_ONLY_R05_PRODUCTION_RETAINED'},
                "rotation_about_car_up_degrees":-50.,
                "maximum_outward_translation_m":.06,
                "minimum_geometry_clearance_m":.0002,
                "target_geometry_clearance_m":.0007,
                "maximum_pressure_edge_gap_m":.0035,
                "maximum_visible_noncontact_skin_gap_m":.12,
                "minimum_index_middle_projected_spacing_fraction":.70,
                "pressure_edge_source_canvas_bounds":[291.,518.,298.,530.],
                "visible_skin_landmarks_are_all_pressure_pads":False,
                "source_anatomy_is_metric_ground_truth":False,
            },
            "shoulder_canvas":[187.,563.],"elbow_canvas":[232.,591.],"wrist_canvas":[269.,535.],
            "palm_pivot_canvas":[276.,527.],
            "upper_arm_group":"raised_upper_arm","forearm_group":"raised_forearm","hand_group":"rear_panel_hand",
            "source_joint_layers":{"shoulder":8.4,"elbow":8.4,"forearm_elbow":8.6,"wrist":8.6},
            "surface":{"owner_root":"V01_E46_ROOT","source_part_contains":"/door_4/",
                       "topology_counts":[5889,8117,24351],"triangles_only":True},
            "required_surface_samples_canvas":{"thumb_pad":[265.,522.],
                "index_pad":[277.,508.],"middle_pad":[287.,507.],"ring_pad":[292.,515.],
                "little_pad":[293.,523.],"palm":[276.,527.],"palm_outer":[285.,531.]},
            "virtual_joint_targets_canvas":{"wrist":[269.,535.]},
            "virtual_wrist_target_is_surface_contact_claim":False,
            "noncontact_rigid_wrist_cloth_shapes":["S16 narrow cuff at panel palm"],
            "noncontact_wrist_cloth_follows":"RIGID_HAND_ROTATION_AT_SHARED_IK_WRIST_NO_SHAPE_CHANGE",
            "maximum_noncontact_wrist_cloth_displacement_canvas":28.,
            "maximum_wrist_displacement_canvas":24.,"maximum_elbow_displacement_canvas":24.,
            "maximum_required_hand_displacement_canvas":28.,
            "all_contact_skin_vertices_use_evaluated_surface_proximity":True,
            "visible_skin_uses_rigid_pose_and_collision_clearance_not_blanket_surface_projection":True,
            "noncontact_wrist_cloth_requires_native_collision_and_visibility_witness":True,
            "all_required_contact_samples_require_camera_ray_backing":False,
            "required_surface_samples_semantics":"RETAINED_SOURCE_SKIN_LANDMARKS_NOT_PRESSURE_PADS",
            "actual_pressure_edge_requires_evaluated_geometry_contact":True,
            "source_arm_lengths_inferred_from_grounded_art_plane":True,
            "source_metric_anatomy_recovered":False,"native_contact_pass":False,
        },
        "measured_placement":placement_at(frame),"placement_evidence":evidence,
        "palette":palette_at(frame),"native_visibility_flags":{"visible_shadow":True},
        "warning":"Grounded cloth outline and open palm tangent are native candidates. Native arm articulation preserves source-derived 3D segment lengths and reports screen deviation. Seated pelvis/leg anatomy, contact shadow, dusk palette and temporal contact need native image QA.",
        "native_visual_pass":False,"native_motion_pass":False,"native_contact_binding_checked":False,
    }

