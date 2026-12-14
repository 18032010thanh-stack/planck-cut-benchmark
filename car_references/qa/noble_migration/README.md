# Future production hosted22 / Noble workflow patch

Prepared only. Apply after the corrected F500 container canary passes actual
native rendering, volume conversion, contact checks and saved-scene reopen.
No shared workflow/request was changed and no GitHub action was dispatched.

## Deliverable

`car-references-hosted22-noble.patch` changes only
`.github/workflows/car-references.yml`. The complete resulting YAML is supplied
as `car-references.noble.candidate.yml` for review. `BUILD_INPUTS.json` pins the
original workflow, H2 canary workflow and candidate SHA256 values.

Both production jobs use `runs-on: ubuntu-22.04` and the same immutable official
Noble image as the canary. Bash is explicit. Plan bootstrap installs only
asset-preparation/cache prerequisites; the existing codec installer selects
Pillow/WebP from the immutable manifest. Render bootstrap uses the exact canary
package/library list, and the existing dependency installer retains per-job
OpenVDB/Python3.12 selection. Both use the canary's exact scoped post-checkout
safe.directory/HEAD check, including its workspace-path assertions.

The original first render deadline-clock step remains first. The copied
bootstrap omits its second clock write, so setup time continues to count
against the original budget and upload reserve. No timeout, threads, samples,
resolution, frame selection, chunking, matrix parallelism or quality changes
are made.

## Preserved production behavior

The push/dispatch triggers, permissions, concurrency, plan outputs, matrix,
job timeouts, exact source checkout, cache keys/paths, asset verification,
Blender archive pin/setup, renderer command, environment graphics settings,
artifact names/paths/retention and all original run steps retain their order
and contents. Only the native render step receives an ID so the additional
binding step can inspect its actual outcome. The main request and all schema,
plan/source/asset/native guards are untouched.

There is no new standalone runtime helper. Two inline Python steps add separate
runtime evidence and binding JSON files under the existing receipts artifact:

- `noble_runtime.json`: source/event/workflow identity, plan/request identity,
  actual selected dependency probes, system Python/SOABI, OpenVDB extension
  hash/linkage only where required, Blender build/binary hash/linkage, package
  versions, container declaration/ID, kernel and unchanged requested quality.
- `noble_runtime_binding.json`: requires the original native step and job
  receipt to pass, verifies their source/plan/run/job identities, and binds
  hashes of runtime, job and frame receipts. A failure is recorded as a failure;
  old native receipts are never rewritten or promoted to success.

The existing always-upload steps retain partial native evidence after failure.
Neither new receipt claims visual/motion acceptance or pixel identity against
the old hosted24 image. The host kernel/CPU and Noble package updates are
recorded because they can differ even with a pinned base container.

## Validation

`PURE_VALIDATION.json` records 24 checks. These cover unchanged original steps
and their order in both jobs, unchanged trigger/concurrency/outputs/matrix/
timeouts, exact H2 scoped trust, full render bootstrap equivalence apart from
the deliberately removed duplicate clock write, minimal plan package set,
exactly one deadline-clock write, YAML/Bash/embedded-Python syntax, and a
successful read-only `git apply --check`. The shared workflow, request,
dependency installer and render driver had no diff when checked.

This is static validation only. No local apt, Docker, Blender setup or rendering
was performed. No production/replay workflow was applied by the author.

## Application after native compatibility succeeds

Root can inspect the candidate and apply the patch once against the workflow
hash in `BUILD_INPUTS.json`, then use the existing main request to dispatch
future H12/currency/full work. Keep the already queued original-source E2/F/G
replays separate. The frozen replay template was not modified by this patch.
