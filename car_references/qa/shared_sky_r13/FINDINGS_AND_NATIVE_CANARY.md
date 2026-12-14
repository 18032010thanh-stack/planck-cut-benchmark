# S08 shared upper-sky radiance candidate

**Status: analytical candidate only. Actual native PNG/AOV, packed reopen and motion gates remain open.** No similarity percentage or visual pass is claimed. This changes S08 only; F52/S03 and F290/S15 retain their existing worlds.

## Actual evidence that motivates a different method

The preceding report in `../clean_paint_r13d/ACTUAL_D_VS_B_FINDINGS.md` records the actual D181 render, run49224353182, source5868b5f35edd556f4e98f82bd76e2453ed03632f. The coat reduction and then base-dielectric IOR-level reduction produced only modest changes. On the fixed1423-pixel Y-era pale hood support, B→D reduced median linear luminance6.30% and encoded PNG luminance1.97%. D still has a broad pale hood. Its World contribution is85.87% and glossy share96.25%; those are separate marginal decompositions, not a joint World-glossy measurement.

The new same-direction check projects those native hood reflection directions into the actual D181 camera. **1130 directions intersect visible native sky.** The numeric camera angular model agrees with the actual native Environment pass at those directions: median luminance ratio0.999987, p05–p95=0.995326–1.002176. At exactly those world directions, the current physical field computed from the recorded World graph and pinned Blender Nishita equations is **11.02035 times** the actual camera ENV luminance at the median, p05–p95=7.15923–15.96391. The camera field is native-validated; the physical field is a primary-equation numerical evaluation, not a newly measured native physical ENV image. Native LUT/float32 differences remain a limit.

This is primarily a radiance discrepancy. The scalar cloud multiplier on Nishita cannot make its RGB field equal the independently graded camera RGB field. No extra blocker is justified by the existing context: zero of1423 ideal reflection rays intersect any of the9 deliberately enlarged facade prisms or14 generous palm envelopes. This excludes those existing context masses only; it does not establish all possible source geometry or trace a finite roughness lobe.

The incoming F-camera21.5mm candidate changes reflected azimuth but does not remove grazing incidence. On the same D hood points and normals, the numeric physical/camera luminance discrepancy remains a median9.865×. This is a prediction about world directions, not a render prediction.

## One native candidate

`video01/sunset_shared_radiance_r13.py` directly reuses the existing calibrated camera sky Color socket above world Z0.1. The effective radiance gain is **1.0**. Every non-camera path uses this field: diffuse, glossy, transmission, indirect and volume. The actual SUN, paintD, camera, geometry, exposure and compositor remain unchanged by this helper. It adds no occluder, image, material, object, light or Light Path node.

Below world Z0, the previous physical environment is retained. Between Z0 and0.1 the existing smoothstep horizon blends the old radiance into the shared upper sky. This avoids extending the camera palette's yellow horizon into an invented luminous lower hemisphere. Consequently the claim is **upper-sky coherence**, not recovery of a complete physical environment.

The helper creates three nodes and replaces one link: the old physical Background output into the existing camera/non-camera split. All old node values and camera ancestry remain intact. It converts the previous Background Color by its actual0.4 strength solely to preserve lower-world radiance units, then uses a new Background strength1. Runtime guards check camera palette/detail/resource identity, existing horizon, actual SUN, object/material/image membership, material graphs, camera optics, exposure, compositor, original nodes and original internal links. Exact63-byte native Blender node names were checked against the D181 receipt. No persistent Scene/World custom property is added.

## Lighting tradeoffs are material

There is no exposure correction or neutral energy normalization. The table gives the change in **unoccluded upper-hemisphere** luminance irradiance, using the actual D181 car orientation and96×384 equal-solid-angle samples. Lower-hemisphere illumination and scene occlusion are omitted; these are not pixel-brightness predictions.

| Receiver orientation | Candidate relative to current D |
|---|---:|
| Upward / ground diffuse proxy | −65.00% |
| Front of car | −25.36% |
| Driver side | −19.54% |
| Passenger side | −39.83% |
| Rear of car | −50.38% |
| World east / west | −21.17% / −44.59% |
| World north / south | −47.90% / −23.08% |

