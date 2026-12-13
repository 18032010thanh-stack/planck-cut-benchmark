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


## Actual GitHub visual review — round 2, in progress

Verified output from run `49088707772`, dispatch commit `58e23d8`, immutable variant `3a07c16e80d2eeb1827d35e294e84c25bfec0a873adffc66d371868ba07ea6cd` is being inspected. `qa/r03/character_visual_round2.json` records each observed native image and its artifact hash. Current observations do not imply a whole-film pass.

F36 removes the closed shoulder capsule, but the remaining inner sleeve segment crosses the hood ink into a short X. This is a bounded contour residual, not an extra arm or a failed body construction. F395 retains the improved jaw/skin and connected wrists; the angular grouped fingers and gesture angles still differ from the source. F439 is correctly at rest before the remote press: direct source inspection at18.250s/18.291667s confirms rest439 and press440. The actual remote is in the palm, with connected sleeve/wrist. Its calm face and hanging hand retain known stylistic differences. No production source was changed during these observations.


### Round2 material results and collected action corrections

Actual F60 and F100 now have distinct coherent mild and strong turns. F100 shows clear progress in the compressed far eye, bridge, temple, jaw and mouth direction. F321 fixes the raised/front versus trailing/back leg order; its hands are partly occluded by the restored machine, so the review does not certify hidden fingers. F308 has a coherent compact forward-reaching profile. F338 has plausible folded knee support on the beam, and F341 now has the correct rear seated torso above the beam with hanging shins/shoes below.

Three action-specific omissions remain material. F77/source69–85 demonstrates that S05 needs visible hands distinct from the cleaned S03 hood:69hand beside cheek,70–85resting fingers over the upper arm. F175 hand crops demonstrate that the relaxed contour has an excessive long slit and narrow strips where the source has a broad curved finger group. F423 needs the near forearm foreshortened forward with its palm at the waist.

An **unapplied** patch at `qa/r03/character_action_corrections.patch` collects these changes and the small S03 inner-sleeve ink crossing. No frozen production module was changed. The draft was built in native Blender4.3.2 at11states; finite handles, closed fills, visibility at415/416/427/428 and sampled simple-contour checks pass. The receipt is `qa/r03/character_action_corrections_draft.json`. Actual rendering remains required after the integrator applies the batch. Beauty affected ranges are36–53,69–85,155–184 and416–427. The perfectpose hand dependency also affects hero auxiliary141–161; main beauty141–154 has no actor. Auxiliary reuse must therefore be recomputed after this batch.

Actual F582 is a coherent wind-up still. Direct source24.208333s also has bench occlusion over the hero feet, so that overlap is not a new hard failure. The contact/recoil and18frame motion sample remain pending.


### Integrated corrective batch — native runtime validation

The integrator has now applied the collected patch, added the S05 whole-drawing X trajectory and separately updated the close push head/neck/hood. S05 is split into cached states `S05_THINK` at69 and `S05_REAR` at70–85. This corrects a runtime integration risk: creating different factory drawings in isolated tests would not prove a state cached for17frames actually changes hands.

A full production `build_shot('S05')` and native17frame bake was checked after integration. Only the thinking hand is visible at69; only the crossed fingers are visible at70–85. Camera-space hair centres follow the measured whole-drawing X targets with maximum0.287pixel difference on the540canvas. Width varies by only0.0083pixel and topY by0.0037pixel, confirming translation rather than deformation. Native motion blur remains enabled at0.45shutter. The source hair-core measurements are in `qa/r03/s05_head_trajectory_measurements.json`; frames71and79 are visibly blurred and have wider measurement uncertainty. Source width/height changes are not treated as permission for nonuniform scaling.

The integrated pushstand build has41nativecurves, two downward eye shapes, zero head-group rotation and unit object scale. The authored head mapping is uniformly1.2 in both axes; body grip anchors `[14,198,109,207]` and sole `[214,384]` remain. The new rear-kneel projection keeps every contour except the front thigh/foot pair, keeps height unchanged and retains the rear sole/grips/support; its farther toe now ends about16% of actor height above the rear sole, consistent with the source depth relation. `qa/r03/character_integrated_batch_native.json` binds the integrated checks to exact dependency hashes. No local images were rendered, and none of these native checks is an actual corrective-frame visual pass.

### Completed round 2 character review and remaining gates

The signed round 2 record now covers **43 distinct actual frames**, including every frame of raw roof335–345 and raw high-five582–599. The artifacts remain from immutable variant `3a07c16e…`; later source edits are explicitly marked as corrective candidates. This review is not a whole-film, finished-composite or all23scene PASS.

