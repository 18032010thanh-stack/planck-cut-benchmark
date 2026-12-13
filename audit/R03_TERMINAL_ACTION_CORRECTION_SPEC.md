# R03 consolidated entry and terminal action correction

Status: **evidence collection; native production source remains frozen.** This is one bounded correction proposal for the first complete-film review, not a new render request or a whole-film approval. Reviewer: `character_audit`; independent corroboration: root.

## Production basis

The current full candidate is bound by `r03_full01/plan/render_plan.json`, SHA-256 `898e552f70dfd62503511fcb65c8f7e45114892f0ec0a0316947220f7edba106`, native source `c00a000c0608cb7785fe958409a285f58659e25b10d4fcaff531a9f76dd827c9`. Opening scenes use the plan's approved leaf frames from ready source `c73b6673df3ee8ab9752801a152e6b84a181d34b0f38283b7e5748c1d2659b93` and earlier named artifacts. The current c00 changes do not touch these opening scenes. Every clip below has a per-frame origin receipt; reuse is not relabelled as a new render.

Reference: `handoff/reference/REFERENCE.mp4`, native 24 FPS. Frame F uses time `(F-1)/24`; stated end times are exclusive. Reference frames are inspection evidence only. None may become production art.

Machine-readable coverage is `qa/r03/terminal_action_audit.json`. It lists all 23 scenes, distinguishes main-beauty character absence from the S07 hero auxiliary composite, and leaves incomplete actual sequences explicitly pending. No code-only suspicion is counted as a visual failure.

## Root cause shared by the confirmed omissions

`film_actors.install_actor_for_frame` caches a drawing per state in `_SYSTEMS`. A factory reading the current frame only at construction cannot produce a later expression or pose unless the state changes or the drawing contains correctly keyed, independently authored visibility groups. S01, S02 and S03 therefore retain their cached terminal drawing. S04 adds shoulder rotation keys to one generic palm-up arm and a coarse two-state speech schedule. That rotates the early hand behind the head and omits the source's distinct cheek pose, teeth grin and terminal lowering.

The established head construction, body proportions, hand library, 3D environments and cameras remain reusable. The correction should add the missing authored action phases and explicit frame coverage. It must not recreate the accepted character system or use mechanical rotation of the old arm to simulate a new pose.

## Confirmed corrections

