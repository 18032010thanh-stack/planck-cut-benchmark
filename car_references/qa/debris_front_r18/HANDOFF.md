# S24 front shell: reuse W proof, inspect twelve flight frames

## Decision and exact scope

Render **587–598 inclusive, twelve contiguous frames at the original 24 fps**
through the new explicit `s24_front_flight_diagnostic_frames` route. The stage
stays `env_canary`. Do not repeat 592/593/596 stills: the original W artifacts
already contain the corrected rigid poses and real save/reopen evidence.

This request changes no pose coefficient, metric geometry, material, camera,
clock, other fragment, or light. It reuses the frozen R04 pose evaluator only
on the visible airborne interval. It does not evaluate its failed contact
bridge after 598, activate ordinary production, or certify physical motion.
The late R04 physics failure and the final assembly exclusion remain explicit.

`INACTIVE_REQUEST.json` is a complete reviewable example, not the active direct
request. It may be merged with the disjoint door571/573/576 and R17/actor
606/614/622 diagnostics. Same-frame diagnostic combinations are rejected.

## Existing native proof that prevents repeat work

W run **49269783330**, commit
`b89aa71f892bdf8a8ae6ff9f0d7c0c1258244a65`, rendered592/593/596 with
`s24_front_shell_native_diagnostic` and actual saved/reopened native witnesses.
The three receipt archives were downloaded again and checked against their
GitHub SHA256/byte lengths, ZIP CRC, runtime binding, job/frame records and
the existing PNG files. `W_NATIVE_REUSE_PROOF.json` stores the exact bindings.

| Frame | Receipt artifact | Native PNG SHA256 |
| --- | --- | --- |
| 592 | 16749888905 | e2cce154055e83a14eaa6982d4ae549e0952e1899e4ad8c02de0b363ec81020e |
| 593 | 16749848861 | b7e7ae60323ac9a7371416d55328bcbf2cf79a3f9df9e5a8b6d6943c6e038837 |
| 596 | 16750538493 | d60ad04963c16f144c215bcf2f472bcb83c7f717978a3fab448a7c4b1a246bca |

The middle image in the AC comparison board is **the W corrected R04 shell**.
The board's “tire/dust only” label was a comparison-scope note, not a statement
that its front shell retained the historical pose. Its receipt resolves that
ambiguity. W592's camera record, camera metadata and reaction-camera contract
are byte-equivalent JSON values to AC592. Their native front geometry hashes
are both `ea2064f549a937be7777f7b729fae96f30ac47ed45ce499bb978ae9156ff1113`.
The 3331-vertex/6105-triangle source geometry is unchanged. The current R04
helper and payload hashes equal the exact W runtime witness. This establishes
reusable orientation/geometry evidence; it does not claim that the entire W
beauty, dust, tire surface or other fragments are the latest environment.

## Direct visual judgment and remaining risk

The source and the real W592/593/596 images have been inspected directly.
AC592 exposes the kidney face too early and puts the rear opening across the
upper edge. W592/593 correct that large identity/orientation error: the rear
opening lies on the image-left side and the kidney front turns away. W596
then exposes the thin hood edge and the kidney nose from the image right,
as the source does. There is no evidence from these views that a new hood
mesh or a nonuniform stretch is needed.

The R04 pose is not a precise contour match. The W596 edge is somewhat steeper
and its nose is displaced relative to source; the surface also appears cleaner
and more reflective. Those residuals are recorded, not hidden by an overall
similarity score. In the current still review they do not justify another
independent depth fit or mesh deformation. Their effect on the moving silhouette
and the phase of the turn is the outstanding decision.

The twelve-frame review must resolve these concrete risks:

- The shell must enter naturally at the upper crop587–589, retain its same
  metric size, and keep the rear-edge identity through590–593.
- The edge-on transition594–596 and kidney reveal597–598 must happen in the
  correct direction and at a convincing rate, with no transient flip or pop.
- The apparent change in outline must follow rotation and perspective, rather
  than look like a deforming, expanding or collapsing sheet.
- F598 is the endpoint holdout. Its independent plate and native front/plate
  ray witness remain present. Passing this endpoint does not approve599+.

Actors are intentionally absent. This clip cannot establish owner/debris
occlusion or whole-film interaction quality. The rejected late-contact
physics and the open ordinary599–622 handoff remain P1 for a final full shot.
No complete-video QA round is credited: the count remains **0**.

## Bounded investigations preserved, not adopted

`REJECTED_CORRESPONDENCE_CHECKS.json` records two checks. A finite P3P592
enumeration matches three named points exactly, but its plausible orientation
branch moves backward in depth relative to593 and leaves about40.5 px body
boundary RMS. It is not a usable independent animation key. A single bounded
596 registration took19 evaluations and reduced the uncertain nose residual,
but reached its one-metre depth bound. It is also rejected. Neither result
changes the candidate or the current scene. No bound was widened and no
numerical sweep follows.

These failures support reviewing the existing coherent native flight before
inventing hidden depth motion or geometry. They do not prove a unique physical
trajectory from the monocular source.

## Runtime and integration

New runtime module: `car_references/infra/front_flight_diagnostic_r18.py`.

```python
validate_request_scope(request)          # pure; exact twelve-frame declaration
apply_diagnostic(scene, result, frame)   # GitHub Blender only, before beauty
verify_scene(scene, frame, actual_save_reopen=True)  # only after real reopening
verify_scene(scene, frame, actual_save_reopen=False) # other frames, live witness
```

The original R04 helper and old still-only bridge are unchanged. R18 rejects
599,600+, fractional frames, ordinary/actor/final stages and same-frame research
overrides. Every frame retains `pose_diagnostic_only=True` and false physical,
visual, motion and final-assembly flags. It checks the exact native mesh,
normals, UVs, shader signatures and authored child transforms before/after the
rigid pose. Other world/camera/object transforms and the object roster are
protected. Reopen verification compares the actual saved witness.

`INTEGRATION.patch` contains only the four required shared-file insertions:
`plan.py`, `render_job.py`, `assemble_motion.py`, and `assemble_video.py`.
Those files were not edited by this subagent. The patch validates the request,
routes application and native persistence, and explicitly rejects this scope
from ordinary motion and full-video assemblers. Existing per-frame diagnostic
metadata rejection is retained. Apply surgically alongside the other parent's
changes; no request/workflow/environment file is modified by this package.

`PURE_SCOPE_AUDIT.json` verifies all twelve pure poses and25 counterfactual
rejections. `INTEGRATION_AUDIT.json` compiles the proposed shared changes in
memory, validates the two-job request, and exercises both ordinary assembler
rejections. These checks are gate checks, not new native motion evidence.

## Runner budget and review artifact

Use two chunks of six frames,45-minute timeout and300 seconds reserved per
frame. Existing W totals were182.7–277.3 seconds/frame; later AC592/606 totals
were145.7/153.2 seconds. The reservation covers that observed variance without
changing sample count or dimensions. Native saved/reopened scenes occur at
the normal chunk snapshots; all twelve frames have live exact witnesses, and
the receipt must not claim that unsaved frames were independently reopened.

After verifying all12 PNG/receipt bindings, assemble a private **diagnostic**
24 fps clip outside the repository for actual motion viewing. Do not use the
ordinary assemblers to relabel it as accepted environment or final footage.
The complete raw sequence and its diagnostic manifest are the evidence; a
slow loop may aid inspection but must not replace the original-rate review.
