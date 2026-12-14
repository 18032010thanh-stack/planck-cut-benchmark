# R12T dirty kidney winding: native normal failure research

**Status: read-only diagnosis; cause unconfirmed pending the instrumented F195 native record.**

The existing `.008` vector-error guard remains the acceptance limit. No production
source, tolerance, face selection, material, normal, or camera is changed by this
research. No Blender process or render was run locally. U camera/phone/FX remains
frozen. The next evidence is the already planned, one-frame, build-only native
diagnostic; this note does not request another render.

The strongest additional mechanism found in Blender 4.3.2 is **an azimuth snapping
branch in the custom-normal encoder**, beyond ordinary signed-short rounding.
It can exceed `.008` in a valid, well-conditioned normal space. That establishes
a concrete hypothesis and a diagnostic, **not the cause of the T failure**.

## 1. What the failed native run establishes

Evidence: run `49190226146`, attempt 1, commit
`6d8041965f586ec9c5ceda1cf4f99d1b8d0a5356`, Blender 4.3.2, request
`v01_r12t_native_dirty_material_winding_and_lookout_sky`, plan
`3cee42533550336f256bb2be157cd171236188a2b1b07d08c49ca771cd82b564`.

The summary is
`evidence/r12t_native/car-native-audit-49190226146-1/car_native_audit/receipts/native_audit_summary.json`,
SHA-256 `f95a1d62fc7c7e8cd9f9813415cd709d2047e21b5879317b2dba93f1078b9239`.
Frames 195, 210, and 226 fail with the supplied corner-normal correspondence
exception. The summary contains **no measured maximum, corner identity, or error
distribution**. Its other `name 'C' is not defined` failures are a separate
lookout-sky integration problem. It records zero beauty and auxiliary renders;
no visual or motion acceptance follows from it.

In the T helper, the failing comparison follows guards for positions, material
bindings, smooth flags, UV correspondence, custom-normal-layer presence,
transforms/visibility, face cycles, and corner-key identity. Reaching this guard
therefore reduces the likelihood of a gross vertex/polygon remap. It does not
prove preservation of edge-sharp flags, smooth-fan membership, or each fan's
normal-space basis.

