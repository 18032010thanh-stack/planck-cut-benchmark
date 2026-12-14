# CAR REFERENCES — R13N gear material / smoke attribution checkpoint

## Authorization and acceptance

Stage2 was confirmed by the user on14December2026 (Asia/Bangkok). Continue without intermediate approvals in the required order: **V01 environment → V02 environment → V01 true2D A/A+B characters → V02 true2D characters → at least three complete QA rounds and both finals**. Blender execution/rendering stays on GitHub. No AI images,3D/NPR actor replacement or source-video raster as a production asset.

**V01_ENV_OPEN. Complete current-video QA rounds:0. No final, whole-shot environment/motion acceptance or measured90% similarity is claimed.** V01 is623 frames0–622, V02 is1086 frames0–1085,24fps. Original reference/audio and source-containing comparison media remain private. Public assets/source follow their recorded licenses. Current24-shot scopes are in `qa/V01_CURRENT_SHOT_STATUS.json`.

## Active source and next native batch

L retains K and adds two independent bounded material/lighting candidates plus the early rigid plate candidate. The16-frame request is32/125/143/147/279/285/290/329/500/571/574/576/580/582/588/590 at720×1280,32samples,4threads, up to12 parallel single-frame jobs. Existing26-pass component probe290 remains enabled. No local Blender execution occurred.

**S15:** `campus_observed_field_r13.py` is hooked only after the retained R12 campus weather. One world radiance function serves all ray families. Its fixed support uses five actual shifted frusta279/282/285/288/290,3° inward feather; the complete physical prior is preserved outside support. Existing approximate campus palette and analytic same-SUN halo/core are unchanged. No invented source XY/radiometry calibration. SUN/paint/BRDF/camera/exposure remain fixed. The frozen nine-file allowlist remains exact. Its earlier waiting-for-K note records the earlier review state; L explicitly authorizes this independent S15 native canary in parallel with K. See `qa/shared_sky_r13/S15_BOUNDED_FIELD_HANDOFF.md`.

**Rear glass:** the previously inactive `rear_glass_tint_r13.py` is now applied to every clean vehicle build, including native captures. Only132 original rear windscreen/quarter-pane faces receive an inferred absorbing transmission(.25,.30,.34) instead of(.88,.92,.95). Fresnel/reflection/roughness/IOR, all geometry/UVs/normals and front/lamp optics stay unchanged. This is an optical prior, not a measured transmission. Native32/329/500 must decide; all affected clean shots require final coverage. No arbitrary per-shot tint switch.

**Early plate:** bounded rigid-pose candidate and exact integration are recorded in its new `qa/debris_r13` handoff. Fixed0.53×0.115m plate, source font/geometry and late590–622 baseline/contact stay intact. Native571/574/576/580/582 plus bridge588/late590 are required. Parent review corrected the Hermite join to the actually retained right-hand590→592 derivative; inferred peak acceleration23.19m/s² remains unverified as a force history. No independent per-frame pixel warp or claimed recovered physical depth.

**Phone:** preserve current `listing_phone_motion_refinement.py`. It already implements fixed20cm rigid motion, with growth/downward displacement and outgoing144–151 continuation. Actual R12S125/141/147 has the same current helper, native capture EXR bytes/packing and reopen evidence. Historical H static-phone notes are superseded. Actual147 UI/outline ghost is stronger than source; cause remains open. Current125/143/147 and full125–151 motion are needed, especially after clean glass affects native captures. See `qa/r13_recovery/S07_CURRENT_RIGID_PHONE_REVIEW.*`.

## Immutable runs and evidence

