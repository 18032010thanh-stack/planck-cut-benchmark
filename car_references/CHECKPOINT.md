# Car reference videos — production checkpoint

## Authority and preservation

- Task: faithfully recreate Selling Your First Car, then That Friend Who Drives Like We Respawn.
- Repository: 18032010thanh-stack/planck-cut-benchmark, independent branch car-references-v1v2-20261213.
- Frozen inherited Dream House commit: 36c87bd727e44c91f6d178616a97a6524497be0b. Original branch/source untouched.
- GitHub Actions is the only permitted Blender rendering environment. No local Blender renders.
- No AI-generated imagery and no reference-video textures. Native geometry, licensed source models/maps, native 2D drawings in later stages.

## Current actual state

VIDEO_01_SPECIFICATION: COMPLETE_INITIAL_OBSERVATION — 24 shots; 623 frames; 1080×1920; 24 FPS. Camera reconstruction values remain hypotheses until rendered.
VIDEO_01_ENVIRONMENT: IMPLEMENTATION / R03_BROAD_CANARY_QUEUED.
VIDEO_01_ENVIRONMENT_PASS: FALSE.
VIDEO_01_ENV_QA_GRAPHICS: ROUND1_FAIL_REPAIRS_IN_PROGRESS.
VIDEO_01_ENV_QA_MOTION: NOT_STARTED.
VIDEO_01_ENV_QA_FULL_COMPARISON: NOT_STARTED.
VIDEO_02_SPECIFICATION: NOT_STARTED (ordered gate).
VIDEO_02_ENVIRONMENT_PASS: FALSE.
CHARACTER_STAGE: NOT_STARTED (both environments must pass first).
VIDEO_01_FINAL_PASS: FALSE.
VIDEO_02_FINAL_PASS: FALSE.

## Implemented capabilities

- Selected source/hash/rights manifest and exact E46 coupe with interior and wheel/steering pivots.
- New native environment locations for all observed Video 1 contexts; reusable imported architecture, palms, foliage and photographic surface maps.
- Car clean/dirty/bare-metal repair states and explicit physical contact anchors; still candidates, not ASSET_READY.
- 24-shot deterministic frame builder, camera schedule and non-character transitions.
- Isolated pinned Blender workflow, source identity checks, bounded chunks, CPU render, packed scene save/reopen and independent frame/scene/receipt artifacts.
- Reference file and soundtrack remain separate from reusable public source; generated phone screen must come from same-frame native Blender capture.

## Current render request

v01_env_r01_canary_3: F101 exterior hero; F242 bare-metal wheel repair; F410 in-car viewpoint. 540×960, Cycles CPU24, three independent jobs, packed scene save/reopen. GitHub run 49129442657, attempt1, immutable source commit157dec5ff59f6070688ae8ebb1fb15ffdfe878b6. Actual result: F101 and F242 technically passed and were visually reviewed; both require repairs. F410 did not render: first download403, then partial-rerun plan artifact identity bug. No blind retry; workflow identity repaired before next request. Run URL: https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49129442657 .

R02 request: v01_env_r02_camera_wheels_cabin, F52/F101/F242/F410, same 540×960 CPU24. Corrected measured camera projections, mirrored wheel face winding, targeted panel normals, thin-sheet lamp glass, distant skyline, low warm sun, flat title, partial-rerun artifact identity and verified official Blender mirror fallback. Rendered quality remains unverified until artifacts exist.

## Known unvalidated risks

Exact framing, skyline, source-model material and headlights, interior topology/visibility, removed-wheel alignment, door/window glass, all transitions and secondary phone capture. Native snapshots alone do not prove whole animation. Environment motion must be inspected at actual speed; character areas excluded from environment QA.

## Next actions and gate order

1. Run real GitHub canary; repair root causes before additional render sampling.
2. Environment Video1 graphics QA across all24shots, temporal risk clips, then complete623-frame environment film and synchronized comparison (three distinct rounds).
3. Save source/scenes/assets/interactions/receipts. Only then mark VIDEO_01_ENVIRONMENT_PASS.
4. Analyze and build Video2 environment, same three rounds, then freeze both environments with source/asset identities.
5. Develop 2D A or A+B characters Video1, validate actual hard poses/interactions, then Video2 characters.
6. Three final QA rounds per film, requested final videos/comparisons/contact boards, downloadable independent video/source/asset packages and verified Production Master.

Never infer a quality PASS from workflow success, complete coverage, or inherited checkpoint labels. If two fixes do not improve the same defect, investigate and change method. Only rerender affected frames/scenes/layers.

## Actual R02 result and current repair

Run 49130404169 / attempt1 / commit824863ae93a8ba179c98db112824f208d357ee99 rendered all four F52,F101,F242,F410 successfully. Wheel winding diagnostics report zero remaining opposed faces; original vertex positions preserved. Exact-camera placement and wheel readability improved. Graphics still FAIL: skyline/frame composition, garage architecture, cabin viewpoint and title require fixes. No motion or whole-video gate passed.

R03 adds actual-camera corrections, source-derived headliner, complete phone UI with own-render screen, public-domain banknote scan materials, actual ending crash debris and curb/sidewalk/facade relationships. The final-shot punchline was re-observed: flying wheels and nose/bumper pieces after offscreen collision, not a red bench. Native sharp title rendering and verified assembly tooling are implemented but await GitHub evidence.

R03 request: 19 real scene frames82/101/114/137/166/195/225/242/258/270/285/329/385/410/438/466/483/515/598, 540×960 CPU24, oneframe/job,12parallel. All locations plus title/phone/cabin/debris risks; visual acceptance pending actual artifacts.

R03 infrastructure recovery: F466 failed BEFORE Blender because apt updated unrelated Microsoft package feed (HTTP403). Separate request v01_env_r03_recover466_ubuntu_sources uses unchanged R03 visual source and authenticated Ubuntu-only dependency sources. Successful frame artifacts from49131641317 are retained; no batch retry.
