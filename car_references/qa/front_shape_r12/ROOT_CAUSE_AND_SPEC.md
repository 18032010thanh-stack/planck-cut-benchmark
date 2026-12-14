# R12 front shape and optics: multi-view diagnosis

## Decision and current status

The next bounded candidate changes **optical materials on existing clean-car triangles**. It does not change the intake, splitter, body, wheels, native support points, camera, SUN, world or vehicle trajectory. Shape and absolute-camera residuals remain open. No native result from the new optical helper exists at this checkpoint, and no visual or motion pass is awarded.

Actual S36, Q181 and Q290 all contain the same static intake design (`da2a15efa1464aff5272d111d6689801de231b3245ecaf42ae831014c85bcb68`) and front helper (`a4032c846c3c2bfc6f2a210fddc6a272b1fee97507c3f43165251bfd6acc23fc`). H52 predates that derivative. H52 is useful historical evidence, but it cannot demonstrate a failure of a helper that was absent. Exact source F36/F52/F181/F290 were reviewed through Video Tool at F/24 and 1080 × 1920. Actual images were inspected at matching frame and equal normalized display scale. This is a set of static comparisons, not connected motion approval. Full provenance and receipt/image hashes are in [EVIDENCE_LOCKS.json](EVIDENCE_LOCKS.json).

| Actual view | GitHub run | Source revision | Native image |
|---|---|---|---|
| S36, low oblique | 49186658948 | `3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf` | 720 × 1280, 32 samples |
| Q181, farther frontal | 49183610489 | `6682b411b5e07eb15c18cf05691506623e4081b4` | 720 × 1280, 32 samples |
| Q290, close elevated oblique | 49183610489 | same Q revision | 720 × 1280, 32 samples |
| H52, historical low oblique | 49174104829 | `32db8c57e7504fdb5ba210d3fb77ad794262f3d9` | 540 × 960, 24 samples; pre-derivative |

