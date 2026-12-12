# New V2 foundation: bounded GitHub integration contract

Status: infrastructure and current adapter dependency closure pass non-render
readiness checks. Scene files remain editable and have not been frozen or
visually approved. This is not a render request. The current published
production scope archives V1 and permits bounded V2 probes. No old dual/native
request is authorized by this document.

## Entry point owned by root

Root will provide `V2/foundation/build_v3.py` when the new artwork, environment,
camera, props and materials form a coherent actual-shot scene. It accepts the
existing job wrapper CLI: `--output`, `--start`, `--end`, `--probe` (comma-separated
explicit frames), `--width`, `--height`, `--samples`, and `--no-save-blend`.
It writes `frame_####.png`, a packed editable `.blend` when requested, and measured
per-frame/preparation timing records. Output frames must come from Blender.

The initial bounded gate may contain character frames 24, 194, 588; layout frames
135, 358; and actual car-scene frames 489, 516. Opening-house probes 7, 45, 80 may
be added when their independently owned module is ready. These are explicit
questions, not a requirement to render obsolete backgrounds again. The current
art-only runner uses a baseline environment marked ENVIRONMENT_FAIL, so it is
not sufficient for this combined GitHub request.

## Source closure

The explicit `dependency_profile: foundation_v3` branch now reads
`infra/foundation_v3_dependencies.json`. Its `status` must become
`READY_FOR_ROOT_REQUEST` only after the actual adapter exists and import audit
passes. This profile requires the adapter,
`infra/setup_blender.sh`, `infra/render_job.py`, `shared/tools/render_profile.py`
and an explicit root-reviewed list of imported modules/data/locked download
manifests. It must not silently inject the rejected legacy face generator,
casual-walker character builder or old variant asset closure.

The explicit closure should include the new art/animation modules, architecture,
opening exteriors, car loader/edits, measured layout JSON, material module and
SHA-pinned material download manifest. Existing licensed assets reused by the
new scene retain source URL, license, attribution and verified bytes. Do not
fingerprint outputs, old QA pictures, post-only captions, or unrelated archived
source. Unknown imported scene inputs are a hard failure.

Preparation commands may download verified assets/maps once, then restore a
cache keyed by the exact lock/decoder inputs. Do not create the old face textures
or old packed scene as a convenience fallback. If a selected packed environment
is deliberately reused, bind its artifact API hash, scene SHA and embedded source
and state explicitly which visual components are still under examination.

The selected model lock is `infra/foundation_v3_model_locks.json`: exactly 15
Tevy sources and the independently licensed R35/NSX originals. The photographic
maps, original sky, scanned bark and Ground111 ZIP/member identities live in
`infra/foundation_v3_assets.json`. It also binds the selected authored cloth NPZ
and the deterministic camera-sky derivative. The old asset lock is not loaded.

The preparation entry point is:

```sh
python -m pip install -r infra/foundation_v3_requirements.txt
python infra/prepare_foundation_v3.py --workers 4
```

Set the V2 request's `prepare_commands` to
`[["python", "infra/prepare_foundation_v3.py", "--workers", "4"]]`.
The workflow prewarms this closure once, then each render job verifies/restores
the exact same inputs. Cache keys bind the new lock and decoder/preparation
source. No old face generator runs. The 67,108-byte authored cloth NPZ is a
required repository binary; its SHA is checked before any preparation/render.

`infra/FOUNDATION_V3_PREPARATION_TEST.json` records the current offline check:
all selected existing originals, conversions, material maps, sky derivative
and cloth cache verified. The selected interiorV4 source has now been promoted
with its explicit11-source mapping; all existing local module imports pass the
closure audit. The real root adapter, camera module and environment module are
now present. A clean-checkout planner test succeeded before any downloaded
assets existed in that checkout. An unrelated archived V1/post document change
did not alter the current V2 scene ID. These are technical readiness checks,
not visual approval or permission to reuse a changing source revision.

## Request and runtime constraints

- Variant exactly V2, stage probe, explicit unique frames; scope policy cap48.
- `foundation_scope` describes the actual art/layout/material questions;
  `evidence_targets` lists observable acceptance criteria.
- Native1080×1920 where the question concerns final line/material quality;
  reduced diagnostic dimensions remain clearly labelled diagnostics.
- Cycles CPU4 with the shared measured profile. No new renderer benchmark.
- Initial request max_parallel3 and `render_timeout_minutes: 15`; revise only
  using actual coherent-scene prep/render measurements.
- For the bounded per-shot adapter request, omit `save_blend_once` or set it
  false, preserving a native scene for each probed shot. The historical
  first-variant-job optimization would otherwise retain only its shot(s).
  Technical receipts verify pixels/scene
  hashes and dimensions but remain VISUAL_NOT_REVIEWED until direct comparison.
- Do not ask for transition/depth passes during this bounded foundation gate.
- Source, jobs and costs are active V2; historical V1 remains archival.

## Readiness before root dispatch

1. Adapter runs the exact requested frames locally without legacy actors.
2. Asset/material preparation and relative paths work from repository root.
3. Dependency profile covers every imported authored module and downloaded byte.
4. Scene/source identity and saved-scene reopen are measurable.
5. At least one representative actual local image shows a coherent new scene;
   known layout-only/art-only/ENVIRONMENT_FAIL diagnostics are not promoted.
6. Parent/root publishes the frozen source and the new bounded request. This
   contract, archived requests and checkpoints cannot dispatch it themselves.
