# Q515 rear damper failure — R02 native candidate

## Decision and scope

R02 replaces the shared shock mesh's normal rewrite with three native Mask partitions and two rear object transforms. The source mesh's positions, custom normals, topology, UVs, materials, sharp edges and smooth-face flags stay unchanged. The existing **1e−4 front corner-normal tolerance is unchanged**. This is a candidate requiring GitHub native construction, beauty inspection and saved-scene reopen; it has not run Blender locally.

The rear track, wheel pivots, flare geometry, upper/lower damper mount map, solver result, camera and trajectory are unchanged. This helper is reached only through the existing guarded widebody joint opt-in. Ordinary production frames do not activate it.

## Observed failure and bounded diagnosis

Q commit `6cba64626b5c70ddf5d436c60f854aea0b23bf20`, run `49252512247`, job `151525868911`, frame 515 failed in `widebody_rear_derivative_r13.apply_joint_candidate()` before beauty rendering. The error was `Rear derivative changed front damper normals beyond native encoding tolerance`. The retained log gives no maximum error or worst corner; the failed small scene artifact has no saved native scene. Therefore the exact numerical discrepancy cannot be retrospectively classified as harmless rounding.

The R01 source reads every corner normal from a single shock mesh containing all four dampers, transforms only rear normal targets, and then passes the entire array to `normals_split_custom_set`. Blender 4.3.2's implementation clears the mesh's complete custom-loop-normal storage before recomputing normal spaces and encoding every corner. Copying front target vectors into that call does not preserve their encoded data. The numeric representation uses two signed shorts and has a componentwise near-auto-normal shortcut. This confirms an unintended front normal rewrite pathway; it does not establish the missing native error magnitude. [Blender 4.3.2 implementation](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc), blob `46d461c30e6bc4d69a8b517a13becf90474b6b89`.

The exact failed helper is retained as `widebody_rear_derivative_r01_frozen.py`, SHA-256 `ea77f287171ad559a8a9a251196506182ec95f2390bc1dff8d21bd8fa6afef69`. No tolerance in that historical file was changed.

## New ownership method

The original source mesh remains shared by these three native objects:

| Evaluated owner | Source vertices | Source faces | Transform |
|---|---:|---:|---|
| Original front pair | 2,372 | 3,392 | Original object transform |
| Rear left | 1,186 | 1,696 | Existing left affine mount map |
| Rear right | 1,186 | 1,696 | Existing right affine mount map |
| Total visible source coverage | 4,744 | 6,784 | Every source face exactly once |

Each native Mask retains complete disconnected source geometry. No face crosses a partition. Smooth interpolation is disabled, the membership weight is exactly 1, and the threshold is 0.5. The Blender 4.3.2 noninterpolating Mask path copies vertex, edge, face and corner CustomData. Actual evaluated provenance, UVs and normals are still checked; source inspection alone is not taken as native proof. [Blender 4.3.2 Mask implementation](https://github.com/blender/blender/blob/v4.3.2/source/blender/modifiers/intern/MOD_mask.cc), blob `5fcfbc2ad7e825c88daa5a21fbc83b5eb1a1537b`.

The two rear objects use `matrix_parent_inverse = rear_map @ original_matrix_in_root`, with identity basis and the original E46 root as parent. This stores the full affine transform without reducing its shear to a translation/rotation/scale decomposition. Their normal transform is the renderer's normal inverse transpose. The original front object's matrix is preserved.

The source is not hidden or duplicated in the evaluated result: the verifier requires every original corner exactly once across the three evaluated meshes, including unchanged winding, face materials and smooth flags. The two new objects are added to the vehicle's owned object list and native scene witness.

## Integration API

Existing activation stays:

```python
widebody_rear_derivative_r13.apply_joint_candidate(vehicle, joint_contract)
```

It now calls the new partition builder and verifies the actual evaluated geometry before returning. The new receipt is nested under `rear_track_derivative_r13.native_damper_partition`; the actual E46 root also owns `rear_damper_partition_r02_json`.

**Root must add the same read-only verifier after the saved `.blend` is reopened**, alongside the existing R15 witness:

```python
from car_references.video01.widebody_rear_derivative_r13 import (
    verify_native_damper_partition,
)

proof = verify_native_damper_partition(actual_ego_root)
```

No new Scene key or frame reset is needed: the record belongs to the frame's E46 root. The verifier adds no object, edits no attribute and does not rewrite the receipt. It returns a JSON-safe proof for the outer saved-scene receipt. The ordinary mesh witness alone is insufficient because it does not bind the new Mask settings and vertex groups.

## Native checks and failure output

The builder and reopen verifier enforce:

- Exact shared source geometry/normal/UV/material/sharp/smooth hashes before and after ownership setup, and again at reopen.
- Exact three owners, parent identities, native Mask settings and complete source vertex groups.
- Source vertex/corner integer IDs surviving actual depsgraph evaluation, without omissions, duplicate coverage or foreign geometry.
- Exact source winding, material index and smooth flags for every evaluated face.
- Exact source UV values at each corresponding evaluated corner.
- Evaluated local vertex error at most 1e−5 m, and evaluated corner-normal vector error at most **1e−4**, for all three partitions.
- Original front matrix and exact rear affine matrices in the E46 root's coordinates.

If a geometry/normal check fails, the error and log include the maximum error, role, worst five evaluated/source corner IDs, and their before/after vectors. The check still fails closed. No fallback raises a threshold, clears normals or drops a partition.

## Pure validation completed

`REAR_DAMPER_PARTITION_R02_PROOF.json` records the exact inputs and results. The pure audit confirms:

- Complete disjoint source ownership with the counts above.
- Old and new rear mount maps, complete flare geometry and all four wheel pivots are identical.
- Object-affine rear positions equal the previous intended per-vertex deformation exactly in double precision; upper mount error is zero and lower mount error is at most 1.12e−16 m.
- Both affine determinants are positive, approximately 1.05818615.
- Cross-partition source faces and changed membership counts are rejected.
- Neither new runtime file calls `normals_split_custom_set`.
- All 18 frozen R15 solver/dataset/evaluator/adapter files still match their existing manifest.

The independent agent review found no evident API/affine ownership blocker and requested the evaluated UV/smooth checks, which are included. **Native Mask normal parity remains untested until GitHub execution.**

Reproduce the pure checks from the repository root:

```sh
python car_references/qa/departure_r13/native_rear_derivative_r02/audit_partition_r02.py /absolute/path/to/road-bmw-m3-e46.glb
```

The asset must match the locked licensed E46 SHA `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.

## Next native scope

Use a widened R15 static frame from the already authorized set, preferably 515 first, with unchanged source/asset/reopen guards. Successful construction must provide the partition proof and unchanged front normal limit, then actual beauty and source comparison must be inspected. Ordinary R frames 125/141/273/300/316/515 do not exercise this widebody opt-in and cannot establish recovery. No motion, ordinary-road physics or final-video acceptance is implied.
