# Actual T1: one fan enters Blender's beta dead band

**Finding:** the native failure is strongly reproduced by the specific
Blender 4.3.2 azimuth-snap branch identified in the earlier research. The
smallest supported next candidate is an explicit **adjacent face-record swap
9243/9244**, which changes the normal-space entry edge for only the offending
vertex. Preserve every supplied target normal and the `.008` guard. This note
does not change the dirty helper or claim that the proposed fix has run natively.

## Actual evidence

Run `49191807288`, attempt 1, source commit
`2083f2e887ac00355a13bfebb597da5dbfb1fdb6`, Blender 4.3.2.
Diagnostic `F000195_normal_failure.json` SHA-256:
`5a94d365b02a31b439e2e3201e7256837386b6858139c6496ccbc32a861165d0`.
Helper SHA remains
`ac019219990d7b743bbcda69e53a346f367670cd6d257141c68b0997e2f63230`.

Exactly six of 48,372 native corners exceed `.008`. All belong to selected,
smooth vertex **11642**, in source/native faces **9243, 9244, 9245, 9415,
10466, 10475**. All six have the same target and final normal:

| Stage | Normal |
| --- | --- |
| Before winding, restoration target | `(0.9575932026, 0.0085477531, -0.2879967690)` |
| After BMesh, before setter | `(-0.4278650880, -0.0608447306, 0.9017922878)` |
| After setter | `(0.9573287964, -0.0015283749, -0.2889966071)` |

The actual final error is **.0101290641861**. The intermediate target error
is **1.82754151563**, so omitting the setter would be invalid. Unselected
maximum error is only **.000479437104**. There are no changed sharp flags,
no corner-key errors, no nonfinite normals, and the position hashes are exact.
All six incident faces form one closed, consistently oriented smooth fan.
There is no target-normal difference within it to explain this error by
averaging distinct supplied directions.

## Reconstructing the offending basis

The pure probe reads the locked GLB and the existing affine kidney deformation.
It casts the seven local vertex positions to float32; the central vertex agrees
with the native diagnostic exactly. It uses the **actual native geometric face
normals** from T1 and the pinned angle-weighted fan algorithm. The first native
incident face is 9243, whose outgoing edge at the pivot is **11642→11641**.

The [pinned `corner_split_generator()` and `split_corner_normal_fan_do()`](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc)
choose the first encountered cyclic fan entry. Reconstruction gives:

| Quantity | Pure reconstruction from actual T1/source geometry |
| --- | --- |
| Fan traversal | 9243 → 9245 → 9244 → 10475 → 9415 → 10466 |
| Automatic normal | `(0.4135706723, 0.0834257305, -0.9066419005)` |
| Reference direction | `(0.9098411202, -0.0749368072, 0.4081343412)` |
| Reference alpha / beta | `2.154027939 / 6.283185482` radians |
| Target projected signed beta | `-0.01349434005` radians |
| `cos_beta` | **.9999089837** |
| Encoder branch | `.9999089837 >= .9999`, therefore beta is stored as zero |
| Predicted short pair | `(12974, 0)` |
| Predicted output | `(0.9573264122, -0.0015620515, -0.2890052199)` |
| Predicted-to-actual output error | **.0000348422289** |

The actual output's projected azimuth in the reconstructed basis is only
`-0.00004575774` radians, consistent with the zero-beta meridian within the
reconstruction residual. This matches the direction and size of the actual
error, rather than merely observing that its magnitude lies below the dead
band's theoretical maximum.

**Precision boundary:** T1 does not contain exact native coordinates for the
six neighbouring vertices or the internal `CornerNormalSpace`/`short2` values.
Those coordinates are reconstructed from the hash-locked source and existing
affine field; NumPy float32 is not claimed bit-identical to compiled Blender
SIMD. Consequently this is a strongly supported mechanism reproduction, not
a claim of exact internal-byte readback. Additional raw internal instrumentation
is unnecessary for the first bounded preservation candidate because its new
reference is far from the branch boundary and the unchanged native guard will
still decide the outcome.

## Smallest targeted preservation candidate

Source faces 9243 and 9244 are adjacent records and share **only vertex11642**.
Exchange their record order while preserving each entire post-reversal
triangle cycle and all its face/corner attributes. The pure full-source incidence
check finds exactly one changed earliest incident source face:

