# Character review, GitHub R01

Run `49062803298`, source `ee402e5b524739af9952c3147e2deb5ede2c3a23`, native 1080×1920 images. Exact reference frame F uses decoded index F−1. Direct pairs are saved in `qa/r01_comparison/`. These are image findings; motion and final audio are not approved by a still-frame review.

| Frame | Graphics/contact finding | Decision and next implementation |
|---|---|---|
| F24, 0.958s | Accepted original crossing pose, smooth ink and mouth preserved. No new character regression visible. | KEEP character drawing. Background is reviewed separately. |
| F7, 0.250s | Shared rear extension is too tall: candidate head roughly344–600 against source350–533; hoodie hem exceeds the crop instead of ending near875. | FAIL proportion. Calibrate S01 native control contours independently: crown/nape length and waist, recover visible side hand. Keep S05's view unchanged. |
| F80, 3.292s | Rear head height is much closer to the reference; source and candidate crown/nape span about160px on the analysis canvas. Crossed arm/hood still narrower and flatter in the candidate. | KEEP corrected head proportions for this shot; preserve during S01 repair. Arm silhouette remains a later scene-level check. |
| F395, 16.417s | Floor clipping is removed; trousers continue through the frame. Red head still reads too front-on because the near eye mass is central. Friend's palms are overly spread, nose/jaw angular. | Contact fix confirmed in image. Improve explicit leftward pupil placement, cheek/jaw curves and cupped finger groups. No overall scene PASS yet. |
| F440, 18.292s | Black remote and red button now visible, sleeve/palm connected. Head top aligns while head/torso are too short; the revised three-quarter still needs a clearer look toward frame left. | Remote visibility fix confirmed. Increase S16 vertical body staging about18%, preserve remote screen grip, enlarge the designed listening head and shift feature axis. Re-render exact440 plus motion439–445. |

## Changes prepared after R01

S01 gets separate static contour calibration, leaving F80 alone. S14/S16 get a larger source-bounded listening head and more directional near/far eyes; S16 gets its own longer vertical body stage. Friend dialogue gains curved nose/jaw contours and subtle cheek planes plus shorter cupped palms. Stable native `shape_label` metadata fixes selection of long/truncated Blender object names so attachment outlines are consistently opened on repeated work poses.

Exact S12 source audit also revealed that still F318 could not validate the inherited montage timing. See `audit/character_s12_motion_spec.md` and `qa/takeover/character_s12_stage_cues.json` for29 discrete observed pose intervals and prop cues. Source moving/occluded body regions are explicitly identified. The motion candidate removes invented interpolation between unrelated work positions and uses native contour bounds to place each authored pose.

Status: `R01_REVIEWED_REPAIRS_AUTHORED_PENDING_GITHUB_RENDER`. No image or motion PASS is claimed for the new modifications until the next actual output is reviewed.

## Further R01 findings and R02 corrections

- F36/F45: the shared rear crown/body overextends both close and settled S03. S03 now shares the shorter native head/waist construction with S01 while retaining a separately calibrated pullback target. At settled F45 the target head starts near535 and narrows; S05 is unchanged.
- F255: far palm had a real horizontal gap from the right temple. Palm/crease move23 design pixels toward the head and its connected cuff follows. Brows now form the worried-delighted inner arch and eye blocks are shallower. The next render must verify contact and expression; native attachment alone is not a graphics PASS.
- F423: a missing/misplaced friend mouth was a coordinate-system defect. `Drawing.shape()` reused an existing group but subtracted the caller's new bbox pivot after remapping, displacing mouth to x105–127,y545–555 while the face occupied x270–335,y408–469. It now subtracts the parent's actual `drawing_pivot`; native mouth moves to x278–300,y457–467. This also fixes later closed-mouth drawings on turned heads.
- F423: keep the dedicated high rear silhouette; shorten only exposed leg/shoe curves below y650 so soles end near725 rather than751. Door occlusion is integrated separately.
- F461: preserve measured actor head/sole canvas coordinates. Parent has moved the camera to a physically consistent distant view and confirms the sole in front of facade; R01 near-total actor occlusion is not repaired by floating the drawing at DOF depth.
- Exact S13 finish evidence is `qa/takeover/character_s13_reference_352_366.jpg`. F352–358 are still repair actions. Right-facing stride holds359–361; slip occurs362; horizontal fall363;364–365 mostly white;366 reveals a machine-side kneel. The inherited352–366 running trajectory is removed. The finish pipeline alone owns the white effect.

