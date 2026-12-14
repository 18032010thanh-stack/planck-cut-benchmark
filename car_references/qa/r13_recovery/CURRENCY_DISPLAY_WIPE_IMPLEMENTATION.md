# R13 display-white transition: implementation handoff

## Candidate and measured weights

The source edits displayed RGB behind the foreground currency and SOLD graphics. A constant scene-linear white mixture cannot implement that edit under AgX. The new finishing path uses these display weights:

| Source frame | White alpha | Source measurement |
|---|---:|---|
| 387 | 0.4945652147 | Root's F386/F387 fit, 67,151 stationary support pixels |
| 393 | 0.6602170248 | 306,719 stable cabin pixels, baseline F398 |
| 394 | 0.3308142293 | 234,348 stable cabin pixels, baseline F398 |
| 395 | 0 | Measured 0.0006749843; indistinguishable from zero within compression noise |

Cabin support first requires maximum RGB difference ≤2/255 between F397 and F398, excludes near-white plateaus and then retains pixels whose predicted white mixture matches within 2/255 in every channel. All source frames F393–398 were inspected at their exact 24 fps timestamps. These are edit-opacity measurements, not a measurement of scene similarity. The source reference SHA256 is `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.

Opaque F388–392 remains with the existing native field. F395 is explicitly declared clear: it creates no base side branch, no display-FX export and no RGB recomposite. Removing its old linear field is the intended change.

## Files and compatibility

The implementation owns `car_references/infra/currency_display_wipe.py` and the associated changes to `car_references/infra/render_job.py`. Root owns the matching builder hooks:

- `environment.py` calls `declare(scene, frame)` in the currency interval, removes linear fields at 387/393/394/395 and retains the opaque 388–392 field.
- `photo_phone_refinement.py` sets the phone's white mixture to zero.
- The frame reset list includes `currency_display_wipe_json` and `currency_display_wipe_native_branch_json`.

Those hooks, both new infrastructure modules and the generated Blender driver were parsed/compiled together. No Blender process or scene render ran locally. The currency geometry/material/optical modules and their original native verification module were not edited.

## Native rendering and finishing order

The original native FX capture still renders once into packed premultiplied scene-linear EXR, with the original note-only Cryptomatte. The existing main `AlphaOver`, `Reference fade`, Glare and Composite links remain intact. The old native capture, restore, packed-image and reopen guards still run.

After FX installation and before saving the native scene, the new module adds three links on a side branch: the same main Render Layers Combined output feeds a copy of the original Reference fade and Glare, then one display PNG File Output. The branch uses the same scene view. The complete original and added link set and compositor fingerprint are checked after any actual save/reopen and again after the main render.

After the single normal main render, its untouched PNG is retained as evidence. The exact packed FX image is exported using `Image.save_render` into display RGBA. This is an image conversion, not another render. The conversion verifies original packed bytes and decoded float pixels before/after, scene-state restoration and alpha coverage within one UINT8 quantization step. The pinned OCIO config SHA256 must remain `6a072a5e34fb520a35ee858b3b46271504ddd325fc112d2a78a8be75ea333f56`, using sRGB / AgX / Medium High Contrast, exposure 0 and gamma 1.

The final title-free RGB is evaluated from the retained inputs:

```text
white_base = round((1 - white_alpha) * native_base_display_RGB + white_alpha * 255)
finished = round(FX_alpha * native_FX_display_RGB + (1 - FX_alpha) * white_base)
```

The source FX is handled as a straight-alpha PNG after color conversion from the original premultiplied linear EXR. Only the base receives the white wash. The native title is treated separately: whiten its RGB by the same weight, retain every original alpha byte, then apply the existing note-only mask rule and existing FFmpeg title composition.

This path creates zero additional scene renders. Main-base glare comes from the copied main branch; FX display conversion uses its already isolated native capture and the scene view, without invoking compositor glare or a new render. The original combined native result is retained for review rather than overwritten as evidence.

## Strict provenance extension

The old `native_beauty_sha256` in the Cryptomatte proof remains the hash of the original native main PNG. It is never changed to the finished image hash. Title composition accepts the changed RGB only through an explicit module/version/frame/native-source/FX-EXR/display-FX/mask SHA chain. Normal frames retain the original unmodified-beauty requirement.

The outer artifact verifier retains all old currency checks and additionally verifies:

- Exact native base/main/display-FX files, dimensions and byte/pixel hashes.
- Native source plan, commit, run, frame, samples and pinned display config.
- Saved compositor branch and unchanged original FX composite identity.
- The finished RGB equation by recomputing pixels from retained inputs.
- The title RGB equation, original title identity and byte-exact unchanged alpha.
- Original note mask identity and explicit binding between native beauty and display-finished beauty.

Receipts label appearance and motion acceptance false. A successful render or numeric equation does not accept the source match.

## Verification completed

`verify_currency_display_wipe.py` checks all five PNG filters against independent Pillow decoding, exact white/FX equations, opaque FX remaining unwhitened, transparent FX revealing the correctly whitened base and exact title alpha preservation. Its synthetic receipt tests reject swapped frame, EXR, mask, native beauty and source commit, and corrupt PNG bytes. It compiles the generated driver and checks that the new module contains no render operator call.

Pinned OCIO fixtures reproduce the old F387 black-level mismatch: a scene-linear 0.60 mixture displays at approximately 0.733, while the measured edit requires 0.494565. The proof also includes gray, colored and bright samples across all four frames, showing why a single inverted linear value cannot replace the display operation.

All 17 pure checks passed. The synthetic tests explicitly do not constitute native Blender proof. On GitHub, inspect F387, F393, F394 and F395 at exact source timestamps, plus the short contiguous transition window. Pay particular attention to title wash, translucent currency edges, SOLD red and phone/cabin brightness. The native base branch and image-save conversion have not yet been executed on a runner for this revision.

## Primary API references

- [Blender Image API](https://docs.blender.org/api/current/bpy.types.Image.html): `save_render` saves with scene render settings.
- [Blender Image Operators API](https://docs.blender.org/api/current/bpy.ops.image.html): saving as render applies view and display transforms for display image formats.
- [Blender image alpha settings](https://docs.blender.org/manual/en/4.0/editors/image/image_settings.html): PNG uses straight alpha; rendered EXR commonly uses premultiplied alpha.

The runtime itself targets the repository's pinned Blender 4.3.2 and verifies its exact OCIO file rather than relying on a current-documentation version for color values.
