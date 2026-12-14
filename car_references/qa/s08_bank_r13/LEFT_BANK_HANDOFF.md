# S08 fixed left bank and eight retained palms

**Status: grounded geometry candidate, pending native appearance and motion review.** F166 is the authoring frame. F156 and F181 remain holdouts, and the late camera/world parallax defect is explicitly open.

## Cause and bounded change

The current F camera recalibration reauthored facade positions from their existing source observations, but the eight palms labelled `far left-bank row` retained older world coordinates. Their nominal tops project at F166 to x456,427,399,386,583,657,723 and802. The source vegetation occupies the foreground of the left buildings, predominantly x0..350. Much of the retained native row therefore sits behind the car or towards the right.

The same recalibration left the original promenade at road-local x−232..−42 and y250..610. Current left-facade footprints extend through y85..212, so that old rectangle does not support their foundations. The visible bank was not rebuilt around the current fixed city.

This candidate repositions **exactly eight existing palm roots**. It preserves their source meshes, material slots, uniform scales/heights, yaw and count. The six pre-existing right-bank palms remain untouched. Eight representative F166 crown groups provide XY placement. The mapping from groups to existing tree instances is inferred, and is not a claim that eight individual source trees have been uniquely recovered. No new tree, species asset or image texture is introduced.

One closed land prism connects the current left-facade foundations and new palm bases to the original bank footprint. It reuses `S08 far promenade pale paving`. Its top is−2.5m, exactly the retained tree/facade base plane, and its bottom is−3.35m, below the existing water surface. The previous thin rectangle is retained with rendering disabled, avoiding overlapping top faces. The new top closes the previous5mm gap between that rectangle and the retained root plane. The shoreline and terrain depth are physical inferences, not recovered source geometry.

## Numerical and native guard evidence

The source palm kit is the existing CC0-1.0 asset from [FreeGameUI](https://3d.freegameui.net/en/models/nature-palm-kit), SHA256 `28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df`. Its glTF positions, axis conversion, pivots and scale match the actual K181 native root transforms. The native helper pins the kit bytes, current camera/context source and exact `common.palm` function.

| Physical constraint | Result |
|---|---:|
| Existing palms repositioned / new palms |8 /0 |
| Minimum separation of complete trunk horizontal convex hulls |2.464m |
| Minimum whole-palm horizontal convex-hull clearance from a left facade |14.559m |
| Minimum tree/facade foundation margin inside the bank footprint |1.408m |
| Minimum lateral bank gap from the bridge walkway's west edge |35.5m |
| Land mesh |18 vertices,11 faces; every edge belongs to two faces |
| Signed land volume |Positive, approximately75,964m³ |

The conservative trunk-hull separation means the retained trunks do not intersect each other; foliage overlap is allowed. The whole-palm hull includes transparent card corners and therefore provides a conservative facade clearance. All root meshes and scales remain original. One preliminary assignment of two anonymous crown groups placed their actual trunk bases only0.639m apart. Swapping the two retained10m instances between those same observed groups resolved that placement issue without changing any anchor, mesh, yaw or height. This rejected assignment is recorded in the audit.

Native execution checks each lowest source-trunk vertex against the new bank plane, and requires contact error below30micrometres. It verifies that only the eight root translations, their inherited child world transforms and the old bank's visibility change. All source mesh data/material slots, other objects, materials, lights, world shader, compositor, images and view settings remain exact. Only one land mesh and object are added. The production helper has not been executed locally.

## Holdouts and limits

The private exact-frame board is `research/s08_bank_r13/PRIVATE_SOURCE_AND_FIXED_BANK_HOLDOUT_BOARD.jpg`. It places source156/166/181 beside actual F native images with projected licensed-geometry outlines. Cyan outlines are foliage convex bounds; orange outlines are trunks; green is the inferred bank boundary. These are numerical wireframes, not candidate renders. They do not resolve alpha cutouts, shading or occlusion.

At166 the candidate places the missing vegetation layer in front of the left buildings. The source crowns are denser and irregular, so appearance remains unaccepted until the actual alpha/material render. At156 some projected crown extrema are above the observed foliage and require inspection; the same source crown identity is not certain enough to assign a narrow per-tree residual. The ten-pixel authoring uncertainty is retained rather than enlarged.

At181 the background remains too high. For example, the existing grey roof projects around y837..838 while the source roof is around y878; the vertical core has a similar late discrepancy. The newly fixed palms inherit that unresolved camera/world parallax. No per-frame plant, facade or shoreline shift is introduced to hide it. This candidate repairs stale spatial placement and missing support geometry; it does not establish a correct S08 motion solution. The source/reference frame provenance and all projected bounds are retained in the numeric preflight.

## Integration

Pass the existing S08 `location_data`, after the completed world/material/camera setup:

```python
from .sunset_left_bank_r13 import refine_sunset_left_bank
receipt['sunset_left_bank_r13'] = refine_sunset_left_bank(location_data, frame)
```

Use only the `shot ==8` component. The helper is frame-independent within144..185. Do not edit `common.palm` or the shared context builder. The returned receipt explicitly supersedes the original context receipt for the eight far-left roots and the old bank, while retaining that baseline for audit.

Canaries156/166/181 should inspect actual source-material alpha, canopy coverage, trunk/bank contact, water/shore occlusion, shadows, building separation and the known late parallax. No render-success, numerical-coverage or similarity pass substitutes for this review. No source raster, generated image, local Blender process or local render was used in production preparation.
