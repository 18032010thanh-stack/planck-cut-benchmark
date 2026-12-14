# Inactive continuous environment requests

These five JSON requests are complete, reviewable inputs for the existing
direct-workflow generator. None was copied into the live request or
dispatched. They retain native 720×1280, 32 samples, four CPU threads and
24 fps for environment motion review; they are not final 1080 footage.

| Absolute scope | Frames | Jobs | Current admission gate |
| --- | ---: | ---: | --- |
| 144–187 | 44 | 6 | AG181 paint P1; then continuous transition/road review |
| 247–292 | 46 | 4 | AG270 depth P1 and existing S13/S15 owner review |
| 293–334 | 42 | 3 | AG309 cloud contrast P1; three 14-frame chunks |
| 335–499 | 165 | 25 | Currency layout/occlusion P1 remains open |
| 500–533 | 34 | 6 | AH515 smoke and curb-join P1 |

All331 requested frames appear once in44 jobs. The missing black247/248 join the first247–255 bridge chunk without a new job. Dip frames stay beside their adjoining scene.
AF0–143, the previously rendered M range, and the isolated S24 R17 research
are excluded. The selected runner host is Ubuntu24.04. `max_parallel: 6`
is a scheduling choice, not a claimed account quota.

`BUDGET_AND_MISSING_PROOF.json` binds the exact request hashes, missing
evidence, measured frame totals, assumptions and every chunk. Current
receipts are separated from older native totals and from explicit planning
models. In particular, the current no-FX S18 frame total and the newer city
cabin totals are not claimed measured. Their first genuine contiguous
chunks supply those measurements without another single-frame timing job.

The target is about10–15 minutes of actual work per chunk. Crossfade uses
4+4 frames: the verified Y147 total is234.995 seconds, so repeating eight
cold frames in one job would exceed31 minutes. T387 totals195.273 seconds;
T393/T398 total160.605/239.308 seconds. Currency is therefore grouped in
four-frame chunks with399–403 combined as the five-frame tail. These totals
include work outside the beauty render; the main-render duration alone is
not a valid scheduling basis.

Timeouts are35–50 minutes and retain at least600 seconds outside summed
frame reservations. Reservations are watchdog capacity, not expected cost.
The existing soft deadline and partial-frame recovery remain unchanged.
The 14-frame coast plan preserves the slower AC timing band even though
AE was faster;333–334 black dips are not cloud timing observations.

All five requests passed the complete ordinary planner, asset-manifest
validation, host/matrix generation, and an in-memory direct-workflow build.
Both matrix copies and each exact request digest were checked. No workflow
was written and no Blender process was executed locally. These dry-run
plans are not publishable immutable plan identities: the runner rebuilds
the actual plan at the eventual reviewed commit as usual.

The native P1 review must close each admission gate before that request is
dispatched. Motion and complete-video QA remain open after technical
success. Final1080/actor chunk sizes need actual native timings from that
profile; this report does not apply an unverified pixel-count multiplier.
