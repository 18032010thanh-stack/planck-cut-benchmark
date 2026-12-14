# Inactive native-component morph: one F147 GitHub diagnostic

## Scope and source identity

This is a changed-method **operator test**, not a production transition or a visual pass. It uses the existing incoming weight **0.64**, the exact native outgoing/incoming images at absolute frame147, and the unchanged title after finishing. The source shows spatial transition deformation; DIS flow is an implementation inference, not a recovered original editing algorithm.

The first producer is explicitly **R12S**, not L:

| Identity | Frozen value |
|---|---|
| Producer run | `49186658948`, attempt1 |
| Source commit | `3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf` |
| Successful native job | `151318235102`, `v01-005-000147-000147` |
| Receipt artifact | `16709255283` |
| Archive size / SHA256 | `8267322` / `7c02a8be0d5a2253c53a17d9ff19e406b98549a63431b4ae769d08e886dda45a` |
| Native quality | 720×1280, 32 samples, 24fps, Cycles CPU |
| Native A/B | Title-free RGB PNGs, S07/S08 at the same absolute frame147 |
| Title | Independent native RGBA PNG, applied once after transition |

The R12S rigid-phone helper, physical-phone module, UI module and title producer match the current frozen module hashes in the request. The driver verifies their bytes at the actual producer commit and at this postprocess checkout. The old phone capture and incoming scene still retain **R12S camera/world/vehicle appearance**. They do not become current L pixels merely because the phone rig is unchanged. Current L comparison and continuous motion are still required.

No reference video, reference crop, measured semantic mask or learned model is read by the job. It reads three selected native PNGs and their immutable receipts. No Blender executable or render dependency is installed or invoked.

## Integration

The new workflow `.github/workflows/car-native-transition-morph.yml` has one hosted Ubuntu22 job in the already locked Noble container. It has no separate planning job. Pushing its dedicated `car_references/infra/native_transition_morph_request.json` on the feature branch triggers only this diagnostic; `workflow_dispatch` is also available. No production render request, `render_job.py`, environment or scene helper is changed.

The workflow checks out its own exact commit, installs only system Python/NumPy/Pillow/FFmpeg and preparation tools, then executes:

```text
/usr/bin/python3 car_references/infra/native_transition_morph_job.py
```

The driver uses the read-only `GITHUB_TOKEN` to retrieve the exact pinned receipt ZIP. It verifies the actual run, attempt, source, successful job, artifact metadata, archive size/SHA, complete ZIP CRC, safe member paths, selected receipt hashes, source/plan/frame/quality and title chain. The token is not forwarded to the signed artifact host. The native baseline is reconstructed with the existing FFmpeg graphs. Both its pre-title and final PNG SHA must be **byte-exactly equal to the actual producer outputs** before DIS runs. A different FFmpeg/color/title result fails closed.

Legacy R12S has no Noble runtime receipt. This is declared explicitly and accepted only for the single frozen archive above; it is not a generic missing-runtime escape. A future request can use `NOBLE_BOUND_NATIVE` with the exact L artifact, producer fields and all five frozen receipt hashes. That path requires the actual Noble runtime, native-result binding and metadata SHA chain. Do not relabel or loosen the legacy exception to substitute another run.

## Locked dependency and resource use

`native_morph_dependency.py` downloads only the official `opencv-python-headless4.10.0.84` Linux x86-64 cp37-abi3 wheel, SHA256 `377d08a7e48a1405b5e84afcbe4798464ce7ee17081c1c23619c8b398ff18295`. Official filename/URL and attribution are retained in its receipt. It unpacks into a fresh directory under `RUNNER_TEMP`; no pip resolver, system-package replacement or OpenVDB alteration occurs. System Python must be3.12, NumPy1.26.4 must remain in `/usr/lib/python3/dist-packages`, and the container digest must match. The driver records the actual cv2 module/extension paths and SHA, version/build hash, and system runtime.

DIS uses only its classical core video implementation. Bundled unrelated Haar XML files are omitted during extraction. OpenCL and optimized dispatch are disabled, OpenCV uses one thread, and all resolved DIS parameters are recorded. Native runtime import and baseline replay remain pending GitHub; neither was asserted from a successful local compile.

