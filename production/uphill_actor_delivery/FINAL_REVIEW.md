# Uphill — final visual and technical review

**Result: no new blocking defect was observed in the coordinated sampled review.** The three reviewers completed their assigned portions of the actual assembled film. The retained visual and reference limitations below remain part of this result.

## Exact reviewed film

- **454 frames at 24 fps**, 1080×1920, 18.916667 seconds.
- MP4: `UPHILL_ACTOR_FILM_REVIEW.mp4`, 6,183,143 bytes.
- MP4 SHA-256: `856875faee39d739a04bfe42134c553b2a7a05732b4a290090cd67dcb13d79d2`.
- Native producer: `2b50d7854e4b0dcc0f7fa74d4804bc291b5c2ace`, run 49365045717, attempt 1; 30 successful workers.
- Assembly producer: `5e2fd03953352197d4d1d710c998468d0424c968`, run 49375088627, attempt 1; job 151958094582, artifact 16799658965.

Native rendering and assembly are distinct producers. This review refers to the exact MP4 above.

## What was actually inspected

The reviewers inspected a 6 fps overview at 360 px short side across all assigned timeline sections, supplemented by 24 fps critical windows at 540 px. All successfully displayed pages represented in their ledgers were consumed. Counts below are reconstructed from those actual ledgers, not from requested sample plans.

| Review portion | Assigned frames | Distinct frames inspected | Images inspected, including repeats |
|---|---|---:|---:|
| Early | F1–166 |92|109|
| Middle and late | F167–193; F288–418 |70|78|
| Queue, girl and pickup | F194–287; F419–454 |64|74|
| Combined | F1–454 |**225**|**261**|

The assignments cover F1–454 without gaps. F194 was inspected by both adjacent reviewers at the 193/194 cut and counts once in the combined 225. There are 115 overview image emissions and 146 full-rate emissions. This was **sampled whole-timeline coverage with full-rate critical windows**, not real-time playback or individual inspection of every one of the 454 frames.

The actual full-rate frame ranges were: F25–69, F71–74, F82–85, F98–101, F122–125, F142–146, F166, F193–194, F212–215, F229–233, F244–267, F287, F309–311, F319–321, F335–337, F358–363, F368–379, F392–398, F417–418, F430–435, F454. The JSON report preserves the complete returned-timestamp and frame ledger for each portion.

## Visual findings

The opening samples retained readable seated faces, connected garments/laps and control-side hands. Every frame of the F27–56 gear sequence and F57–65 rear cabin sequence was inspected. Authored hand exposures remained readable; translucent preceding hands cleared on settled frames; the repaired held polo persisted through F57–60; and the raised passenger hand appeared at F59 before the connected forward pose at F61. No repeated red ghost cuff, opaque duplicate hand, pointed garment strip or detached cuff was observed.

Reviewed driver/passenger close views retained intended wheel and mirror occlusion, connected garments and readable sampled captions. The queue, clean pickup, overhead and rear queue samples kept visible occupants attached to their vehicle openings without a new orphaned drawing or geometry pop at inspected cuts.

All 20 girl frames, F246–265, were inspected. The nine authored exposure groups remained coherent: the far wheel wrap stayed fixed, the near hand made finite gestures and returned to the wheel, and no extra mouth/eye cycle or disappearing limb was observed. The tight waist/garment treatment remains a limitation.

Every pedal/gear frame from F371–379 was inspected. The leg exposure changed at F375; the visible rim/cloth ordering and lever hand stayed coherent. Every frame from F392–398 was also inspected: the native graphic bursts at F394–397 have the intended polarity changes, the previous gray smoke leakage is absent, and F398 returns to the normal launch/smoke scene. Sampled retreat and smoke progression continued through the exact F417/F418 endpoint without an unexpected reset.

The reaction review showed one glasses-removal sequence: worn through F431, lowered near the face at F432–433, detached into the held position at F434, and retained in later samples including F454. The inspected transition showed no duplicate prop or second removal cycle.

No new blocking defect was reported by any portion. These findings are restricted to the observed samples and critical windows.

## Retained limitations

- **Rear-glass fragments, F73–83:** tiny native occupant traces were not clearly readable at the reviewed 540 px scale. The targeted comparison showed only tiny white/red reference traces; clear native occupant visibility is not certified.
- **Hand approximations, F27–56:** family-based foreshortening at F37/F39/F52, inferred registration/contact targets and omission of ambiguous F45 ghosting remain authored approximations.
- **Girl, F246–265:** the lower torso/waist and stylized garment closure against the seat remain tight. A source-exact full seated silhouette is not claimed.
- **Pickup reaction, F419–454:** soot is lighter and browner than the reference despite visible grain.
- **Frozen environment:** city perspective, building/sky and vehicle composition differences remain, including the simplified pickup proportions relative to the rounded reference vehicle.
- **Inferred timing and hidden contacts:** clean pickup hold timing derives from observed endpoints; caption-occluded grasp/wrist contacts and physical nose/ear release were not fully measured. The glasses owner switch is an implementation inference.

This review does not upgrade source-equivalence, pixel identity, general anatomy/contact behavior or retargetability claims.

## Technical result and audio boundary

Existing recovery checks verified the actual artifact digest/size/CRC and safe members. All 454 candidate frame-evidence records matched the selected worker receipts. The existing read-only stream probe counted 454 decoded H.264 frames at 24/1 fps, 1080×1920, yuv420p, plus one stereo AAC stream at 48 kHz. The assembler did not apply PNG finishing again. Native FX are declared for F394–397.

**Audio was not auditioned.** Stream verification and existing technical evidence provide no auditory-quality or audiovisual-synchronization approval. No new render, encode, image inspection, reference view or technical test was performed to consolidate this report.

## Evidence hashes

| Evidence | SHA-256 |
|---|---|
| Early actual-review report | `c8161eb0da045028e71582906061c090014f35323386de2754db616982722e1b` |
| Middle/late actual-review report | `efe7613dc2bbdd0d856c9a45493f90feba0e147036882f0f638b0cc0003fa06f` |
| Queue/girl/pickup actual-review report | `076f713e60ad04406ce7c8755b5470cf216751b72fe85bbe150018bd037b25a8` |
| Technical recovery checks | `84a2fe8d8b0fc4d6400039969d0d9fbc9399a99f5770906987ba3e01cc42402d` |
| Existing stream probe | `455e37dd1e39999af110211a50f656d6d2392444352a4f25de6a46a0f036357f` |
| Candidate manifest | `b69c8e8c932bf9dfa3df6a4bf954c8c4f26d3d1abd35b3abacca85cd4bc250e4` |
| Encoded streams report | `eaa894ae022bf32b468796210bf2577fcf0abe23cc10abfeb580f7203ca91fb2` |
| Public A1 JSON | `e1c81525035f7e5a5ad8c4aadbc3e074d00050be151eb54d45cbbda4855823e7` |

The machine-readable `WHOLE_RESULT_A1.json` also records exact source/run/request/selection pins, actual frame and timestamp ledgers, the technical evidence, and the retained limits. Original review reports and technical evidence remain unchanged.
