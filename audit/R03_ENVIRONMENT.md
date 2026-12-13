# R03 environment repair — source causes, implementation and gates

Status: implemented candidate; **not visual or motion PASS**. The input evidence
is the private handoff's 48 R02 pairs, 12 boards and eight before/after boards.
All boards were viewed. The reference images/video are not copied into this
public source document. Frame indexing is one-based at 24 FPS.

## Decisions based on the real before/after evidence

The R02 architecture, existing sourced cars, furniture, gym equipment, room
shell, intact window system and native event framework remain reusable.
The removed white mansion staircase stays removed. The R02 remote operation,
door opening, dialogue ground placement and shutter opening are improvements
to preserve. The R02 dark ceiling and car orientation are not accepted merely
because they are newer: the earlier near-wreck side view read better than the
R02 frontal hood. Repair the responsible transforms instead of rebuilding cars.

No character 3D/NPR route, generated imagery, reference texture, holdout masking
or local image render is introduced. Existing global color management remains
Standard / Medium High Contrast at unchanged exposure.

## Confirmed causes and implemented corrections

| Evidence | Confirmed source cause | Implemented correction | Affected scope / reuse |
|---|---|---|---|
| F220, F281, F294: hood dominates and speckled pink resembles stone | `film_environment.build_cleanup` replaces the near NSX's side-facing import yaw with +0.541886 and enlarges it 1.16×. The paint uses high-frequency concrete luminance with a bright pink ramp. | Restore the licensed dimensions, stage root at (-1.50,6.80,0.026), yaw -1.12, keep a real front exit for F300–305. Use broad muted paint/rust islands while retaining photographic normal/roughness. | S10–S12. Keep the damaged NSX topology, dents, missing glass and exact source asset. |
| F255: sky behind kneeling hero | `build_cleanup` only requested an exterior shell for S09, although S11's camera faces the front facade from inside. The wall and shutter were literally absent. | Include the real front shell for S11; its shutter stays physically closed. Reuse the existing weathered shutter/plaster treatment. | S11. No background image, view-dependent fake wall or actor mask. |
| F300: rear car faces camera | R02 substitutes yaw 3.20595 for a car that is transverse in the source. A rectangle fit concealed the incorrect long axis. | At F300–305 set the rear root to (-1.45,10.30,0.025), yaw -1.45. At F306–307 keep the departing foreground remnant at (-2.50,4.90,0.025), yaw 0.15. First absent stays F308. | S12. Preserve sourced sedan meshes, wheel/door geometry and independent visibility. |
| F318: machine hides operator | `stage_cleanup_props` rotated the lathe -1.56339 radians, pointing its long bed into depth and presenting a large end silhouette. | Place the bed at (1.70,11.70,0.005), yaw -0.12, uniform factor 0.85; keep controls/work side accessible to pose construction. Move the drill to (3.02,9.90,0.025), yaw -0.14, factor 0.88. | S10–S13. Reuse complete isolated source lathe/drill components, adjust actor contacts together. |
| F314–F358: exposed floor uniformly grey | Photo/macro noise was spatially undirected, without a swept central route or accumulated edge dirt. | Add metre-space pale center and dark wall/rear margins over existing warm photographic floor. Dirty floor still persists through F363. | Cleanup and renovation. No overlay texture or flattened room lighting. |
| F340 onward and F489–599: heavy dark ceiling/flat room | Ceiling albedo was .075–.12 scene-linear, much darker than the plaster. Pendants were 45 W and indirect fills weak. | Ceiling .19–.29 with restrained warm tint; wall .26–.43, restored slab .32–.48. Broaden useful aperture/front/rear fill and raise pendants to 70 W. No exposure increase, no giant reflection card. | Renovation and finished interior. Preserve room dimensions, furniture arrangement and car paint. |
| F220: weak warm roof shaft | Small physical roof holes illuminate a restrained dust volume but the shaft is poorly readable. | Add one real area light above the actual roof hole, pointing into the room; dust density .014 and anisotropy .42. | Ruin lighting only. Light must still pass actual geometry; no glow image or shaft plane. |
| F0036: empty right context and shallow street | Near right tree at (10,-7) was outside the shot's main field; neighboring houses were distant against an empty plot. | Move the existing birch to a planted sidewalk edge, add a small real soil opening, bring existing sourced neighboring houses/tree layers into their actual lots. | S01/S03/S05. Main house geometry and native mansion drop remain untouched. |
| F135: almost horizontal cables at roof height and oversized lamp arm | First cable span runs laterally far outside the camera; near lamp arm occupies top-right unobserved area. | Route the near span in actual 3D from the top-left toward the measured utility pole, place streetlight farther along the side verge. | Exterior warehouse. Keep pole source footprint, facade and windows. |
| Talk backgrounds: repeated dark tree crowns | Five dense plane-tree crowns filled almost the same background region. | Reuse two plane trees plus more of the existing birch species at uneven heights/depths, allowing sky/branch gaps. | S02/S04/S06/S08. Retain alpha-safe leaf shading and source textures. |

