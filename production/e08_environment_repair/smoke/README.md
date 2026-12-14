# One bounded launch-smoke correction

## Observed defect and cause

Original F402 (16.708333 s) and F410 (17.041667 s), viewed with the video tool,
both contain a dense irregular black plume low over the road beside the cropped
right foreground vehicle. At F402 it occupies approximately x400–900 and
y1260–1920 in the 1080-wide frame, including faint edges. Exact contour changes
within that region. Actual E07 F402 has no comparable visible plume.

The airborne hero is already tiny in the source (roughly 25–30 pixels wide at
F402); actual native is approximately 50 pixels wide. **Do not enlarge the hero
or change the camera for this smoke repair.**

Read-only native scene checks establish a placement problem: seven of nine
existing puff center rays at both F402 and F410 hit pickup wheel/fender/nose/hood/
pillar/mirror geometry before reaching the puff. At F402 the puff centers range
from x833 to x1555; most sit in or behind the pickup or beyond the right edge.
The remaining two unobstructed centers are themselves off-screen at F402.

## Candidate

Apply `smoke_placement.patch`. It changes only the existing smoke material and
the nine existing puff transforms. No new objects, assets, camera changes,
vehicle changes, control changes or render-setting changes are proposed.

- Put the plume outside the pickup over road coordinates x−0.885…−0.700,
  y2.53…3.63. Ground-relative centers stay about 0.17–0.22 m high.
- Replace the tall rising stack with three overlapping low rows. At F402 the
  puff radii are 0.193–0.229 m before anisotropic scaling (x0.65/y1.05/z0.82).
- Keep the existing F394–454 visibility interval. Cap small growth after
  0.8 seconds so the plume does not become a tall cabin-height column late in
  the reaction shot.
- Raise the density-ramp maximum from 2.5 to 6, and procedural noise scale from
  5.5 to 12, retaining the original native volume shader and dark soot color.
  Density/texture appearance is a candidate for the actual F402 canary, not a
  no-render quality claim.

## Non-render visibility evidence

| Frame | Original blocked centers | Candidate blocked centers | Candidate center range | Conservative projected volume boxes |
| --- | ---: | ---: | --- | --- |
| 402 | 7/9 | **0/9** | x498–754, y1340–1841 | x388–985, y1224–2494 |
| 410 | 7/9 | **0/9** | x501–714, y1294–1716 | x395–951, y1182–2394 |

The box bounds conservatively project each puff's local bounding box, not a
rendered density contour. Lower bounds extending past y1920 are intentional:
the source plume continues beyond the bottom edge. Every candidate center ray
reaches the street **after** the puff, with no preceding opaque pickup surface.
This proves spatial exposure of the volume centers, not final rendered opacity.

`diagnosis.json` retains the original native measurements.
`candidate_visibility.json` records the candidate measurements and source SHA.
The scripts build the current scene for projection and ray checks only.
`git apply --check` passed. No shared source was edited and no rendering occurred.

Next check: the authorized single native F402 canary with this patch. Review
visible density/softness there before the fresh full native equivalence audit.
