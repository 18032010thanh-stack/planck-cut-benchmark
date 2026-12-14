# S24: correct the warm-dust onset and the H/current narrative

**One density gate is ready for native validation. Current visual and motion
acceptance remain open.** No Blender was run locally.

## Historical H is not the current native result

The inspected historical video is the genuine GitHub H diagnostic from
`32db8c57e7504fdb5ba210d3fb77ad794262f3d9`, run `49174104829`,
540×960/Cycles24/24 fps. It preserves a broad, smooth pale flash at F560,
incorrect early plate/door orientations, and different late debris layouts.
Source frames 534, 553, 559, 560, 568, 576, 594, 606 and 622 were reviewed at
their original zero-based timestamps. The source video SHA256 is
`f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.

The five files below were fetched from that exact H commit and their Git
blob identities compared with the current working files. They are identical:

| Module | H and current Git blob SHA |
| --- | --- |
| `reaction_context_refinement.py` | `b3381f4d63ff651c25e35f386a5ef6549c5c8f84` |
| `crash_atmosphere_refinement.py` | `14684c4f318e43fbe00f6ca77ba88450083a4c7d` |
| `crash_debris.py` | `4bc3dc3c111598bb32a8159b0bad81139fba189b` |
| `crash_preimpact_smoke.py` | `2c46c0a7ab38dddd04a5403d1d506b9488c6d835` |
| `day_light_refinement.py` | `af3ad86cba61fba46b073426a01e5fe6914f7421` |

Thus H already contained the fixed-pose, variable-lens S24 camera. It is
incorrect to describe that camera as a repair made after H. The current early
plate/panel keys, post-impact dust parameters, pre-impact haze and daylight
helper likewise are not new corrections relative to H. The newer static
reaction-world details and city surface/shadow context can change background
appearance, but do not establish that debris motion or dust morphology is
fixed. The current native H-batch images have not yet been reviewed.

## Real pre-impact warm-dust path

The pre-gate `_crash_atmosphere` function was AST-identical to historical H,
with SHA256 `367a40ac84469f234962276bfac0bb89754676af3e9ad60bbbe58ab52fbc9d09`.
The explicit flash plane is zero at F559 and 0.91 at F560; the exposure accent
begins at F560. Those facts do not mean all warm crash medium was absent at559.

The separate legacy `dust_keys` interpolate from zero at F558 to 0.30 at F560.
The actual cubic sampler returns **0.15 at F559**, causing creation of
`Crash brown dust volume`. The replacement post-impact helper starts at560
and leaves the legacy volume intact before then. The pre-impact helper
retires only the rear-tire puff stream. A warm volume therefore exists one
frame before the source impact, independently of the flash plane and exposure.
This code path is evidence against assuming the warm onset is solely an
assembly/timestamp error; it does not by itself quantify every radiance error.

## Minimal patch and proof

Only the density assignment in `environment._crash_atmosphere` changes:

```python
density = sample_street_motion(dust_keys, frame)[0] if frame >= 560 else 0.
```

The keys, flash, exposure, vignette, debris and camera are preserved. A strict
gate also prevents warm density at fractional times559.x. Merely moving the
zero key from558 to559 would still interpolate positive density between559
and560.

`probes/audit_s24_dust_onset_r13.py` extracts only the pure sampler and the
density expression through AST; it does not import Blender. Removing the new
conditional reconstructs the exact H crash-function AST. The audit checks
209 pre-impact integer/fractional samples and 497 samples from560 through622:

- F559: **0.15 → 0**.
- F559.5: **0.253125 → 0**.
- F560: **0.30 → 0.30**.
- Maximum difference for all tested samples at/after560: **0**.
- All five unchanged-module blob identities remain exact.

The environment SHA256 after the accepted patch is
`a7e57e66c1a1edd46a0a1cb4ce67505986e1864415b7cdaab3ac4dfc5e2d2a6f`.
The JSON companion records the numerical witnesses and exact scope. The
analytic branch identity also guarantees preservation at untested
post-impact fractional times; sampling is a regression check, not the basis
for that statement.

## Native samples and remaining risks

The root-selected five samples are justified:

| Frame | Required observation |
| --- | --- |
| **559** | Ordinary pre-impact white haze; the premature warm legacy volume must be absent. |
| **560** | Retained impact frame, flash energy/shape and vignette; the gate must not weaken or move impact. |
| **576** | Plate normal/foreshortening, first door-panel exit and airborne wheel entry under current context. |
| **594** | Hood pose, wheel support/occlusion, plate rebound and dust depth. |
| **622** | Final geometry/support layout, rolling-wheel endpoint, cleared sky/context and residual low haze. |

F606 is the camera's exact43mm anchor, but the final hood, plate and door poses
are held from606 to622. F622 provides the later zoom and moving-wheel holdout
while reviewing the same rests. Current native support clamps prevent some
penetration; they do not prove realistic impact, sliding or foliage support.
The elevated door/hedge rest and hidden airborne-wheel landing remain
inferences. Missing final actors are not treated as environment regressions;
their later occlusion/contact must still be checked.

Actual native image comparison and the source-fps onset/motion clip remain
required. Neither the code correction nor the pure audit is a motion pass.
