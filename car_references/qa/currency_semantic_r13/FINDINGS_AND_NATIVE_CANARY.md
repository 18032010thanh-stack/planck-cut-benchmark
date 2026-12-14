# R13 bounded currency C/E candidate — native handoff

## Decision

This candidate changes exactly two existing note slots, ID10 (C, middle descending ONE) and ID9 (E, separate lower diagonal ONE). It addresses the unsupported gap below SOLD at source393. It is ready for a small native canary, **not accepted for visual or motion similarity**.

The existing38-note population, SOLD, opacity/tail, licensed scans and UV, fixed shared studio key, independent FX camera, and other36 evaluated note geometries remain protected. This hook runs after parent/support generation and the already established pair2/16 stage, so children of9/10 are not regenerated from the new trajectories.

## Hook and validation

In currency_motion.evaluate_money_tracks, apply the helper **after** the existing currency_hero_wave.override_tracks:

~~~python
result = override_tracks(result)
from .currency_semantic_tracks_r13 import override_tracks as override_semantic_tracks
return override_semantic_tracks(result)
~~~

The audit works before or after this integration. After integration it isolates the immediately preceding stage with a local QA-only mock, then checks that applying the real helper reproduces the normal live evaluator exactly. Production guards are unchanged.

~~~sh
python -m car_references.qa.currency_semantic_r13.audit_two_tracks --output car_references/qa/currency_semantic_r13/TWO_TRACK_NATIVE_MATH_AUDIT.json
~~~

Its source/data hash pins are in the report. All18 active frames383–400 were evaluated using the existing native sheet builder and exact locked FX gates41mm through392 /24mm from393. The main cabin camera27.5mm is independent.

## What the source supports

C has inspected source-to-source texture association at390,392,393 and the held394. C393→390 gives32 inliers/0.913px median residual; →392 gives58/0.588px; →394 gives389/0.0397px. C386 is ambiguous repeated texture, C389 weaker. After395, C is a manual partial contour hypothesis only.

E has partial source393→392 association (10 inliers/0.252px median) and held394 (388/0.0051px). Its earlier seed incorrectly straddled two different bills; the current seed isolates the lower diagonal ONE. E390's tiny feature hull and E396's local patch do not prove the full bill's identity. E early and late motion remains authored inference.

C393 fitted corner RMS is6.82px. E's geometry-only393 fit was1.65px but predicted too much shared-key illumination. The chosen pose keeps the maximum sparse-corner error11.73px (RMS7.25px) while reducing predicted center response to0.3055; **lighting is still open**. A darker attempted pose displaced a corner50.66px and was rejected. No per-note gain or key change is included. Numeric source observations and uncertainty are in SOURCE_SEMANTIC_OBSERVATIONS.json.

Both selected notes use the existing complete near-flat native profile (curl0.1, phase0, twist0), full original UV and aspect6.14/2.61. This preserves an undeformed sheet metric up to one uniform scale. It does not prove the source papers are flat at every time; in particular E's later fold/identity is uncertain.

## Explicit depth and scale interpretation

C uses one authored depth0.14m, E0.15m. Earlier0.225/0.24m placed the new notes through protected ID16 at386–389. The nearer constants remove detected sheet intersections at all18 frames without changing fitted screen vertices or surface orientation. They can still cover previously achieved notes.

**These are independent camera-space FX cards. Physical bill dimensions are not preserved or recovered.** Native sheet long arc in metres is (gate_right−gate_left) × distance × authored_width × inherited_optical_factor; short side is long arc divided by the aspect ratio. Dimensions vary with authored width and the inherited lens/factor transitions. There is no anisotropic scale or UV squash. The unit long arc remains1 and the unit short edge1/aspect.

Representative actual declared dimensions:

| Frame | Semantic / ID | Inherited factor | Long arc × short side, mm |
|---|---|---:|---:|
| 386 | C / 10 | 0.5 | 20.256 × 8.610 |
| 386 | E / 9 | 0.5 | 11.483 × 4.881 |
| 390 | C / 10 | 1.0 | 26.900 × 11.434 |
| 390 | E / 9 | 1.0 | 25.930 × 11.022 |
| 393 | C / 10 | 1.0 | 46.413 × 19.729 |
| 393 | E / 9 | 1.0 | 40.084 × 17.039 |
| 398 | C / 10 | 1.0 | 45.407 × 19.302 |
| 398 | E / 9 | 1.0 | 43.031 × 18.292 |

The387→388 pose hold has identical projected vertices but the inherited optical factor changes0.5→1, so its metre dimensions do not remain constant. This is inherited optical authoring, not a physical3D flight simulation.

## Completed numerical checks and remaining risks

All36 retained IDs are exact before/after for pose records, actual native unit geometry, complete UV, topology, camera-space vertices, screen projection, bounds, depth and evaluated world XYZ after the original world matrix and optical factor. Their support children are already evaluated before the new stage. Pair2/16 geometry is included in these36.

All18 frames have no detected selected-sheet intersections. Minimum depth after the inherited factor is0.063795m, above the native0.05m guard. Maximum unit arc error is2.22e-16. Six held screen geometry checks pass;400 retains the original opacity tail and401/402 are clear. This is pure numeric QA; no Blender or render ran locally.

**Exact geometry does not preserve visible coverage.** Closer C/E can occlude2/16 at early frames. The sparse first-hit diagnostic is paper-only, includes offscreen samples and excludes SOLD/opacity; it is not a rendered silhouette or a similarity score. A native PNG/EXR must decide actual face, common-key lighting, SOLD order and overlap. E396/398 may miss its true later source identity; do not call that motion matched.

## Native gate

After the E2 white diagnostic passes, render only **386,390,393,398** first. Inspect source/render at equal frame and timestamp:386/390 protect earlier pair2/16 and burst density;393 tests the gap, two semantic bill faces, fixed-key shading and SOLD;398 checks C's partial silhouette and E's uncertain exit. If warranted add396 as the ambiguity check.

Only after these pass, render the connected **383–402** FX sequence, including every held frame and the400 tail /401–402 clear. Verify actual motion and crowd ordering against the source. Keep visual_pass and motion_pass false until those actual results are reviewed. No90% claim follows from corner residuals or a successful render.

No original video raster or annotated reference board is included in this public QA folder.
