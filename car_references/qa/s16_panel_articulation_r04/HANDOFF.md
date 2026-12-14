# F309 native articulation — post-AX semantic correction

## Entry and unchanged integration

`seated_panel_articulation_r04.adapt_panel_contact(scene, drawing, spec, binding)` still runs immediately after the seated outline binding. Existing method/production dispatch and diagnostic exclusion are unchanged. The recipe target origin, rotation, source geometry/palette, camera, licensed vehicle, exact arm lengths,8mm maximum local skin deformation and all true skin/pad clearance limits are unchanged.

## Exact AX failure

AX producer4e7e4f29cb5e6425ae7e9bbb6fbe10801a7e0854, run49376718530, job151963994465 failed before save/beauty with zeroPNG and zero native scene files in10.795seconds. Receipt artifact16802463515 was verified by byte count179304, SHA256 and ZIP CRC.

The failing fixed-normal ray is reproduced as a miss in the locked original GLB. Inverse mapping places the point at source[278.313365,541.380878], only0.00340canvas pixels from the cuff edge[280,538]→[278,542] and2.47791pixels outside the palm. Its20.27micrometre layer offset matches cuff32 versus palm30. A201point edge probe finds12misses in a narrow interior interval even though both endpoints hit. The old sampled source probe missed that interior gap. This is strong cuff-fill classification, not a native object-name proof; the old error did not serialize that name. New skin errors include the exact object, semantic label, layer and vertex index.

The erroneous engineering criterion made clothing pressure-contact skin. The revision excludes the exact retained layer32 cuff fill from surface fitting. It does not discard the object or hide its geometry.

## Current contact and anatomy contract

Seven actual pressure pads remain mandatory: thumb,index,middle,ring,little,palm,and outer palm. Every one must have independent native skin+body camera hits, the skin in front, and normal gaps0.5–3.5mm. The virtual wrist remains the same IK/seam target, with no physical pressure-contact claim. Source arm segment lengths stay rigid; actual endpoint and length errors must remain≤20micrometres.

Contact skin and its ink retain the bounded first fixed-normal actual surface hit, source fill planarity, tangent preservation, no fill inversion, and all evaluated vertex/triangle-centre positive clearance0.2–3.5mm. No nearest fallback or tolerance increase was added.

The cuff retains its original native curve, path, materials, flags and shape. It receives the same proper rigid wrist/hand rotation translated to the shared IK wrist endpoint. A direct continuation of the forearm plane was rejected:1,349of2,958pure samples were occluded/inside the panel, with ray gap down to−38.12mm. The selected rigid wrist orientation has0of2,958occluded/inside samples, nearest gaps1.226–6.298mm, and maximum source displacement19.336canvas pixels. These larger cloth gaps are permitted because cuff cloth is not a pressure pad.

The new native cuff helper independently checks proper rotation, unchanged evaluated path/topology/edge lengths, actual shared wrist endpoint, actual mesh/mesh triangle collision, and visibility of native vertices/triangle centres. A ray outside the panel silhouette is valid for noncontact cloth; a panel hit in front of the source-visible cuff rejects. A source deviation bound28canvas pixels remains. Continuous visibility and final seam/anatomy acceptance are not claimed.

## Review / status

Pure audit passes:24source contours,16closed fills,zero sampled crossings; protected AP head/neck/legs/free-arm/palette retained;40S16source states remain available; exact IK negative cases reject; current target/basis/skin bounds equal AX. A separate peer read found no concrete API, matrix basis, parent, lifetime or state-order error in the new native cloth helper. All actual native collision, occlusion, shared-wrist checks and the beauty image are still pending.

The next single method F309 canary must inspect hair colour, full palm/fingertip support, wrist/cuff-to-sleeve seam, elbow shape, apparent finger thickness and contact shadows. The diagnostic is excluded from production assembly. Do not promote pure numeric checks or source coverage to visual/contact/motion pass. No Blender execution or render occurred locally.

Historical AS/AV/AX failed contracts and probes remain in the QA directory. `AX_NATIVE_FAILURE_AND_CUFF_CLASSIFICATION.json` and `POST_AX_CUFF_SEMANTIC_RECOVERY.json` are the current cause/correction evidence.
