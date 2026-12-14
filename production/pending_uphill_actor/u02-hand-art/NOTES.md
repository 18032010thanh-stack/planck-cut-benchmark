# U02 manual hand candidates

Standalone geometry preparation only. `candidate.py` was not integrated into a scene, render, actor rig, or timeline. Environment freeze and the Dream/Character Master gates remain unchanged.

## Source binding and reuse

The original upload was inspected with `video_view` at exactly F27, F35, F43, F51 and F56: **1.083333, 1.416667, 1.750000, 2.083333 and 2.291667 seconds**, at 24 fps. Upload reference and the source SHA recorded in the existing action map are included in `source_binding.json`, together with the input file hashes and candidate hash.

Five small explicit views are provided. Existing `ink.hand` variants were inspected first. `grip` is a closed fist and loses the visible opening in F51; `point` lacks F43's opposed thumb and overlapping folded fingers. `spread`/`gesture` have the same broad action family as F35/F56 but different thumb position, fan proportions and close-up contours. `edge`/the S06 palms do not contain F27's three visible long-finger silhouette. Substituting those complete drawings would lose the observed features, so these candidates reuse **ink's palette, path parser, strokes, transforms and existing sleeve construction**, while adding only the missing hand outlines and their few shade shapes. No shared hand library is changed.

| Source key | Candidate | Source-visible distinction | Proposed contact treatment |
|---|---|---|---|
| F27 | `open_27(ink)` | Three long fingers fan up/left; opposed thumb at right; open above/right of knob. | Free hover/pass beside the knob. No enclosing grasp is visible, so do not lock the palm to the lever. |
| F35 | `spread_35(ink)` | Broad spread across the knob region, with a long lowered thumb. | Projected overlap is visible; physical contact is unresolved. Keep free placement rather than asserting a grip. |
| F43 | `fork_43(ink)` | Extended index/thumb with two folded fingers in front; rapid-motion trail. | Transient pass/contact unresolved. No stable grip constraint. Separate `part='palm'` and `part='folds'` may later support manually staged depths. |
| F51 | `curl_51(ink)` | C-shaped curl with an open thumb/finger gap around the knob region. | The only explicit grip **candidate** among these five keys. Align its open region with the actual knob, then review near/far contact and occlusion. |
| F56 | `open_56(ink)` | Upright open fan; low outward thumb; open over the knob. | Release/hover candidate with no knob lock. Preserve the hand's independent placement. |

F51's offscreen wrist completion is inferred; it is documented in its landmarks. No gear number, lever angle, force, exact anatomical handedness, or depth ordering is inferred from these single views.

## Drawing contract

Each function only issues `ink.push`, `ink.p` and `ink.pop`. Call it while a later `meshink.Cel` owns `ink.paint`, or while a Cairo recording context owns the paths. It does not create that owner. No image surface, raster result, reference texture, automatic pose selection, control mutation, or animation loop exists in the module.

Coordinates follow the pending identity-study convention: **one local unit = 200 authored drawing units**, +X right, +Y down. The local origin is the cuff-edge midpoint. `LANDMARKS` supplies the drawing's cuff edge and palm guides; F51 also identifies its open grip region. These are 2D drawing guides, not new world anchors. Apply one external uniform placement/scale/roll. The source-view obliquity is already drawn; indiscriminate mirroring changes the visible anatomy.

Reuse the existing sleeve/arm with `kind=None` and draw the chosen hand at its wrist afterward. F43 can be drawn once as `whole`, or once each as `palm` then `folds`; never both the whole drawing and its parts. The optional parts are fixed artwork layers, not a depth solver.

The existing driving candidate's `mode='gear_reach'` assigns the hand target directly to the gear anchor. It must **not** be used across the whole shot for these open phases. Snapshot the actual scene controls only when staging later, preserve scene ownership of control motion, and use a grip constraint only for an explicitly accepted contact exposure. Even F51 still needs visible surface/wrap review; anchor equality alone is insufficient.

## Sparse exposure suggestion

The five source frames are observed keys. The following is only a first-pass held-drawing suggestion, stored as data rather than an executable frame dispatcher:

| Proposed exposure | Drawing | Status |
|---|---|---|
| F27–31 | `open_27` | Inferred hold around observed F27. |
| F32–40 | `spread_35` | Inferred hold containing observed F35. |
| F41–44 | `fork_43` | Brief inferred accent containing observed F43. |
| F45–53 | `curl_51` | Inferred drawing hold containing observed F51; **not** proof of nine frames of contact. |
| F54–56 | `open_56` | Inferred release/open hold ending at observed F56. |

These ranges cover U02 once and preserve the observed order. Do not interpolate finger contours or add a periodic shake. The precise drawing-change and contact/release boundaries require later motion review.

F43's translucent motion trail is **observed but not included** in this hand-art module. Current `meshink.Cel.record` accepts opaque six-digit fills and its material construction does not preserve a translucent painted hand. Do not pass an eight-digit alpha color and assume a faithful ghost will result. The trail remains a separately scoped native effect decision after the gates; it must not be held or repeated as a second opaque hand throughout the fork exposure.

## Verification and limits

A command-only recorder invoked all five functions and both F43 layers. It verified valid M/L/Q/C/Z arity, closed fills, six-digit colors, nonnegative widths and balanced transforms. No scene objects or pixel surfaces were created. Cairo execution was not performed because `cairocffi` is absent from the local primary Python; no dependency installation was attempted for this bounded preparation.

The candidates are **unrendered**, with no claim of final silhouette, native triangulation, contact, screen placement or visual approval. All work remains in scratch.
