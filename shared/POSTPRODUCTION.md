# Shared finishing for the independent A/B renders

Both variants use the same measured effect timings, title, captions and supplied
AAC soundtrack. Every scene pixel and every character plate comes from that
variant's own Blender scene. `finish_video.py` never reads reference picture
frames. The separate measurement utility reads reference frames only to record
scalar timings and intensities.

## Exact observations and reconstruction choices

- Hero opacity increases by approximately0.1 perframe141–150 over the warehouse.
- The background changes from warehouse to park by approximately0.1 perframe152–161.
- The renovation wash affects the scene, title and captions together357–367.
  Frames364–365 are solid RGB252 white. Exterior begins367 under the fading wash.
- The ending589–597 is a black/gray impact burst with expanding radial wedges.
  It is not an ordinary global white fade. The title remains black/yellow and
  normal scene color returns598. Pairs589/590,592/593 and595/596 are repeated.

`reference_effects.json` records the scalar measurements and identifies inference
separately. The source impact shader cannot be established from the MP4. The
reconstruction uses posterization of each candidate's own scene plus newly drawn
radial wedges. That shader difference requires visual review and is explicitly
listed in the finishing receipt.

## Required auxiliary Blender passes

Run these once pervariant on GitHub at the same native1080×1920 size and sample
quality as the main render. Do not add them to every foundation-probe job.

| Output | Content |
| --- | --- |
| `hero_plates/frame_0141.png` … `frame_0161.png` | Isolated animated hero, S08 camera, RGBA with transparent background; keep normal lighting |
| `park_plate_0155.png` | Clean park from the same S08 camera, actor hidden |
| `warehouse_plates/frame_0155.png` … `frame_0161.png` | Continuation of the S07 camera and warehouse, RGB |

V1's builder exposes`--hero-plate-only`; V2 exposes`--hero-plate`. Use the
authoritative builder help to confirm the flag. A main job containing155 or a
dedicated auxiliary job may produce the passes. Preserve them as artifacts and
include them in the final variant package. These passes supplement all599 normal
frames, which remain required.

For diagnostic comparisons the finisher also accepts a static own-render
`hero_plate_0155.png`. Its missing subtle idle motion is reported. Missing outgoing
warehouse plates use the variant's own154 endpoint and report a seven-frame
camera hold. These fallbacks are not evidence of a matching final transition.
Missing actor or park plates cause an error; the finisher never silently replaces
the two-stage transition with a generic whole-image dissolve.

## Finish command

```bash
python shared/finish_video.py \
  --picture-master /absolute/path/V1_picture_master.mp4 \
  --reference-audio /absolute/path/supplied_reference.mp4 \
  --hero-plates /absolute/path/V1_aux/hero_plates \
  --park-plate /absolute/path/V1_aux/park_plate_0155.png \
  --warehouse-plates /absolute/path/V1_aux/warehouse_plates \
  --variant V1 \
  --output /absolute/path/VIDEO_V1_HYBRID.mp4
```

Use V2's independent master and passes for the second command. If all passes sit
beside the picture master with the names above, explicit plate arguments can be
omitted. Plate dimensions and transparency are checked; plates are not stretched.

The full R10 preview exposed a visibility-keyframe error: an RGBA pass contained
the park while the purported clean park retained the hero. Having an alpha
channel was insufficient. `inspect_auxiliary_picture` now rejects excessive
opaque coverage in an isolated hero, absence of the red hoodie, and substantial
red-hero pixels in a clean park. Known incorrect actual R10 plates are regression
fixtures. These project-specific checks supplement direct viewing of corrected
passes; they do not certify pose, camera or perfect isolation.

Caption boundaries were measured again at exact frame intervals. ASS timestamps
are floored to centiseconds to prevent an exact24fps boundary rounding into the
next frame. A real rendered caption probe calibrated the nominal font size from54
to78: the reference Nah white glyphs measure97×37native pixels; the earlier font54
gave66×24native-equivalent pixels. Font contours remain an approximation to the
unidentified original typeface.

## Order and validation

The bounded-memory stream applies actor/background transitions and the impact
effect first. FFmpeg then adds the newly typeset title and captions. The measured
renovation white wash is applied last so that it also washes typography. The full
599-frame stream is encoded once during finishing. A separate stream-copy mux
keeps the complete25.007891-second AAC tail; it does not shorten audio to the
24.958333-second picture stream.

The receipt verifies599frames,24fps,1080×1920, full-file decoding and identical AAC
packet hashes. It records every auxiliary plate hash, the effect spec hash and
known reconstruction differences. Its status remains
`TECHNICAL_PASS_REQUIRES_VISUAL_QA`.

`tools/test_post_effects.py` performs a cheap synthetic599-frame technical test:
linear hero/background blend values, exact white wash including a title marker,
unwashed title during impact, repeated impact pairs and return to normal color.
Synthetic files are named as tests and never presented as Blender evidence.
