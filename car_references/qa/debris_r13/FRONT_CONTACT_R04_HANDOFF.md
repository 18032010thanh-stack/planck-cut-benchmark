# S24 late front shell — R04 inactive native diagnostic

## Decision

Freeze this candidate for a small **native geometry diagnostic**. Do not
activate ordinary production, assemble it into a final video, or claim a
physical motion pass. No further solver was run after R04. The current
camera, exact licensed fragment, metric scale and source timing are unchanged.
The lower red fragment at F573 remains **OPEN** and is not a hood constraint.

The changed contact parameterization preserves the corrected rigid poses at
F593 and F598 exactly. It improves the vent/rear-tip semantic orientation
substantially over the historical keys, while F592/F594 and the F596 nose
still have visible errors. Native renders are needed to inspect the actual
licensed surfaces and occlusion. A mathematical wire projection is not a
native render or final motion evidence.

## What was changed, and what was rejected

R03 was one bounded solve (85 function evaluations, 14.69s) using actual
mesh boundary curves, a C2 translation/SO(3) chart, and explicit force and
torque bounds. It failed. A single spline approached its rest asymptotically,
so its genuine ground contact began only near F605.6. It therefore tried to
brake in air before contact, and its fixed 12kg force penalty displaced the
otherwise good F593/F598 poses. Its raw result is preserved in
`FRONT_AERO_R03_REJECTED_RAW_SOLVE.json`.

R04 is a different parameterization, not another weighting trial of R03.
The two good 6D poses are hard constraints in the spline coefficient
nullspace. At F599, the actual Object_12 vertex1309 (rear-right corner)
reaches the existing sidewalk. That same rigid corner then slides along
the sidewalk plane while the fragment rotates. A quintic vertical bridge
from F598 to F599 matches position, velocity and acceleration at both ends.
There is no new collider or positive-centimetre-gap force. R04 also ran once,
at most85 evaluations, 14.11s; its q0, bounds, controls and result are saved
before any report operation in `FRONT_CONTACT_R04_RAW_SOLVE.json`.

The first sparse interpolation seed was rejected during preflight because
its linear-system controls oscillated severely; **no optimizer used that
seed**. The actual R03 seed sampled bounded Greville controls. R04 starts
from that independent smooth seed projected onto the two hard pose
constraints; it does not reuse the rejected R03 result.

## Geometry and correspondences

