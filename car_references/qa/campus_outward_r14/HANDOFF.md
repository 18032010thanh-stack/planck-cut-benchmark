# S15: retain the L hood improvement, move the sky transition outside view

**Frozen isolated candidate; numeric preflight passed, native appearance and
motion remain pending.** Actual L290 is visually rejected because a pale
rectangular border follows the camera frustum. The new helper changes only
the support factor of the same shared world field. It preserves palette,
licensed cloud field, SUN, halo/core, paint, camera, road material and exposure.

## Actual L290 evidence

Run `49240592650`, source `09eb41dea3cf7898c94769bb95dac40ebeed34a1`,
frame290 at12.083333s. PNG SHA256
`8bccc7e1bf2dac448b5b34e7647031361672c79059a3dd4c47d8d13551927bc0`.
The PNG artifact16740612942 and142,577,448-byte receipt artifact16742285207
passed size, SHA256 and every ZIP CRC. No scene archive was downloaded.
All26 native EXRs, four diagnostic sidecars, production physics fingerprint,
headers and full float32 decode pass. There are no nonfinite values. The
captured active world graph independently has no reachable Light Path node.

The broad display-pale hood subset outside10degrees of the reflected SUN
falls from683 D pixels to259 L pixels, using the same17,310-pixel native hood
membership. Central and left paint look visibly redder. This is a useful
improvement, not a similarity score. The89-pixel SUN-aligned native glint is
99.19% explicit SUN by its separate light-origin marginal. Keep SUN and BRDF.

At native pixel(100,5), inward support is0.04470. The5×5 mean D RGB is
(49.56,84.04,95.44), while L is(150.24,155.48,157.44). At(100,50), weight1
returns the image to essentially identical D sky RGB. The left and right
edge witnesses have the same relationship. This demonstrates the support
error in the actual image, independently of rendering success.

The fixed foreground road patch(440,1060)..(660,1240) changes display
luminance156.30→153.16, or−2.01%. Reference is143.30 and much warmer; source
and native camera geometry differ, so this is a semantic road diagnostic,
not calibrated same-surface radiometry. No brightness compensation is added.

`qa/shared_sky_r13/ACTUAL_L290_REVIEW.json` contains the exact witnesses and
immutable provenance. `L290_NATIVE_COMPONENT_ANALYSIS.json` is the full
verified component analysis. Comparison boards remain private under
`evidence/r13l_campus/PRIVATE_SOURCE_D_L_TRIPLE_F000290.jpg` and
`PRIVATE_HOOD_SOURCE_D_L_F000290.jpg`.

## The reused method and the S15-specific cover

This uses the two-node outward support method from the frozen
`sunset_outward_field_r13.py`; root has reviewed actual S166 with its border
removed. It does not copy S08's camera or1.20-degree padding.

S15 has a fixed18mm lens, vertical36mm sensor and shift_y−0.1909. Its camera
azimuth, pitch and local roll vary linearly across279–290. The sum of their
absolute angular rates bounds every ray's rotational speed. The closest one
of the five existing support times279/282/285/288/290 is at most1.5frames
away. The conservative complete-ray rotation bound is0.4291422623degrees.
The new0.44-degree plateau includes that bound plus2e−5radian numerical
allowance. A three-degree smoothstep apron follows it outward. The old
physical prior is exact at signed plane margins≤−3.44degrees.

The extra plateau and apron are explicit inference. They are not measured
source HDR and do not create a camera-specific branch. All ray families see
one field. The pre-existing world-Z0..0.1 horizon blend is unchanged and is
distinct from angular coverage.

Actual L290 has motion blur **disabled**; its nominal0.5-frame shutter is
inactive. The helper guards the disabled state and therefore covers the
correct effective shutter[0,0]. It does not invent or enable S08's0.35-frame
shutter. A future motion-blur change requires a new coverage audit.

## Numeric preflight

`OUTWARD_NUMERIC_AUDIT.json` records356,712 complete-border rays at89 times
(1/8frame spacing), all720×1280 pixel-edge positions, and float64/float32
evaluation. Every angular border weight is1. The analytic rotation bound
also covers all interior rays at every continuous time, not just these
samples. The retained lower horizon can have weight below1 by design.

Actual L290 ideal reflected rays put11,926/17,310 whole-hood samples on the
new full plateau versus11,223 under L. For the fixed D broad-pale subset,
660/683 are fully supported versus656 under L. These are native
Position/Normal diagnostics, not rough-BRDF pixel predictions.

The field remains a nonnegative convex blend. The retained observed branch
has componentwise RGB upper bound[7.12,5.23,2.19]; this does not pretend to
bound the physical Nishita prior globally. Numeric far-prior and lower-world
corrections are exactly zero. Licensed Cloud Layers and Kloofendal input
hashes, the primary Nishita evaluator and native ray hashes are recorded.

The96×384 unoccluded upper-hemisphere quadrature predicts these changes
relative to L: up−2.46%, car front0%, car rear−7.01%, driver side−1.16%,
passenger side−1.82%. This omits finite geometry, visibility, direct SUN,
lower-world contribution and interreflection. It is a material illumination
risk for native review, not a road-pixel prediction or reason to add gain.

## Integration and native gate

Apply the adjacent `INTEGRATION.patch` to the S15 hook in `environment.py`:

```python
from .campus_outward_field_r14 import refine_campus_outward_field
receipt['campus_outward_field_r14'] = refine_campus_outward_field(frame)
```

Call this **instead of** `refine_campus_observed_field`. The wrapper invokes
that frozen L constructor once, then adds two native support nodes and
replaces only its support-factor link. The receipt explicitly marks the old
L inward support superseded. Do not retain an old receipt as the active field.

Native guards preserve every existing world-node parameter and all other old
links, objects, material graphs, meshes/images, SUN, camera, compositor, view
settings and shutter. Frozen base/camera/data hashes and the9:16 gate are
checked; no guard is weakened. Source raster pixels and AI are never inputs.

First canaries are279 and290 at the existing native720×1280/32samples.
Compare with source and L at exact n/24, inspect all visible sky borders,
cloud distribution, hood/glint, road and facades. Frame279 retains its
existing transition and is not a new lighting calibration. A successful
pair still needs the source-rate279–290 sequence and native reopening.
Camera/asset perspective, macro cloud layout, title details, road warmth and
actor production remain separate open work. No90% or final pass is claimed.
