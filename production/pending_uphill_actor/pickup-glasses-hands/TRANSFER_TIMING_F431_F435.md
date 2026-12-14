# Glasses transfer: exact F431–435 observation

**F434 (18.041666667 s) is the first unambiguous fully off-face frame.**
The original video was inspected at 24 fps, 1080×1920, for all five consecutive
frames F431–435. F430 was unnecessary. No audio was requested.

| Frames | Visible hand / glasses state |
|---|---|
| F431 | Upright hand at the temple; white glasses still at worn eye height. |
| F432–433 | Same visible lowered near-face pinch pose. Eyes are exposed above the rim; the frame still overlaps the lower face. |
| F434–435 | Same visible detached chest-level pose. Hand and prop move down-left, with the forearm approximately horizontal. |

Thus the existing `temple_pinch_432` exposure also covers F433, and the existing
`held_435_454` view can start at **F434**. The adjacent F433/F434 boundary shows a
discrete pose change, without a visible intermediate drawing, extra white-glasses
copy, or motion trail. The tan/soot eye outline remaining on the face is not a
second white-rimmed prop. These are visual exposure observations, not a claim
that compressed frames are byte-identical.

For the requested placement inputs, the F433 wrist/forearm join proxy is about
**(756,1205)** and palm center **(744,1092)**. At F434 they are approximately
**(559,1476)** and **(385,1441)**. This gives a down-left displacement of roughly
(-197,+271) px for the wrist proxy and (-359,+349) px for the palm. These are
manual visible-shape guides, with about 20–25 px uncertainty, not hidden joints.
The JSON records visible prop bounds and temple tips as well.

The exact held grasp is obscured by fingers and subtitles, so it remains null.
F432–433 also do not establish the exact 3D release from the nose/ear: projection
still overlaps the face. If the implementation needs a parent switch, beginning
hand ownership with the first lowering at F432 is an explicit implementation
inference; **the fully detached drawing exposure is source-pinned to F434**.
Draw only one prop and do not invent a smooth intermediate or trailing copy.

Source: `sediment://file_00000000d7ec82128de107385f917a98`, SHA-256
`83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8`.
Only this JSON and note were added. Existing actor drawing, scene and timeline
files remain unchanged.