Actual F281 confirms the new downward working head and joined neck/hood while preserving the broom and both grips. Actual F299 still has an overly vertical front leg and a farther toe at the wrong projected depth. Its new front thigh/shin/foot contours are integrated and natively checked, while the independent engine staging correction remains a separate contact gate. Actual F305 still has the upright smiling head; root's downward push head/neck/hood is integrated but has no actual corrected-frame approval yet. F77 has both an action-specific missing hand and a measured horizontal trajectory mismatch; the separate69/70–85 cached drawings and17-frame whole-drawing trajectory have passed native runtime checks, not pixel review. F423's new foreshortened near forearm/open palm is likewise awaiting actual output. F175's relaxed-hand change affects beauty155–184 and hero auxiliary141–161, so those old auxiliary frames cannot be reused.

The full roof sequence preserves the observed pose changes and occlusion: legs beneath the beam at335; rear torso visible336–337; crouch338; roof occlusion339–340; rear seat and dangling shins341–342; one-arm hanging343–345. Exact source343–344 confirms the last action. No additional distorted limb or cache-state discontinuity was observed in these actual frames. Production flashes, title, captions and sound are outside this raw-geometry review.

Reference-only risks at314 and366 remain explicitly open until their own actual frames are inspected. Root has now corrected312–314 to the independently authored rightward kneel, and authored a separate machinekneel366 with the near palm raised at the chest and the far hand at the waist. The366 gesture does not imply reaching the engine about1.6m away. F321's actual pass does not automatically approve either314 or366.

### Final high-five step: newly discovered endpoint omission

All18 actual high-five frames were inspected. The windup is held582–588, contact begins589, and the clasp remains connected during590–598. The raw589 still shows a continuous pink palm and tan forearm with the intended layer order. Exact source599, however, adds an inward weight shift after598: the hero head advances about7.5px, the friend head shifts about−7px, and the clasp moves about(+7,+9)px on the540canvas. The friend's farther shoe opens roughly30px farther left, and both lower-body silhouettes change. The original controller explicitly duplicated598 at599 across shape keys, head/part transforms and sole anchors, so the actual599 is missing this last action.

With the integrator's authorization, `highfive_final_step.py` now supplies an independent final-frame drawing. New torso, neck, bent trouser, stepping shoe and forearm contours describe the weight shift. Existing heads keep the same view and receive only translation; the clasp keeps its observed view and shared screen location. The friend's near shoe remains planted, while the farther shoe receives its newly exposed side contour. Twenty hidden construction landmarks document head, neck, shoulder, elbow, clasp, hip, knees and ankles. They never contribute rendered pixels.

Native Blender validation proves that all78 visible curves at every integer frame582–598 retain their old evaluated mesh/world-coordinate hashes at **1e−7m precision**, while599 changes to76 visible curves. Extra checks at597.775,598 and598.225 match the old baseline. The full production S23 profile currently has motion blur disabled, with stored shutter0.5; it is not the S05 profile. A state boundary at598.5 and a transform guard at598.25 also preserve the entire hypothetical0.45shutter around598 after the generic root baker changes interpolation to linear. These are geometry guarantees, not pixel-hash claims.

At599, the two primary sole anchors meet worldZ0.005 with maximum error7.1e−8m. The shared palm overlaps the hero sleeve by about78.36canvas-pixel² and the friend's far forearm by147.32canvas-pixel². Thirty sampled filled contours have no self-intersection. The farther shoe depth remains an authored perspective relation; the primary sole is the calibrated floor contact. No local image was rendered.

Receipts are `qa/r03/highfive_finalstep_native.json`, `qa/r03/highfive_finalstep_shutter.json` and `qa/r03/highfive_finalstep_contacts.json`, with baseline receipts and reproducible QA scripts alongside. The source is frozen for the next GitHub render. **Actual F599 remains required before approving the corrected final step.**

A targeted follow-up on raw F310, checked against exact source F310–311, confirms that this front-working head still looks upright while the source bends toward the hands/barrel. This is the same residual recorded at first-risk F311. It remains a full-candidate gate after the environment staging update; the fixes for F281, F305 and F314 do not establish a pass for this separate pose. No source was changed and the corrective freeze was preserved.

### Bounded follow-up: working head at F310–311

After Risk04 was frozen and pushed, root authorized a separate two-frame draft for the residual front-working gaze. Direct source F310–311 and the supplied F311 pair show a downward **right three-quarter** head: the broad near eye is at screen left, the far eye is compressed at screen right. The successful F281 down-view has the opposite yaw, so copying or mirroring it would not meet this action. The draft uses its crown/eye/jaw construction method while independently drawing this rightward projection.

`qa/r03/frontkneel_down_310_311.patch` changes only the head and connected neck when `frame in (310,311)`. The existing hood, body, arms, grip coordinates, legs, shoes, timing and support anchors remain. The same `frontkneel` family at F352–353 retains every original contour and ink signature. Native geometry has40curves, two connected eye silhouettes, unit head scale and zero rotation; ten sampled head fills have no self-intersection. Actor width/centre remain unchanged, and total-height difference is0.000101native unit (about0.000023pixel at the75pixel actor height), so the body placement is preserved.

