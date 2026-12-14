# S15 bounded shared field — isolated candidate

**Freeze for review; not hooked, not rendered, no visual or motion pass.** Root requested waiting for the actual K S08 result before enabling this candidate. No environment, common, workflow, render request, paint, camera, geometry, SUN, compositor or exposure file was changed by this work.

## Why this candidate exists

Actual D290 still has a broad pale hood reflection and a compact bright glint. D has no new component AOVs. The source-bound historical Q290 analysis identifies separate mechanisms: the broad display-pale area outside a 10-degree reflected SUN cone was 87.27% WORLD and 91.65% glossy, while the 2-degree SUN cone was 98.82% SUN. These are separate marginal decompositions and historical Q measurements, not current D percentages.

Current S15 camera rays see a teal clear-sky / cream-cloud palette and aligned analytic solar halo/core. Physical rays retain Kloof HDR + Nishita + campus warmth, with the licensed cloud coverage shared only as a scalar. Correct SUN alignment does not make those angular RGB fields equal.

## Exact native support, recovered once

The required Q290 raw arrays were absent locally. The single 142,637,919-byte receipt ZIP was downloaded after root authorization and verified against archive SHA256 `ee427bc08ff2411da023db77a163771c4168f52f53ef0b95cfb5e4362e13bf7d`; full ZIP CRC passed. Only the diagnostic members were extracted. The separate 1,230,304-byte PNG ZIP also passed its full SHA/CRC. No saved scene was downloaded.

The original analysis processor `43c0c4ae…` and EXR header contract `0ba77455…` were recovered from commit `3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf`, because the current analysis module is different. All four decoded Position/Normal/Combined/paint-mask files match the frozen Q decoded hashes exactly. The original 17,310-pixel native hood mask and 2,110-pixel broad selection were reconstructed without changing thresholds.

| Population | Within fixed five-frustum union | At least 3° inside | Scope |
|---|---:|---:|---|
| Q290 broad display-pale rays | 2,102 / 2,110 = **99.6209%** | 2,098 / 2,110 = **99.4313%** | Native PNG pale mask, hood membership, SUN angle >10° |
| Q290 entire native hood | 11,916 / 17,310 = **68.8388%** | 11,297 / 17,310 = **65.2629%** | Includes unobserved and lower-direction reflection rays |

The five frusta are F279/282/285/288/290, including **shift_y −0.1909**. All 12 integer frames and a quarter-frame diagnostic union give the same broad inside count. Direct projection through the recorded native F290 matrix independently agrees with the plane classifier. Current pure camera versus native Q matrix error is at most `3.46e−7`. No joint angular coverage was inferred from separate azimuth/elevation percentiles.

## Production API and invariants

Candidate files:

- `car_references/video01/campus_observed_field_r13.py`
- `car_references/video01/data/campus_observed_field_r13.json`

Pure API: `load_frozen_data()`, `camera_basis(frame)`, `frustum_planes(frame)`, `support_weight(direction, data)`, `profile_for_frame(frame)`.

Future native integration, **only after the K decision**, would call `refine_campus_observed_field(frame)` after `refine_clean_reflection_environment(frame, mode='coherent')` for S15. Save its returned receipt as `campus_observed_field`. No callsite is added in this handoff.

The helper keeps every old node unchanged and replaces only the final Mix Shader → World Output link with one Background. The active graph has no Light Path selector; camera, diffuse, glossy, transmission and indirect rays evaluate the same fixed world-direction field. The exact current physical prior is retained algebraically outside the inscribed support and below the horizon. The 3-degree inward feather never expands the support.

The current palette and its altitude knots remain unchanged. There is no independent source XY → world-Z table in the original campus work, so this candidate does **not** invent one or claim calibrated HDR. The helper pins the camera, campus appearance and prior-world module hashes and checks the actual asymmetric native camera pose. It preserves camera, object snapshots, materials, SUN, compositor, display settings, mesh/material/image membership and every original world-node record/link except the one output link.

S15 has two existing aligned analytic circumsolar lobes, `cos^95` and `cos^1800`. They remain part of the observed camera field and now participate in all ray families **within support**, replacing the prior field there. They are not added on top of the prior. The explicit SUN lamp and compositor glare remain unchanged. Their energy is reported separately below.

## Pure numerical results and material risks

The field is a convex mixture of nonnegative prior and observed radiance. The retained observed field has a componentwise global RGB upper bound `[7.12, 5.23, 2.19]`. This is a bound on the observed branch, not a claimed global bound on Nishita. A 192×768 upper-hemisphere support grid and 1,443 true boundary witnesses show zero correction outside support in both float64 and float32. Maximum float64/float32 weight difference is `1.86e−6`; scalar/vector agreement is `2.22e−16`. Lower-hemisphere correction is zero.

The 96×384 unoccluded upper-hemisphere energy audit, relative to the current physical prior, reports:

| Receiver orientation | Change in irradiance Y |
|---|---:|
| Up / road proxy | **−12.50%** |
| East / car driver side | −1.40% |
| West / car passenger side | **−15.18%** |
| North / car rear | **−37.70%** |
| South / car front | 0.00% |

These are directional field integrals, not predicted road/facade pixel brightness. Visibility, lower-world contribution, direct SUN and indirect transport are not included. Fine/coarse candidate energy differs by at most 0.474% across these orientations. **The north-facing loss is a real holdout risk; this is not a quality pass or justification for an energy gain.**

At the recovered broad Q directions, candidate/prior radiance-Y ratio has median **0.1561** and P5–P95 **0.1196–0.2684**. This is a strong change to the broad reflection sector, not a predicted native hood pixel ratio. Eight rays retain the prior; four more lie in the feather; 2,098 are on the unit plateau.

The retained halo/core contribute 2.15% of candidate upward irradiance and 5.78% of north-facing irradiance. At the exact SUN direction the world RGB rises from `[2.976, 2.049, 1.205]` to `[6.461, 4.671, 1.846]`, equal to the existing visible camera field. This can affect the compact glint even though the explicit SUN is untouched. No claim of preserved glint pixels is made.

## Native decision gates after K

Use F279, F285 and F290 at the same native profile as the baseline; enable the existing component probe at F290 if this candidate is selected. Compare source, D baseline and candidate at exact n/24. Inspect warm road, visible cream facades, sky-edge transitions, clouds, sun glow, broad hood colour, compact glint, front/side panels and the existing camera mismatch separately. F279 has the established transition; its darkness must not be fitted as a lighting change.

Preserve SUN/glare/coat/IOR, geometry, material and camera during this causal test. Do not fix a failed road/facade holdout by compensating exposure, a world gain or a per-material branch. A successful still would still require all 12 frames F279–290 at 24 FPS and native packing/reopen verification. Existing cloud morphology and absolute windshield perspective remain independent open issues.

## Evidence files

- `S15_D290_READONLY_CAUSE_AUDIT.{md,json}` records the initial source/component diagnosis before the targeted Q archive recovery.
- `audit_s15_observed_support.py` and `S15_CURRENT_CAMERA_OBSERVED_SUPPORT.json` recover and measure the exact native rays.
- `audit_s15_bounded_field.py` and `S15_BOUNDED_FIELD_NUMERIC_AUDIT.json` record the isolated candidate's support, energy and limitations.
- `S15_BOUNDED_FIELD_FROZEN_FILES.json` provides the review allowlist and SHA256 values.

All source-image comparison boards remain private. Production uses only the existing licensed HDRs and numeric world/camera data. No original video image, AI-generated image, local Blender invocation or new render was used for this candidate.
