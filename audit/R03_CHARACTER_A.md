# R03 — Character A implementation and evidence

Status: candidate 1 has now been visually inspected in actual GitHub output; candidate 2 addresses the material findings below. Python compilation and native Blender geometry checks pass. Candidate 2 visual and motion approval remains pending. The work changes V2 only.

## Evidence reviewed

The current approved A+B specification and R03 audit were read in full. Direct native-size comparisons were inspected at F0036, F0060, F0100, F0175, F0255, F0281, F0299, F0300, F0305, F0338, F0395 and F0588, together with all seven supplied user markup/pose images. The reference and marked images stay private; they are not dependencies of the renderer and are not copied into this report.

## Verified causes and implementation

| Frame / affected states | Evidence and verified source cause | Implemented change | Reused components | Required visual evidence |
|---|---|---|---|---|
| F0036; S01/S03/S05 | `rear_hero()` drew both a long hanging sleeve and a large crossed near forearm spanning the back, with skin fingers above it. The hood was a shallow neck band. This explains the erroneous rear silhouette. | The hood now drapes from the nape down the upper back. A crossed pose shows a near upper arm and elbow; its forearms are understood to be in front of the chest. The unused hanging sleeve is omitted for crossed poses. | Existing rear skull, hair, torso, trousers, camera placement and actual state timing. | The folded hood must read as cloth; the near arm must connect to the shoulder, with no extra arm dangling or horizontal forearm around the back. Check close and pulled-back house shots. |
| F0060; S04 | `hero_turn(..., expression='speak')` appended a detached black `near dismissive lower lash` below the near eye. It could read as a third eye. Speech and shrug also shared the same broad happy mouth. | Two connected eye silhouettes, purpose-drawn asymmetric dismissal brows, a smaller asymmetric spoken opening, same local head parent and the same observed mouth intervals. | Native curve system, authored 3/4 skull/ear/hair, existing gesture timing. | At native size and playback scale, exactly two eyes, no extra black island, clear turned face and correctly placed small speech mouth. |
| F0100; S06 | The shrug reused the broad speech grin, while hand paths produced narrow pointed digits. | Separate tense, teeth-bearing 3/4 mouth; grouped knuckle hand silhouettes with explicit palm, thumb and wrist construction. | Existing torso, upper/lower sleeve contours, state transition and gesture pivots. | Coherent face angle, expressive teeth shape, palms attached to sleeves, readable relaxed finger groups. |
| F0175; S08 | Front face speech used an asymmetric mouth centre around 107 on a 200-wide construction while the nose centre was around 100. The open oval was oversized. Front template contours were thin relative to the reference. | Speech variants now align on the front mouth axis; local mouth opening is smaller. Existing happy grin is redrawn on that axis. Outer front head/hair/ear lines receive a targeted 1.16 emphasis; interior detail is not thickened globally. Relaxed hands use rounded finger groups. | All observed mouth holds and transition frames, existing happy face/head, torso and sleeve outlines. | Mouth remains under the nose during all S08 speech changes; black border and interior whites read at 1080×1920 and playback size. |
| F0395; S14/S15 | The green jaw was round and centred left while its nose faced right. The mouth was too far left. A detached near-pupil piece and broad near-cheek patch weakened the construction. Hands were spread into repeated pointed spokes. | Purpose-drawn diagonal jaw/chin, mouth shifted under the nose, a connected eye silhouette, narrow side-plane shapes and restrained ear folds. The actual dialogue gestures now use separate near/far palm drawings. | Original hair identity, polo, standing legs, observed turn at F413 and question at F428, speech/gesture timing. | The green face must read as a 3/4 turn with a consistent eye/nose/mouth/chin axis. No detached wrist or finger spokes. |
| Green throughout film | Pixel sampling of the F395 comparison showed source cheek near RGB (200,129,83), while R02 was approximately (225,141,55). The drawing palette feeds Standard / Medium High Contrast. | Candidate brown skin inputs changed from `CE8B48 / D79B67 / BD7A45` to `BC8160 / C68A62 / AC7557`. | Existing flat emission material architecture and scene view transform. | Recheck F395 and F588 actual output. This is a candidate colour correction, not a measured post-change match. Changing global colour transform requires another check. |

## New reusable source

- `V2/foundation/art_v3/hands.py`: near palm-up, foreshortened far palm-up and relaxed hand contours, with wrist/palm/thumb construction anchors. These are native geometry paths; no raster is read.
- `V2/foundation/art_v3/character_bible.json`: identity, views actually needed by the film, construction axes, hand use limits, line hierarchy and QA requirements.
- `views.py` retains the authored 3/4 view method. `face_structure` records the intended head/gaze construction. Its angles are artist construction estimates, not a measured 3D head model or an implemented world-target gaze solver. The `gaze` argument records the intended target; actual eye shapes remain authored for each expression/view.

The hand library must only be reused for compatible action/view. Machine grips, broom control, beam support, one-knee poses and high-five need their own action contours/anchors under A+B; the palm-up library is not a replacement for those actions.

## Technical validation completed

