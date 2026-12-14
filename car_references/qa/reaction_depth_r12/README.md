# R12R — investigation of sparse off-chart differences

## Decision

**The original isolation guard fails on all three actual frame bundles. Keep that result and the existing `1e-5` threshold.** The evidence supports retaining the valid linear measurements as **exploratory with an isolation anomaly**, rather than converting the anomaly into a pass or discarding all twelve EXRs. No production image, scene, probe, or original analyzer was changed in this investigation.

Capture source: `c9ec556bcdb9094cf91738dd6452dce680336788`; GitHub run `49184658624`; Blender 4.3.2; frame indices 534, 546, 558. Receipt hashes are independently locked in [CAPTURE_LOCKS.json](CAPTURE_LOCKS.json). Full values, every nonzero off-chart location, and decoded file hashes are in [SPARSE_GUARD_MEASUREMENTS.json](SPARSE_GUARD_MEASUREMENTS.json).

## What actually differs

All measurements are scene-linear RGB from the float32 EXRs, using the already verified decoder. “Outside” means the exact original analyzer mask: union of the sixteen projected quads expanded by 4 pixels, then complemented. No new exclusion mask or increased tolerance was used.

| Frame | Outside pixels per pair | Off A−B: nonzero / >1e−5 | Off maximum | On A−B: nonzero / >1e−5 | On maximum |
|---|---:|---:|---:|---:|---:|
| 534 | 225,938 | 32 / 1 | 0.0000123531 | 46 / 2 | 0.000412211 |
| 546 | 226,176 | 3 / 0 | 0.0000000596046 | 18 / 1 | 0.0000486374 |
| 558 | 226,264 | 11 / 0 | 0.00000183284 | 25 / 3 | 0.0000500381 |

Between 99.9796% and 99.9987% of the outside pixels are **bit-identical** for each A/B pair. Seven pixels exceed the original tolerance across the six comparisons. None exceeds 0.001.

| Frame/state | Pixel (x,y), zero based | Maximum absolute RGB difference | Distance from nearest projected quad |
|---|---|---:|---:|
| 534 off | (209,196) | 1.23531e−5 | 17.00 px |
| 534 on | (228,170) | 4.12211e−4 | 49.19 px |
| 534 on | (215,164) | 1.02967e−4 | 48.21 px |
| 546 on | (81,550) | 4.86374e−5 | 85.65 px |
| 558 on | (51,205) | 5.00381e−5 | 110.78 px |
| 558 on | (206,172) | 1.58176e−5 | 42.60 px |
| 558 on | (215,157) | 1.07288e−5 | 59.37 px |

The F534 outliers lie on visible palms, not chart edges. The F546 outlier is on the lower road/sidewalk region; F558 outliers again lie on palms. All three PNGs were viewed at their actual 360×640 raster. The visible chart agrees with the receipt projections. All selected chart interiors have the correct sign and a strong denominator: minimum absolute RGB contrast 0.607156, 0.624027, 0.640708 for frames 534, 546, 558 respectively. The original `.25` minimum is comfortably satisfied.

The largest F534 on difference is **110,652 float32 ULP steps** in its maximum channel. It is small in absolute radiance, but it is not honest to explain it as a one-ULP rounding difference. The source-capture combination does not identify its renderer-level cause conclusively.

## Cause classification and exclusions

