# R03 production environment QA

Status: partial actual review; full599-frame gate remains open.

The ready partition is bound to native variant`c73b6673df3ee8ab9752801a152e6b84a181d34b0f38283b7e5748c1d2659b93`, run49093945263, commit`c7f1f11f05d5cdc1946878e73012817adbfdcb1c`. Some finished sequence inputs are explicit, hash-verified approved reuse; the JSON ledger retains each originalrun/source and reuse-proof hash. No material was silently relabeled as a new render.

Full evidence: `qa/r03/production_environment_actual.json`. Separate corrected dissolve: `qa/r03/dissolve_141_161_environment_review.json`.

## Reviewed scopes

| Scope | Actual visual check | Result and limitation |
| --- | --- | --- |
| S01 F1–11 | All11finishedframes at24FPS; house popup and settling, real road/fence/trees, stable lighting | Scoped PASS. Pale-green distantground/detail differences remain. No full-film claim. |
| S03 F36–53 | All18finishedframes plus native anchors; improved neighborhood/asphalt, intentional mansiondrop40–42, stable landedfacade43–53 | Scoped PASS environment continuity. No boundaryreset41/42 or47/48. Leafshadow/facade detail residual remains. c00finish uses explicit approvedc73 inputs. |
| S04 F67–68 | Two nativePNGs; soft park depth, clean silhouette separation, adjacent lighting | Scoped PASS environmentstills only. Character/expression separate. |
| S07→S08 F141–161 | All21finishedframes; actor fade before background crossfade, complete hands, no ghost/alpha hole | Scoped PASS compositing/lighting. Existing blue-green vs purple referencepalette residual. |
| S17 F446/451 | Two native opening anchors; texturedconcrete forecourt/singlejoint, closedshutter then initialgap | Scoped PASS beginningstills. Latercar scale and fullshuttermotion pending. |
| S23 F582–599 | All18finishedframes; intact glazing, rack clearfriendfeet, stable room/car, impact589–597 and normal598 | Scoped PASS environment/lighting. Foregroundbench partly hideshero trailingfoot beforeimpact and nearsheel599; no exact all-shoe-contact assertion. |

## Still required

Corrected production actuals must establish enginebase/sole clearance at299, authoredexteriorarms303–305, and groundedwhole-actor placement312–314. Remaining scene sequences, cross-cut boundaries, the full357–367 renovation flash, audio and the assembled599-frame final require direct review. Nativegeometry checks are not substituted for the newactuals.