`vertex11642: source face9243 → source face9244`.

Every other vertex retains its same earliest incident **source face**, even
though these two polygon array indices change. The new entry uses edge
**11642→11643**. Its reconstructed `cos_beta` is **.2892330289**, well outside
the dead band. With the exact original supplied normal, the pinned codec model
predicts an error of **.000092642359**, without perturbing the input normal.

This changes representation order, not physical geometry. It preserves positions,
triangle membership, coherent winding, edge incidence, source normal targets,
material assignment, smooth flags and the authored zero-sharp-edge state.
Unlike adding a fake sharp edge, it does not split or mark a shading boundary.
Unlike rotating a triangle's cyclic start, it actually changes the pivot's fan
entry edge: cyclic rotation alone leaves that outgoing edge unchanged.

The permutation must persist through the saved scene. Reverting the order after
encoding would reconstruct the old basis and invalidate the intended result.

## Public API and required guards

Blender 4.3.2 exposes `BMFaceSeq.sort`. The pinned implementation calls
`BM_mesh_remap()` with a face index map:
[bmesh_py_types.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/python/bmesh/bmesh_py_types.cc),
Git blob `6ee88d3113c5047aba5ebfe5c3504c021efb0609`.
Its documentation states that sequence sorting does not itself update element
indices, and warns that retained element references can point at different data
after remapping. Do not use stale `BMFace` references or assume index identity.

Implementation requirements for the owner of the dirty helper:

1. Resolve the two **source triangles** to their exact current native records
   through the existing source binding. Require the witnessed triangles,
   shared pivot, adjacency, selected membership, material and smooth state.
   Do not blindly hardcode an unchecked native index.
2. Reverse the same 2,418 coherent faces as before. Sort face records with an
   explicit two-entry permutation keyed by the unique sorted original vertex
   triple. Leave all other records in original order; update/rebuild indices
   as needed. Do not retain face pointers across the sort.
3. Restore normals by **source-triangle identity plus source vertex**, mapping
   the post-sort corners back to their original targets. Never use the new
   polygon index as if it were the old identity.
4. Map material, UV, smooth-state, face-cycle, shell-volume, baseline metrics,
   selected membership and anomaly comparisons through the same permutation.
   Current UV count is zero, but keep the explicit UV contract. Source membership
   and all non-permuted records must remain exact.
5. Record before/after source-to-native maps and their hashes, the two exchanged
   source triangles, the pivot and both reference edges. Existing material
   receipts generated before winding must be identified as pre-permutation;
   do not silently treat their old raw-to-native map as the post-winding map.
6. Keep full-mesh normal verification at **.008**, positions/material references,
   zero sharp flags, coherent shell topology/volume and all other existing
   acceptance guards. Preserve failure diagnostics if any other corner fails.

`dirty_source_binding.py` already binds by original triangle identity rather
than assuming raw GLB polygon indices survive validation. Its existing before
binding remains useful. The winding helper still contains many comparisons
keyed directly by its original polygon indices; all affected comparisons need
the explicit permutation. This is a contract update, not a reason to bypass
any guard or alter the shared source-binding algorithm.

First native check: **build-only F195**, with its complete source/corner and
save/reopen checks where available. Then proceed to the already required dirty
canaries195/210/226 if that construction evidence succeeds. No extra beauty
render is required to test the encoder mechanism itself. Passing construction
still cannot certify appearance or motion.

## Artifacts and reproducibility

- `ACTUAL_T1_NORMAL_BETA_AUDIT.py`: pure reconstruction, all six possible fan
  entry simulations, and source-wide proof that the adjacent swap changes only
  the offending earliest incident source face.
- `ACTUAL_T1_NORMAL_BETA_AUDIT.json`: exact diagnostic identity, actual measurements,
  reconstructed coordinates/bases, numeric residuals and proposed contract.

Run the probe with the actual diagnostic path and `--output` path. It imports
only the existing pure GLB parser and extracts the two pure affine field
functions by AST. It never imports Blender, executes BMesh, modifies production
or writes a rendered image. The earlier
`NATIVE_NORMAL_FAILURE_RESEARCH.md` remains historical research; its hypotheses
are narrowed by this actual T1 evidence rather than silently rewritten.