### R02 check selection

Prioritize F7, F36, F45, F255, F305, F318, F352, F355, F358, F362, F363, F366, F395, F423, F440, F461; keep F24/F80/S23 as regressions. F361 can verify the last stride pose, but only F362 verifies the slip. Motion strips remain required for263–366 and367–475.

## Remaining R01 character frames inspected after code freeze

| Frame | Exact image finding | Grade / next evidence |
|---|---|---|
| F60 | Bent sleeve, elbow and palm remain continuous. The small speech mouth in reference is wider/open in candidate; near/far features still read too front-on. | Pose/attachment improved; expression not an exact match. Regrade R02 shifted facial axis and actual54–68 speech clip. |
| F100 | Two palms and shoulder silhouettes are legible and connected. Source has a more asymmetric closed-near-eye expression and larger tooth opening; candidate is calmer and more frontal. | No disconnected limb; expression fidelity remains below reference. Regrade R02 and89–117 clip. |
| F175 | Front happy drawing and relaxed hands are retained with clear ink. Candidate mouth opening is somewhat taller; head/shoulder stage is close to reference. | Keep foundation; dialogue interval must be judged in motion. |
| F194 | Original close front expression, closed eyes and clenched grin remain legible, with no visible head/hand regression. | KEEP character regression. Shutter/background are separate scene checks. |
| F281 | R01 feet are heavily obscured by rubble and visible pose is smaller/shorter than reference. The floor-only contact solve cannot itself certify rubble contact. | FAIL integrated silhouette/contact. New S12 actual contour bbox places the sole near681; R02 must show shoes and correct debris occlusion. |
| F305 | R01 head is too upright, neck too exposed and long arms reach outside the car interaction. | FAIL pose/contact. New actual-bounds stage and shortened work neck must be checked with root's new wreck placement. |
| F318 | R01 worker stands while reference worker kneels beside lathe. | FAIL content. New317–319 kneelwork interval explicitly replaces standing. |
| F516 | Both figures occupy the intended central gap with comparable head height and soles. Body staging is usable. | KEEP framing; inspect resized/remapped mouth layers after pivot correction. |
| F588 | Existing profiles, raised arms and stance are retained. Candidate hero's leading knee is somewhat more bent, but the established high-five contact system is preserved. | KEEP profile/contact foundation; full582–599 attack/contact/recoil clip still required. |

This addendum is a read-only review of R01 outputs. It does not claim R02 image approval and does not change frozen character source.

## R02 support-surface correction requested after first code freeze

The parent identified an integrated F281 defect that a floor-only plane check cannot catch: rubble terrain stands above z0.005. Instead of guessing a uniform height, `ground_surface_object` placement now intersects only the native `V2 continuous layered debris terrain` mesh. The evaluated ray hit includes the mesh's scanned displacement detail and excludes wrecks, pipes, furniture and loose fragments. A0.005m offset along the hit normal keeps the intended sole on its original screen ray. Missing support geometry, a missed ray or a back-facing hit raises an explicit error.

`audit/inspect_rubble_actor_contact.py` inspects21 frames (F255 plus263–282) against the inherited packed S12 terrain mesh without rendering. The terrain geometry is preserved by current `ruin_v3`; new materials do not move its vertices. All21 contacts pass normal-clearance error<0.0001m; solved sole heights span0.297–0.619m. Evidence: `qa/takeover/character_rubble_native_contacts.json`. Isolated art checks explicitly record the omitted environment surface and cannot be cited as integrated terrain evidence. Actual R02 images still must prove no excessive loose-fragment occlusion at the shoes.
