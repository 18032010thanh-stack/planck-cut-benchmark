# Currency pair: bounded native candidate, IDs2 and16

**Status: frozen implementation and numerical proof; native renders still required.** No scene, money sequence, or similarity percentage is accepted by this report. The required canaries are386,387,390,392, followed by the383–400 sequence at24FPS if the stills support the hypothesis.

## Root cause and scope

The E helper assigned five observations from two visible paper-edge systems to one inverted strip. Its fitted point errors did not establish object identity. A fresh exact-frame review distinguishes the left curved surface A from a right panel/border B, while retaining uncertainty about the hidden parts and source particle identity. The inherited389pyramid marker(851,797) may belong to the separate upright occluder and is excluded. The apparent mirrored reverse engraving also does not justify an in-planeπrotation: that made the E motifs upside-down.

The new candidate reuses existing ID2 `upper_middle_wave` for A and ID16 `support_02_upper_middle_wave` for B. This is an authored slot reassignment, not a recovered source particle label. All38configured tracks remain. The other36 poses, unit meshes, UVs, projected bounds/depths and visibility decisions are byte-equivalent to E throughout383–400 **within this pair change**, before the independently authorized phone-layer similarity transform. Preserving them does not declare their appearance correct.

Only these production files are owned by this change:

- `video01/currency_hero_wave.py` — pure geometry and isolated pair override.
- `video01/data/currency_pair_r12.json` — versioned physical curve parameters and absolute held-pose keys.
- Root integrated a small early return in `currency_motion._unit_paper`, plus corrected diagnostic wording. No other producer branch, material, studio, SOLD, scene wipe or title implementation is changed by the pair.

## Geometry method and rejected attempts

Two bounded attempts with a one-dimensional extruded strip either flattened A or left its lower border roughly60–90pixels away. The method was changed before further pose patching. Each complete rectangular paper is now bent as a **generalized cylinder with an oblique axis**.

For intrinsic rectangle coordinates(x,y), rotate by a fixed angleα:

\[
s=x\cos\alpha+y\sin\alpha,\qquad t=-x\sin\alpha+y\cos\alpha.
\]

