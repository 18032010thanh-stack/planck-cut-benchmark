# S10 entry source library R04 — frozen candidate

`owner_heart_entry_r04.get_pose_spec('V01_S10', frame)` covers exact frames 204–206. The owner router now selects it before the retained 207–217 family. Frames 202–203 remain affirmative source absence.

## Source decision

The source early torso outline and newly exposed far calf differ from the later F209 body. An attempted whole-body reuse gave source red-boundary p95 residuals of 2.25–2.71 canvas pixels, so it was rejected. A separate F204 torso, pelvis, calf and shoe contour is now used. The F209 head, neck, collar and both temple hands are kept together under one measured uniform registration to F204; their relative hand/skull placement is retained. No XY squash is applied. The exact F204–206 whole-pose track agrees with an independently fitted head track within 0.04244 canvas pixels at the tested head/hand landmarks. That agreement is source registration evidence, not native anatomy acceptance.

The source far sole is partly visible adjacent to the car; the near sole is cropped by the right edge. Only the observed far sole is declared for `NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE`, against the existing `Open lot continuous paving`. The source point is [414, 546.5] at F204. Native whole-shoe support, native car occlusion, hand/skull overlaps, cast shadow and temporal continuity still require Blender on GitHub. The cropped near sole is not claimed as a second contact.

## Preserved work / audit

The existing F207–217 and S15 factory ASTs are unchanged. Only an obsolete “early missing” warning was corrected in their module. The new candidate has 84 contours across three frames, 25 distinct closed filled paths and zero sampled self-crossings. Every runtime state embeds source numeric arrays; the evidence JSON is hashed but not an external rendering dependency. No source raster is embedded.

Full source coverage is now 607/633 native shot components, with S01 fourteen (peer-owned) and S12 twelve still missing. No native actor production gate has been enabled.

## Recommended native review group

Test F204 and F207 together after the environment gate: this is the meaningful support/occlusion change from visible far sole plus cropped near sole to car-hidden far calf plus visible near sole. Include the full F202–217 motion interval in the one planned actor motion pass. Do not accept contact from a source annotation or a single static ray alone.
