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


## Corrected production311–314 — clearance solved, action target still absent

Native c00 actual311–314 from GitHub run49094850530 were directly viewed at1080×1920 and all four PNG SHA values independently verified. F314 SHA `29a4da8ee023f7291693b7a77cc6e545bc3d823ade10b2a6ad46c17930fcf4c0`.

312–314 now pass the specific visible silhouette-clearance repair: the stand does not cut the head, hands, knee or shoes. This does **not** pass the cleanup action. Exact source311–315 context shows the actor working low on a small dark mound at312–314; the mound disappears315 while the flywheel stays. Current actual has empty floor and hands close to the thigh/knee. Source code hides all ruin debris at283 and has no separate local mound group. Root has been sent this concrete event-granularity/target failure for one consolidated batch; no edit was made. Do not turn old shaft14.4/18cm gaps into a contact claim.

311 has the improved downward gaze, but its near tub wall hides both hands/most forearms. Source311 visibly shows a near sleeve/hand over the low prop top. This is recorded separately as interaction-readability residual for root decision; no new rig/prop change is authorized by this report alone.


## Production updates — consolidated repair gate

Current c00 actual299,303–304 were viewed and rehashed. Engine-base sole/toe clearance at299 passes its specific visible defect. Continuous diagonal sleeves and near palm at the car lip303–304 pass the old hidden-arm defect; head-angle fidelity remains separately qualified. Exact floor contact and the unseen305 endpoint are not inferred.

S08 terminal180–184 has a concrete camera failure: the reference background sweeps in opposite near/far parallax while the hero stays screen-locked, but current actual remains held. Root owns a separate real-camera/grounded-post correction. Its full clip is SHA `58b28f227480eeaaca685061bba7b3952d71544ad291407803efb943116b502d`; all30 input hashes verified. This review directly viewed180–184 and carries the earlier155–161 dissolve; it does not claim a new direct review of every162–179 frame.

S13 finished335–366 clip SHA `5c5cedda885934381295bceaebcb0ff707a7461999e32db307b95b396236a218`: all32 inputs verified;335–345 raw and after-effects hashes match the previously reviewed roof clip. Every new346–366 frame viewed. Wall/glass restoration and flash cadence are coherent, but exact reference exposes event errors: conduits353 versus actual354; staggered lamp installs355/357/358/359 versus all geometry356 and premature energy355; current three visible bars versus source four. Current flashback366 uses a clean floor instead of the old dirty floor. Root authorized one grouped correction using existing assets/events; no new model/material rebuild or micro-render.

Fresh low-work/tub geometry is being prepared separately: native checks establish submillimeter fragment contact312–314 and approximately2mm visible rim clearance310–311, but the new render remains the action gate. Main c00 actuals remain historical evidence and are not relabeled as final repaired frames.


## S09185–199 — continuous entry, separate motion-blur gap

Every current and source frame185–199 was viewed at24FPS. Current clip SHA `ec3f9d31a17434d6cb89fa548d1b7f4dbc6f9fd492311976ce0a60a13c665c3e`; all15 native inputs rehashed. Entry movement, hero staging and shallow focus remain stable with no job reset. The reference has strong radial/directional background streaks186–191, easing192 and mostly gone193. Current actual has DOF softness but no comparable motion effect. Source shutter enters around189 versus current191, a separate framing difference. Root was notified; no native camera edit was made while the consolidated environment patch freezes. A whole-frame post blur would incorrectly smear the hero/title, so a separate accurate own-art matte would be required for a post-only repair. This is a scoped continuity PASS, not an exact-effects match claim.


## S14 exterior dialogue367–413

Scoped environment continuity PASS from24 samples at12FPS spanning all47 frames; all47 input hashes verified. Current clip SHA `5fb54276b106e4e546e7247c6bc945f7ed49e7a59d00946c05d7f6caf51059c8`. Source anchors367/383/395/413 were viewed directly. Facade/shutter/paving/doorway relationships stay stable, opening flash clears normally and no lighting/job reset was observed. The unobscured shutter ROI has identical rounded mean RGB across all47 raw frames; small floor differences follow changed actor shadows.

Native near-tree canopy fills more upper-left than source. Source also shows more of the dark right door panel/handle; current crops this panel and includes a thin interior-light sliver. These are bounded framing/asset differences, not an inferred wrong open/closed door state. No new source edit requested. Character review and intervening-frame/final-film gates remain separate.

## Continuous S06, S11 and S16 review

All clip/input SHA checks passed against the immutable c00 plan; every native input was rehashed. Silent diagnostics do not establish an audio or full-film PASS.

