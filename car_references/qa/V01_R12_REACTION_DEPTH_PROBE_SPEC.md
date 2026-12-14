# S24 matched-ray radiometric depth diagnostic

## Purpose and current evidence

Actual G546/G558 and I534/I558 show a broad soft foreground veil. The source also has soft connected haze. Empty-environment beauty images cannot establish whether the future 2D actor receives the required foreground attenuation, and background/ground color errors confound visual estimates of smoke. The prior read-only `V01_R12G_S24_PREIMPACT_DEPTH_MORPHOLOGY_AUDIT.md` proposed a native depth chart. This implements that diagnostic, without adding any final actor or changing production effects.

Frames534/546/558 bracket the early clear face and later stronger veil. Each job uses the immutable current GitHub tree, locked licensed assets, original camera/world/lights and current world-space medium. The world plane is Y=-0.3; chart heights0.75/1.15/1.60/1.87m are reconstruction probes at the inherited actor anchor, not approved anatomy. Later acting/actor depth must still be validated separately.

## Four renders per frame

Sixteen camera-only emissive quads form four small striped bars. Adjacent stripes initially alternate scene-linear neutral0.02/0.80. The second chart state swaps those values on the exact same surfaces. Render both chart states with the original smoke and with only that named smoke object hidden. Nothing else in the scene is hidden or moved.

Let A/B denote the two swapped states at the same pixel, and on/off the haze state:

`T = (A_on - B_on) / (A_off - B_off)`

This same-ray difference removes the local-path mismatch of comparing two spatially separated cards. Average strictly interior pixels; reject nonfinite values, near-zero denominators, edge contamination and excess Monte Carlo residuals. Do not silently clamp measured transmission to0..1. Common fixed random seeds,64 samples, no adaptive stopping and no denoising make the matched comparison interpretable. Three RGB channels must be inspected independently before reporting a scalar contrast witness.

The original camera vignette remains. Its unchanged multiplicative component cancels in the contrast ratio. A residual offset `A_on - T*A_off` therefore remains a camera-path addition, not an exact isolated world in-scattering pass: any additive vignette contribution and noise must be acknowledged. Do not equate source display-eye contrast directly with this scene-linear transmittance.

## Native construction and resource bounds

- GitHub Actions only, pinned Blender4.3.2, standard ubuntu-24.04 CPU, three jobs maximum.
- 360x640,64samples, four renders per job. Full-frame captures avoid cropped EXR/data-window ambiguity. Only interior chart pixels enter radiometry; other pixels provide context and must not be substituted for production frames.
- The chart is visible only to the primary camera. Shadow, diffuse, glossy, transmission and volume-scatter ray visibility are disabled and checked. Cycles emission light sampling is explicitly NONE, verified against pinned Blender4.3.2 `intern/cycles/blender/addon/properties.py`.
- The chart occupies one rigid world plane, independent of source-face pixels, camera motion and plume advection. A native projection guard checks every corner lies inside the expected normalized camera region.
- Compositor processing is bypassed; linear captures are full-domain RGBA FLOAT32 ZIP OpenEXR in LinearRec.709. Display PNGs use the original AgX/view settings, without production title/finishing. They are labeled diagnostic chart captures by filenames and receipts.
- Existing geometry, object matrices, world/material/compositor graphs, lights, camera and view settings are fingerprinted. Chart objects/meshes/materials are removed and all temporary render/visibility settings restored. The production fingerprint and original object set must match before success.
- No `.blend` snapshot containing the chart is saved. No source video pixels, final actors, body proxies or image-generation tools enter the diagnostic. These captures cannot satisfy production frame coverage or environment acceptance.

## Gates and follow-up

The workflow uploads partial receipts even on failure. Keep successful frame jobs; recover only a failed frame job if required. Header/precision checks are necessary but insufficient: decode every EXR to float32, verify SHA, dimensions, channel order, finite values and an independent HDR round-trip fixture before interpreting results.

If measured foreground attenuation is incorrect while background radiance is plausible, adjust the medium's world-space placement/thickness/transport in a separate candidate. If attenuation is plausible but color remains wrong, isolate lighting/background/material contributions. Do not change density, lighting, color and morphology together. Any correction requires actual native canaries and the contiguous534–559 sequence, including the559/560 event boundary, before visual/motion approval.

This specification is not evidence that those native renders have completed. Their run/source/plan/frame identities and image hashes must be recorded on receipt.
