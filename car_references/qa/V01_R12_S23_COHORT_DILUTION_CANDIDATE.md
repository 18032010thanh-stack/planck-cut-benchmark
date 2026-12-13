# V01 S23: cohort dilution after the actual R12A review

**Frozen candidate for GitHub F515/F522/F530. No native image, motion, or environment PASS.**

## Evidence and a correction to the initial visual interpretation

Actual R12A F515/F522/F530 show a real improvement over R11's narrow paired tubes: soft, wider finite clouds exist. The older near-field cloud bodies nevertheless merge in appearance and the later foreground loses contrast. These actual images and exact source instants are preserved in `R12A_S23_SMOKE_NATIVE_COMPARE.jpg`; native artifact identities are in `V01_R12A_SMOKE_NATIVE_REVIEW.md`.

The ray audit separates smoke from the background. At one source-readable-road witness in F515, R12A tau is already zero; another is approximately 0.028. F522 also has a selected road ray near 0.010. Their gray appearance cannot be assigned wholly to smoke. Pavement color, surface detail, shadows and light are separate environment concerns and are not changed by this task. The stronger late veiling concern is supported by the F530 road witnesses (tau 0.648 and 0.563), alongside the broader image review. These numbers are not recovered source alpha.

## Root cause

| Mechanism | What R12A actually does | Consequence |
|---|---|---|
| Birth spacing | One release every 1.65 frames, or 0.06875 s, on each original rear-tire history. Pre-roll and first release share the same launch contacts. | Several early cohorts are born much closer than their later expanded radii. |
| Radius growth | All three ellipsoid dimensions increase with square-root age. At F530 the oldest cohort radii are approximately 0.749 × 1.099 × 0.511 m. | A detached packet occupies substantially more volume as it ages. |
| Extinction amplitude | The oldest F530 packet still has amplitude 0.670 before the fixed global gain. Apart from birth/late fades, R12A uses only a mild `1/(1 + 0.22 age)` loss. | Optical mass grows as the cloud grows; spreading does not sufficiently dilute the packet. |
| Lifetime | End is 2.2 s, with fade-out starting at 1.5 s. The oldest packet is only 1.47 s old at F530. | The late fade does not resolve the problem during most of the reviewed shot. |
| MAX combination | Overlapping densities use MAX, not SUM. | Prevents additive density spikes, but the union can still cover a broad volume and many layers along viewing rays. |
| Noise and floor | Shared coherent 3D modulation already has true zero-density regions and no positive density floor. The 1e-4 cleanup is storage cleanup. | There is no hidden global density floor to remove. A visible road gap cannot be inferred from a single zero-density point along a longer ray. |

Two bounded numeric alternatives were rejected before any render. Moving the whole coarse-noise pattern removed almost all density at source-bright right-plume witnesses. Adding sparse central air pockets between the tire paths barely helped selected road rays while cutting into one bright lower plume. Neither is shipped. This avoids restoring the old problem where an attempted gap correction erased useful smoke wings.

## Implemented correction

Only the existing smoke modules change:

| File | Frozen SHA256 |
|---|---|
| `video01/departure_smoke_eddies.py` | `e946d6c7af3d1c7f066494ea674e692dadf2fc0b7ee43cd0dabd14fed4830199` |
| `video01/departure_smoke_vdb.py` | `04a43e263f5b4a3280e7c352cdad96e5b2391b3c21823bea9929aad561a99a8b` |

The young plume retains exactly the R12A amplitude through age 0.40 s. After that mixing interval, each packet's extinction is multiplied by its ellipsoid-volume ratio:

`candidate amplitude = R12A amplitude × V(0.40 s) / V(current age)`

Here `V` is the product of that packet's three actual radii, including its original speed and stable birth variation. The remaining R12A fade continues. Therefore the amplitude × volume proxy of each mature packet declines instead of increasing merely because its radii expand. This is a bounded optical-mass model; exact fluid mass conservation of the warped, clipped, MAX-combined field is not claimed.

Birth IDs, birth times, original tire history, rear contacts, all packet centers/radii/tangent axes, curl, advection, lifetime, and coherent noise are retained. There is no new gap mask, cavity, camera dependence, emission source, global density reduction, light change, camera change, car/Yaris change or world geometry edit. Global density gain remains 3.2 and VDB voxel size remains 0.040 m. VDB conversion, packing, relative sidecars and native shader wiring are retained.

`departure_smoke_refinement.py` is unchanged at SHA256 `b5dfd86ebdfe98ed4750315726933191ec2bed04baadab2a793b0d2f7f306c11`. Frozen S24 transport is also unchanged.

## Numeric verification

The exact R12A baseline was reconstructed from the pure production trajectory and all three baked field hashes match the native receipts. This comparison uses no local Blender render. Candidate and baseline use the same actual camera matrices for ray tests.

| Canary | Mean foreground tau, R12A → candidate | 90th-percentile tau | Rays above tau 0.7 | Peak density, unchanged |
|---|---:|---:|---:|---:|
| F515 | 0.616 → 0.552 | 1.669 → 1.555 | 32.25% → 27.27% | 2.8967/m |
| F522 | 0.800 → 0.563 | 1.948 → 1.355 | 42.21% → 29.65% | 2.9590/m |
| F530 | 0.952 → 0.499 | 2.245 → 1.196 | 49.57% → 25.11% | 3.0962/m |

The grid has 462 ground-limited foreground rays per frame. These are extinction diagnostics; the percentile/cutoff values are descriptive, not visual acceptance thresholds. Opaque scene objects are ignored in the integration. The grid is not a reference alpha mask, does not measure in-scattering or denoising, and is not a similarity score.

At F530 the two selected readable-road rays change from 0.648/0.563 to 0.404/0.277. Source-bright left/right plume witnesses retain tau 1.198/0.805. A very low foreground witness changes from 0.357 to 0.118; **native review must specifically check that the lower plume remains visibly present**, since numerical extinction cannot establish its rendered brightness.

Additional completed checks:

- F500–504 baked density arrays are byte-identical to R12A. Materially affected frames are F505–533.
- All 34 shot states retain exact birth IDs/positions, histories, centers, radii and grid bounds. The maximum domain remains 7,835,646 voxels.
- Young packet amplitudes through 0.40 s are exact. Every sampled mature packet's amplitude × radius-product proxy decreases with age.
- Candidate density never exceeds R12A at the three complete baked canary grids. Existing real zero-density regions are preserved.
- Peak density is unchanged at all three native canaries. This is not a global smoke-strength reduction.
- Repeat F522 bake is byte-identical. Analytic versus stored grid sample error remains below 2.0e-7.
- World-noise, analytic-density evaluation and volume resource functions are unchanged. Syntax/import and all numeric checks pass; no native image or motion PASS is implied.

Full receipts, hashes, selected rays and coverage statistics are in `V01_R12_S23_COHORT_DILUTION_CANDIDATE.json`.

## Native gate

Render **F515, F522 and F530** on GitHub with the unchanged native profile. Compare directly with R12A and the source. Keep the new young dense plumes, confirm that older foreground haze opens without disappearing, and distinguish gray pavement from actual volumetric veiling. Check the very low foreground witness and both bright outer plumes before approving a longer diagnostic sequence. After canaries show clear improvement, inspect contiguous S23 at 24 FPS; birth stability and field hashes do not establish motion quality.

No local Blender execution, AI image, reference texture, commit, push or workflow dispatch was performed by this task.
