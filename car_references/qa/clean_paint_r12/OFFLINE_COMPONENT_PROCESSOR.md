# Offline clean-paint component analysis — prepared, actual data pending

**Status: F181 and F290 scene results are awaiting their actual GitHub EXRs.**
The processor and its HDR/math fixtures are implemented. Nothing in this
note constitutes a native capture, a visual pass, a material correction or a
similarity score. The existing probe, environment, materials and render
infrastructure were not edited for this task.

## Entry points

Run from the repository root with the existing Python/NumPy and FFmpeg:

```bash
python car_references/qa/clean_paint_r12/analyze_native_components.py selftest

python car_references/qa/clean_paint_r12/analyze_native_components.py analyze \
  /absolute/artifact/receipts/paint_components/F000181/component_probe_receipt.json \
  --receipt-sha256 SHA256_FROM_VERIFIED_ARTIFACT \
  --output-dir /absolute/qa-output/F000181
```

Use the same command for F000290. Omit `--receipt-sha256` only when no external
receipt witness is available; the result explicitly records that weaker
identity condition. The capture's own file hashes are always enforced.

The program writes `NATIVE_COMPONENT_ANALYSIS.json`. Decoded float files are
temporary by default. `--keep-decoded` retains them for follow-up numeric
investigation and requires a fresh cache directory. It never generates
charts, changes input files, runs Blender, renders a scene, installs a
dependency or applies an image display transform.

## Capture gates

The input must attest a completed same-render capture and restoration from
the reviewed probe SHA
`0ba774551f9708fceebb242b7034cb63d7e5206dbcf1abeb10e883aa19b02fc1`.
The program verifies:

- Exact 26 unique pass identities, native File Output slot ownership and
  expected filenames; 26 EXRs plus four JSON sidecars.
- Every file's size and SHA-256, including the preparation, native material,
  hood/contact and production-fingerprint payloads.
- Preparation/capture consistency and the unchanged production fingerprint
  before and after native cleanup.
- Full-frame, origin-zero, single flat RGBA FLOAT32 ZIP EXR headers; no HALF,
  cropped window, missing alpha, tiled/deep/multipart data or channel sampling.
- Full FFmpeg decode and exact raw byte count for every pixel in every pass.

Source file hashes in the capture are retained as that run's provenance. They
are not compared with a later mutable worktree or mislabeled as the current
GitHub head. An external artifact/commit check remains the root's job.

## Decoder proof

The 8×17 fixture has two scanline chunks. A small independent writer emits
the EXR channel list, scanline offsets, ZIP predictor and interleave directly.
The actual FFmpeg decoder then produces planar FLOAT32 **G, B, R, A** data.
The processor explicitly reorders the three color planes to R, G, B.

All **544 float bit patterns** survive exactly, including the required
`[-0.25, 0.5, 1, 4]`, deliberately different channel patterns, a non-default
quiet-NaN payload, positive/negative infinity, negative zero and positive/
negative subnormals. Alpha stays finite and retains fractional values.
Bit-pattern equality is stronger than an RGB mean comparison and catches
gamma, clamping, channel swaps and row/chunk-order mistakes.

The fixture is diagnostic data, not an image-generation result or a Blender
render. `analysis_fixtures/HDR_DECODER_AND_RECONSTRUCTION_PROOF.json` records
the fixture/decoder/source hashes and results. It explicitly leaves both
scene datasets pending.

## Measurements

| Measurement | Definition and limit |
|---|---|
| Paint core | Actual material Cryptomatte coverage RGB ≥ .99 and Combined alpha ≥ .99. The packed coverage pass's A plane is not used as coverage. Nonfinite or invalid coverage/alpha fails. |
| Hood core | Paint core whose actual Position-pass hit lies within 5 mm of an original native hood triangle interior. Uses the 693 native triangles and recorded root transform; no source-image mask or projected proxy render. Rejections and empty-mask condition are reported. |
| Bright, low-chroma candidate | Hood core with pre-glare scene-linear Y ≥ 1 and min(R,G,B)/max(R,G,B) ≥ .4. This is an explicit analytical bin, not perceptual whiteness or a visual defect judgment. |
| SUN-aligned glint candidate | Bright hood pixels with ≥ .75 SUN fraction and reflected direction within max(2°, SUN diameter/2 + .25°). Additional .5/1/2/5/10° counts are reported. This is directional/energy evidence, not automatic legitimacy. |
| Broad candidate outside SUN cone | The bright, low-chroma bin excluding that direction cone. Pixel area, bounding box, hood share and component energies describe its extent. |
| WORLD/SUN/OTHER | Separate scene-linear signed luminance sums and fractions when the fraction domain is valid. Any nonfinite component or negative aggregate invalidates a dominance/fraction claim. |
| BSDF reconstruction | Color × (Direct + Indirect) for Diffuse, Glossy and Transmission, plus Volume Direct/Indirect, Emission and Environment. Residual is measured against Noisy Image. |
| Glare | Exact same-render output minus input, with signed RGB/Y differences, absolute error, RMSE and relative L1. No display PNG is used. |
| Denoising | Denoised Combined minus Noisy Image measured separately from glare and reconstruction. |
| Normal geometry | Normal-pass lengths, reflected-ray angles and its difference from the matched central geometric hood triangle. This is a diagnostic distribution, not an instruction to overwrite normals. |

All pass channels retain negative, above-one and nonfinite values. Their
counts/ranges/quantiles are reported. Finite-only summary subsets are
explicitly counted; NaNs or infinities are never silently replaced with zero.
The analysis JSON uses finite numbers and nulls, while the decoded bytes and
fixture bit patterns preserve the original float domain.

## Why the components are not simply added

The exact pinned Cycles implementation divides Color out of exported
Direct/Indirect passes. Adding those passes alone therefore exaggerates or
changes their energy. The fixture reconstructs independently chosen
unnormalized radiances with **zero error**; its deliberately incorrect naive
sum has a large nonzero residual.

WORLD/SUN/OTHER and Diffuse/Glossy/etc. describe different partitions of the
same radiance. The program never adds both families, never multiplies their
fractions into a purported per-light/per-coat result, and never identifies
the Environment pass as all world lighting on the hood. Glossy still combines
base and coat. Native AOVs can isolate source and lobe families; these AOVs
cannot alone recover the coat contribution.

## Remaining native and interpretation gates

No actual Q EXR dataset was available while this processor was prepared.
Full artifact decode, closure residuals, pass values, coverage availability,
hood membership and source attribution remain unmeasured for F181/F290.

Position is the unfiltered sample-zero hit; Normal is averaged. S08 motion
blur can therefore move Position away from the saved central hood mesh.
The processor reports rejected hits and does not widen the surface tolerance
to force a result. If the hood mask is empty or biased, use the all-paint
statistics as limited evidence and investigate the sample/pose mismatch
before declaring a cause. The SUN-cone test is similarly conditional on the
central camera and averaged normal.

The first native interpretation must check each region's sample count and
reconstruction residual before attributing broad sheen to WORLD, SUN, coat,
normals or glare. Source/native visual comparison remains necessary. No
paint/lighting correction is authorized by the fixture alone.
