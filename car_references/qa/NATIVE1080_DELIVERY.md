# V01 native1080 assembly

These tools combine original native 1080 × 1920 actor frames from one or more
GitHub producer runs. They preserve each producer's commit, attempt, immutable
plan, reviewed environment scope, actual PNG hash and native runtime receipts.
720p previews, upscaling and interpolated frames cannot enter this path.

## Selection and encoding

`prepare_native1080_selection.py` accepts a source-controlled request containing
the repository, source SHA, exact run and attempt, and selected frame list for
each producer. Its workflow must pin the request bytes in
`CAR_NATIVE1080_SELECTION_REQUEST_SHA256`. All source groups together must cover
the requested consecutive timeline exactly once.

Use schema `CAR_V01_NATIVE1080_SELECTION_REQUEST_V1` and profile
`{"width":1080,"height":1920,"samples":32}`. Both kinds use `frame_count:623`,
`fps:24` and the existing V01 reference SHA256.

- `NATIVE1080_ACTOR_SHOT_REVIEW` needs `shot_id`, an `original_frame_range` inside
  that source shot and its exact `selected_frame_count`. It accepts genuine
  native1080 actor canary, motion or final-stage producers.
- `FULL623_NATIVE1080_ACTOR_INTERMEDIATE` needs range `[0,622]`, count623 and no
  shot ID. Every selected producer must use stage `final`.

Producer groups contain `id`, `git_sha`, `run_id`, `run_attempt` and sorted
`selected_frames`. Select successful original frames from their actual producer
attempt. If only one job is rerun, retain other frames' original attempt; do not
relabel the entire film as the latest attempt. Individually valid outputs of
failed jobs keep their original failure status and an explicit recovery scope.

The preparer derives actual artifact and frame hashes only within that bounded
selection. It copies the producer's original gate/display source as inert QA
data, checks its source catalog and invokes `assemble_native1080.py`. Verified
plan/receipt downloads are reused within this operation to avoid duplicate
transfers. H.264 encoding uses CRF12 at24fps with square pixels and no scaling or
motion interpolation. It is visually compressed, not mathematically lossless.

The output includes a silent MP4, exact frame provenance, an assembly receipt
and a separate bundle containing all original JSON receipts, plans and source
copies. Native display-pass pixels are verified during assembly and remain in
the original pinned GitHub receipt artifacts. Preserve those artifacts before
their expiry if their pixels will be needed for future independent replay.

## Private audio and QA

`finish_native1080_private_audio.py` runs locally after full623 assembly. Pass
the silent video, assembly receipt, producer bundle, authorized original V01
reference video as `--source`, and a fresh output filename. It verifies the
original source SHA, immutable cross-run record chain, exact video timeline,
unchanged encoded video packets and byte/timestamp-preserving audio copy. It
never uploads source media and does not trim the AAC priming or tail packets.

The finisher must use the same assembler/media verifier bytes recorded in the
assembly receipt. It rechecks the immutable record chain and the unchanged
encoded video; it does not claim that absent original PNGs were checked again
on the local host.

**A producer stage named `final` describes native production settings. It does
not certify visual acceptance. A successful assembly or private mux also does
not certify final QA.** Every output explicitly retains `final_video_pass:false`
and zero full-video QA rounds. Complete the separate image, motion/contact and
whole-video/audio reviews before labeling a delivery final. A bounded shot
clip cannot satisfy the full623-frame requirement.
