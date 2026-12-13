# Car reference videos — production checkpoint

## Authority and preserved baseline

- Repository: 18032010thanh-stack/planck-cut-benchmark.
- Independent production branch: car-references-v1v2-20261213.
- Dream House baseline: 36c87bd727e44c91f6d178616a97a6524497be0b on dream-house-dual-20261212; preserved.
- Blender rendering only on free GitHub Actions. No local/cloud-workspace Blender execution or render has been run.
- No generated imagery, reference-frame textures, or old character beauty frames are scene inputs. Source/rights locks distinguish video use from public redistribution.

## Current actual state

VIDEO_01_SPECIFICATION: INITIAL_COMPLETE — 24 shots,623 frames,1080x1920,24 FPS. Reconstruction parameters remain candidates until actual reference comparison.
VIDEO_01_ENVIRONMENT: R06_COMPONENT_CANARY_COMPLETE_GRAPHICS_FAIL; R06B_JOINT_CONTEXT_MATERIAL_CANARY_PREPARED.
VIDEO_01_ENVIRONMENT_PASS: FALSE.
VIDEO_01_ENV_QA_GRAPHICS: ROUND1_FAIL_REPAIRS_IN_PROGRESS.
VIDEO_01_ENV_QA_MOTION: FIRST_CONTIGUOUS_MONEY_CLIP_COMPLETE; OBSERVED_MOTION_DEFECTS_REMAIN — no motion pass.
VIDEO_01_ENV_QA_FULL_COMPARISON: NOT_STARTED.
VIDEO_02_SPECIFICATION: NOT_STARTED — ordered gate.
VIDEO_02_ENVIRONMENT_PASS: FALSE.
CHARACTER_STAGE: NOT_STARTED — both environments must pass first.
VIDEO_01_FINAL_PASS: FALSE.
VIDEO_02_FINAL_PASS: FALSE.

## Latest completed evidence

- R04 source c5622a0fa78ade473f697b9baf5f7dd24d5ff054; run49133805885/attempt1. All16jobs, including14two-frame render chunks, completed successfully.
- All28 actual PNGs and receipts recovered. CRC, pixel decode, file/source/plan hashes verified. Three scene-linear phone EXRs fully decoded as finite32-bit RGB and matched packed-resource receipts. F144 recomposition from its own two native components and title is pixel-exact. F386/F394 native title-mask counts verified.
- Twenty-five packed scene save/reopen records verified from receipts; the .blend artifact bytes have not yet been independently downloaded and rehashed. These files are frame snapshots, not a claim of a single baked full-film scene.
- F386 mask covers zero title pixels because the old bills are too small; this is an actual geometry/timing defect despite successful mask export.
- This is sampled technical evidence, NOT visual acceptance, continuous motion QA or a complete environment film.
- Detailed findings: qa/ENV_R04_FINDINGS.json and qa/ENV_R04_TECHNICAL_AUDIT.json. Earlier R01–R03 and isolated F466 setup recovery remain in Git history and QA records.
- Comparison boards use reference-left/render-right at identical absolute frames. Character regions and later dialogue subtitles are excluded from environment evaluation.

## R05 affected corrections

- Lookout: terrain boundary ground contact, sign lettering depth, observed opening skyline and low-view pole/foliage context; calibrated skyline of F101 preserved. Sky/pavement color changes derive from unobstructed source/render regions, not overall exposure guessing.
- Vehicle: source-derived rim web geometry and hard profile normals; neutral machined channel/narrow lip; existing tire/brake/rear barrel geometry protected. Native clean rear LUGAN 3D/PARAGUAY plate. Black mirror housings match visible reference.
- S11: actual Poly Haven CC0 cordless drill,2926triangles and1Kmaps, original download hashes checked; fitted tip/grip/trigger anchors near upper arch, not central wheel lug. Actual F225 import/material proof pending.
- Damage: clipped glass-surface fracture curves, correct attached panel islands, positive deformation Jacobians and preserved unrelated geometry; broad R04 dirt shader retained.
- Bridge: licensed roadbed retained; repeating imported truss bays replaced by dimensioned native full-depth portal girders. Physical car/road fill and earlier turn timing require native canary proof.
- Neon: full shop and tower depth adjusted to observed angular scale. Campus R04 wide-angle geometry retained until an actual remaining defect warrants change.
- Coast: lower camera restores horizon while preserving rear-car envelope; grounded source-matched palms and granular surface. Remove redundant HDR/Nishita sun disks and use one coherent moving native sun.
- S08: actual native subframe car/camera/wheel samples add observed road-travel blur. State save/reopen validation now covers the shutter settings and animation curves.
- Money: source-phased foreground banknotes, specific held poses, independent native SOLD stencil and disappearance by F401. Keep verified currency scans and object-index mask path. Opaque white and transparent cabin transition remain actual-frame QA targets.
- Sale/crash: joint camera/car/credible standing-locator fit; small physical cabin bounce-light candidate for readable upper trim; keyed departure heading and camera motion, continuous van/SUV travel. Crash flash belongs at F560. Actual detached door/mirror replaces mistaken bumper; wheel/road contact, plate bounce, dust and vignette require motion proof.

