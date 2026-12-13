# V2 character foundation audit and implementation specification

## Evidence and scope

Baseline source `873c97b4901941c3f4c50ae83be57968be3b90cb`; rendered evidence is run `49018237855`, render commit `f045eb80d2d654e7618a87eaddd8ed1631f52389`. Inspected the supplied corrected pairs directly, with F1 = decoded index 0 and time `(F-1)/24`. This document concerns character drawing, poses, placement, contacts and temporal continuity. An authored change is **not** a visual PASS until GitHub render evidence exists. No reference raster is loaded in character geometry; no AI image generation is used.

## Root causes, decisions and execution

1. **Angle collapse:** `poses.head()` reused the F24 contour but `face()` rebuilt every new expression on the same 200×280 frontal convention. This moved pupils, nose and mouth back toward camera regardless of body pose. Keep F24's accepted drawing and S09's front expression rig. Add `art_v3/views.py` with explicit left/right three-quarter designs and a high view: asymmetric jaw, visible ear, near/far eye widths, nose bridge and shifted mouth axis. Profile drawings already used by S23 remain preserved. Switching a designed left three-quarter to its mirrored right view is allowed; compressing the frontal head is not used as a turn.
2. **Rear proportion error:** rear hair occupies only about 100 source canvas units and its nape about 35, despite a 674-unit figure. A whole-body remap preserved this short head. Redesign crown/nape/hood relationship and upper-body proportions inside the same stable screen convention, preserving camera motion and source bounds API.
3. **Disconnected temple hand:** F255 left cuff ends near `(151,476)`, while its palm terminates near `(184,466)`; these silhouettes do not overlap. A higher head layer further hides the arm. Redraw one continuous raised sleeve reaching the palm, retain a short overlapping wrist, and keep the hand above the forehead with the sleeve behind. Right arm remains connected but needs a matched simpler palm. High-angle head and directed eyes replace the frontal expression.
4. **Floor clipping:** S14 dialogue characters have no `sole_canvas_anchor`. Placement therefore defaults to camera DOF distance, which is unrelated to ground contact. The resulting flat actor intersects pavement and ends at a straight thigh-level cut in the image. Add actual out-of-frame sole anchors for the long trouser drawings. `ground_depth()` accepts off-frame rays; screen composition stays unchanged while world depth becomes physically coherent. Add actual shoe/sole anchors before remapping remote/wide figures.
5. **S17 size/contact:** remote actor is remapped to `(484,358,79,151)` around an extended arm. Merely enlarging that rectangle still pushes its head to x531. In the reference, the arm has returned beside the ribs, the head starts near x509, and the soles lie near y576. Reuse the body and draw a bent remote arm, then map BODY bounds `(331,407,186,636)` to `(500,365,63,210)`. This gives the observed right-edge crop and soles at y575. Solve depth from the sole; camera/facade placement must also be physically consistent. Shutter state and camera are integrated separately by the root agent.
6. **Work-pose squash:** `worker_pose()` uses width-dependent head width and height-dependent head height on strongly nonuniform action bounding boxes (especially F305 `179×234` mapped from `200×380`). Head and neck become an unsupported shallow oval. Design work head proportions from head height, keep short neck overlap, use a downturned three-quarter for sweep/push and a separate body lean. Preserve the small accepted F288 jump silhouette.
7. **Hands:** the S04/S06 open palms have long thin divergent contours. Replace with tapered grouped fingers and a readable thumb, compact palm volume and cuff overlap. The successful F24 biceps grips and S23 contact pose are retained. No separate rigid rods for individual fingers.
8. **Remote occlusion:** S16 has a real remote and button in source already; the facade pier hides it in the baseline. Keep the prop, restore foreground depth via sole placement, and retest F439–445. A visible black body, red button and thumb press are mandatory. A wall/camera correction is required if depth alone cannot preserve the intended position.

## Scene acceptance matrix

