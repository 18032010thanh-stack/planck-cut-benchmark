# CAR REFERENCES — current checkpoint R13G

## Current stage — 2026-12-14, Asia/Bangkok

R13G adds one causal F181 canary on F's new camera: every upper-sky ray family shares the same calibrated angular RGB field, gain1, while the previous lower hemisphere and actual SUN remain. The preceding two paint-factor changes did not resolve the wide pale reflection. At1130 actual sky-visible hood reflection directions, the camera-field evaluator matches nativeENV median0.999987; the independently evaluated physical Nishita field is11.02× brighter. This is an analytical radiance discrepancy, not a new native light-group measurement. Ground/front/side energy may fall substantially (upward unoccluded irradiance−65%); no exposure or brightness normalization hides that risk. F181 must show a whole-frame improvement, not only a darker hood. See qa/shared_sky_r13 for exact provenance, native risks and limits.

At06:31UTC GitHub had retained E2/F in its runner queue; E began allocation after about21minutes. A separate two-pool read-only availability probe (commitdd32d8d) installs nothing and renders nothing. It checks whether another hosted Linux pool allocates before any production environment change is considered. The production Ubuntu24.04/Python3.12/OpenVDB guard remains intact. Do not interpret queued requests as executed render results.

User authorized continuous Stage2 production. V01_ENV_OPEN; V02 environment and both final 2D character passes remain in the required order. Current whole-video QA rounds0, no accepted final or measured similarity score. Blender execution/render remains GitHub-only; no AI images. Reference movies, audio and comparisons containing original frames remain private.

R13C run49223444001 completed10 actual canaries and R13D run49224353182 completed52/181/290. CRC, native PNG/receipt identity and same-frame imagery were checked. D reduces the fixed pale selection's displayed median by only1.96% relative toB: paint is not resolved. Actual world/glossy provenance and grazing-angle reflection now drive root-cause work instead of another coat/IOR adjustment. Coastal pure forward witnesses reproduce actual C native colors closely: wrong cloud support/pattern is the next method issue, not an unverified OCIO/coordinate failure.

R13E's explicit three-frame chunks declared chunk_size1. The inconsistency was caught before accepting any native result; R13E2 commit b435b267a3150941cf0eca0a5efe0acf3185e633 corrects chunk_size3 and passes the existing plan validator, without weakening it. Run49225883349 requests the same white-transition frames on otherwise unchanged source. The obsolete queued request may fail plan validation and must not be rerun unchanged. Native display-white evidence is pending.

R13F integrates two bounded camera candidates and one causal smoke-history correction. S08 uses one21.50091mm lens, fixed road transform and one-time F166 static-context calibration; car pose/steer/spin remain exact. Inferred facade widths/placements are recalibrated alongside the lens, while height/base/depth/style are retained. S19 uses a rigid27.49967mm cabin camera and slow optical-axis dolly, preserving vehicle geometry and S21. Holdout residuals and unresolved pillar/housing shapes remain explicit in the corresponding QA reports.

The pre-roll smoke seed at494.72 previously used future F500 contact positions, displaced by0.816/0.711m. Negative phases now follow the existing S22 launch; history495–499 and causal past velocity lookup preserve release IDs/times/counts, density3.2, VDB and contact guards. No front emitter was invented. Numerical/history checks14/14 pass; launch/S23 accelerations53/45m/s² remain a physical limitation and no-slip=false.

The validated R13F request contains51 actual frames: S08 canaries156/166/181, S19 canaries401/410/422 and contiguous492–536,45 frames at24FPS (1.875s),720×1280/32samples. Eighteen bounded jobs, max12 parallel, reserve actual measured render/build time and setup/upload time. No static-pose bypass, frame duplication or interpolation. This is diagnostic motion, not full-video acceptance. Next inspect actual images and the entire connected clip before any further trajectory tuning. In parallel, correct S23 fixed-world registration/road contrast and the coastal cloud representation from demonstrated causes.

---

## Earlier checkpoint evidence

Updated14December2026, Asia/Bangkok. Parent W: `04d4b51599271cf09eeb7bd2e16c6c85f419ca27`. Candidate/diagnostic evidence only. V01 environment remains OPEN; comprehensive current-video QA rounds0; V02 environment and final drawn characters not started. Targets623/1086 frames,1080×1920,24FPS and prescribed environment→actors→post order are unchanged. All Blender execution only GitHub Actions; no AI images/reference pixels in render assets.

## X newly integrated candidates