| Scene / exact bounds | Actual evidence and reference action | Root source cause | Bounded corrective method | Reuse / affected outputs |
|---|---|---|---|---|
| S01 F10–11, time 0.375–0.458333 s | The source near elbow bends and withdraws the hand toward the torso before the S02 cut. All 11 native frames were viewed; F10–11 retain the hanging arm. No detached hand or malformed shoulder is visible. | One `S01_REAR` drawing for F1–11; no terminal arm phase. | Independently draw the bent sleeve, forearm and resting hand with a continuous shoulder. Keep valid rear head, torso, camera and environment. Add an explicit terminal state or keyed authored group. | Beauty F10–11 only, subject to runtime/shutter proof. Preserve F1–9. |
| S02 F33–35, time 1.333333–1.458333 s | Source F31–32 has closed eyes and a closed downturned mouth, which matches the candidate. Source F33–35 returns to weighted half-open eyelids and a broad teeth grin. Candidate F33–35 keeps closed lids and the downturned mouth. Root independently confirmed F30–35 in `root_scene_review/S02_F0030_0035_EXACT_COMPARISON.jpg`. | `hero_cross24` contains fixed closed eyelids. `_cross_expression` switches the mouth to closed at31 and never restores the terminal grin through35. | Reuse the accepted front head, crossed arms and teeth-grin construction. Author the weighted open eyelids as an expression group for33–35; restore the grin in that interval. Do not alter the head angle or F31–32. | Beauty F33–35 only if runtime/shutter proof preserves F12–32. |
| S03 F53, time 2.166667–2.208333 s | Source F51–52 holds the rear pose; at53 the near elbow extends farther screen-right with a small head/upper-body turn before the S04 cut. All18 native frames were viewed; the held rear template persists through53. Hood/neck/arm silhouette is otherwise coherent. | One `S03_REAR` cache entry and no independently authored terminal phase. Whole-drawing camera placement does not supply the missing arm gesture. | Independently author the extended near sleeve/hand and any necessary coherent head-angle adjustment for53. Preserve the established hood distinction and body placement. | Beauty F53 only if F36–52 and their exposure samples are unchanged. |
| S04 F54–55 entry, time 2.208333–2.291667 s | Exact source54–55 shows a curled hand clearly in front of the lower cheek/chin. Candidate54 rotates the hand behind the head;55 raises a straight palm too high. Source56 opens the palm outward; the held candidate arm from56 is coherent. | `_part_action` applies shoulder keys54=-76°,55=-28°,56=0° to a single palm-up arm. This is the wrong construction for the cheek pose. | Author a connected cheek-level sleeve/forearm/curled hand for54–55. Switch to the already valid held palm-up drawing at56. Use hidden B shoulder/elbow/wrist landmarks to check continuity; no rigid cutout rotation. | Pose-only beauty54–55; retain held body/arm56–67. Mouth changes below are a separate visibility dependency. |
| S04 mouth F54–68 | Every source and native frame54–68 was directly inspected. Source schedule: teeth grin54–59; small speech60–63; closed downturned64–66; teeth grin67–68. Current schedule uses small speech54–55/58–62/65–68 and a closed smile56–57/63–64. The source body hold56–67 is coherent and should remain. | `views.apply_turn_motion` has only one opening and one curved closed stroke, with coarse ranges54–55/58–62/65–68. It cannot express the observed three mouth phases. | Reuse the accepted 3/4 eye/nose/chin construction. Add a teeth-grin and downturned closed-mouth group on the same facial axis. Exact visibility: grin54–59, small60–63, closed64–66, grin67–68. Preserve small-speech60–62 geometry. | Final beauty54–68 is the conservative contiguous dependency interval; exact unchanged60–62 reuse may be proved but must not be assumed. No new generic face restyle. |
| S04 F68 terminal, time 2.791667–2.833333 s | Source68 shifts head/torso screen-right, lowers the near palm and brings it inward toward the face; the lower hanging hand becomes more exposed. Candidate66–68 changes only slightly and holds the palm high. Source67–68 retains its teeth grin. | Last arm key is only4° at68, with the same cached held drawing and no terminal body action. | Independently author the lowered connected sleeve/forearm/palm for68. Apply a whole-head/torso translation only if its unchanged view is structurally valid. Retain the successful head construction and body proportions. | Beauty68; combine with the S04 mouth/entry correction rather than launch another probe. |

The minimum confirmed union is F10–11, F33–35, F53 and F54–68: **21 frames** before any later-scene findings. This count is not a final dispatch request. The complete23-scene terminal review must close first, and any new actual-confirmed defect joins the same batch.

## Required source design and integration

1. Record each source action phase with explicit start/end frames. Use a separate cached state or constant visibility groups for separately authored drawings. Factory-only frame conditions are insufficient.
2. Reuse accepted geometry by reference. Fresh arm silhouettes must have complete shoulder-to-wrist structure; hand topology must remain continuous and clean. No anisotropic scaling, rigid limb rotation to fake a pose, or reference-pixel art.
3. Keep expression groups on the same established face plane. Head yaw, eyelids, nose, mouth and chin must agree; do not revive the earlier third-eye or mixed-view defect.
4. Keep changes in a separate draft/worktree until the parent integrates the consolidated batch. Do not mutate the frozen render dependency set or request file.
5. Include any new helper in the source manifest/import closure before a production build. Rebuild the reusable native character archive only after the final source freeze.

## Native acceptance gates before rendering

- Build each actual shot, then bake/evaluate the entire state interval. Verify the entering and terminal drawing really changes at runtime and that the cached earlier drawing does not persist.
- Compare unchanged objects, evaluated world coordinates, visibility and mesh/curve hashes outside the declared interval. Check center and exposure samples, not only integer frames. If motion blur uses a centered0.45-frame shutter, test F±0.225. Event keys may be placed at half frames only when that preserves the observed source cadence and reuse proof.
- Verify body/head bounds, shoulder continuity, wrist/hand joins, face-axis agreement and intended screen landmarks. Hidden B guides do not appear in the beauty output.
- Keep camera, environment, caption timing, sound and already accepted shots unchanged. Do not infer a visual pass from a geometry or provenance pass.

## Production acceptance gates

