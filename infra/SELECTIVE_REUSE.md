# Render identity, selective reuse and compact delivery

The default is unchanged: a PNG can be reused only when its variant render source
ID matches exactly. A successful job or a similar filename is insufficient.

## Scene dependency identity

Dependency schema2 fingerprints the variant builder, its own SHA-locked assets,
asset preparation/decoder/vendor code, common render profile and image-memory
helper, Blender setup and render driver. V2 also includes the face texture
generator and shot specification. Postproduction, title fonts, reports, standalone
license files and the other variant's asset lock do not alter a scene identity.

Any additional authored file actually read by a scene must be declared:

```json
"additional_scene_dependencies": {"V1": ["V1/custom_shader_data.json"]}
```

The plan retains the complete selected dependency map for auditing. Old plans
without this map use their original broader dependency definition; no old ID is
silently treated as a new ID.

## Explicit source-change exception

For a local scene repair, prepare a proof from the downloaded prior plan and the
current plan produced from the current source checkout. Write the concrete change
rationale and dependency evidence first. The evidence must consider object
visibility, shared materials, lights, shadows, indirect illumination, reflections,
occlusion, camera, animation and post auxiliary passes. Being offcamera alone does
not establish that a Cycles object has no effect on the frame.

```bash
python infra/make_reuse_proof.py \
  --prior-plan qa/prior_render_plan.json \
  --current-plan qa/current_render_plan.json \
  --variant V1 \
  --unchanged-frame-ranges 1-445 \
  --affected-frame-ranges 446-599 \
  --rationale-file qa/car_change_rationale.txt \
  --dependency-evidence-file qa/car_dependency_evidence.txt \
  --auxiliary-unchanged-evidence-file qa/transition_pass_evidence.txt \
  --output infra/reuse_proofs/V1_car_change.json
```

The ranges above are illustrative, not a claim about the final scene. The helper
writes a proof and an **unapproved** request-entry draft. The root controller must
review the actual dependency diff/evidence, then explicitly set`approved:true`
and`approved_by:"root"` in the draft before adding it to`approved_reuse` in the
render request. The user's authorization for the project is already established;
this is an internal reproducibility control, not another user approval step.

Every approval pins a prior run ID, prior variant source ID, exact inclusive frame
ranges, a written rationale and the SHA256 of the proof JSON. The proof pins both
complete dependency snapshots, the complete changed-file list, current source ID,
render quality/configuration and declared affected frame ranges. The planner
rejects overlaps and stale proofs. Assembly downloads the prior frozen plan and
checks its true dependency diff before admitting any mismatched-source PNG.

With approved reuse, unspecified`render_frames` automatically becomes the
remaining timeline. Explicit`render_frames` must not overlap approved ranges.
The source PNG hash and actual dimensions are still verified for every accepted
frame. Reuse never reduces the required599-frame final coverage. A mismatch that
is not named in an approved proof remains rejected.

Auxiliary plates require a separate`include_auxiliary:true` declaration plus
specific evidence that those passes are unchanged. A changed prior`.blend` is
never delivered as the current scene, even when some of its pictures are reused.

## Avoid duplicate scene and auxiliary renders

```json
"auxiliary_render": true,
"save_blend_once": true,
"retain_frame_copy": false
```

The planner marks`job.auxiliary` only on a chunk containing155. It marks
`job.save_scene` only on the first chunk of each variant when`save_blend_once` is
enabled. The render driver appends`--hero-plate` only for the auxiliary job and
uses the builders' save controls to retain one current packed scene pervariant.
For a repair that omits155, previous auxiliary passes need the explicit approval
above or a newly scheduled job containing155.

## Compact delivery

Assembly emits`PICTURE_MASTER_V1.mp4` and/or`PICTURE_MASTER_V2.mp4`, encoded with
`libx264rgb -crf0`. Every decoded RGB frame is compared with the rendered PNG pixel
hash, so losslessness is tested over the entire timeline. These picture masters
have no audio and are not final videos. Shared finishing adds transitions,
typography, the original AAC stream and the final H264 delivery encoding.

Each variant folder contains its current-source packed scene, validated auxiliary
plates and a complete per-frame provenance/hash ledger. Full-resolution source
PNGs stay in the original frame artifacts. Set`retain_frame_copy:true` only when
a duplicate PNG sequence is specifically useful. Probe deliveries still copy
their small selected image set for immediate visual review.

The delivery receipt separates current-run measured render/preparation time from
historical reused job time. Historical values describe whole prior jobs and are
not billed again or silently allocated to the reused frames.

`infra/test_reuse_policy.py` checks rejection of unapproved/stale/quality-changing
reuse, complete diff binding, range limits, auxiliary copying, current scene
selection, compact packaging and599-frame RGB pixel preservation. It uses clearly
marked temporary synthetic fixtures and is not visual-quality evidence.
