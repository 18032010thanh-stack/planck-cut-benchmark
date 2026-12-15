# V02 native1080 cross-run assembly

`assemble_native1080.py` joins explicitly selected original native 1080×1920
frames at exactly 24 fps. It supports a consecutive range within one shot and
the complete 1,086-frame timeline. Its output is a technical intermediate for
actual visual and motion review. It does not change the original canary,
environment, actor, contact, or final-quality flags.

## Select immutable producers

The selection JSON uses schema `CAR_V02_NATIVE1080_SELECTION_R01` and contains:

- `kind`: `NATIVE1080_SHOT_REVIEW` or `FULL1086_NATIVE1080_TECHNICAL_INTERMEDIATE`.
- `admission`: `EXACT_NATIVE1080_PRODUCERS_FOR_TECHNICAL_REVIEW`.
- `source_sha256`: the original V02 SHA-256
  `e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6`.
- `source_frame_count`: `1086`; `profile`:
  `{"width":1080,"height":1920,"samples":32,"fps":24}`.
- `shot_registry_sha256`: SHA-256 of the selected `VIDEO_02_SHOTS.json`.
- `frames`: exact sorted consecutive source frame numbers; a full film requires
  every integer from 0 through 1085 once.
- `source_groups`: explicit group ID, GitHub run ID, full commit SHA,
  selected `frames`, `record_artifact_ids`, and `image_artifact_ids`.
- Each group's `run_attempt` must equal the actual chunk receipt. Historical
  `V02_GITHUB_NATIVE_CHUNK_RECEIPT_R01` receipts omit it: use JSON `null`, never
  invent attempt 1. New sequence and entry receipts record the real attempt.
- `final_video_pass`: `false`.

Artifact IDs select immutable files, not the latest run or current branch.
The assembler fetches each selected artifact's actual metadata, requires its
run and commit to match, checks the downloaded size/digest/ZIP CRC, and derives
an integration manifest containing the exact original per-frame hashes. Extra
frames inside a selected archive are not automatically selected. A duplicated
selected record or image is rejected, even when its bytes happen to match.

Run on the honest GitHub executor with a read-only `GH_TOKEN` and a source-pinned
selection hash. Both output directories must be fresh:

```bash
python -m car_references.video02.qa.assemble_native1080 \
  --selection car_references/video02/qa/native1080_selection.json \
  --expected-sha256 THE_REVIEWED_SELECTION_FILE_SHA256 \
  --output v02_native1080_delivery \
  --work v02_native1080_work
```

The program performs no Blender render and accepts no decoded preview or
upscaled 720p image. Encoding has no scale, interpolation, speed-change, or
frame-substitution filter. It checks every output timestamp and fully decodes
the resulting video. It retains all original frames in their original order.

## Original source and authored content

Every selected frame must have its original native receipt, completed original
chunk result, actual native RGB PNG, source request, and copied source snapshot.
The pinned Blender build is `32f5fdce0a0a`; the recorded profile must be Cycles
CPU, 32 samples, four threads, OpenImageDenoise, and 1080×1920. A successful
process or workflow alone does not admit a frame.

Each original source snapshot is checked against that frame's input catalog.
The frame's historical shot bounds and role list must match the selected source
registry, while unrelated later code changes do not invalidate an explicitly
selected historical producer. Original asset import hashes are checked against
that producer's original manifest and input catalog. The assembler does not
download asset payloads or packed scenes and does not claim to have rechecked
those large files locally.

Known single-actor schemas map narrowly to their original driver or passenger
role. They cannot satisfy a shot requiring both characters. Composite receipts
use `CAR_V02_COMPOSITE_ACTORS_R01`, an `actors` list with explicit `role`, frame,
source SHA, drawing ID, artwork SHA, positive native curve count, and
`source_images_in_scene:false`, plus `required_roles` and `constructed_roles`.
Construction is verified separately from visibility, acting, or contact quality.
Unknown actor schemas require an explicit verifier extension.

S05 retains its five original prop contacts and original seat support contract.
Other shots keep their own contact evidence; the assembler does not invent five
contacts for an airborne entry pose. Native typography must remain editable
font objects. Receipts declaring missing actors, title, or dialogue are rejected.

The historical F126 run49544438129 deliberately used a separate F126 render
request. `native1080_legacy_f126_binding.json` retains the exact original
dispatch and runner bytes from commit86ce237b837057ca394e90157a9c42d2c519c575.
Their Git blob identities and both request hashes are checked. This bounded
historical case is not a general exemption for mismatched requests.

Successful selected frames may survive an incomplete or failed neighbouring
frame in a chunk. The original chunk's result list, failure state, and false QA
flags remain in the immutable proof. Selecting a successful frame never turns
the whole producer chunk into a success.

## Outputs and private audio

The delivery folder contains a silent MP4, `ASSEMBLY_RECEIPT.json`,
`FRAME_PROVENANCE.json`, and `IMMUTABLE_NATIVE_PROOFS.zip`. The proof bundle
contains the exact original frame/chunk receipts, source selection, original
source bytes deduplicated by SHA-256, and an exact file index. Historical source
bytes are inert verification inputs and are never imported or executed.

Upload the small delivery folder as the assembly artifact. Keep the original
private source video local. The private finisher accepts only a verified full
1,086-frame intermediate and its matching proof bundle:

```bash
python -m car_references.video02.qa.finish_native1080_private_audio \
  --video VIDEO_02_NATIVE1080_FULL1086_SILENT.mp4 \
  --receipt ASSEMBLY_RECEIPT.json \
  --bundle IMMUTABLE_NATIVE_PROOFS.zip \
  --source /authorized/local/original_V02.mp4 \
  --output /authorized/local/VIDEO_02_NATIVE1080_ORIGINAL_AUDIO.mp4
```

Use the exact assembler, PNG helper, strict media verifier, and historical
binding recorded by the GitHub assembly. The finisher checks the original
record/source chain again and binds the unchanged encoded video to the prior
GitHub PNG verification. It explicitly does not claim to recheck absent native
PNGs on the local machine.

Audio is copied with the existing strict media functions. No `-shortest`, tail
trim, resampling, or video re-encoding is used. Codec, sample rate, channels,
packet bytes, timestamps, durations, priming, and audio tail must match the
original. Encoded video packet hashes must also remain unchanged. The result
retains `final_video_pass:false` and zero full-video QA rounds until actual
full-film image, motion, and listening reviews have been completed separately.

## Bounded validation performed

The actual historical native S05F126 and S07F156 PNGs, receipts, and copied
sources pass the new verifier. A deduplicated F126 proof bundle survives a local
record/source round trip. The actual 720p S05F102 producer is rejected. Corrupt
PNG data, a consistently rehashed wrong source identity, duplicate frames,
missing full-timeline frames, a one-actor receipt for two required roles, and a
shot passed to the full-film audio finisher are rejected. A one-frame encode of
the actual native F126 image preserves its1080/24fps grid; declaring two frames
for that movie fails. These are bounded local checks, not a new GitHub assembly
or a completed V02 film.
