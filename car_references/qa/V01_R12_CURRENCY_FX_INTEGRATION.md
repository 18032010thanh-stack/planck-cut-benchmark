# R12 U: independent native currency/SOLD optical layer

**Status: source/numeric candidate; Blender API, captured images, resource reopening and visual motion are not yet verified.** No local Blender process or render was used. This helper adds no banknote asset and changes no source drawing, note ID, UV, paper profile, studio material graph, SOLD shape or timeline. Root owns all environment/driver integration and GitHub dispatch.

## Why the layer is necessary

The corrected return camera zoom reaches 27.880757 mm at F384 while the authored foreground notes were built with a 41 mm gate. `currency_motion.project_paper()` uses that gate to construct actual curved paper vertices and positions. Feeding it the new main lens changes projected folds and overlap; moving all notes closer afterward does not undo that geometric perspective change. Shared optical-depth compatibility also becomes inappropriate because the retargeted 20 cm phone is nearer to the corrected main camera.

The native graphic layer retains the old optical frame for currency/SOLD while the main scene uses the measured background zoom. All notes remain native geometry rendered in Cycles. There is no image warp, source-image texture, substitute banknote artwork, per-note color correction or display PNG blend.

| Interval | FX camera | Basis | Source behavior |
|---|---|---|---|
| F383–392 | 41 mm, vertical 36 mm sensor | Inherited `photo_return_refinement.camera_pose(frame)` | Return/phone and white transition |
| F393–400 | 24 mm, vertical 36 mm sensor | Inherited S19 cabin position `(−0.48, −0.50, 1.09)`, target `(0.36, −0.23, 1.00)`, zero roll/shift | Cabin transition and note tail |
| F401–402 | Same inherited 24 mm cabin contract | Same S19 basis | Source notes/SOLD absent; capture/composite are exact no-ops |

The source camera matrices match twelve actual H readbacks with maximum absolute matrix difference `3.02e−7`, consistent with H's rounded native receipt values. The helper does **not** force 41 mm across the cabin cut.

F383–387 retain the existing optical-centre note similarity of 0.5. This changes only the same note object location/scale that the old compatibility function changed; raw source mesh coordinates, face indices, UVs and material references are verified unchanged. The new helper replaces that old compatibility call for this separated pass, so the factor cannot be applied twice. F388 onward retains factor 1. SOLD remains at its inherited approximately 0.06 m depth and is in front of all notes in the FX camera. All notes are in front of the existing 0.51 m white field in the source optical coordinates, so excluding the white field from the FX capture preserves the intended layer order.

## Color, transparency and mask semantics

One extra native Cycles render writes:

- **RGBA OPEN_EXR, 32-bit float, ZIP, Linear Rec.709**, from raw native Combined. Film is transparent, and only the existing note meshes and SOLD mesh are visible. The capture contains no world, phone, white field, title, exposure fade, glare or display transform.
- **Note-only accurate-16 Cryptomatte**, produced in that same FX render with the existing `infra/money_occlusion.py` algorithm. Its exact note names are selected; SOLD is not selected. The inherited output remains RAW RGB8 data with fractional coverage, not an ObjectIndex silhouette and not the combined RGBA alpha.

