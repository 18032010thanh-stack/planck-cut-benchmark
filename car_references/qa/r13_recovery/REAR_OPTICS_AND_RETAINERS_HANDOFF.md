# R13 clean rear optics and trunk retainers — implementation handoff

## Implemented source scope

Only `car_references/video01/vehicle.py` is owned/edited by this subtask. Two helpers run only for the clean vehicle. They are candidates, not visual/motion acceptance. No local Blender was run.

1. `_clean_rear_lamp_lenses`: retain all original rear lens triangles and internal reflector geometry, replacing the source alpha/dark-surface covers with a thin dielectric optical layer. `Object_48/side-indicator-light_22` contributes 402 rear faces out of 992; the other 590 faces and original material remain untouched. `Object_256/tail-light-cover_127` contributes 364/364 rear cover faces. Clear transmission tint `(0.965,0.98,0.995)` and red tint `(0.85,0.07,0.03)` are bounded optical priors awaiting actual reference comparison, with Fresnel IOR 1.45 and zero emission. Camera, source shape, cabin glass, roof lining and front lamps are unchanged. Positions, topology, corner normals and UV hashes are checked before/after material assignment; unselected face slots are checked unchanged.

2. `_clean_rear_trunk_retention_straps`: two observed narrow trunk retainers with small rectangular mounts, each following actual native body triangles. Source views F32, F309 and F509 show this hardware. There is no evidence for a high GT wing, so no wing is added. Native body ownership is selected by exact sourcePart plus the original 5889-vertex/8117-face counts; this excludes the derived 145-vertex roof lining that legitimately inherits the same sourcePart. All contacts use a rearward ray against native trunk triangles, enforce a rear-facing surface, and preserve the source body position hash. Strand width 4.6 mm, thickness 1.4 mm, outer clearance 1.2 mm, bottom mount 40 × 16 mm. Dimensions are physical priors pending same-time native views.

## Actual retained-scene evidence

The R12Y F309 artifact 16711190993 was downloaded and ZIP CRC-checked. Its ZIP SHA-256 is `649edc0d6f77b7a1ce9387f50c0cf8fd98fda96441f6ed3bbe08a42d8f0f6b93`. Reading only .blend BHead/SDNA metadata, without running Blender, confirms actual native mesh counts:

| Mesh | Vertices | Faces | Corners |
|---|---:|---:|---:|
| Object_22 (shared clear indicator/rear cover) | 592 | 992 | 2976 |
| Object_129 (red rear cover) | 219 | 364 | 1092 |
| Object_4 (painted body) | 5889 | 8117 | 24351 |

The source GLB SHA-256 remains `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`. Source material `Glass_ext-red` has linear base/alpha `(0.100397, 0.00961271, 0.000132082, 0.75)`, BLEND alpha, no transmission/volume extension. The shared clear cover has linear base RGB approximately 0.0234272 and alpha 0.75, also no transmission. This is a concrete source-material mismatch; rendered radiance contributions still require native confirmation. The earlier durable `V01_R12_CLEAN_HARDWARE_MATERIAL_AUDIT.md` reaches the same source-material diagnosis.

## Rear glass diagnosis: no speculative change

Do not label the entire dark S16 region as opaque rear glass. Direct source crop F309 places much of the large dark area below the glass/seat silhouette, continuous with the trunk face bearing the visible strap and plate. F32/F509 show small trunk-lip geometry and two retainers, not a high rear wing.

Separate pure numerical vehicle-ray probes show that rays through the upper native rear window hit the existing derived roof lining/front header behind the glass. The glass itself has calculated Fresnel weights approximately 17–27% for these probes; this is not an alpha=1 occlusion diagnosis. These are source geometry/camera calculations, not native AOV measurements or a shape-match acceptance. Keep cabin glass and roof lining unchanged until cross-view native evidence identifies a real geometric defect.

## Verification completed

- `python -m py_compile car_references/video01/vehicle.py`: pass.
- `git diff --check -- car_references/video01/vehicle.py`: pass.
- 68 distinct retainer surface queries against source body triangles: 68 hits, no miss; normal Y range 0.11999–0.98894, correct rearward-facing trunk surface.
- Near retainer source contacts at F309 project approximately from `(946,851)` to `(953,944)` in 1080 × 1920 reference coordinates, aligning the observed hardware region. This is a projection prior, not pixel-match acceptance.
- Closed front mount face winding reviewed to point outward. No source topology/position modification by the retainer helper.

## Native QA required

Rear canaries: F32 (S02), F309/F329 (S16), F509 (S23). Front holdout: F343 (S17). Review native receipts for the exact source subsets/hashes and actual contact counts before accepting the render.

At equal timestamps, inspect clear upper strip brightness and tint, red lower cover saturation, lamp-off state, rear housing silhouette, retainers attachment and thickness, and possible glint/shimmer during motion. If the rear optical change makes the red housing too saturated or bright, adjust its physical tint after the component/native comparison; do not compensate through exposure or world changes. Continuous clips are required after the still canaries. Existing cabin/roofline uncertainty remains open.

## Private versus redistributable evidence

The reference MP4 and original-containing crops/comparisons remain private. The source code and numerical diagnosis/contact metadata are suitable for the project checkpoint under the recorded source asset license. This handoff contains no source image pixels.