The locked source is `assets/road-bmw-m3-e46.glb`, SHA-256
`8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.
The target is Object_22, source part
`Object_22/front-bumper-grill_9/GLTF_SceneRootNode/root/Sketchfab_model`.
There are 16,128 raw source faces and 16,124 native faces after the separately
verified removal of four remote opposite duplicates. The helper reverses
2,418 faces in ten complete negative-X kidney-bar components and protects the
other 13,706 native faces. Its normal setter nevertheless receives all 48,372
native corners.

## 2. Exact code path and the caliper comparison

`dirty_kidney_winding_refinement._reverse_subset()` saves normals by
`(native polygon index, original source vertex index)`, reverses selected faces
with BMesh, maps those saved directions into the resulting loop order, and
calls `mesh.normals_split_custom_set(restored)` on the entire mesh. Restoring
by raw loop index would be incorrect; the current vertex-bound corner key is
the appropriate identity, subject to its existing face/cycle guards.

The preceding `vehicle._deform_dirty_attachments()` already moves these
attachments using the established panel field. It transports normals by the
inverse transpose of the local deformation Jacobian, normalizes the result,
and calls the whole-mesh custom-normal setter. Thus the winding target is
the **native, already deformed normal field immediately before reversal**.
Replacing it with raw GLB normals would discard the authorized deformation.
The winding operation is also an additional encoding cycle relative to that
dirty-state field.

The clean caliper helper uses the same BMesh/corner-identity restoration
pattern, but reverses a whole dedicated mirrored caliper mesh. Its successful
native evidence does not establish a uniform bound for the larger, already
deformed grille mesh.

Actual caliper evidence was read directly from
`evidence/r12q/car-native-audit-49183610535-1/car_native_audit/receipts/native_F000036.json`,
SHA-256 `e527025db6ac0f36f22600386209edfec8d0a948dde54291e9ed27971bd498e5`,
commit `6682b411b5e07eb15c18cf05691506623e4081b4`, run `49183610535`.

| Caliper | Whole shell reversed | Native before-to-after maximum vector error |
| --- | --- | ---: |
| Object_98, front left | No | 0 |
| Object_116, front right | Yes | 0.0004606352300570041 |
| Object_219, rear left | No | 0 |
| Object_236, rear right | Yes | 0.000619022091022616 |

The receipt verifies construction guards, not appearance. The `.007571627`
value in the caliper helper's explanatory comment refers to earlier **wheel**
receipts, not these caliper measurements. Neither value is an API guarantee or
a derivation of a general custom-normal codec error bound.

Project precedent also exists in
`qa/V01_PORTRAIT_LOOKOUT_NORMAL_RECOVERY_R02.json`: an earlier phone operation
failed its protected, unselected-corner normal guard after a whole-mesh normal
write. Its successful solution avoided that writer for a positive similarity
transform. This is useful evidence that the API can affect protected corners;
it is not proof of the same internal cause here. A face-winding reversal changes
the normal basis and cannot automatically reuse that no-writer solution.

## 3. Blender 4.3.2 mechanisms that matter

All implementation references below are the pinned `v4.3.2` primary sources
listed in section 8. The statement “custom normal setter” does not describe a
simple independent float assignment to each corner.

### 3.1 It clears and reconstructs the whole encoded field

`mesh_set_custom_normals()` clears or allocates the `CD_CUSTOMLOOPNORMAL`
signed-short-pair array. `BKE_mesh_set_custom_normals()` normalizes input vectors
before invoking the reconstruction. `mesh_normals_corner_custom_set()` builds
normal spaces/fans, can add sharp edges where supplied directions differ, builds
the spaces again, and averages supplied directions within each remaining fan
before encoding one short pair for that fan. It never removes existing sharp
edges. The arithmetic fan average is not explicitly normalized immediately
before the encoding call. [B1, B6]

Consequences to test, rather than assume:

- An unselected corner can be re-encoded even though its position and supplied
  direction were preserved by the Python code.
- Equal polygon smooth flags do not establish equal edge-sharp flags or fans.
- Sharing a vertex does not mean two corners belong to the same fan. A fan must
  follow consistently oriented manifold adjacency through non-sharp edges.
- The same `.9999` dot threshold appears in several operations with different
  meanings; a change must be attributed to the specific branch that executed.

### 3.2 Encoder azimuth snapping can exceed the current guard

In `corner_space_custom_normal_to_data()`, the input is projected into the
plane perpendicular to the automatic fan normal. Its normalized projection
has `cos_beta = dot(vec_ref, projected_input)`. If `cos_beta >= .9999`, Blender
stores **beta equal to zero**, instead of encoding the actual small azimuth.
This is distinct from rounding a 16-bit number. [B1, encoder around lines
558–603]

For a unit normal at polar angle alpha, the error due only to this snap is

`error = 2 * abs(sin(alpha)) * abs(sin(beta / 2))`.

The branch covers azimuths up to `acos(.9999) = 0.8102914371 degrees`.
At alpha = 90 degrees, its limiting vector displacement is about `.0141421`.
The project guard `.008` corresponds to `0.4583674584 degrees` between unit
vectors. Therefore **a `.008` violation is possible in this branch even with
correct corner binding, unchanged sharp edges, and a valid orthonormal basis**.
This mathematical possibility does not establish that a T corner entered it.

A pure float32 fixture used `vec_lnor=(0,0,1)`, `vec_ref=(1,0,0)`,
`vec_ortho=(0,1,0)`, and `ref_alpha=ref_beta=pi/2`. Input normals were
`(cos(beta),sin(beta),0)`. The source's signed-short rounding and the polynomial
from `safe_acos_approx()` were reproduced; no mesh or Blender process was used.
NumPy float32 evaluation is not claimed bit-identical to Blender's compiled
SIMD implementation.

| Input beta, radians | `cos_beta`, float32 | Encoded short pair | Vector error | Beta snapped |
| ---: | ---: | --- | ---: | --- |
| .005 | .9999875426 | (32767, 0) | .0049999952 | Yes |
| .008 | .9999679923 | (32767, 0) | .0079999790 | Yes |
| .010 | .9999499917 | (32767, 0) | .0099999579 | Yes |
| .014 | .9999020100 | (32767, 0) | .0139998859 | Yes |
| .0142 | .9998992085 | (32767, 296) | .0000102444 | No |

The threshold discontinuity is the useful diagnostic signature. Once actual
top-corner data arrives, reconstruct the **post-reversal** fan basis from its
actual topology/order/sharp flags, compute this projected azimuth, and check
whether the observed output follows the zero-beta meridian. Merely finding an
error below `.0142` is not sufficient. A changed reference edge after reversal
could move the same supplied direction into or out of this branch.

The fixture is reproducible without copying Blender source: use the space and
unit input above; for each beta with `cos(beta) >= .9999`, the branch emits
`(1,0,0)` up to float32 polar-angle residual, and the analytic error is
`2*sin(abs(beta)/2)`. The non-snapped row additionally exercises the pinned
encoder's ordinary rounding. Private numeric output is
`analysis/dirty_normal_research_r12/PURE_BETA_DEADBAND_COUNTEREXAMPLE.json`.

### 3.3 Ordinary rounding is a separate, smaller conditional effect

The codec stores signed angular factors with denominator 32,767. Holding a
well-conditioned basis fixed, avoiding all snap/fallback branches and fan
changes, a conservative sum of two angular half-step errors is approximately
`2*pi/32767 = .00019175345 radians = .01098666 degrees`. The approximate-acos
routine documents a maximum scalar angular error of `4.51803e-5` radians.
These figures describe components of the algorithm; **they do not bound the
full setter**, its dead bands, averaging, reference-basis changes, or invalid
spaces. [B1, B7]

Large or localized errors therefore must not be dismissed as generic
“16-bit quantization.” In particular, increasing the current tolerance because
the encoder has a wider possible dead band would change the acceptance contract
without preserving the requested field.

### 3.4 BMesh reversal, sharp flags, and flat faces

`reverse_faces` calls `BM_face_normal_flip_ex()`, which reverses the loop/radial
structure and negates the geometric face normal. It does not solve for the old
object-space shading direction in the new custom-normal basis. Raw loop
indices are not stable. Mesh/BMesh conversion maps named `sharp_edge` and
`sharp_face` attributes to inverse `BM_ELEM_SMOOTH` flags and back; edge array
indices may change. Compare sharpness by unordered original vertex endpoints.
[B2–B5]

`Mesh::normals_domain()` returns the Corner domain when the custom-normal layer
exists, before its all-flat/all-sharp shortcuts. Even a single-corner fan can
decode a custom normal. **`use_smooth=False` alone does not prove that supplied
normals are ignored.** RNA `MeshEdge.use_edge_sharp` reads the named boolean
`sharp_edge` attribute, defaulting to false when absent; `MeshPolygon.use_smooth`
is the inverse of `sharp_face`. [B1, B8]

Normal-space construction rejects reference edges almost aligned with the
automatic fan normal, using `abs(dot) >= .9999`. The invalid-space path and
zero encoded alpha can fall back to the space's stored automatic normal.
Because the early invalid-space return precedes ordinary basis initialization,
record vector lengths and finiteness as well as angles; do not assume every
fallback is a valid unit face normal. A zero summed fan normal also has its own
fallback. Layer presence alone proves neither a valid space nor valid encoded
directions. [B1]

## 4. Pure geometry constraints already checked

These are source/algorithm measurements, **not native T readbacks**. The exact
locked GLB was parsed with the helper's source contract, mapped through the
existing `_dirty_attachment_position(..., 'kidney_grille')` field extracted as
pure Python, and tested for areas/edge lengths. Blender smoothing and sharp
state are deliberately absent from this calculation.

The 2,418 selected faces share **zero source vertex IDs** with unselected
components. The selected set comprises complete disconnected bars. Thus there
is no evidence for a smooth fan crossing the selected/unselected boundary; the
mere fact that they share one Blender mesh datablock does not create such a fan.
Reversal of a whole consistently oriented component also preserves its internal
adjacency coherence. It can still change its normal-space basis.

| Geometry after the pure dirty field | Negative-X selected bars | Positive-X bars |
| --- | ---: | ---: |
| Faces | 2,418 | 2,458 |
| Exactly zero-area triangles | 0 | 0 |
| Minimum triangle area, square metres | 1.3268038609e-7 | 1.1020975094e-7 |
| Minimum edge length, metres | .0002593150152 | .0002086174542 |
| Maximum longest-edge-squared / twice-area | 521.3582537 | 730.5877316 |
| Raw source face at that maximum | 9980 | 6710 |
| Its source vertices | 12013, 12070, 12008 | 10262, 10344, 10306 |

Source normal lengths span `.9999999588` to `1.0000000414`. These checks rule
out zero-length authored normals and exact zero-area input triangles for the
examined bars. Slender triangles remain; a fan's accumulated normal or edge
projection can be ill-conditioned despite positive triangle area. Remote
unselected geometry was not certified by this bar-only measurement.

Private numeric input/output:
`analysis/dirty_normal_research_r12/PURE_BAR_CONDITIONING.json`, SHA-256
`de5f15027940c8dceea94e4a67d202bd4702be1a010a2527cb7291a21caa0435`.

## 5. Read the planned F195 diagnostic in this order

The instrumentation now prepared by `audit_handoff` observes (A) before BMesh,
(B) after BMesh/update but before the setter, and (C) after the unchanged setter.
It records all above-limit corner identities, role/smooth distributions, the
top 20 detailed rows, incident vertex corners, and sharp maps at all three
stages. See `DIRTY_KIDNEY_NORMAL_FAILURE_INSTRUMENTATION.md`. This first record
is sufficient to select the next investigation; do not add more jobs before
reading it.

| Hypothesis | Discriminating evidence | What would not establish it |
| --- | --- | --- |
| Encoder beta snap | Actual post-reversal fan basis puts restored direction inside `cos_beta >= .9999`; decoded output matches the zero-beta meridian and predicted error | An error of roughly .01 by itself |
| Global setter drift on unselected geometry | Above-limit keys are in positive-X or remote untouched components; A/B and B/C transitions identify when they changed | Preserved positions or material indices |
| Fan/sharp changes | Edge endpoint-key maps change at A→B or B→C; reconstructed fan membership changes and explains a merged/averaged direction | Equal `use_smooth`, or all incident corners merely sharing one vertex |
| Wrong corner binding | Top row's restored target corresponds to another source corner; polygon/source-vertex/cycle mapping actually differs | Changed loop array index alone |
| Flat/single-fan fallback or invalid basis | Actual output direction/length matches the automatic/fallback path; reference-edge alignment or invalid space is reproduced | A flat polygon or `has_custom_normals=True` alone |
| Fan averaging | Correctly reconstructed fan contains differing supplied targets; its averaged direction/encoding explains each affected corner | Averages over unrelated corners incident to the same vertex |
| Skinny/degenerate native basis | Native area, face normal sums, and reference-edge dot products correlate with failures; source-exact float32 reproduction confirms the unstable step | Slender source triangles alone |
| Plain short rounding / acos approximation | Valid fixed basis and no other branch, with a reproduced small error matching the actual direction | Calling all residuals quantization |

A large A→B normal change on selected faces is expected when encoded custom
data is interpreted after reversing geometry; that intermediate stage is not a
finished repair. The meaningful acceptance comparison remains A→C. Conversely,
an A→B change on an unselected, topology-identical component warrants examination
of conversion, normal caches, and sharp-state preservation before blaming the
final encoder.

The raw source normal included in a top row is provenance, not the post-damage
target. Inspect its native before vector as the restoration target. Check
nonfinite/zero vectors before converting distances to angles. A true native
`CornerNormalSpace` and encoded `short2` are internal C++ data; this note does
not claim they are directly exposed through Python `Mesh.attributes`. First
use the existing topology/normal/edge records to reconstruct the needed basis;
request additional instrumentation only if those records leave a specific
ambiguity.

## 6. Conditional controls and repair tradeoffs

If the three-stage F195 data cannot separate conversion from writer behavior,
use throwaway mesh copies in a later authorized **build-only** diagnostic:

1. Setter-only, no BMesh or reversal: tests writer idempotence on the actual
   dirty native field.
2. BMesh round-trip without reversal and without a setter: tests conversion and
   sharp/custom-data preservation.
3. Only if needed, BMesh round-trip plus setter without reversal: separates
   basis/order effects from orientation reversal.

Each control must preserve the original mesh and production scene. None is
currently dispatched by this note. The existing `.008` failure must continue
to stop the production path.

Repair choices depend on the measured mechanism:

- A proven corner-binding error requires correction of that mapping, retaining
  source vertex/cycle guards and the supplied deformed field.
- Proven conversion loss of an existing sharp flag requires preserving its
  vertex-pair binding. Adding/removing arbitrary sharp edges or smoothing every
  face is not an equivalent repair.
- A proven global-write disturbance could justify isolating complete selected
  components so the protected original field is not rewritten. This changes
  object/datablock topology and needs explicit material, transform, provenance,
  interaction, and source-membership proofs; it is not a free implementation
  substitution.
- A proven encoder dead band or invalid-space issue requires a targeted method
  that preserves the desired output field and existing shading boundaries.
  Do not perturb all target normals, rotate the whole object to chase a codec
  branch, copy old short pairs into a changed basis, or raise `.008`.
- A direct custom-normal-data implementation would depend on Blender's internal
  representation and normal-space construction. It carries greater maintenance
  and reopening risk than the current public API. It should only be considered
  after a native, corner-specific reproduction establishes why it is necessary.

The nine pre-existing small normal/geometry disagreement faces documented by
the shell audit do not justify selectively reversing isolated triangles. The
component-coherent winding proof must remain intact.

## 7. Scope and current identities

This note is the only repository artifact written by this task. The source
reviewed during completion already contains the separate instrumentation:

| File | SHA-256 |
| --- | --- |
| `video01/dirty_kidney_winding_refinement.py`, instrumentation revision | `ac019219990d7b743bbcda69e53a346f367670cd6d257141c68b0997e2f63230` |
| Same helper at failed T, as pinned by instrumentation audit | `71583db84d139bce46f1807222db80d9f8af58d6af5d678856a3dd7a3414b5d2` |
| `video01/caliper_normal_refinement.py` | `53dae53749d2763c04a3a046c48262ba06a5f1ad2f2e634ef2f22b5f30a2a078` |

No geometry, source normal, threshold, scene lighting, U interface, asset
manifest, workflow, or render request was changed. There is no native/visual
pass from this research and no identified T cause until the actual diagnostic
supports one.

## 8. Primary-source provenance

All URLs pin Blender **v4.3.2**. Full source files were read through the connected
GitHub file API; their caches remain private research inputs, not new project
dependencies. Function names are preferable to mutable line numbers.

| ID | Primary source | Relevant implementation | Cached source SHA-256 |
| --- | --- | --- | --- |
| B1 | [mesh_normals.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc) | `Mesh::normals_domain`, `corner_fan_space_define`, encoder/decoder, fan construction, whole-field setter | `0c4685e397a675b0ee453b20f800f9601ac6f5aa4afda0c5176811730052d4c9` |
| B2 | [bmo_utils.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/bmesh/operators/bmo_utils.cc) | `bmo_reverse_faces_exec` | `a8200aef8d962ad4f90ec6fbccbe4a5f53c7ac45de0837c39d7e3b8ba3517a7a` |
| B3 | [bmesh_polygon.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/bmesh/intern/bmesh_polygon.cc) | `BM_face_normal_flip_ex` | `e2b4d1fe3e97fa227b3b7e72add3c19ad17210a17a0bd6647d195eb20889c208` |
| B4 | [bmesh_core.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/bmesh/intern/bmesh_core.cc) | `bmesh_kernel_loop_reverse` | `d1bce686ba020628d4d25733f7ab1562545ecae8d28f6835baf1b29aac2999e0` |
| B5 | [bmesh_mesh_convert.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/bmesh/intern/bmesh_mesh_convert.cc) | Mesh/BMesh sharp flags, custom data, face/edge/loop enumeration | `b1fe84f06a3ac90ed3a6d494a1d1c7eb1439d56d9308c9e1fb1b5ba5a201c0d6` |
| B6 | [rna_mesh_api.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_mesh_api.cc) | `rna_Mesh_normals_split_custom_set`, complete corner-array length guard | `1f17352b998b9c35f33ecd388ec65100d7f286f1597a9b83e7fc9a1cc7a02add` |
| B7 | [BLI_math_base.hh](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenlib/BLI_math_base.hh) | `safe_acos_approx` | `a7b3ecf26f1ee88c53a5e01f3d5bcf53bc983c99453dd42c22c66981b3c46f39` |
| B8 | [rna_mesh.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_mesh.cc) | RNA `use_edge_sharp`, `use_smooth` attribute access | `995d5ef8b1b2b6d2802a44fbbab4596d6396af24f0ee7da2cabef9d2d5f74986` |

The B8 Git blob is `9e62912acba6f01c4238851ef51e1b5136530f13`, separately
shared with the instrumentation owner. Other cache files are under
`analysis/dirty_normal_research_r12`; B1 reuses the existing
`/workspace/scratch/3b41a2ea166a/research/video1/portrait_lookout_refinement/blender_4_3_2_mesh_normals.cc`.
