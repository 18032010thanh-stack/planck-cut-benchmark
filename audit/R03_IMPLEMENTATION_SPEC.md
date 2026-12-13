# Dream House V2 R03 — approved A+B implementation

## Scope and evidence

The user authorizes continuous implementation, actual GitHub rendering and
three QA rounds through the complete 599-frame, 24fps, 1080x1920 film. V1 is
archival and remains untouched. Characters remain native authored 2D Bézier
fills and ink. Buildings, cars, props, light and scene occlusion remain 3D.
No full 3D NPR character path, generated image or reference-image plate is used.

Takeover baseline: branch `dream-house-dual-20261212`, commit
`7f7662fa1b8861b978880abd73094617f9411fe6`; R02 render source
`9f1a4b776da88ba20d615af727bde2ee880bed1c`, run `49064493845`.
There is no recoverable later R03 commit among the examined branch heads and
recent commit history. All 93 supplied handoff files passed their manifest.
The original reference, 48 pairs, 12 boards, 8 before/after boards and user
markups were inspected. Original reference/marked photographs are private
comparison inputs, not redistributable repository artwork.

## Root causes and concrete changes

| Evidence / affected range | Root cause | Change / source owner | Reuse | Verification |
|---|---|---|---|---|
| F36 and rear views S01/03/05/15 | Rear arm band reads across back; hoodie fold lacks volume logic | `poses.py`: rear shoulder/sleeve and hanging hood contours | Native rear head and accepted shot timing | Hood visibly behind neck; two arms attach to shoulders, no extra dangling sleeve |
| F60 S04 | Detached black lower lash makes extra eye-like island | `views.py`: one eye silhouette with consistent brow/cheek axis | Existing 3/4 head topology | Exactly two eyes, nose and mouth on same turned head |
| F100 S06 | Shared cheerful mouth and front-like palm logic violate shrug | Authored tense mouth, consistent 3/4 features, new native hand contours | Existing torso/camera, expression key timing | Head turn, gaze, asymmetric shrug and fingers coherent |
| F175 S08 and dialogue | Mouth axis/width and nonuniform face ink | `poses.py`, `expressions_dialogue.py`, `drawing.py`, `hands.py` | Accepted front hair, body and transition | Mouth below nose, consistent outer/inner ink, no hand block shapes |
| F281 and all work states S12/S13 | Bounding-box placement separately scales x/y; head and limb anatomy changes to fit inferred rectangles | `film_actors.py`: one height-based scale, center placement and matching support remap | Existing accepted pose intervals and camera motion | Native body scale x/y equal; actual silhouette judged against frame, no squash |
| F299/314/318/321/346/366 | One symmetric folded-leg drawing repurposed as many different actions | `poses_ab.py`, `pose_support.json`: rear 3/4 kneel with raised front knee, planted foot, rear knee and folded shin | Palette, curve engine, separately authored head library | Anatomy/readability, foot/knee support, machine occlusion and grip |
| F300/305 | Upright pose and elbows give no pushing weight | A+B braced legs, tilted torso, forward extended arms and palms | Exact car-removal timestamps | Hands meet car, force direction and center of weight credible |
| F311 | Generic knee pose looks standing behind tall tub | A+B front kneel, angled face and hands over tub | Native tub and event timeline | Head/arms readable, lower body hidden by actual tub geometry |
| F335–338 / F341–345 | Feet treated as beam support even when legs should hang; reused standing/crouch | Explicit hand-supported dangle, seat-supported profile crouch and independently drawn rear beam seat; hidden construction joints, exported contacts | Beam geometry and roof events | Hand/seat at beam height; legs below beam or folded above; no floating |
| F220/255/300 | Latest asset overrides reverse car body direction; S11 shell built without facade | `film_environment.py`, `ruin_v3.py`: corrected car yaw, existing real facade/shutter and event-preserving staging | Licensed wrecks, shell, machinery | Side/rear car orientation, shutter continuity, no fake holdout |
| Ruin floor, trees and roof light | Uniform saturated debris and flat material/lighting response | Warm pale floor center, dark dirt at perimeter, bark/debris variation and controlled light | Existing textured materials, physical assets | Dirty but readable plane, no pink uniform noise; vegetation depth |
| S14–23 premium room | Ceiling very dark; weak broad fill and hotspot contrast | `materials.py`, `scene_lighting.py`: pale structural material and larger diffuse support | Existing room layout, furniture, cloth, conduits, glass | Bright pale concrete, visible black services, soft grounded shadows |
| F461 | Long-lens frame included the wrong street geometry; risk01 closer camera then made cars too small | Restore distant camera/car scale; correct the actual concrete forecourt and street furniture | Actual facade, hero cars and door timing | Source-like car-to-door size, broad physical paved foreground, no red blockers or extra lane markings |

