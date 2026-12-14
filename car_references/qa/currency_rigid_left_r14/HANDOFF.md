# Two rigid currency paths after the actual J review

**Status: frozen candidate; numerical isolation and geometry checks pass. Native appearance and motion remain pending.** This is a two-note change. It does not complete the currency effect or claim a recovered reference particle count.

## Why this change

Actual J run `49232568446`, source `8a4525e4763db861b9c345f9777b1dfe5676beaa`, passed all eight native capture, binding, EXR/mask, display-white and title-chain checks. Its F387 display-white improvement is retained. The currency layout still failed visual comparison.

At F393 the source1080 region `[30,1140,490,1360]` contains paper. The actual J note-only mask and FX alpha are both exactly zero there, and no native note bounds intersect it. The cause precedes white finishing. The existing38 configured tracks do not establish a source visible-count target. See the retained `ACTUAL_J_CURRENCY_EIGHT_FRAME_REVIEW.json` and `ACTUAL_J_F393_LAYOUT_ATTRIBUTION.json` in `qa/r13_recovery`.

## Scope and source correspondence

| Existing native ID | Source semantic assignment | Evidence used |
|---|---|---|
|4, `left_diagonal_tail`|B, horizontal dark ONE at the left edge|Source-only correspondence at390/392/393/395; visible short right edge and top-border span at396/398.|
|11, `bottom_left_edge`|G, green reverse behind the separate bright paper at lower left|Source-only correspondence at389/390/392/393/395/396.|

These are authored assignments of two existing slots. The reference particle IDs are unknown. The bright curved foreground paper over G is a separate object; it is not merged into G, added as a random note, or forced into an unsupported silhouette.

The source-only ROI matching retained14–68 inliers on the stronger accepted intervals, with median graphic-feature residuals about0.56–1.17 source pixels. Repeated-print matches to other notes, degenerate late B models, and ambiguous early identities were rejected. The proof records these exclusions. Source images remain private; no raster enters this package or the renderer.

The F393 manual constraints are two visible right corners and two points on the long borders. Crop intersections are explicitly edge points, never invented corners. Stronger source-to-source homographies transport these sparse observations to adjacent accepted poses. F396/F398 B use only the visible short right edge and a short top-border span; their occluded lower long border is not fitted.

The unconstrained B395 border fit has a bright, discontinuous orientation branch. That branch was rejected: its unchanged studio response is about1.547 although the reference surface remains dark. The bounded branch keeps the same visible face and width no greater than0.65. Its maximum visible-border residual is2.707 pixels, within the5-pixel observation allowance. This resolves a geometric ambiguity; it does not change material gain or flatten the image.

## Rigid geometry and depth

The helper freezes each complete existing native intrinsic unit at F393: same flat profile, curl, twist, topology and UV. Its intrinsic phase is fixed to that source-native anchor. No vertex is individually moved. Each evaluated note has nominal long arc `0.155956 m` (6.14 inches), with the retained aspect `6.14/2.61`. Projection growth comes from distance.

The original optical layer applies a similarity factor0.5 through F387 and1 from F388. The new placement compensates this in pre-capture size and distance. Thus the **evaluated** intrinsic float32 vertex shape is identical across all18 active frames, including the held F387→388 pose. Raw pre-capture mesh size intentionally compensates the existing object scale; that is not an additional effect or a compositor change.

`native_metric_placement(pose, gate)` uses the actual supplied native gate. Its location is explicitly rounded to Blender RNA float32 before the unchanged strict source-position guard. This avoids a precision failure for the compact burst's more distant fixed-size notes. The `1e-7` source-position tolerance and all existing native mesh, UV, face, camera, clipping, EXR and mask checks remain unchanged.

Absolute depth is inferred in the existing optical FX space. The inherited camera changes lens/basis from41mm to24mm at F393. This package preserves that camera. It does **not** assert a continuous world trajectory across that pre-existing camera cut; the camera-space depth change is reported instead of concealed.

