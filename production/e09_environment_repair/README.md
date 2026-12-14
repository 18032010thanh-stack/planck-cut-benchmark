# E09: two held camera repairs, measured before dispatch

Prepared plumbing only. No camera edit, measurement, render, revised source binding,
dispatch, visual approval, or freeze was performed by this preparation.

The baseline is the actual E08 render source
`ded5aa7f4ed2be0068571355abf961dcfb0b6ff0`, run `49277233998`, attempt `1`.
`baseline_selection.json` identifies all 20 successful producer jobs, artifacts,
and ZIP digests from `BASELINE_E08_PRODUCERS.json`. Its `READY` status describes
producer selection, not visual approval. The E08 whole-film review remains
`CHANGES_REQUIRED`.

| Repair worker | Finished outputs | Native representative | Archive |
| --- | --- | --- | --- |
| camera-repair-01 | F336–360 (25) | F336 | No |
| camera-repair-02 | F361–370 (10) | F361 | Revised scene + full 454-frame timeline |

The collector retains **419 E08 outputs**, replaces exactly **35 outputs**, and
records both producer sources and every original receipt. The repair renders only
**2 native states**, preserving all 454 output positions, 24 fps, 1080×1920,
32 samples, original finishing and A01 audio. Both workers use `ubuntu-24.04`;
native images remain in worker artifacts (`retain_native: true`).

Camera changes are confined to `scene.evaluate`. The measurement rejects any
non-camera state difference, any changed native state outside F336–370, any
geometry/material/finisher/font change, and any change to the native-state guard.
There is **no launch, actor, control, queue, smoke, or motion exception**. The
expected scope must remain exactly two complete equivalence groups; the tools
stop if measurement discovers otherwise.

F394–397 graphic FX is a separately required later compositing correction. It is
outside this native repair and is not marked resolved here.

## Files and unchanged machinery

`plumbing/measure_camera_scope.py`, `generate_dispatch.py`, and
`camera_replacement_contract.py` are scoped copies of the existing implementation
with the E08 pins, two-worker scope, and strict camera-only rules. Thin wrappers
reuse the existing binder, four-thread collector, artifact verification, encoder,
and whole-film review/freeze gates. The legacy files remain unchanged.

The render template updates the existing inactive-for-E09 paths only after the
new measurement: `uphill/camera_repair_request.json`,
`uphill/camera_repair_equivalence_manifest.json`, and
`.github/workflows/uphill-camera-repair.yml`. The generator requires their bytes
still equal their E08 versions before producing an apply-ready patch. Parent
`uphill/request.json` and `uphill/native_equivalence_manifest.json` stay intact.

The assembly template explicitly installs ffmpeg, checks out the exact E08
baseline and actual revised source separately, and collects only explicit READY
artifact selections. It does not render. Its full contract validator preserves
the source/run/attempt distinction and requires actual successful producer jobs.

## Commands after the camera fit is settled

Run from the repository root. These are future execution instructions; the output
directories must be new. Commit the settled camera edit before measurement so
the audit records an actual source commit. Do not modify native source after the
measurement except the generated scoped request and scoped manifest.

```bash
/usr/bin/blender -b --factory-startup \
  --python production/e09_environment_repair/plumbing/measure_camera_scope.py -- \
  "$PWD" /tmp/uphill_asset_research \
  /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-camera-scope \
  ded5aa7f4ed2be0068571355abf961dcfb0b6ff0 \
  production/e09_environment_repair/plumbing/scope_336_370.json

python production/e09_environment_repair/plumbing/generate_dispatch.py \
  --repo "$PWD" \
  --manifest /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-camera-scope/native_equivalence_manifest.json \
  --scope /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-camera-scope/CAMERA_SCOPE_MEASUREMENTS.json \
  --expect-ranges 336-370 \
  --out-dir /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-dispatch

git apply --check /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-dispatch/scoped-camera-dispatch.patch
```

The generator checks the current runtime alias guard in an isolated copy and
embeds the measured manifest, request SHA, parent SHA, and audited source in the
workflow. Root then applies and commits the reviewed patch. Pushing that scoped
request starts only the two repair jobs; no fake `GITHUB_SHA` is used.

After that actual request/source commit, bind the unchanged measurements:

```bash
python production/e09_environment_repair/plumbing/bind_camera_proof.py \
  --source-root "$PWD" \
  --measurements /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-camera-scope/CAMERA_SCOPE_MEASUREMENTS.json \
  --generator production/e09_environment_repair/plumbing/measure_camera_scope.py \
  --patch /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-camera-scope/camera_patch.diff \
  --output /workspace/scratch/96cf9fbbbff1/pipeline-audit/e09-bound
```

Persist those bound files under `production/e09_environment_repair/final`.
Fill the emitted selection template only with the two actual completed jobs,
artifacts, attempts, workflow commits and ZIP digests, and pin the SHA256 of
`baseline_selection.json`. Never use placeholders or promote artifact selection
to visual approval. Install `plumbing/uphill-e09-camera-assembly.yml.template` as
`.github/workflows/uphill-e09-camera-assembly.yml` when ready. A committed READY
`final/camera_replacement_selection.json` triggers that assembly, or its dispatch
inputs can name the same committed identities explicitly.

After the revised assembled video exists, use
`plumbing/freeze_environment.py --prepare-review` with its actual candidate,
source ZIP and video. This reuses the existing gate and writes only a PENDING
whole-film review. An actual completed review of the revised result is required
before the wrapper can freeze. No prior E08 review is transferred to E09.
