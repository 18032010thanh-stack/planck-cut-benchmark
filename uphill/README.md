# Driving Manual Uphill — native environment candidate

This branch implements the authorized environment-first order. Dream House and
Character/Motion Master completion follow; character integration into Uphill
begins only after the environment is actually reviewed and frozen.

## Current scope

454 original positions at 24 fps, 1080 × 1920, 24 visually confirmed shot ranges.
The candidate contains native Blender geometry, licensed vehicle base assets,
an editable detailed cabin, procedural street materials, physical camera moves,
vehicle/controls animation, and a frame-exact finishing script. It has no actor
drawings, actor shadows, actor reflections, or reference-video image planes.

The E03 ten-view request and separate E04 gear/garage correction are visual candidates, **not an approved master**. No visual
similarity percentage is assigned from code, geometry, hashes or job success.
Only free GitHub-hosted runners are authorized. `render.py` refuses production
rendering outside GitHub Actions.

## Reproduce

Install `uphill/requirements.txt` in Python 3.11 and Node/npm for the pinned
meshoptimizer decoder. `python -m uphill.prepare_assets --asset-dir uphill-assets`
downloads hash-pinned CC BY source assets and decodes them without changing
geometry. Asset origins, rights and modification notices are recorded in
`asset_manifest.json`; reference videos are not repository assets.

`uphill.scene.build(asset_dir)` creates the complete environment. All vehicle
roots use metres, forward −Y and driver-left +X. The road centerline is x=0;
the hero lane is x=−1.7. `road_z(y)` is the common support surface. One evaluator
owns camera, car transforms, wheel rotations, steering, gear and pedals.
Grip/seat/foot anchors belong to the actual evaluated car or control.

`bake_timeline()` records all 454 object/camera positions in an editable Blender
scene. Source exposure F0001 corresponds to time 0; time=(frame−1)/24. Post
finishing applies only authored typography and optical effects to native output.
The source's impact changes at F394–397 retain the yellow title.

## Render and receipts

Updating `uphill/request.json` on this isolated branch invokes
`.github/workflows/uphill-environment.yml`. Each job renders only its requested
positions and uploads its own outputs even if another job fails. Receipts retain
the exact source commit, request, asset hashes, scene hash where archived, camera
and control states, native image hashes and finished image hashes.

Do not mix older output by download order. Do not label an environment or action
library as final from a successful render run. Retain the last reviewed version
when making a scoped repair.

The worker matrix is written directly in the workflow to avoid a separate
runner allocation before the canary workers can start. Update that matrix and
its `EXPECTED_REQUEST_SHA256` together with each new request. Each worker still
validates the complete bounded request before installing render dependencies.

## First observed repair

E01B run `49237066968`, successful `rear-queue` job, produced actual F0280
(artifact `16727993699`). Building took 12.072 s; rendering and finishing took
85.108 s. The image exposed underlit street-level surfaces, undersized/low queue
framing, a cabin ceiling protruding outside the hero roof, and an empty distant
junction. The subsequent F0080/F0129 images confirmed the same illumination
issue; F0080 also required a closer, lower rear-quarter camera. E02 corrects those visible defects, fits fixtures below the measured
original curved roof, moves the gear camera clear of its seat-back blocker,
keeps following cars behind the moving hero, and makes bounded pickup/bonnet
refinements. A foreground lamp foot restores the curb-shot landmark. The R34's
existing forward direction was verified and retained. No visual acceptance is
claimed for these changes until their GitHub images are inspected.

`native_equivalence.py` supports exact native-state reuse for the later complete
environment film. It compares every actual alias state at runtime and finishes
every output frame separately. A source-bound 454-frame equivalence manifest
must be regenerated after these repairs before reuse is enabled. Motion blur
and animated sample seeds invalidate point-frame reuse and are rejected.

## Current bounded correction

E03 run `49245510951` continues on its original source. Its actual F129
exposed the incorrect apartment placement after the low garage was introduced.
The separate correction workflow uses only standard free Ubuntu 26.04 workers
for F40 and F129, without canceling E03. It also verifies the packed scene and
exports all 454 baked camera/control positions to `INTERACTION_TIMELINE.json`.
This contract includes actual object-local and world contact targets; it does
not claim actor contact or visual approval.

The full film preparation uses 20 workers and source-bound native-state reuse.
`assemble_run.py` verifies one complete production run, its adapted audio and
packed scene/interaction hashes, then produces the review MP4 and a separate
source bundle. Neither job success nor assembly promotes an environment master.