`audit/R03_CHARACTER_A_GEOMETRY.json` contains the native Blender 4.3.2 results at F36/60/100/175/395/423/440. This run created editable curve geometry and native actions but did **not** render images locally. It checked:

- All filled paths are cyclic.
- All Bézier anchors and handles are finite.
- Two active weighted-eye silhouette objects exist for F60 and F100; the detached lower lash is absent.
- The crossed rear character has no extra hanging sleeve.
- Native mouth/gesture visibility actions evaluate at the sampled frames.
- New hand construction metadata is present for the affected close and dialogue poses.

Curve counts at these samples are 27, 47, 52, 58, 92, 82 and 57 respectively. They are technical build checks, not visual quality scores.

## Integration requirements and next checks

Add `hands.py` to the renderer's explicit source/dependency closure and embedded-source list, and retain `character_bible.json` with the source checkpoint. Do not count a missing dependency as a render retry problem. Include any new A+B modules in the same closure.

The first actual frame review should include F36, F60, F100, F175 and F395; F423/F440/F588 are regression checks because the shared face/palette is used there. Compare to the source at decoded frame index F−1. Review dismissal, shrug, dialogue and high-five at 24 FPS after stills. A technical GitHub success is not visual PASS.

The reference F281 and R02 illustrate another cause outside A: independent X/Y fitting of each full-body drawing into a placement box can distort proportions. The root A+B implementation owns work pose construction and uniform body placement. The successful original F24 artwork, S09 front expression sequence and S23 native timing have been retained rather than redrawn without evidence.

## Independent A+B review and rear kneel refinement

The reference was viewed with the video-understanding tool at exact source times for F299–300, F334–338 and the high-five sequence. The new work constructions were reviewed against the source and the supplied kneeling example before a render was available.

The first `kneelwork` design has a coherent raised front knee, grounded rear knee and folded shin, but its right three-quarter projection is wider than the almost direct rear view at F298–299. The reference F299 shows crown and nape, with the upturned rear sole near the pelvis centre. A visible nose and a rear shoe far outside the hip would alter this silhouette even when uniform placement correctly preserves anatomy.

With the integrator's explicit file ownership assignment, a separate `kneelrear` construction and complete native contours were added to `poses_ab.py` and `pose_support.json`. This is a newly drawn depth projection, not horizontal compression of `kneelwork`. It has no visible facial features, a near-vertical rear sole below the pelvis, a raised front knee beside the body and a far working arm occluded by the back. Its construction landmarks and camera-facing contacts are recorded; the other three-quarter kneels remain reusable. Python compilation passed. Actual GitHub frame review is still required.

Beam suspension and seat constructions have separate support anchors. F335–337 source frames show substantial beam occlusion over the torso, so an unoccluded character-only view is insufficient to approve their staging. F338 shows a seated crouch over the beam. The render must show the hands or seat contacting the physical beam, natural overlap at the beam edge, and no body squash introduced to satisfy that placement. Joint and support checks establish a coherent construction but do not establish an image match.

## High-five temporal audit

Direct reference video observations, using decoded F−1 times:

| Source interval | Observed action | Consequence for implementation and QA |
|---|---|---|
| F582–588; 24.2083–24.4583 s | Hero keeps his near hand cocked beside his head; friend holds a raised reaching forearm. The character drawing is largely held while the scene camera continues. | Retain the authored wind-up pose and its exact state timing. F588 is precontact, so a hand gap at that frame is expected. |
| F589; 24.5000 s | The impact effect begins on the contact pose. Black/white flashes obscure parts of both bodies. | Keep actual contact at F589. Evaluate the contact with impact disabled as well as in the composed film. |
| F590–596 | Impact flashes and radial shapes cover most of the bodies; visible hand and foot silhouettes continue the clasp/recoil action. | Effects cannot be used as evidence that anatomy or contact is correct. The underlying native curves must remain valid. |
| F598; 24.8750 s | The effect clears. Both people still clasp hands; hero has advanced and both knees are flexed. | Preserve the observed clasp/recoil drawing. Do not invent a release before the film ends. |

The existing `motion.py` authored contact and recoil paths, hand visibility switch and native contact timing match these observed state changes. Its original evidence receipt explicitly states that the obscured F589 body was inferred from visible silhouettes; that limitation remains accurate. A clip containing the actual R02 integrated high-five was not present in the supplied handoff or tracked repository during this review. The F588 comparison was inspected, but no R02 motion pass is claimed from it. The first R03 high-five validation should include F588/F589/F598, an impact-disabled microclip and the final composed interval.

## Actual GitHub visual review — round 1

Reviewer: `character_audit`, 2026-12-13. The inspected output is GitHub run `49087063837`, source revision `b456903`. `qa/r03/character_visual_round1.json` binds each finding to the actual artifact ID and rendered-file SHA-256. This is a signed reviewer record of observed stills, not a motion or final-film approval.