The derivative remains the same licensed hood plus central kidneys:
**3331 vertices, 6105 triangles**, no morph, no rescale, no replacement image
or AI image. The pure decoder agrees exactly with the previously decoded
semantic geometry. Asset SHA256:
`8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.

Attribution: BMW M3 E46 by **Márcio Meireles / MMC Works**, CC-BY-4.0,
<https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497>.
All native material/UV/normal data remain untouched by the adapter.

The source data distinguish exact rear-tip vertices, inferred geometric
vent-cap/component centres, and medium-confidence nose correspondences.
Source component curves are compared to projected component curves; no
bounding-box corner is treated as a mesh vertex. F594's title-mask
intersection is not an observed physical upper corner. The badge is only
an orientation cue because the locked mesh lacks that exact feature.

## Visual numbers at1080×1920

| Check | R04 | Historical current-key projection | Interpretation |
|---|---:|---:|---|
| F590 vent-cap distance | 11.1px | 201.8px | Corrected semantic side |
| F593 upper/lower tips and vent | 0/0/0px | 42.5/440.9/226.9px | Hard corrected pose |
| F592 held-out lower rear tip | 23.7px | 477.6px | Large semantic improvement |
| F592 held-out vent cap | 27.7px | 265.8px | Improved, still outside tight uncertainty |
| F592 held-out body-boundary RMS | 35.7px | 27.9px | **Contour regression** despite semantic improvement |
| F594 held-out boundary RMS | 37.5px | 41.0px | Modest improvement |
| F596 medium-confidence nose tip | 63.3px | 99.8px | Still unresolved |
| F596 body-boundary RMS | 28.4px | 14.0px | **Contour regression**, inspect native whole shape |
| F598 two kidney centres | 5.9/4.8px | 5.9/4.8px | Preserved reviewed pose |
| F606 two kidney centres | 3.5/2.3px | 2.6/2.5px | Kept within observed uncertainty |

The R03-to-R04 holdout RMS reductions were70.6→35.7px and73.8→37.5px.
Those are comparisons to the rejected R03 method, not a claim that every
historical contour improved. The full audit contains both baselines.

## Actual support, C2 continuity and unresolved physics

The historical F606 rest was8mm above the sidewalk and its centre of mass
was not over the lowest contact patch. Finite enumeration of the actual
mesh's support facets found a stable rest only **2.629°** away. It uses
three real source vertices with positive load weights
0.596211/0.315725/0.088064. The new pose touches the existing sidewalk at
Z=.14. Its projected kidney centres remain close to source.

The actual rear-right support corner moves from approximately
(4.510,3.228,.214) at F598 toward (4.714,4.122,.14) at rest. The grounded
portion lies inside the existing `Sale sidewalk slab` bounds. The adapter
must verify the actual native slab with a BVH ray; a pure ground-plane
calculation does not substitute for that native proof. It creates no plane.
The force audit assigns no support force before the explicit F599 contact
mode, even when an airborne point comes within a10µm numerical tolerance.

The C2 path is exact, with unchanged size and no teleport. On1521 fractional
samples, minimum mesh Z is .14 to floating precision. The source frame
and physical-second mapping is explicitly1:1 for this candidate; it is an
assumption, not something proven by24fps metadata.

**Physics fails.** The F598→599 grazing-contact bridge requires a peak
COM acceleration of **121.64m/s² at F598.575**, before actual contact.
Maximum speed is13.06m/s; maximum angular speed is11.72rad/s and angular
acceleration114.93rad/s². Necessary passive-air wrench bounds fail throughout
the tested mass range; none of these masses is a recovered measurement.

| Inferred total mass | Maximum airborne force | Maximum airborne torque | Maximum positive air mechanical power | Ground normal impulse599–606 |
|---|---:|---:|---:|---:|
| 8kg | 1051N | 264Nm | 4.35kW | 28.30Ns |
| 12kg | 1577N | 397Nm | 6.52kW | 42.45Ns |
| 16kg | 2102N | 529Nm | 8.70kW | 56.59Ns |

The air bound uses the actual1.743735m² mesh surface, fixed quadrature,
zero ambient wind, density1.225kg/m³ and an explicitly inferred coefficient
upper bound1.8. These are conservative necessary force/moment checks, not
a CFD or recovered pressure field. The underlying dynamic-pressure relation
is documented by NASA:
<https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-coefficient/>
and force/moment distinction:
<https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/center-of-pressure/>.
R04 does not hide missing energy by changing mass, camera, mesh, or a private
object clock. Any later editorial-time or wake inference must operate on the
whole scene and its actual histories, not just rescale this audit.

## Narrow integration API

Runtime module: `video01/front_shell_contact_r04.py`, no SciPy dependency.

```python
from car_references.video01.front_shell_contact_r04 import (
    evaluate_pose, apply_front_shell_candidate,
)

# Pure evaluation, absolute zero-based source frame. No scene mutation.
pose = evaluate_pose(frame, diagnostic_only=True)

# Explicit diagnostic-only builder branch; after legacy front pose/floor
# guard, before final debris diagnostics and front/plate occlusion rays.
receipt = apply_front_shell_candidate(
    scene, pieces['front_assembly'], frame,
    diagnostic_only=True, diagnostics=diagnostics,
)
```

The builder must call the adapter after the old F602+ floor guard, because
that guard would otherwise add8mm and break actual contact. The adapter
updates the existing anchor and optional debris diagnostics. Parent code
should then regenerate the existing root diagnostics property and actual
front/plate occlusion witness. No shared builder or request is modified by
this bundle. Ordinary/final assemblers need a distinct diagnostic request
gate; a success here cannot approve the failed physical motion.

Guards bind the payload, original camera source and evaluated camera pose,
unchanged native vertex/triangle counts, asset attribution SHA, pivot, scale,
crash-world parent and before/after geometry bytes. Actual support ray/gap
and source-vertex identity are checked natively after599. These native
guards have **not yet run in Blender**.

`evaluate_pose` rejects pre587, post622, nonfinite frames and
`diagnostic_only=False`. The static606–622 extension is explicit. There is
no pre587 physical-history claim. Native before/after-reopen proof remains
parent integration work; do not silently substitute a weaker receipt.

## Suggested next native scope

Start with **F592/F593/F596/F606** if the U batch has room: held-out timing,
corrected semantic orientation, unresolved front-side shape, and actual
support respectively. F598 is an optional preservation control. All are
diagnostics; no final assembly. Do not dispatch a long motion rerender solely
because this pure evaluator or a still render succeeds.

Private QA only, outside GitHub:

- `research/s24_early_r13/front_projection/aero_method_r03/PRIVATE_R04_PROJECTION_BOARD.jpg`
- `research/s24_early_r13/front_projection/aero_method_r03/PRIVATE_R04_PROJECTION_587_606_24FPS.mp4`

The movie contains20 consecutive projections at24fps, duration.833333s.
It is explicitly labelled a mathematical projection and is **not** a native
render. Source PNG/RGB fingerprints are in the dataset; no source image,
video, or numpy binary is included in the frozen publish allowlist.