The coarse48×192 and fine96×384 candidate irradiances differ by at most0.319%. All evaluated RGB values are finite and nonnegative. The upper field equals the camera RGB above Z0.1 exactly in the analytic connection. The horizon is continuous and bounded; numerical angular samples are not a proof of all scene transport.

Actual old AOVs confirm that non-hood objects can change substantially:

| Native D181 geometric proxy | Pixels | World share of native light-group energy | Diffuse / glossy BSDF share |
|---|---:|---:|---:|
| Ground, normalZ>.95, abs(positionZ)<.08m |345351|86.67%|43.19% /56.81%|
| Paint side panel |1644|95.39%|7.42% /92.58%|
| Paint front panel |23138|99.38%|58.58% /41.42%|
| Diffuse-dominant nonpaint geometry |41967|98.44%|89.39% /10.60%|

These are explicit geometric proxies rather than object-ID segmentations. Light-group and BSDF percentages must not be multiplied to infer an unmeasured cross-family contribution. The selected transmissive car first-surface proxy contains **zero pixels**; it gives no quantitative cabin result. Native glazing/cabin visibility therefore remains a direct inspection gate. There is a real possibility of improving the hood while making ground or front illumination worse. That possibility is recorded rather than compensated away.

## Parent integration and one-frame decision

Call after the existing R12 reflection helper, **only for component shot8**:

```python
if shot == 8:
    from .sunset_shared_radiance_r13 import refine_sunset_shared_radiance
    receipt['sunset_shared_radiance_r13'] = refine_sunset_shared_radiance(frame)
```

The numeric frame range144–185 alone is insufficient because outgoing S07 components also occur in that range. The parent component-shot guard is required. The581 other integer frames return a no-op before importing bpy. Fractional, boolean and nonfinite frames raise. S15 does not change; an extra290 or52 render is unnecessary for this isolated candidate.

Render **F181 once on GitHub** with F's21.5mm camera/context and the existing same-render component capture, keeping paintD. Compare with the immutable F181 result at the same source camera/state. Confirm the new receipt, exact helper/source hashes, full graph resource packing/reopen and unchanged SUN/paint/camera. Inspect actual PNG and AOVs for hood structure and valid SUN glint, front and side-panel color, ground/cloud reflection, facade brightness, windshield and cabin visibility. A result that only reduces pale hood energy while worsening the complete frame is not an acceptance.

If ground/front become too dark, do not reduce paint specular again or hide the loss through exposure. A subsequent method may need an evidence-based angular calibration of observed sky and the unobserved environment, still one field for all physical rays. That additional candidate is **not implemented here**. Native evidence must decide first.

## Files and reproducibility

- `D181_SAME_DIRECTION_WORLD_COHERENCE.json`: same-world-direction facts, actual native camera validation, pinned primary/HDR evaluator provenance and new-camera directional holdout.
- `D181_EXISTING_CONTEXT_REFLECTION_ENVELOPES.json`: conservative existing-context intersection exclusion and its limits.
- `ENERGY_AND_NATIVE_RISK.json`: two quadrature resolutions, all RGB/Y directional values and17 verified old decoded native pass hashes.
- `SOURCE_CONTRACT.json`: actual D181 graph binding, exact node-name boundary, scope/no-op checks and remaining native gates.
- `audit_energy_and_native_risk.py` and `audit_source_contract.py`: numerical and native-receipt readers; neither imports/executes Blender.

The prior Q-era full-camera-field study is retained in `../clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json`. It considered an upward-energy-normalizing gain2.7933 and substantially different side illumination. This candidate deliberately uses gain1; it is not that older normalized candidate. The newer actual D camera-ENV comparison and weak measured paint iterations are the reason to test the direct radiance hypothesis now.

Cloud Layers2k remains Greg Zaal's manifest-locked CC0 asset, SHA25666f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275. No original-video pixels, AI imagery or local render were used as production assets. Original comparisons remain private.