| Scene / frame | Observation and required result | Implementation and verification |
|---|---|---|
| S01 1–11 | Rear figure: preserve cropped staging, restore crown/nape/hood ratio. | Rear drawing; inspect F7 and whole opening clip. |
| S02 12–35 | F24 successful near-front crossed pose; do not replace. | Regression F24, mouth intervals and biceps grips. |
| S03 36–53 | Rear pose inherits ratio error; falling house camera timing belongs to environment. F50 is not S04. | Same rear design; inspect F36/41/45/50. |
| S04 54–68 | F60 face too frontal and raised hand unnaturally thin. | Left three-quarter head, cupped palm, existing continuous gesture; compare F54/60/68. |
| S05 69–85 | F80 visibly compressed rear head and narrow torso. | Rear artwork with unchanged camera motion; compare F73/80 and whip-pan. |
| S06 86–117 | F100 eyes closed in candidate where source has weighted eyelids; fingers spread too far. | Three-quarter shrug expression and compact palm contours; inspect F89/100/117. |
| S07 118–154 | No actor. | No character change. |
| S08 155–185 | F175 front contour already close; mouth is broader than source. | Preserve front rig/observed mouth timing; check dialogue and dissolve in final. |
| S09 186–199 | F194 grimace close enough to preserve; environmental framing separate. | Regression F194 and 185–199 clip, no unneeded redesign. |
| S10 200–248 | No actor. | No character change. |
| S11 249–262 | F255 detached wrist, frontal gaze and weak kneeling contact. | Connected sleeve, right high three-quarter head, knee anchor; inspect F249/255/262. |
| S12 263–335 | F281 head/feet; F305 shallow head and long exposed neck; F318 requires machine contact. | Work-specific head proportions and downward gaze; replace incorrect inherited montage states with exact263–334 interval table, publish grip anchors for props. Continuous F263–335 clip mandatory. |
| S13 336–366 | Blanket hanging state335–350 contradicts exact source action sequence. | Authored beam stand335–337, crouch338, source-observed roof occlusion339–340, rear roof341–342, hang343–345, floor kneel346–348, standing repair349–351, floor kneel352–353, wall repair354–358, right stride359–361, slip362, fall363–365, machine kneel366. Actual support-plane solve uses sole or raised hand. |
| S14 367–413 | F395 legs cut by pavement, red looking camera, friend fingers too splayed. | Ground ray sole anchors; left three-quarter red; simplify gesture hands if still excessive after render. Inspect F367/395/413 and motion. |
| S15 414–432 | Rear foreground actor and distant friend must obey high-angle perspective. | A dedicated rear high-view drawing exposes side ear/crown and foreshortens hips/knees; existing reverse friend body retained. Inspect F423/428 and real pier occlusion. |
| S16 433–445 | F440 remote exists but is hidden by pier; apparent manual door push is wrong. | Grounded foreground pose, small button motion retained; compare F439/440/444/445. |
| S17 446–475 | F461 actor too small and floating. | Dedicated bent remote arm, correct body rectangle and transformed sole; compare F446/461/475. |
| S18 476–505 | No actor. | No character change. |
| S19 506–531 | Background pair are small; no invisible-detail investment. | Preserve positions and front standing friend, verify sole continuity and scale. |
| S20 532–548 | No actor. | No character change. |
| S21 549–564 | No actor. | No character change. |
| S22 565–581 | No actor. | No character change. |
| S23 582–599 | F588 precontact and F589 contact silhouette already coherent. Burst belongs to finishing stage. | Preserve profile/high-five rig; regression F588/589 and full motion to check hand contact, feet and recoil. |

## Exact S13 contact sequence

Decoded reference evidence: `qa/takeover/character_s13_reference_333_351.jpg`, one-based F333–351, no interpolated frames. Source video at handoff `01_REFERENCE/REFERENCE.mp4`. The frame range is decoded from indices332–350.