Integrate a unit-speed centre line \(C'(s)=(\cos\theta(s),\sin\theta(s))\), then construct:

\[
P(x,y)=\left(C_x(s)\cos\alpha-t\sin\alpha,\; C_x(s)\sin\alpha+t\cos\alpha,\; C_z(s)\right).
\]

The two coordinate derivatives are orthonormal, so the continuous surface retains the original rectangular metric. The long intrinsic edge is1 and the short edge is2.61/6.14. Diagonal soft bending changes the silhouette without stretching the paper or its engraving. The two fixed curve families have smooth amplitude changes during the burst; hidden birth/exit poses remain inferred.

The native tessellation is637vertices and576quads per selected paper. UVs still cover one full rectangular scan with U along the long edge and V along the short edge. Retessellation adds samples; it does not clip, mirror, redistribute or screen-warp the engraving. The same `unit_paper(curl)` return is consumed by the pure projection function and Blender's existing native mesh builder. The obsolete tangent-only path fails closed if the new dispatch is omitted.

The existing readable two-sided material is retained. Positive-normal faces show the verified reverse scan; actual back faces show the obverse with the existing readable back-UV convention. **No material copy or studio reapplication is needed.** Small genuinely back-facing folded regions therefore retain physically correct two-sided behavior. Neither reference pixels nor generated images are production inputs.

## Depth, temporal keys and physical limits

Retaining the former ID16distance0.350m made the new pair intersect. An initial0.245m trial was clear at390 but failed the complete392surface check; a0.230m trial also became insufficient after correcting the exit fold. The final ID16distance is **0.215m**, with ID2 unchanged at0.314m. Changing only B's distance and its correspondingly derived mesh size about the optical centre leaves all projected vertices, surface normals, UVs and incoming ray directions unchanged. This places the two selected complete sheets in a consistent nonintersecting order in the tested integer-frame sequence. The authored projected-width framework is retained; the report does not claim recovered metric banknote size or a full particle simulation.

The392exit has a bounded soft unfolding/rigid turn because carrying the390fold unchanged made a hidden flap protrude into the lower white gap. A's visible top-left exit tip is approximately(264,1793). Its hidden extent is not recovered. Both selected notes leave the frame from393. The existing six held-pose pairs and F400opacity/F401clear remain unchanged. Root's independent phone transform multiplies the complete notes about the optical centre by0.5 during383–387; it is compatible with this geometry but needs its own rerun of the all-vertex proof.

The correct camera gate through392 is41mm with a36mm vertical sensor. The inherited52mm assumption is retained only in rejected diagnostic history. From393 the existing camera is24mm. No camera is changed to improve the pair fit.

## Concrete checks and their limits

`audit_v01_currency_pair_numeric.py` ran the actual root-integrated shared path at all18frames383–400. Results are in `V01_R12_CURRENCY_PAIR_NUMERIC.json`.

| Check | Result |
|---|---|
|Configured identities|38 on every active frame|
|Other36 poses and projected mesh/UV/bounds/depth/visibility|Exact to the frozen E helper|
|Pure projection vertices versus native-builder input|Maximum difference0|
|Continuous rectangular metric error|5.551115123125783e-16|
|Gauss16 centre-line integration versus independent adaptive quadrature|Maximum error5.076394860026312e-11unit length over48samples|
|Tessellated long-edge chord sums|0.9999321480–0.9999999052; continuous arc is exactly1|
|Tessellated short-edge chord sums|0.4249196018–0.4250810317; continuous arc is0.4250814332|
|Held geometry|Exact for all existing holds|
|Pair exit|Both selected notes offscreen from393|
|Pair triangle intersections at383–392|Zero; even triangle bounding boxes are separated|
|SOLD/stencil/fade functions|AST-exact to E commit53cba86|

The collision check covers the two selected tessellated surfaces at the24FPS integer frames; it does not certify all38legacy interactions or continuous subframe swept volume. The intrinsic surface proof does not replace a native shading/occlusion review. The quad grid is an approximation by chords, whose very small deficits are reported rather than called exact arc lengths.

### Separate contour and engraving results

Coordinates below use1080×1920. Manual observations carry roughly5–20pixel uncertainty. Subpixel residuals indicate mathematical agreement with those observations, not subpixel certainty or a similarity score.

|Frame|Physical surface/feature|Source|Candidate distance|
|---|---|---|---|
|386|A upper-left / lower-left|351,426 /270,632|2.05px /4.58px|
|386|B right upper/lower corner hypotheses|973,311 /972,552|2.88px /2.86px|
|387|A upper-left / lower-left|344,400 /188,669|<0.01px /<0.01px|
|389|A upper-left / lower-left|330,653 /191,981|0.30px /0.34px|
|390|A upper-left / lower-left|305,1095 /205,1565|0.53px /0.98px|
|390|B lower-right visible border region|1068,1693|13.68px; exact physical corner unproven|
|392|A visible exit tip|264,1793|<0.01px; hidden exit inferred|

The offscreen B top-right construction point(1110,1075) is **not a measured source pixel** and is excluded from the score table. The rear-left corner near(182,1105) is not bound to B because it may be another rear sheet.

**Engraving positions remain a substantial unresolved difference.** The candidate retains a readable real reverse rather than copying the source's apparently mirrored ordering. At390the readable A eagle projects around(727,1289),283.8pixels from the source's apparent eagle at(450,1350); B's readable pyramid projects around(667,1239),260.6pixels from the apparent source pyramid at(925,1275). At386the corresponding residuals are250.5px and126.2px. They are reported in `PAIR_FEATURE_COMPARISON.json` and were never optimized away by bending, false180degree rotation or mirrored bank lettering. The candidate therefore cannot yet be called a high-similarity final, even if the edge topology improves.

## Native decision criteria

- 386/387: inspect whether the two notes remain distinct and whether the protected upright foreground paper occludes them plausibly. This is the largest unresolved occlusion risk; hiding geometry through a projection fit is not acceptance.
- 390: compare the actual separate white borders, A's broad curved left panel, B's diagonal border, normal-driven paper shading and readable motif orientation. Confirm no artificial gap or intersecting paper.
- 392: inspect the lower blank area, the two cropped exit shapes and the following393clear; do not allow the previous hidden flap to reappear.
- After still review: inspect383–400 at24FPS, including the six deliberate holds, birth expansion, transition over the physical phone, opacity and SOLD. Repeat the environment QA rounds; this candidate is only one bounded probe.

## Frozen production hashes

|File|SHA256|
|---|---|
|`video01/currency_hero_wave.py`|`327fc80ecf1cb5f3678462eb2d59d91b9dc8c5fb9e8e181b76dde300569c9cf5`|
|`video01/data/currency_pair_r12.json`|`f9e48d9732c416949ed6fccb8acb756de551dcd5c06472cb3a714e0de4d2e79c`|
|Root hook `video01/currency_motion.py` at verification|`fc679164207a8031d7cd041ec6738c32e7af07f352bdb8cf23941b0c0b30417d`|
|Frozen E helper|`67ea85744684cba4077c7c34f6f35f23d7b83a9ddac7c925f7f36e680b189590`|

No local Blender render was performed. Rejected fits, depth-collision evidence, source identity notes and all numerical inputs are retained under `qa/currency_pair_r12/` and `qa/currency_identity_r12/`.
