# R12 review of recovered R07 middle scenes: S09–S17

Status: **defects observed; no scene, motion, environment or final-quality pass**.
This is a read-only implementation review. No production source was changed by
this review, no Blender process was run locally, and absent actors were excluded
from environment findings.

## Evidence and limits

Reference: V01, SHA256
`f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`;
623 frames, 24 FPS, 1080 × 1920. Frame numbers below are zero based.

Native baseline: GitHub run `49155049712`, attempt 1, source
`5e8832ef0be79a2b26655c2430afa34e1ee4218c`; complete recovered R07 diagnostic,
623 frames, 24 FPS, 432 × 768, Cycles 16. Root independently recovered and
validated the PNG set before assembling
`evidence/r07/R07_ENVIRONMENT_DIAGNOSTIC_623.mp4`.

Inspection used Video Tool same-timestamp reference/native pairs at F195, F211,
F226, F242, F254, F270, F299, F329 and F342. F226 reference was also inspected at
720 pixels wide. Sparse motion checks used both originals at exact
F234/238/242/246, F249/253/257/261 and F299/311/323. These sparse checks establish
large visual and temporal differences; they are **not a complete real-time or
24 FPS motion acceptance round**. No audio was inspected in this review.

R08–R11 supersede parts of this diagnostic. In particular, do not revert dirty
paint R03, mall coherent lighting/open-lot depth, R09 display fades, or R10
campus camera/daylight based on older R07 imagery. R08 beach changes are hidden
contact guides only, as explicitly documented in the R08 integration receipt.

Current `garage_refinement.py`, `coastal_atmosphere.py` and
`neon_architecture.py` exactly match their SHA256 values in
`V01_R06C_CANDIDATE_SNAPSHOT.json`. Thus later documents do not establish that
their visible residuals were fixed. The R07 Git object itself was not present
in the shallow local clone, so this review does not claim a complete
file-by-file R07/current equality proof. Current source inspection and the
recorded later change scopes support the implementation priorities below.

## Ranked remaining work

### 1. S17 lookout return remains a shared-camera/context approximation

**Evidence:** F342, 14.250000 seconds. The native car is visibly farther right
and lower, with a different front/side balance. At the common 432-wide view,
the broad displacement is approximately 32 pixels right and 25–30 pixels down;
these are visual estimates, not calibrated landmarks. Source has a dominant
right-edge palm trunk/foliage, a layered low backdrop and a taller, less regular
skyline. Native has an open low horizon, repeated slab towers, little matching
near vegetation and no comparable right-edge trunk. Warm haze and foreground
light also differ.

**Current source cause:** `environment.py` shares one static camera across
S05/S07/S17/S18, fitted primarily from the F101 car silhouette. Its later
`build_lookout_context` call includes S01/S02/S03/S04/S06 and excludes
S05/S07/S17/S18. Consequently this group retains `common.lookout()`'s generic
skyline, palms and ground context. A successful phone capture or car bounding
box cannot establish a calibrated whole scene.

**Next bounded action:** fit the joint S05/S17 car, camera and fixed-world
landmarks, keeping the photo/phone relationships consistent. Determine whether
the reference return camera truly equals the earlier photo camera before
sharing constants. Place the visible right palm and low foliage in the common
world; do not paste a separate background or move towers per frame. Preserve
the native phone EXR capture and existing licensed mesh. Canary F101/F342/F354
plus the S17–S18 transition is required after any shared-view correction.

### 2. S13 night bridge needs joint pose, optics and wake-depth work

**Evidence:** F254 (10.583333 seconds), and F249/253/257/261. Native remains more
side-on at the early comparison, then becomes almost head-on by F261; source
has a different turn progression and continues into a different final heading.
At F257/F261, source smoke crosses the cabin/hood and forms irregular dark and
bright openings. Native shows a largely unobscured, conspicuously white
windshield and a broad pale rear wake. The native moon is a relatively flat
bright disc; source has a softer surrounding halo and visible surface tone.
Native sky/deck are brighter and more uniformly gray-blue; source keeps much
of the bridge/background near black, with a narrower illuminated road band.