- **I** source`e0bfda64cf1045d5a2969fd14c1e51c300e56ae8`, run49232095757:16 stills258/273/300/316/329/356/401/466/475/515/530/559/560/576/594/622. Plan succeeded; native jobs pending. It contains H finite coastal clouds, city context and S24 onset gate.
- **J** source`8a4525e4763db861b9c345f9777b1dfe5676beaa`, run49232568446:386/387/388/390/393/394/395/398. Plan succeeded; four native jobs pending. Corrected OCIO directory lookup and two note tracks require actual white export/appearance proof.
- **K** source`947b0721642c9a1c419a65a53c230f2a27ae153a`, run49236129621:156/166/181. Plan succeeded; three native jobs pending. Bounded S08 world replaces the rejected whole-upper G field; SUN/paint/road/camera/exposure fixed. K remains immutable while L tests independent scopes.
- **Original F** source`9071eb2e8446868e9f75761c3f078b081e809a13`, run49226258338:156/166/181,401/410/422 and every492–536. Actual156/166/401/422/504–511 verified. F181 and512–515 are newly downloaded for review; full cut/turn clip remains incomplete.
- **Exact F replay** child`a3659887810811dc433ad6544cf2b2666910b6ab`, run49232113702:attempt1 failed before Blender on two USD100 HTTP429 responses. Failed-jobs-only attempt2 prepared all37 assets and passed. Its plan differs only by plan identity/git SHA; all829 production-tree file hashes and all normalized request/jobs/assets are identical to F. Pending13 render jobs dedupe original successes/active jobs.
- **G replay** child`c76329792c97a6b1aa525db95a4d6fbc67b95656`, run49232110720:actual181 verified and visually rejected. Hood patch decreased but ground/facades became substantially too dark. D→G also changes camera; original F181 provides the same-camera comparison.

Replay children add only one transport workflow to exact old trees; no source/event SHA relabelling. The separate `infra/assemble_replay_motion_diagnostic.py` can join only exact normalized F plans with per-frame original/replay receipts, after-job production-file identity and pinned runtime provenance. It never claims final acceptance or cross-runtime pixel equality. Negative source/request/assets/job cases reject. Actual mixed-origin assembly remains pending replay PNGs. Normal final/one-plan assemblers are unchanged.

F401/F422 confirm the27.4997mm cabin camera and31 exact packed images. Gear/rim framing improves; F422 gear cap is near source. Exposed gear/housing/pillar material/reflection/shape need review. Source actor-covered seats/interior cannot justify a global brightness fix. F410 and complete393–422 movement remain pending.

F504–511 form an exact8-frame24fps diagnostic0.333333s, with immutable PNG/receipt/plan identities. Selected paired poses were inspected; this is not wall-clock playback or whole-turn acceptance. Old road/curb geometry, distant traffic, front/right plume shape and grey rear glazing differ. Native512–515 is newly available. See `qa/departure_r13/ACTUAL_F504_F511_PARTIAL_MOTION_RECEIPT.json`.

H2 run49230601521/source`950d1c4de586c3c38f8cf5af14f69d5bba840e8f` proved native500 on Ubuntu22 hosted runner with pinned Noble24 container, Blender4.3.2 build32f5fdce0a0a, Python3.12/OpenVDB.9431 active voxels/zero volume roundtrip error and packed reopen passed. This is runtime compatibility, not pixel equality or image acceptance. The same runtime now serves main plan/render jobs. Queues are slow but jobs have continued completing; no unsupported global outage claim.

## City reconstruction decision

The new fixed junction/traffic helpers and road-only patch are preserved **inactive** in `qa/departure_r13/CITY_WORLD_R13_INACTIVE_HANDOFF.md` and its frozen-file manifest. `location_city.py`, `city_facade_refinement.py`, current ego/camera/smoke remain baseline. Do not apply the patch without resolving joint camera/staging.

The trial8.5m/s common-clock van was physically continuous but disappeared from every observed S22 van frame; it is rejected as an active content fix. Its branch-tangent yaw also makes S23 width too large. The road is not to be warped to that wrong path and the real van is not to be shrunk to1.2m height. Existing S22 contacts475/479 are occluded; independently observed window-corner tracks are retained, not fabricated ground contacts.

Read-only metric evidence exposes camera/depth ambiguity: at500 the old van is about1.41× source height and1.34× width; old source475→500 inferred displacement27.8m in1.04s conflicts with the S23 contact-based slow motion. These are camera-dependent inferences, not measured world truth. Wall/facade vanishing directions and actual E46 observations must constrain the shared metric scene before another traffic fit. See `CITY_R13_METRIC_INCOMPATIBILITY.json`. No isolated hidden time gap or teleport is active.

## Other remaining gates

**S08:** K bounded field uses ten existing RGB observations reanchored through retained F166 camera, fixed world support144/156/166/181/185 and3° feather.53 new nodes; physical prior outside support exact. Native K and every144–185 frame still required. Existing road remains too dark; no unproven coat/IOR or global grading iteration.