## Render operation and next step

- Latest completed request: v01_env_r04_root_cause_canary,28frames at720x1280,Cycles CPU32.
- R05 source1ebc4badcd81b0b4366c2b117ac2fb22b752d05f/run49137133288/attempt1 completed. All27produced frames and12job receipt directories recovered; three money chunks failed on the same deterministic tessellation error. Seven missing frames383/384/386/388/394/400/401 were recovered in the isolated fixed-source run below. Both sources remain separately identified; no mixed-source full-film claim. See qa/ENV_R05_FULL_TECHNICAL_AUDIT.json.
- R06 component canary source97bc8f4cb307b4e305076a850ddb0c1ee5f7125d/run49139974291/attempt1 completed all10jobs. All16 PNGs,8job receipt directories,plan andasset receipts were recovered and verified. Technical evidence is in qa/ENV_R06_COMPONENT_TECHNICAL_AUDIT.json. F388 SOLD is readable again, but sky/palm/context/front-aperture/cabin/material differences remain: GRAPHICS_FAIL. Packed-scene save/reopen is receipt-verified; .blend ZIP bytes have not been independently rehashed.
- First contiguous money motion source5acc037468141c48304367ee7d4a50d50cfe545a/run49140844298/attempt1 covers every frame382..402 at24FPS,720x1280,CyclesCPU32. All21 PNGs and7job receipts were verified and assembled into native and synchronized reference-left comparison MP4s:0.875s,21frames,24FPS,intentionally silent. File/decode/PTS/hash evidence: qa/ENV_R06_MONEY_MOTION_TECHNICAL_AUDIT.json. Dense21-frame visual review found missing pose holds387→388/393→394/399→400, an abrupt phone bleach at388 instead of starting387, a SOLD tail disappearing396 instead of fading through397, and sparse/smooth paper forms. See qa/V01_R06_MONEY_MOTION_VISUAL_AUDIT.json. No MOTION_PASS; helper repair is isolated from this next environment canary.
- Actual R04 beauty measurements are mostly20–67seconds/frame, with difficult cabin frames88–97seconds; auxiliary phone passes about9–15seconds. Use measured timing for bounded chunks; no full623frame batch before the revised foundation has been checked.
- Render only on GitHub, recover failed jobs/frames independently after diagnosis, and inspect early artifacts immediately. Do not reuse rejected-quality frames in the final output.
- After graphics risks improve, verify continuous24FPS motion clips: S08 travel/crossfade, S13 bridge turn, money382–402, departure500–533, crash556–622. Then complete623-frame environment and synchronized full reference comparison.
- Three QA rounds are graphics, motion and whole-film checks, not three compulsory full renders.

## Audio and durable production

- Original AAC-LC stereo44.1kHz packets are extracted identically to the provided reference. All1120 packet hashes and timestamps match; no decoding errors found.
- Video is25.958333s; source audio26.006349s. Preserve the non-silent48.016ms audio tail; no shortest trimming, resampling or normalization when muxing final. Signal audit does not claim auditory listening or a transcript.
- Source, manifests, attribution, preparation/build/verification code and interaction metadata are committed. Locked downloads remain reproducible. Final accepted scene/asset packages need durable GitHub storage beyond temporary Actions artifact retention.
- Do not commit reference MP4s, extracted reference images/audio, obsolete failed frames, unneeded caches or raw logs to the public repository.

## Active isolated recovery

R05 money helper treated integer tessellation indices as coordinate vectors. Fixed helper SHA25621d6a7ff28a502c6932029efd9467b40d0469a4e4dbeb58e2ec98a0334638c96 also removes the old Phone UI SOLD text, which previously survived the border-only hiding rule. Requestv01_env_r05_money_recovery selects only383/384/386/388/394/400/401 at the same render profile. Other R05 jobs continue unchanged. See qa/ENV_R05_MONEY_RECOVERY.json. Recovery commit ba119a6f6272d67d518888e336118db7063e1cd0; run49138342207/attempt1 completed all4renderjobs. All7frames recovered; CRC/decode/source/plan/file hashes pass. Paper/title coverage improved; opaque white-field bloom washes out SOLD and is corrected in pendingR06. Continuous motion is not yet validated. See qa/ENV_R05_MONEY_TECHNICAL_AUDIT.json.

## Observed hand props