| Frame | Observed outcome | Decision |
|---|---|---|
| F0036 | Hood and arm count improved. A closing shoulder edge makes the new sleeve read as a separate capsule. | Candidate 2 omits only that closing ink edge, retaining the closed fill, hood fold seam and elbow crease. |
| F0060 | Two connected eyes and the smaller speech opening improve the expression. The crown is too narrow and a rounded cheek-light boundary weakens the mild turn. | Candidate 2 redraws the mild crown/cheek projection with planar shading and a shared nose/mouth axis. |
| F0100 | Tense teeth and grouped hands are closer. The view still reads too frontal: the far eye is too inset, the bridge weak and the mouth too far toward the near cheek. | A separately authored strong-left-threequarter view now has a compressed far side, angular bridge, stepped temple, diagonal jaw and aligned mouth. No head rotation or frontal-card squash is used. |
| F0175 | Mouth is centred under the nose and the outer ink is stronger. Source eyelids are more articulated than the current simplified eyes. | Keep the targeted mouth and ink improvements. Remaining reference differences are recorded; no broad front-face redesign in this round. |
| F0281 | Uniform placement removes the thin stretched character. The head still looks toward the camera while the source looks down at the broom. | Independently drawn downward crown/face/neck/hood replaces the old rotated head. Body stance, legs, broom shaft and grip anchors remain. |
| F0395 | Diagonal jaw/chin and warmer brown skin are closer than R02. Grouped hands are more readable. Brow and gesture details remain different. | Retain the improved construction for motion review. |
| F0588 | The wind-up silhouettes are coherent and the accepted native timing is retained. A foreground rack hides the lower legs/feet. | Character wind-up still passes construction review; environment occlusion and the F589/F598 clip remain separate required checks. |

The new low-sweep head has zero group rotation and records `left3_down_work`. Its geometry receipt is `qa/r03/low_sweep_head_geometry.json`. The new strong and mild turns are recorded separately in `character_bible.json`; head angles are still construction estimates, not a measured gaze solver.

The independently drawn car push profiles also received source-specific refinements: compact `sidepush` for F300–302, closer supporting feet and distinct near/far wrist contacts for F303–305, and a separate `flywheelpush` reach for F308–309. These keep uniform whole-character placement. Native geometry checks are valid, but their focused actual renders must still be judged.


## Additional independent work-pose review after first-risk artifacts

`qa/r03/work_pose_visual_round1.json` records actual image findings at F299, F311, F321, F335 and F341 with rendered-file hashes and artifact IDs. These findings supersede any inference of an action match from construction labels alone.

- F299: the dedicated rear head and centered upturned sole are closer, but the forward leg still reads too vertically; the raised front knee needs a clearer thigh/hip relationship.
- F311: the front working body improves on the old profile, while the upright head still differs from the source downward working gaze. The tub prevents a visual approval of the hidden lower limbs.
- F321: the actual kneelwork projection has the leg order reversed relative to the rightward working action. The source raised knee is at screen right and the trailing sole at screen left; the candidate places them oppositely. This requires a direction-consistent drawing, not an environment-only fix.
- F335: the source beam hides most of the torso; actual red cloth remains below the beam. Physical support and visible overlap must be evaluated together in the next render.
- F341: the first-risk crouch is wrong for the observed rear sitting action. Root's new beamsit construction has a coherent hip/support anchor at y242/247, crown above the seat and dangling shins below. At the requested 45-pixel target height, the approximate 28-pixel head-to-seat and 16-pixel seat-to-foot intervals agree with the source scale. This is a native construction review only. The near support is currently 12 mm inside the beam front face; actual output must establish that the legs visibly clear it.

No production source was changed during this additional review. A candidate files remain stable for the focused second-risk render.


### F320–321 direction-specific correction

After the actual F321 finding, root assigned a bounded correction. `kneelright` now retains the existing upper back, head, sleeves, hands and wrist coordinates exactly, while independently drawing the raised front knee and planted foot toward screen right and the rear folded shin/upturned sole toward screen left. It is used only for the window machine action at F320–321. The original `kneelwork`, other kneels and the new `beamsit` contours remain unchanged.

`qa/r03/kneelright_geometry.json` records a native Blender 4.3.2 build with 33 curves and 14 construction joints. A direct source-path/layer/ink comparison proves the upper body is identical; grips `[185,243,214,247]` and the sole anchor `[160,356]` are unchanged. The new total height differs by 1.50 native units (0.43%) and the native horizontal centre by −0.56 unit. Filled paths are closed and Bézier handles finite. These are technical gates; an actual F321 render remains required to approve the new leg order and contact.


### Full-candidate follow-up without expanding the current freeze

Reference-only review also distinguishes F314, F318 and F366. F314 is a low kneel/crouch with a rightward front knee and both feet near the ground; F318 is a rear kneel with the trailing sole to the right, for which the existing family remains suitable pending actual review; F366 has the rightward lower-body order but raised working arms near the chest. F366 is partly obscured by a flash. These are recorded as limitations to inspect in the full candidate, not as demonstrated failures of an unseen R03 frame and not as grounds to remap the entire family. The bounded F321 native check cannot approve these different states. Current source remains frozen; risk02 actual output takes priority.
