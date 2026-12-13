# Video 1 production specification — observed reference

Source: attached `Selling-your-first-car_001_1080p(2).mp4`, SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. 1080×1920, 24 FPS, 623 frames. Reference and actual production Blender frames are both zero-based 0–622; do not add 1 to the production frame index. Container/audio extends to 26.006349 s; image duration 25.958333 s. Do not silently generate 624 images to fill audio padding.

`VIDEO_01_SHOTS.json` is the shot-level source: 24 shots with exact image intervals, observed black dips, risk frames, environment set, car state and interaction IDs. Camera focal lengths/positions are initial hypotheses, not recovered author settings. Adjust by matching image landmarks; lens, camera position and target must be solved together.

## Content and actual production scope

Owner parks his restored first car to take sales photos, becomes sad, remembers buying its damaged form, repairing it, driving it at night, a date, graduation and time together at the shore. He captures the sale photo; SOLD/bills transition introduces an excited new owner. Buyer brags and leaves with a burnout; original owner stands sad as smoke clears. A faithful recreation needs these memories and distinct vehicle conditions. It cannot be reduced to two people talking beside a red car.

Nine environment sets are actually visible: lookout parking lot, sunset driving road, large mall parking lot, enclosed garage, steel night bridge, neon palm street, campus forecourt, seaside, and palm-lined sale street. The same lookout and sale street support several cameras. Campus and mall only need visible exteriors. Garage and vehicle cabin are the interior sets the reference actually shows.

## Vehicle visual requirements

Restored hero: red E46/M3-style two-door coupe, lowered stance, black multi-spoke wheels, low-profile tires, yellow brake calipers, front splitter and two thin support rods, wide wheel arches, paired circular halo headlamps with warm white/yellow fog lamps, black grille, black mirrors, fender side vent. Rear view needs tail lamps, plate, subtle trunk lip, four exhaust tips. Car paint has smooth curved reflections, not a flat red material. Windows have actual glass/depth but the driver's side window is open during dialogue.

Dirty original: stock narrower body/front bumper, silver wheels, pale seats glimpsed inside, extensive beige dust/scratches and worn red paint. Close F211 shows the hood's near seam ajar/misaligned and a detached/jagged upper bumper edge below the near headlight; the headlight lens is still present. The missing black gap must be geometry/separation, not only a dark paint spot. F226 garage repair still has its near front wheel fitted. Owner kneels with a yellow/black cordless pistol-grip drill/driver held near the upper front wheel arch/headlamp-fender edge, not the central wheel lug bolts (adjacent F219–232 evidence). Do not remove the wheel in this shot.

Bare-metal repair: silver/stripped body at F234–246, near front wheel removed, open wheel arch with strut/brake hardware, gray block beneath sill. Upright separate silver multi-spoke wheel is gripped along its top and rolled left toward the arch. Native F237 and F245 prove the movement; it stays on the floor and is not visibly mounted by the end. This is a separate state from the dirty red garage shot.

## First five shots: immediate environment baseline

| Shot | Frames | Required view and set composition | Critical canary |
|---|---:|---|---:|
| S01 | 0–14 | Driver-side door/window close; front points image left, downtown silhouettes behind, very warm low sun; full cabin anchors | 7 |
| S02 | 15–35 | Rear three-quarter parking, mountains/low roadside structures, yellow bay paint, roadside poles/rails | 25 |
| S03 | 36–69 | Low front quarter, front wheel/bumper, broadleaf tree right, palm/utility pole left; space for owner beyond nose | 52 |
| S04 | 70–94 | Close front fender; PARK HERE board left, vertical MILK sign/green billboard right; mountain/fence depth | 82 |
| S05 | 95–107 | Wide low car-front portrait, skyline and low sun left, space for crouched photographer foreground left | 101 |

Use the images in `cuts_1.jpg` and native frames for composition. The coordinate proposals in JSON define car-forward +X / left +Y. The vehicle module's native axes are forward −Y / left +X; mapping is `(x_native,y_native,z)=(y_proposal,−x_proposal,z)`. These are inferred working frames; calibrate on screen and export actual matrices after build.

## Environment density and materials

Lookout pavement is mottled gray-brown with perspective-correct joints, worn yellow bay markings and subtle reflected sunlight. Low rails/fence and foreground bushes sit at distinct distances from the towers. Dense broadleaf foliage, palm trunks/crowns, utility pole/cables, billboard support structure and layered mountains are visible; an empty plane plus distant tower boxes is insufficient. Sun-facing car panels carry large continuous highlights and darker reflected forms. Ground contact and tire shadows remain obvious.

The sale street has red/gray curb paving, white/teal and pink/white tall buildings, street lamps, many palms at varying depths, distant vehicles, a white van passing during S22, and greenery and the fallen red door/mirror at the final reaction (no separate bench is supported by adjacent frames). The white van is a background moving prop with its own world track; it must not slide with the camera. Departure smoke originates at the rear wheels and trails across the sidewalk foreground.

Garage ceiling occupies much of both repair shots: rectangular cream fluorescent lights, dark supports/pipes, brown wall structures, warm stained floor and one small bright window. Rendering only the car and a plain wall will fail this framing.

Night bridge: massive dark steel diagonals/verticals, moon through upper-left gap, deep blue sky and light ground plane; smoke behind rear wheels. Neon street: mixed green/cyan/magenta/yellow facade emissions and actual reflection on red paint, central high-rise and palms. Campus: cream angular building/palms and long sun shadow. Beach: horizon, sparse palms with bent trunk crossing upper-right, time-lapse sky/light from golden to saturated orange and purple.

## Non-character motion and compositor dependencies

