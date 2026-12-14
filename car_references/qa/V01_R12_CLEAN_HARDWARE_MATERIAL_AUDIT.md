# Clean wheel, brake, headlamp, and taillight audit

**Actual evidence: R12H frames 32, 36, and 47. Research status: caliper topology
candidate prepared; remaining material diagnoses are read-only.**

This review uses the original reference QA frames and SHA-checked GitHub
images from run `49174104829`, commit
`32db8c57e7504fdb5ba210d3fb77ad794262f3d9`. The native canaries are 540 × 960;
the original QA frames are 1080 × 1920. Crops are evidence only and never
production inputs. Full provenance and measurements are in
`clean_hardware_r12/SOURCE_CALIPER_AND_MATERIAL_AUDIT.json`.

## Ranked findings

| Priority | Observation | Substantive cause or evidence | Action justified now |
|---|---|---|---|
| P1 | The reference's large gold caliper is distinct behind the dark near rim at F36/F47; the native caliper is visually lost. | The two physical-right source caliper shells have inward winding opposite their supplied normals. Existing wheel repair omitted the stationary caliper siblings. The gold material is already assigned correctly. | Guard and repair coherent source shell winding, then inspect a native F36 canary. Do not increase yellow, emission, or exposure. |
| P1 | F32 native tail covers read brown/amber; the reference covers read much darker and more neutral/smoked. | The untouched source cover is an orange-biased material with 0.75 alpha and no transmission extension. Its clean-state material was never reconstructed. | Preserve rear lamp geometry and investigate a bounded physical cover/inner-lens material candidate after scene illumination checks. No patch made in this audit. |
| P2 | The native rim/rotor pattern at F36/F47 is brighter and more silvery than the source dark wheel, with different apparent spoke/web separation. | The rim has a valid authored 20-spoke derivative, while original rotor/chrome surfaces behind it retain bright metallic materials. The missing caliper contrast and current light field also affect its appearance. | Reassess after caliper correction and component evidence. Do not rebuild a wheel or darken every metal based on the combined beauty alone. |
| P2 | The native headlamp has a broad pale reflected region compared with the darker reference housing. | The 331 native selected cover faces match the source selector; no selected source cover face is strongly opposed to its supplied normals. Existing thin-sheet Fresnel remains physically significant at this grazing view. | Use the forthcoming S08/S15 component evidence to separate reflected light from the opaque bowls/frames and glare. Do not remove Fresnel or shift the lamp to hide a reflection. |

## Caliper topology, hierarchy, and materials

The near F36 wheel is **physical front right, negative X**, despite the source
node name `front-left-spin`. Native H36 camera X is −3.611125 m and vehicle yaw
is zero. This side distinction matters: the opposite front caliper has no
strongly opposed faces.

The raw caliper statistics are 777/786 opposed triangles at the physical
front right and 766/774 at the rear right; both positive-X calipers have zero.
Their triangles are internally coherent before correction, but globally
oriented inward. A first per-face threshold selection was rejected because
it would create 25/24 inconsistent shared edges. The final candidate reverses
the entire corresponding 786/774-triangle source shells and preserves the
edge topology and magnitude of the signed-volume diagnostic.

The source `wheel-caliper` objects are under their steering nodes alongside
the `*-spin` wheel objects. They do not rotate with wheel spin. This rejects a
tempting but unsupported diagnosis that the gold caliper vanished because it
rotated behind a spoke. The frame 36 caliper projects to approximately
`x 79.26–106.82, y 658.99–737.50` in the native 540 × 960 image; this is a
geometric projection, without an occlusion or shading claim.

The existing caliper override already sets linear base color
`(0.63, 0.34, 0.008)`, metallic 0.45, and roughness 0.30. Its source clearcoat
remains 0.7/0.04. The first correction therefore leaves all these values
unchanged and tests the topology cause directly. Native construction and
image results remain necessary before assigning the visual loss entirely
to winding.

## Rim and rotor separation

The clean rim uses linear base `(0.035, 0.039, 0.045)`, metallic 0.72,
roughness 0.34, and coat weight 0.10. Its authored channel, narrow outer lip,
center cap, lugs, and BBS letters have separate materials. The original
`Brake_Disc`, `Brake_Hub`, and chrome rotor surfaces are retained.

The original disc's linear base is approximately `(0.447, 0.447, 0.447)`;
its omitted metallic and roughness factors default to 1. The source also
retains clearcoat 0.5 with coat roughness 0.04. Chrome rotor faces are white
metallic with roughness 0.2. These are plausible contributors to the light
pattern visible behind the dark spokes, but a beauty image cannot assign
energy uniquely between these materials, lighting, and facet normals.
The glTF defaults are specified in the
[primary Khronos material definition](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#reference-material-pbrmetallicroughness).

Existing face-winding and rim-adaptation routines are unchanged from actual
H. Their passing numeric guards preserve source tire/brake/barrel geometry;
those guards do not prove visual agreement. Rim silhouette, web width, and
metal energy must be reassessed once the caliper is visible and the broad
light contribution has been isolated.

## Headlamp: reject another guessed normal fix

The source outer cover is part of the native
`Object_129/glass-side-front_64` mesh. The same position predicate selects
331 source faces, exactly matching the native H receipt. None of those faces
is strongly opposed to its supplied normal.

Its existing material is a symmetric air/thin-sheet/air approximation with
IOR 1.45, tint `(0.985, 0.99, 1.0)`, and reflection roughness 0.055. The prior
backface Fresnel correction remains present. At the actual F36 camera, the
unweighted source triangle-center Fresnel percentiles on the near cover are
about 3.78%, 13.80%, and 91.48% at the 5th, 50th, and 95th percentiles. The
high tail occurs at grazing surface angles; these are not raster-, area-,
visibility-, or illumination-weighted energy measurements.

This source check rejects a blanket claim of another inverted headlamp cover
or invalid backface total-internal-reflection bug. It does not certify the
cover, bowl material, lamp mesh proportions, or world reflection as matching
the reference. The planned component outputs can distinguish actual glossy
contributions from dark housing surfaces before a bounded material change.

## Rear light tint: a missing reconstruction

The source `Glass_ext-red` cover has linear base/alpha
`(0.100397, 0.00961271, 0.000132082, 0.75)`, roughness 0, metallic 0, and
`alphaMode: BLEND`. It contains no transmission or volume extension. Its
unlit base converted to sRGB is approximately `(89,25,0)` in 8-bit units;
this is a description of the input tint, **not** a predicted render color.
The inner LED/lens and frame use separate red source materials. No clean
rear-lamp material override exists in the inspected V01 code.

The source material's alpha blending and orange bias provide a concrete
explanation for the amber tendency in H32. They do not justify suppressing
all reflections or adjusting the sun/exposure. A future candidate should
model a thin smoked cover over the existing red inner lens and preserve the
source housing geometry, with an explicit light-off state unless the source
sequence shows braking. No numerical target tint was invented in this audit.

## Deliverables and limits

`video01/caliper_normal_refinement.py` is the only new production candidate.
Its exact integration contract is in
`clean_hardware_r12/CALIPER_CANDIDATE_INTEGRATION.md`. Existing production
vehicle, environment, light, camera, material, and infra files were not edited
by this hardware subtask. The partial threshold proposal is retained as
rejected research in the numeric report, not dispatched.

No local Blender was run; no hardware image has been rendered with this
candidate. There is no claim of a visual, motion, or environment pass.