## Contacts, native state and cross-module integration

Root names remain stable:

- `V2 original sourced wreck 0`: near damaged NSX; initial until F299, front
  exit at (-2.65,3.20,0.025), yaw .03 for F300–305, absent F306.
- `V2 original sourced wreck 1`: rear sedan; transverse push F300–305,
  foreground remnant F306–307, absent F308.
- `V4 cleanup control cover`, `V4 cleanup control engine`,
  `V4 cleanup control near_side_wheel`, `V4 cleanup control flywheel`.
- `V2 sourced rear machine group`: lathe.
- `V4 observed cleanup window_equipment`, `V4 observed cleanup pipe_bank`,
  `V4 observed cleanup pipe_riser`.

`audit/inspect_r03_environment.py` builds real native geometry without rendering.
It writes root transforms, actual mesh bounds, nearest-surface anchor candidates,
exact state boundary checks and real beam support heights. Those candidate
anchors are geometric evidence, not a certificate of visible hand contact.
The A+B actor owner must inspect the camera view and final motion as well.

The declared `cleanup_first_absent` remains: side wheel F311, tub F312,
engine F314, lathe F320, window drill F322, flywheel F324, pipe bank F326,
thin riser F327. Low pipe and riser are distinct existing meshes, not a
single merged prop. R02's native geometry evidence gives the bank a 1.65 m
width and .49 m height; it must be checked visually before replacing it.

Preserve clean beams first visible F332, retained near old roof F334–335,
fully open roof F336, new front roof F339–342, closed roof F343,
floor change F364 and machine return at F366. S13 lighting/material changes
must not erase these transitions.

## Remaining shot-by-shot verification

| Scene | Environment gate |
|---|---|
| S01 | Cottage unchanged; road/curb/soil/tree meet logically; rear silhouette handled by A. |
| S02 | Warmer open canopy has depth; no leaf alpha regression or distracting light bands. |
| S03 | Mansion drop timing and underside preserved; no restored white staircase; check F36/41/45 street continuity. |
| S04 | Same park identity and background depth; compare to S02 after character repair. |
| S05 | Modern house and the existing lateral camera move preserved; neighboring lot does not intersect the whip path. |
| S06 | Background must retain readable sky gaps at the wider shrug framing. |
| S07 | Cables run diagonally toward the utility pole; no foreground lamp arm dominates the roof. |
| S08 | Signal/pole preserved; background brightness does not wash out the 2D silhouette. |
| S09 | Existing raised shutter and reverse entry remain intact; real front detail remains behind hero. |
| S10 | Near wreck side orientation, warm material separation, clutter depth and actual roof shaft. |
| S11 | Closed dark shutter replaces sky; no vines/car crossing face, torso or kneeling contacts. |
| S12 | Every car/machine action has an actual visible object until its exact removal; actor contacts rebuilt against changed roots. |
| S13 | Beam top/hand/seat support, roof occlusion, warm clean ceiling, dirty floor until F363, F366 machine return. |
| S14 | Keep improved grounding and physical open door; camera and faces coordinated by root/A owner. |
| S15 | Existing real neighboring houses/trees remain; camera road slope and subject scale still need motion QA. |
| S16 | Preserve remote/open door; root adjusts shutter framing without deleting geometry. |
| S17 | Root moves camera closer to show the actual apron; keep shutter/car world arrangement. |
| S18 | Preserve GT-R asset; inspect roof/paint highlights and larger garage depth with revised light. |
| S19 | Two cars retain same layout; root adjusts framing only if needed, test white NSX detail is not clipped. |
| S20 | Reuse gym; camera must include the observed foreground car/chair while maintaining aisle clearance. |
| S21 | Reuse cached duvet and four pillows; judge cloth under corrected room light before remodelling. |
| S22 | Reuse desk/chair/screen/speakers; check wall/monitor highlights, crop and view outside windows. |
| S23 | Reuse room/props; foreground rack/bench must not hide feet or high-five, F589 actual contact and recoil required. |

## Validation policy

Compile and build-only checks establish technical viability. Source images,
exact-frame GitHub renders and clips establish visual/motion quality. A bright
still does not certify the scene or the final film. First risk frames should
include F36, F135, F220, F255, F299–300, F305–306, F318, F338/341, F461,
F489/516 and F588–589. Compare only changed shot dependencies; do not render
the entire film three times merely to satisfy three distinct QA rounds.
