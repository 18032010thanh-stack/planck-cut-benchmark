# T1 preservation candidate: exchange two complete face records

**Candidate only.** Pure remap checks are complete. Blender's BMesh operation,
custom-normal encoder, actual saved scene and appearance have not been run for
this revision. The next gate is the authorized GitHub build-only **F195**, then
save/reopen verification. No tolerance or supplied target normal is changed.

## Why this change is bounded

Actual T1 run `49191807288`, commit
`2083f2e887ac00355a13bfebb597da5dbfb1fdb6`, exceeded the unchanged `.008` vector
limit at exactly six corners of vertex11642. The largest error was
`.0101290641861`. `ACTUAL_T1_NORMAL_FINDINGS.md` and its pure codec reconstruction
identify the beta-zero dead band: the reconstructed `cos_beta=.9999089837` enters
Blender's `.9999` snap branch. The predicted encoded output differs from actual
T1 by only `.0000348422`. The intermediate BMesh normal was far from the target,
so skipping the setter is not valid.

The approved fix changes the normal-space reference edge by exchanging the
complete records of these source triangles:

| Raw source face | Original source cycle | Post-reversal edge at vertex11642 |
| --- | --- | --- |
| 9243 | `(11640,11641,11642)` | `11642→11641` |
| 9244 | `(11643,11642,11644)` | `11642→11643` |

They share only vertex11642. A complete source incidence check finds only that
vertex's earliest incident triangle changes. The alternative entry's pure codec
prediction is `.0000926424` from the exact unmodified target normal. This is
strong evidence for a candidate, not an actual native result.

