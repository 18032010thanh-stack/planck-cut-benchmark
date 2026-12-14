# S02/S13 owner cabin library R03 — inactive source candidate

## Decision and exact coverage

All 34 source frames were inspected at their original 24 fps. S02 F15–35 has **21 source-reviewed occlusion frames and zero drawings**. No cartoon owner contour can be separated from the native headrests, interior, reflections and background. This is affirmative visible-occlusion evidence, not an inference that a driver is physically absent. `get_pose_spec` returning `None` must be paired with `get_absence_spec`; a router must not silently treat every unsupported pose as an intentional absence.

S13 F249–261 has **13 source-reviewed drawing frames and five authored view drawings**. The car turns from a left profile to a windshield front view. The mirrors, pillar and wheel change the visible fragment. The view schedule is:

| Frames | Canonical drawing | Source-visible state |
| --- | --- | --- |
| 249–252 | 251 | Left profile, one visible weighted eye and small closed mouth |
| 253 | 253 | Fresh narrower view, mirror crossing the lower face |
| 254–255 | 254 | Narrower crown/face, then A-pillar crossing |
| 256–257 | 257 | Oblique frontal skull through the windshield; pillar crosses at 256 |
| 258–261 | 259 | Near-front windshield view; lower face behind wheel/dashboard |

These are view-family drawing reuse intervals, **not claims of identical raster holds**. The source car and head projection continue moving. Every integer frame has its own explicitly measured uniform similarity placement. The library never horizontally squeezes a profile to synthesize a front face. No independent blink, smile, hidden mouth cycle or hand gesture was identifiable in this short shot, so none is fabricated.

## APIs and routing

Runtime files are the new, independent `characters/owner_cabin_library_r03.py` and `characters/owner_cabin_tracks_r03.py`. They do not replace the existing S08/S14 `owner_cabin_r03.py` or `owner_cabin_source_tracks_r03.py`.

`get_pose_spec(shot_id, frame)` accepts `S13` or `V01_S13` and exact integer frames 249–261. Other frames/shots and invalid input return `None`. It returns complete `shape`/`stroke` factories, source evidence, per-frame placement, semantic eyes/head landmarks, source occluders, and false native quality flags.

`get_absence_spec(shot_id, frame)` accepts `S02` or `V01_S02` and exact integer frames 15–35. It returns `SOURCE_OBSERVED_OCCLUSION`, `drawing_required=False`, the source JPEG hash, the absence record hash and an explicit statement that physical driver absence is not inferred. It returns `None` outside that affirmative interval.

`AVAILABLE_CANONICAL_FRAMES = [251, 253, 254, 257, 259]`.

The carrier is `V01_E46_ROOT`; depth anchor is `driver_seat`, already aliased by the generic production bridge to the actual seat guide. The root must preserve its centre-time world matrix when parented so the head inherits the native car's shutter motion. All visible drawings are head, neck and small collar fragments. There is **no source-visible hand/surface contact**, so their contact status is `NO_VISIBLE_SURFACE_CONTACT`, with empty explicit contacts. This does not certify hidden seat support or collision clearance.

The roof, driver mirror, driver A-pillar, window sill, windshield, wheel and dashboard must occlude the actual native actor. The source black shapes crossing the lower face were not redrawn as hands or actor masks. Short hidden skull/neck/collar continuations remain inferred anatomy for native occlusion. No source raster, opacity mask, reflection, smoke, glass tint or scene fade is embedded. Existing environment and finishing own these effects, including the opening/closing dissolve.

**Do not activate the production router here.** The environment gate and root-owned activation remain required. `character_method` owns the registry/router integration and the affirmative S02 absence interval. The current frozen modules do not modify either.

## Evidence and verification

Source video SHA256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.

`S02_SOURCE_OBSERVED_OCCLUSION.json` records every one of its 21 source JPEG hashes and the visual decision. `S13_SOURCE_PLACEMENT_MEASUREMENTS.json` records the observed/canonical landmarks and per-point residuals for all 13 frames. They contain numeric provenance only. All runtime arrays and source hashes are embedded in the track module; the provenance JSON and private images are **not runtime dependencies**.

The similarity fit has maximum landmark RMS **0.800213419 canvas pixels** and maximum single-landmark residual **1.058344670 canvas pixels** on the 540×960 canvas. These numbers measure agreement with manually observed landmarks, not independent contour accuracy. Source annotation uncertainty is approximately 1–2 canvas pixels and is larger in smoke, fade or pillar-covered crown fragments. The root/carrier placement, native glass, hidden contours and head support have not been tested in Blender.

Run the pure preflight from the repository root:

```bash
python -m car_references.qa.owner_cabin_r03.audit_cabin_library
```

It checks the two provenance hashes, exact coverage, absence/drawing separation, integer input guards, canonical identity transforms, uniform placement math against the measured source points, independent returned data, semantic groups, eye centres inside authored skin contours, and 47 single closed filled paths plus their stroke paths. No strict sampled fill crossing was found using 32 subdivisions per cubic. That sampling is not an exact curve simplicity proof. The test imports no Blender and renders no local artwork.

Source pixels and inspection boards remain private outside the repository in `character_research/owner_cabin_s02_s13/`. The actual original video was inspected using Video Understanding at 24 fps for both complete source windows. Every S13 frame also received a detailed head/pillar/wheel inspection. No AI image generation or local Blender execution occurred.

## Next native checks after the environment gate

Use actual GitHub Blender images at representative frames **251, 255 and 259** to expose the main risks: profile silhouette/seat placement; severe pillar plus mirror crossing; and two-eye alignment through windshield/wheel. F257 is a useful oblique holdout if the frontal result reveals an occlusion ambiguity. A source-aligned head must not float in front of glass or protrude through the roof, mirror or pillar. The unobserved lower neck/collar must remain hidden; inspect the wheel/dashboard boundary before claiming no visible-contact scope is sufficient.

Then inspect all 13 continuous frames, especially joins 252→253, 253→254, 255→256 and 257→258, for skull-width or gaze pops and car/shutter drift. A short source-based view library is not evidence that those native transitions already pass.

**Native frames built/rendered: 0. Native anatomy/contact/gaze, visual and motion acceptance: false. Production activation: false. Full-video QA rounds: 0.**
