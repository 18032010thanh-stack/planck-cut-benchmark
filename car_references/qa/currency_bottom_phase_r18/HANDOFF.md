# Currency R18 — three late bottom papers, ready for the full18-frame test

## Decision and scope

AV49373909192 supplied four verified native images at393,397,399,400.
The R17 roles17/31/37 remove the unsupported upper/right wings and stay
unchanged. A397 has the pinned silhouette and correct ONE side; its remaining
ambient-dominated shade and ambiguous overlapping pale tip are a P2 holdout.
The visible P1 is the missing broad pale bottom coverage at399/400.

This candidate changes only existing IDs23,25,34, and only395..400. The whole
38-note producer, every native mesh and UV stay exact through394, including
entry393 and its held394 exposure. Afterward each selected paper keeps its
complete393 mesh, UV and dimensions. Only its rigid pose changes. All35 other
notes, including A/B/C and accepted3/4/11/13/32, remain bit exact.

The three slots represent the observed partial central, left and right bottom
regions. They are not recovered source particle identities. Source399 has
clipped/overlapping borders, so the target corners include explicitly inferred
ends; resulting RMS corner residuals on the540canvas are11.42,6.09,7.29px.
No additional intermediate fitting was used. A straight camera-space centre
path and the shortest SO3 rotation connect393 to399. Existing pose holds are
retained.400 is precisely399 geometry at the original0.30000000000000004
opacity;401 remains clear. The complete burst must now decide the motion.

## Integration

Root applies `INTEGRATION.patch` to `video01/currency_motion.py`. It has exactly
three insertions:

1. Call `currency_bottom_phase_r18.override_tracks(result, frame)` after R17.
2. Call `native_locked_placement(pose, gate)` in `project_paper` for its marker,
   before the existing shared unit-paper construction.
3. Add the three component receipts to `money_motion.bottom_phase_r18`.

There is no new request flag or environment/driver/workflow edit. The helper
imports only the Python standard library; NumPy/SciPy are pure-audit tools,
not runtime dependencies. The runtime JSON is an explicit frozen dependency.
The reference pixels and inspection boards remain outside the repository.

Run `python -m car_references.qa.currency_bottom_phase_r18.audit_candidate`
before and after integration. The audit accepts either exact insertion state
and generates the same preflight and patch. Do not rerun the R17 audit on a
later producer as though R18 did not exist; its historical producer is scoped.

## Verification already completed

- All18 burst frames383..400 evaluated, plus clear401.
- All38 pose/mesh/UV exact at383..394 and clear401.
- Other35 pose/mesh/UV exact at all six changed frames.
- Selected393 vertices, topology and UV remain bit exact at all six frames.
- Proper rigid rotations, no nonuniform scale, no new image/material/light.
- Native gate and producer checks fail closed;34 counterfactuals rejected.
- No new selected-paper intersection inside the540x960 image. ID23 intersects
  retained10 below the image at399/400, aroundy975.6..977.6. Whole-mesh collision
  pass is therefore false; the offscreen limitation is recorded, not hidden.
- The original inferred393 paper dimensions are retained. This is not a claim
  that those historical graphic-transition dimensions equal real USD size.

## Native run contract

The inactive request contains every frame383..400 at720x1280,32samples with
source24fps. Three contiguous six-frame chunks383..388,389..394,395..400 use
300seconds/frame reservations,45-minute job limits, max_parallel3 and saved
blend snapshots. Root/runner may lower parallelism to fit the queue; do not
replace the18-frame test with sparse endpoint stills.

The run is environment-only. Actor absence is intentional; seller-held cash
and its correction are separately root-owned. Currency geometry/scan/UV/FX
camera receipts, PNG SHA, job and runtime binding must pass for every frame.
Review all18 in source order, especially392/393,393/394/395,396/397/398 and
399/400. Existing401 clear behavior is pure-checked and previously AP-native
verified; this18-frame request does not provide a new401 image.

No native acceptance is claimed here. The full-burst actual comparison must
decide whether23/25/34 restore convincing coverage and whether the inferred
trajectory creates an unsupported upward return or face-flip pop. A397 is a
P2 shading holdout. This candidate does not certify recovered forces, exact
source count, exact engraving correspondence, or any whole-video QA round.