| Frame | B centre after similarity | G centre after similarity | Interpretation |
|---|---:|---:|---|
|387/388|0.65106m|0.85341m|Held evaluated pose is exactly identical; both notes lie behind the closer legacy sheets.|
|392|0.61871m|0.84966m|Last41mm optical pose.|
|393|0.34340m|0.48457m|Inherited24mm cut; G remains behind B and the retained near9/10 notes.|
|395|0.28436m|0.40133m|Bounded dark B branch; visible G falls toward the lower edge.|
|396|0.28436m|0.21470m|G becomes nearer as it exits the bottom.|

All selected evaluated vertices remain farther than0.189m across the active interval, above the unchanged0.05m native near guard and the foreground SOLD plane. Full per-frame ranges and bounds are in the numeric audit. Actual intersections, depth ordering through overlap, and early-burst occlusion must still be judged in native output.

## Integration

Apply `MOTION_INTEGRATION.patch` to `video01/currency_motion.py`.

- Required incoming motion SHA256: `33fa289c8ff60751d59a920808c37e0c1b56f59494a077f2c59c53908dc86e40`.
- Resulting motion SHA256: `de0b4664c07ea6ac5aa27605275b34e9142507fcb1c4d0b8cc80d49aca478dec`.
- The new stage is `currency_rigid_left_r14.override_tracks(poses, frame)`, after both existing pair and semantic stages.
- `project_paper` calls the fixed-size placement helper only when the selected rigid marker is present. The old36 paths retain their exact arithmetic/output.
- A scoped `rigid_left_r14` receipt is added to the existing money diagnostics. Earlier pair/semantic isolation receipts continue to describe their own producer stage.

No environment hook, camera, scan, material, studio lighting, white finishing, SOLD, title, EXR exporter or compositor file changes are required. The helper fails closed if selected incoming poses, intrinsic profile, data identity or optical factor change, or if it is applied twice.

## Verification completed

The pure audit evaluates the exact integrated source without importing Blender. It uses the actual verified J native gates and the native Blender Python3.11 sequential sum convention for float32 geometry replay.

- All36 protected note poses and projected geometry remain exact over383–400, including pair2/16 and semantic9/10.
- SOLD and all opacity values are exact. Currency remains clear at401/402.
- Both selected evaluated intrinsic float32 shapes are constant over all18 active frames.
- Every observed held pair has zero evaluated camera-local vertex error. The independent F400 alpha reduction is retained.
- Native near-depth requirements pass; wrong-factor, changed-phase and duplicate-application counterexamples fail closed.
- At F393, G projects36,593.416 square source pixels into the previously empty101,200-square-pixel ROI. No other note bounds overlap that ROI. This is a geometric prediction, **not** a native mask or appearance pass.

After applying the patch, run:

```sh
python car_references/qa/currency_rigid_left_r14/audit_rigid_left.py
```

Before integration the same exact source was evaluated from a private numeric-only source copy. The frozen source SHA in `INTEGRATION_SOURCE_CONTRACT.json` prevents evaluating a different candidate by accident. No local Blender or beauty render was run.

## Required native review

Render canaries **387,393,395,398**. F387 is the unfitted burst/context holdout;393/395 test the strong layout/dark-face observations;398 checks the separately measured B tail and the inferred G exit. Preserve the already verified display-white pipeline. Retain PNG, native FX EXR, note-only mask and receipts and compare against the exact source timestamp and actual J baseline.

Then inspect the connected383–402 interval at source24fps. Static canaries cannot establish trajectory continuity, correct overlap or the disappearance cadence.

Remaining limits are explicit: O and other missing/incorrect notes are unchanged; early identities and B399 remain inference; the source appears to mirror some engraving while the readable verified scan/UV assignment is preserved; G radiometry and real occlusion have not passed native review. Neither render success nor the sparse fitting residual is an acceptance criterion.
