# V01 S24: bounded haze transport candidate after R12A

**Frozen candidate for GitHub canaries; no native image or motion PASS.**

## Why this correction is needed

The native R12A comparison at F534/F546/F558 preserves the pre-impact white haze, but F558 still washes out the left roadway. The source's visible left road is clearer by F550–558 while stronger haze rises and shifts to the right. Adding four lobes and advected noise in R12A did not make that transport/clearing sufficiently visible. See `V01_R12A_SMOKE_NATIVE_REVIEW.md` and the actual comparison board `R12A_S24_PREIMPACT_NATIVE_COMPARE.jpg`.

Additional exact source witnesses F542 (22.583333333 s), F550 (22.916666667 s), and F554 (23.083333333 s) were inspected using Video Tool. The broad torso veil is present around F542–546; by F550–558 the visible left roadway opens while haze remains around the head/right background. No source alpha or original fluid parameters are claimed.

## Scoped change

Only `video01/crash_preimpact_smoke.py` changes production behavior. Its frozen SHA256 is `368ceca129c1dfe4ec87f29a48731f17ab4ebbe81a4aa7d8b1f0c1cc99a5be69`.

- **F534–542 render state is exactly retained.** All nine integer states are equal to the native R12A producer's states; the branch is also unchanged for fractional times in that interval.
- **F543–559:** the four existing world-space haze cohorts gain up to 0.65 m of rightward transport, phased smoothly from F542 to F559. Cohort centers rise an additional 0.22–0.32 m. The noise field advects with the shared transport.
- The expanding main Gaussian uses its F542 sigma-product to dilute its peak as it widens, with mild age loss. The low trailing cohort fades faster; the upper trailing and leading cohorts decay at different rates. This removes the previous combination of widening and renewed peak growth.
- The upper feather moves with the rising plume: full/clear heights change gradually from 1.10/2.00 m to 1.30/2.35 m, relative to the same world anchor. It can reach the future face depth while keeping the upper sky substantially clear.
- Existing four-lobe MAX combination, noise scales/weights/range, material construction, light color, 120 W scatter-only fill, camera, geometry and actor anchor remain intact. `_smooth`, `envelope_density`, and `_make_medium` are AST-identical to the native R12A producer.
- The function remains inactive outside F534–559. No post-F560 flash, dust, debris, lighting or timing source was edited. No S23 source was edited.

This is a physically motivated transport/dilution hypothesis. The underlying individual Gaussian integrals decline after F542. The MAX-combined and height-clipped medium is not claimed to conserve exact total mass.

## Numeric evidence and its limits

The probes integrate the existing analytic extinction envelope with fixed mean noise 0.92. They are **not** rendered radiance, shader-noise equivalence, reference alpha, or a similarity score. Background rays stop at the field far plane or ground, without intersecting the complete scene mesh. Actor rays stop at documented future torso/face points, so they are limited depth probes rather than final actor occlusion proof.

The analytic camera used by these probes agrees with the actual R12A native camera matrices within 0.0000001 per component. It uses the existing 43 mm lens and vertical 36 mm gate. The production haze state does not receive the camera or screen coordinates.

| F558 witness | R12A envelope tau | Candidate tau | What the change tests |
|---|---:|---:|---|
| Left road, middle | 0.7660 | 0.2973 | Opens the formerly persistent left veil. |
| Left road, lower | 0.8405 | 0.2656 | Removes much of the low trailing wash. |
| Right, middle | 1.0594 | 0.7783 | Retains a substantial right-side veil. |
| Right, upper | 0.2168 | 0.4229 | Shifts haze upward/right instead of simply weakening all density. |
| Future lower torso | 0.8881 | 0.4189 | Lets the lower body clear late in the beat. |
| Future chest | 0.5605 | 0.3903 | Maintains front-of-body translucent haze. |
| Future face | 0.1846 | 0.2471 | Tests the source's later haze at face height. |
| Upper sky | 0.0019 | 0.0172 | Remains a small absolute envelope integral. |

Checks already completed: syntax/import; deterministic integer states; exact F534–542 state preservation; inactive guards outside F534–559 across all 623 V01 frames; positive parameters; unchanged light/noise/bounds; world-anchor translation equivalence; continuously declining individual lobe integrals sampled after F542. Full results are in `V01_R12_S24_TRANSPORT_CANDIDATE.json`.

## Required native review

Canaries: **F534 / F546 / F558**. F534 is the unchanged FX-state anchor; the effect's materially changed range is **F543–559**. The later camera correction below changes F534's image, so the coupled integration requires a new F534 render. FX-state equivalence alone does not authorize reusing the old-camera image.

At F546, preserve the broad transitional veil without premature clearing. At F558, confirm that the left roadway opens, the right/up plume remains soft and visible, and the upper haze does not bury the face or sky. Check that the shader/noise change does not introduce visible lumps, jitter, or clipping. After the native canaries improve, inspect contiguous F534–559 at 24 FPS and the F559/F560 transition. A true neutral body proxy or the later final actor must still validate depth and occlusion.

No local Blender render, AI image, reference texture, scene mutation outside this module, commit, push, or workflow dispatch was performed by this candidate task.

## Recheck under the frozen S24 camera correction

The camera owner subsequently froze `reaction_context_refinement.py` at SHA256 `d2668b8567f77440d8b246f778d1dac396dbbed97d6fd75df83be4490caca647`: fixed location `(2.1, -3.55, 1.59)`, target `(2.1, -0.3, 1.49)`, vertical 36 mm gate and a source-fitted zoom anchored at F606. Lens values at F534/F546/F558 are approximately 49.0197/48.0164/47.0131 mm.

The FX source remains **exactly frozen** at `368ceca129c1dfe4ec87f29a48731f17ab4ebbe81a4aa7d8b1f0c1cc99a5be69`. No effect was altered to compensate for the camera. Both the R12A baseline FX and the transport candidate were re-integrated numerically through the same new camera using its `camera_basis`/`pixel_ray` APIs. The camera remains outside the medium, with 0.30 m clearance to the near Y boundary.

| F558 witness under new camera | Baseline FX tau | Frozen transport tau |
|---|---:|---:|
| Left road, middle | 0.7686 | 0.3335 |
| Left road, lower | 0.9223 | 0.3217 |
| Right, middle | 0.9844 | 0.7317 |
| Right, upper | 0.2665 | 0.4412 |
| Future lower torso | 0.8751 | 0.4197 |
| Future face | 0.1882 | 0.2490 |
| Upper sky | 0.0075 | 0.0388 |

The same intended direction survives the camera change: left clearing, retained right veil, and modest higher haze. The upper-sky integral is still small in absolute terms but higher than under the previous camera, so the new native canary must check upper haze and face readability. F534/F542 FX states remain equal between the two effect versions; their images will differ from R12A because the camera changed.

Full seven-frame recheck, old-camera values for comparison, camera contracts and hash assertions are in `V01_R12_S24_TRANSPORT_NEW_CAMERA_RECHECK.json`. These are envelope-only checks, with the same limitations described above. No coupled image or motion acceptance is claimed before the new GitHub output.
