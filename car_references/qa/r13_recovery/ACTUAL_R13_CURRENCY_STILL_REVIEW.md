# R13 actual currency still review

## Decision

The currency node-name recovery reaches actual native F387, F393 and F401 PNGs. All three retained frames pass the strict artifact and native-binding receipt checks against the exact R13 source. The construction fault is repaired for these sampled frames. **Currency appearance, shot appearance and motion remain OPEN.** This is a three-still technical/visual review, not a completed video QA round or a similarity score.

## Provenance and method

- Repository: 18032010thanh-stack/planck-cut-benchmark, branch car-references-v1v2-20261213.
- Actual source commit: `2e08be8296743076966b79fed4ead8dcd316d611`.
- Actual GitHub run: [49221066081](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49221066081), attempt 1.
- Plan: `a8cba1431911f0fd77dab00cfb9b88dc80a0be9b1c733d9ca156f69f1cbdd086`.
- Native frames: 720 × 1280, Cycles, 32 samples, absolute zero-based frame indices at 24 fps.
- Private reference video SHA-256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Reference frames were decoded at exact frame index n and paired with native frame n. Reference pixels were reduced uniformly to the native dimensions for private inspection; no geometric registration, color correction or image generation was applied.
- Only seven required ZIPs were retrieved: three currency PNG artifacts, their three receipt artifacts, and the F290 baseline PNG artifact. Dirty-frame failures and scene bundles were not downloaded. ZIP byte counts, SHA-256 and CRCs were checked.
- Six validator/producer source files were byte-compared with the exact actual commit before running the existing strict pure-Python `verify_artifacts` and `compare_generated_image_resources` functions. No validator tolerance, source expectation or hash was weakened. No Blender process or render ran locally.
- This verifies the retained native binding/reopen evidence and retained image bytes. It does not claim an independent local opening of the .blend snapshot.

## Actual still decisions

| Native frame | Exact source time | Observation | Decision |
|---|---:|---|---|
| F387 / S18 | 16.125000 s | Currency and SOLD are present; foreground bills correctly obscure parts of the title. Several large bill faces and narrow folded regions are near black, with much harsher contrast than the reference. Bill distribution, overlap and apparent folds differ. SOLD is broadly in the intended region. The phone capture behind the effect is gray and lacks the warm/red source appearance; capture UI and framing differences remain visible. | Technical recovery confirmed. Currency optical/material and composition work remains. Phone/capture differences are separate from the node-name recovery. |
| F393 / S19 | 16.375000 s | The cut enters the cabin and retains currency/SOLD. Notes cluster more heavily across the upper and right region; the middle/lower field has less note coverage than the source. Strong black/light face separation and differing fold silhouettes remain. SOLD is broadly near the intended region; the wipe and tonal appearance still need a matched sequence check. | Static visual OPEN. Missing actors are excluded from the ENV assessment; their absence cannot explain the differing note arrangement. |
| F401 / S19 | 16.708333 s | The flying currency effect and SOLD have cleared, matching this sampled clear-tail reference. The seller's held-cash prop remains, awaiting its actor; it is not residual flying FX. Cabin mirror/console, upper trim, steering shape and exterior appearance still differ from the reference. | Clear-tail sample confirmed. Cabin visual gate remains OPEN. No inference about unrendered F400/F402 or motion. |

### F290 baseline retained for the next coat comparison

At F290 / 12.083333 s, the actual R13 baseline still has a broad pale hood highlight and different front optical/bumper details from the source. City composition, cloud field and tonal warmth also differ. This native PNG is useful as an unchanged before-image for the planned isolated coat-factor canary. Its 142 MB component receipt was not re-downloaded for this still comparison.

## Native binding and persistence

F387 and F393 each retain exactly one native scene-linear FX capture plus its note-only accurate-depth-16 Cryptomatte mask. The records preserve the main camera, recover the capture state exactly, bind the same EXR/mask hashes into the actual main compositor, and exclude FX geometry from the main beauty to avoid drawing it twice. No display-baked image was accepted as the linear FX source.

The native binding receipt is present and matches the canonical composite hash in each active frame. Recomputed generated-image comparisons agree exactly with the saved GitHub reopen results: 34 images for F387, 33 for F393, and 31 for F401. Every reported decoded pixel hash and packed payload comparison is exact. F401 has no FX capture/composite and zero extra FX renders, with a verified clear native declaration.

The full machine-readable check and source hashes are in `ACTUAL_R13_CURRENCY_TECHNICAL_VERIFICATION.json`; artifact ZIP identities are in `INITIAL_ARTIFACT_VERIFICATION.json` and `REMAINING_ARTIFACT_VERIFICATION.json`.

| Frame | Native final PNG SHA-256 |
|---|---|
| F387 | `61e02e4f3f7dafb93a916bb03795c5c5ad7e9f3366e8558a20a61aa50b537427` |
| F393 | `29091a1b5fc4056bd1e8e603c8fb267fa8049cffd79067b50ff29140a7a8310d` |
| F401 | `c0ab66d291bfdaaad23f6edb6990b54ac003843c1389a53afa1fb16bedaa0180` |

## Smallest useful next checks

1. Inspect the already downloaded F387/F393 native FX EXR, mask, material/geometry receipt and the matching private reference pairs to isolate the excessive dark note faces and note-distribution mismatch. Preserve the verified name, source, native packing and compositor contracts.
2. Keep F401 as the unchanged clear-tail holdout. A fix to active currency must not reintroduce FX after F400.
3. Once the active static defect improves, inspect actual consecutive F383–F402 at 24 fps, including the F392→F393 shot transition, SOLD depth, title occlusion and F400→F401 clearance. Three separated stills do not establish motion.
4. Continue the separate phone/cabin and environment defects; a currency construction pass does not accept them.

## Parallel clean-coat code review

The profile-specific CANDIDATE values and exact helper SHA check in the native component producer preserve the existing baseline guard. A concrete ordering issue was found before dispatch: the coat helper applies object material-slot overrides early, while the later front-intake helper reads `body.data.materials` and creates its derivative from the unchanged baseline material. This would leave intake coat 0.48 alongside body coat 0.12 without failing the producer, because both profiles are valid individually. Root was notified and will move coat application after the front-intake construction so the next native coverage is coherent. No production material, geometry or camera edit was made by this audit.

## Publication and acceptance limits

This report contains descriptions, identities and numeric provenance only. Private reference PNGs and comparison boards remain outside the public repository. The actual native scene snapshots are GitHub output and are not represented as full-animation proof.

`visual_pass=false`; `motion_pass=false`; current full-video QA-round increment `0`. No percentage similarity or final delivery claim is made.
