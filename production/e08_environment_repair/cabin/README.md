# Final bounded cabin composition candidates

Status: two camera candidates, with no-render projection/ray evidence. No shared source edits, render or dispatch. Root owns the global glass repair and the coherent environment render.

## Apply

Apply `cabin_final_composition.patch` to `uphill/scene.py`. The patch changes only the existing two `_camera_local` calls inside `evaluate()`, and passes `git apply --check` against the current checkout. Do not replace the shared file with the full scratch copy. It changes **18 camera frames:57–65 and371–379**, with no vehicle, control, geometry or material changes.

| Range | Object-local eye | Object-local target | Lens | Roll |
|---|---|---|---:|---:|
|57–65|(-.018294,.650000,1.025957)|(.017748,-.349344,1.022462)|28.898995 mm|−.734124°|
|371–379|(.030000,.157160,1.161500)|(.390527,-.517787,.517708)|45 mm|−3.605185°|

Both are fixed car-local compositions throughout their existing shots. Camera motion follows the hero's existing world transform; controls retain their existing evaluated movement.

## F60 decision

The glass failure is primary, but the small forward-cabin composition remains a material mismatch independently of glass. At720×1280, the current windshield's central top-to-dash span is140px against source≈253px; the wheel height is155px against source≈235px. Neither measurement depends on transmission/reflection. The current climate console center is699px down versus source≈781px, and the gear area sits much higher than source.

The selected camera increases the windshield span to235px, with top435/dash670 against source427/680. Wheel height becomes250px and width257px; its center(126,724) remains about36px left/26px above the manually estimated source(162,750). The mirror is about31px below the source estimate. The gaiter center moves to1055px versus source≈1045px, while its width remains larger than the reference estimate; the source hand/arm partly obscures that area, so exact gear silhouette correspondence is uncertain. This is a practical composition correction, not an assertion of perfect asset matching.

A farther telephoto fit was rejected because the actual driver seat back blocked the wheel. The selected near-seat camera has24.5cm minimum opaque clearance. Center and upper/lower wheel rays reach the wheel first; gear and mirror rays reach their expected objects. The windshield-center ray has no opaque obstruction. The ray check excludes transmissive vehicle glass because root is repairing that shader separately.

## F375 decision

The existing wheel is only340px high and217px wide, while the source wheel dominates the upper-left at approximately800px high and530px wide. Existing gear grip(278,654) and central wood surround occupy the center, unlike the source's lower-right gear/hand crop.

The selected camera puts the wheel bounding box at **x−101..449/y42..711** versus approximate source **x−85..448/y−60..742**. The right edge agrees closely; the top remains around100px lower, an explicit residual. The source's title hides part of that upper region. The native wheel's plane/shape is preserved.

Accelerator contact projects to **(470,685)**, providing the required footwell/leg region. The gear grip projects to **(727,1188)**, just outside the lower-right edge, with the gaiter entering atx444/y1044. The driver's climate dial projects to(630,542) versus source≈(650,530), and the auxiliary gauge to(612,722) versus source≈(610,744). Actors are deliberately absent; those anchor projections reserve the observed body/hand regions without inventing actor geometry.

The camera has14.2cm minimum opaque clearance. Direct center/rim rays reach the steering wheel first, and the accelerator ray reaches the pedal rib/pad first. The source gear knob and exact finger/contact position are obscured by the hand, so those positions are approximate.

## Evidence

- Original video frames60 and375 were inspected directly, alongside `results/production_e06/environment-20/F0060.png` and `F0375.png`.
- Geometry was extracted from the native E06 `E06_PROJECTION_ONLY.blend`, source737e1aab. No rebuild or local render was performed.
- `selected_candidates.json` contains the two selected cameras and their ray/clearance checks. `fit.json` retains measured/current projections; `clearance.json` also records the rejected obstructed F60 fit transparently.
- `binding.json` records source, base and patch hashes. Syntax and clean application passed. These checks establish usable geometry, not rendered visual approval.

Next action belongs to root: apply the two-line camera patch with the global glass fix and inspect these two views in the coherent render. No additional fit loop is proposed.
