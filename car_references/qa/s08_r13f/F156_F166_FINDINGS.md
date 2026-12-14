# Actual R13F S08 early native review

F156 and F166 from run49226258338, immutable9071eb2, have been downloaded and opened against exact reference frames. All four selected artifact ZIPs match GitHub SHA256 and CRC. PNG hashes match both job and frame receipts. Native camera matrices match the reviewed candidate within2e-7; the native lens is21.5009098mm. Both receipts report packed reopen with15 exact image decodes/payloads and no unpacked external resources. No blend was downloaded and no local Blender ran.

## Decision

The early camera canaries have no gross crop/collapse. Retain them as actual evidence while awaiting F181, but keep **visual and motion acceptance open**. F156's known numeric body-bounds tradeoff (RMS5.14→13.74px at1080) remains material; the native image does not cancel that discrepancy. The front splitter/roof/glass/tire silhouettes need their own tolerance, not a broad car-box pass.

Observed yellow-line peak discrepancies at1350/1500/1700/1850 reference rows are at most10px for156 and13px for166, in1080 coordinates. Source blur and flat colour peaks create about5–15px ambiguity. These pixel measurements check the actual PNG; they do not certify physical road geometry or motion.

The full image still differs clearly: native road and block facades are too dark/cool, buildings and vegetation are too sparse/simplified, cloud morphology differs, and the broad pale hood reflection persists. A fixed road patch has source/native median encodedRGB129,81,54 /57,44,32 at156 and125,78,50 /59,46,33 at166. This is a matched screen region, not the same world point or an illuminance measurement. It makes whole-frame review of lower-energy G essential; a redder hood alone cannot be acceptance.

F166 static-context pixels were calibration inputs and are not independent evidence. The H comparison is explicitly historical and includes other paint/front/world changes; it cannot isolate this camera adjustment. The missing source actor is intentionally excluded from ENV defect scoring.

## Remaining native gate

Receive F181 and compare source / actualD / actualF at the same timestamp. Compare F with G separately to isolate shared-world radiance. Review the still-open early152 road holdout and the complete144–185 native24fps span, including transition timing, before camera/motion acceptance. Do not edit the candidate from two stills alone.

Private boards: PRIVATE_COMPARE_F000156.jpg, PRIVATE_COMPARE_F000166.jpg and PRIVATE_H_SOURCE_F_TRIPLE_F000156/166.jpg under the working evidence/r13f directory. Public JSON contains hashes, receipts and numeric observations only.
