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

The E05 camera batch and E06 body correction are visual candidates, **not an approved master**. No visual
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
roots use metres and forward −Y. Hero and pickup drivers are at+X; the Skyline
driver is at−X, matching its native cabin. The road centerline is x=0;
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

E03 run `49245510951` and E04 run `49248607507` provided actual native
images. E05 combines the observed repairs in one ten-view request:
opening1, gear40, driver66, rear80, garage129, pickup214, skyline246,
rear-queue280, driver-close288, pickup-reaction428. The source-grounded changes cover camera
framing, thin glass without refractive double images, body normals, the gear
boot, gauge ordering, swept wing supports and the garage facade tone. The early
one-metre queue setback and approach throughF124 are explicitly inferred; hero
motion and all later queue positions are retained.

The steering rim previously crossed the windshield plane. Moving its parent
16 cm rearward preserves local grip coordinates and provides space for the
source-like inside camera. Camera projection/clearance checks are geometric
evidence, not image approval. E05 must still be viewed.

The packed scene exports all454 baked camera/control positions and38 scene
contact targets to `INTERACTION_TIMELINE.json`. These are object-local/world
positions; they do not certify actor contact. The full film uses20 workers and
source-bound exact native-state reuse. `assemble_run.py` downloads four worker
artifacts concurrently, verifies full coverage and provenance, and produces the
review MP4 plus a separate source bundle. A single actual whole-film review
covers image, motion and continuity; only concrete defects trigger repairs.

The adapted TTS/SFX track is independent of the source audio. Sample length,
peaks and cue timing were checked; the active review model cannot audition
returned audio. This limitation remains explicit. Neither successful jobs nor
successful assembly promote an environment master.

## E06 observed body/profile correction

E05 actualF214 exposed the remaining boxy pickup body and the wrong residential
ground floor behind it. The bounded replacement search found no suitable free
redistributable exact-generation asset; seePICKUP_ASSET_DECISION.md. E06 changes
the native pickup front roof/glass rake, curved pillars/door/fender, black oval
mirrors, and the single canopy storefront block. Cameras, car/control tracks
and11 public pickup interaction anchors are retained. One actualF214 render
checks this correction on standardUbuntu22.04 while the E05 jobs continue.
No actor is inserted and no visual acceptance is claimed from geometry checks.
The E05 equivalence manifest must be regenerated against this changed source
before full production; its old source hash cannot be reused.