Three independently owned packages were read and their frozen hashes verified. Root reran the pure front-face/optics check, recorded-native reflection graph contract and coastal photometric/bound audit. These do not establish native execution or visual quality.

- Clean front optics:722 original triangles on four meshes; emitting fog cover becomes non-emitting thin sheet, existing recessed low bulbs emit, original projector/reflector surfaces regain grey metal. No newgeometry/camera/world; frame36 is an off-axis risk and52 a holdout.
- S08/S15 reflection: one coherent non-camera weather field, lower dust and existing licensed cloud coverage, bounded neutral irradiance gain. Camera sky, explicit SUN, paint and scene geometry remain protected. Door/ground colour is a known risk. Hook is gated by actualshot8/15, so outgoingS07at147 cannot accidentally receive S08 weather.
- S16 camera radiance: clear altitude, two positive angular halo lobes and lower-cloudRGBsource replace the old scalar camera transfer. Existing opacity/coordinates/transport, both native4Kfields, physical lights and threshold10 remain. Conservative bound9.7850899; frame316 is held out and329 keeps the exact old camera link. New frame-owned scene property is explicitly reset.

X changes only the native construction request:36/52/147(outgoingS07)/181/195(protecteddirty)/290/300/309/316/329/343(cleanup). Same-build component API preparation/restoration is checked at181/290 with zero renders. W's already-dispatched nine beauty canaries continue on their immutable commit. New X beauty awaits native evidence. No current whole-video QA round is claimed.

Actual U9PNG/receipt hashes and dimensions are checked. Root reviewed0/32/52/137 side by side: cloud structure is present, but body reflections, skyline/context, tree/pole detail, car registration and S07capture remain open. A native-only nine-frame board and compressed actual job receipts are preserved under`qa/native_r12u`. Five S23 frames remain static-only.

## W concrete scope

Actual V run49194462374 passed F195 coherent-winding checks and actual packed save/reopen. Max corner-normal error.0041883611 versus unchanged.008 bound; attachment error1.19118e-7m;0 sharp edges. Exact corner-normal/mesh/UV/source-map fingerprint survived reopen. Native scene SHA46b45c840e4a7ea891e055276ae1e23d002220e1523ddcee98045bd408c64da5. No beauty was produced by that audit. Compressed raw receipts and source/plan/archive provenance are under`qa/native_r12v`.

W adds the same read-only native winding persistence guard to actual beauty snapshots and requests195/210/226 plus U-native-passed return343/356/382 and cabin410/456/466, each720×1280 Cycles32. These nine one-frame jobs are visual canaries, not motion/final evidence.

Actual U construction49193019438 passed343/356/382/410/456/466. Seven active currency frames failed the same mesh verification; clear401/402 failed JSON identity. R02 recovers only383/387/390/392/393/394/400/401/402 and checks exact retained hashes for the six successes. The native builder used float32 Camera.view_frame while the verifier used an ideal double gate; all active note vertex hashes differ in the pinned C arithmetic reproduction. R02 validates the native gate against independent optics, retaining exact mesh/face/UV guards. Location/target now canonical lists, reproducing exact JSON round-trip on all20 frames. See`qa/currency_native_gate_r12`. Native gate/API capture and visual success remain pending.

U beauty49193019428 completed all nine requested samples. All artifacts were downloaded and verified; visual review is in progress. Its500/508/515/522/530 are explicit STATIC OPTICS ONLY, excluded from motion assemblers. Do not infer motion/smoke/production road-contact correctness.

## Preserved evidence and open causes

Historical H607 + recovery16 cover all623frames, exact24FPS,25.958333s, with separately declared commits/plans. Root and independent reviewers inspected all historical frames at the frame grid. The published native-only diagnostic is not current-source whole-video acceptance. H559 flash starts early; plate/panel trajectories, wheel appearance, fragments/haze/layout remain open; retain proven R07 contact scopes. Sequential frame inspection is not wall-clock playback.

S11 native images and private comparisons are reviewed. S07 physical20cm phone/one owner/contact improvements are retained; unified main/capture framing and outgoing dissolve remain open. Q AOVs identify pale hood reflection as predominantly WORLD glossy contribution before glare. Correct SUN alignment remains protected. Independent reflection/front-optics/coastal candidates were not included in W; X now integrates their frozen source for build-only evaluation.

## Next gates

Inspect W native currency recovery before any new FX capture. If construction passes, render one integrated risk frame including phone capture/FX/main linear composition, alpha edges, masks and packed-resource reopen. Inspect all new dirty/return/cabin stills and run complete affected24FPS spans after correction. Review agent radiance/optics helpers, then independent native canaries. Complete V01 environment and at least three comprehensive rounds before V02 environment; lock both before final actors. No similarity percentage is certified; no unfinished deliverable is final.


