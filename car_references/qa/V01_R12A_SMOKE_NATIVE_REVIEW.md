# V01 R12A smoke: native canary review

## Scope and status

**ACTUAL CANARY REVIEW COMPLETE — P1 residuals; no visual, motion, scene, or environment PASS.** This review is limited to the actual GitHub R12A canaries F515/F522/F530 (S23 departure) and F534/F546/F558 (S24 pre-impact haze). It does not approve the full sequence, characters, sound, or final output. The request uses 720 × 1280, 24 FPS and 32 Cycles samples; this is a canary resolution, not the required 1080 × 1920 final resolution.

- Repository: `18032010thanh-stack/planck-cut-benchmark`.
- GitHub run: `49168579622`, attempt `1`.
- Source revision: `2ca505e9ae1e5eea2ce8c9480e68002bca0c927a`.
- Reference SHA256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
- Exact reference media: `VIDEO_01_REFERENCE.mp4`, Video Tool source `sediment://file_00000000db708206a40e5162d00c23dd`.
- Timestamp convention: zero-based frame / 24, verified by the Video Tool research FPS grid. Reference pixels are inspection evidence only and are not supplied to Blender.
- All six native smoke canaries have been downloaded, integrity-checked and viewed against the exact source instants. All ten assigned R12A images (including F279/F285/F410/F456) and their five receipt pairs have completed integrity verification.

## Exact reference witnesses

The six source frames were each inspected directly with Video Tool at the timestamp below, using one native-source frame per call at 540 × 960 display resolution. These are observations of the reference, not measurements of the candidate or recovered original simulator parameters.

| Frame | Time (s) | Visible requirement in the source |
|---|---:|---|
| F515 | 21.458333333 | Red car moving away at rear three-quarter angle. Broad white tire haze remains nearer the foreground; darker roadway and tire traces remain visible between irregular wisps. The visible wake has soft margins and asymmetric gaps, not two solid narrow ropes. |
| F522 | 21.750000000 | Car has receded substantially. Smoke remains behind in world space, spreading across the lower road while central gaps still expose the curved tire path. The two sides are not a perfectly mirrored pair of equal-density beads. |
| F530 | 22.083333333 | Car is distant and partly behind the approaching traffic vehicle. Residual foreground haze is broad and locally thin; road and the passing vehicle remain legible through or between it. Persistence is tied to previously emitted smoke, not only the current car position. |
| F534 | 22.250000000 | Cut to the seller reaction. White translucent haze occupies the lower left/front and crosses the lower torso. It is separate from the later crash flash and debris. The upper face remains relatively clear. |
| F546 | 22.750000000 | Haze spreads across the foreground and the seller, with a large soft variation in opacity. The lower torso is veiled more heavily than the face; the background does not disappear into a solid white sheet. |
| F558 | 23.250000000 | Haze has shifted upward/right and become locally more transparent on the left roadway. The seller and environment remain visible. No impact flash or crash debris has occurred yet. |

The source stills establish coverage and depth ordering at six instants. They do not establish continuity of the candidate. Full 24 FPS S23 and S24 playback remains a required subsequent check.

## Artifact integrity protocol

For each assigned frame/receipt artifact: use the GitHub artifact endpoint and artifact download tool, download the signed file URL locally, compare archive SHA256 to the GitHub artifact digest, run ZIP CRC verification, reject unsafe member paths, decode each PNG, and cross-check its bytes/hash/dimensions/frame identity/FPS/reference SHA against `frame_records.json` and `job_receipt.json`. Scene `.blend` archives are not needed for this visual pass and are not downloaded by this reviewer. Parent-owned F290/F390 artifacts are not duplicated.

Downloads and per-artifact `DOWNLOAD_INTEGRITY.json` files are stored under `evidence/r12a/<artifact-name>/`; a pair-level `CROSSCHECK_RECEIPT.json` records the frame/receipt agreement. Integrity success only establishes that the reviewed image is the intended native output.

