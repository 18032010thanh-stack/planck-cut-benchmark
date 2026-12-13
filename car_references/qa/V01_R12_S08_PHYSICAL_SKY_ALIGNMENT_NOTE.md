# V01 S08: align the physical Nishita sky to the actual SUN

Status: **bounded physical correction; native build, image and motion checks pending**. This is not a visual pass or a complete fix for clean-car highlights.

## Demonstrated inconsistency

Actual R12G F166/F181 uses one explicit `Directional sunlight` SUN. Its source direction is proportional to **(-549, 869, 101)**, while the physical Nishita still has elevation 9 degrees and RNA rotation 130 degrees. The camera sky has an independent graph, and the old emissive solar sphere is already `hide_render=True`. The physical Nishita solar disc is also disabled. These are actual scene-builder and receipt observations, not an assumption that three solar discs are adding together.

The pinned Blender 4.3.2 implementation uses world azimuth `pi/2 - RNA_rotation`. The old Nishita direction is `(0.75661316, -0.63487383, 0.15643447)`; the actual SUN source is `(-0.53154296, 0.84136764, 0.09778841)`. Their three-dimensional separation is **157.07819034 degrees**. A fixed physical sky whose solar scattering points into almost the opposite hemisphere is inconsistent with the explicit SUN, regardless of the preferred paint BRDF.

The relevant primary implementation is Blender's [`SkyTextureNode`](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/scene/shader_nodes.cpp) and [Nishita kernel](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/sky.h). The project retained the source cache used for the coordinate audit. `Generated` remains the outgoing world ray direction; this correction does not flip it to `Normal`.

## Candidate and exact integration

Production module: `video01/sunset_physical_sky_alignment.py`.

Frozen SHA-256: `d32453da7c4fac73b2b618b79990c3dc7e9fad3f812f99f4219c92927e472e6d`.

Root should call this **immediately after the existing `refine_sunset_sky(cam)` call in shot 8**:

```python
from .sunset_physical_sky_alignment import refine_sunset_physical_sky
receipt['sunset_physical_sky_alignment'] = refine_sunset_physical_sky(frame)
```

The helper derives the actual source direction from the native SUN matrix, clones only the physical Nishita node, copies its atmosphere parameters and disc-disabled state, changes only elevation and RNA rotation, and connects the clone to `Low sunset sky lighting`. It does not change the active camera-sky DAG, paint, geometry, camera, SUN intensity/color/softness, physical background strength, view exposure or scene-object ray visibility. The original Nishita node is retained. An unexpected/shared camera graph causes an error rather than a fallback.

Expected angular parameters are elevation **0.097944939818 radians** and RNA rotation **5.719739169936 radians**, calculated from the actual native SUN. The standalone numerical direction error is **4.002966e-16**. The native function tolerates at most 2e-6 direction-vector error after RNA float storage and fingerprints the active camera-sky branch before/after. It also checks protected scene identities and values. Reapplication fails explicitly.

Integer frames outside **144–185** return a no-op before importing `bpy`. The pure QA exercised 0, 143, 186, 279, 290 and 622. `V01_R12_S08_PHYSICAL_SKY_ALIGNMENT_NUMERIC.json` records the exact vectors, module hash and no-op outputs. Python syntax and pure mathematical checks passed. No local Blender run or render was performed; native guards have not yet run.

## Native acceptance scope

Use F181 as the first native canary, preferably with the proposed clean-paint component passes. Compare the camera sky to the frozen R12G sky and confirm the camera-branch fingerprint and all protected values. Inspect the change in car, road, buildings and palms because a physical world correction legitimately affects all reflected and diffuse illumination. A numerical direction match is not permission to accept an overbright or underlit result.

If the canary is credible, retain F166/F181 comparisons and inspect the complete 144–185 interval at 24 FPS, including transition endpoints. Do not rerender unaffected shots. The S15 white hood is a separate issue: its physical Nishita/SUN directions are already aligned, so this S08 correction does not establish a shared BRDF diagnosis.
