# U03 rear occupant fragments — minimal standalone candidate

**Only U03/F57–65 is the intended view domain.** Original F57 and F60 were
viewed through `video_view` at 1080×1920. No scene integration, native objects,
local rendering, production edits or release approval occurred. Environment
freeze and Dream Master remain prerequisites for later actor integration.

## What is actually visible

| Occupant | Visible head/clothing | Hidden or excluded |
| --- | --- | --- |
| Driver, frame left | Cropped angular dark-brown rear hair; one ear; broad peach side/nape; small red folded hood rim; exposed red back and a large separately posed console-side sleeve | Crown/outer-left head completion; eyes, nose, mouth; hidden rear shoulder/hem detail |
| Passenger, frame right | Large cropped gray rear crown; one near ear; pink nape/jaw edge; a tiny rear green collar edge; narrow green body strip along the **left** edge of the seatback | Crown/outer-right head completion; face; front polo collar/buttons; almost all back/shoulder surface behind the seat |

F57 and F60 support the same rear contour family. The observed small head
placement difference does not justify a new facial state or automated head
motion. Those two samples do not establish every exposure through F65.

## Four small functions

`uphill_rear_u03_candidate.py` provides:

```python
driver_rear_head_u03(ink)
driver_rear_hood_u03(ink)       # rear hood rim + exposed back patch, no arm
passenger_rear_head_u03(ink)
passenger_rear_polo_u03(ink)    # rear collar edge + exposed green side strip
```

These functions reuse only `ink.p`, `push`, `pop` and the scoped candidate
palettes. They do not invoke DreamHost's complete rear head or the Dream Guest.
The current Uphill front/turned faces and front hood/polo collars are unsuitable
for this rear view. No back-facing eyes, brows, nose or mouth are drawn.

## Coordinate and visibility contract

Origin is each visible nape/neck base. One normalized unit equals 200 authored
units; +X is screen right and +Y is down. Approximate visual source guides are:

- Driver neck origin: **(52,1122)** at 1080 resolution. Its unfinished left crop
  seam is local x**−0.13**.
- Passenger neck origin: **(950,1038)**. Its unfinished right crop seam is local
  x**+0.325**.
- At those reference guide placements, one authored unit is approximately two
  source pixels. This is a drawing scale guide, not a world-space placement.

These are explicitly cropped fragments. A later adapter must leave the unfinished
seams outside the actual image. If a revised view exposes either seam or the
hidden head/back region, these drawings are not sufficient for that view; do
not invent completion by mirroring the partial shape. No raster crop/matte or
source imagery is used in the drawing.

Place the driver hood/back behind the head and separately solved sleeve; place
the passenger green strip behind the native seatback. The native seat geometry
must supply the actual occlusion. Some closed polygon support edges lie in
seat/sleeve-covered regions and are not claimed source-visible anatomy. The
passenger collar and body strip remain separate patches because their connecting
shoulder/back is hidden in both observed frames.

## Separate observed action finding for later binding

F57 shows the driver's console-side hand spread/open. F60 shows it more curled,
and the passenger's inner hand is now raised/open near the console. That is a
real visible change, so the earlier broad inference that the passenger simply
rests throughout U03 should not become an automatic held pose. No hand/arm
implementation or timing beyond these two samples is included here.

## Check and limits

`PATH_CHECK.json` records all four functions invoking successfully, valid path
command arities, opaque colors and balanced transforms. It is a command-level
check only, not tessellation or native visual review. No generic multiview
library, unseen exterior occupant detail, full rear body, or acting loop was
added. A later standalone GitHub preview can judge these source-bound fragments
before any film integration.