- Render the consolidated affected partition on GitHub once; recover all independently proven unchanged frames at their immutable leaf origins.
- Compare exact reference and native candidate at every modified frame, including the preceding/following cut context. Review each complete corrected scene at native24 FPS and then the full599-frame film with production effects and audio.
- Check terminal action readability, entry/exit continuity, mouth timing, coherent anatomy, occlusion and contact. Verify all23 scenes and all599frames are present; carry unchanged accepted evidence by hashes, not repeated micro-renders.
- Complete three documented visual/film rounds: (1) graphics, characters, environment and details; (2) motion, interactions, camera and pacing; (3) whole-film content, effects, lighting and audio. Technical/provenance validation is an additional prerequisite, never a substitute for one of these three rounds. Verify audio packet identity separately and do not claim listening unless audio was actually reviewed. Do not label this specification or a preview as final completion.

## Evidence clips

| Evidence | Local path | Exact reference interval | Video Tool source |
|---|---|---|---|
| S01 native11 frames | `r03_ready01/motion_review/finished/V2_F0001_F0011_FINISHED_DIAGNOSTIC.mp4` | 0–0.458333 s | `sediment://file_00000000b064820b8d5ae0ee5d8cfca5` |
| S02 native24 frames | `r03_full01/motion_review/finished/V2_F0012_F0035_FINISHED_DIAGNOSTIC.mp4` | 0.458333–1.458333 s | `sediment://file_00000000762c820b849a2cdffc6bff93` |
| S03 native18 frames | `r03_full01/motion_review/finished/V2_F0036_F0053_FINISHED_DIAGNOSTIC.mp4` | 1.458333–2.208333 s | `sediment://file_00000000a68c820b96d4c04475663ad6` |
| S04 native15 frames | `r03_full01/motion_review/finished/V2_F0054_F0068_FINISHED_DIAGNOSTIC.mp4` | 2.208333–2.833333 s | `sediment://file_00000000bec0820b82576064d3c488c6` |

S02 full-sequence review is still pending at this document revision; its terminal33–35 and source31–35 were directly observed. S01, S03 and S04 complete native sequences were directly observed. Silent diagnostic clips do not constitute an audio review.


## Actual-production extension: S06 late phase113–117 and low-work312–314

The opening21-frame draft has a separate native-only proof over all23shots,599integer frames and642shutter/boundary samples. No authored curve/material/visibility signature outside that union changes; root transforms,cameras,state table andcache order are unchanged. Thirtynew fills have positive sampled area andno strict contour self-intersections. This is not visual approval. Draft patch andproof are historical while the coherent final correction expands.

**S06 F113–117 — confirmed late phase omission.** Exact reference111–112 retains the strong left-facing shrug;113 switches to a milder, nearly front-facing head and cupped hands.113–114 uses a narrow grin;115–117 closes the mouth and lowers the cupped palms slightly. Verified native113–117 keeps the strong-left head and splayed hand shapes from the state factory. Mouth114 and116–117 also use the wrong phase. Root cause is the one-timeS06_SHRUG89–117 drawing cache plus coarse speech keys. Add an independently authored coherent late head (crown,face,ear,neck,brows,eyes,nose,mouth) and connected forearm/palm contours, with explicit113/115 visibility phases. Preserve89–112 and neighboring centered shutter samples; retain the accepted body foundation where geometry supports the action. No old-head rotation,warping ormirrored face substitute. The character action union is now26frames (opening21 plus113–117), pending the low-work addition below.

**S12 F312–314 — confirmed action target/pose failure in c00 actual.** The corrected c00actor placement clears the flywheel stand from the head,wrist,knee and soles, and the one-front/one-rear leg topology is coherent. It still reads as an upright resting kneel with wrists at the thigh. The reference works down/forward at a local dark mound; that mound is missing because broad debris cleanup removed it at283. Environment audit owns a separately retained grounded mound with exact disappearance315, and supplies a surface/projection target. Character audit owns a fresh coherent low-work torso and bent forward/down forearms in the separate draft, retaining the successful head style and clear sole relationships wherever valid. No wrist-to-shaft substitution. Integration needs a combined actual-context native check; production images remain the visual gate. F311 tub-hand visibility is a separate pending observation, not a PASS or an authorized broad pose rewrite.
