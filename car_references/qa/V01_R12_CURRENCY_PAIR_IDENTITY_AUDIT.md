# Currency hero2: identity and occlusion audit before the next model

## Finding

The E candidate reproduces several fitted points but cannot reproduce the observed central **paper-edge overlap**. Its five F390 pins were assigned to one UV rectangle before that identity was established. That assumption is rejected. The visible eagle-left surface (A) and ONE/pyramid-right surface (B) must be tracked separately during reconstruction.

Two independent banknotes are the best supported physical interpretation. A severely self-occluding, twisted single sheet cannot be excluded from these views with absolute certainty; it would require a different topology/visibility explanation from the current non-self-occluding extruded strip. The audit therefore distinguishes **observed separate edges/surfaces** from **inferred physical bill identity**. It does not turn a fitting residual into an object-count proof.

Root authorized the next bounded candidate to reuse IDs2 and16, keep38 configured notes, and preserve the other36 poses, meshes, UVs and visibility exactly. No additional39th paper is needed. This document records the evidence and the rejected inference; it does not accept the replacement candidate in advance.

## Inspection performed

The reference was viewed through Video Tool at all18frame positions from383 through400, at24FPS. Source SHA256 is `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Existing exact holds385/384,388/387,391/390,394/393,397/396 and400/399 are visible. Actual E386/390/392/396 and their comparison artifacts were reviewed. Independent camera-agent inspection of F390 also favored two overlapping sheets, with moderate confidence; it did not infer an ID from brightness or a still alone.

| Frame(s) | Surface A: eagle-left | Surface B: ONE/pyramid-right | Occlusion/identity result |
|---|---|---|---|
|383|Tiny burst, heavily overlapped|Tiny burst, heavily overlapped|No reliable separate identity at birth. Preserve a smooth, bounded extension; do not claim recovered corners.|
|384–385|Several folds/edges inside the expanding cluster|Overlapped by the upper group|Two clear later identities cannot be traced through every hidden region here.|
|386|Left edge and eagle region are visible|Pyramid/right panel visible behind a separate near-vertical note|A's outer edge and B's white lower edge are distinct. Existing A/B fit markers mix them.|
|387–388|A's left boundary and eagle remain visible|Right side is substantially obscured by the upright third note|Do not invent a hidden B corner or use the occluding upright note as B. Hold388=387.|
|389|A drops toward SOLD and retains its curved left panel|A near upright/curled paper overlaps the broad B region; the inherited pyramid pin at(851,797) cannot be assigned securely to B.|Do not fit that engraving pin. B's hidden trajectory remains inferred between clearer borders at386/390.|
|390–391|A's visible left edge spans about(305,1095) to(205,1565); eagle≈(450,1350)|Pyramid≈(925,1275); lower visible border reaches≈(1068,1693)|A nearer left corner, a separate rear-left corner, and two different border paths coexist. B's diagonal paper border occludes the central printed region. Hold391=390.|
|392|Only a cropped part of the descending broad cluster remains at the bottom|The associated broad panel also reaches/exits the bottom|Do not relabel the separate right folded cluster as this sheet's next pose.|
|393–400|Broad A descent is gone|Broad B descent is gone|Remaining right/center folded notes have distinct trajectories. Full money transition retains its existing holds and F400fade/F401clear.|

Coordinates are at1080×1920. Previously measured pins retain approximate5–15pixel uncertainty; the newly distinguished rear-left corner is roughly(182,1105), with10–20pixel uncertainty. These are manual observations for identity/contour reasoning, not exact author geometry.

## Which existing fit pins were mixed

| F390 feature | Old assigned UV | Correct observation group |
|---|---|---|
|(305,1095), visible upper-left A corner|(1,0)|A|
|(205,1565), visible lower-left A corner|(1,1)|A|
|(450,1350), eagle center|(0.778,0.5)|A|
|(925,1275), pyramid center|(0.223,0.5)|B|
|(1068,1693), visible lower-right border/corner region|(0,1)|B; exact full corner is not independently established|

The same mixing occurs at386 (A pins351/426,270/632,417/551 versus B835/456). A further exact-frame revisit of387 and389 found that the inherited389pin(851,797) lies on/near the upright occluding paper, so even its A/B identity is not secure. It is excluded from the new fit. The old two-bend solution's7–55pixel F390residuals therefore do not validate its single-paper topology. The preserved old fit JSON already states that printed/corner correspondence through the overlap is inferred; the rendered E result demonstrates why that caveat matters.

## Engraving and face orientation

The source eagle and pyramid have locally upright directions in the F390detail, whereas E's single note makes both motifs upside-down by adding an in-planeπrotation. The spatial observation “eagle on screen-left, pyramid on screen-right” is insufficient to justify rotating an entire note180degrees when those features may belong to different overlapping notes.

There is also an unresolved source engraving/mirroring ambiguity. A diagnostic horizontal reflection of the reference crop makes some small lettering, including the border watermark, readable; a180degree rotation does not produce the same result. That diagnostic is stored only as clearly labeled QA evidence in `currency_identity_r12/SOURCE_390_ORIENTATION_INSPECTION_ONLY.png`. It is not an asset, texture, output frame, or proposed production image transformation.

The next candidate must keep physically consistent two-sided paper and the independently licensed scans. It must not mirror banking text merely to fit one source crop, or use a wrong180degree rotation as a substitute for understanding a back face. Exact source UV recovery is **not established**. The source's synthetic/modified engraving details must not be copied from video pixels. Native front/back choice, face normals, motif direction and edge occlusion must be reported separately.

## Why reuse ID16, not add another paper

IDs16 and30 are existing support notes of the same `upper_middle_wave` family. Their current poses are authored support placements, not recovered source identities. Their exact existing projections at386–396 are preserved in `currency_identity_r12/EXISTING_RELATED_NOTE_PROJECTIONS.json`; actual E images with their numeric outlines are in `ACTUAL_E_RELATED_NOTE_ID_OUTLINES.jpg`.

| Slot | Evidence | Decision |
|---|---|---|
|ID2 `upper_middle_wave`|Current large foreground note was fitted to mixed A+B markers.|Rebuild as one of the two physical sheets; stop claiming it alone carries all five observations.|
|ID16 `support_02_upper_middle_wave`|At386its current bounds contain the B pyramid marker but exclude the A eagle marker. At390it again covers the B region. It is partly hidden and has no accepted independent source identity.|Preferred second-sheet slot. This is an explicit authored reassignment with evidence, not a claim that source particle16 was recovered.|
|ID30 `support_16_upper_middle_wave`|Similar family/center, but a broader separate folded/right footprint remains after392.|Keep unchanged in the first bounded trial; it is the alternative only if later occlusion evidence demands it.|
|IDs1,8,9,10 and remaining supports|Cover upper/right/underlying-note roles with different trajectories.|Outside the pair trial. Their existing errors remain pending; preservation does not certify them.|

At390the existing ID16center is(0.728,0.669), depth0.350m; ID30center(0.704,0.674), depth0.386m. Neither existing curve is already the correct B contour. Reusing an identity slot avoids increasing density, while explicit new A/B contours and occlusion are still required.

## Implementation contract for the authorized next trial

- Only IDs2 and16 change after all38legacy/support poses are generated. The other36 serialized poses and projected meshes/UVs must remain byte-identical to E.
- Keep38configured tracks and the existing held-frame mapping, opacity, SOLD, title and scene wipe. No random extra support note is added.
- Reconstruct two complete physical rectangular papers of the existing aspect ratio. Use native arc-length-preserving curves; no reference mask, image fragment, stretched scan, or image-derived result geometry.
- Determine A/B edges, visible reverse/obverse faces and depth ordering before accepting motif/corner residuals. Do not combine A's left corners with B's pyramid as one strip again.
- Keep exact source UV inference open where the source is mirrored or hidden. Prefer sensible two-sided paper and upright motifs to an impossible engraving arrangement.
- Canary386/390/392, with387if needed for the intervening upright-note occlusion. Review the actual composite and its exit continuity; a pure projection fit alone is insufficient.

No currency production file was modified during this identity audit. The subsequent pair candidate is a separate implementation checkpoint and needs its own native evidence.
