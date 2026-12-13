# Full599 environment QA — production checklist

Status: prepared; full production actual images and decoded final video remain to be reviewed. This document is not a completion statement.

## Evidence order

1. Review exact native source/actual frames across all23scenes, including full contour visibility and physical scene structure.
2. Review consecutive24FPS motion and each disappearance/restoration boundary.
3. Review the decoded finished599-frame video, including the measured dissolve/flash/impact, text and whole-scene color.

Every inspected image must match a verified receipt or an explicitly approved dependency-range reuse. Corrected F0299/F0303–0305/F0312–0314 remain visually unproven until their new production images arrive.

## Scene-specific checks

| Scene / frames | Review anchors | Concrete checks |
|---|---|---|
| S01 / 1–11: Cottage/plot establishing view | 1, 7, 11 | Fence, driveway, neighbor and road form continuous ground; no large empty right green plane. Existing foliage shadows and window material residuals stay explicit. |
| S02 / 12–35: Park closeup | 12, 24, 35 | Backdrop is softly focused, tree/grass depth coherent and no pole/leaf crosses face or hands; distinguish existing open-sky/grass simplification from a new defect. |
| S03 / 36–53: Rear hoodie/cottage view | 36, 45, 53 | Right-side neighborhood stays filled through camera motion; asphalt reads as a surface, foreground leaf shade does not jump. Character silhouettes remain ahead of environment. |
| S04 / 54–68: Park face closeup | 54, 60, 68 | Same established park depth and focus; face/gaze QA belongs to character owner. No new backdrop occlusion or lighting switch. |
| S05 / 69–85: House sweep and hold | 69, 73, 76, 77, 81, 85 | Background movement is coherent and blurred during sweep, resolves into modern house; frames69 and85 are exact endpoints, no camera reset, house pop, pavement hole or tree through actor. |
| S06 / 86–117: Three-quarter park dialogue | 86, 100, 117 | Stable backdrop focus and contextual tree/road layers; keep face/hand silhouette clear while independent character review checks the new view. |
| S07 / 118–154: Warehouse exterior discovery | 118, 135, 141, 154 | Shutter/window/pole/wire geometry remains continuous; camera motion follows source building corners. Main beauty remains warehouse while separately rendered hero/park plates begin the measured transition. |
| S08 / 155–184: Warehouse-to-park dissolve | 155, 156, 157, 161, 175, 184 | Two-stage transition uses own verified background/hero plates. Check155–161 for doubled or slipping environment edges and accidental red hero baked into a clean plate. Park is resolved by161. |
| S09 / 185–199: Entry retreat | 185, 188, 194, 199 | DOF softens real road/trees/houses while hero stays crisp through the entire retreat under shutter. No abrupt focus pump or clipping of the opening. |
| S10 / 200–248: Ruined room reveal | 200, 220, 248 | Correct car direction, muted corrosion, diverse rubble and plausible roof openings persist during drift. Check corrected engine foot within wide context, shadows and reflections, not only visible pixels at299. |
| S11 / 249–262: Reverse kneeling reaction | 249, 255, 262 | Pink car occupies upper-right behind hero, real shutter/front corner remain visible; floor/debris anchor and local window fill hold. No foreground vine hides head/hands. |
| S12 / 263–335: Cleanup and machine work | 263, 281, 282, 283, 298, 299, 300, 303, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 318, 320, 321, 322, 323, 324, 326, 327, 333, 334, 335 | Priority:299 complete feet outside corrected engine foot;303–305 fresh arms contact visible car exterior, not hidden recess;312–314 complete head/hands/knees clear stationary stand;321 black-cast casing contacts. Verify all ordered removals and supporting floor/beam states. |
| S13 / 336–366: Roof/wall restoration | 336, 337, 338, 339, 341, 342, 343, 346, 348, 349, 352, 354, 356, 357, 363, 364, 365, 366 | Old near roof disappears336, front restored bay ends at near beam339–342, full ceiling closes343 without middle slab/head occlusion. New glass intact349, lamps ramp354–356. Source floor/equipment/flash events remain aligned. |
| S14 / 367–413: Exterior dialogue | 367, 368, 395, 413 | Residual flash clears368; continuous facade/shutter/pier/door and grounded walkway. Dialogue arms remain unobstructed; known distant horizon simplification is recorded. |
| S15 / 414–432: Door reverse angle | 414, 423, 432 | Door edge, sidewalk and road maintain perspective/depth; no floor penetration or wall/door clipping through the two figures. |
| S16 / 433–445: Remote closeup | 433, 439, 445 | Left edge remains covered by physical shutter/pier, with no sky leak; hands/remote clear the real opening and door geometry. |
| S17 / 446–475: Car reveal across forecourt | 446, 461, 475 | Cars retain large source-near relation to doorway; foreground is actual broad concrete apron with one seam. No red parking stops, yellow road line or white crosswalk in crop; shutter/car motion does not reveal a gap. |
| S18 / 476–505: Renovated room reveal | 476, 489, 505 | Dimensional diffuse/window light, car highlights and room depth preserved. Roof beams, pendants, gym, bed and desk stay structurally connected; no window light-proxy reflection polygons. |
| S19 / 506–531: Two people/two cars interior | 506, 516, 531 | Car scale, floor and doorway remain coherent, cars do not intersect wall/people, highlights do not flash between keys. Keep foreground foot visibility explicit. |
| S20 / 532–548: Gym composition | 532, 540, 548 | Existing gray car front/wheel stays lower-left and grounded office chair at right throughout motion; gym rack and bench remain readable. Camera stays inside wall, chair casters grounded and aisle clear. |
| S21 / 549–564: Bed corner | 549, 555, 564 | Bed platform, pillows, duvet and gym boundary remain grounded and intact; no fabric tears, floating pillow or hard light cutoff introduced by framing. |
| S22 / 565–581: Desk/window detail | 565, 574, 581 | All glazing remains intact with no giant white/gray polygon; desk/monitor/chair framing and diffuse room light stay stable. Nonphysical light proxies remain absent from glossy/transmission rays. |
| S23 / 582–599: High-five and final step | 582, 583, 588, 589, 590, 592, 593, 595, 596, 597, 598, 599 | Tall gym rack stays out of feet, low bench/weights stay grounded. Review raw body/bench relations before impact, then finished effect589–597, normal return598 and real final step599. Do not use impact flash to hide a native intersection. |

## Critical temporal boundaries

The machine-readable companion lists the exact before/after frame pairs. Check that an object remains until its last source frame and is absent at the next, except the explicitly authored engine/lathe/flywheel return at366 under flash. No stand relocation is introduced for312–314. The narrower engine foot retains original floor contact and removal events.

## Limits to preserve in the final report

- Center-joint or nearest-wrist distance does not establish visible full-body clearance.
- A ground anchor does not establish every shoe contour lies on or above the floor.
- A raw PNG cannot certify post effects, titles or sound.
- Still-image checks do not establish motion continuity.
- A render frame from another native variant requires explicit valid range reuse proof.