The EXR is loaded as `Linear Rec.709`, `PREMUL`, float RGBA, then packed without converting it to a PNG texture. The main compositor inserts a native Alpha Over node immediately between **main Render Layers Image and Reference fade Image**. The foreground is already premultiplied, so `premul=0`, `use_premultiply=False`, factor 1. This matches the pinned [Blender 4.3 Alpha Over documentation](https://docs.blender.org/manual/vi/4.3/compositing/types/color/mix/alpha_over.html); actual 4.3.2 construction remains a GitHub gate.

The linear equation is:

`C_combined = C_FX_premultiplied + (1 − alpha_FX) × C_main`

The resulting order is:

`main native Combined → linear FX over → unchanged Reference fade → unchanged Glare → Composite → one AgX/display transform → existing display fade → title with note-only coverage`

F388–392 retain the existing muted Glare setting. The white field and F387 opaque phone-surface white mixture remain in the main scene, and the separate listing photograph capture remains independent. The mask used for the later title alpha is the separate native **note-only** Cryptomatte. Combined FX alpha includes SOLD and must never substitute for it.

Two display-transformed PNGs are never composited by this helper. The display-space title pipeline itself is retained, because that existing title intentionally sits outside AgX. Its mask provenance must truthfully identify the FX render rather than claim to come from the main beauty.

## Exact APIs and environment hook

New module: `video01/currency_optical_layer.py`. It imports Blender only inside native functions.

```python
fx_camera = make_currency_camera(frame, main_camera)
bills = _money_burst(fx_camera, frame)  # existing builder/material unchanged
declaration = declare_currency_layer(frame, fx_camera, bills)
```

Use these calls in the existing F383–402 currency branch of `environment.build_scene`. Keep the main camera active throughout construction. Do not call the old `preserve_photo_currency_layering()` on these notes: the new declaration validates and applies the same legacy factor once in the FX optical coordinates. Keep the existing note IDs, scene title-occluder declarations and white-field construction using the **main** camera. `make_currency_camera()` never changes that active main camera.

`declare_currency_layer()` compares every native note vertex buffer and face list with the unchanged source builder evaluated using the old gate; it also checks every loop UV, original transform, source material node, pass index, parent and ray flags. It records exact native mesh/UV identities and before/after depth/projection evidence. It fails if another layer declaration or old compatibility receipt already exists. No arbitrary pose override or missing-geometry bypass is accepted.

The build declaration is stored at `scene['currency_optical_layer_json']`. Until capture and installation finish, an active declaration has `main_beauty_ready=False`; the driver must not render that as a completed main scene. F401–402 are explicitly clear and need no FX render.

## Exact driver insertion point

Inside `render_native_scene`, the required order is:

1. Build the native environment and prepare the independent title as already done.
2. Run the existing phone `render_auxiliary()` first. Its exclusion prefix `Money` already removes all notes, SOLD and the white field from the retained listing photograph. The new FX camera object is not visible geometry.
3. For an active FX declaration, **before ordinary `prepare_title_occlusion()` and before packing/saving/reopening the `.blend`**, call:

```python
capture = render_currency_capture(
    scene, frame, output,
    plan_id=config['plan_id'], git_sha=config['git_sha'],
    shot=shot, title_visible=title_record['visible'],
)
composite = install_currency_composite(scene, frame, capture)
occlusion_setup = capture['title_occlusion_setup']
```

4. Skip the ordinary same-beauty mask producer for this active FX frame. The captured mask is already written. The helper rejects a pre-existing ordinary money mask branch to prevent silent double production or overwriting.
5. Add both `capture['expected_native_generated_images']` to the existing native resource persistence guard **after capture and before save**. Refresh metadata with the actual capture and compositor records. The generic resource verifier already accepts explicitly declared `FILE` images; the name is historical and does not imply generated artwork.
6. Pack/save/reopen as usual, verifying the actual native image resources against their pre-save manifest. Render the main beauty only after asserting a matching `currency_optical_composite_json` with `main_beauty_ready=True`, matching source frame and exact RGBA/mask identities. The main beauty intentionally hides only the captured note/SOLD objects, so they cannot be drawn twice.
7. Reuse the current raw-mask pixel/dimension checks and title alpha equation, with the truthful independent-FX provenance branch described below. Link the finished main beauty SHA to the exact packed FX capture and note mask. Root must update status text that currently says “same beauty” for this branch.

`source_optics(frame)` and `producer_identity()` are pure/public. `state_fingerprint(scene)` is a native authored-state guard. `render_currency_capture()` is hard restricted to `GITHUB_ACTIONS=true` and Blender 4.3.2; it cannot render locally.

## Guard changes required in the shared driver

The existing verifier assumes every money mask costs zero additional scene renders and comes from `car_references.infra.money_occlusion` during main beauty. Do **not** weaken or falsify those checks globally. Add one explicit scoped branch for schema `V01_R12_NATIVE_CURRENCY_OPTICAL_LAYER_R01` and F383–400:

- Mask provenance is `OWN_NATIVE_CRYPTOMATTE_OBJECT_COVERAGE_FROM_SAME_GITHUB_FX_RENDER`.
- Its producer is `car_references.video01.currency_optical_layer`, with exact current module SHA. `cryptomatte_algorithm_producer` retains the existing money-occlusion module and SHA. Crypto depth 16, accurate flag, exact selected note IDs, RAW data, image dimensions, frame, sample count, run, attempt, plan and commit remain mandatory.
- `additional_scene_renders=1`; `mask_additional_renders_beyond_FX=0`. Count the extra FX render once, not once for RGBA and again for its mask.
- `FX_RGBA_sha256`, `mask_sha256_at_capture`, captured source camera, packed image identity and main compositor binding must match. A correct main-beauty hash alone is insufficient to identify this separate source pass.
- `finish_title_occlusion()` may reuse its finite/equal-channel/unit-range/native-dimension validation and final beauty association, but its returned status must identify FX coverage. `composite_title()` keeps the same alpha equation and same exact beauty/mask identity checks.
- The ordinary same-beauty branch stays unchanged for any other scene/producer. IndexOB remains an identity/debug tag and is never substituted for native fractional coverage.

The capture returns a compatible `title_occlusion_setup` structure including file path, selected IDs, dimensions and source metadata, but root must explicitly integrate its provenance. The mask artifact stays under `receipts/title_occlusion`, so existing canonical-path guards can be retained. The scene-linear EXR is under `receipts/currency_fx`.

## Restoration and resource proof

Capture takes fingerprints before and after its temporary mutations. Those cover all scene camera matrices/optics, object transforms and visibility/ray flags, compositor nodes/defaults/links/mutes/active selection, render/image format/color settings, current frame, view layers/pass flags and world nodes. Existing File Output nodes are muted during capture so they cannot overwrite a main artifact. The temporary direct-Combined and Cryptomatte nodes are removed afterward. All original Composite links, file-output mutes, camera, object hide flags, pass settings and output format are restored even if rendering fails. A mismatch fails the job. Render Result, renderer caches and elapsed time are intentionally excluded because they are transient outputs.

Only after successful restoration does the helper load/pack its new native files and perform the **intentional persistent** main-layer installation. That installation changes one beauty link, adds the native image/AlphaOver nodes, retains an explicit data-only node reference for the packed mask, and hides only notes/SOLD from the main pass. It verifies all other compositor links remain identical and the corrected main camera is unchanged.

The packed EXR and mask records carry file SHA, exact packed-payload SHA, decoded float32 SHA, image dimensions, channels/format, colorspace, alpha association, source frame and commit/run/plan identities. Native resource save/reopen comparison must check the **actual decoded float32 pixels**, not merely dimensions or filenames. The image names are:

`V01_OWN_BLENDER_CURRENCY_FX_LINEAR_F000383` and `V01_OWN_BLENDER_CURRENCY_NOTE_MASK_F000383`, with the absolute frame substituted.

## Numeric results and remaining native risks

The pure audit covers all twenty frames F383–402. Existing camera matrices match twelve native H receipts. Curved-paper points transformed to the old world basis and back to the FX camera have maximum projection error `1.19e−11 px`; camera-space studio response differs by at most `1.28e−11`. These are algebraic/native-source checks, not rendered image measurements.

| Frame | FX lens | Visible note meshes | All-note depth range |
|---|---:|---:|---:|
| 383 | 41 mm | 38 | 0.10538–0.20897 m |
| 386 | 41 mm | 38 | 0.09628–0.22154 m |
| 387 | 41 mm | 37 | 0.09185–0.22317 m |
| 390 | 41 mm | 36 | 0.16293–0.45158 m |
| 392 | 41 mm | 33 | 0.14995–0.44898 m |
| 393/394 | 24 mm | 30 | 0.21859–0.48356 m |
| 400 | 24 mm | 20 | 0.23088–0.47333 m |
| 401/402 | 24 mm | 0 | Clear |

The pure audit reports the rejected new-gate vertex displacement as a diagnostic; that includes offscreen/back vertices and must not be described as a visible image error.

Native risks remain explicit:

- Blender's EXR alpha association, compositor API and Cryptomatte output must be exercised on the pinned GitHub runtime. Syntax and pure algebra cannot prove them.
- The original render has one full-scene denoising context. Separately denoising native FX and main background can differ at edges, fine engraving and low-opacity notes. Stochastic transparency and subpixel coverage may also differ. The helper retains requested sample count, denoising settings, shader and source geometry, but it does not claim bit-identical beauty.
- Current note design/folds, overlaps, source identity and SOLD silhouette remain their pre-existing visual candidates. Optical preservation does not mark those designs as final.
- Before calling the new pipeline a preservation success, compare actual same-camera split/composite against a joint baseline on risk frames, then compare the corrected-camera U images with the source. Review complete F383–402 at 24 FPS, including the 41→24 mm cut and the last transparent note tail.

Recommended canaries: **383, 386, 387, 390, 392, 393, 394, 400**, with build-only clear guards at **401/402**. F387 proves phone/white/FX ordering; F392/393 proves optical cut semantics; F394 proves fractional note/title coverage over translucent cabin white; F400 proves the tail; F401/402 prove no lingering render resources or visible FX. No production, image or motion pass has been issued.
