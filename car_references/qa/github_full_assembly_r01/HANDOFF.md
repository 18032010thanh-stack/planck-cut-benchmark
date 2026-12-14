# Full Video 1 GitHub assembly hook

The four new infrastructure files are ready for integration. They do not change either active render workflow, the canary generator, any native scene, or the existing strict assembler. Use `generate_full_direct_workflow.py` only when publishing an explicit ordinary full0..622 `env_full` or `final` request at native1080×1920 with saved scenes. It appends one dependent standard Ubuntu24.04 assembly job after every render job succeeds.

## Native source and output contract

The dependent job collects only the same repository/run/attempt's exact plan, frame and receipt artifacts. It checks GitHub ZIP digest and size, CRC, safe paths, identical plan bytes across jobs, immutable plan identity, successful native results, Blender archive/binary pins, runtime-bound receipt hashes, exact frame coverage and PNG bytes/profile. The existing strict actor verifier and whole623-frame timestamp/decode checks remain mandatory.

The product is `VIDEO_01_SILENT_INTERMEDIATE.mp4`, a26-sample contact sheet, a complete immutable receipt ZIP, and a source manifest that preserves every original frame hash and job/run/attempt. Encoding uses H.264 CRF12,24FPS, no interpolation. This is a visually conservative compressed intermediate, not mathematical lossless encoding; compression appearance still needs review. The status remains `TECHNICAL_PASS_SILENT_INTERMEDIATE_NOT_FINAL`, with visual/motion/final acceptance false and zero completed full-film QA rounds.

No original video or audio is accepted by the GitHub job. `finish_v01_private_audio.py` runs locally only, verifies the authorized private source SHA, accepts only a final-stage actor intermediate, rechecks its complete native receipt/actor chain, and copies encoded video plus original audio packets. It proves audio payload, timing, duration and priming data, and proves that the mux did not change encoded video packets. It does not upload private media or certify perceptual audio/visual acceptance.

## Validation completed

`audit_hook.py` passed34 negative cases, standalone generation with PYTHONPATH unset, exact unchanged AT canary workflow bytes, a genuine existing AM runtime/receipt chain, unsafe ZIP cases, fully pinned actions, and the actual FFmpeg contact-sheet filter using existing GitHub-rendered PNGs. No local Blender render or AI image was made. `PREFLIGHT.json` records exact code hashes and the fixture identity.

Actual623-frame GitHub assembly, a real final actor receipt bundle, and the final private audio mux remain pending the corresponding production render. Their success is not inferred from offline preflight.

## Separate environment review reuse

This hook is intentionally one immutable native plan, appropriate for the full actor production run. Existing accepted environment frames span AF/AL/AM/AO/AU. They will use a separate explicit frame-scoped integration manifest and review assembler; they are not forced through this full single-plan hook and are not mislabeled final. A newer global source commit alone is not a reason to rerender unaffected environment frames.

## Publication

Publish the files in `FROZEN_FILES.json` with a necessary source checkpoint. Do not install the dependent job into a canary workflow. After publishing a full request, use the new generator in place of the ordinary generator once for that full request; the resulting direct workflow retains its request/matrix digest binding and adds the dependent assembly job. Download the compressed intermediate, contact sheet and immutable receipts for review, instead of expanding another623 local PNGs.