**S16:** I tests fixed semantic lower-cloud masses with licensed detail and continuous optical-depth weather. Physical illumination/high cirrus/camera/bank/transport/opacity/radiance guards stay fixed. Still holdouts300/316/329 then complete293–332 source-speed motion.

**S24:** I gates warm dust to0 before560, preserving all post560 values. Flash already started560. Current door/camera/post-impact dust remain historicalH; their defects are not new fixes. Read-only door analysis shows old independent keyed positions and old-camera fits do not establish sensible motion. Source actor occlusion prevents assuming every absent panel is missing or inventing a second door. Early plate is an isolated correction; full534–622 image/motion/debris/contact remains open.

**Currency:** J changes only IDs9/10 after existing pair2/16/support stages. Other36 tracks/UVs/topology remain exact. Source identity at exits is partly ambiguous; these are independent FX-camera cards with uniform aspect, not recovered bill sizes/3D flight. Directory-first OCIO lookup retains exact config6a072a5e… and native color/composition guards. E2 old source failed white export; no successful current white/currency pass claimed. Then383–402 continuous24fps.

**Earlier shots:** retained R13B dirty-paint improvement, R13D52/181/290, native phone/UI/depth corrections and other scoped receipts remain useful. Historical R12H all623 frames is an old low-resolution silent diagnostic, not current approval. Keep measured title geometry/bounds unchanged. No full current shot has completed motion acceptance.

## Completion path and audio

Use actual K/I/J/L and remaining F evidence at identical reference n/24 timestamps. Fix causes, preserve valid parts and render continuous affected spans; establish complete current623-frame environment coverage before V02 environment. Follow the remaining ordered stages to both final videos and at least three full QA rounds. A successful render is not completion.

Preserve original AAC packets and audio tail according to `spec/VIDEO_01_AUDIO_CAPTION_REGISTRY.json`; no silent trimming/normalization or invented transcript. This model's video tool explicitly reported unsupported audio input when queried, so subjective listening is unverified. Exact packet/timing validation remains available. Source-containing media stays private.

## Parallel M motion coverage

L source`09eb41dea3cf7898c94769bb95dac40ebeed34a1`, run49240592650, is published with16 native canaries. M changes only the render request and status documents; every production module/data/asset stays exactly L. It requests **every188–246 frame**,59 frames at24fps,720×1280/32samples,17 scene-bounded jobs with up to12 parallel runners. This covers complete dirty-car S09/S10/S11/S12 and exact black cut frames201/218/233. Existing B195/210/226 and prior native repair/UV/ground evidence justify complete-motion review; they do not grant acceptance. Clean-state rear-glass and S15/plate hooks do not affect these dirty shots. No new material, camera, motion method or actor is introduced. Obtain exact PNG/receipts, assemble contiguous188–246, compare at source n/24, and resolve visible/motion/contact defects before retaining any shot.

## N: isolated gear correction and same-render smoke attribution

N retains M/L and changes one clean-vehicle object material: only Object_192/gear-knob_94 gets an object-linked copy with active Principled Metallic0 and inferred roughness.35. Original pigment/IOR/geometry/UV/other slots stay fixed. Actual D181 showed Metallic1/Roughness1; source401/410/422 glints support testing dielectric satin but do not measure roughness. N requests those three exact cabin frames. The frozen gear handoff was written before activation; this section supersedes its inactive status. All clean builds share this one material, including native phone captures. No markings were invented.

The fourth canary515 retains existing smoke/world/camera/geometry. It enables the existing26 same-render component EXRs to separate volume direct/indirect, noisy/denoised output and road context. Only explicit diagnostic whitelist515 and audited source provenance were added; no additional render call or physics mutation. Analyzer retains exact old-producer181/290 support and records each capture actual SHA, with the newly reviewed local contract separately. This diagnostic is warranted by all20 exact paired F496–515 frames: low-contrast gray wake remains and global density reduction is not yet justified.

I329 actual native holdout completed: source/pack/reopen/high-cirrus preservation verified. Lower-cloud300/316 still pending, so no coastal or motion acceptance. Original F492–515 and replay520–527 are downloaded with authoritative SHA/CRC;516–519 and528+ are still needed for the whole requested cut/turn sequence. The road/traffic/camera experiments remain inactive. Current source0complete QA rounds, V01_ENV_OPEN.
