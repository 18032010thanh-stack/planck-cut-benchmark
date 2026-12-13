# Full599 final repair planning

`qa/r03/prepare_full_repair_candidate.py` prepares an unapproved full candidate
from one final native source and five original render leaves. It does not edit
the active request, scope, quality gates or source. It does not call GitHub or
Blender. A draft can be prepared only after the supplied native source ID,
complete dependency diff, actual evidence hashes and29-context auxiliary
preservation record match the final working files.

The baseline is the immutable full candidate plan from run49094850530, SHA256
`898e552f70dfd62503511fcb65c8f7e45114892f0ec0a0316947220f7edba106`.
Its599 pictures flatten into132 from that run,386 from ready run49093945263,
33 from Risk02,21 from Risk03 and27 from Risk04. Risk04 is also the sole29-image
auxiliary origin. The helper subtracts the new affected set from these exact
allocations. It never presents the ready or full assembled plan as a fresh
render of its inherited pictures.

`qa/r03/final_repair_spec.template.json` records the provisional128-frame union.
It is deliberately unfrozen, has no final source ID and cannot generate an
activatable request. Pending native boundary validation may revise that set.
The current set would require128 new pictures and preserve471:85 full01,
306 ready01,32 Risk02,21 Risk03 and27 Risk04. Full output remains599 frames,
1080×1920,24FPS and32 samples; the full candidate production policy applies.

After freeze, copy and complete the spec with root-reviewed evidence and pass
the actual five local plans:

```bash
python qa/r03/prepare_full_repair_candidate.py \
  --baseline-plan ../r03_full01/plan/render_plan.json \
  --leaf-plan ../r03_full01/plan/render_plan.json \
  --leaf-plan ../r03_ready01/plan/render_plan.json \
  --leaf-plan ../r03_risk02/plan/render_plan.json \
  --leaf-plan ../r03_risk03/plan/render_plan.json \
  --leaf-plan ../r03_risk04/plan/render_plan.json \
  --repair-spec qa/r03/final_repair_spec.frozen.json \
  --output-dir qa/r03/final_repair_draft
```

Outputs include five direct leaf-to-final complete hash proofs, a native
snapshot, unapproved request, unapproved production-scope addition, job preview,
and required-prior-job coverage. Their real artifact checks remain mandatory
in the existing collector. A missing artifact is never replaced or relabeled.
The helper refuses to overwrite output already bound to different bytes.

Root reviews and approves the concrete proofs and source, records their final
SHA256 values, then installs the request/scope and runs the normal planner.
Producing the candidate leaves all full-film visual/motion/effects review and
three final QA rounds pending. Native geometry comparisons are evidence of
branch preservation at their declared precision; they are not pixel identity.
Technical audio verification remains distinct from unassigned listening review.
