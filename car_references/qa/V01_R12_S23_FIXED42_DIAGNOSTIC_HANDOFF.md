# S23 — fixed42 optics diagnostic, not a production motion release

## Decision and scope

The five **static** native canaries are F500, F508, F515, F522 and F530. Use
`video01/departure_pose_diagnostic.py::apply_s23_pose_diagnostic(scene, result, frame)`
after the normal scene build and **before** driver metadata, `prepare_title`
and native snapshot packing. The driver must require `stage=env_canary` and
an explicit `s23_pose_diagnostic_frames` request. It must reject these records
from full production assembly when `pose_diagnostic_only` is true.

No environment callback was edited. No new production car/emitter/deposit
motion callback is supplied. The main scene remains on its current motion
until an acceleration-bounded replacement has evidence. Camera-only helpers
are in `video01/departure_metric_camera.py`; the five pose records are in
`V01_R12_S23_OPTICS_CANARY_POSES.json`.

The native diagnostic uses the real imported E46 parent, real four native
wheel assemblies and actual scene camera. It does not substitute images or
alter body dimensions, wheelbase, track, mesh vertices, UVs or material
assignments. Existing world geometry, traffic sizes, street support, owner
stand and light objects remain in place. This deliberately exposes background
registration residuals instead of hiding/removing the world.

Only S23 smoke objects and deposited tire strips are hidden because their
construction used the previous trajectory. They are explicitly excluded
from assessment; their original construction receipts are retained in a
clearly labelled diagnostic archive. This clean optics canary is not an FX
or environment approval.

## Camera choice

The source-only bundle retains the canonical licensed E46 dimensions and
fits rigid XY/yaw poses against trustworthy wheel witnesses, the F500 lower
tire contour and the F500/F522 upper roof silhouette. Verified early glass
corners have one-quarter block weight because native/source shape differences
remain unresolved. Late glass corners, license-panel size and uncertain
F500 hub centres never drive camera or depth.

The selected camera has constant position **(2.922841637, 4.816365241,
2.295037526) m**, **42 mm** focal length, **36 mm vertical gate**, zero roll
and zero shift. The total F500–533 angular drift is +0.05631037 rad yaw and
+0.03416875 rad pitch. A fixed 42 mm position gives static-feature component
RMS **0.8443 px**. Allowing the inherited 1.1 m camera translation lowers that
to 0.192 px, but the source track tolerance is about one native pixel and the
translation amount is not uniquely recovered. Fixed position is the simpler
physical hypothesis to test first.

The moving-camera focal profile is shallow from40–45mm. Its weighted objective
falls only29.109→27.798, and removing the weak glass block shifts the best
focal from44.74 to40.01mm. Thus42mm is a round candidate inside an uncertain
region, not a recovered exact author lens. Fixed-position numerical free
rank is21/21 after excluding the fixed focal and unobservable static depths;
its mixed-unit condition number is about13,146. Rank does not erase the
source/model uncertainty or establish the original compositing pipeline.

| Witness | Fixed32 comparison | Fixed42 candidate | Interpretation |
|---|---:|---:|---|
| F512 front ground Y, held out | −18.68 px | −3.41 px | Improved independent coordinate |
| F518 front ground Y, held out | −11.89 px | −4.04 px | Improved independent coordinate |
| F508 roof upper edge, held out | +17.67 px | +13.59 px | Still OPEN; source bound6px |
| F512 roof upper edge, held out | +11.54 px | +9.29 px | Still OPEN; source bound7px |
| F500 roof, trained | −6.91 px | −3.73 px | Training residual only |
| F522 roof, trained | −0.13 px | −2.07 px | Training residual only |

The native roof witness is the minimum screen Y across the actual painted
roof vertices above1.18m. Its winning vertex changes with pose. It is never
treated as a single physical roof corner across all views. F500 visible
lower-tire contour distances are0.42–3.31px for the fixed42 solution against
a7px manual identification tolerance. These are geometry calculations, not
a visual pass.

Some early window residuals remain large: F508 horizontal offsets reach
about70px. They are exposed in the profile. The native canary must distinguish
geometry identity/model shape from projection error before any further body
or window adaptation.

## Why the proposed motion was rejected

Independent static poses are not a valid trajectory merely because they
match a few images. The first PCHIP connecting them reached **31.18 m/s**,
**178.40 m/s²** translational acceleration and **236°/s** body yaw rate. Rear
slip approached60°. Those results fail the required physical foundation.
The added assumption of zero initial speed was also rejected: the preceding
cabin shot does not independently measure vehicle speed.

The rejected math is retained only in `qa/rejected_s23_metric_pchip.py`, with
`V01_R12_S23_METRIC_CANDIDATE_AUDIT.json` explicitly marked
`REJECTED_ACCELERATION_MODEL_DO_NOT_INTEGRATE`. It is not a production module.
Pure prefix invariance and C1 continuity passed, but neither is a physics
approval. The earlier window-led draft is also blocked and archived separately.

