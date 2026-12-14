# R13I city holdouts: native F515 and F530

**The I frames improve the cream tower/window strips, right office registration and visible asphalt variation over F. The city scene still fails the reference comparison.** Street geometry, wall appearance, palm distribution, inherited traffic staging and smoke remain open. These two isolated images are not motion approval or a review of Q/R15.

## Provenance and verification

| Item | Pinned identity |
|---|---|
| I workflow | [Run49232095757](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49232095757), attempt1 |
| I source | `e0bfda64cf1045d5a2969fd14c1e51c300e56ae8` |
| I request | `v01_r13i_world_holdouts_noble_native_pool` |
| I plan | `bf696eed814eabd578239a0ca956e14b7182a0b847684965028c35576a2abf0b` |
| F comparison source | `9071eb2e8446868e9f75761c3f078b081e809a13`, original run49226258338 |
| Original reference | SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92` |
| Frames/times | F515 at21.458333s; F530 at22.083333s; zero-based24fps |
| Native image settings |720×1280,32 samples, same engine/device/settings in F and I |

Both I jobs succeeded:151476753440 for F515 and151476753498 for F530. Four ZIPs were downloaded: the two image artifacts and two receipt artifacts. Each archive size and SHA256 matches the GitHub artifact listing; all ZIP CRCs passed. All extracted member hashes are recorded in the JSON companion. No scene/Blender archive was downloaded.

| I frame | PNG SHA256 |
|---|---|
|515|`b8457a2f23c87cc1b16324766eaa35f72d1893bb893626a40c33154f69f1b6c3`|
|530|`7fed35bb5729189688925de0eed20e1391a16bf0ce87c29692631135c91b954b`|

PNG decode, dimensions and frame-record SHA checks passed. Runtime bindings match the exact job receipt, frame records and runtime JSON bytes. The receipts report native saved-scene reopening, exact generated-image pixel preservation, loaded packed volume grids and no unbundled external resources. These are receipt-backed reopen results; no local scene reopening is claimed.

The runtime is Blender4.3.2 in the pinned Noble container `ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391` on a hosted `ubuntu-22.04` runner. Python SOABI is `cpython-312-x86_64-linux-gnu`; the actual `pyopenvdb` extension and its SHA are bound in the receipt. Runtime compatibility is not a visual or pixel-equivalence claim.

The source PNGs were independently compared with exact zero-based F515/F530 RGB decodes of the locked video. Both comparisons are bit-exact. The boards show source, F and I at equal720×1280 panel size; only the1080×1920 reference is resized for display. Source/title/actor content is left visible. Missing actors in the environment-only native stage are not counted as an environment defect.

## What changed, and what did not

Native camera matrices/lens, hero transform, departure motion state, individual wheel state and contact-history records are **exactly equal** between F and I at each reviewed frame. Yaris state, geometry and material receipt fields also match; its only metadata difference is the count of other preserved scene objects.

The complete daylight profile, key-light direction/energy/color, HDR parameters and exposure-related records are equal. The only daylight metadata difference is the preserved-object count. Thus the visual differences must not be attributed to a new daylight parameter correction. Changed city geometry and materials can still change shadows, occlusion, reflections and indirect illumination under the same lights.

The trajectory, wheel-motion, smoke-refinement, density-generation and VDB-converter source files have identical F/I Git content hashes. The smoke history SHA and dense-field SHA match at both frames:

| Frame | Exact density-field SHA256 |
|---|---|
|515|`c4cbda4155aff9bcab5ef2c0111a096243a90d8ffde59ad8a91caa4650021031`|
|530|`3fed36712f55dcf9df5ff4633c9b032d299304cf6da0e60b3a120a5010fb9f7e`|

Serialized VDB byte hashes differ between F and I, so binary identity is not claimed. Both receipts record the same density/hash/history parameters and a conversion roundtrip error of0. The I smoke image is not evidence of a newly improved emission or motion recipe.

The changed scene sources are `location_city.py`, the added `city_surface_r13.py`, and `city_facade_refinement.py`. I's facade receipt identifies `V01_S23_R13_FIXED_WORLD_FACADE_REGISTRATION_01`, source hash `115296fcf92b98aa62de4b3624a4379a0d4f4371a0bccde5b460d58746f602dc`. The road receipt records restoration of the source texture luminance variation from a strongly compressed mapping, plus two complete fixed-world palm casters. This is the active upper-facade/surface candidate, not the later inactive joint street/traffic proposal.

## Visual findings

| Scope | Native I versus F and reference | Assessment |
|---|---|---|
| Cream tower | Repeated vertical colored window strips now replace the visibly wrong broad panes. The larger registered mass occupies a more relevant part of the reference composition. | Clear local improvement; facade detailing, depth and full registration are not accepted. |
| Right office | Teal fascia and white window-grid building sit closer to the reference arrangement. | Preserve as useful work, subject to the eventual coherent world/camera. |
| Road surface | I has visible contrast and irregular asphalt detail where F looked nearly uniform. | Improvement, but the native texture reads as broad mottling. Reference pavement has finer variation and much stronger structured palm shadows. |
| Wall | The native wall remains clean, flat ivory. The source has blue-gray weathering, dark base variation and more complex contact with planting/pavement. | Still fails appearance. |
| Street geometry | Far-side feet/ground line, the near curb's black gap and oblique layout, and the long foreground horizontal bar remain unlike the source. | Still fails spatial/context agreement. This review does not activate the separate road proposal. |
| Palms and shadows | Added geometry changes the frame and introduces cast variation, but source canopy/arch placement, depth and foreground shadow pattern are not recovered. | Partial implementation evidence, not matching shadow acceptance. |
| F515 hero | Stock narrow rear quarter/track and bright material remain unlike the source widebody vehicle. | Same inherited hero pose/asset problem; unaffected by this world comparison. |
| F530 traffic | The hero remains visually too close behind the approaching Yaris, while the source shows clearer separation. Van placement/depth also remains displaced. | Image separation fails. Screen overlap alone does not prove physical collision. |
| Smoke | Both native versions retain broad, soft foreground/rear plumes. Source smoke is more broken and filamentary, with more distinct wheel-contact emission. | Still fails. Identical dense-field/history receipts prevent claiming an I motion-recipe improvement. |

The local gains are useful components to retain. They do not establish that the current camera, road, wall, traffic or complete city world is correct. In particular, texture and facade changes do not repair the depth/staging conflicts already exposed by full F motion review.

## Review artifacts and limits

Private comparison boards:

- `/workspace/scratch/402d7626200e/evidence/r13i_city/PRIVATE_SOURCE_F_I_F515.jpg`
- `/workspace/scratch/402d7626200e/evidence/r13i_city/PRIVATE_SOURCE_F_I_F530.jpg`

The machine-readable companion `I515_I530_CITY_STATIC_REVIEW.json` contains archive/member hashes, source pins, exact source-frame checks, native/runtime bindings, F-to-I equality results and relevant city receipts.

This review covers two isolated I images. It does not certify motion, sound, final quality, the later Q joint diagnostic, or a90% similarity target. No source module or render request was changed and no new render was dispatched. Q's hero/camera/widebody diagnostic must be assessed from its own actual images when available; its current city world remains explicitly unregistered.
