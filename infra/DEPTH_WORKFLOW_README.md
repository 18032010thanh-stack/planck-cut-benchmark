# Source-bound own-depth auxiliary workflow

This workflow is local preparation until root explicitly publishes an authorized `infra/depth_request.json`. The template `infra/depth_request.example.json` is deliberately unauthorized and contains no fabricated source hashes. It must bind the **selected replacement native scene**, never silently reuse the earlier R20/R07 scene.

## Inputs and identity gates

For each independent variant, fill the actual GitHub source run/artifact IDs, archive SHA256 and byte count, source commit, exact ZIP members for the packed `.blend` and native receipt, `.blend` SHA256, embedded builder text name/SHA256, and native beauty `source_id`. The job verifies GitHub API metadata, downloaded archive bytes/SHA/CRC, native receipt source/commit/native resolution/32 beauty samples, and the receipt's scene member hash. Blender opens this exact file with script auto-execution disabled, verifies embedded source text without executing it, and never invokes either builder.

The planner accepts exactly frames200–356,1080×1920,24fps,Cycles1sample/CPU4,20frames per chunk, both variants. This yields16 jobs; max parallelism remains capped20 and actual scheduling depends on the account's shared capacity. A stale source, placeholder hash, or wrong dimensions fails before rendering.

## Per-variant geometry selectors

V1 marks the30 primary R21 panels with `r21_ruin_roof_only` and the `broken roof panel` prefix. The3 retained shards are excluded. Actual evaluated vertices at220 define the lower plane and footprint; reviewed planeZ5.71,footprintX95.03–104.92,Y−1.44–11.04. The9 explicit actor roots select their mesh/curve descendants; baked visibility determines which appear. The earlier R21 pilot contained1016 actor objects. The final neck repair changes this count: the authorized request must bind the measured count from the selected packed scene, so the example count is intentionally null.

V2 selects the original-derived `roof_R08_existing_plaster_panel` with `source_asset=plaster-ceiling-panel`; actual evaluated vertices at220 define its upper planeZ4.05 and footprintX−9–9,Y−5.3–15. Actor selection uses `source_asset=casual-walker` (4 body/outline meshes across both actors). Each variant uses its own meshes,camera,animation and footprint. No geometry transfers between variants.

The architectural plane/footprint sampled before renovation remains fixed when roof pieces fly away. World-infinite depth enters `roof_sky_scope` only when the corresponding own-camera ray points upward, intersects the roof plane in front of the camera, and lies within the physical footprint. Other world gaps remain raw infinity but are excluded from the roof mask. No color threshold, reference picture or synthetic image supplies the mask.

## Passes and compact output

The producer temporarily disconnects material/world volume outputs in memory and substitutes zero-density absorption, matching the reviewed depth pilot. Beauty files and the input scene remain unchanged. Cycles Z and object-index1/IDMaskAlpha are written as temporary32-bit EXRs, decoded using Blender, then deleted after each frame. No Combined beauty image is saved.

Each compressed NPZ contains `depth_mm`uint16,`actor_mask`uint8,`roof_sky_scope`bool,`frame`,`resolution`,`source_scene_sha256`,and`camera_hash`. Finite depth rounds to nearest millimetre with measured error≤0.5mm.65535 is reserved for all world infinity. Finite depth beyond65.534m fails instead of silently clipping and violating that error bound. Actor mask is exactly `np.where(IDMaskAlpha > .01,255,0).astype(uint8)`.

The collector validates every NPZ SHA/byte count,type,shape,frame,scene and camera binding; requires exactly157 frames per variant; rejects finite pixels in the roof-sky mask and conflicting duplicate frames. It produces `V1/DEPTH_MANIFEST.json` and `V2/DEPTH_MANIFEST.json` with the exact contract consumed by `shared/tools/depth_composite.py`, plus compact NPZs and original receipts. It does not duplicate `.blend`,beauty PNGs or EXRs.

The common compositor retains the already reviewed density0.018,start2.5m,cap0.24,with fade336–356. Those artistic parameters are outside this producer; source masks are actual own renders.

## Measurements and recovery

`depth_receipt.json` records source artifact provenance, preparation wall, total command wall,child CPU,peak RSS,GitHub run/attempt/job identity and pipeline source hash. `DEPTH_RENDER_METRICS.json` records each render/pack interval,camera,roof bounds,actor count and quantization evidence. Cost accounting labels these `depth_auxiliary`, separately from beauty frames; API runner wall includes setup/download/render/upload and must not be added again to command wall. Failed-only job reruns retain completed artifacts. No renderer experiment or new paid compute service is involved.

## Publication checklist for root

Publish `infra/depth.yml` as `.github/workflows/dream-house-depth.yml`, plus `infra/depth_plan.py`, `infra/depth_job.py`, `infra/depth_collect.py`, `shared/tools/depth_scope.py`, `shared/tools/render_depth_passes.py`, and the existing pinned `infra/setup_blender.sh`. Publish an authorized request only after the selected current `.blend` artifact and native receipt have been verified. The source artifact need not wait for its complete beauty run, but the exact packed scene must already exist. The workflow has read-only repository/Actions permissions.
