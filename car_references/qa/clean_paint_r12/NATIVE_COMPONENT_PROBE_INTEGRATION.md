# Same-render native clean-paint component probe

Status: **implemented, pure source/API/schema checks passed; native build and capture pending**. This helper is diagnostic infrastructure for two selected canaries. It does not change production paint or certify visual quality.

## Root integration

Module: `car_references.qa.clean_paint_r12.native_component_probe` (ordinary namespace-package import, or the driver's existing file-module loader).

The `output_dir` argument is the **job output root**, not the final subfolder. The helper creates `output_dir/receipts/paint_components/F000181` or `F000290` so existing receipt-artifact upload rules collect the files.

```python
from car_references.qa.clean_paint_r12.native_component_probe import (
    prepare_clean_paint_component_probe,
    finish_clean_paint_component_probe,
)

# Existing scene build, optional save/reopen, and beauty filepath setup.
paint_probe = prepare_clean_paint_component_probe(frame, output)

# The existing single beauty render, unchanged.
bpy.ops.render.render(write_still=True)

# Immediately after render, before title/display appearance finishing.
paint_probe_receipt = finish_clean_paint_component_probe(paint_probe)
# Attach paint_probe_receipt to the ordinary frame receipt.
```

The prepare return contains transient native object references under `_runtime`; do not serialize it directly. `preparation_receipt` is JSON-safe and also written as `preparation.json`. Only the `finish` result is the complete JSON-safe capture receipt.

For a **GitHub native build-only API check**, prepare against a newly built F181/F290 scene and a separate fresh output root, then call `cancel_clean_paint_component_probe(probe)`. Cancellation restores all temporary state, reports that no capture occurred, and never invokes a render. It is not a substitute for the actual EXR capture. No helper function executes a render operator.

Outside F181/F290, prepare/finish return a no-op before importing `bpy`. Invalid non-integer/bool frame input raises. Native execution is pinned to exactly Blender 4.3.2. An existing nonempty F###### output folder is rejected rather than overwritten; use a fresh attempt directory for retries.

## Native prerequisites and protected state

- The final beauty scene must be a full-frame, mono Cycles scene with the compositor enabled, central integer frame active, actual camera/world present and existing scene/layer denoising enabled. No render border or stereo is accepted. Resolution, samples, seed and motion blur are read from the scene and preserved; the intended first diagnostic remains the existing 720×1280 / 32-sample F290 canary.
- The original E46 body is selected by its source tag and exact 5889/8117/24351 counts, never a roof-lining clone. The pinned source GLB SHA is checked. The original mesh is never edited. Source face 5479 must survive evaluated geometry exactly.
- Active clean paint is verified against the currently reviewed scalar BRDF. Black mirror shells are excluded from paint selection. Every native Principled socket/link is recorded, including parameters omitted by ordinary vehicle receipts.
- Physical scene payloads are fingerprinted before prepare, after prepare/readback, after the render and after cleanup. They cover original body geometry/normals/UV/material slots, scene object transforms/data identities/ray visibility, lights, world/material graphs, camera, render/seed/denoiser/view settings and the existing compositor subgraph. Diagnostic additions and light-group labels are the only permitted temporary differences.
- Temporary light-group membership, pass flags, Cryptomatte depth, active group selection and every newly added compositor node are restored. Cleanup is also attempted if prepare or finish raises. No production Composite link is changed.
- Native hood readback includes 531 vertices / 693 source triangles plus protected contact face 5479. If K's evaluated deletion is present, `r12_body_source_face` is used to preserve original identities. Without modifiers, the original face indices are used. Unknown modifier mappings fail. Native evaluated hood/contact normals retain K's maximum vector-error limit of .001.

## Exact file contract

Twenty-three Render Layers sockets are captured, plus the actual input/output of the existing glare node and one native material Cryptomatte coverage. This gives **26 individual EXR files per frame**, all using `stem_0181.exr` or `stem_0290.exr`. Each is full-frame, RGBA, 32-bit FLOAT channels, lossless ZIP compression. Individual files allow FFmpeg decoding without a multilayer EXR dependency.

The pass names come from the pinned upstream `intern/cycles/blender/addon/engine.py`, not guessed UI labels. For example, the socket is `GlossDir`, not `Glossy Direct`; light groups are `Combined_PROBE_WORLD`, `Combined_PROBE_SUN` and `Combined_PROBE_OTHER`. `Noisy Image` requires the already enabled scene/layer denoising. `Denoising Normal`/`Albedo` come from enabling stored denoising data. Debug Sample Count is included as a **fraction of the maximum sample count** to interpret adaptive sampling; it is not an absolute sample count image.

| Stems | Meaning |
| --- | --- |
| `combined_pre_compositor`, `noisy_image` | Denoised Combined and original path-traced image from the same render |
| `glare_input`, `glare_output` | Exact taps on both sides of the existing glare operation, including its actual upstream fade/exposure |
| `diffuse_direct`, `diffuse_indirect`, `diffuse_color` | Diffuse pass family |
| `glossy_direct`, `glossy_indirect`, `glossy_color` | Aggregated glossy pass family; not a separate coat pass |
| `transmission_direct`, `transmission_indirect`, `transmission_color`, `volume_direct`, `volume_indirect`, `emission`, `environment_camera_background` | Remaining standard contribution families for reconstruction checks |
| `lightgroup_world`, `lightgroup_sun`, `lightgroup_other` | Independent combined transport initiated by each light group |
| `normal_xyz`, `position_xyz`, `denoising_normal_xyz`, `denoising_albedo` | Shading/view geometry and denoising feature data |
| `paint_coverage`, `sample_count_fraction` | Native paint coverage and adaptive-sampling diagnostic |

Compositor File Output automatically adopts a linked vector/value socket type in 4.3.2, which would otherwise produce EXR `XYZ` or `V` channels. Therefore vector/value data passes are routed through a diagnostic zero-factor MixRGB with clamping disabled. XYZ is stored in RGB; scalar coverage/count is replicated across RGB. No view transform is applied: File Output uses `save_as_render=False`, scene-linear `Linear Rec.709`, FLOAT32 and ZIP. The production image's AgX transform is unchanged. Native output and downstream full decoding must still confirm this data path; a header-only test cannot prove actual pixel values.

`finish` parses the EXR headers with the Python standard library. It rejects HALF channels, missing RGBA channels, subsampling, wrong dimensions/windows, non-ZIP compression, tiled/deep/multipart images and empty payloads. Legal long-name headers are allowed. It hashes the complete files and relevant source files. **Header inspection is not a full EXR decode.** Root should decode each file with FFmpeg, retain finite-value/precision checks and compare the native Normal/Position pass values with the recorded world-space hood geometry.

Four JSON sidecars describe preparation, native paint graphs, hood/contact normal readback and the protected scene fingerprint payload. `component_probe_receipt.json` records successful capture and restoration. A failure never becomes a visual pass or a successful capture record.

## Verification and remaining gates

`audit_native_component_probe_static.py` reads the exact pinned upstream engine source AST and validates all 23 pass socket/type pairs. It checks that the only Blender operator in the helper is the documented light-group removal operator; there is no render call, shader/world/geometry node creation, or reference-pixel resource. It exercises outside-frame no-ops before any Blender import and rejects invalid frame types. Header-only synthetic fixtures verify FLOAT32/ZIP acceptance and HALF/cropped/wrong-channel/multipart/truncated rejection. These fixtures are not images or native render evidence.

The static report is `NATIVE_COMPONENT_PROBE_STATIC_API_AUDIT.json`, including the current helper SHA. Python syntax checks passed. The remaining gates are native API execution, exact native EXR output, unchanged protected fingerprints, successful cleanup, full file decoding and interpretation of the actual component data. No local Blender run was performed.

The S08 physical-sky helper is independent. Prefer applying it before the F181 component canary, as already agreed. Its presence is recorded in `S08_alignment_receipt_present`; this diagnostic does not apply the alignment itself. F290 remains the first independent test of the already aligned S15 scene. Shared paint remains unchanged until component evidence supports a material decision.
