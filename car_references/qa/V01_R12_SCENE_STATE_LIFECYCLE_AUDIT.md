# R12 Scene custom-property lifecycle correction

**Status: source correction and pure static/mapping proof complete; native retry pending.**
This is a construction-state correction. It is not a visual, motion, camera,
phone, currency, lighting, or environment acceptance.

## Observed failure and causal chain

The GitHub Blender 4.3.2 construction audit at commit
`2bdba962b6d4a4cebf8ea3bae96b6f06f2c6823f`, run `49180468859`, attempt 1,
built frames 52, 300, and 356 successfully. It then failed at 383 and 387 with
`Replace the old S17/S18 phone builder; do not stack auxiliary captures`.
Frame 390 failed with `Physical photo phone must be absent after387`.
The retained evidence is `qa/native_r12o/native_audit_summary.json`; exact
summary and source hashes are in the companion audit JSON.

`common.clear_scene` deletes the prior frame's objects, clears its compositor,
and resets relevant render settings. It reuses the same Blender Scene ID.
Deleting objects does **not** remove that Scene ID's custom properties.
After frame 356, these still described the now-deleted phone capture:

- `auxiliary_camera`
- `auxiliary_image`
- `auxiliary_exclude_prefixes`

At frame 383, `_prepare_retained_capture` correctly refused a second auxiliary
capture. The objects had been rebuilt, but the custom-property state was stale.
Frame 387 encountered the same state left from 356 and the failed 383 build.
At 390, the physical phone was absent from the new objects, yet the stale
`auxiliary_camera` string still made the audit's absence guard fail.

Deleting only those three keys would leave a second causal defect:
`photo_phone_currency_layering_json`, written at 383, would make the 387
layering helper correctly reject a second application. Other frame-local
state was similarly vulnerable: lookout context/sun bundle guards, garage
support guards, old money/title masks, mall finishing recipes, transition
overrides, and stale lighting diagnostics. Their ownership is enumerated in
the source registry instead of weakening any producer guard.

## Production-loop distinction

The current `infra/render_job.py` embedded Blender driver calls
`bpy.ops.wm.read_factory_settings(use_empty=True)` inside `build_native_scene`
**before every** `module.build_scene` call. Both normal frames and separately
built transition components use that entry point. This production path already
isolates Scene IDs. R12O provides no evidence that an existing production PNG
failed because of this custom-property leak.

`infra/native_structure_audit.py` calls `build_scene` repeatedly in one process
without a factory reset. That legitimate use exposed an incomplete
`frame_independent` builder contract. The correction belongs at the scene
builder's frame boundary, not in the audit and not in the phone guard.

## Scoped implementation

The only production change is in `video01/environment.py`:

1. An explicit ownership set contains 92 Scene custom-property keys written
   by current V01 modules and the render wrapper.
2. `_reset_frame_owned_scene_state(scene)` deletes only those properties.
3. One call runs immediately after `common.clear_scene`, before current-frame
   metadata or any scene/phone/refinement construction.

The two common provenance flags, `production_stage` and
`no_reference_pixels_in_materials`, have just been written by
`common.clear_scene` and remain untouched. Unknown caller custom properties
also remain untouched. Existing render receipt/auxiliary SHA fields are owned
by their previous frame and are discarded; the render driver supplies fresh
provenance after the new frame is built.

The reset never runs inside `_prepare_retained_capture` or a refinement. A
second capture producer or a second paper-layer transform **within the same
frame still fails**. A new frame also clears properties left by a partially
failed preceding build. The reset does not read or write camera, mesh,
material, light, world, object, pose, RNA render settings, or exposure data.

`photo_phone_refinement.py`, `photo_phone_transition_layers.py`,
`physical_phone.py`, and `common.py` are byte-identical to R12O. No infra,
currency geometry, AOV, or cloud file was changed by this correction.

## Pure verification completed

Run:

```bash
python car_references/qa/audit_v01_scene_state_lifecycle.py
```

The script imports no Blender or project production module. It extracts the
actual reset and original guard statements by AST and executes them only
against ordinary Python mappings. Its checks establish:

- All 94 currently assigned Scene custom-property keys are accounted for:
  92 frame-owned reset keys and the two freshly assigned common flags. A new
  unregistered or dynamic assignment fails the coverage check.
- Removing the new ownership constant, helper, and single entry call produces
  an AST identical to the R12O environment module. All scene-building formulas
  and control flow outside this boundary remain unchanged.
- The actual auxiliary and layering guards reject repeated producers in a
  current frame after the first valid producer has set its keys.
- The sequence `52,300,356,383,387,390,69,356,383,390` resets previous-frame
  capture, layering, and diagnostics correctly in mapping replay.
- A deliberately partial failed build clears on the next entry.
- Reset is idempotent and preserves unrelated caller metadata by identity.
- The production factory-reset order and audit's repeated direct-build
  behavior are present in the inspected source.

The complete writer inventory, source/evidence hashes, and per-frame mapping
replay are in `V01_R12_SCENE_STATE_LIFECYCLE_AUDIT.json`. These checks do not
pretend to evaluate Blender ID properties, native object counts, phone
surface bindings, or currency geometry.

## Remaining native gate

On GitHub Actions, build `356 → 383 → 387 → 390` in the **same Blender process**
with the normal strict guards. Verify one current-frame capture at 356/383/387,
one layering application at 383/387, and no phone/capture at 390. Verify the
existing native interaction and two-paper guards then execute. The successful
R12O front/normal and S16 construction evidence remains retained; no previous
visual or motion result is replaced by this metadata correction.

No Blender was executed locally. No render was requested by this subtask.
Native build, save/reopen, same-frame visual comparison, and real-time motion
remain separate gates.
