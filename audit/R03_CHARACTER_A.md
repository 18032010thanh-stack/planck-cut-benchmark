# R03 — Character A implementation and evidence

Status: authored candidate 1. Python compilation and native Blender geometry checks pass. No new visual or motion pass is claimed until actual GitHub renders are reviewed. The work changes V2 only.

## Evidence reviewed

The current approved A+B specification and R03 audit were read in full. Direct native-size comparisons were inspected at F0036, F0060, F0100, F0175, F0255, F0281, F0299, F0300, F0305, F0338, F0395 and F0588, together with all seven supplied user markup/pose images. The reference and marked images stay private; they are not dependencies of the renderer and are not copied into this report.

## Verified causes and implementation

| Frame / affected states | Evidence and verified source cause | Implemented change | Reused components | Required visual evidence |
|---|---|---|---|---|
| F0036; S01/S03/S05 | `rear_hero()` drew both a long hanging sleeve and a large crossed near forearm spanning the back, with skin fingers above it. The hood was a shallow neck band. This explains the erroneous rear silhouette. | The hood now drapes from the nape down the upper back. A crossed pose shows a near upper arm and elbow; its forearms are understood to be in front of the chest. The unused hanging sleeve is omitted for crossed poses. | Existing rear skull, hair, torso, trousers, camera placement and actual state timing. | The folded hood must read as cloth; the near arm must connect to the shoulder, with no extra arm dangling or horizontal forearm around the back. Check close and pulled-back house shots. |
| F0060; S04 | `hero_turn(..., expression='speak')` appended a detached black `near dismissive lower lash` below the near eye. It could read as a third eye. Speech and shrug also shared the same broad happy mouth. | Two connected eye silhouettes, purpose-drawn asymmetric dismissal brows, a smaller asymmetric spoken opening, same local head parent and the same observed mouth intervals. | Native curve system, authored 3/4 skull/ear/hair, existing gesture timing. | At native size and playback scale, exactly two eyes, no extra black island, clear turned face and correctly placed small speech mouth. |
| F0100; S06 | The shrug reused the broad speech grin, while hand paths produced narrow pointed digits. | Separate tense, teeth-bearing 3/4 mouth; grouped knuckle hand silhouettes with explicit palm, thumb and wrist construction. | Existing torso, upper/lower sleeve contours, state transition and gesture pivots. | Coherent face angle, expressive teeth shape, palms attached to sleeves, readable relaxed finger groups. |
| F0175; S08 | Front face speech used an asymmetric mouth centre around 107 on a 200-wide construction while the nose centre was around 100. The open oval was oversized. Front template contours were thin relative to the reference. | Speech variants now align on the front mouth axis; local mouth opening is smaller. Existing happy grin is redrawn on that axis. Outer front head/hair/ear lines receive a targeted 1.16 emphasis; interior detail is not thickened globally. Relaxed hands use rounded finger groups. | All observed mouth holds and transition frames, existing happy face/head, torso and sleeve outlines. | Mouth remains under the nose during all S08 speech changes; black border and interior whites read at 1080×1920 and playback size. |
| F0395; S14/S15 | The green jaw was round and centred left while its nose faced right. The mouth was too far left. A detached near-pupil piece and broad near-cheek patch weakened the construction. Hands were spread into repeated pointed spokes. | Purpose-drawn diagonal jaw/chin, mouth shifted under the nose, a connected eye silhouette, narrow side-plane shapes and restrained ear folds. The actual dialogue gestures now use separate near/far palm drawings. | Original hair identity, polo, standing legs, observed turn at F413 and question at F428, speech/gesture timing. | The green face must read as a 3/4 turn with a consistent eye/nose/mouth/chin axis. No detached wrist or finger spokes. |
| Green throughout film | Pixel sampling of the F395 comparison showed source cheek near RGB (200,129,83), while R02 was approximately (225,141,55). The drawing palette feeds Standard / Medium High Contrast. | Candidate brown skin inputs changed from `CE8B48 / D79B67 / BD7A45` to `BC8160 / C68A62 / AC7557`. | Existing flat emission material architecture and scene view transform. | Recheck F395 and F588 actual output. This is a candidate colour correction, not a measured post-change match. Changing global colour transform requires another check. |

## New reusable source

- `V2/foundation/art_v3/hands.py`: near palm-up, foreshortened far palm-up and relaxed hand contours, with wrist/palm/thumb construction anchors. These are native geometry paths; no raster is read.
- `V2/foundation/art_v3/character_bible.json`: identity, views actually needed by the film, construction axes, hand use limits, line hierarchy and QA requirements.
- `views.py` retains the authored 3/4 view method. `face_structure` records the intended head/gaze construction. Its angles are artist construction estimates, not a measured 3D head model or an implemented world-target gaze solver. The `gaze` argument records the intended target; actual eye shapes remain authored for each expression/view.

The hand library must only be reused for compatible action/view. Machine grips, broom control, beam support, one-knee poses and high-five need their own action contours/anchors under A+B; the palm-up library is not a replacement for those actions.

## Technical validation completed

`audit/R03_CHARACTER_A_GEOMETRY.json` contains the native Blender 4.3.2 results at F36/60/100/175/395/423/440. This run created editable curve geometry and native actions but did **not** render images locally. It checked:

- All filled paths are cyclic.
- All Bézier anchors and handles are finite.
- Two active weighted-eye silhouette objects exist for F60 and F100; the detached lower lash is absent.
- The crossed rear character has no extra hanging sleeve.
- Native mouth/gesture visibility actions evaluate at the sampled frames.
- New hand construction metadata is present for the affected close and dialogue poses.

Curve counts at these samples are 27, 47, 52, 58, 92, 82 and 57 respectively. They are technical build checks, not visual quality scores.

## Integration requirements and next checks

Add `hands.py` to the renderer's explicit source/dependency closure and embedded-source list, and retain `character_bible.json` with the source checkpoint. Do not count a missing dependency as a render retry problem. Include any new A+B modules in the same closure.

The first actual frame review should include F36, F60, F100, F175 and F395; F423/F440/F588 are regression checks because the shared face/palette is used there. Compare to the source at decoded frame index F−1. Review dismissal, shrug, dialogue and high-five at 24 FPS after stills. A technical GitHub success is not visual PASS.

The reference F281 and R02 illustrate another cause outside A: independent X/Y fitting of each full-body drawing into a placement box can distort proportions. The root A+B implementation owns work pose construction and uniform body placement. The successful original F24 artwork, S09 front expression sequence and S23 native timing have been retained rather than redrawn without evidence.
