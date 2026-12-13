# R03 production environment QA

Status: partial actual review; full599-frame gate remains open.

The ready partition is bound to native variant`c73b6673df3ee8ab9752801a152e6b84a181d34b0f38283b7e5748c1d2659b93`, run49093945263, commit`c7f1f11f05d5cdc1946878e73012817adbfdcb1c`. Some finished sequence inputs are explicit, hash-verified approved reuse; the JSON ledger retains each originalrun/source and reuse-proof hash. No material was silently relabeled as a new render.

Full evidence: `qa/r03/production_environment_actual.json`. Separate corrected dissolve: `qa/r03/dissolve_141_161_environment_review.json`.

## Reviewed scopes

| Scope | Actual visual check | Result and limitation |
| --- | --- | --- |
| S01 F1–11 | All11finishedframes at24FPS; house popup and settling, real road/fence/trees, stable lighting | Scoped PASS. Pale-green distantground/detail differences remain. No full-film claim. |
| S02 F12–35 | All24 finishedframes; stable blurredpark depth/lighting through dialogue | Scoped PASS environment continuity. Character/mouth timing separate. |
| S03 F36–53 | All18finishedframes plus native anchors; improved neighborhood/asphalt, intentional mansiondrop40–42, stable landedfacade43–53 | Scoped PASS environment continuity. No boundaryreset41/42 or47/48. Leafshadow/facade detail residual remains. c00finish uses explicit approvedc73 inputs. |
| S04 F54–68 | All15 finishedframes plus native67/68; stablepark layers/DOF, no occlusion across movinghand/head | Scoped PASS environment continuity. Character/expression separate. |
| S07→S08 F141–161 | All21finishedframes; actor fade before background crossfade, complete hands, no ghost/alpha hole | Scoped PASS compositing/lighting. Existing blue-green vs purple referencepalette residual. |
| S13 F366 | Currentc00 nativePNG and same-frame finishedflash; lowerenginebase, clearactor, pale red/yellow/brown preserved | Scoped PASS clearance/chroma. Gesture only; full357–367 remains pending. |
| S17 F446/451 | Two native opening anchors; texturedconcrete forecourt/singlejoint, closedshutter then initialgap | Scoped PASS beginningstills. Latercar scale and fullshuttermotion pending. |
| S23 F582–599 | All18finishedframes; intact glazing, rack clearfriendfeet, stable room/car, impact589–597 and normal598 | Scoped PASS environment/lighting. Foregroundbench partly hideshero trailingfoot beforeimpact and nearsheel599; no exact all-shoe-contact assertion. |

## Still required

Corrected production actuals must establish enginebase/sole clearance at299, authoredexteriorarms303–305, and groundedwhole-actor placement312–314. Remaining scene sequences, cross-cut boundaries, the full357–367 renovation flash, audio and the assembled599-frame final require direct review. Nativegeometry checks are not substituted for the newactuals.

### Bounded follow-up for the renovation flash

Exact reference366 retains a grungier floor and denser remaining window-side machinery under the wash. Current366 has a clean floor and simpler props. Existing366 acceptance covers visibility and chroma only. During the full357–367 review, compare the current floor switch364 against the possibility of source-aligned367; judge whether the difference is material across the sequence. Source stays frozen and no micro-render is proposed from this still alone.


## S07 — full warehouse establishing shot118–154

Scoped environment continuity PASS. Actual finished clip SHA `80f8be336a9f63c4464caa2241fe0474714a682b7c45ec3d406826454ffffa52`, full c00 plan `898e552f70dfd62503511fcb65c8f7e45114892f0ec0a0316947220f7edba106`. All37 input PNGs rehashed. Newly viewed118–140 and transition boundary141 at native24FPS; the14 already-reviewed frames141–154 have identical rawPNG and after-effectsRGB hashes to the corrected141–161 dissolve, so that review is reused explicitly.

Facade, glass mullions, road/paving, pole and wires remain coherent during the slow camera drift. No light pulse, geometry spawn, or job-boundary reset was seen. The intentional hero transparency starts at141 and joins the reviewed dissolve. Residual pale-green distant ground and cleaner/simpler street/facade remain recorded; no new source change requested. Silent diagnostic only.