- **S06 86–117:** 17 direct samples at12FPS plus117 show stable park depth blur and lighting. Entry86/88 torso termination/no trouser continuation is a real character defect; the character owner confirmed a narrow repair. Terminal113–117 acting repair remains separate.
- **S11 249–262:** all14 actualframes viewed, exact source sampled249/251/253/255/257/259/261. Real shutter, staged car behind hero and debris remain coherent without light/reset artifacts. Debris distribution and nose shape remain bounded asset differences. The native held temple-hands/frown misses the source entry and smile/frown phases; this was escalated to the character owner rather than mislabeled an environment PASS.
- **S16 433–445:** all13 actualframes viewed. Wall coverage/light stay coherent, but the source shutter responds to the remote at441 and rises through445; native is explicitly held closed through445. Exact next-shot446/448/450/452 shows an already opening door, not a cut reset; native446/452 is late. Parent authorized a bounded continuous event correction441–460 converging to the accepted opening461. One native projection/occlusion check is underway; actual repaired footage remains required. Worn shutter surface and stronger source shadow remain separate bounded fidelity residuals.

## S09 corrected post effect and S10 complete sweep

**S09 post-only revision:**97-sample output501328df8742ae32dd56de0476e1da02ade461f1831b2c2494fe801f855c5b4d was directly viewed at every frame185–199. Streak strength rises186–189, eases190–192 and clears193. Hero/title remain sharp, with no visible red ghost, repeated sky echo or step bands at360px review width. Original15PNG hashes match the already reviewed c00 inputs; finishing receipt5000bf4ba04f3c643205fb6d9bae5bb0600d1f6d50d7d15a6ae2eb5c50caa8f0 binds the effect and records actor maxdelta0 at all7affectedframes. Scoped effect PASS; separate doorway framing residual remains.

**S10 200–248:**25native samples at12FPS and13exact source samples at6FPS span the full49-frame camera sweep. The wreck faces left, layered debris has physical depth, and the roof/windows/machines retain stable geometry and illumination. No reset/pop/new temporal defect observed. Existing differences in debris/vehicle/machinery silhouettes, ceiling damage and greener/less hazy grading remain bounded fidelity residuals. All49input SHA checks passed. This is a scoped continuity PASS, not an exact appearance or final audio verdict.


## S15/S17 continuous production review (c00 plan, verified leaf pixels)

S15 F414–432: sampled environment continuity PASS. Ten native views at12FPS and five source views show stable foreground wall, paving, street and opposite vegetation/architecture, without a camera reset or light/geometry pop. All19input PNGs were independently SHA-verified against the clip receipt. The source has a more diagonal street, brighter pale forecourt and longer cast shadows; current tiled paving, camera angle and opposite-house silhouettes remain bounded fidelity differences. Acting at413–414 is reviewed separately.

S17 F446–475: all30input PNG hashes verified;15native12FPS samples plus exact475 and nine source samples viewed. The known early opening failure446–460 remains visible in this historical clip. Parent has merged the single441–460 event-curve correction, but its actual output is still required. The unchanged late461–475 reveal is continuous: both rear car profiles stay grounded and correctly scaled, the concrete apron and dark seam stay coherent, and no light/prop/job reset appears. Inherited differences remain in the more frontal camera, softer shutter/ground shadows and final lip framing. This is scoped late-reveal continuity approval, not full-shot or final-film approval.

S15 clip SHA256 `f6a85d44bfe4cfbe2850ba494e82def36195cc3760f3306408aa26a9d3183219`; receipt `949e36a03bd2023525c34a29387f59c54d0fe5bdeeac1d9e2753ae04fe12e4bf`. S17 clip `18f6b6e3baa9e0ff4b080c808a51d33c783c8e3e917218d61e972ec897c09e66`; receipt `21acf9bafc6697a1df53af6f45c5a27d9016f9444d957b5e64b34d609dd18f01`. Both are silent24FPS1080×1920 diagnostics bound to plan `898e552f70dfd62503511fcb65c8f7e45114892f0ec0a0316947220f7edba106`. Per-frame leaf hashes and actual sampling lists are retained in the JSON ledger.


## S18 renovated-room sweep, frames476–505

All30 input PNG hashes and the finished clip were verified. Sixteen native views at12FPS including exact505, plus nine source samples, show coherent car grounding/reflections, stable pendants/conduits/beam structure, and a continuous deep room with a readable gym, bed and chair. No object/light/job reset appears. The improved room light remains stable. Scoped sampled interior continuity PASS only.

Exact-reference residuals remain visible throughout: the lower/tighter candidate camera crops more of the car rear at left and omits the source desk/monitor at right; the source shows more ceiling/fixture positions. Candidate paint is brighter/silver and the rear-wall light pools are more concentrated than the source. These are inherited framing/material/light differences already present in489, not newly discovered event failures. They are retained without further room restyling or source churn. This verdict does not claim identical luxury styling or final-film approval.

Clip SHA256 `32b3663480fd5b77dc301c52ffb988596befe7d57ed03a6fea9ad04dd24f474a`; receipt `09706435c43d25bdcbd1e90e53bbf9870ae3863e96122d1bd22ee2a0d3f95760`. Native24FPS1080×1920 silent diagnostic, plan `898e552f70dfd62503511fcb65c8f7e45114892f0ec0a0316947220f7edba106`. Per-frame leaf provenance is stored in the JSON ledger.
