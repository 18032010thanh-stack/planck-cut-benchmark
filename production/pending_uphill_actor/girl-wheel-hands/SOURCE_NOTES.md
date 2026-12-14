# Girl upper-wheel grasps — two standalone views

`candidate.py` contains only `near_wrap_246_265(ink)` and
`far_wrap_246_265(ink)`. These issue authored path commands through the existing
ink API. They create no actor, wheel, forearm, scene, adapter, frame dispatch or
animation. Environment and Dream/Character Master gates still precede use.

## Source and reuse decision

Exact original F246 (10.208333333 s) and F265 (11.000000000 s) were inspected with
Video Tool at 1080×1920. The two hands retain their respective hook shapes at the
sampled endpoints while their image positions move slightly left. No intervening
finger animation or exact exposure boundary is inferred from these two frames.

`ink.hand(kind='grip')` is a compact closed knuckle block, and
`figure.palm(kind='catch')` has short opposed curls. Neither supplies the source's
long descending fingers, visible rim gap and different near/far silhouettes.
Rotation or mirroring would not create those views. These candidates therefore
reuse `ink.push/pop/p` and the existing identity palette, with two small manually
authored contours. No sampled pixels, contour extraction, AI image or tracing
operation was used.

The near view has a broad sloping back of hand, long staggered hooks and a small
opposed segment beside the adjacent hand. The far view is narrower, with upright
outer curls and a short diagonal thumb segment. Near/far name the visible views;
they do not assign anatomical left/right. Only the visible part of the far thumb
is supplied; its termination overlaps the near hand/rim and must stay occluded.
No hidden finger or nail detail is added.

## Origins, scale and placement guides

Origin `(0,0)` is the visible wrist/forearm connection, not the rim grip. Axes are
screen +X right, +Y down. **1 normalized unit = 200 drawing units**; each function
applies that conversion once. Placement, obliquity and uniform size are external.
The view itself is already authored; do not mirror it to invent a new hand view.
The short wrist closure is fill-only so an existing explicit-color forearm can
meet it without a bracelet-like seam.

Existing source placement measurements, in 1080×1920 pixels:

| Guide | F246 | F265 |
|---|---:|---:|
| Near wrist | (294,977) | (282,979) |
| Near palm | (231,946) | (220,947) |
| Near rim region | (232,978) | (221,979) |
| Far wrist | (171,993) | (158,992) |
| Far palm | (109,934) | (99,932) |
| Far rim region | (118,939) | (108,936) |

These are manual visible guides from `pickup-girl-placement`, not bone centers
or metre-space surface contacts. A provisional drawing-size guide is about
**2 source pixels per authored drawing unit**. With the F246 wrist origins, this
corresponds to near-palm normalized offset `(-.1575,-.0775)` and far-palm offset
`(-.155,-.1475)`. Final size/depth must follow the actual frozen camera and rim;
these numbers do not authorize a screen-only attachment.

Native rim occlusion must remain real. The inner palm/hidden thumb portions sit
behind the relevant rim/near hand, while the observed curling fingers are seen
in front. These drawings alone do not establish that depth ordering or physical
contact. Do not paint a black wheel patch into the art to hide a staging error.

Palette is copied unchanged from `uphill_identity_drawings_candidate.py`:
`G_SKIN=f2c9ba`, `G_SHADE=eeb09b`, and the existing girl face-contour color `634035`.
No material, soot, gradient or color-management adjustment is included.

Source: `sediment://file_00000000d7ec82128de107385f917a98`, SHA-256
`83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8`.
Command-only checks cover path syntax, opaque colors and balanced transforms.
They are not silhouette, contact, motion or native-render approval.
