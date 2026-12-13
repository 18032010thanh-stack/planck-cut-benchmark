# Car reference videos — production checkpoint

## Authority and preserved baseline

- Repository: 18032010thanh-stack/planck-cut-benchmark.
- Independent production branch: car-references-v1v2-20261213.
- Dream House baseline: 36c87bd727e44c91f6d178616a97a6524497be0b on dream-house-dual-20261212; preserved.
- Blender rendering is permitted only on free GitHub Actions. No local/cloud-workspace Blender renders have been run.
- No generated imagery, reference-frame textures, or old character beauty frames are scene inputs. Source/rights locks distinguish video use from public redistribution.

## Current actual state

VIDEO_01_SPECIFICATION: INITIAL_COMPLETE — 24 shots,623 frames,1080x1920,24 FPS. Reconstruction parameters remain candidates until direct rendered comparison.
VIDEO_01_ENVIRONMENT: R03_REVIEWED / R04_ROOT_CAUSE_REPAIRS_PREPARING.
VIDEO_01_ENVIRONMENT_PASS: FALSE.
VIDEO_01_ENV_QA_GRAPHICS: ROUND1_FAIL_REPAIRS_IN_PROGRESS.
VIDEO_01_ENV_QA_MOTION: NOT_STARTED.
VIDEO_01_ENV_QA_FULL_COMPARISON: NOT_STARTED.
VIDEO_02_SPECIFICATION: NOT_STARTED — ordered gate.
VIDEO_02_ENVIRONMENT_PASS: FALSE.
CHARACTER_STAGE: NOT_STARTED — both environments must pass first.
VIDEO_01_FINAL_PASS: FALSE.
VIDEO_02_FINAL_PASS: FALSE.

## Latest completed evidence

- R03 source a4cc3580c144210f3e32872891006dd2574eeb74; run49131641317/attempt1. Eighteen of19 requested frames rendered and were recovered.
- F466 failed before Blender because an unrelated Microsoft apt source returned403. Recovery source023cb6bad710004a9b6f51dca3090b0898e29a40; run49132212415/attempt1 succeeded with unchanged visual source. Only that missing frame was recovered.
- All19 actual frames are now available and reviewed. This is sampled graphics evidence, not a film/motion/visual pass.
- Detailed issues and provenance: qa/ENV_R03_FINDINGS.json. Earlier R01/R02 evidence remains in their QA records and Git history.
- Review boards have reference on the left and actual GitHub render on the right. Character regions are excluded during environment assessment.

## Active corrections and production capabilities

- Correct bridge deck height/longitudinal axis; reference-fitted vehicle turn and camera.
- Reference-specific roadside signs, open parking landscape, low campus architecture, blue-hour shop street and sale-street depth.
- Source-derived20-spoke recessed rims preserve tires/brakes/rear barrel. Dirty shader now uses broad wear and localized dirt; geometry damage remains separately reviewable.
- Golden sky lighting removes the HDR source high sun; dry ground roughness respects measured map range. Sky camera color is separate from car illumination.
- Phone captures own scene-linear FLOAT32 OpenEXR on GitHub, packs and validates it. Display PNG is review-only; no double AgX texture path.
- Native sharp title, frame-specific two-scene crossfade, foreground banknote object-index mask, explicit white-field fade.
- Deterministic finite smoke births/lifetimes and analytic emitter history replace modulo-wrapped puffs.
- Camera/vehicle/contact metadata, asset provenance, packed scene save/reopen and independent frame/scene/receipt artifacts are implemented. Saved .blend files are explicit frame snapshots, not claims of a baked full animation.

## Current request and immediate continuation

- Request: v01_env_r04_root_cause_canary.
- 28 selected real frames covering all24shots and transition risks;720x1280,Cycles CPU32,2frames/job,12parallel,40-minute job bound. Not yet a completed run.
- Freeze contributors, compile/validate all source and manifest, commit exact source to this branch, run GitHub request and inspect early-risk results as artifacts appear.
- Repair failed jobs independently after identifying cause. Do not rerun valid jobs or reuse any rejected-quality frame in a final output.
- After graphics foundation improves, run actual-speed motion clips, then the complete623-frame environment with synchronized reference comparison. The three QA rounds are distinct checks, not three compulsory full rerenders.

## Ordered gates after this checkpoint

1. Complete Video1 environment graphics, motion and full-film QA; save accepted source/assets/interactions/video and evidence. Only then mark VIDEO_01_ENVIRONMENT_PASS.
2. Analyze/build/QA Video2 environment; then freeze both environment source and asset hashes.
3. Video1 2D A or A+B characters, actual hard-pose/contact proof, then Video2 characters.
4. Three final QA rounds per film, four requested environment/final MP4s, synchronized comparisons, large boards, independent downloadable video/source/asset packages and functional Production Master.

No similarity percentage has been fabricated. Workflow success, full frame coverage and a few good images are never visual acceptance. If two repairs fail to improve a defect, reconsider its method/root cause before another render.
