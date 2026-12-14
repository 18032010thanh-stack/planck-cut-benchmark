# V independent receipt review: construction and persistence verified

**The actual F195 construction guard and actual save/reopen succeeded with the
original `.008` normal limit.** This independent read-only audit verifies the
source/receipt mappings and artifact bytes. It does not claim an appearance,
motion or whole-environment pass, and it does not run Blender locally.

## Exact native result

| Item | Verified evidence |
| --- | --- |
| GitHub run / attempt | `49194462374` / `1` |
| Commit | `064b400bfd6acd8dbd4e21e1794c3c0df54df8a5` |
| Blender | `4.3.2` |
| Frame | 195, build-only; zero beauty and auxiliary renders |
| Winding helper SHA-256 | `9bfe6af56be32b64ea609e1ec47a9807d3b12bda19f4223989c7c55c0ad66d34` |
| Native receipt SHA-256 | `881ed621b0346325f6b5b76bb874fa86f1b435f6caa6af9b2566cd599497622a` |
| Maximum corner-normal vector error | **.004188361072478765**, limit **.008** |
| Source-attachment position error | **1.1911834052469317e-7 m**, limit **1e-6 m** |
| Sharp edges | **0**, unchanged |
| Reversal | Exactly10 negative shells /2,418 triangles |
| Preserved records | 13,706 unselected triangles and10 positive shells |
| Shells after operation | All20 closed, coherent, positive-volume; magnitude preserved |

The plan's hashes for the winding helper, scene-persistence bridge and native
driver match their files at the exact recorded git commit. The pinned driver
contains the actual save and reopen operations; reopening uses `load_ui=False`
and `use_scripts=False`. The downloaded22,031,122-byte archive was rehashed and
its CRCs rechecked. Every extracted member, including the saved scene, matches
both the archive bytes and its recorded hash.

## Independent full-map checks

The audit reads the locked GLB, all16,128 raw-source mappings and all16,124 native
record indices without printing those arrays. Both raw maps are complete; the
four known duplicate source triangles still map to their same unique native
identities. The native permutation is bijective, self-inverse and changes
exactly records9243/9244. The post raw map equals that permutation applied to
the pre raw map for every source triangle.

| Source triangle | Before native record | After native record |
| --- | --- | --- |
| 9243: `(11640,11641,11642)` | 9243 | 9244 |
| 9244: `(11643,11642,11644)` | 9244 | 9243 |

The complete-mesh first-incidence reconstruction finds only **vertex11642**
changes its first source triangle. All13,706 unselected records retain their
source identities at the same native positions. The48,372 reconstructed
post-corner identities reproduce the recorded corner-identity fingerprint.

Pre-map SHA-256:
`83a893b115cf5c59ed73742706a243144884e7ee58a4ac9eefa005428e6682de`

Post-map SHA-256:
`a69b6fc9f4a66b8e682405e6f79c7632522c301c908809b63386ce4908ad1f1c`

The preceding material receipt's canonical JSON hash and its original grille
binding match the winding receipt. Their phase is explicitly **before winding
and face-record permutation**. The later post-map is separate; no stale raw
polygon-index assumption is being silently reused.

## Actual saved-scene persistence

The native receipt records two identical successful verifier results, before
save and after actual reopen. Both require exact final position, face/corner,
float32-normal, material, smooth, UV, sharp-edge, transform and visibility
fingerprints, and the exact post source→native map. The original `.008` bound
is transferred by exact final corner-normal equality.

Saved scene:19,766,867 bytes.

SHA-256:
`46b45c840e4a7ea891e055276ae1e23d002220e1523ddcee98045bd408c64da5`

This audit independently verifies that saved file's bytes/hash. The mesh
measurements themselves remain attributed to the pinned GitHub Blender guards;
the audit does not open or reevaluate the `.blend` locally.

## Honest remaining limits

The successful receipt reports a **global** maximum normal error. It does not
publish separate success-stage errors for each of the six pivot corners, so the
pure model's predicted pivot error of roughly.000093 must not be relabelled as
an actual measured V value. The all-corner guard does establish that those
corners, along with the rest of the mesh, are within the unchanged limit.

Nine small authored opposed-normal faces remain, with area fraction
`.00054302676559`. Their actual native identities exactly match the predicted
source-preserving list; no near-threshold cases remain. The repair does not
force a zero-anomaly count by altering supplied normals or breaking shells.

Appearance canaries195/210/226 and normal-speed motion review remain necessary.
There are no rendered V pixels to review. No production source, Git state,
render request or scene was changed by this audit.

Reproduce with `audit_actual_v_native.py --artifact <downloaded-artifact-folder>`.
`ACTUAL_V_NATIVE_RECEIPT_REVIEW.json` contains compact hashes, measured values,
map checks and explicitly separated native/local-verification limits.
