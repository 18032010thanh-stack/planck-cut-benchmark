# New V2 foundation: bounded GitHub integration contract

Status: planning interface only, not a render request. The current published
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

Add an explicit `dependency_profile: foundation_v3` branch to `scene_dependencies`
only when the root adapter is ready. This profile must require the adapter,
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

## Request and runtime constraints

- Variant exactly V2, stage probe, explicit unique frames; scope policy cap48.
- `foundation_scope` describes the actual art/layout/material questions;
  `evidence_targets` lists observable acceptance criteria.
- Native1080×1920 where the question concerns final line/material quality;
  reduced diagnostic dimensions remain clearly labelled diagnostics.
- Cycles CPU4 with the shared measured profile. No new renderer benchmark.
- Initial request max_parallel3 and `render_timeout_minutes: 15`; revise only
  using actual coherent-scene prep/render measurements.
- First job saves the packed scene. Technical receipts verify pixels/scene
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