R06 includes a native bronze/gold triple-camera adaptation of the verified CC0 phone for lateS03/S04/S06, and a strapped USD100 bundle forS19/S20/S21. The licensed source body/UVs and physical world/vehicle anchors are retained; only observed optics/layout change. Public-domain federal currency scans and exact file hashes are in assets/CASH_SOURCE_RECORD.json. Actual placement, future grips and occlusion still require QA. No final character contact is claimed.

## Ordered continuation

1. Finish Video1 environment graphics, motion and full-film QA; save accepted source/assets/interactions/video and evidence. Only then VIDEO_01_ENVIRONMENT_PASS.
2. Analyze/build/QA Video2 environment; freeze both environment source and asset hashes.
3. Video1 2D A or A+B characters and actual hard-pose/contact proof, then Video2 characters.
4. Three final QA rounds per film, four requested environment/final MP4s, synchronized comparisons, large boards, independent downloadable video/source/asset packages and functional Production Master.

No similarity percentage is fabricated. Workflow success, frame coverage and a few good images never imply visual acceptance. If two repairs fail to improve a defect, reconsider its method/root cause before another render. Preview delivery is not an approval pause.

## R06 current component correction

Request v01_env_r06_native_component_canary contains16actual frames,720x1280,CyclesCPU32,2frames/chunk,8parallel. Source97bc8f4cb307b4e305076a850ddb0c1ee5f7125d; run49139974291/attempt1; plan6dea3db14c7461e17425a0019f6fc8c29b37f889beeeab00bc349bde0fb98950. New native helpers correct lookout pavement, source-derived PWA fans/skirt, Art Deco street architecture, coast sun/dusk, observed handprops and physical anchor aliases. Clean-front asset adaptation preserves outer body/rims/contact. S13 smoke andS22 grounded van camera corrections are included. See qa/ENV_R06_COMPONENT_CANARY.json. No graphics, motion or environment pass. Independent S04/S06, S08 andS10 context corrections continue while this native canary checks the frozen components.

## R06B scoped native canary

- S04/S06 roadside/ridge geometry and a joint near-subject camera/phone fit; S02 parking context. Preserve S01/S03 fitted anchors.
- S08 joint road axis, car trajectory and camera aim, plus observed native buildings/rail/palms; no road-only rotation.
- S10 fixed native mall facade and joint camera/owner structural fit. The central photographic six-person poster remains an explicitly unresolved asset/layout proxy, not ASSET_READY.
- Golden camera sky radiance, S23 flat soft tire deposits and physical smoke, S24 brief impact veil and actual detached-door landing orientation. These are candidates until native proof.
- These local changes are not part of the immutable R06A component or money motion runs. Do not attribute their expected behavior to those artifacts.

### R06B selected source and render intent

- Request `v01_env_r06b_joint_context_material_canary`:27frames,720x1280,CyclesCPU32,3frames/chunk,9parallel,40minute timeout,save/reopen Blender scene. Frames0/28/52/69/82/101/114/150/166/181/210/258/270/300/309/329/410/438/466/483/515/522/530/560/572/598/606. This checkpoint is frozen into the dispatch commit; discover its exact Actions run by that immutable commit, then record it in the next checkpoint.
- Actual-source bridge asphalt object material, optical-depth smoke and world advection replace the hidden under-deck correction. Source UV/geometry/contact are preserved.
- PWA source palm islands retain texture/UV/trunk/root, and broad fans are articulated below petiole anchors without extra green saucers or per-vertex height clamping.
- Front aperture/halo/splitter changes preserve outer body and wheel contacts. Exact bumper triangle rays at270 confirm visible aperture elevation, not an incorrect edit based on one outer low vertex. Cabin reflection uses symmetric thin-sheet Fresnel; backfaces no longer create false total internal reflection. All are pending actual native images.
- S16/S17 sky uses source-derived sparse color parameters, the pinned AgX transform, world-altitude interpolation and two independently licensed HDR cloud patterns. It never maps reference imagery. The Belfast HDR is verified CC0/use+redistribution and remains a camera-validation candidate.
- Lookout ground only: broader128px linear-filtered derivative, bounded warm albedo and reduced high-frequency specular/bump. Neon retains its prior512px road until its own scoped repair.
- S08 fixed world and joint car/camera motion, S10 mall/owner structural locators, S06 camera+phone+body guides, S24 rigid detached door/plate and tower changes are included. S10 portrait advertising remains an unresolved proxy.
- Golden camera-visible sky changes do not alter the physical lighting. S23 flat tire traces and smoke and S24 brief impact veil require continuous motion QA after still-frame proof.
- Independent next work, excluded from this canary: money motion repairs, garage window/ceiling layout and neon tower-light/material calibration. No Video2 or final-character work begins before Video1 environment acceptance.
