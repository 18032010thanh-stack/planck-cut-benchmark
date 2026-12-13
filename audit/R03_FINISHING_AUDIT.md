# R03 — timeline, effects and supplied audio audit

## Scope and status

This audit reviews the existing V2 finishing implementation and compares the preserved soundtrack directly with the user-supplied reference. It does not claim the R03 finished video exists or has passed playback/listening QA. No reference picture is used as a deliverable image.

## Soundtrack identity: verified

`qa/r03/source_audio_verification.json` records the direct check between the attached original MP4 and `shared/audio/REFERENCE_AUDIO.m4a`.

- Reference SHA-256: `edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4`.
- Audio file: 405,547 bytes; SHA-256 `920991e756ad45972bc2e731214ac6e107052752cef38a8fc9be766b1db50202`.
- All 1,077 AAC packets have identical payload, PTS, DTS, duration, size and priming metadata in the reference and retained audio file.
- Packet payload hash: `SHA256=f7ba047c93d30e948f44305e006c7c5c7c10b0d03634a3d75e1b64ed61e38edd`.
- Packet timing hash: `57f764481f0a47154f656a7a45313f98e6f088a8627dc522ab2a2e2855d6faf3`.
- AAC is stereo 44,100 Hz. The original video is 599 frames at 24 FPS, 1080×1920; its video stream lasts 24.958333 seconds. The audio lasts 25.007891 seconds.

The short audio tail is part of the supplied source. The current finisher correctly performs a separate stream-copy mux after the 599-frame picture encode, without `-shortest`. Verify the same packet identity against the finished MP4, then inspect actual playback and listen for sync, cuts and the high-five impact. Hash equality establishes preservation, not overall audiovisual quality.

## Effects that can be retained

The finishing implementation is in `shared/finish_video.py`, `shared/tools/post_effects.py` and `shared/reference_effects.json`. It accepts only the project's own picture master and independently rendered native plates. Reference observations are scalar timing/compositing parameters, not copied source images.

| Span | Existing implementation | Direct output check still needed |
|---|---|---|
| F141–150 | Ten-frame hero-only alpha ramp over own warehouse pictures | Correct hero isolation, facial view, no accidental background/shadow plate contamination. |
| F152–161 | Ten-frame warehouse-to-park background fade while hero remains opaque | Camera continuity and clean park alignment; see the outgoing-camera issue below. |
| F357–367 | Pale-white wash after title/captions; full white F364–365; exterior begins F367 | The flash must include the title and captions while preserving exact cut/recovery timing. |
| F589–597 | Scene-only negative/positive posterization and procedural radial impact wedges; repeated pairs 589/590, 592/593, 595/596 | Real palm contact at F589, legibility, title unchanged, normal scene restored F598. |

The impact implementation explicitly approximates the source's unknown shader. Inspect the actual final frames rather than assuming the procedural pattern is visually equivalent.

`render_auxiliary()` requests 21 RGBA hero frames (141–161), one clean park plate and seven warehouse tail frames (155–161), totaling 29. The current semantic checks catch swapped passes and gross red-hoodie contamination but do not certify camera or facial appearance. Preserve native dimensions and transparent alpha for the hero sequence; no implicit resize is accepted.

The supplied Montserrat and Luckiest Guy files match both hashes in `shared/fonts/FONT_MANIFEST.json`. Typography can therefore be reproduced without a font download. Caption boundary conversion uses floored ASS centiseconds to keep source-frame changes from drifting to the following frame; the final encoded result still needs a boundary check. The `BRO!` cue begins at F366, timestamp 365/24 seconds, under the flash.

## Issue discovered: warehouse tail camera actually freezes

At the time of this audit, `build_v3.render_auxiliary()` requested `install_camera(..., 'S07', range(118,162))`. However, `camera_motion_v3.prepare_motion()` supplied its last S07 key at F154, and `at_frame()` clamped every later frame to that key. As a result, the seven nominal continuation plates were all rendered from the held F154 camera. Merely having seven valid plate files did not establish camera motion.

Recommended correction, owned by root: continue the S07 trajectory through F161 using a bounded, explicitly inferred tail based on the existing slowing motion. Preserve the accepted trajectory through F154. Verify the native camera matrices vary across the intended tail and inspect the final fade. If source evidence instead supports a deliberate hold, document that decision truthfully; do not label held camera plates as recovered continuation.

This issue was reported before full production. The auditor did not change camera source.

## Issue discovered: source cut at F185

Direct decoding at indices 182–186 showed:

- F183 and F184: smiling medium park view.
- **F185**: first wider grimacing entry view, with the changed road/background composition.
- F186 and F187: continuation of that entry view.

The source board used for private inspection is `effects_reference_review/source_boundary185.jpg` in the working audit area. It is private reference evidence and is not published in this public repository.

At discovery, `film_actors.STATES` correctly began `S09_FRONT` at F185, but both `cameras_v3.SHOTS` and `shared/reference_spec.json` described S08 as 155–185 and S09 as 186–199. That pairing would place the grimacing S09 drawing in the S08 environment/camera for one frame. Root should align the shot schedules to S08 155–184 and S09 185–199, deliberately update the S09 camera time origin and relevant placement conditions, then review F184–186. Do not shift the entire subsequent timeline.

The finding is based on decoded source frames, not a guessed scene boundary. No camera/schedule file was changed by this auditor.

## Root corrections and native verification

Root subsequently implemented both corrections in the working R03 source: the S07 tail now has a continuation key at F161, and the camera/shared schedules agree on S08 ending F184 and S09 beginning F185. `qa/r03/native_auxiliary_check.json` records the subsequent native check; `qa/r03/check_auxiliary_native.py` is its reproducible checker.

The checker uses the actual production auxiliary setup and replaces only the nested render/file callback with inspection. It generated no PNGs or `.blend` files and called no image renderer. All 29 intended states were evaluated:

- All 21 isolated hero states contain exactly 47 visible authored curve objects, no environment geometry, and transparent-film configuration. No alternative speech mouth state is accidentally shown during this teeth/grin interval.
- The clean park state contains 93 visible environment objects and no authored character objects.
- All seven warehouse states contain 376 visible environment objects and no authored character objects.
- Hero and park camera matrices agree. All six adjacent warehouse-tail intervals have nonzero camera-matrix change, about 0.01623 in their largest component, so the old hold is absent.
- The camera shot resolver and the shared schedule place F185 in S09, with complete once-only coverage of frames 1–599.
- No source bytes changed during this native check; the report captures all source hashes.

These results establish native setup and timing consistency. Alpha pixels, facial appearance, visible fade motion and final compositing still require the actual GitHub renders and finished MP4.

## Full-delivery acceptance

Retain the current finisher's strict requirements: all 599 picture frames, all 29 own-render auxiliary plates, exact native dimensions/FPS, source-bound provenance, verified fonts, matching AAC payload and timing, and successful complete-file decoding. The preview flag labels a candidate; it does not itself reduce resolution. A full native preview that passes final QA can supply the exact picture master for final finishing, avoiding a redundant 599-frame render.

Final visual/audio status stays pending until the actual completed MP4 is inspected. The audio checks in this audit are already reusable because they bind the immutable reference and retained soundtrack, independently of later character or environment source changes.