## R12Y — actual W review, selective X recovery, first integrated FX canary

V01 environment remains OPEN; current complete-video QA rounds remain 0. W nine construction FX checks and nine beauty canaries are preserved, with actual still review showing material, context, phone and cabin issues. X eight construction successes are preserved exactly. Three failed checks are recovered with one precondition frame: 181 → 195 → 290 → 343. Reset only the stale reflection World receipt when its graph is rebuilt; resolve the actual clean body's source-tagged owner for normal readback. No geometry/normal tolerances are relaxed.

Independent beauty scopes 36/52/181/300/309/316/329 and first integrated FX/phone frame 387 proceed in parallel. F290 component beauty waits for its native recovery. No actor work, V02 production, final approval, 90% assertion, real-time playback or audio QA is implied by these canaries.


## R13 authorized continuation — bounded recovery and wear hierarchy

User confirmed production continuation on 2026-12-14 (UTC+7). Parent 3c01d8ec2c92807d6a13a7794984d251f9d591a7. Stage remains V01_ENV_OPEN; V02 environment and all final characters remain deferred in the required order.

Actual R12Y run49197079754 produced seven beauty frames and failed F387 after the native currency capture. Inspection of the saved scene SDNA shows bNode.name[64]: the former70/74-byte AlphaOver and mask names truncate, so exact full-name guard lookup fails. R13 uses short stable identities with an immediate collision/truncation check. Premultiplied alpha, packed image/hash, graph links, independent optical camera and numeric guards are retained.

Actual W F195/F210/F226 and their matching private reference frames show excessive pale wear coverage. R13 reduces the area/brightness of fine fragments and restores red gaps while retaining the physical metre fields, view-independent hood regions, geometry/UV/winding and all optical materials. Dirty optic revision stays unchanged for the verified winding contract. These are candidates, not acceptance.

Next bounded GitHub request:195/210/226 material risk/holdout;290 resumed component probe after successful native run49197079760;387 integrated phone/currency recovery;393 cabin entrance;401 cleared-currency holdout. All720x1280/32samples; not final resolution. Need actual PNG, packed-scene and boundary-motion review before expansion.

Full current video QA rounds:0. Visual/motion/environment pass:false. Other open defects: clean reflections/context, beach rear glass/lighting, S23 camera/trajectory/world registration and continuous motion, S24 depths/FX, cabin/phone appearance. Do not start V02 until full V01 environment acceptance.


## R13B — actual integrated currency recovered; next bounded visual candidates

R13 run49221066081 produced actual F290/F387/F393/F401. Native FX binding, PNG/EXR/mask hashes and packed reopen pixel/resource equality are verified for387/393/401. This is construction success only: actual same-time imagery still shows currency distribution/contrast, phone capture warmth and cabin differences. No visual or motion gate passes. Three dirty frames failed before rendering because the winding consumer read the overall material revision as the frozen optical revision. Producer now exposes optics_revision and consumer validates that field, falling back to legacy revision; exact native geometry/normal/optical bounds are unchanged. Do not rerun the obsolete failed source.

R12Q/Y F181 same-render passes show retained weather improvements (pale-pixel count2200→1423, not a similarity score); remaining neutral hood radiance is97.52% glossy and87.62% WORLD in the measured selection. New one-factor clean coat weight .48→.12 is a hypothesis. Apply after intake construction to cover every effective body/intake material slot. Preserve red pigment, metallic/base roughness, normal geometry, camera, physical sun and previous world improvements. Actual native52/181/290 are required before accepting.

Rear lens candidate uses only existing clear/red cover faces and native thin transmission. Two narrow trunk retainers follow source body triangles; source32/309/509 supports retainers, not a high GT wing. Cross-view32 plus300/316/329 review attachment and lamp-off state. Glass/roof lining remains unchanged pending a demonstrated shape defect. S16 lower cloud bank support is extended within the existing physical cloud field; size9 native solar glare and warm paving are scoped candidates. Source bounds/hash pins are updated explicitly, not disabled.

Next request32/52/181/195/210/226/290/300/316/329 at720×1280/32samples, max10 independent runners,181 only receives same-render component sidecars. This is still V01_ENV_OPEN. No final actors, V02 production, full-video QA, motion acceptance, 90% assertion or final delivery is claimed. The S23 joint trajectory/camera fit is independently in progress and excluded from this request.


