# Original MASTER.md: requirements for the revised foundation workflow

Source: the supplied `GITHUB_RENDER_CONTROL_OPTIMIZED(4).zip`, exact member `MASTER.md`, extracted without modification to `infra_guide/review_master_original.md`. This memo interprets the supplied guide; it is not a new render authorization.

## Immediate implications of the foundation overhaul

1. **Technical completion does not establish visual quality.** The guide explicitly separates rendered/decoded files from graphics approval. Existing R20/R07 frames and receipts are checkpoint evidence, not accepted foundations or reusable final pictures merely because their hashes are valid.
2. **Return to small native foundation clips before a large matrix.** Choose renderer and quality from the reference. Render representative native images and short motion clips for the difficult silhouette, camera, environment, contact and expression cases. Review those actual results and repair root causes before another full599-frame request. Low-resolution previews alone do not settle native appearance.
3. **Use the current specification and grouped issue ledger.** Read MASTER plus the current project manifest/checkpoint. Each issue needs shot/frame, cause, evidence and status. Group errors sharing geometry, rig, lighting, materials or camera dependencies; preserve prior useful measurements instead of repeating research.
4. **Keep the original method distinction.** The guide is renderer/scene-neutral and does not provide Dream House models. It does not relax the user's V1 hybrid versus V2 existing-free-asset requirements.

## Runtime, authorization and execution

- The guide requires Python3.10+,Pillow,ffmpeg/ffprobe and a declared renderer runtime. Its Blender installer supports Linuxx64 tar.xz with explicit version,URL and checksum. Our actual GitHub canary established Blender4.3.2/CPU artifact transfer, but every new foundation scene still needs its own representative render check.
- Keep examples unauthorized. A new concrete request must bind the current project's real inputs/dependencies and explicit authorized scope. The original template uses manual workflow_dispatch, fail-fast:false, capped concurrency, pinned action SHAs, per-batch artifacts and assembly. The user permits adapting this implementation; a new workflow per shot is unnecessary.
- GitHub-hosted Linux does not imply a real GPU. The guide warns that EEVEE may use CPU/software. Engine changes require actual same-quality A/B evidence. Our interrupted benchmark completed three EEVEE images only; no same-scene Cycles control completed, so it cannot support a controlled speed ratio or quality winner.
- Freeze checks files,hashes,runtime and scope; plan chooses missing ranges; run invokes actual renderer argv and retains valid individual frames after failures; assemble requires full ordered coverage,correctdimensions/FPS/hashes and successful decoding. Audio content/synchronization still needs actual review.

## Identity, cache and batch planning

- Shared dependencies include renderer code,libraries,HDRI/shader/rig/globalassets/OCIO/lightconfiguration. Shot dependencies include local scenes,externaltextures,bakes and simulation caches. If dependency closure is not proven, include the source as shared. Exclude output/cache from input globs. Use content hashes,not filenames or timestamps.
- Pixel identity includes runtime/backend/driver/seed,quality/settings/command,inputhashes,shot,FPS,resolution and frame count. Run/task/attempt IDs do not define pixels. Nondeterministic execution does not guarantee byte-identical results; conflicting bytes for one key must be rejected unless an explicitly measured canonical-pixel comparison policy exists.
- Default to whole-shot ranges for stateful effects. Independent sharding requires baked state or an actual proof of order independence, including the same frame rendered in different shard contexts. A source-frame hash is not a visual acceptance gate.
- Use measured native seconds/frame per scene; separate setup/first-frame cost and use p75 where variable. Runner count is a concurrency cap,not guaranteed capacity. The guide recommends one canary before a budgeted matrix,slow jobs first,clear waves if the matrix exceeds256 entries,and no sample/FPS/resolution reduction by default.

## Monitoring, recovery and evidence

- Query status and artifacts together at checkpoints; avoid busy polling. Use real run/job/artifact IDs. Ingest connector ZIPs only against GitHub's API digest.
- Retry transient failures only with logs from the correct job/attempt. Fix deterministic failures before retrying; keep valid independent outputs. Recovery planning is read-only and does not itself dispatch work.
- Keep durable outputs and transfer by artifact ID; avoid repeated PNG compression and duplicate output copies. A cancelled run's already-rendered images remain evidence. Incomplete coverage must be reported explicitly, and PNG presence must be distinguished from a complete successful render receipt.
- Three visual reviews remain required: graphics/details; native motion/contact/expression/physics/camera; full edit/audio/captions/transitions. Final stage requires real gate evidence; encoded output remains NOT_REVIEWED until the complete video has been watched.

## What the original bundle claims—and does not claim

The bundle states its generic renderctl pipeline had a local end-to-end test and its workflow YAML/shell were parsed/checked. It explicitly says its GitHub template was not tested end-to-end during that bundle's handoff. Its local fixture benchmark must not be interpreted as real Blender speed,token cost or credit usage. Our project's actual GitHub receipts provide that narrower runtime/transfer evidence; they do not certify reconstruction quality.
