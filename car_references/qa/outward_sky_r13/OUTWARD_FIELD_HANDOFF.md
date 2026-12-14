# S08 common sky: outward apron candidate

**Status: numerical preflight passed; native appearance and motion remain open.**
This is a structural correction to the rejected K field. It does not change the ten measured RGB values, F166 reanchoring, licensed cloud detail, camera, SUN, paint, road material or exposure.

## Why the support changes

Actual K156, K166 and K181 have bright bands following the camera frustum. At K181 pixel `(10,100)` in the720×1280 image, the inward support weight is only0.182. The corresponding source/F/K RGB values are `(45.52,59.20,64.20)`, `(59.52,77.48,80.40)` and `(161.76,168.84,170.04)`. The old feather exposes the much brighter physical prior within the visible sky. See the immutable native provenance and image measurements in `qa/observed_sky_r13/ACTUAL_K181_REVIEW.json` and `ACTUAL_K156_K166_REVIEW.json`.

The candidate retains the same five frozen world frusta but gives their union an angular plateau padded by1.20degrees. A three-degree smoothstep apron then runs outward. The physical prior is exact at a signed frustum-plane margin of−4.20degrees or lower. This explicitly replaces the former requirement that the prior be exact immediately outside the observed union. The additional plateau and apron radiance is inferred. It is not claimed to be a recovered observation.

The resulting field is the same for camera, diffuse, glossy, transmission and volume rays. It has no ray-family selector, source-pixel texture, exposure compensation or energy normalization. The pre-existing lower-world horizon blend at worldZ0..0.1 remains separate and unchanged.

## Integration

In the existing `shot ==8` location after `refine_clean_reflection_environment`, replace the K call with:

```python
from .sunset_outward_field_r13 import refine_sunset_outward_field
receipt['sunset_outward_field_r13'] = refine_sunset_outward_field(frame)
```

Call this **instead of** `refine_sunset_observed_field`. The new helper invokes that frozen constructor exactly once, then adds two nodes and replaces only its support-factor link. Do not call both helpers independently. No production hook was edited by this handoff.

The native guards pin the K module/data, F camera module and exact interpolation function. They require the expected perspective9:16 image gate, camera orientation and old world topology. Existing world-node parameters, all other old world links, material graphs, object transforms, images/meshes/materials, compositor and view settings are checked for preservation. The new receipt declares the K inward support superseded; it does not mislabel the old construction receipt as the active final field.

## Preflight evidence

The reproducible command is:

```text
python car_references/qa/outward_sky_r13/audit_outward_field.py --workspace /workspace/scratch/402d7626200e --output car_references/qa/outward_sky_r13/OUTWARD_FIELD_NUMERIC_PREFLIGHT.json
```

| Check | Result | Limit |
|---|---:|---|
| Continuous rotation-cover upper bound |1.19109885° | Exact monotone Hermite channel extrema and pinned camera interpolation; below1.20° padding including numerical allowance |
| Complete border samples |1,350,696 across337 times | Every pixel-edge position on all four native720×1280 borders, including shutter143.825..185.175; supplements the continuous proof |
| Angular support below1 on sampled borders |0 in float64 and float32 | The retained horizon blend can still be below1; it is not a frustum-border defect |
| Ten original RGB anchor weights |All1 | Original scene-linear colour values are byte/data-equivalent |
| Actual K181 central-hood ideal rays with full weight1 |3953/5436; K was3393/5436 | Native Position/Normal membership, not rough-BRDF samples or a similarity score |
| Actual K181 hood rays with unchanged prior |1187/5436 | Outside angular support or in retained lower world |
| Far-prior RGB deviation |Exactly0 in numeric evaluation | Native shader execution still requires GitHub canaries |

Only the five key frusta occupy about0.55577steradian of the upper hemisphere. The padded angular plateau occupies0.59753steradian; plateau plus nonzero apron occupies0.70810steradian. The difference is declared inference, not expanded source coverage.

The upper-hemisphere quadrature predicts the following **unoccluded irradiance** changes. It is not a prediction of a road or hood pixel, and the independent SUN is unchanged.

| Surface normal | Candidate versus K | Candidate versus physical D prior |
|---|---:|---:|
| Up |−1.903% |−9.897% |
| Car front |0% |0% |
| Car rear |−2.342% |−26.654% |
| Driver side |+0.035% |−0.105% |
| Passenger side |−1.975% |−13.840% |

These changes are retained for native review without brightness compensation. The existing road defect remains substantial: fixed K181 road-patch display luminance is38.60 versus reference93.52. Its material, normal and incident-light contributions require the native component passes; this support correction is not a road acceptance claim.

## Native review required

Use F156/F166/F181 with the same camera and current material state, plus the ordinary181 component capture. Inspect all image borders and the horizon; compare exact source timestamps and F/K baselines. Verify hood colour and highlight structure, road brightness/texture, facade/vehicle illumination and retained SUN. Then inspect contiguous S08 motion including shutter/end transitions before accepting the field. Float32 arithmetic was emulated but Blender was not run locally. No visual pass, motion pass or90% similarity claim is made.

The five files in the adjacent frozen manifest form this isolated handoff. Original video images, comparison boards, licensed HDR bytes and native decoded float caches remain private diagnostic inputs and are not part of this public text/code deliverable.