| Frames | Native frame artifact ID | Receipt artifact ID | Integrity result |
|---|---:|---:|---|
| 279, 285 | 16699329731 | 16699344615 | Archive SHA/size, ZIP CRC, PNG decode/dimensions, frame SHA and source identity agree. |
| 410, 456 | 16699314342 | 16700485834 | Same checks agree; image review belongs to the cabin reviewer. |
| 515, 522 | 16699723237 | 16700740298 | Same checks agree. |
| 530, 534 | 16700571279 | 16700601108 | Same checks agree. |
| 546, 558 | 16700720609 | 16699938653 | Same checks agree. |

The consolidated local index is `evidence/r12a/ASSIGNED_ARTIFACT_INDEX.json`. No F290/F390 archive was re-downloaded by this reviewer; no `.blend` archive was downloaded.

## Candidate risks to inspect in actual output

1. S23 discrete age-driven ellipsoids can still look like beads if their density or spacing is too uniform. Inspect silhouette softness, visible road gaps, and asymmetric widening at all three canaries.
2. Maximum-combined supports prevent simple additive accumulation but do not prove that rendered optical depth is correct. Inspect thick and thin portions in actual Cycles output.
3. Stable birth positions are a numerical property; popping, noise boiling, denoiser smearing, and frame-to-frame continuity require contiguous frames at 24 FPS.
4. S24 uses a moving multi-lobe true volume with separate scattering illumination. Inspect whether it forms an irregular translucent veil or a uniformly bright slab, and whether its left-to-right development matches the source.
5. S24 actor depth cannot be visually certified while the final actor is absent. The later character integration must demonstrate smoke before/across the body without burying the face or creating an arbitrary screen-space mask.
6. Keep pre-impact haze F534–559 separate from the later flash/dust/debris. These six canaries do not test the F559/F560 transition or the later impact.

## Native findings

No production source has been changed during this review. These observations are based on the actual decoded PNGs, not a numeric density preview.

| Frame | Actual R12A observation | Current disposition |
|---|---|---|
| F515 | Birth-driven puffs are visibly broader, softer and less tube-like. The upper wake contains irregular lumps, but the nearer foreground again merges into a wide gray-white veil. The source's stronger alternation between bright wisps and visible road is not yet reproduced. | Clear structural progress; P1 projected separation/near-field coverage residual. |
| F522 | Smoke remains behind the departing car instead of following only its current position. The distant path retains some breaks, while the large foreground cloud bodies merge and wash out much of the road. The source has a more legible dark/clear central path between uneven thin plumes. | P1 foreground overfill/weak internal openings. |
| F530 | Wider soft cloud bodies replace the narrow paired ropes visible in R11. The lower foreground is now covered by a broad gray-white mass with only weak internal road openings. Distinct lumps are visible higher in the wake, but much of the nearer area merges in projection. Source still has clearer alternating road and thin haze regions. | Morphology changed; residual foreground overfill/weak projected separation. No image PASS. |
| F534 | A soft pale lower-left/foreground haze exists. Background structure remains visible, and there is no premature flash or debris. It is still a very smooth veil; the spatial variation introduced by the four-lobe/noise field is not strongly readable in the native image. | Keep pre-impact separation; hold morphology and body-depth approval. |
| F546 | Veiling increases across the central foreground and right hedge. The effect is translucent and soft, but reads close to a broad even wash. | Partial coverage agreement; irregular structure remains weak. |
| F558 | Haze reaches farther upward/right, but the left roadway remains broadly washed out. In the source, the visible left roadway has cleared more distinctly while the stronger haze shifts toward the right. | Residual left-clearing mismatch; no scene or motion PASS. |

The missing actor is not counted as an environment error. It does prevent this review from certifying the haze/body/face depth relationship. The native background layout also differs from the source, so this review does not treat raw pixel differences as measured optical depth or a similarity percentage.

