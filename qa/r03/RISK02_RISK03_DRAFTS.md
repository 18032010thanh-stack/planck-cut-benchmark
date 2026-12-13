# R03 risk drafts and a single source freeze

These files are prepared requests, not a dispatch or quality approval. Root owns
the live request and GitHub mutation. The user already authorized the V2 work
through final delivery; no additional permission is required for these checks.

## Current agreed scope

- Risk02: 48 expected/native beauty frames. It covers all23 shots, corrected
  F281/F321, the newly revised car/roof drawings, and the complete high-five582–599.
- Risk03: 44 expected beauty frames:141–161,299–310,335–345. Exactly8 overlap
  Risk02:299,300,305,308,338,341,342,343. The request renders36 new beauty pictures,
  reuses those8 at the same exact source/quality, and renders the29 native dissolve
  auxiliary images. Both runs provide84 unique pictures; a full candidate would
  then need515 further pictures if the reviewed source stays unchanged.
- The existing48-frame beauty cap remains unchanged. No phase or PASS state is
  changed by these drafts. Later352–366 motion remains for the full QA, or a
  bounded15-frame recovery if an observed problem requires it.

## Real policy prerequisite

The original `infra/foundation_v3.py` rejected every probe with auxiliary
rendering. Root explicitly authorized a narrow adjustment for actual dissolve
validation. It is now implemented and recorded in
`allow_bounded_auxiliary_proposal.patch`: the exact native141–161 beauty range,
newly rendered155, precisely21 hero/1 park/7 warehouse images, and a substantive
reason and evidence targets are required. The existing scope policy still
enforces48 beauty frames and full-production visual/motion gates. Validation is
recorded in `auxiliary_probe_policy_validation.json`; no renderer was invoked.

Include/review this deliberate policy change **before Risk02 is frozen**. The
foundation dependency module is itself included in variant source identity.
Changing it after Risk02 would break exact-source Risk03 reuse. The proposed
exception is an implementation of the user's request for actual motion/effects
evidence before the complete599-frame product, not a visual approval.

## Freeze and resolve

1. Finish geometry/art changes and the explicit auxiliary policy adjustment.
2. Preserve native1080×1920,24FPS,32samples and the exact existing variant config.
   Do not add an extra CLI flag between runs; configuration is source-ID input.
3. Root may promote `risk02_request_draft.json` into the live request and commit.
4. Recover the actual immutable Risk02 plan. Check actual frames and motion.
5. If no scene change is necessary, resolve the next draft:

   ```bash
   python qa/r03/resolve_risk03_request.py \
     --risk02-plan /absolute/path/to/risk02/render_plan.json \
     --output qa/r03/risk03_request_resolved.json
   ```

   The resolver checks current dependencies through the actual production policy,
   exact prior hashes, dimensions/configuration, run identity, requested frame
   coverage and the eight-frame overlap. It refuses to write the live request.
   It does not infer job completion from the existence of a plan.
6. If a scene change is required, do not force this resolver through. Freeze the
   revised source and explicitly re-evaluate the affected evidence/reuse instead.

## Recovery and measured cost

Use two-frame shot-contained jobs and at most20 concurrent jobs. Risk02 has
approximately34 jobs; Risk03 has19 new jobs, with the155/156 job also owning all29
auxiliary pictures. The60-minute Risk03 timeout leaves room for that serial
auxiliary job, whose actual timing will replace the estimate. The prior18-frame
native run had all18 jobs active simultaneously, a3.80GiB peak and a330.31-second
maximum whole render job. No reduction of quality is required by those results.

The unresolved Risk03 draft deliberately contains `__RISK02_RUN_ID__`, so it is
not a valid executable request until resolved from the real plan. Keep the two
drafts and the resolution receipt in the checkpoint; do not edit historical plans.

Raw probe motion clips do not contain production effects. The companion
diagnostic finishing helper uses only verified GitHub PNGs plus the existing
production effect/typography code, at original frame numbers. Its short silent
clips are motion/effects evidence, not a full599-frame video or an audio PASS.

```bash
python qa/r03/finish_diagnostic_clips.py \
  --plan /absolute/path/to/risk03/render_plan.json \
  --artifact-root /absolute/path/to/risk02 \
  --artifact-root /absolute/path/to/risk03 \
  --ranges 141-161,299-310,335-345,582-599 \
  --output /absolute/path/to/r03_finished_diagnostics
```

The helper accepts the exact current variant source ID or explicitly approved
historical frame ranges. Historical inputs must pass the production
`freeze_approvals`, `validate_prior_plan` and `classify_receipt` policies against
the actual immutable prior plan and unchanged proof files. Undeclared old frames
are excluded; old auxiliary images are excluded unless separately authorized by
that exact proof. A requested missing/unapproved frame fails rather than being
filled. Each input retains its real source/run identity and proof hash. The helper
validates file hashes, preserves24FPS/native dimensions, and records original
frame indices. It invokes production `CandidateEffects`, `title_overlay`,
`write_ass` and `flash_filters`. The high-five can be processed before auxiliary
images arrive: its isolated wrapper calls the exact production impact method and
does not need unrelated dissolve plates. Any dissolve excerpt requires all29
verified native plates. Missing actual consecutive images are rejected instead
of filled by duplicate frames. No Blender scene or reference video is opened.
