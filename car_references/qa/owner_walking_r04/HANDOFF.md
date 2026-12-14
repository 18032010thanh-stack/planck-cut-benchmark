# S03 walking source library R04 and cabin routing — inactive

## Coverage and method

`owner_walking_library_r04.get_pose_spec("V01_S03", frame)` covers every integer source frame36–69. Seven independently authored body families use canonical40,47,52,56,60,66,67. Four source skull views40,47,66,67 have independent uniform placement. Eye/mouth states are explicit per frame; blink56–57 is retained. `B^-1 H` composes the independent head in body coordinates, so native whole-placement motion is applied once. This is a replacement library with source registration, not a generated walk cycle.

The52 torso was rejected for54–57 after its source boundary p95 error reached2.37–3.14 canvas pixels. The separate56 torso removes that bad reuse. Early36–62 only draws the visible upper body beyond the bonnet. Phone and lifted shoe start63. At67 a new grip, head and lowered shoe are used; a flat shoe is not obtained by squashing the lifted shoe.

The source video remains the verified V01 SHA f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92. Exact source JPEG hashes and per-frame similarities are embedded in versioned Python; the JSON contains numeric provenance, not an image dependency. No AI imagery, source raster texture or local Blender render is used.

## Native contracts

Before63, the independent actor uses `front_bumper_owner_path` for depth, no visible surface contact, and no invented hidden feet. Frames63–66 use the retained actual-phone back-plane policy; the visible shoe remains explicitly lifted and the supporting foot is occluded. Frames67–69 use `NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE` on the actual `S03 context finite parking terrace`, source sole[354,724] in canonical67, plus the required separate phone contact on `V01 HANDHELD PHONE body` at[255,539]. Grounding must not suppress the additional phone group binding. Actual lowest ink support and actual phone ray remain fail-closed native checks. Environment/camera are not modified by this library.

The router also integrates the peer's frozen S13 library, all13frames249–261. S02frames15–35 now require affirmative `get_absence_spec` evidence; their lack of separable cartoon contour is recorded as `SOURCE_OWNER_FULLY_OCCLUDED_BY_VEHICLE`, not physical driver absence. Root must keep the activation and assembly absence contract synchronized to total74.

## Pure audit and limits

Run `python -m car_references.qa.owner_walking_r04.audit_libraries`. It verifies all34source drawings, exact frame/shot guards, contact descriptors/groups, eye centres inside authored skin, uniform transform composition, canonical body identities, and462unique transformed filled paths across801contours. No crossing was found with24samples per cubic; this is not an analytic simplicity guarantee. Body source boundary p95 maximum is0.971893canvas, head boundary p95 maximum1.903819canvas. Full maximum outliers remain in the numeric evidence; neither figure is an anatomy pass. Independent late hand/sole vs body placement disagreement is at most0.560311canvas.

Source-only full preflight is now590/631 native shot components (623frames plus8outgoing transition components). Remaining missing components: S01 fourteen, S05 twelve, early S10 three, S12 twelve. S01 is peer-owned. The other three are character_method work in progress. There are74intentional source-absence components. Production actors remain inactive. Native visual/contact/gaze, full timeline motion and three full-video QA rounds are not accepted.

## First native risks

Canaries40/56/63/67 expose hidden-body depth/bonnet boundary, independent neckline join, lifted-shoe phone grip and newly planted sole respectively. Then inspect all34continuous frames, especially41→42,47→48,53→54,57→58,62→63 and66→67. Source frame reuse alone cannot certify native contact, natural motion or consistent proportions. Retain actual evidence rather than widening tolerances on a failed ray.
