# R12 dirty kidney winding — bounded native candidate

## Active integration contract

This implementation supersedes the earlier read-only recommendation to wait
for a separate material-only image. Root authorized the two source-supported
corrections together before dispatch T. The required initial canaries are
**F195, F210 and F226**; the garage view remains mandatory.

Call in this order, on the same dirty vehicle:

```python
refine_dirty_paint(vehicle)
refine_dirty_state_materials(vehicle)
refine_dirty_kidney_winding(vehicle)
```

The new API is in `video01/dirty_kidney_winding_refinement.py`. It records
`vehicle['diagnostics']['dirty_kidney_winding_r12']` separately from the
material receipt. Clean, repair, bare-metal and absent-state calls return
before any source read, native import or mutation. An existing matching
revision returns its prior receipt rather than reversing the shells twice.

**Native BMesh/API and visual validation are still pending.** No Blender was
executed locally and no new render is represented as a pass.

## Source identity versus validated native identity

The licensed GLB contains19984vertices and16128raw triangles in Object22.
Blender4.3.2 `Mesh.validate()` removes four opposite duplicate remote-trim
polygons, leaving **16124native triangles and48372loops**. The four raw source
pairs are15278/15279,15294/15295,15396/15397 and15996/15997. They are outside
all twenty bars and outside the selected optical materials.

The material helper was corrected under a controlled thaw before dispatch.
`dirty_source_binding.py` now verifies complete unique source membership and
the original cyclic orientation allowed for each vertex identity. It maps
raw source triangle IDs to actual native polygon IDs. Exact counts remain
mandatory. The mapping accepts either source duplicate survivor and arbitrary
native polygon ordering; it does not accept lost faces, duplicate native
faces or reversed source-unique triangles. The same contract covers all eight
optic meshes and the source body.

The winding helper uses that same complete binding before selecting its
native faces. Thus the actual scope is **2418native triangles in ten−X closed
bar shells**, with **13706other native triangles preserved**. The earlier
read-only source audit's13710figure describes raw source triangles, not the
validated native mesh; it is not used by the implementation.

## Why whole shells are reversed

The source audit established twenty closed coherent genus-zero shells with
no boundary/nonmanifold/inconsistent edges. All ten+X volumes are positive;
all ten−X volumes are negative. Supplied normals point outwards on both the
front and back of the−X bars while their geometric face normals point inwards.
This is not an intentional two-sided open surface. The current dirty affine
attachment map has determinant1 and retains the orientation error.

The helper reuses the native-verified caliper method: BMesh `reverse_faces`
selects the complete proven shells, then supplied corner normals are restored
by **(original native polygon index, source vertex index)**. The same keying
supports UV correspondence; this specific locked source primitive has no UV
attribute and requires that schema to remain unchanged.

Flipping only faces below the opposed-normal threshold would break sixty
shared edges. The selected shells therefore include their nearly tangent
corner faces as well. No smoothing field or substitute normals are generated.

## Runtime preservation and limits

Before mutation the helper requires:

- Exact source GLB SHA, object identity and raw2418-face selection hash.
- Exact validated native19984/16124/48372counts and complete source binding.
- A preceding material receipt with revision`V01_R12_DIRTY_MATERIALS_R02_BINDING`.
- Each selected bar's copied `kidney_bars` material, private mesh ownership,
  supplied custom normals and the original no-UV source schema.
- Current bar positions matching the existing `_dirty_attachment_position`
  function to1µm. This uses the existing car-local field, never camera pixels.
- Each native shell's closed/coherent topology, signed volume and supplied
  normal direction consistent with its source orientation.

After reversal it proves:

- Byte-identical vertex positions and unchanged material references,
  material indices, smooth flags, transforms and hide flags.
- Same polygon/source-vertex identity and the prescribed cyclic orientation:
  selected shells reverse; every unselected native face retains its cycle.
- Same corner identities, source-preserved UV mapping and bounded native
  custom-normal re-encoding. The vector limit remains0.008, inherited from
  the caliper method and its documented native quantization evidence.
- Unchanged edge incidence/coherence and positive volume with the original
  absolute magnitude for every bar shell.

The source hypothetical correction leaves nine local normal anomalies over
0.05415% of the total bar area. The helper does not flip isolated faces or
force that diagnostic count to zero. It records the actual native anomaly
faces/areas, predicts the corrected native list before normal re-encoding,
and derives each dot-diagnostic error bound from the measured normal change
and native geometric-normal recalculation. The diagnostic threshold remains
−0.25. There is no relaxed anomaly-count quota or arbitrary area allowance.

## Pure verification and remaining native gate

`audit_dirty_kidney_candidate.py` independently compares the production GLB
parser with the existing source parser, checks the exact2418-face selection
against the frozen closed-shell audit, and executes the existing pure dirty
attachment functions. It then simulates validated native topology in two
orders: first duplicate survivor, and last survivor with permuted polygons
and cyclic loop starts. In both cases the correct2418native faces are
selected,13706others remain exact, all twenty shell volumes/coherence are
preserved and all48372native corner identities survive reversal.

The test also verifies the active material R02 frozen payload hashes. That
material's parameters and scalar distributions remain unchanged by the
binding correction. The original R01 raw-index manifest is retained only
as an explicitly superseded pre-dispatch record.

Native195/210/226 must still establish BMesh polygon-index retention, actual
normal re-encoding and object-material-slot preservation, followed by direct
reference comparison. Hood/bumper gap asymmetry and missing lower-corner trim
remain separate geometry blockers. This helper changes neither their shape
nor any camera, light, exposure, chassis or actor-contact position.
