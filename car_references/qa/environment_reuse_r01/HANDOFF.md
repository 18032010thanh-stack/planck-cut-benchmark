# Cross-run environment review assembly

This is a separate review product. The strict single-plan final assembler is unchanged. No 623-frame environmental assembly has run, and no environmental, visual, motion or final gate is accepted by this code.

## Frozen implementation

`infra/assemble_environment_review.py` validates an explicit `V01_ENVIRONMENT_REVIEW_INTEGRATION_R01` integration manifest. The only admitted status is `APPROVED_FOR_REVIEW_ASSEMBLY_NOT_ENVIRONMENT_PASS`. Every frame from 0 through 622 must be covered exactly once at 24 fps, with one resolution/sample profile. The manifest must retain false environmental and final gates and no missing frames.

Each source group binds the original GitHub run/attempt, commit, immutable plan bytes and plan id, request/workflow digests, artifact id/name/size/digest, asset converter/cache binding, and exactly selected frames. Its reviewed source-equivalence record contains the complete union of changed, added and removed source modules, source and target catalog hashes, a concrete rationale, and repository review-file digests. The current checkout must match the target catalog. Different asset/converter bindings fail closed.

Only selected frames are tested for diagnostic exclusion. A mixed plan with a diagnostic at F309 may contribute an independently ordinary F401, F410 or F422. A failed native job, selected diagnostic/probe, actor-containing environmental record, frame/hash/profile mismatch, incomplete equivalence catalog, missing review evidence, or missing full-job runtime binding is rejected. AW's partial diagnostic images remain ineligible despite useful per-frame native witnesses.

The collector downloads original immutable artifacts inside GitHub, checks archives and every selected PNG against the full native receipts, and decodes all 623 final frames. It produces a silent CRF12 review MP4, contact sheet, provenance manifest and immutable receipt bundle. It never requests or uploads private reference video/audio. The product remains explicitly `ENVIRONMENT_REVIEW_ONLY`.

`infra/environment_review_assembly_workflow.yml` is an inactive template on standard Ubuntu 24.04 with read-only GitHub permissions, pinned actions and cancellation disabled. `infra/generate_environment_review_workflow.py` accepts only a complete approved integration manifest and refuses either active native render workflow path. No workflow is dispatched by this checkpoint.

## Verification

`ASSEMBLER_PREFLIGHT.json` records 34 negative checks and genuine AS mixed-plan evidence. AS ordinary F401/F410/F422 passes native/runtime admission while diagnostic F309 is excluded. Only F401 has its own native save/reopen snapshot; F410/F422 retain their exact ordinary resource checks and are not represented as reopened. Standalone Python entry works with PYTHONPATH unset. The synthetic full-length structural fixture is not persisted or offered as native evidence.

## Coverage proposal and remaining integration work

`build_coverage.py` reads committed target source and real existing frame receipts. `CURRENT_COVERAGE.json` is a proposal, deliberately rejected by the assembler. At its captured AY target, it records 446 source-scoped candidates: AF142, AL82, AM76, AO125, AS3 and visually reviewed AU18. The remaining 41 AU frames would bring this to 487, leaving UV142–151 (10), currency383–400 (18), S19 cash402–409/411–421 (19), and S24534–622 (89). New native arrivals do not become visually accepted automatically.

Before assembly, finish the missing ordinary coverage and source/native review, approve exact per-source module equivalence for the final selected ranges, pin original artifacts and frame records, and generate a complete integration manifest. Source changes outside selected frames do not force wholesale rerendering, but require their bounded equivalence rationale and review evidence. This checkpoint neither fabricates an approval nor substitutes a run label for module-level applicability.

No Blender or AI image was executed locally. Root owns publication, the eventual integration manifest approval, and activation of a review assembly workflow.
