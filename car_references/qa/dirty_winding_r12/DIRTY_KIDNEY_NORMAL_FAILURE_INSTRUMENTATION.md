# R12T normal guard — instrumentation only

The actual T construction audit failed dirty frames 195, 210 and 226 at the
existing `normal_error > .008` guard. The original exception did not contain
the measured maximum. No normal error magnitude or cause is inferred from
that exception. Frame 233 remains outside the dirty helper.

This update supersedes only the helper's instrumentation in the earlier
frozen winding manifest. It does **not** change the winding algorithm,
selected 2,418 triangles, protected 13,706 native faces, materials, source
binding, thresholds, or clean/repair early returns. The material package and
its frozen manifest are unchanged.

## Three native observation stages

1. Original imported/damaged mesh, before reversal.
2. Immediately after BMesh reversal and its existing `mesh.update()`, before
   `normals_split_custom_set`. The helper returns a private read-only snapshot.
3. After the unchanged custom-normal setter and existing mesh update.

Snapshots retain corner keys `(native polygon, original source vertex)`,
loop indices, geometric normals, polygon areas, smooth flags, material
indices, edge-sharp flags keyed by unordered endpoint IDs, and exposed
normal/sharp attribute metadata. They never write those fields.

When the original final normal guard fails, the helper records:

- Maximum, quantiles at 0/.50/.90/.95/.99/.999/1, and every corner key/error
  above the unchanged .008 threshold.
- Separate distributions for selected/unselected, smooth/flat, negative
  kidney shells, positive kidney shells and other grille components.
- The top 20 errors with before/BMesh/setter normal vectors, source authored
  normal, lengths, loop/corner mapping, raw source face membership, geometric
  normals/areas, smooth flags and material IDs/names.
- Adjacent face-edge sharp states in all three stages, complete changed-sharp
  edge keys for each transition, and incident vertex corner normals without
  assuming that all corners at a vertex form one smooth fan.
- Source/helper hashes, native frame/version/object/mesh, run and commit.

The source normal is labeled as the original authored local normal. It is
not silently promoted to a post-damage shading target. The native dataset
must determine whether BMesh, whole-mesh custom-normal re-encoding, sharp
edge changes or another effect accounts for the failure.

## Export and continuing failure

For the construction audit, the exact path is:

`car_native_audit/receipts/dirty_kidney_diagnostics/F000195_normal_failure.json`

For a production render, the `CAR_NATIVE_SCENE_DIR` parent is used so the
same diagnostic lives under the current output's `receipts` directory.
Writes use a temporary JSON followed by replacement. A short log line gives
maximum error, count, file and SHA. The original guard **still raises** after
successful export; if export itself fails, it still raises with the measured
maximum and export error. There is no pass-through, fallback repair or
relaxed threshold.

## Verification and remaining gate

`audit_normal_failure_instrumentation.py` compares the current AST against T
commit `6d8041965f586ec9c5ceda1cf4f99d1b8d0a5356`, helper SHA
`71583db84d139bce46f1807222db80d9f8af58d6af5d678856a3dd7a3414b5d2`.
Removing only the additive diagnostic fields/read snapshots/export restores
the original repair and guard AST exactly; all existing constants match.

A pure fixture uses all 48,372 uniquely bound native corner identities from
the locked GLB. It deliberately seeds one selected normal error, one positive
kidney error and different sharp-edge changes at the two stages, then checks
classification, exact keys, top ordering and stage separation. Those seeded
values are **not** measurements from Blender. Nonfinite counters and all
clean/repair early returns are also checked. No local Blender or BMesh runs.

Blender 4.3.2 primary RNA source confirms `MeshEdge.use_edge_sharp` reads the
`sharp_edge` boolean attribute (absent means false):
https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_mesh.cc
The pinned Git blob is `9e62912acba6f01c4238851ef51e1b5136530f13`; the
local source SHA is retained in the audit JSON.

**Next native scope: frame 195 only.** It is expected to stop at the same
unchanged guard and preserve useful diagnostics. No visual or material
acceptance, and no algorithm fix, is claimed by this update.
