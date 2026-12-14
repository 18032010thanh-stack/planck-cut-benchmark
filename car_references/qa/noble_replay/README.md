# Exact original-source replay on hosted22 / Noble

**Prepared, not dispatched. Wait for actual F500 container compatibility pass.**
These QA files are a generator and inspectable template. Only the generated
`.github/workflows/car-noble-replay.yml` is added to each replay commit. No
transport helper, new request, QA report, or production edit belongs in that
commit. The primary H source/branch is untouched by this preparation.

## Immutable source contract

Create one child of the desired E2, F, or G source on its own
`car-replay-noble/...` branch. Its sole tree change is **ADD** the new workflow.
The two-job workflow uses hosted22 and the same immutable Noble image and
bootstrap as the native compatibility canary. Both jobs check out their actual
event SHA with fetch-depth2, then check:

1. `HEAD == GITHUB_SHA == github.workflow_sha`.
2. The only parent is the declared full original commit SHA.
3. `git diff-tree` reports exactly one added workflow at the declared path.
4. After removing that new path from the replay's recursive Git tree listing,
   every original path, mode and blob is identical to the original tree.
5. Tracked working-tree files are unchanged. Every planned production source
   path existed in the original tree, so an injected untracked source cannot
   become part of the replay plan.
6. Original request bytes and path are unchanged; existing plan verification
   still checks its own digest, all source hashes and the real event SHA.

The production planner/render driver/asset preparation/Blender installer are
executed from that original tree without modification. The new plan identity
and native `git_sha` correctly name the **replay commit**, while an additional
receipt identifies its **original parent** and proves tracked-tree equivalence.
No environment variable named `GITHUB_SHA` is overwritten, and no production
guard is patched or monkeypatched.

The initial container canary `49229662421` stopped before Blender because the
root container user did not retain checkout's temporary-HOME `safe.directory`
entry. Both replay jobs therefore add exactly `"$GITHUB_WORKSPACE"` to the
current container user's global Git safe.directory immediately after checkout,
then require `git rev-parse HEAD == GITHUB_SHA` before any lineage/planner call.
No wildcard directory trust, HOME override, source guard change, or native
compatibility pass is implied by this ownership correction.

## Generate the single file

Use the full original SHA from the existing run and the **original plan's job
IDs**, selected after inspecting current run/job state. The generator requires
an explicit unique job allowlist; it never infers an entire batch from a short
label. The original request and chunk partition remain unchanged.

```bash
python car_references/qa/noble_replay/build_noble_replay.py \
  --base-sha FULL_ORIGINAL_SHA \
  --original-run ORIGINAL_RUN_ID \
  --original-attempt 1 \
  --job-id ORIGINAL_JOB_ID \
  --output /tmp/car-noble-replay.yml
```

Repeat `--job-id` for each selected original chunk. The template's placeholders
are deliberately invalid immutable identities and must not be dispatched.

Before publishing, create the isolated child from the specified source; add
only the generated file at `.github/workflows/car-noble-replay.yml`. Verify the
same one-file tree delta externally. Push the temporary replay branch only
after the container canary passes. The new workflow's push filter is limited to
that branch prefix/file. The original production workflow's branch filter does
not match, so this addition does not enqueue another Ubuntu24 run.

The helper source is embedded as a literal YAML environment value and invoked
with a quoted Python `-c` argument. Thus the replay commit contains one file,
without a mutable downloaded helper or runtime patch to production code.

## Dedupe scope and race limitation

Plan selection, pre-setup selection and the final pre-Blender check read the
original run and attempt using GitHub's read-only Actions API. The source SHA,
workflow path and attempt must match. The native render step is identified by
the original workflow's exact step name and the original matrix job ID.

| Observed original state | Replay action |
|---|---|
| Entire original run succeeded | Skip, require original native artifact review |
| Native step succeeded | Skip that chunk, preserve original output |
| Native step ran and failed/timed out | Hold for partial-output review |
| Native render or preceding setup is active | Hold; no concurrent native render |
| Native chunk not created or still queued | Eligible for the explicit replay allowlist |
| Original setup failed before native execution | Eligible |
| Source/attempt mismatch, duplicate job identity, API error | Fail closed |

A newly active chunk is rejected immediately before Blender even if it was
eligible during planning. These read-only checks cannot atomically claim work
against an unchanged old workflow: an old job could start just after the final
check. There is no hidden cancellation, shared concurrency cancellation, or
claim of a cross-run lock. Recheck original status before branch publication;
if original render work starts, prefer its result and defer that replay scope.

Dedupe is at existing chunk granularity. Never rerender an already executed
failed chunk blindly, because it may hold valid partial frames. Do not alter a
plan's frame coverage or recreate a request inside the working tree to bypass
the original request/coverage checks.

## Native output and combining scopes

Native guards and artifacts remain the original ones. Additional receipts bind
original/replay/event/workflow identities, request hash, runtime package/ABI
evidence, native job/frame receipt hashes, and the actual new run/attempt.
Every receipt preserves `visual_pass=false` and `motion_pass=false`.

The existing assemblers correctly reject mixing original and replay plan IDs
or source SHAs. If some original chunks complete, retain those and render only
the remaining unexecuted chunks; a later explicit join receipt/assembler must
verify each source/plan/run independently and the exact production-blob
equivalence before combining them. No such join or relaxed assembler is
implemented here. A skipped chunk is not a successful native replay.

## Validation and files

`verify_replay_transport.py` uses an isolated temporary Git fixture. It passes
23 positive/negative checks: exact single addition, event/workflow/parent SHA
mismatch, changed original source/request/mode, deletion, added helper, changed
old workflow, forbidden merge, and dedupe states including partial execution
and ambiguous IDs, plus exact scoped workspace trust before all Git guards in
both jobs. Its commits exist only in that disposable fixture, never
in the production repository. `REPLAY_TRANSPORT_PURE_PROOF.json` records the
results. Template Python AST, YAML, all run-block Bash syntax, existing action
pin lengths and explicit job guards are also checked locally. No local render,
Docker, apt, GitHub branch creation, push, dispatch, or cancellation occurs.

Files in this directory are review artifacts for the primary repository. Do
not copy the directory into an original-source replay commit.

## Primary documentation

- Push events name the pushed tip SHA and work for workflows outside the
  default branch:
  https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#push
- GitHub variables identify the triggering commit:
  https://docs.github.com/en/actions/reference/workflows-and-actions/variables
- `github.workflow_sha` identifies the workflow file's source commit:
  https://docs.github.com/en/actions/reference/workflows-and-actions/contexts
- Job containers and explicit Bash override:
  https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/run-jobs-in-a-container
