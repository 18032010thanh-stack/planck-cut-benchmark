# EP03/EP04 optical correction review, 2026-12-14
Classification: TECHNICAL_PASS for previous render only; image candidates remain under review.

## Verified native artifacts
- EP03 [49301612009](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49301612009) completed success, commit a6b694b599175fd6287324c6fbd998282f5561a2, artifact 16763892213, 15 PNGs at 1080x1920. Compared against artifact 16738779081 at identical frames.
- EP04 [49301602826](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49301602826) completed success, commit c87f0f156b07674938d2bc74786a48bab2ee35a7, artifact 16760359312, 13 PNGs at 1080x1920. Compared against 16737267211 at identical frames.
- EP04 food [49299368914](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49299368914) completed success, commit 69bc24e77c3db11342d4de34c9b0c57e7f7477df. Artifacts 16758144191 and 16757514903 contain 14 PNGs; 16757587869 verifies 1055 states, 60 partitions and seek equivalence. Technical pass only. Food proof preceded macro optical patch, not a single combined revision.

## Image measurement
Fixed central ROI: x=10..90% width, y=29..70% height. Near-white = min(R,G,B)>=245. Bright neutral = Rec709 luma>=225 and channel range<=35 (8-bit decoded PNG). Measures include any visible geometry/text within ROI; not a blade/material mask nor proof of physical clipping.
| EP/frame | measure | before % | after % |
|---|---|---:|---:|
| EP03 F800 | bright neutral | 13.373 | 0 |
| EP03 F2422 | bright neutral | 2.110 | 1.672 |
| EP04 F222 | near-white | 1.805 | 0.004 |
| EP04 F357 | near-white | 1.991 | 0.005 |
| EP04 F432 | near-white | 1.988 | 0.011 |
- F318 and F432 pore patterns sharpened, but bread center median rises (F318 175.716->196.636, F432 173.472->187.852); surface still looks flat. No real cavity geometry claimed.
- F2185 proton dim; compared directly with both original source videos. F2422 warm quark cloud is already relatively close to watermelon at same cut, so do not indiscriminately darken. F2859 foam lacks luminous strands versus both references.
- EP04 food crystal F1380/F1506 bright-neutral fractions 12.487%/14.755%; near-white 4.286%/6.437%. Steel F1219/1220 also clips. Cocoa grain appears like blurred patches instead of distinguishable particles.

## New source changes, awaiting proof
- EP04 commit 7906faa3508cbb0fbf4ce5e2f5b8539878ebb007, run [49312816628](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49312816628). Local continuation field: narrower grain relief, lower crystal specular and pigment peaks, consistent horizontal brushed-steel response, absolute light settings on each seek and macro-seam reset. Keeps native geometry and clock. Inspect F451-453 against latest macro proof and F1219-1221,1380,1506. Need proof of temporal optical continuity, not just state dictionaries.
- EP03 commit 997731ad6ae9275c5f3de06c64659acaf1004335, run [49313288324](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49313288324). Darker crumb walls with stronger bounded bump relief, branch-local proton volume early lobe emission gain taper, native foam filament emission gain. Keeps starch glare correction, preserves geometry and camera. These are shader hypotheses; if proton selected domain is outside envelope, gain alone cannot solve missing lobes. Do not assume full approval.

## Concurrent Fruit review
[49224779436](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49224779436) locked commit 003ea5744de0635921ed29e1ecbd499c11f69f13: snapshot 119/185 successful jobs, 19 running, 47 queued, no failures. Artifact count 119 (including input/other). No cancellation, branch render source unmodified by this review.
- Artifacts 16763975576 (W1050..1094), 16763054227 (W2238..2261), 16729515833 (S2841..2861) all share locked pixel/video/runtime identity. Decoded all 90 frames at 1080x1920/60 fps: no adjacent identical decoded frames. Not a complete motion-quality pass.
- W1050..1094: wall transition too abrupt/opaque, missing white-to-red translucent gradient and blade pose discrepancy, especially W1079/1094.
- W2238..2261: localized proton volume lobes disappear from retained cage by W2253; reference still has visible orange/pale/green lobes and extra wire cage/fragment. Audit retained-domain sign and volume ownership before changing global exposure. W2238..2261 confirms the previously observed S2211..2234 problem is not strawberry-only.
- S2841..2861: foam strands much dimmer, low density and large before final owner switch. Compare filament width/scale and normalized volume optics across cut history. Keep native motion and geometry.
- Candidate watermark copies reference creator identity. Do not publish/distribute it as final; resolve by authorized original branding or remove native HUD in repair. Reference raster/audio not authorized for redistribution by this review.

Next: inspect actual new EP03/EP04 proof images, then short continuous motion tests and only after quality gate release production. Do not approve full video, audio or late EP04 stages on these sample proofs.