| Frames | Time, seconds | Direct observation | Character implementation |
|---|---|---|---|
| 335–337 | 13.917–14.000 | Head above front beam, legs below it; actor stands farther back. | Separate rear standing figure with sole on beam-height support plane. Foreground beam performs actual occlusion. |
| 338 | 14.042 | Crouched figure on roof beam, side head visible. | Dedicated folded-knee/profile drawing. |
| 339–340 | 14.083–14.125 | Clean slab covers the actor completely. | Source-observed no-visible-actor interval, not an invented prolonged hide. |
| 341–342 | 14.167–14.208 | Small worker visible at rear roof opening. | Small rear roof crouch with beam-height knee support. |
| 343–345 | 14.250–14.333 | Raised hand grips beam, body hangs below it. | Grip support anchor binds to beam plane even though body is airborne. |
| 346–348 | 14.375–14.458 | Worker kneels on rear floor. | Folded knees/shoes; floor solve. |
| 349–351 | 14.500–14.583 | Worker stands at rear wall, hands raised. | Rear repair drawing, no hanging body. |
| 352–353 | 14.625–14.667 | Front kneel at left rear floor. | Distinct front-kneeling drawing, full bounds158,486,35,58. |
| 354–356 | 14.708–14.792 | Rear worker repairs left wall, arms spread. | Rear raised-arm drawing, bounds139,461,33,76. |
| 357–358 | 14.833–14.875 | Smaller worker repairs center-left wall, both hands near head. | Raised repair drawing; separate two-frame placement. |
| 359–361 | 14.917–15.000 | Right-facing stride held through the start of the white effect. | Authored right-facing running silhouette; no invented periodic gait. |
| 362 | 15.042 | Worker leans backward and slips. | Separate back-leaning body and bent legs. |
| 363–365 | 15.083–15.167 | Horizontal fall at363;364–365 mostly white. | Flat floor-contact drawing; final white effect owned by finish pipeline. |
| 366 | 15.208 | Kneeling beside returned machines becomes visible through the flash. | Native profile kneel; environment carryover requires integrated check. |

The old `ground_depth()` rejected every upward ray, making elevated contacts impossible even when a valid positive intersection existed. It now rejects only near-parallel rays or intersections behind the camera. A separate `support_canvas_anchor` permits a hanging hand to bind to its beam while retaining actual sole metadata. Ray-plane placement changes depth/scale together; intended screen coordinates remain fixed.

## Quantitative checks and render gates

- Screen silhouette and eyes checked against exact reference frame. Head width/height must not change more than 5% within one held view unless an intentional perspective change is measured.
- Wrist and cuff overlap at least 2 canvas pixels in close shots; no background gap across an intended joint, no seam slicing the limb.
- Floor anchor maps to the actual floor height; limbs cannot disappear at a plane intersection within the visible frame. Off-frame foot anchors are valid for medium shots.
- Grips follow the prop throughout the contact interval; a held prop must be present. Actor/prop visibility is inspected in motion, not inferred from one still.
- Eight major orientation/contact probes plus regressions can fit in 12 frames: F24, F60, F80, F100, F255, F281, F305, F395, F423, F440, F461, F588.
- QA round 1: native graphics, silhouettes and image contacts. Round 2: all difficult motion intervals at 24 FPS, source timing and interaction continuity. Round 3: complete 599-frame finished video, effect/audio synchronization and no regressions. PASS requires real evidence from GitHub-rendered output.

## Status

`CANDIDATE_AUTHORED_NATIVE_DATA_CHECKED_VISUAL_UNREVIEWED` — observations verified on handoff images and exact decoded S13 sequence. Native Blender data inspection builds every S12/S13 state midpoint plus representative dialogue/contact regressions without invoking render, validates positive depth and support-plane errors below0.0001m, and verifies599-frame state coverage. Evidence: `qa/takeover/character_native_candidate.json`; reproducible check: `audit/inspect_character_candidate.py`. Geometry-derived S19 camera travel is excluded from this isolated character check and must be graded in the integrated scene. R01 graphics findings and pending repair decisions are recorded in audit/character_r01_review.md; repaired code remains visually unreviewed. Source changes must be accompanied by a subsequent evidence entry with commit/run/frame IDs before any scene is marked visual PASS.
