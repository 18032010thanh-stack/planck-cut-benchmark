# Native actor pass: inactive interface handoff

This folder contains a compositing helper and a request shape, **not an executable
render worker or an activated workflow**. There is no shot-level actor-authoring
module yet. The Dream Character/Motion Master is not frozen. The JSON leaves those
inputs null and `authorized=false`; `validate_ready_inputs()` rejects it. No actor
or scene has been loaded, bound, rendered, or integrated for this preparation.

## Fixed environment and background selection

The exact E09 Environment Master ZIP, scene and timeline hashes are recorded in
`request.template.json` and enforced by `composite.py`. Its scene is renamed
`ENVIRONMENT_MASTER.blend` without changing bytes; the timeline retains the
original `UPHILL_ENVIRONMENT_CANDIDATE.blend` name. Do not regenerate or replace it.

The later worker downloads only explicitly selected artifacts through existing
`uphill.assemble_run.api` / `extract_artifact`. Select each raw background from the
frozen bundle's `evidence/ASSEMBLED_FILM.json` frame row, then resolve `producer_key`
through its `CAMERA_REPLACEMENT_PROVENANCE.json`. Preserve the real E08 or E09
source/run/attempt/artifact identities and producer receipt bytes. A baseline raw
PNG must not be relabelled as produced by the revised camera source.

For each frame, validate the artifact ZIP SHA, receipt SHA, requested frame,
`native_sha256`, `native_state_sha256`, `native_representative_frame`, and exact raw
`native_F####.png`. E09 replaces only F336–370; other frozen rows retain their
recorded baseline producers. An environment alias does not imply actor equivalence.
Do not feed finished `F####.png` into the compositor.

## Proposed author API — not an existing callable

```python
author_frame(ctx, frame, meshink, *, master_api) -> dict
```

The future module must be an actual pinned source file, implement
`uphill.actor-frame-author/v1`, and return the newly created actor object names,
explicit exposure/identity IDs, contact records, pose hash and actual dependency
hashes. `master_api` exposes only the frozen Dream catalog's approved symbols and
declared domains. A Dream identity is not an Uphill identity. The worker must
verify the selected template/API/domain against `MASTER_CATALOG.json`; the
compositor's gate checks the frozen bundle identity, not retarget suitability.

After both Masters and actual author code exist, the worker's order is:

1. Verify Master ZIPs/member hashes and full actor source closure. Load the exact
   environment blend in a disposable Blender process. Call `scene.frame_set(f)`.
2. Bind existing controls with `bind_frozen_context(timeline_path)`. Read current
   contact targets with `read_anchor()` / `snapshot_controls()`; never call the
   environment constructors, `scene.evaluate()` or `bake_timeline()`.
3. Within `calibrated_meshink(meshink, scene)`, call the future author API and finish
   every `Cel.done()`. Geometry/depth follows the evaluated vehicle/control anchors;
   pixel guides remain placement targets. The actor module must not change frozen
   cameras, vehicle/control transforms, geometry or animation.
4. Retain opaque environment meshes, including wheel, dash, seats, pillars and
   body, as holdouts (`Object.is_holdout=True` in the disposable pass). Preserve
   transforms and evaluated geometry; do not copy Dream's environment-deletion
   foreground block. Record the actual holdout object/material inventory and the
   unchanged environment state. Determine mixed-material faces explicitly.
5. Exclude volumetric smoke from the actor pass; its appearance remains in the raw
   background. A material with linked `Material Output.Volume` is not an opaque
   holdout. Glass is identified by `vehicle_glass` and the actual material graph.
   Do not turn glass into an opaque holdout or render reflected backgrounds twice.
6. Fail any glass/volume intersection until the exact frame has a recorded scoped
   decision. The only initial compositor mode is `NO_GLASS_OR_VOLUME_OVERLAP`,
   with actual evidence pinned by SHA and status `APPROVED_FOR_CANARY`. Then those
   non-opaque objects may be excluded from the actor pass. Closed reflective glass,
   especially U18, remains an integrated-render case unless a later explicit
   optical method and actual canary establish otherwise. No automatic exception.
7. Render only on GitHub: transparent film, RGBA8 PNG, Standard / Medium High
   Contrast, exposure 0, gamma 1, explicit straight-alpha export. Use original
   emission palette, not the AgX-compensation candidate. Record actual settings;
   confirm native PNG alpha interpretation on the first actual canary.
8. Validate raw BG and actor receipts, then call `compose_png()`. It merges in
   linearized display sRGB with no new view transform, saves a raw RGB composite,
   and invokes `uphill.finish.process_frame()` exactly once. The already baked AgX
   background does not receive AgX again. This is not integrated-render parity.

Glass/volume handling, actor-object lifetime and per-frame exposure creation must
be settled by the actual author implementation before a render worker/workflow is
written. No placeholder render command is supplied here.

## Compositing API and receipt responsibilities

`over_srgb(rgb8, straight_rgba8)` is a pure numeric primitive and is the only
function exercised by the synthetic color check. `compose_png(request, frame,
background, actor, raw_output, finished_output)` is GitHub-only and rejects missing
Masters/author code, unscoped optical decisions, mismatched size/modes, reused
composites and already-finished inputs. Both file pin arguments contain
`path`, `sha256`, and `producer_receipt: {path, sha256}`.

The future render worker must validate the **contents** of those receipts before
calling the helper. Pinning their bytes alone is not actor/occlusion verification.
The actor receipt needs actual source commit, request/hash, run/attempt/job,
frame, PNG hash, Standard/look/alpha settings, actor-source closure, both Master
hashes, frozen scene/timeline hashes, paired background native state/hash,
camera/pose/exposure signatures, holdout inventory and scoped optical evidence.
The compositor returns input/receipt hashes, raw/final output hashes and
`actor_free=false`; persist this record with real worker identities. Do not pass
the combined character film through the environment-only `collect_finished()`
contract, which requires `actor_free=true`.

Finishing remains after merge: curb vignette, full-picture radial blur,
threshold/inversion, then sharp title/subtitles. The required authored impact /
departure graphic overlays F394–397 are separate unfinished final-compositing
work; this helper does not falsely complete them. Insert their later approved
implementation at its declared position before title/subtitles.

The numeric check verifies transparent/opaque endpoints, half-alpha linear-light
mixing, and null-input rejection. It does not test Blender holdouts, glass,
antialiasing parity, final colors, contacts or render time. One actual scoped
canary is still needed after the gates; no new review-round requirement is added.

Local implementation basis: `uphill/render.py`, `uphill/finish.py`,
`production/render.py`, `production/finish.py`, `production/build_master_bundle.py`,
the existing frozen-context binder, calibrated meshink adapter and driving
candidate. This folder changes none of them.