### Bounded hypotheses from the actual images and code

- **S23:** genuine finite 3D eddies and world-space zero-density regions do not guarantee clear projected road openings. Multiple layers along a viewing ray can still merge into a broad visible mass. The F530 result calls for inspecting projected overlap and age-dependent near-field coverage before changing the global density or light. This is a diagnosis to test after all three departure canaries are available, not a claim that a particular new parameter is proven.
- **S24:** the main lobe widens from sigma X 0.82 m to 1.10 m while the keyed peak rises from 0.50/m to 0.64/m; the low secondary lobe retains sigma X 1.20 m. This can sustain the left-side wash as the center drifts right. The native result suggests that the added local noise is substantially averaged along the optical path. A bounded next investigation should separate lobe age/fade from widening and test a clearer rightward departure of the left veil, preserving F534–559 and the later impact layers. No production parameters have been changed here.

### Native receipt evidence

- S23 F515/F522/F530 render times: 90.724 / 99.976 / 97.445 seconds. All three native field hashes exactly match the already-recorded R12 numeric candidate. No field was rebaked locally for this review.
- Field hashes: F515 `077861d355fee98723169b55a238b0d53ea027c6688b8c727dbd0303563177dd`; F522 `4c1a59f38ff07c7f3228e64310487c0f2cac941fbeedff2906175ff84af2ef2e`; F530 `2cab5440581fe74a547076a560eccc2556ea0d82284112f397f47932f9832cc3`.
- F534/F546/F558 render times: 175.830 / 208.141 / 208.168 seconds. The receipts identify `V01_S24_PREIMPACT_WORLD_HAZE_R12_ADVECTED_EDDIES`, applied at all three frames, and preserve the separate post-F560 effects.
- Native F515 and F530 receipts show a reopened scene with the `density` grid loaded, packed/sidecar hash agreement and `relative_in_saved_scene: true`. F522 has a valid native field/conversion/packing receipt but no separate `scene_snapshot`; do not claim that F522 was independently reopened. This reviewer has not downloaded or independently reopened a `.blend` archive. The construction-time absolute VDB path must not be confused with the driver's later save/reopen relative-path proof.
- Both comparison boards are complete: `R12A_S23_SMOKE_NATIVE_COMPARE.jpg` and `R12A_S24_PREIMPACT_NATIVE_COMPARE.jpg`, with frame/source hashes in `COMPARISON_BOARD_RECEIPT.json` under `evidence/r12a/smoke_review/`.

## Disposition

S23 is a demonstrable morphology improvement over R11. Its older near-field veil and weak image contrast remain unresolved, most clearly late in the shot. A subsequent exact-field ray audit qualifies the initial broad visual attribution: selected road rays in F515/F522 already have zero or near-zero tau, so their gray appearance belongs to pavement/lighting context rather than smoke alone. The F530 road witnesses have materially greater veiling. See `V01_R12_S23_COHORT_DILUTION_CANDIDATE.md` for the bounded diagnosis and retained fresh-plume proof. Preserve the finite birth/world history work; the canaries do not establish an approved full-shot motion run. A diagnostic motion run may still be useful if explicitly identified as diagnostic, but must not be described as a shot already through the still-image gate.

S24 preserves the pre-impact event and produces a physically layered white veil, but the left clearing at F558 and visible irregularity remain unresolved. Parent authorized a separate bounded F534–559 candidate after this review, with later effects preserved. This review describes the immutable R12A output; any subsequent source correction requires its own native receipts and review.

## Required closure evidence

- Inspect and identify all six actual canaries against their exact source instants.
- Review contiguous S23 F500–533 and S24 F534–559 at 24 FPS, then inspect the impact transition with adjacent frames.
- Repeat environment QA after any bounded correction, preserving unrelated approved output.
- During character integration, test the actual actor through the S24 medium and confirm foreground/background ordering.
- Verify at final resolution before claiming final image quality or similarity.