## A and A+B method selection

A handles medium/close-up expression, hands, hoodie and dialogue because these
need coherent drawing design more than pose solving. A+B handles crouching,
kneeling, pushing and beam support. Its independent construction specifies
head/neck/chest/hip, shoulders/elbows/wrists, knees/feet and the actual support.
Hidden native empties preserve these landmarks; finished art is separately
authored. A skeleton is not automatically promoted to visible artwork.

The R02 actual image is the prior A baseline. R03 actual images at the same
frames compare improved A and A+B in the real product scenes. No detached demo
scene is introduced. All candidate claims stay `REQUIRES_VISUAL_QA` until the
corresponding GitHub output has been viewed.

## Dependencies and execution order

1. Freeze takeover/checksums and source audit. Recover verified original assets.
2. In parallel: A face/hand library; A+B contact/pose library; physical
   environment/material repairs; renderer/provenance audit.
3. Integrate proportions and support into the existing actor/camera bake.
   Validate native source syntax, dependency closure, shot construction and
   exact event boundaries without rendering locally.
4. GitHub first risk frames: close faces, hoodie, ruin/cars, difficult work,
   beam and premium interior. One frame/job, max20, native1080, Cycles32,
   no duplicate packed scenes. Download individual completed artifacts early.
5. QA round1: same-frame source/R02/R03 visual comparison, mark defects honestly.
   Fix fundamental causes; if two iterations stall, reassess within A+B.
6. QA round2: remaining 23-scene coverage plus short contiguous intervals
   for camera/action/contact/mouth/cut transitions, sound and effects timing.
7. Render full 599-frame final candidate on GitHub. Reuse only approved frames
   with explicit dependency/quality provenance. Include29 transition plates.
8. QA round3: full film image/motion/audio, frame counts, dimensions, decoder,
   event and boundary checks. Recover only failed/affected jobs. Deliver only
   after all material defects are resolved, or explain a real access/runtime
   limit without claiming completion.

## Locked temporal rules

The23-scene order and599-frame scope stay unchanged. Direct neighboring-frame
audit corrects one inherited boundary: S08 ends184 and S09 begins185, matching
the already-correct actor state. The old camera table switched one frame late.
S07 native camera continuation through155–161 is extrapolated only for the
existing transition plates; its main118–154 keys remain unchanged.
S12 has29 deliberate held-pose/cut intervals.
Removal first-absent frames: near car306, rear car308, wheel311, tub312,
engine314, lathe320, window machine322, flywheel324, pipebank326, riser327.
Roof: clean beam332, partial open334–335, all open336, install339–342,
closed343. Floor remains dirty through363; flash and BRO cue remain at their
source events. High-five F588 is precontact,589 contact,598–599 recoil.

## Acceptance and risk controls

No native construction check alone grants visual PASS. No render is called
final before full599-frame and sound review. Every changed module belongs to
both frozen dependency manifests and packed Blender source. Original asset
downloads remain hash pinned; model/material manifests and source licenses
remain unchanged. Reference photographs never become rendered textures or
public repository assets. Existing source/animation that already works is
retained unless a verified new defect requires a targeted change.

## Actual risk01 findings and second candidate

Run49087063837 produced18 native frames from commitb456903. Direct review
records are `qa/r03/round1_actual_graphics.json` and the independent character
review. The technical success did not pass the complete film. Targeted changes
address the remaining shoulder closing line, mild/strong/downward head views,
compact push silhouettes and independent arm contacts, physical machine base,
roof endpoint9.25, near beam section.55m with unchanged upper support, and rear
seated F341. A near-camera reveal hypothesis was rejected using the actual
image. Large foreground gym equipment is moved along the actual wall so both
characters remain readable; daylight emitter proxies must not appear as
white discs through intact glazing.

Risk02 requests48 native pictures covering23 scenes and the18 consecutive
high-five frames. Risk03 requests44 beauty pictures covering141–161,299–310
and335–345, with29 native auxiliary images. The existing48-beauty limit is
retained. A narrowly declared auxiliary probe is necessary to inspect the
finished dissolve before opening full production; it does not grant a phase
or quality pass. Exact-source overlap is reused only with frozen plan proof.

Full production is one native-quality candidate. After three substantive
reviews and all required corrections, the same verified final encode may be
promoted without duplicate rendering or lossy re-encoding. Every acceptance
record must identify the source revision, frame coverage and actual evidence.