1. **The guard fails because it asserts a global maximum below 1e−5, while the actual A/B captures contain these sparse residuals.** Hash corruption, wrong image dimensions/channel layout, nonfinite pixels, alpha failure, mixed source/run, and restoration failure were independently checked and are absent.
2. **A misplaced chart or a broad optical/compositor footprint does not explain the observed pattern.** The substantial A−B response is localized to the chart; the offending locations are 17–111 pixels away, and essentially all intervening/background pixels match exactly. A subpixel edge error is not ruled out in general, but cannot explain these distant sparse outliers.
3. The exact planned [reaction_depth_probe.py](../reaction_depth_probe.py) disables the compositor, denoising, adaptive sampling, animated seed, DOF and motion blur. It keeps one seed across each A/B pair. Its shader is emission-only, sampling mode `NONE`, with all non-camera object visibilities disabled. This is evidence of the intended isolation, not proof that every renderer path is identical.
4. The original vignette is a local camera-plane transparent/emission mix. It does not spatially blur chart radiance. The pinned Blender 4.3.2 [properties.py](../clean_paint_r12/blender432_source/properties.py) gives the untouched Blackman–Harris pixel-filter default width of 1.5; `common.py` matches the planned capture hash and does not alter it. The receipt does **not** directly record the filter readback, so that remains an inferred default rather than a captured assertion. In any event the distant pattern is inconsistent with a small chart-edge reconstruction filter.
5. **Sparse renderer/path evaluation discrepancies are consistent with these observations. Nondeterminism is not proven.** There is no A/A repeat or per-sample path audit in this bundle; rare path leakage, shader-update effects, or floating computation that perturbs a path are not independently separated. Do not label the isolation “passed” or assert a specific Cycles bug. Ordinary whole-image Monte Carlo noise is also an incomplete explanation: almost every outside pixel is exactly identical.

Primary Blender default/source provenance is pinned in [SOURCE_INDEX.json](../clean_paint_r12/blender432_source/SOURCE_INDEX.json), including the official [Blender 4.3.2 properties source](https://raw.githubusercontent.com/blender/blender/v4.3.2/intern/cycles/blender/addon/properties.py). No new renderer execution was performed.

## Safe analyzer treatment

Propose an **explicit exploratory output path**, while keeping the strict default behavior and threshold unchanged:

- Hash, plan/run/source, EXR header, finite/opaque data, restoration, chart sign, nonoverlap and denominator checks remain hard failures.
- Record `strict_off_chart_guard_pass=false`, the original threshold, counts, maxima, coordinates and distances. Do not silently ignore a number of pixels or select a larger threshold from these observed maxima.
- If exploratory output is explicitly allowed, emit the already computed ratio and affine term with an anomaly status. Those data cannot unlock actor integration, environment acceptance, production assembly or any visual QA pass.
- If a future unrelated native probe is already needed, recording filter/sampling readbacks and optionally an A/A control would discriminate causes. No new render is required to use the present bundle honestly as exploratory evidence.

This scoped [measurement script](measure_sparse_guard.py) follows that treatment without editing the root analyzer. It calculates ratios only after all data/contrast checks, and always exposes the failed original isolation guard.

## Exploratory transmission and uncertainty

Neutral chart median `T=(onA−onB)/(offA−offB)` (RGB differences are below 1e−6; table shows R):

| World height | F534 | F546 | F558 |
|---|---:|---:|---:|
| 0.75 m | 0.765872 | 0.578046 | 0.656175 |
| 1.15 m | 0.843750 | 0.671875 | 0.671875 |
| 1.60 m | 0.968750 | 0.875000 | 0.812500 |
| 1.87 m | 0.984375 | 0.953125 | 0.875000 |

These are descriptive values from 64-sample, single-seed captures of four narrow strips, not an entire actor. Several values show approximately 1/64 steps, consistent with finite sampling; spatial quantiles mix spatial variation and sampling noise. They are **not** temporal/multi-seed confidence intervals. Values slightly above one are retained, not clamped (F534 maximum 1.00000035).

For scale only, if errors *inside* the chart were bounded by the observed outside maxima `e_on/e_off`, perturbation of the ratio would satisfy the conditional sensitivity expression `(e_on+max|T|*e_off)/(min|D|−e_off)`. It evaluates to 0.0006993, 0.00007804, 0.00008078 for the three frames. **The premise is not established by outside pixels; these figures are neither proven chart error bars nor Monte Carlo confidence intervals.** No source-video actor transmission was measured here, so no similarity conclusion follows.

## Reproduce

From the repository root, with the twelve downloaded EXRs/PNGs and receipts intact:

```bash
python -m car_references.qa.reaction_depth_r12.measure_sparse_guard \
  --artifact-root /path/to/evidence/r12r \
  --output /path/to/SPARSE_GUARD_MEASUREMENTS.json
```

Dependencies: Python, NumPy, FFmpeg; the existing verified decoder and `polygon_mask`/`stats` helpers are imported read-only. The processor and decoder hashes and FFmpeg identity are stored in the result. No Blender, reference pixels, production mutation, guard threshold change, or additional whole-video QA round is claimed.
