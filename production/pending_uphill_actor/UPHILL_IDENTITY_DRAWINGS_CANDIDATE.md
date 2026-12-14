# Pickup driver and anime girl — native drawing candidates

**Status: CANDIDATE_UNRENDERED.** This is isolated source code, not an actor integration or a visual approval. Nothing was added to the Uphill scene, timeline, Character/Motion Master, or shared checkout. Integration waits for the prescribed environment/Dream Master phase gates.

The companion `uphill_identity_drawings_candidate.py` accepts the existing `ink` module and emits only authored `p`, `el`, and `line` paths through its current recorder. It imports no Blender, image, scene, or timing module. It does not invoke `ink.begin`, create a raster surface, call a renderer, or use source pixels as artwork.

## Bounded identity coverage

Source frames were viewed directly at `(F-1)/24` seconds from `sediment://file_00000000d7ec82128de107385f917a98`.

| Drawing | Public function / selector | Observed basis and limit |
|---|---|---|
| Pickup head, tan face and backward pale cap | `pickup_head(ink, 'window_214', soot=False)` | F214 closed smirk. F231 is a nearby low-mouth exposure; an exact separate F231 mouth is not authored. |
| Pickup reply, including exposed eyes | `pickup_head(ink, 'reply_454', soot=True, uncovered=True)` | F454 narrowed brows/lids and open reply with visible upper teeth. This is the second and last head/expression preset. The clean uncovered face was not visible and is not invented. |
| Pickup soot treatment | `soot=True` on head, outfit, and accessory | F428/F454 broad black/brown facial and jersey deposits plus cap/lens grime; deterministic opaque native paths. The fine source speckle is simplified, not copied as a texture. F428 can use the low-mouth head with soot and worn glasses. |
| White glasses, worn | `pickup_glasses(ink, soot=..., view='worn')` | Independent head-origin accessory. The head function **never** draws glasses. |
| White glasses, removed | `pickup_glasses(ink, soot=True, view='held_454')` | Separate authored F454 projection with open temples and a grip origin; draw once at the actual outer-hand binding. Outline lenses keep the underlying native scene visible. Transition timing is intentionally absent and belongs to the source action map. |
| Pickup clothing | `pickup_outfit(ink, part='torso' or 'sleeve', soot=...)` | Yellow jersey, green collar/cuffs, simplified visible chest badge. No unreadable emblem lettering or unseen lower body. |
| Girl head | `girl_head(ink, 'speaking_246' or 'questioning_265')` | F246 open speaking face; F265 stronger brows and cheek hatching. Independently authored face, blue eyes, crown, layered bangs and side locks. No male head/profile scaling. |
| Girl clothing | `girl_outfit(ink, part='torso' or 'sleeve')` | Pale blouse with dark pointed collar/cuffs and the visible maroon waist. No hidden leg drawing. |

There are two expression selectors per identity. Soot and removal of glasses are observed material/prop states, not additional expression cycles. No blink, idle, breath, lip-sync, or unsolicited action timing is generated.

## Placement and real integration points — later only

All functions use **normalized drawing coordinates**: one unit is 200 authored path units. Head and torso origin is the neck base, positive Y downward. One sleeve uses a shoulder origin and positive Y along the upper arm. `LANDMARKS` supplies drawing guides only, not world anatomy. Use a uniform outer scale; fit actual pose with the existing solver and project its joints, rather than deforming these studies into new body proportions.

Inside an already active `stage/meshink.py:Cel`, the ordinary call pattern is:

```python
# Later shot adapter; no part of this example has been run in the scene.
ink.push(screen_neck_x, screen_neck_y, observed_head_roll, reference_width)
try:
    candidate.pickup_head(ink, 'window_214', soot=soot)
    if glasses_are_worn:              # explicit source exposure state
        candidate.pickup_glasses(ink, soot=soot, view='worn')
finally:
    ink.pop()
```

Use `uphill.scene.evaluate(ctx, frame, key=False)` under the existing stage controller, then `meshink.camera(scene)`, `screen(world_point)`, and `depth(world_point)`. `Cel.mark(world_point)` binds support depth at actual neck/shoulder/contact anchors; `Cel.done()` is the existing editable native mesh output route. The scratch module does not call any of these scene functions. A held accessory needs its own pose/transform around `LANDMARKS['held_glasses']['grip']`, at the same resolved contact as the hand. Draw the gripping fingers in front of the temple where the source shows them; do not duplicate worn and held glasses on the transfer frame.

`uphill/vehicles.py:_queue_cabin_api` now exposes pickup and Skyline driver seat/back supports, steering controls and wheel grips in `ctx['cars']['pickup_cabin']` and `ctx['cars']['skyline_cabin']`. These supersede the older reuse note's statement that queue anchors were missing. Existing `motion_master/action_templates.py:solve_pose` and the isolated `uphill_driving_candidate.py` provide fixed-length seated joint candidates. Control-local contact targets still belong to those pose/binding functions; drawing paths do not move vehicle controls.

`ink.taper` can build the visible skin arm segments from projected joints using the candidate skin colors; the separate sleeve paths can then follow the shoulder-to-elbow direction. `ink.arm` and `figure.sleeve` demonstrate layering but their fixed Dream red/green garments and skin choices do not match these identities. Neither `ink.face`, `ink.eye`, `figure.prof`, nor the male body is used for the girl. Existing `ink.hand(kind='grip')` is a construction reference, not a claim that its fingers match the girl's long-finger wheel grasp or the pickup driver's raised/prop-holding hand; those source-specific hand/contact views remain necessary later.

## Actual limits and verification

Only syntax, native path command structure, and six-digit opaque fill compatibility were checked. No image was rendered or approved. Silhouette proportions, stroke weight, the cap/glasses fit, blouse folds, sleeve occlusion, soot density, and all projected depths still need the later actual-image review. These are single observed three-quarter drawing families, not all-angle heads. F231 and intermediate glasses-transfer exposures still need their source timing/hold assignment. The held-glasses grip is a proposed drawing registration point; the eventual physical finger contact must be fit to the source and verified. No anatomy, contact, camera, or release status was changed by this study.
