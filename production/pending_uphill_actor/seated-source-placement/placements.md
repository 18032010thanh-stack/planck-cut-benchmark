# Visible source placement guides

Approximate **1080×1920**, top-left-origin pixel coordinates. Boxes include visible hair/face, excluding neck where distinguishable. Cropped boxes describe only the visible fragment. Values are manually estimated and rounded to 5 px; use roughly ±20 px for clear heads/neck and ±30–35 px for broad sleeves or blurred F320. These are source guides, not a native-camera fit.

Shoulder coordinates below are **visible garment/sleeve outline guides**, not hidden skeletal centers. A dash means no reliable point.

| Frame | Actor | Visible head box `[l,t,r,b]` | Neck base | Shoulder outline guides | Limit |
|---|---|---|---|---|---|
| F1 | red_driver | [395, 685, 635, 985] | [535, 975] | console_side: [445, 1030]; wheel_side: [620, 975] | medium |
| F1 | older_passenger | [0, 510, 310, 1090] | [75, 1145] | console_side: [270, 1195]; outer_side: — | crop left |
| F57 | red_driver | [0, 530, 185, 1125] | — | console_side: —; wheel_side: — | crop left |
| F57 | older_passenger | [815, 345, 1080, 1045] | — | console_side: —; outer_side: — | crop right |
| F60 | red_driver | [0, 530, 185, 1125] | — | console_side: —; wheel_side: — | crop left |
| F60 | older_passenger | [790, 335, 1080, 1050] | — | console_side: —; outer_side: — | crop right |
| F66 | red_driver | [380, 655, 715, 1130] | [540, 1130] | screen_left: [345, 1145]; screen_right: [705, 1145] | medium |
| F100 | older_passenger | [340, 600, 840, 1115] | [415, 1120] | screen_left: [165, 985]; screen_right: [595, 1240] | medium |
| F144 | red_driver | [390, 675, 705, 1125] | [540, 1125] | screen_left: [345, 1145]; screen_right: [705, 1145] | medium |
| F167 | red_driver | — | — | screen_left: —; screen_right: — | medium |
| F320 | older_passenger | [305, 505, 990, 1125] | [510, 1135] | screen_left: [175, 1080]; screen_right: [655, 1205] | low_to_medium |

## Visible arm/hand guides

Elbow values identify a visible sleeve-bend region; wrist values identify the skin/cuff boundary. Contact labels stay limited to what is visible.

| Frame | Actor / visible arm | Elbow guide | Wrist | Hand box | Visible hand center | Contact / overlap |
|---|---|---|---|---|---|---|
| F1 | red_driver / console_side | [505, 1215] | [645, 1335] | [630, 1305, 745, 1415] | [685, 1355] | visible_knob_overlap_grasp_candidate @ [680, 1395] |
| F1 | red_driver / wheel_side | — | [850, 950] | [840, 915, 900, 980] | [875, 945] | hand_rim_overlap @ [890, 945] |
| F1 | older_passenger / console_side | [390, 1385] | [470, 1410] | [455, 1380, 565, 1445] | [515, 1415] | hand_rest_along_center_armrest_top @ [510, 1435] |
| F57 | red_driver / console_side | [405, 1560] | [555, 1415] | [510, 1300, 610, 1435] | [560, 1375] | open_hand_above_console_no_proven_knob_wrap |
| F57 | red_driver / wheel_side | — | [130, 1040] | [125, 995, 180, 1055] | [155, 1020] | partial_hand_at_upper_left_rim @ [160, 1020] |
| F60 | red_driver / console_side | [405, 1545] | [535, 1385] | [510, 1350, 605, 1415] | [555, 1380] | compact_curled_hand_over_console_contact_unresolved |
| F60 | red_driver / wheel_side | — | [130, 1040] | [125, 995, 180, 1055] | [155, 1020] | partial_hand_at_upper_left_rim @ [160, 1020] |
| F60 | older_passenger / console_side | — | [700, 1395] | [635, 1260, 750, 1410] | [700, 1355] | raised_open_hand_free_of_visible_control |
| F66 | red_driver / screen_right | — | [965, 1425] | [950, 1360, 1080, 1455] | [995, 1410] | partial_hand_behind_near_rim @ [1020, 1380] |
| F144 | red_driver / screen_right | — | [965, 1425] | [950, 1360, 1080, 1460] | [995, 1410] | partial_hand_behind_near_rim @ [1020, 1380] |
| F167 | red_driver / visible_wheel_hand | — | [495, 1145] | [425, 1055, 610, 1175] | [490, 1100] | visible_hand_wrap_around_upper_left_rim @ [550, 1115] |

## Material observations for staging

- **F57 and F60 are distinct source samples.** F57 has a tall open driver console hand. F60 has a compact driver curl and a visible raised open passenger hand near `[700,1355]`. No transition boundary or extra action is inferred.
- **F66/F144:** keep the large wheel arc in front of the torso/arms. The screen-right hand is only partly visible; elbows and the opposite wrist/hand are not measured.
- **F167:** only the forearm/hand is measurable. It wraps the upper-left rim; do not invent head/shoulder/elbow positions from this crop.
- **F100/F320:** passenger head and torso sit against the plaid seat context. The source view is rolled; F320 is additionally blurred. Hands/hidden joints have no point assignments.
- Seated support relationships are visible, but exact seat/back compression, foot/pedal contact, hidden bends and 3D contact depth are not measured.

The JSON contains per-actor occlusion notes and confidence. Environment and Dream/Character Master gates remain unchanged. No actor, scene, render or production changes were made.