The problem is not entirely spline overshoot. If the inferred positions at
F518/F522/F526 were exact, their second divided difference gives a necessary
acceleration norm of **70.76 m/s²** for every twice-differentiable path through
them. This follows from a positive-kernel average of acceleration:

`2 * ((P2-P1)/dt2 - (P1-P0)/dt1) / (dt1+dt2)`.

Therefore changing interpolation alone cannot make all exact key positions
physical. Their near-horizon depth uncertainty must participate in the next
fit. The next method must use an arc-length path, bounded acceleration/slip,
a fitted initial velocity and the original measured pixel bounds. It must
report residuals when a physically plausible path does not fit; it may not
scale the car, warp its body, force zero slip during intentional drift or add
keys simply to erase a residual.

F526's two visible caps give the diagnostic pose approximately
XY(−9.4434,−20.9079)m, yaw0.0964rad. F533 has only one reliable visible cap;
its1.1074rad yaw is an inherited prior, not a measured orientation. F530 is
kept as a low-confidence interpolated **holdout**: its panel-centre diagnostic
still differs by about(+38.7,−3.9)px. The panel does not determine path depth.

## Metadata and mandatory native witness

The diagnostic helper refreshes actual camera, vehicle, wheel diagnostics,
every exported interaction matrix/position and the interaction registry.
It also refreshes compact-car native bounds and facade/palm projections.
The Yaris native-image schema/resource bookkeeping is preserved. Prior
smoke/deposit metadata is moved to an explicitly excluded construction
snapshot, so an old camera or contact history is never exported as current.

Frame-owned diagnostic markers are stored on the real camera/E46 objects,
not in new persistent Scene properties. This avoids leaking a canary flag
into the next frame when `common.clear_scene` keeps the same Scene ID.
Existing reset-covered `environment_status` and `quality_gate` identify the
native snapshot as diagnostic.

The helper always runs a native witness after changing the pose. It checks:

- Actual perspective camera basis/location against the pure42mm model;
  vertical36mm gate, zero shift, and native-vs-pure pixel projection.
- Canonical E46 scale1 and a before/after digest of mesh positions, topology,
  UVs and material assignments.
- All four actual `tire-low` meshes, their lowest native vertices, the actual
  road BVH polygon, floor hit and world normal; tire/road gap must be≤3mm.
- Exact unchanged matrices, visibility and mesh references for every other
  world object. Camera children and the car subtree are explicitly scoped.

No Blender was executed locally and this native API/witness is **pending
GitHub execution**. Static syntax and pure camera inversion pass; the maximum
ray/project round-trip error is5.1e−13px. They do not replace native checks.

## Fixed-world context proposal

`V01_R12_S23_CONTEXT_REGISTRATION_PROPOSAL.json` contains an unapplied,
object-level proposal. It does not authorize a projective world warp.

An exact two-facade-corner fit was rejected: preserving frontage width while
forcing those two pixels moved the building into the road nearX−15m and
damaged vertical grid alignment. A whole-visible-facade rigid registration
keeps its14.4397m width,22m depth and2.75m floor height. It moves its reference
origin to approximately(−23.7943,−50.3728,6.5205)m with a0.001757rad Z rotation;
visible baseline-preservation RMS is11.5px. That is a baseline-registration
test, not new source measurement or a pass. Ground columns must remain rooted
atZ0 and meet the new underside; they cannot be translated to float.

The two observed bent palms can be rigidly moved/yawed while preserving
their existing curves, crowns, UVs and rootZ0.14. Their proposed fits leave
12–13px RMS. Real hidden garden support must extend to their new roots.
The apartment, ordinary palms, poles and grounded traffic still require
registration with metric dimensions preserved. Road/curb Z and the owner
stand remain unchanged. No material, light, smoke palette, cloud, phone,
character or other shot is changed by this proposal.

## Reproduction and next gate

Run ordinary Python only:

```sh
python car_references/qa/audit_v01_s23_optics_diagnostic_static.py
python car_references/qa/audit_v01_s23_metric_camera_bundle.py --lens 42 --camera-travel 0 --output /tmp/s23_fixed42.json
python car_references/qa/audit_v01_s23_metric_candidate.py
```

The final command reproduces a **rejected** reconstruction audit; success
means its invariant measurements ran, not that the motion is approved.
The public camera reproducer returns exactly the previously fitted fixed42
camera parameter vector. Public files contain measured coordinates and
numeric evidence only; reference-frame pixels stay outside the repository.

Review the actual five native canaries against exact same-frame source first.
Then solve/validate the bounded shared motion and register the fixed world.
Only after that should car, smoke births and persistent tire deposits receive
one common production callback. A full34-frame24FPS clip and repeated visual
QA remain required. No environment, motion, FX, character or final-video pass
is claimed here.
