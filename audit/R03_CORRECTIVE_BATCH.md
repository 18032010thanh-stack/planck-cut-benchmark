# R03 A+B corrective batch — actual Risk02/Risk03 findings

This batch implements observed product defects. It is not a visual approval or a new production direction. All final characters remain authored flat Bézier artwork; hidden joint landmarks only support construction. No reference pixels or generated pictures are production inputs. V1 remains untouched.

## Frozen corrective scope

| Evidence | Root cause | Implementation and retained work | Actual verification |
|---|---|---|---|
| F36 hood had a short crossed inner ink junction | The sleeve closure continued through a garment fold | Remove that inner continuation only; retain approved hood silhouette and neighborhood | Full candidate F36; the prior material hood/hand error already passed Risk02 |
| S05 F69–85 omitted a real hand and its lateral motion | One cached rear state was reused for two distinct actions; generic cleanup from S03 was overapplied | Separate69 thinking hand from70–85 crossed arm, independently draw contours, translate the complete drawing using measured X keys | All17 consecutive Risk04 pictures; native full-shot state/position check |
| F175 relaxed hand looked split into narrow strips | Long open thumb slit and narrow finger group | Replace only RELAXED hand contour; retain face, body and all other palm libraries | Seven S08 pictures plus all21 new hero alpha plates and finished dissolve |
| F185 had a sharp background | S09 camera did not enable depth of field | Focus1.85m, aperture1.4; retain existing actor plane, camera path and lens | Risk04 F185; entire S09 reviewed in full candidate |
| F299 forward leg appeared standing; palms did not reach engine | Generic knee projection and inherited prop staging | Author short foreshortened front leg; move/turn intact engine and its wheel, preserving dimensions/floor/removal events | Risk04 F299; actual-mesh wrist gaps22.7/24.0mm, zero added core-joint occlusions across263–305 |
| F303–305 gazed outward while pushing | Wrong independently authored head view selected | Reuse the downward three-quarter drawing uniformly; new continuous neck/hood, same body, wrists and feet | Risk04 F305; native contacts18.3/14.3mm |
| F312–314 used the opposite front leg | One kneeling mode was used for opposing work directions | Reuse already validated rightward kneel; retain separate leftward kneel at317–319 | Risk04 F314; thin stand partly occludes knee/wrist and must be judged in actual pixels |
| F321 base looked like a brown cabinet | Excess rusty brown in new casting material | Dark cast iron with sparse rust; geometry and contact surfaces retained | Risk04 F321, plus material context F220 |
| F366 had wrong knee direction and lowered hands | A generic lowered-hand kneel substituted for the observed raised forearm/palm | New action-specific near sleeve/palm and far resting hand on the established rightward kneel | Risk04 F366; wrist projects579,1068 native pixels. Source flash does not establish pressing a distant engine, so no false contact claim or two-meter prop relocation |
| F423 near hand hung beside hip | Incorrect dialogue gesture, not a missing limb | New foreshortened forearm and open palm at waist height | Risk04 F423 |
| F540 omitted the foreground car and chair | Rack-only camera fit discarded full-room composition | Adjust S20 camera and roll intact grounded chair0.55m world-X in this cut only; retain room assets/layout elsewhere | Risk04 F540; native floor and collision clearances recorded |
| F599 repeated F598 | Controller assigned identical final pose/sole values | New final-step torso/legs/forearms, same-view head translations, shared clasp and hidden joints | Risk04 F599; complete582–598 mesh hashes and shutter samples remain unchanged |

## Dependency and render plan

Freeze the complete51-file dependency closure, including the new final-step module, and bind exact asset locks and native1080×1920/24FPS/32-sample settings. The bounded Risk04 request expects48 beauty frames, renders34 and reuses only14 proven-unchanged S07 pictures141–154 from Risk03. All29 auxiliary transition pictures are newly rendered. No auxiliary from the old source is implicitly accepted.

Conservative affected beauty ranges are36–53,69–85,155–321,366,416–427,532–548 and599. New hero alpha141–161 is affected independently of the unchanged S07 main141–154. Source-only dependency changes never authorize unreviewed frame reuse by themselves.

The high-five last-step module is dormant before599. Native proof includes all17 earlier frame meshes and597.775/598/598.225 samples. Actual S23 motion blur is disabled (stored shutter0.5); the additional guard preserves earlier samples even if subsequently inspected with a shutter. S05 is a different shot and retains its own enabled motion blur.

## Review and next gate

Risk01, Risk02 and Risk03 actual evidence stays bound to its original commit/source and is not relabeled as this batch. Native checks establish construction/contact and source preservation, not rendered appearance. Root and specialist reviewers inspect changed Risk04 pixels and finished motion; then one full599-frame candidate is rendered with explicit exact/range reuse. The completed encoded movie receives23-scene graphics, temporal/contact/effect, and file/audio-integrity reviews. Only observed final evidence may promote it to final. Failed jobs and affected pictures are recovered separately.

Important evidence: `qa/r03/round2_actual_graphics_root.json`, `round2_motion_root.json`, `character_integrated_batch_native.json`, `corrective_batch_native_contacts.json`, `corrective314_366_native_supplement.json`, `highfive_finalstep_native.json`, `highfive_finalstep_shutter.json`, `highfive_finalstep_contacts.json` and environment review under `audit/evidence/r03/`.