The reference video SHA256 is `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Source pixels and private comparison crops remain outside the repository. Numeric coordinates, uncertainty, algorithms and hashes are public research records.

## What the different views establish

The intake mismatch is real, but its size changes substantially with view. A bounded red-channel edge probe measures the visible black aperture, not hypothetical physical corner correspondences. At F181, three central columns give source heights 52, 54 and 54 pixels, versus 64 pixels in the actual. At F290, the sampled oblique cross sections give 24, 26 and 25 pixels, versus 71, 72 and 72. The measurements use 1080 × 1920 coordinates; native pixels are normalized from 720 × 1280. Upper-edge uncertainty is about 3 pixels, lower source edges about 5 pixels, and native edges about 3 pixels. Grille texture, rounded lip visibility and perspective limit these probes. They do not identify one shared 3-D vertex. [SOURCE_OBSERVATIONS.json](SOURCE_OBSERVATIONS.json) records the exact method and rows.

A global height factor that accounts for the F181 appearance cannot account for F290 under the current cameras. Reducing the mouth to the F290 ratio alone would make the frontal opening much too shallow. F36 is also a poor hard fit for mouth corners: the oblique tunnel wall hides part of the actual opening, and the visible red return is not the nominal front boundary. The next shape study therefore needs visible lip/tunnel identities and camera/depth constraints. No mouth or bumper warp is introduced here.

The source-aligned halo centers show why a single view must not drive broad fascia changes:

| Frame / physical halo | Source center, approximate px | Native source-mesh center projected, px | Native minus source, px |
|---|---|---|---|
| 36 / inner, negative X | (686, 1236), ±4 | (626.88, 1204.37) | (−59.12, −31.63) |
| 181 / inner, positive X | (568, 1112), ±4 | (573.19, 1110.63) | (+5.19, −1.37) |
| 181 / outer, positive X | (625, 1110), ±4 | (632.99, 1108.74) | (+7.99, −1.26) |
| 290 / inner, positive X | (385, 1145), ±4 | (426.29, 1139.90) | (+41.29, −5.10) |
| 290 / outer, positive X | (449, 1145), ±4 | (479.19, 1150.81) | (+30.19, +5.81) |
| 290 / outer, negative X | (130, 1088), ±5 | (170.61, 1065.41) | (+40.61, −22.59) |

These are diagnostic observations, not a new camera fit. The Q181 centers are already close; Q290 and S36 do not share the same error vectors. At S36, the large horizontal error also appears in wheel/arch and front-body placement. A hypothetical projector-depth change cannot be accepted from a bright patch whose ring center is not fully visible. The F36 outboard bright patch was consequently **not** promoted to a rigid projector landmark. See [OPTICAL_OFFLINE_AUDIT.json](OPTICAL_OFFLINE_AUDIT.json) for the actual camera/root transforms and projection results.

Root separately reviewed S07 actual F125/F135: the phone case is close while the car is low both outside and inside the native auxiliary image. That auxiliary copies the main camera. This is an additional main-framing dependency, not evidence for a capture crop, image warp or front-body deformation. F147 phone dissolve is a separate transition question. These observations are explicitly attributed to root and were not remeasured by this audit.

The broad visible carbon deck, lower bumper contour and missing source hood badge remain shape/detail questions. The prior full source-bound intake derivative is retained. The first optical candidate provides a cleaner baseline for deciding what should actually move.

## Confirmed optical root cause

The original asset has separate optical roles, even though glTF merges many of them under misleading `sourcePart` names. `vehicle.py::_clean_front_optics` currently assigns **all 109 fog-cover faces** to an opaque warm emitting material. The same builder sets the original `Headlamp_bulb` material's emission to zero. As a result, the cover itself provides the lamp image, while the original recessed low fog bulb is dark.

The source F36/F52 fog shows a pale region and a grey reflective region inside the optic. F290 shows a bright oval with visible grey below it. F181 is more bloomed and does not expose a reliable cover boundary. The bright ellipse must therefore not be treated as a circle or a lens-outline constraint in camera/geometry fitting. The confirmed issue is the collapsed material-role distinction, not a proven elliptic replacement lens.

The builder also assigns dark bowl/base RGB (0.018, 0.015, 0.011), metallic 0.24, to portions of the inner optical system, and dark chrome RGB (0.025, 0.024, 0.020), metallic 0.62, to the merged projector frame/surface. The source F181/F290 shows a grey reflective inner dish and a reflective outboard projector. The fixed native source surfaces for those optics can be selected without turning the entire rear housing silver. The asset's actual `Headlight_Metal` material supplies a neutral linear base factor of 0.38. Q290's native shader-graph receipt independently confirms that imported factor, metallic 1, roughness 0, the opaque cover emission2.5, and zero emission on the original bulb. Those socket-value extracts and the complete payload hash are in `EVIDENCE_LOCKS.json`; they are shader values, not viewport material-display fields. These exact source roles are decoded and guarded by the new helper.

| Role | Original mesh | Exact face range, half open | Count | Candidate action |
|---|---:|---:|---:|---|
| Two fog covers | 6 | [0, 109) | 109 | Existing symmetric thin-sheet glass, no emission |
| Two low fog-bulb envelopes | 22 | [233, 334) | 101 | Warm emission on existing native bulb surfaces |
| Two inner headlamp reflector dishes | 5 | [330, 572) | 242 | Neutral metallic reflector material |
| Two outer projector surfaces | 7 | [1145, 1415) | 270 | Same neutral metallic reflector material |

This is 722 existing triangles. No geometry or lamp object is added. The native fog reflectors on mesh5 faces [0,170) keep their original chrome material. The rear tube [170,330), upper indicator/headlamp bulbs on mesh22 [0,233), black housing mesh20, frame mesh21, source-aligned halos and main headlamp clear sheet remain unchanged. The source-part label is never used by itself to infer an entire rigid optical assembly.

## Optical specification and physical limits

`clean_front_optical_refinement.py` reuses the project's validated symmetric air/thin-sheet/air Fresnel helper at IOR 1.45 on the original fog cover, with neutral transmission tint (0.995, 0.993, 0.985). It does not claim a thick refracting-lens simulation. No geometry is duplicated or moved to mimic lens thickness.

The two original fog-bulb envelopes receive emission RGB (1.0, 0.80, 0.35), strength 5.0. The original glTF `Headlamp_bulb` material is already emissive by authorship; the candidate restores emission only to the two low fog bulbs. This radiance is a first native physical prior, not a value inferred from LDR reference brightness. Their total source surface area is 0.003787889 m². Area times radiance strength is about 57.7% of the old two emitting covers' corresponding diagnostic. This is not a flux, lux or perceived-brightness claim: the surfaces, directions, colour, reflection and occlusion differ.

The selected reflector surfaces use the source Headlight_Metal neutral base (0.38, 0.38, 0.38), metallic 1 and roughness 0.18, with no emission. The roughness is a bounded physical prior. It must be reviewed on the native canaries; no reference-derived RGB texture or camera-facing light card is used.

The actual assembly has depth. A ray from the native camera to the low fog bulb meets its original cover about **24.09 mm before the bulb at F181** and **25.91 mm at F290**. At the grazing F36 view, a ray to the bulb center misses the cover. This is not silently repaired: a recessed bulb need not be directly visible from that angle. The native canary must show whether the original reflector and occlusion produce the required partial bright/grey structure. It is an especially valuable risk frame.

The source-normal audit also records a small number of corners opposed to their own triangle direction: 12 cover corners, 5 low-bulb corners and 6 outer-projector corners; the selected inner dishes have zero. These are source-level observations, not a new native normal regression. The candidate keeps every supplied normal unchanged to isolate the optical-material change. If a native image exposes a concrete normal defect, it needs a separately scoped repair supported by that image.

## Acceptance gates

Pure offline checks establish the source identity, exact role selection, source geometry, ray ordering and absence of a local render. They do not establish image quality. The helper's real Blender execution must prove the four mesh counts and all triangle identities, car-space coordinates within 25 micrometres, preserved geometry/UV/normals, unchanged unselected face materials, unchanged existing shader graphs, unchanged painted body, and unchanged object/camera/light/world state.

Independent static review by agent `audit_handoff` found no P0/P1 Blender API or shared-material mutation in the candidate, but did find a stale-evidence risk: the legacy optical diagnostic would otherwise still describe the opaque fog disk. The corrected candidate preserves that record as explicitly historical/superseded, records current native face/material counts, and adds the real new fog sheet to the Fresnel inventory. This is a metadata correction; the optical recipe and geometry scope did not change. Native execution remains pending.

Review native F36/F181/F290 and held-out F52 at the same source timestamps. The check must inspect:

- Fog cover reflection/transmission and the structure behind it, including off-axis F36/F52. A uniformly bright cover and a completely unlit off-axis assembly are both failures of the intended appearance.
- The inner grey reflector and outboard projector without turning the whole black housing silver or losing the existing warm thin halos.
- No optical material bleeding onto indicators, upper bulbs, the rear tube, body paint, wheels or intake.
- Native noise, bright-pixel stability, glare and reflection continuity during adjacent real-speed frames after still canaries establish the mechanism.

Camera/intake residuals must be reported separately. If the world-reflection candidate is integrated in the same canary revision, not all appearance change may be attributed to this optical helper; record both source hashes and use the unaffected low-view scopes as additional evidence. No native image or assembled final is approved by a successful material guard alone.

## Reproduction

From a checkout with the same licensed GLB available through the project's normal asset preparation:

```bash
python -m car_references.qa.front_shape_r12.audit_optical_candidate --output /tmp/front_optical_audit.json
```

The audit uses the source asset, helper, and numeric camera/observation locks in this package. It needs no private source crop. The original appearance-edge measurements can be independently rerun with the authorized source and actual PNGs using `measure_intake_edges.py`; those pixels are intentionally not distributed with this research package.