The draft and native receipt are prepared outside the production module. Actual GitHub F310–311 remains the required visual gate; no local render or new global view library was created.

The integrator applied the F310–311 patch. Full production builds and bakes of S12 and S13 confirm that the cached `S12_KNEEL_TUB` root uses the new rightward downward head at both310 and311, while the distinct `S13_FLOOR_REPAIR` root keeps its original view at352–353. Body paths/ink and both grips/sole remain unchanged; native-bounds differences after camera transforms are below0.000026unit. The integrated receipt is `qa/r03/frontkneel_down_310_311_integrated.json`. The source is frozen for the separate two-frame Risk05 run.

### Corrective actual review — round 3 begins

`qa/r03/character_visual_round3.json` now binds the first independently inspected Risk04 actuals to immutable source `d8f283e4…` and artifact hashes. F85 visibly restores the resting fingers over the upper arm; the complete69–85 motion sequence remains required. F423 now has the short foreshortened near forearm and open waist-height palm with a connected wrist. F366 shows the correct rightward front knee/left trailing sole and separate raised-palm gesture; no contact with the distant engine is asserted. F599 now has the observed inward final step, bent lower limbs, opened farther shoe and continuing clasp. It passes the targeted still criterion, while the598→599 motion boundary and finished high-five composite remain to be viewed. These findings do not approve the whole film.

The root-approved mixed-provenance finished F598–599 diagnostic has now been inspected through Video Tool at24FPS. It keeps the verified old598 and uses the actual corrected599, without interpolation. The clasp stays joined while heads/torsos advance and the bent legs/shoes change on599, matching the observed final-frame event. This closes the targeted endpoint-motion gate; it does not replace complete-film review. The clip hash and diagnostic reuse proof are recorded in the round3 JSON.


## Final affected production batch: reviewed actuals and bounded corrections

The independent character reviewer inspected the verified Risk04 F299/F305/F314/F321 images and both Risk05 F310/F311 images in the integrated environment. The complete Risk04 S05 clip69–85 and the proof-bound actual598→599 high-five boundary were also viewed at24FPS. Signed per-frame evidence is in `qa/r03/character_visual_round3.json`; this is not approval of the full599-frame movie.

- **F69**: source brown hair core120×84px versus Risk04 actual145×122px at540canvas exposed a materially too-tall rear crown. Root applied one newly authored raised rear/right skull, crown, nape and connected neck for69 only. The hand, forearm, hood, torso, soles and horizontal trajectory are unchanged. Native full S05 build/bake confirms the new view belongs only to S05_THINK69; S05_REAR70–85 and its resting fingers remain unchanged. Projected new crown fill is123.146×88.559px, centered115.816 versus observed source target116. Exact raster/ink fit remains an actual production gate.
- **F299**: the authored short front shin/far planted foot improve the one-front/one-rear kneel. The engine plinth now hides the rear sole and front toe, leaving an apparent detached white fragment below the base. This is an occlusion failure despite close wrist/rib coordinates. Environment owns base clearance; no new leg distortion was introduced.
- **F303–305**: the downward head passes its targeted view check. The diagonal sleeves do not read correctly in Risk04 because they reach a recessed car panel behind the visible outer lip. The final batch newly authors continuous sleeve and pressed-palm contours, with hidden shoulder/elbow/wrist construction bound to the real Object_4 exterior. Each fresh arm remains a flat native2D fill/ink card with one uniform camera-relative perspective compensation; the recorded projection is preserved. The hidden3D joint guide describes spatial reach. We do not claim that a flat arm card is a volumetric shoulder/forearm surface or that every point on it shares the guide's joint depth. Head, torso, legs, soles and intact car remain unchanged.
- **F314**: source hands work low over floor debris; actual flywheel/post overlap the head, wrist and front knee. It is a hard interaction/occlusion failure, not a post-contact pass. Environment owns scoped grounded placement for312–314.
- **F321**: right-front knee/planted shoe and left trailing shin/upturned sole pass the directional anatomy check. A small near hand visible in source is hidden by the engine edge in actual. This remains a recorded visibility qualifier; no complete interaction/contact pass is claimed.
- **F310/F311**: both exact c73 native images pass the targeted independently authored right3/4 downward head/neck check. Larger near eye at screen left, smaller far eye at screen right and brow/nose/mouth axis all pitch toward the tub. Neck and hood remain connected. Covered hands/lower body and the cover asset are outside this targeted head approval.

The root switched from small corrective probes to production partitions: previously passed independent scenes proceed from isolated c73, while this coherent correction batch goes directly into the affected production partition. Further review uses the complete599-frame candidate and exact reference frames/timestamps. No local rendering, generated image or new3D/NPR character system was used.
