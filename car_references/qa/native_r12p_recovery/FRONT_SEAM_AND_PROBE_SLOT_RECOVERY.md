# P181 / P290 independent construction recovery

**Status: scoped patches and pure regression proof complete; native Q retry
required at 181 and 290. No visual or motion pass.**

Evidence is GitHub run `49181784361`, attempt 1, commit
`0f3496150b9dc6b2373583ce7a4549d316720b63`, plan
`e2264dcefc5e6eca2219c17bbf19470483915386197b9238d8dfe2f94b8dd4aa`.
P300, P356, and P390 completed their independent native construction guards;
their receipts remain retained. This correction does not change environment,
infra, phone, cloud, paint, world, lighting, camera, or vehicle pose code.

## F181: source identity was incorrectly keyed by transformed coordinates

The original `_new_part` collected seam normals under
`round(root.inverse @ body.world @ vertex, 6)` coordinate tuples. It then
looked them up using the static serialized patch boundary coordinates. The
source guard had already verified the original source face IDs and positions,
and the evaluated-mesh guard preserved its native data. Nevertheless, the
subsequent 1 µm coordinate buckets could disagree after float matrix arithmetic.
F52's identity placement passed; the moving/rotated F181 placement failed at
the missing-key branch. The two stages were using different notions of
correspondence.

The correction establishes correspondence from **exact serialized source
face, source vertex, and triangle-corner identities**. The design contains
27 boundary vertices and 83 corresponding source-corner candidates. Every
serialized boundary position is exactly equal to its licensed GLB source
position; no distance fit, nearest-point search, rounding, or larger epsilon
is used. At runtime the native face's vertex at that corner must still match
the expected source vertex ID before its original snapshot corner normal is
read. The existing normal basis transform and face-direction choice remain.

The native source-coordinate limit stays **25 µm**. The native normal-encoding
limit stays **0.001**. The original body vertex/face IDs, protected triangle
5479, evaluated deletion masks, topology normal transfer, source mesh data,
and all generated component coordinates/faces/material keys are unchanged.

The pure proof compares every generated component array against P and finds
them byte-identical. At the F52 identity placement, the new candidate order
is exactly the previous candidate order, including coincident source vertices
with distinct corner normals. New receipt metadata records the exact binding
basis and hash:
`2c57a8a26db374c130df343ceec5dccdc725ad944a7f1e52a933bb2ffa52345e`.

A bounded sensitivity fixture shows why the old key was unsafe: one float32
ULP at the prior actual F181 translation magnitude is 0.953674 µm, below the
unchanged source guard, but loses all 27 old boundary lookup keys. This is a
numerical counterexample, **not** a claim that NumPy reproduces the precise
Blender matrix residual from P. The actual failed P key values were not
recorded. Identity-based correspondence removes this dependency entirely.

## F290: File Output slot RNA differs from new()'s return type

The Blender 4.3.2 primary RNA source confirms:

- `file_slots.new(name)` returns a `bNodeSocket`, exposed to Python as a
  `NodeSocket` (`NodeSocketColor` for this RGBA node).
- Iterating/indexing `file_slots` exposes that socket's storage as a
  `NodeOutputFileSlotFile`.
- `path`, `use_node_format`, and `save_as_render` belong to that storage RNA.

The previous code correctly used `file_slots[0]` for the first output, then
incorrectly treated each later `new()` return as the same type. This explains
why P290 reached the second sidecar before failing on `.path`.

The new `_output_file_slot` creates the input socket when required, checks
its exact append index and the parallel collection counts, then retrieves
`file_slots[index]`. It verifies the slot's RNA type, RGBA input type, and
path/format property round trip before linking to `inputs[index]`. Capture
receipts now include slot RNA, slot path, and input index. No pass, file name,
color format, compositor behavior, physics fingerprint, or cleanup rule was
changed.

The unmodified pinned primary source is retained at
`clean_paint_r12/recovery_p_primary/rna_nodetree.cc`, SHA
`d229ada23d43fda094dfe123aa315f6ec25203f82a968baaddc6fedb9f52bee9`.
Its original URL, version, license, and SHA are in that directory's source
index. The relevant functions are `rna_NodeOutputFile_slots_new`,
`rna_NodeOutputFile_slot_file_get`, and `rna_def_cmp_output_file_slots_api`.

## Verification completed

```bash
python car_references/qa/audit_v01_r12p_front_probe_recovery.py
python car_references/qa/clean_paint_r12/audit_native_component_probe_static.py \
  --blender-source-dir car_references/qa/clean_paint_r12/blender432_source \
  --output car_references/qa/native_r12p_recovery/PROBE_STATIC_API_SCHEMA_RECHECK.json
```

The first proof verifies exact GLB seam identities, preservation of P geometry
arrays and thresholds, rejection of altered design identities, the legacy
rounding counterexample, and allowed AST changes only. A strict primary-API
fixture reproduces the old `NodeSocketColor.path` error and verifies all 26
new slot/index/path mappings; malformed RNA/counts still fail. This fixture
does not impersonate native Blender execution.

The existing static probe audit again verifies 23 exact registered pass
sockets, 26 distinct EXR names, all eight header fixtures, no new render
operator, and no changed out-of-scope behavior. Native slot creation,
prepare/cancel cleanup, native normal encoding, actual EXR capture and full
pixel decode remain pending. Existing frozen reports describe their original
helper SHA; the recovery index supersedes only the two corrected files.

## Native retry contract

Use the same public APIs; no integration hook change is required. At F181,
first require the front source/evaluated preservation and seam-normal guards
to complete, then require probe prepare/cancel. At F290 require the same
probe prepare/cancel with all 26 storage RNA records and original scene
fingerprint restored. Keep the prior independent P construction receipts.
Successful construction still does not approve the bumper appearance or the
white-hood light/material result.