**Likely source locations:** `environment.py:_bridge_vehicle_state`,
`_bridge_rear_tire_emitters`; `bridge_refinement.py:puff_state` and native
density construction; `bridge_lighting_refinement.py`; `common.bridge()` and
the `night_bridge` lighting branch. The existing low-wake rewrite correctly
removed the former airborne jet, but its current appearance is not sufficient
evidence of the required foreground/background smoke ordering.

**Next bounded action:** use matched front lamps, near wheel, roof corner and
contact line through all 13 frames to establish rigid pose/time keys first.
Then evaluate tire-emitted world smoke against witnesses over the hood,
windshield and rear opening. Test moon/road light contribution separately from
geometry and smoke; do not darken every material to hide an overlit scene.
Canaries F253/F257/F260 and full F249–F261 are required. Preserve the licensed
roadbed, aligned deck Z, native portal construction, exact tire contacts and
deterministic emission history.

### 3. S16 time lapse is structurally useful but has the wrong sky detail

**Evidence:** F299 (12.458333), F311 (12.958333), F323 (13.458333), F329
(13.708333). Both sequences change from warm daylight to orange/pink dusk and
retain a stationary car/ground composition. Native early sky contains a large
soft cumulus mass above the title and a washed bright lower cloud layer; source
has smaller broken clouds and much thinner elongated streaks. At F329 native
upper sky remains densely mottled, while source has sparse oblique striations
and broad clear intervals. Source cloud detail visibly travels during the
time lapse; native mostly retains the same large formations while changing
blend/colour. The native visible solar core/glow at the sampled daylight
frames does not read like the source's distinct warm disc and surrounding
flare.

Other definite composition residuals: native shows more of the car's left side
and mirror, a darker taillight assembly and different rear panel highlight;
the source right palm includes a pronounced diagonal trunk/frond silhouette,
while native is dominated by leaves near the edge. Source horizon is visibly
higher at the matched common view. Correct these together with the final
seated body/hand ground anchors; do not accept a contact point that only matches
the old camera.

**Current source cause:** `coastal_atmosphere.py` blends an early Kloofendal
HSV mask and late Belfast luminance/base mask, rotating only about 0.08–0.10
radians during the entire shot. `coastal_palette.py` supplies useful timed
colour constraints, but this cannot by itself reconstruct cloud morphology
or motion. `common.beach()` and S16 camera constants determine the remaining
composition; `beach_contacts.py` is a guide-only derivative.

**Next bounded action:** preserve solar observation/time keys and sparse
palette as starting constraints; replace or reshape the independently
licensed cloud field into plausible sparse elongated structures, with a
coherent time-lapse trajectory. Keep one physical sun. Use a fixed-world rigid
camera/car/palm fit, then regenerate and verify affected hidden contacts.
Canaries F300/F311/F323/F329 and full F293–F332 are needed. Do not copy source
pixels or substitute an AI sky image.

### 4. S11/S12 garage has an underconstrained ceiling reconstruction

**Evidence:** F226, 9.416667 seconds. Native near fixture stretches almost
horizontally across the top and has repeated transverse black louvres. Source
near fixture is a diagonal smooth glowing underside. Source's suspended dark
panel and narrow channels have a more irregular, thinner silhouette than the
native broad simple shapes. Native dirty windshield reflects an almost solid
white ceiling fixture absent from the source; its cracked/dull surface needs
to remain legible. The same native floor has higher-contrast small patches than
the broad, subdued source floor.

**Confirmed implementation issue:** `garage_refinement.py:fixture_pose` fits
two clipped end corners on an assumed horizontal ceiling, then infers a
perpendicular long axis. Pure projection of `near_clipped` gives these S11
432-wide corners: `(-300.9,-42.0), (-295.4,-7.4), (330.8,113.6), (367.2,100.0)`.
The fitted end is approximately located, but the long silhouette still
extends in the wrong direction. `_fixture` adds nine transverse braces to
every fixture even though this near source unit is smooth. The issue is not
solved by changing exposure.

