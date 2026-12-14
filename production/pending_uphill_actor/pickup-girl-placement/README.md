# Pickup / girl — absolute visible placement guides

`PICKUP_GIRL_LANDMARKS.json` records original **F214, F231, F246, F265, F428,
F432, F435 and F454**, each viewed with `video_view` at 1080×1920. Coordinates
are manual visual estimates in pixels, top-left origin. No image was decoded,
sampled as an output texture, rendered, or added to a scene.

**H:** clear visible boundary/contact, practical tolerance about ±15 px.
**M:** approximate visible center/garment contour, about ±25–30 px.
**P:** partially obscured edge or proxy; not a precise joint/contact.
These are drafting tolerances, not statistical intervals. Hidden/unresolved
points are `null`. All shoulders refer to visible garment contours unless
explicitly stated otherwise; no hidden shoulder center is measured.

## Main placement anchors

Head bounds include cap/hair/ear, with sunglasses recorded separately.
`Neck` below means visible jaw/collar attachment, not a hidden skeletal center.

| Frame | Visible head bounds `[xmin,ymin,xmax,ymax]` | Neck guide | Principal hand/prop anchors |
| --- | --- | --- | --- |
| F214 | [529,709,753,959] H | (590,956) M | Outer wrist (799,949) H; palm (810,909) M; fingertip (823,848) H |
| F231 | [536,712,769,970] H | (598,968) M | Outer wrist (816,950) H; palm (839,907) M; fingertip (868,836) H |
| F246 | [425,556,1034,1177] H | (639,1128) M | Near rim grasp **(232,978)** H; far rim grasp **(118,939)** H |
| F265 | [404,576,1043,1204] H | **Unresolved: subtitle** | Near rim grasp **(221,979)** H; far rim grasp **(108,936)** H |
| F428 | [368,607,889,1178] H | (545,1177) M | Outer wrist (306,1556) M; visible palm center (132,1577) M; hand continues off left edge |
| F432 | [376,620,904,1180] H | (550,1185) M | Outer wrist (752,1198) M; palm (746,1091) M; visible frame/temple pinch **(716,1027)** H |
| F435 | [386,621,885,1178] H | (550,1181) M | Wrist (582,1480) M; palm (385,1441) M; visible glasses temple base (321,1311) P |
| F454 | [386,621,885,1178] H | (550,1181) M | Wrist (586,1467) M; palm (401,1419) M; visible glasses temple base (335,1301) P |

The JSON additionally contains visible shoulder/sleeve and elbow-bend guides,
individual wrist/palm values, glasses bounds, sill-edge segments where exposed,
and per-frame crop/occlusion notes.

## Contact and crop implications

**Pickup F214/F231:** the raised outer hand is free beside the head; it does
not touch the glasses or a wheel. The torso crosses the lowered-window edge,
but the exact elbow/sill support patch is covered. Inner elbow/wrist/palm are
unresolved. Do not convert a garment contour into a fixed shoulder joint.

**Girl F246/F265:** two distinct upper-rim contacts remain almost unchanged
between the samples. Their approximately 10–11 px displacement is within the
manual drafting tolerance. The head and visible near elbow move substantially
more; the far elbow stays hidden behind the rim/near arm/dashboard. The F265
subtitle obscures the neck/collar center, so it is deliberately left null.
The small upper/back crown overlap with the interior mirror is noted.

**Pickup F428–F454:** F428's outer arm drapes across/outside the window edge;
its outer hand/fingers continue off-frame left. The exact support patch is
covered, so the whole forearm must not be constrained to the visible diagonal
sill segment. F432 supplies a clear hand-to-frame contact near the temple.
F435/F454 show the glasses detached and lowered in front of the torso. Their
precise pinch is covered by fingers/captions; the JSON supplies the visible
temple-base landmark and a small obscured attachment neighborhood, **not an
invented exact grip center**. Prop bounds and palm position remain available
to establish the held drawing.

“Outer/inner” identify pickup arms relative to the open window. “Near/far”
identify the girl's arms relative to the viewer. Anatomical left/right is not
silently assigned from image position. No unobserved feet, inner arms, hidden
neck centers, intermediate actions or precise release frame are supplied.

This is preparation for later native staging after **environment freeze and
Dream Master**. No production source changes, actor integration or rendering
occurred, and these numeric guides grant no visual approval.