## R13C — scoped coastal recovery and continuous-path departure canaries

R13B seven noncoastal frames proceed; actual195/226 show visibly less pale-fragment domination, a retained material-direction improvement, not shot acceptance. Actual181/290 coat reduction has too little effect to resolve the pale hood; preserve evidence and test a different physically interpretable lobe, not repeated coat tuning. Three coastal frames failed before rendering at the conservative RGB bound10.530506>9.99. Expanded bank support reaches a brighter clear-sky sector. A uniform .75 low-bright source gain preserves hue, shadow, alpha, field motion and threshold10; the complete interval bound now9.7850899176. No guard or exposure is weakened.

S23 candidate joins one continuous world path, camera, yaw, steering and root arc integration. F500 position X=-.339118 resolves a false X=0 prior; numerical mirror residual7.4px and curb<4px do not establish appearance. F522 rear hub residual remains46px. Peak acceleration45.00m/s² and rear slip remain unresolved; ordinary-road-physics and no-slip flags stay false. Camera inferred static depths touch priors. S22 launch boundary and per-wheel tangential integration are being implemented separately; these four S23 samples cannot establish cross-cut continuity. Production contact/road/history/smoke builders remain active; no static optics bypass.

Request300/316/329 and500/515/522/530 at720×1280/32samples. Final V01 environment, all continuous motion, V02 environment and both actor tracks remain unapproved. No similarity percentage or final is claimed.

Two additional R13C native canaries387/393 isolate currency diffuse fill .018→.065 with key1.8/geometry/UV/motion/exposure/compositor retained. Actual opaque EXR alpha1 already contains crushed shadows; border-based numeric prior predicts about46.5RGB8 against source46.7. Need actual native comparison; no lighting pass yet. Phone white-wipe color-space defect is diagnosed separately and intentionally not mixed into this factor test. Total9 one-frame jobs.

Before dispatch, reviewed launch bridge and per-wheel implementation are now integrated: source is stationary through494, starts moving495 and hard-cuts camera500. C2 position/yaw plus derivatives connect at500; each wheel integrates its hub velocity along the rolling axis, retaining lateral drift and no-slip=false. Native499 added to inspect the cut precursor; total10 one-frame jobs. Launch acceleration53m/s² remains an explicit physical limitation, not acceptance.


## R13D — single base-dielectric canary after measured R13B output

All seven R13B noncoastal PNGs and native receipts are retrieved and hash-verified. F181's fixed same-pixel pale selection gives median pre-glare Y .608885→.501980 (-17.56%) but encoded PNG median only .736198→.697189 (-5.30%). Remaining measured glossy contribution96.62% and WORLD87.02% do not distinguish base/metal/coat energy. R13D retains coat .12 and changes only Specular IOR Level .5→.25 against R13B. Metal .36, pigment, roughness, geometry, normals, current camera and world remain fixed. Dielectric F0 .04→.02 stays nonzero; this is a material hypothesis, not recovered original chemistry. Native52/181/290, with same-render181 component outputs, must decide. Separate camera candidates are excluded from this causal test.

R13C coast300/316/329 succeeded construction and beauty; actual imagery review is in progress. Continuous departure and currency-fill canaries remain on immutable commit40329f3. No current scene/environment/motion acceptance or full-video QA is claimed. V01_ENV_OPEN; V02 and final actors remain deferred.


## R13E — measured display-white edit with preserved native FX proof

Actual R13C completed all10 frames; PNG/receipt hashes verified. Coastal warmth/lenses and currency diffuse fill show partial improvement, but cloud structure/solar spill, money distribution, city context and continuous motion remain open. See actual still review; technical success is not acceptance.

F387 source white alpha .4945652147 and cabin F393/.6602170248, F394/.3308142293 are measured in displayed RGB. Replace old linear white fields and phone mix at387/393/394;395 is explicit clear. Preserve original packed FX EXR, native AlphaOver, mask and original main PNG. An additive same-render base branch plus color-managed export of the same FX implements the display edit with zero extra renders. Title RGB receives matching white weight, original alpha and note mask remain. Independent SHA/pixel verification explicitly links the finished image to the unchanged native proof; no prior proof hash is reassigned. Pure17 checks pass, native branch/conversion still pending.

Three jobs check386/387/388,393/394/395,396/401 to exercise actual reused-scene reset boundaries, not only isolated builds. All720×1280/32samples on GitHub. Native source/blend, white/base/FX/mask/finished evidence and boundary comparison are required before a continuous transition clip. V01_ENV_OPEN; no complete-video QA or actors/V02 start.