- S02 parking arc, S08 front road tracking, S13 pivot/burnout and S23 departure require coherent vehicle/wheel trajectories. Direct keyframes can reproduce them; no full driving simulator is required.
- S12 detached wheel remains upright and grounded while moving left toward hub. Its rotation must follow translation rather than independently looping.
- S16 changes daylight/time strongly while camera, car and seated-person position remain stable. Match sun/sky at F299,311,323,329. This change is part of the shot, not a series of unrelated backgrounds.
- Smartphone S07/S18 needs a second render camera for the live view of the same recreated environment. That rendered view may feed the phone screen. The reference frame must never feed it. Phone/hand pose requires structural anchors now; final hand drawn later.
- SOLD stamp and grayscale bill burst first appear at F383 (F382 remains pre-burst), expand to foreground, wipe to white F388–392, then reveal cabin F393–402. Keep deterministic bill seed/curves for chunk rendering. Use newly drawn or licensed bill graphics; the task's source footage is comparison material, not a render texture.
- Black transition frames retain the yellow title. Exact frames: 186–187,201,218,233,247–248,262–263,277–278,291–292,333–334. Do not mistake these for failed renders. Their neighboring shots also fade, as documented in JSON.
- The final impact light pulse is at F560, not F570. Brown dust and dark corners are strong around F570 and persist more lightly at F598. Adjacent F571/F572 show a detached red door with pale inner surface and dark side mirror; preserve the actual part identity rather than substituting a bumper strip. Wheels must meet road Z0 despite the raised sidewalk origin. A single loose registration plate turns and bounces before settling; do not duplicate it. Match effect decay without hiding wrong geometry behind arbitrary opaque smoke.

## Hand-prop evidence refined after R04

- The small phone is absent in the inspected S03 F40/F52 views and visible by F64 near the waist. S04/S06 expose a bronze/gold back with three large lenses. The locked smartphone has three actual rear lenses; texture-atlas islands are not a valid lens count. Reuse its native body/optics, and fit orientation/layout from adjacent views before any source-island adjustment. Final finger binding belongs to the character stage.
- F404/F410/F420 show a strapped banknote bundle with a pale central band and stacked paper edge. It is not a single folded note. The three-digit cartouches and small-portrait layout support an older-design USD100; the exact series is unreadable. Verify a lawful matching front/back source separately from the USD1 burst texture. Keep bundle, band, paper depth and hand anchors as actual geometry.

## Interaction interface to export from the environment

Every record needs `shot_id`, `reference_frame_start/end`, `object_id`, `parent_object_id`, `coordinate_system`, actual `matrix_world`/`matrix_local`, world-space contact point or path, normal/tangent directions, semantic role, occluding object IDs, and status. Use `PROPOSED` until exported from a real built scene and checked in rendered frame.

| Interaction IDs | Required environment relation |
|---|---|
| driver_seat, passenger_seat | Hip/seat plane, head clearance, torso orientation and cabin envelope |
| steering_wheel | Wheel center/axis, rim-grip points, steering angle per frame |
| driver_window, buyer_elbow_sill | Open window aperture and sill plane; forearm rests across edge, torso behind door |
| windshield_occlusion | Glass, mirror, A pillars, dash and near/far body layer masks |
| front_bumper_owner_path | Owner foot path stays beyond bumper; no accidental car penetration |
| photo_crouch, phone_hold, phone_camera, phone_shutter | Ground support, eye/phone directions, phone camera optical axis and fingertip target |
| repair_kneel, repair_front_contact | Ground knee/foot supports and drill tip contact near upper front arch/headlamp-fender edge; actual wheel remains fitted |
| wheel_hub, wheel_grip_L/R, wheel_work_bend | Bare body hub/arch, separate wheel top grip, grounded wheel track and standing/bent body envelope |
| beach_sit, rear_panel_touch | Ground seat contact beside rear bumper, hand at correct rear quarter-panel height |
| graduation_stand | Pose clearance, planted foot and matching ground shadow |
| seller_stand, seller_cash | Owner outside driver's door; money remains in hand; does not swap with buyer |
| seller_reaction_stand | Same street sidewalk relation, independent of smoke and departing car |

Environment render must exclude temporary mannequins and character silhouettes. It can retain the phone, drill, detached wheel, cash/bill prop geometry where these are actual objects, with final hand-dependent motion deferred explicitly. Do not score absent characters as an environment defect; mask those regions for image comparison.

## Environment QA obligations

Round 1 uses representative stills from each set and all three car states; inspect frame match, silhouette, material, foliage, signs, depth and background density. Round 2 uses real clips for parking, road tracking, detached wheel, night burnout, changing sunset, money transition and final departure/smoke. Round 3 watches complete 623-frame environment with reference synchronized and character regions excluded. A successful Actions run is only build/render evidence. All character-heavy frames still require verified empty scene plate and usable interaction anchors.

Risk canaries should include F7,25,52,82,101,211,226,237,258,273,287,323,369,390,410,483,512,560,572,598. Batch after earlier canaries establish correct vehicle material, scale, renderer and camera axes.

## Audio evidence boundary

AAC stereo 44.1 kHz is present. This agent cannot perceive the audio tool output and therefore did not certify spoken transcript, music or synchronization. Visible subtitles include “Alright!”, “this is the”, “perfect spot”, “some pictures”, “sell this”, “bad boy”, “yooooo!”, “gang just blessed me”, “with the whip!”, and “peace out!”. Preserve the provided source audio for comparison and verify actual listening separately; do not claim audio QA from metadata alone.

No Blender rendering was performed during this reference analysis; no environment/visual pass is implied.
