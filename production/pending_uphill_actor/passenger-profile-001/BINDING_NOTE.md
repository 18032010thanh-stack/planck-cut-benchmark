# U01 older-passenger profile — separate visible fragment

**Decision:** the existing `stern_100` and `listen_320` drawings cannot faithfully
supply F1. Both include two-eye arrangements, different nose/cheek contours and
teeth/open-mouth expressions. Mirroring or narrowing either would not produce
the source's single visible lid, projecting nose, squared chin and clipped gray
crown. `passenger_profile_001(ink)` is therefore a separate static drawing.

## Source and scope

Original **F1, t=0**, was viewed with `video_view` at 1080×1920. The passenger
fills the left foreground and faces right. His rear head and ear lie outside
the frame; no far eye is exposed. The visible expression is a heavy lowered
lid and narrow neutral mouth. No additional facial motion is established.

F26 was not needed to determine that a different drawing is required. This
candidate records the F1 exposure only; it does not claim that every frame
through F26 has an identical expression. Its intended view domain is U01.

The function includes only the visible head/neck fragment. It keeps the existing
passenger palette exactly: `c78f82/ae766d/d69e90` skin and `696159/80756b` hair,
with `0d0908` ink. No far eye, unseen ear, full back/crown completion, polo,
arms, scene placement or actor animation is added. It does not change the
existing passenger module, DreamHost, Dream Guest or a shared face function.

## Binding guide

- Existing recorder/API: `passenger_profile_001(ink)` emits `ink.p` paths under
  `push/pop`, compatible with later `stage.meshink.Cel` use.
- Neck/collar origin `(0,0)`; +X screen right, +Y down; one normalized unit is
  200 authored units.
- Approximate source neck/collar guide: **(94,1152)** at 1080 resolution.
- At that visual guide scale, one authored unit is approximately two source
  pixels. The nose tip is local **(.515,−.508)**, approximately **(300,949)**;
  visible eye guide **(.235,−.665)** is approximately **(188,886)**.
- Unfinished left crop seam is local **x=−.235**. It must stay outside the
  actual image. If later framing exposes the seam or hidden head region, this
  partial drawing is insufficient; do not mirror it to invent completion.
- The later polo/seat adapter owns the neck overlap and actual camera/root
  transforms. These numeric guides are drawing references, not anatomy or a
  second placement controller.

Path-command checks cover invocation, syntax, opaque colors, balanced transforms
and exact palette compatibility with the current passenger candidate. No pixel
or native visual review is claimed. No workflow, local render, scene objects,
production edits or integration occurred. Environment freeze and Dream Master
remain prerequisites for later film binding.
