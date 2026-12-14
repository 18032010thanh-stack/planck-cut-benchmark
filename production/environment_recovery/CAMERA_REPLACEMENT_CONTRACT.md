> Current repair includes cameras plus the source-observed hero translation/spin correction within F380–396. The immutable measurement records exact changed motion frames and preserved-state hashes; no non-camera equality is claimed for those declared frames. All other owners, control local transforms, geometry, assets, finishing and audio remain unchanged. Final scope is read from the actual measurement/request.

# Declared camera replacement — prepared implementation

This adapter accepts the exact ordered replacement set shared by the final authorized request, immutable measurement and bound proof. No frame ranges or retained/replaced counts are hardcoded. The prepared scope is **F1–56, F66–72, F84–99, F144–166, F246–265 and F380–454: 197 output positions**, leaving257 retained positions; final evidence must come from the new measurement. The earlier81-frame measurement has been superseded and must not be bound as the final repair. The parent full-film source is `737e1aab3d330730a2f4befe2941b16c7b578d56`, request `uphill-e06-environment-production-454`. The revised source/request are bound only after their actual bytes are committed. No rendering, dispatch, assembly, visual approval or master freeze was performed while preparing these tools.

## Four small responsibilities

| File | Responsibility |
|---|---|
| `bind_camera_proof.py` | Bind the already measured comparison to final committed request/source bytes; never evaluate Blender |
| `camera_replacement_contract.py` | Validate the proof, unchanged-source basis and preserved producer evidence; shared by collection and freeze |
| `assemble_camera_replacement.py` | Fetch explicit successful original/revised artifacts, verify every PNG/receipt, merge exactly once, encode with A01 |
| `uphill-camera-assembly.yml` | READY-selection push trigger plus optional manual Ubuntu24 assembly workflow; no geometry render, retry, cancellation or producer discovery |

Persist these beside `recover_environment.py` and the original `render_source_contract.json` under `production/environment_recovery/`. Keep proof/selection data outside `uphill/` so adding producer metadata does not change the worker source-hash closure. The freeze directory needs the identical `camera_replacement_contract.py` beside its utility.

## Measurement and final binding

The raw measurement is `uphill.camera-scope-measurements/v1`. Its method is exactly:

`pinned baseline audit + one revised454 replay; baseline replay only for changed-native frames`

The original full-state hash for every frame comes from the pinned E06 audit. The revised source is evaluated once for all454 positions. On equal-full-state positions outside the replacement scope, `DERIVED_FROM_EQUAL_FULL_STATE_SHA` explicitly records why the baseline non-camera payload need not be replayed. On the changed positions, `REPLAYED_BASELINE` records an actual baseline evaluation, reproduces the pinned old full-state SHA, and requires old/new non-camera SHA equality. No method label claims a second full baseline audit.

The validator checks the original audit bytes, revised audit bytes, all454 ordered proof rows, exact matching scope, and raw measurement/generator/patch hashes. It rejects a changed native frame outside scope or a undeclared non-camera mismatch. It also verifies unchanged executable source outside the two permitted modules; identical scene AST outside `evaluate`; identical equivalence AST outside `load_equivalence`; unchanged geometry/material/asset/finishing source bytes; unchanged finishing fonts and bundled rights. The exact camera diff is recomputed from old/new scene bytes. This is the concrete reviewed camera and explicit launch-motion source relation, not a claim that transform hashes alone cover arbitrary static-mesh edits.

After the final scoped request and revised audit are committed, run:

```bash
python pipeline-audit/environment-recovery/bind_camera_proof.py \
  --source-root production-repo \
  --measurements pipeline-audit/e07-camera-scope/CAMERA_SCOPE_MEASUREMENTS.json \
  --generator production-repo/production/camera_replacement/measure_camera_scope.py \
  --patch pipeline-audit/e07-camera-scope/camera_patch.diff \
  --output pipeline-audit/camera-final-binding
```

The helper checks every bundle byte against the actual committed git object. It writes a technical proof, source contract, untouched raw measurements/generator/patch, and a **PENDING** replacement-artifact selection template. Its `status: PASS` means only the technical comparison passed; `visual_status` remains `PENDING_ACTUAL_FILM_REVIEW`. A final metadata commit may preserve the previously measured world source, but cannot change its measured bytes.

The scoped request path is `uphill/camera_repair_request.json`, stage `scoped-repair`, with the exact declared outputs partitioned once. Its audit path is `uphill/camera_repair_equivalence_manifest.json`. One worker owns the freshly baked packed scene and full454 interaction export. Each held alias has its own finished frame/receipt entry, with its representative earlier in the same worker. Set `retain_native: true`; the collector rehashes those native representatives.

## Explicit producer selection and merge

The original selection still contains one actual successful artifact for each of the20 original jobs. The replacement selection contains one actual artifact per scoped job. Both selections require real artifact ZIP SHA, artifact ID, run, attempt, workflow SHA and successful numeric workflow job ID. There is no latest-artifact search or relabelling of an old run. The replacement selection pins the concrete technical proof and original selection SHA.

The collector checks each selected attempt/job and artifact through GitHub, verifies ZIP SHA/CRC/safe paths, and validates original receipt bytes, source/request closure, exact frame assignments, PNG SHA/dimensions/finish metadata, native representative SHA and alias consistency. It compares alias state signatures within their actual producer, not across different Blender runtime versions. A producer whose workflow SHA differs from its checked-out render source requires its separate immutable render-source attestation. Raw receipts and raw timelines are never rewritten.

Each replacement position is assigned exactly once. Every other position retains the baseline producer and exact finished-image hash. Superseded baseline rows remain explicit in the provenance. Finished PNGs receive no second title/subtitle/impact/blur pass. Encoding uses the existing same-parameter FFmpeg helper with the exact already selected A01 audio; audio remains unauditioned.

## Revised native handoff and freeze

The source ZIP contains the **revised** packed scene and full454 interaction timeline, revised native source/fonts/rights, raw old and revised receipts, both selections, both source contracts, the pinned old audit and comparison source, the measured proof/generator/patch, and both request identities. It excludes reference media and actor-candidate code. The candidate's authoritative `source_commit` is revised; its `request_id` remains the original parent full454 request. `replacement_request` is separate. The top `run_id` is the actual collector, while every producer row retains its real run/attempt/artifact/source identity.

`CAMERA_REPLACEMENT_PROVENANCE.json` is pinned by candidate and assembly JSON. The revised archive worker must supply the actual packed scene and all454 export; an old archive cannot be substituted. The freeze extension revalidates this exact proven mixed-source relation, links each final frame hash to the appropriate untouched receipt, and pins the complete producer/proof/request relation in the review identity. It does not download/re-render PNGs or perform another semantic audit.

The output remains `PENDING_ACTUAL_FILM_REVIEW`. Root must review the actual assembled whole film and fill the exact hash-pinned review JSON before freezing. Pending/failed reviews and reviews of different movie bytes are rejected. Environment freeze does not require perceptual audio approval and records `audio_not_auditioned`. Movie/preview packaging remains separate.

## Push-triggered assembly

The workflow supports manual dispatch and a narrow push trigger on branch `pip-uphill-environment-20261214` when `production/camera_replacement/final/camera_replacement_selection.json` changes. For push events the paths are fixed. A resolver reads the committed READY baseline/replacement selections and proof from the checked tools checkout, verifies their hashes and pending-visual technical status, and derives the exact revised checkout SHA from those bytes. Inputs are passed as environment values and validated before use; no shell command embeds event text. Merely committing a PENDING template does not satisfy the resolver. This trigger performs collection/encoding only, never rendering or visual approval.