**Next bounded action:** constrain the long edges and ceiling/fixture plane
jointly from several visible units and both camera views. If the source shape
cannot be made consistent with a horizontal plane at the current camera,
revisit the camera/ceiling hypothesis instead of forcing an implausible giant
fixture. Keep a real plausible housing and light source. Add louvres only to
units where they are observed. Recheck windshield reflection after physical
fixture correction before introducing a glass roughness change. Canary
F226/F234/F242 and both complete short shots are required.

### 5. S12 stripped metal and support visibility need material/detail QA

**Evidence:** F234/238/242/246. The native detached wheel advances left and then
holds, remains upright and appears to maintain the ground line. Source shows
the same broad action, with no completed mounting. This behavior should be
preserved while reviewing at native speed. Native body has broad gray mottling
and a visibly different fender/vent edge; source has smoother warm stripped
metal with smaller directional wear and clearer edge highlights. Source
support blocks and exposed inner-metal/brake structure remain readable;
native's matching areas are much darker and support visibility is weaker.

**Likely locations:** `repair_state_refinement.py` material creation and
visible inner structure, `vehicle.py` repair state/supports, plus physical
garage lighting. Preserve original tire geometry, the held motion keys,
surface-based grip rays, hub anchor, lower suspension geometry and collision
guard. Do not redesign the wheel or treat the absent character as a defective
environment. Inspect source-wheel face and support block detail at final
resolution before claiming material fidelity.

### 6. S14 neon geometry and front composition remain candidates

**Evidence:** F270, 11.250000 seconds. Native has the correct broad front-car,
left palm, neon corridor and rear tower categories, but the car is narrower
and lower, with a more upright front/bumper silhouette. The native left palm
occupies more width, neon facade edges read as uniformly bright outlines, and
right-side street/tower layers are sparse compared with the source. The source
halo/fog lamps are warmer and their surrounding lens/glare differs.

**Likely locations:** S14 camera in `environment.py`,
`neon_architecture.py`, `common.street(neon=True)`, local light/DOF settings.
Preserve the native set and already restored source vehicle; fit front wheel,
bumper, windshield and tower pins jointly rather than scaling the whole car
to one bounding box. F264/F270/F276 plus continuous movement are needed.

### 7. S09/S10 R07 dirt defects are superseded evidence, not a rollback basis

R07 F195/F211 confirms too-even pale fine speckling, a smooth hood island,
polished rims/reflective inactive headlamp bowls and provisional billboard
people. R08 paint R03 and R09/R11 mall lighting/context explicitly address
different pieces of this problem. Inspect the newer native samples first.
The current material still needs a source-weighted hierarchy of broad dark
red intervals, irregular scrape belts, dirty recesses and edge abrasion. The
mall poster's photographic content is explicitly unresolved in the existing
receipts; a physical billboard plane alone cannot close that asset gap.

## Preservation and acceptance boundary

- Retain licensed native vehicle/UVs, scoped normal recovery, title timing,
  absolute-frame construction, existing exact black-frame ranges and artifact
  receipts. Review the newer R09 fade timing rather than inheriting R07 fades.
- Keep S12 upright grounded wheel path/hold and real tire-surface contact data;
  these are useful mechanisms with observed broad behavior, not accepted
  final character interaction.
- Keep S13 deck alignment and real tire emission histories; change only the
  joint path/appearance/depth components supported by the next matched frame.
- Keep S16 physical solar path and palette observations as constraints;
  preserve R08 contact guides until camera/geometry changes require a
  deliberate recomputation.
- Keep later dirty-paint, mall and campus improvements. No old frame or
  successful build log authorizes a scene PASS. None of these scenes is ready
  for the mandatory environment lock based on this review alone.