The artifact upload contains only the selected native PNGs/receipts, baseline, candidate, side-by-side native comparison, field arrays and diagnostic receipts. It does not include unused producer EXRs or saved scenes. The complete producer ZIP is verified, then removed after successful selected extraction/finishing.

## Frozen transport rules

The core calculates A→B and B→A DIS fields with medium preset, finest scale0, mean normalization, spatial propagation and five variational-refinement iterations. Color stays in the existing display RGB domain; grayscale is used only for matching.

For each source pixel, reverse flow is sampled at the forward endpoint. The round-trip tolerance is `1.5 + 0.02*displacement` pixels. Transport is rejected outside the other image, above three tolerances, or above one quarter of the image diagonal. Accepted samples receive `exp(-0.5*(roundtrip/tolerance)^2)` confidence. Photometric mismatch is reported separately and is **not** used to erase UI or author an opacity mask.

At the intermediate fraction, transport Jacobians must have determinant≥0.10 and singular values between0.15 and4.0. This rejects local folds, severe compression and expansion. It is a conservative numerical safeguard, not a claim that cross-scene pixels have physical correspondence. Bounds were fixed before any native morph quality comparison.

A is forward-splatted by `0.64*F_AB`; B by `0.36*F_BA`. Bilinear splats are normalized. Destination coverage is capped at1, and each missing component contribution falls back to that **same component's original native pixel**. Both unsupported components use the exact baseline byte. This preserves unsupported text and details instead of treating failed correspondence as permission to remove them. A zero-flow case returns the exact baseline; endpoint0/1 return A/B exactly. All resulting colors are convex native samples with at most0.5RGB8 rounding error before the exact baseline override.

The original native title is never passed to DIS or warped. It is composed once after the result with the existing native-alpha FFmpeg graph. The job repeats the entire DIS/transport calculation in the pinned runtime and requires all fields, output arrays and proof data to agree exactly.

## Validation already completed

`ANALYTIC_TRANSPORT_AUDIT.json` records nine small-array checks: correct forward direction/midpoint, exact endpoints, full fallback, component-detail preservation, zero-flow baseline, affine Jacobian/fold/expansion bounds, deterministic convex color behavior, nonfinite rejection and ZIP path/symlink rejection. These tests do not read or process native/reference images or import OpenCV.

`ACTUAL_R12S_INPUT_BINDING_AUDIT.json` verifies the real archived R12S metadata and three selected PNG hashes. Wrong plan, wrong title producer and falsely claiming a Noble runtime are rejected. This audit hashes native bytes without decoding/postprocessing their images. Python compilation passes. Native OpenCV/runtime/output and visual/motion review remain open.

## Review after the actual job

Open `NATIVE_BASELINE_LEFT_MORPH_RIGHT_F147.png` and place the source147 beside the candidate privately at the same timestamp. Review the notch, upper header fragments, frame rails, Capture item, shutter, car silhouette/lamps/rims, skyline and road together. Less visible UI alone is insufficient if the operator bends the car, smears native details or tears the incoming scene.

The receipt always says `visual_pass:false`, `motion_pass:false` and `production_activated:false`. If this first operator test is useful, repeat with actual current L components, then145/147/149 and the contiguous141–151 span at24fps. Every clip sample must use A_n/B_n at its own absolute frame; frozen endpoint stills would invalidate the car/camera motion. Independent field flicker and onset at143 remain open. No numeric refinement or production activation is implied by a green job.

Primary API references: [OpenCV4.10 DIS](https://docs.opencv.org/4.10.0/de/d4f/classcv_1_1DISOpticalFlow.html), [OpenCV sampling direction](https://docs.opencv.org/4.10.0/da/d54/group__imgproc__transform.html), [exact published headless wheel](https://pypi.org/project/opencv-python-headless/4.10.0.84/#files). Earlier source-only transition evidence and method rationale remain in `qa/r13_recovery/S07_TRANSITION_READONLY_DIAGNOSIS.json` and `S07_NATIVE_FLOW_MORPH_METHOD.md`.