The algorithm is grounded in the pinned Blender4.3.2
[mesh normal encoder and fan traversal](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc)
and the public
[`BMFaceSeq.sort` implementation](https://github.com/blender/blender/blob/v4.3.2/source/blender/python/bmesh/bmesh_py_types.cc).
The latter remaps element records; the implementation retains no `BMFace`
reference across the sort and explicitly refreshes indices/lookup afterward.

## Implementation and all six required mappings

Only `video01/dirty_kidney_winding_refinement.py` changes production behavior.
Its public construction entry point remains:

```python
refine_dirty_kidney_winding(vehicle)
```

It still runs after the frozen dirty material helper. The revision is
`V01_R12_DIRTY_KIDNEY_COHERENT_WINDING_R02_FAN_ENTRY`.

1. **Resolve source identity.** `_fan_entry_permutation` obtains current native
   records from the existing complete source binding. It requires the two exact
   witnessed source cycles, adjacent current native records, selected membership,
   the exact six incident source faces, their single identical supplied normal,
   smooth flags, one material index and the witnessed zero-sharp state. It rejects
   changed import order that breaks the local adjacency or incidence proof.
2. **Move whole records.** `_reverse_subset` reverses exactly the same 2,418
   coherent negative-shell faces. `BMFaceSeq.sort` orders face records by the
   unique sorted source-vertex triple and the explicit two-entry permutation.
   Every other record remains in its original position. Both exchanged faces
   are selected; all 13,706 unselected records retain their positions and cycles.
3. **Restore exact targets.** Normal and UV lookup keys are
   `(sorted source triangle vertices, source vertex)`. Polygon-array index is
   never treated as source identity after the swap. The supplied normal values
   are copied exactly into the custom setter. Production still requires zero UV
   layers; the UV correspondence is explicitly implemented and stressed in a
   synthetic two-coordinate fixture, without adding production UV data.
4. **Compare in one identity space.** `_identity_view` maps observed post-native
   arrays/corners back to before-face identity. Material indices, references,
   smooth flags, UVs, face cycles and shell volume/edge tests use that view.
   Native normal metrics accept the explicit index map; baseline, selected-set
   and anomaly comparisons continue in the same identity namespace. Geometric
   positions and transforms are never remapped or changed.
5. **Persist the maps.** `face_record_permutation` contains full pre/post
   `raw_to_native` maps, the complete `before_to_after_native_index` permutation,
   little-endian int32 SHA-256 hashes, source triangles, the pivot, both reference
   edges and the exact changed-first-incidence list. The old material receipt and
   its source binding are explicitly labelled **before winding/permutation**.
   Its canonical JSON hash is recorded without modifying that receipt.
6. **Keep guards and failure evidence.** The all-corner `.008` guard, position
   `1e-6 m` limit, opposed-dot `-.25`, source hashes, counts, shell orientation,
   positive volume, material and transform guards remain. Sharp-edge equality is
   now an explicit protected attribute. A failed normal guard still emits the
   complete statistics and incident-fan diagnostics, including actual native
   indices before and after the swap. Nonfinite errors still fail; their evidence
   is encoded explicitly instead of being hidden by JSON serialization.

`complete_unique_source_triangle_binding` remains the verified **pre-winding**
binding, with an explicit phase. It does not pretend the deliberately reversed
negative triangles retain their original source orientation. The separate
`post_source_triangle_binding` proves full source membership and the selected
reversal/other-cycle contract after the permutation.

## Save/reopen hook for root

The helper adds a read-only public API:

```python
verify_dirty_kidney_winding_persistence(vehicle)
```

Call it immediately after construction if useful, then **again after actual
save/reopen** with the reopened root/object handles. The root carries
`dirty_kidney_winding_r12_json`. If the original Python vehicle wrapper no longer
exists after reopening, reconstruct a wrapper containing that root and the
reopened vehicle's objects. The verifier requires exactly one mesh with the
locked `sourcePart`; do not pass objects from several vehicle instances.

The construction receipt stores `post_native_fingerprint`: ordered triangles,
corner identity and float32 normal hashes, positions, material names/indices and
object slots, smooth flags, UVs, sharp edges, normal-attribute schema, transform
and visibility. The verifier also recomputes complete source→native membership
and compares the persisted post map/hash. Exact final normal bytes transfer the
already measured `.008` bound through the save/reopen check; no shader or normal
setter runs during verification. A changed fingerprint raises an error.

The builder deliberately records `save_reopen_verified_by_this_construction=False`.
Only the caller that actually reopened the file may attach a separate successful
verification receipt. Re-entry into the same revision is idempotent only after
this live fingerprint check; a stale root property cannot silently skip it.

No environment, shared source-binding or native driver is edited here. Root
must integrate the optional verifier call into its targeted native audit. Existing
construction guards remain compatible, but root should additionally require:

- Exactly two `swapped_source_faces`, with the witnessed source triangle keys.
- `changed_first_incidence_source_vertices == [11642]` and unchanged `.008`.
- Equal expected/actual post-map hashes; explicit pre-material binding phase.
- All 48,372 source-bound corners finite and within the same normal limit.
- Zero sharp edges, exact source positions and preserved complete shell checks.
- A successful **separate actual save/reopen** persistence receipt.

## Pure verification performed

`audit_t1_face_record_candidate.py` reads the exact locked GLB and actual T1
diagnostic. It compares protected algorithms with the hash-locked T1 module,
using a supplied baseline path or that pinned git commit if the local baseline
file is unavailable. It performs no Blender import or native operation.

Two complete-mesh cases use alternate cyclic loop starts. One also rotates the
native face array by 100 records, so the resolved pair becomes9143/9144: the same
source identities still work without an unchecked native-index assumption.
Each case verifies all 48,372 corner targets and synthetic UV values, all face
attributes, all 20 closed shell volumes/edges and all 13,706 unselected records.

Invalid sharp flags, a changed target normal, a flat fan face, different fan
material, a missing selected record, nonadjacent records and an incorrect actual
post-order are rejected. A replay of the six actual failing T1 vectors confirms
the failure report identifies both swapped faces in the proper before/after
native namespaces. A pure observation fixture checks the persistence API and
confirms changed normal bytes are rejected; this is **not** a native reopen test.
Clean/repair/bare-metal/absent states remain exact early no-ops.

Reproduce with:

```bash
python car_references/qa/dirty_winding_r12/audit_t1_face_record_candidate.py \
  --diagnostic /path/to/F000195_normal_failure.json \
  --output /path/to/T1_FACE_RECORD_CANDIDATE_PROOF.json
```

Syntax compilation also completed. The proposed first native gate is F195 only.
If it succeeds and survives reopening, retain the existing appearance canaries
195/210/226; construction success remains separate from visual or motion quality.
